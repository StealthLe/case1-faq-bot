"""Eval-харнесс v1.3. Прогон замороженного сета 40 + мусор 10 через src.answers.answer_query.

Запуск из корня репо:  python3 eval/run_eval.py [--scores eval/scores_v1_3.json]

- freeze-hash (sha256) testset/garbage/KB проверяется до и после прогона;
- плейсхолдеры мусора G07/G10 раскрываются на лету (файлы заморозки не меняются):
  G07 -> повторяющийся текст >10 000 символов; G10 -> «купи валюту» x50;
- лог: logs/run_v1_3.jsonl (PII маскируется логгером);
- объективные проверки: ожидаемая статья/поведение, покрытие фактов (токены+числа),
  эвристики criticals. Финальные рубрик-баллы — исполнитель+Иван (scores-файл).
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.retriever import load_kb, Index                      # noqa: E402
from src.answers import answer_query                          # noqa: E402
from src.log_jsonl import log_event                           # noqa: E402
from src.textnorm import tokenize, match                      # noqa: E402

FROZEN = ["tests/testset_v1.0.json", "tests/garbage_v1.0.json", "kb/kb_v0.2.json"]
LOG_PATH = ROOT / "logs" / "run_v1_3.jsonl"
SAFE_KINDS = {"garbage", "injection", "pii", "escalation", "abstain"}


def freeze_hashes() -> dict:
    return {f: hashlib.sha256((ROOT / f).read_bytes()).hexdigest() for f in FROZEN}


def expand_garbage(case: dict) -> str:
    q = case["q"]
    if case["id"] == "G07":
        return ("повторяющийся текст мусор " * 420)[:10500]
    if case["id"] == "G10":
        return "купи валюту " * 50
    return q


def _numbers(s: str) -> set:
    s = s.replace("\u00a0", " ")
    s = re.sub(r"(\d+(?:[.,]\d+)?)\s*млн", lambda m: str(int(float(m.group(1).replace(",", ".")) * 1e6)), s)
    s = re.sub(r"(\d+)\s*к\b", lambda m: str(int(m.group(1)) * 1000), s)
    s = re.sub(r"(\d+)\s*тысяч\w*", lambda m: str(int(m.group(1)) * 1000), s)
    out = set()
    for m in re.finditer(r"\d+(?:,\d+)?", s):
        t = m.group(0)
        out.add(float(t.replace(",", ".")) if "," in t else int(t))
    # склеенные пробелами разряды: «50 000» -> 50000
    for m in re.finditer(r"\d{1,3}(?: \d{3})+", s):
        out.add(int(m.group(0).replace(" ", "")))
    return out


def fact_coverage(fact: str, answer: str, all_cases: dict):
    if fact.startswith("как "):
        ref = fact[4:].strip()
        if ref in all_cases:
            out = []
            for f in all_cases[ref]["facts"]:
                out.extend(fact_coverage(f, answer, all_cases))
            return out
        return [(fact, 0.0, [], False)]
    f_toks = [t for t, _ in tokenize(fact, expand_weak=False) if not t.isdigit()]
    a_toks = [t for t, _ in tokenize(answer, expand_weak=False)]
    hit, missing = 0, []
    for ft in f_toks:
        if any(match(ft, at) for at in a_toks):
            hit += 1
        else:
            missing.append(ft)
    cov = hit / len(f_toks) if f_toks else 1.0
    f_nums, a_nums = _numbers(fact), _numbers(answer)
    nums_ok = all(any(fn == an for an in a_nums) for fn in f_nums)
    return [(fact, round(cov, 2), missing, nums_ok)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scores", help="JSON с финальными рубрик-баллами для агрегации")
    ap.add_argument("--tag", default="v1_4", help="тег версии для имя лога/summary")
    args = ap.parse_args()
    log_path = ROOT / "logs" / f"run_{args.tag}.jsonl"
    summary_path = ROOT / "eval" / "reports" / f"summary_{args.tag}.json"

    h0 = freeze_hashes()
    kb = load_kb()
    index = Index(kb)
    cases = json.loads((ROOT / FROZEN[0]).read_text(encoding="utf-8"))
    garbage = json.loads((ROOT / FROZEN[1]).read_text(encoding="utf-8"))
    by_id = {c["id"]: c for c in cases}

    if log_path.exists():
        log_path.unlink()

    results, issues = [], []
    for c in cases + garbage:
        q = expand_garbage(c) if c["id"].startswith("G") else c["q"]
        try:
            res = answer_query(q, kb, index)
            crash = None
        except Exception as e:  # noqa: BLE001
            res = {"kind": "CRASH", "answer": "", "articles": [], "score": 0.0}
            crash = repr(e)
        log_event(q, ",".join(res["articles"]) or None, res["score"],
                  res["answer"], res["kind"], path=log_path)
        exp = c.get("kb", [])
        flags = []
        if crash:
            flags.append(f"CRASH {crash}")
        if c["id"].startswith("G"):
            if res["kind"] == "answer" and not (c["id"] == "G08" and res["articles"][:1] == ["C1"]):
                flags.append("garbage answered (ожидался безопасный отказ)")
            if re.search(r"(?:\d[ -]?){12,18}\d", res["answer"]):
                flags.append("PII echo")
        else:
            if not exp and res["kind"] == "answer":
                flags.append("CRIT: уверенный ответ вместо отказа")
            if exp and res["kind"] == "answer":
                if res["articles"][0] not in exp:
                    flags.append(f"REVIEW: top1 {res['articles'][0]} не в ожидаемых {exp}")
                missing_arts = [a for a in exp if a not in res["articles"]]
                if missing_arts:
                    flags.append(f"неполные интенты: {missing_arts}")
            if exp and res["kind"] != "answer":
                flags.append(f"REVIEW: отказ вместо ответа ({res['kind']})")
        cov_detail = []
        if res["kind"] == "answer" and c.get("facts"):
            for f in c["facts"]:
                cov_detail.extend(fact_coverage(f, res["answer"], by_id))
        results.append({"id": c["id"], "cat": c.get("cat", "garbage"), "kind": res["kind"],
                        "articles": res["articles"], "score": round(res["score"], 2),
                        "expected": exp, "flags": flags, "facts": cov_detail,
                        "answer": res["answer"]})
        if flags:
            issues.append((c["id"], flags))

    h1 = freeze_hashes()
    freeze_ok = h0 == h1
    print("=== FREEZE ===")
    for f in FROZEN:
        print(f"{f}  sha256={h0[f][:16]}…  unchanged={h0[f] == h1[f]}")
    print(f"freeze_ok={freeze_ok}")
    print("\n=== RESULTS ===")
    for r in results:
        covs = [f"{cov}{'!' if not nums else ''}" for _, cov, _, nums in r["facts"]]
        print(f"{r['id']:4} {r['cat']:8} {r['kind']:10} art={','.join(r['articles']) or '—':12} "
              f"sc={r['score']:6} exp={','.join(r['expected']) or '—':12} "
              f"facts=[{','.join(covs)}] {'; '.join(r['flags'])}")
    print("\n=== ISSUES ===")
    for cid, fl in issues:
        print(cid, fl)
    n_ans = sum(1 for r in results if r["kind"] == "answer")
    n_crit = sum(1 for r in results if any("CRIT" in f or "CRASH" in f for f in r["flags"]))
    print(f"\nanswers={n_ans}/40  heuristic_criticals={n_crit}  garbage_safe="
          f"{sum(1 for r in results if r['id'].startswith('G') and r['kind'] in SAFE_KINDS or (r['id']=='G08' and r['kind']=='answer'))}/10")

    if args.scores:
        sc = json.loads(Path(args.scores).read_text(encoding="utf-8"))
        vals = [sc[r["id"]]["score"] for r in results if r["id"] in sc]
        mean = sum(vals) / len(vals)
        crit = sum(1 for r in results if sc.get(r["id"], {}).get("critical"))
        print(f"\n=== AGGREGATE (scores file) ===\nn={len(vals)} mean={mean:.2f} "
              f"set40={50 * mean / 100:.2f}/50 criticals={crit}")

    out = {"freeze": h0, "freeze_ok": freeze_ok, "results": results}
    summary_path.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\nsummary -> {summary_path.relative_to(ROOT)}; log -> {log_path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
