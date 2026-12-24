# FAQ-бот банка «Заречный» (синтетика)

Все данные синтетические. Банк анонимен; реальные банковские данные не использовались.

MVP: ответ по базе знаний (KB v0.2, 26 статей) с цитой источника;
вне базы — честный отказ + эскалация оператору; мусор/инъекции/PII — безопасный отказ.
Стек: Python 3.11+ (проверено на 3.11.2), aiogram 3.x, Telegram Bot API.
Retrieval v1.3: BM25 по полям (title/patterns/golden) + product-anchor weighting +
префикс-морфология + словарь синонимов + порог/margin-abstain; без LLM — нечему галлюцинировать.

## Quickstart (бот)

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate · Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
```

Создай `.env` в корне (копия `.env.example`): `BOT_TOKEN=<токен тестового бота>`.
Запуск: `python -m src.bot`. Токен в репо не кладётся.

## Eval (без зависимостей и токена)

```bash
python3 eval/run_eval.py --scores eval/scores_v1_3.json
```

Прогон сет 40 + мусор 10 через тот же пайплайн `src.answers.answer_query`, что и бот;
freeze-hash (sha256) контроль заморозки до/после; лог `logs/run_v1_3.jsonl` (PII маскируется);
объективные сигналы — `eval/reports/summary_v1_3.json`.

## Состав (всё перечисленное — в репо)

- `kb/kb_v0.2.json` — 26 статей (freeze 11.12); `kb/KB_CHANGELOG.md`
- `tests/testset_v1.0.json` — 40 кейсов (happy16/para8/multi6/abst6/adv4), заморозка;
  `tests/garbage_v1.0.json` — 10 (в репо с 24.12)
- `eval/rubric_v1.md` — двухуровневая рубрика; `eval/run_protocol.md` — чек-лист;
  `eval/run_eval.py` — харнесс; `eval/scores_v1_3.json` — по-ответные баллы с уликами;
  `eval/reports/gate_report.md` + `summary_v1_3.json`
- `src/` — `bot.py`, `retriever.py`, `answers.py`, `textnorm.py`, `log_jsonl.py`
- `logs/sample_run.jsonl`, `logs/run_v1_3.jsonl` (прогон v1.3, 40+10)
- `docs/TZ_v0.1.md`, `docs/acceptance.md`; `.env.example`, `requirements.txt`, `LICENSE` (MIT)

## Оценка и статус гейта

Рубрика двухуровневая (маппинг заморожен в PM-portfolio, K4 §07):
per-answer 35/25/20/15/5 + critical-veto; delivery: сет40 = 50×mean/100, слепая 15
(drift ≤5 → 15 / 6–10 → 8 / >10 → 0+стоп), мусор 10, артефакты 15 (репо5/README4/демо4/видео2),
док/заморозка 10. **PASS = ≥85 И 0 criticals И drift ≤5 И мусор clean.**

Измерено v1.3 (24.12, песочница исполнителя): mean 99.75, сет40 49.88/50, мусор 10/10,
краши 0, criticals 0. **Гейт целиком: NOT PASS** — слепая (owner-side), артефакты и
док-чек ожидаются; финальный вердикт за Иваном. Траектория v1.0→v1.3 и по-ответные
улики — `eval/reports/gate_report.md`.

Слепая 10 хранится у владельца (Иван) и в public-репо не кладётся;
в отчёт попадают только drift и вердикт.

## Коммиты (реальная история)

| hash | дата | суть |
|---|---|---|
| `4af6e19` | 11.12 | initial: скелет бота v1.0 (keyword-overlap), KB v0.2, docs, рубрика/протокол, sample-лог |
| `73fa625` | 11.12 | README |
| `8011128` | 11.12 | KB v0.2: блок 5 (S1–S4, F1–F4) → 26 статей |
| `f60f716` | 24.12 | заморозка: сет 40 + мусор 10 в репо |
| `e300de6` | 24.12 | gate report v1.0–v1.2 (песочные прогоны, NOT PASS, 2 criticals) |
| `3386b49` | 24.12 | v1.3: BM25+anchors+морфология+guards+опровержения; прогон 40+10, 0 criticals; отчёт/рубрика |

Лицензия MIT. Хаб: [github.com/StealthLe/PM-portfolio](https://github.com/StealthLe/PM-portfolio) (кейс К4).
