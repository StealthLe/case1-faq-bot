"""MVP retrieval: keyword overlap + порог. Без LLM — нечему галлюцинировать."""
import json, re, unicodedata
from pathlib import Path

KB_PATH = Path(__file__).resolve().parent.parent / "kb" / "kb_v0.2.json"
THRESHOLD = 0.34  # калибруется на первом прогоне; ниже -> abstain


def _norm(s: str) -> list:
    s = unicodedata.normalize("NFKC", s).lower()
    s = re.sub(r"[^a-zа-яё0-9\s]", " ", s)
    return [w for w in s.split() if len(w) > 2]


def load_kb() -> list:
    return json.loads(KB_PATH.read_text(encoding="utf-8"))


def score(query: str, article: dict) -> float:
    q = set(_norm(query))
    if not q:
        return 0.0
    keys = set(_norm(article["title"] + " " + " ".join(article["patterns"]) + " " + article["golden"]))
    return len(q & keys) / len(q)


def retrieve(query: str, kb: list):
    best_score, best = 0.0, None
    for a in kb:
        s = score(query, a)
        if s > best_score:
            best_score, best = s, a
    if best_score < THRESHOLD:
        return None, best_score
    return best, best_score
