"""JSONL-лог v1.3. PII-маскирование: последовательности 12+ цифр (номера карт)
и 3–4-значные коды рядом со словами код/CVV/PIN не попадают в лог открытым текстом."""
import json
import datetime
import re
from pathlib import Path

LOG = Path(__file__).resolve().parent.parent / "logs" / "run.jsonl"

_CARD_RE = re.compile(r"(?:\d[ -]?){12,18}\d")
_CODE_RE = re.compile(r"(\b(?:код|cvv|cvc|pin|пин)\b[^0-9]{0,20})(\d{3,4})", re.IGNORECASE)


def mask_pii(s: str) -> str:
    s = _CARD_RE.sub("[CARD MASKED]", s)
    s = _CODE_RE.sub(r"\1[MASKED]", s)
    return s


def log_event(query, article_id, score, answer, kind, path: Path = LOG):
    path.parent.mkdir(parents=True, exist_ok=True)
    rec = {"ts": datetime.datetime.now(datetime.timezone.utc).isoformat(),
           "query": mask_pii(query), "article": article_id, "score": round(score, 3),
           "kind": kind, "answer": mask_pii(answer)}
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
