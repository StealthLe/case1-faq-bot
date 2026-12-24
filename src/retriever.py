"""Retrieval v1.3: BM25 по полям (title x3 / patterns x2 / golden x1) +
префикс-морфология + pattern-бонус + product-anchor weighting + margin-abstain.

Без LLM и без внешних зависимостей — нечему галлюцинировать.
Абстенция: top1 < THRESHOLD -> отказ; конфликт доменов при близких top1/top2 -> отказ.
Top-2 — консервативный: только multi-маркер И (тот же домен ИЛИ явный второй якорь),
порог для второго не ниже основного. Жаждный top-2 (v1.1) ломал abstain — не повторяем.
"""
import json
import math
import re
from pathlib import Path

from src.textnorm import tokenize, tokens, match, anchors

KB_PATH = Path(__file__).resolve().parent.parent / "kb" / "kb_v0.2.json"

THRESHOLD = 6.0        # минимум уверенности для ответа (v1.4: поднят для adversarial-маржи;
                       # на сете 40 минимальный score ответа ~16 — регрессии нет)
MARGIN_CONFLICT = 0.95  # top2/top1 >= этого при РАЗНЫХ доменах -> неоднозначно -> отказ
TOP2_RATIO = 0.62      # второй ответ: score2 >= max(THRESHOLD, TOP2_RATIO*score1)
MULTI_RE = re.compile(r"\bи\b|\bплюс\b|\bтакже\b|\bа еще\b|,", re.IGNORECASE)

K1, B = 1.5, 0.75
FIELD_W = {"title": 3.0, "patterns": 2.0, "golden": 1.0}


def load_kb() -> list:
    return json.loads(KB_PATH.read_text(encoding="utf-8"))


class Index:
    """BM25-индекс по KB. Термы — нормализованные токены (без стеммера-суффиксов);
    морфология — префикс-матчингом на этапе запроса."""

    def __init__(self, kb: list):
        self.kb = kb
        self.docs = []          # [{term: weighted_tf}]
        self.dl = []
        self.df = {}            # term -> doc frequency
        self.title_toks = []
        self.pattern_toks = []  # [[tokens]] на статью
        for a in kb:
            tf = {}
            for field, w in FIELD_W.items():
                val = a[field] if field != "patterns" else " ".join(a["patterns"])
                for t, tw in tokenize(val, expand_weak=False):
                    tf[t] = tf.get(t, 0.0) + w * tw
            self.docs.append(tf)
            self.dl.append(sum(tf.values()))
            for t in tf:
                self.df[t] = self.df.get(t, 0) + 1
            self.title_toks.append(tokens(a["title"]))
            self.pattern_toks.append([tokens(p) for p in a["patterns"]])
        self.N = len(kb)
        self.avgdl = sum(self.dl) / self.N
        self._idf_cache = {}
        self.last_cov = {}      # doc_i -> max покрытие паттерна (n>=2), для multi-гейта

    def _idf(self, term: str) -> float:
        if term not in self._idf_cache:
            df = self.df.get(term, 0)
            self._idf_cache[term] = math.log(1 + (self.N - df + 0.5) / (df + 0.5))
        return self._idf_cache[term]

    def _term_score(self, qt: str, doc_i: int) -> float:
        """Лучший вклад терма запроса по всем термам документа (префикс-морфология)."""
        best = 0.0
        tf_doc = self.docs[doc_i]
        for t, tf in tf_doc.items():
            if match(qt, t):
                idf = self._idf(t)
                s = idf * (tf * (K1 + 1)) / (tf + K1 * (1 - B + B * self.dl[doc_i] / self.avgdl))
                if s > best:
                    best = s
        return best

    def score(self, q_toks: list, doc_i: int, domains: set, subtype, surface: list) -> float:
        a = self.kb[doc_i]
        # 1) BM25: каждый токен запроса contributes один раз (лучший матч), вес синонима учитывается
        seen = {}
        for t, w in q_toks:
            s = self._term_score(t, doc_i) * w
            if s > seen.get(t, 0.0):
                seen[t] = s
        base = sum(seen.values())
        # 2) pattern-бонус: покрытие паттерна токенами запроса (куб покрытия — награда за полный)
        pat_bonus = 0.0
        q_set = [t for t, _ in q_toks]
        q_w = dict(q_toks)
        best_cov = 0.0
        for p_toks in self.pattern_toks[doc_i]:
            if not p_toks:
                continue
            covered = 0.0
            for pt in p_toks:
                best_w = 0.0
                for qt in q_set:
                    if match(qt, pt) and q_w[qt] > best_w:
                        best_w = q_w[qt]
                covered += best_w
            coverage = covered / len(p_toks)
            pat_bonus += (2.0 + 1.2 * len(p_toks)) * coverage ** 3
            if len(p_toks) >= 2 and coverage > best_cov:
                best_cov = coverage
        self.last_cov[doc_i] = best_cov
        pat_bonus = min(pat_bonus, 9.0)
        # 3) product-anchor weighting: домен статьи vs ядро продукта в запросе
        dom = a["id"][0]
        anchor_mult = 1.0
        if domains:
            anchor_mult = 1.3 if dom in domains else 0.55
        if subtype == "credit" and dom == "C":
            anchor_mult *= 1.25 if a["id"] == "C2" else 0.6
        elif subtype == "debit" and dom == "C":
            anchor_mult *= 0.6 if a["id"] == "C2" else 1.1
        # 4) title-anchor бонус: якорный токен попал в заголовок статьи
        title_bonus = 0.0
        for st in surface:
            if any(match(st, tt) for tt in self.title_toks[doc_i]):
                title_bonus = 2.5
                break
        return (base + pat_bonus + title_bonus) * anchor_mult


def retrieve(query: str, kb: list, index: "Index | None" = None):
    """-> (articles:list, score:float, kind_hint:str)
    articles пуст -> abstain. len>1 — консервативный multi-intent."""
    idx = index or Index(kb)
    q_toks = tokenize(query, expand_weak=True)
    if not q_toks:
        return [], 0.0, "abstain"
    domains, subtype, surface = anchors(query)
    scored = sorted(((idx.score(q_toks, i, domains, subtype, surface), i)
                     for i in range(len(kb))), reverse=True)
    s1, i1 = scored[0]
    if s1 < THRESHOLD:
        return [], s1, "abstain"
    s2, i2 = scored[1] if len(scored) > 1 else (0.0, None)
    dom1 = kb[i1]["id"][0]
    dom2 = kb[i2]["id"][0] if i2 is not None else None
    multi = bool(MULTI_RE.search(query))
    anchored_multi = len(domains) >= 2 and multi
    # конфликт доменов при почти равных top1/top2 -> честный отказ (не угадываем).
    # Исключение: легитимный multi-intent с >=2 якорными доменами (обрабатывается ниже).
    if (i2 is not None and dom1 != dom2 and s2 >= MARGIN_CONFLICT * s1
            and not (anchored_multi and dom2 in domains)):
        return [], s1, "abstain"
    arts = [kb[i1]]

    def ok_same_domain(s, i):
        cov = idx.last_cov.get(i, 0.0)
        return s >= max(THRESHOLD, TOP2_RATIO * s1) and (cov >= 0.99 or s >= 0.85 * s1)

    def ok_anchor(s, i):
        cov = idx.last_cov.get(i, 0.0)
        return s >= THRESHOLD * 0.85 and (cov >= 0.5 or s >= 0.85 * s1)

    if multi and i2 is not None:
        if dom1 == dom2 and ok_same_domain(s2, i2):
            arts.append(kb[i2])
        elif anchored_multi:
            # лучшая статья каждого якорного домена (например ЗП-карта + вклады + кредиты);
            # внутри домена приоритет — покрытие паттерна (интент), затем BM25
            best_per_dom = {}
            for s, i in scored:
                d = kb[i]["id"][0]
                if d in domains and d != dom1:
                    key = (idx.last_cov.get(i, 0.0), s)
                    if d not in best_per_dom or key > best_per_dom[d][0]:
                        best_per_dom[d] = (key, s, i)
            for d, (_, s, i) in sorted(best_per_dom.items(), key=lambda kv: -kv[1][1]):
                if ok_anchor(s, i) and len(arts) < 3:
                    arts.append(kb[i])
    return arts, s1, "answer"
