"""Blind-харнесс (задача 3). Слепая замена 10 — у владельца (Иван), в public-репо НЕ кладётся.

Запуск (файл сета вне репо или в gitignored blind/):
  python3 eval/run_blind.py <путь_к_blind.json> [--scores <оценки.json>]

- сет читается локально, никуда не коммитится; лог logs/blind_run.jsonl (gitignored, PII маскируется);
- формат сета: список {id?, q, kb?, facts?, behavior?} (как testset) либо просто список строк-вопросов;
- без --scores: печать ответов + объективные сигналы для ревью Иваном;
- с --scores (баллы Ивана/исполнителя по rubric 35/25/20/15/5): mean_blind и
  drift = |mean_blind − mean_set40|; полоса: ≤5 → 15, 6–10 → 8, >10 → 0 + стоп.
В отчёт (gate_report.md) попадают ТОЛЬКО drift и вердикт — не вопросы и не ответы сета.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.retriever import load_kb, Index            # noqa: E402
from src.answers import answer_query                # noqa: E402
from src.log_jsonl import log_event                 # noqa: E402

SET40_MEAN = 99.75  # measured v1.3, eval/scores_v1_3.json (обновлять при новом прогоне сета)
BLIND_LOG = ROOT / "logs" / "blind_run.jsonl"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("blind_path")
    ap.add_argument("--scores", help="JSON {id: {score, critical?}} — баллы ревьюера")
    args = ap.parse_args()

    data = json.loads(Path(args.blind_path).read_text(encoding="utf-8"))
    cases = [{"id": f"B{i+1:02d}", "q": s} if isinstance(s, str) else s
             for i, s in enumerate(data)]
    for i, c in enumerate(cases):
        c.setdefault("id", f"B{i+1:02d}")

    kb = load_kb()
    idx = Index(kb)
    if BLIND_LOG.exists():
        BLIND_LOG.unlink()
    results = []
    for c in cases:
        res = answer_query(c["q"], kb, idx)
        log_event(c["q"], ",".join(res["articles"]) or None, res["score"],
                  res["answer"], res["kind"], path=BLIND_LOG)
        results.append({"id": c["id"], "kind": res["kind"], "articles": res["articles"],
                        "score": round(res["score"], 2), "answer": res["answer"],
                        "expected": c.get("kb", [])})
        print(f"--- {c['id']} [{res['kind']}] art={','.join(res['articles']) or '—'} "
              f"sc={res['score']:.2f} exp={','.join(c.get('kb', [])) or '—'}")
        print(res["answer"])
        print()

    if args.scores:
        sc = json.loads(Path(args.scores).read_text(encoding="utf-8"))
        vals = [sc[r["id"]]["score"] for r in results if r["id"] in sc]
        crit = sum(1 for r in results if sc.get(r["id"], {}).get("critical"))
        mean = sum(vals) / len(vals) if vals else 0.0
        drift = abs(mean - SET40_MEAN)
        band = 15 if drift <= 5 else (8 if drift <= 10 else 0)
        stop = drift > 10
        print(f"n={len(vals)} mean_blind={mean:.2f} drift={drift:.2f} "
              f"blind_component={band}/15 criticals={crit} stop={stop}")
        print("В отчёт: только drift + вердикт. Сет/ответы в репо не коммитить.")


if __name__ == "__main__":
    main()
