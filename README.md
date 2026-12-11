# FAQ-бот банка «Заречный» (синтетика)
Все данные синтетические. Реальные банковские данные не использовались.

MVP: ответ по базе знаний (KB v0.2, 26 статей) с цитой источника;
вне базы — честный отказ + эскалация оператору; мусор/инъекции — безопасный отказ.
Стек: Python 3.15, aiogram 3.x, Telegram Bot API. Retrieval: keyword-overlap + порог (без LLM).

## Quickstart
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```
Создай `.env` в корне (копия `.env.example`):
```
BOT_TOKEN=<токен тестового бота>
```
Запуск:
```bash
python -m src.bot
```

## Состав
kb/kb_v0.2.json — 26 статей; kb/KB_CHANGELOG.md
tests/testset_v1.0.json — 40 кейсов, заморозка 11.12 (c5)
eval/rubric_v1.md, eval/run_protocol.md, eval/reports/
src/ — bot/retriever/answers/log_jsonl; logs/sample_run.jsonl
docs/TZ_v0.1.md, docs/acceptance.md

## Оценка
Рубрика 100 (35/25/20/15/5) + critical-veto.
Гейт 12.12: >=85 + 0 criticals + мусор-ввод без краша + коммиты/README + слепая 10 (дрейф <=5).

## Коммиты
c1 init · c2 kb · c3 retrieval+abstain · c4 bot+log · c5 freeze · c6 run1+fixes · c7 gate (tag v1.0-gate)
Лицензия MIT. Хаб: github.com/StealthLe/AI-portfolio
