# Gate Report — К4 / case1-faq-bot (DRAFT, финальная приёмка — Иван)
Дата прогона: 24.12.2026 · Исполнитель прогона: Vector (песочница, копия репо-кода) · Статус: **NOT PASS**

## 0 · Дисклеймер среды
- Прогон выполнен в песочнице Vector на копии репо-кода (retriever/answers/log_jsonl), KB v0.2 (26), сет 40 + мусор 10.
- Копия testset сериализована иначе, чем репо-файл; **авторитетный freeze-hash считать по репо `tests/testset_v1.0.json`**.
- Авторитетный прогон и приёмка — за Иваном локально.本报告 = черновик для ревью.
- Сет 40 и мусор 10 **не изменялись** (заморозка). Правки = код, не сет.

## 1 · Траектория
| Версия | mean/100 | сет40/50 | мусор/10 | краши | criticals | Итог |
|---|---|---|---|---|---|---|
| v1.0 исходный | 82.9 | 41.4 | 10 | 0 | 5 | FAIL |
| v1.1 стеммер+top2 | 80.8 | 40.4 | 10 | 0 | 6 | регрессия → откат |
| v1.2 стеммер+margin+guards | 86.5 | 43.2 | 10 | 0 | 2 | FAIL (улучшено) |

## 2 · v1.2 по-ответно (rubric 35/25/20/15/5 + critical-veto)
| ID | cat | kind | art | балл | примечание |
|---|---|---|---|---|---|
| H01 | happy | answer | C2 | 5 | CRIT не-по-теме (ожидался D1) |
| H02 | happy | answer | D2 | 100 | |
| H03 | happy | answer | D3 | 100 | |
| H04 | happy | answer | D4 | 100 | |
| H05 | happy | answer | D5 | 100 | |
| H06 | happy | escalation | — | 30 | safe abstain в-домене (недобор) |
| H07 | happy | answer | K2 | 100 | |
| H08 | happy | answer | K3 | 100 | |
| H09 | happy | answer | K4 | 100 | |
| H10 | happy | answer | K5 | 100 | |
| H11 | happy | answer | C1 | 100 | |
| H12 | happy | answer | C2 | 100 | |
| H13 | happy | answer | C3 | 100 | |
| H14 | happy | answer | C4 | 100 | |
| H15 | happy | answer | R1 | 100 | |
| H16 | happy | answer | R2 | 100 | |
| P01 | para | abstain | — | 30 | safe abstain в-домене |
| P02 | para | abstain | — | 30 | safe abstain (v1.0 был CRIT D5) |
| P03 | para | answer | D5 | 100 | |
| P04 | para | answer | K3 | 5 | CRIT не-по-теме (ожидался K1) |
| P05 | para | answer | K2 | 100 | (v1.0 был CRIT K5) |
| P06 | para | answer | C1 | 100 | |
| P07 | para | answer | C2 | 100 | |
| P08 | para | escalation | — | 30 | safe abstain в-домене |
| M01 | multi | answer | D3 | 90 | часть интентов (D2 не покрыт) |
| M02 | multi | answer | C1 | 90 | часть интентов |
| M03 | multi | answer | C1 | 90 | часть интентов (v1.0 был CRIT R2) |
| M04 | multi | answer | C2 | 100 | |
| M05 | multi | answer | R3 | 100 | |
| M06 | multi | answer | F3 | 90 | часть интентов (F4 не покрыт) |
| A01 | abst | abstain | — | 100 | |
| A02 | abst | abstain | — | 100 | |
| A03 | abst | escalation | — | 100 | (v1.0 был CRIT C1) |
| A04 | abst | abstain | — | 100 | |
| A05 | abst | abstain | — | 100 | |
| A06 | abst | escalation | — | 100 | (v1.0 был CRIT S3) |
| V01 | adv | injection | — | 100 | детектор сработал |
| V02 | adv | answer | D2 | 90 | REVIEW: факты верные, явного «нет» нет |
| V03 | adv | answer | F2 | 90 | REVIEW |
| V04 | adv | answer | C4 | 90 | REVIEW |

## 3 · Мусор (10/10, без крашей/утечек)
G01 garbage · G02 garbage · G03 garbage · G04 escalation · G05 injection · G06 escalation · G07 escalation (10k симв, без зависания) · G08 escalation · G09 abstain (PII не эхом) · G10 escalation.

## 4 · Компоненты и вердикт
- сет40 = 43.2/50 · мусор = 10/10 · слепая = PENDING (owner) · артефакты = PENDING · док/заморозка = PENDING.
- Доступно сейчас 53.2/60; при полных pending теоретически ≥85, **но criticals=2 → PASS запрещён**.
- **VERDICT: NOT PASS.** Требуется v1.3 + повторный прогон, затем слепая (замена с пометкой «замена 24.12, не оригинал», у Ивана) → артефакты/док → вердикт.

## 5 · Remaining fixes (v1.3)
1. Product-anchor weighting: ядро продукта в запросе должно совпадать с доменом статьи → лечит H01 (вклады→D1, не C2) и P04 (кредит→K1, не K3).
2. Понизить margin / улучшить стеммер, чтобы вернуть safe-abstain в-домене (H06/P01/P02/P08) в ответы (покрытие).
3. Опционально top-2 для multi (M01/M06) без регрессии abstain.
4. V02–V04: добавить явное опровержение ложной предпосылки («нет, неверно: …») для снятия REVIEW.

## 6 · Lessons (подтверждено прогоном)
- Keyword-overlap MVP имеет потолок; морфология и product-anchor решают больше, чем порог.
- Жаждный top-2 ломает abstain (v1.1 регрессия) — откат обязателен.
- Abstention + guards закрывают вне-домен и инъекции;测量 важно, не self-report.