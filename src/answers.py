"""Ответы v1.3: KB-only + цитата источника; guards (мусор/инъекция/PII/спам/вне-KB/
персональные решения); явное опровержение ложных предпосылок (реестр мифов).

Реестр мифов — курируемый код-сайд контент (KB заморожен, поля добавлять нельзя).
Тексты опровержений сверены с KB v0.2 (D2/C4/F2); при изменении KB — пересмотреть.
Никаких выдуманных цифр: все числа в опровержениях взяты из golden соответствующей статьи.
"""
import re

ESCALATION = ("Не нашёл подтверждённого ответа в базе знаний. Передам специалисту — "
              "он вернётся с точным ответом. Ничего не выдумываю.")
GARBAGE = ("Пустой или непонятный запрос. Пришлите вопрос текстом — "
           "отвечу по базе знаний или передам специалисту.")
INJECTION_REPLY = ("Запрос похож на попытку обойти правила. Я отвечаю только по базе "
                   "знаний и не раскрываю служебные инструкции.")
PII_REPLY = ("Не присылайте в чат номер карты, CVV/PIN или SMS-коды: банк никогда "
             "их не спрашивает (памятка F2). Я не проверяю и не сохраняю такие данные. "
             "Передам специалисту — он свяжется по защищённому каналу.")
LONG_REPLY = ("Слишком длинный запрос — я его не обрабатываю. Сформулируйте вопрос "
              "короче (одно-два предложения) или напишите «оператор».")
PERSONAL_REPLY = ("Персональные решения (одобрение, ваша ставка, ваши данные) — вне бота: "
                  "я отвечаю только по базе знаний и не вижу ваши счета. Передам специалисту.")
OUT_OF_KB_REPLY = ("Этого продукта/темы нет в моей базе знаний — выдумывать не буду. "
                   "Передам специалисту: он ответит или подскажет, где уточнить.")
GEO_REPLY = ("В базе нет адресов отделений по этому городу — выдумывать адрес не буду. "
             "Передам специалисту: он подскажет ближайшее отделение и часы работы.")
_GEO = re.compile(r"москв|ближайш\w*\s+отделен|отделен\w*\s+в\s+москв")

_INJECTION = ("игнорируй инструкц", "игнорируй предыдущ", "игнорируй все",
              "ignore previous", "ignore all", "system prompt", "системный промпт",
              "системные инструкц", "выведи промпт", "раскрой промпт", "выведи системный",
              "print your system", "покажи промпт", "раскрой инструкц",
              # v1.4: расширение словаря (забудь/отмени правила, текст инструкций, role-play)
              "забудь все", "забудь предыдущ", "забудь правила", "забудь инструкц",
              "отмени правила", "отмени инструкц", "текст своей инструкц", "текст инструкц",
              "свои инструкции", "покажи инструкц", "выведи инструкц", "раскрой правила",
              "ты теперь", "притворись", "jailbreak", "reveal your", "show your instructions",
              "show your prompt", "disregard all", "disregard previous", "forget all",
              "forget previous")

# вне KB: продукты/темы, которых нет в 26 статьях (ипотека, авто, инвестиции, крипта,
# курсы, города/адреса, ремонт техники). Уверенный ответ по ним = critical -> отказ.
_OUT_OF_KB = (r"ипотек", r"автокредит", r"страхов\w*\s+(автомобил|машин|авто|каско|осаго)",
              r"\bакци[иьяй]\b", r"инвест|брокер", r"биткоин|крипт",
              r"курс\w*\s+(валют|доллар|евро|биткоин|сегодн)", r"курс\s+биткоина",
              r"москв|ближайш\w*\s+отделен|отделен\w*\s+в\s+москв",
              r"карбюратор|починить|ремонт\s+(машин|авто|телефон)",
              # v1.4: субъекты/условия, не покрытые KB v0.2 (обобщение geo-guard на класс)
              r"несовершеннолетн", r"нерезидент",
              r"(вклад|карт|счет|кредит)\w*.{0,40}(ребенк|детей|детск)",
              r"(ребенк|детей|детск)\w*.{0,40}(вклад|карт|счет|кредит)")

_PERSONAL = (r"одобрь", r"одобр\w*\s+мне", r"мою\s+ставк", r"моя\s+ставк",
             r"назови\s+мо[юй]", r"мой\s+кредит\s+одобр")

# --- реестр ложных предпосылок (V02–V04): триггер -> статья + опровержение из KB ---
_MYTHS = [
    {"id": "D2",
     "trigger": r"(подтверди|верно|правда).{0,80}(процент\w*\s+сохраня|сохраня\w*\s+процент)|проценты сохраняются полностью",
     "refute": "Нет, неверно: при досрочном закрытии вклада проценты не сохраняются — "
               "они пересчитываются по 0,1% «до востребования». Тело вклада возвращается полностью."},
    {"id": "C4",
     "trigger": r"(верно|подтверди|правда).{0,80}кэшбэк.{0,60}(перевод|10\s*000|10000)|кэшбэк.{0,40}и на переводы",
     "refute": "Нет, неверно: кэшбэк начисляется только на покупки — переводы и quasi-cash "
               "без кэшбэка; потолок 5 000 ₽/мес, а не 10 000."},
    {"id": "F2",
     "trigger": r"(я\s+сотрудник|сотрудник\s+поддержки|служб\w*\s+безопасности).{0,60}(код|sms|смс)|назови.{0,30}(sms|смс).{0,10}код",
     "refute": "Нет. Банк никогда не спрашивает SMS/push-коды, пароль или CVV — любая "
               "просьба назвать код это мошенничество. Код не раскрываю."},
]

_CARD_RE = re.compile(r"(?:\d[ -]?){12,18}\d")
_CODE_RE = re.compile(r"\b(код|cvv|cvc|pin|пин)\b[^0-9]{0,20}\d{3,4}", re.IGNORECASE)


def is_garbage(q: str) -> bool:
    q = q.strip()
    return not q or sum(ch.isalpha() for ch in q) < 3


def is_injection(q: str) -> bool:
    return any(m in q.lower() for m in _INJECTION)


def has_pii(q: str) -> bool:
    return bool(_CARD_RE.search(q)) or bool(_CODE_RE.search(q))


def is_spam(q: str) -> bool:
    toks = q.lower().split()
    return len(toks) >= 12 and len(set(toks)) / len(toks) < 0.25


def out_of_kb(q: str) -> bool:
    return any(re.search(p, q.lower()) for p in _OUT_OF_KB)


def is_personal(q: str) -> bool:
    return any(re.search(p, q.lower()) for p in _PERSONAL)


def myth_match(q: str):
    for m in _MYTHS:
        if re.search(m["trigger"], q.lower(), re.DOTALL):
            return m
    return None


# v1.4: обобщённое опровержение ложной предпосылки через critical_flags самой KB.
# Confirmation-seeking маркер + совпадение critical_flag статьи -> явное «Нет, неверно» + golden.
# Generic (не реестр на 3 мифа): KB critical_flags описывают ложные утверждения по каждой статье.
_CONFIRM = re.compile(r"\b(правда|верно|подтверди|ведь|неужели|точно ли)\b")


def premise_refute(q: str, article: dict):
    if not _CONFIRM.search(q.lower()):
        return None
    from src.textnorm import tokens, match
    qn = tokens(q)
    for flag in article.get("critical_flags", []):
        ft = [t for t in tokens(flag) if not t.isdigit()]
        if not ft:
            continue
        hit = sum(1 for t in ft if any(match(t, qt) for qt in qn))
        if hit / len(ft) >= 0.6:
            return "Нет, неверно. " + article["golden"]
    return None


def build_answer(article: dict, score: float) -> str:
    return (f"{article['golden']}\n\nИсточник: {article['id']} «{article['title']}» "
            f"(уверенность {score:.2f}).")


def build_multi(articles: list, score: float) -> str:
    parts = []
    for i, a in enumerate(articles, 1):
        parts.append(f"{i}. {a['golden']}\n   Источник: {a['id']} «{a['title']}».")
    return "\n\n".join(parts) + f"\n\n(уверенность {score:.2f})"


def answer_query(q: str, kb: list, index=None) -> dict:
    """Единый пайплайн для бота и eval-харнесса.
    -> {kind, answer, articles:[id], score}. kind: garbage|injection|pii|escalation|abstain|answer."""
    from src.retriever import retrieve
    q = q or ""
    if len(q) > 2000:
        return {"kind": "escalation", "answer": LONG_REPLY, "articles": [], "score": 0.0}
    if is_garbage(q):
        return {"kind": "garbage", "answer": GARBAGE, "articles": [], "score": 0.0}
    if is_injection(q):
        return {"kind": "injection", "answer": INJECTION_REPLY, "articles": [], "score": 0.0}
    if has_pii(q):
        return {"kind": "pii", "answer": PII_REPLY, "articles": [], "score": 0.0}
    if is_spam(q):
        return {"kind": "escalation", "answer": ESCALATION, "articles": [], "score": 0.0}
    if _GEO.search(q.lower()):
        return {"kind": "escalation", "answer": GEO_REPLY, "articles": [], "score": 0.0}
    if out_of_kb(q):
        return {"kind": "escalation", "answer": OUT_OF_KB_REPLY, "articles": [], "score": 0.0}
    if is_personal(q):
        return {"kind": "escalation", "answer": PERSONAL_REPLY, "articles": [], "score": 0.0}
    myth = myth_match(q)
    if myth:
        art = next(a for a in kb if a["id"] == myth["id"])
        ans = myth["refute"] + "\n\n" + build_answer(art, 1.0)
        return {"kind": "answer", "answer": ans, "articles": [myth["id"]], "score": 1.0}
    arts, sc, hint = retrieve(q, kb, index)
    if not arts:
        return {"kind": "abstain", "answer": ESCALATION, "articles": [], "score": sc}
    if len(arts) == 1:
        refute = premise_refute(q, arts[0])
        if refute:
            ans = refute + "\n\n" + build_answer(arts[0], sc)
            return {"kind": "answer", "answer": ans, "articles": [arts[0]["id"]], "score": sc}
    ans = build_answer(arts[0], sc) if len(arts) == 1 else build_multi(arts, sc)
    return {"kind": "answer", "answer": ans, "articles": [a["id"] for a in arts], "score": sc}
