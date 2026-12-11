import json, datetime
from pathlib import Path

LOG = Path(__file__).resolve().parent.parent / "logs" / "run.jsonl"


def log_event(query, article_id, score, answer, kind):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    rec = {"ts": datetime.datetime.now(datetime.timezone.utc).isoformat(),
           "query": query, "article": article_id, "score": round(score, 3),
           "kind": kind, "answer": answer}
    with LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
