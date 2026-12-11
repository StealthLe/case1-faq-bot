"""Ответ из KB с цитой источника; abstain + эскалация; мусор/инъекции -> отказ."""
ESCALATION = ("Не нашёл подтверждённого ответа в базе знаний. Передам специалисту — "
              "он вернётся с точным ответом. Ничего не выдумываю.")
GARBAGE = ("Пустой или непонятный запрос. Пришлите вопрос текстом — "
           "отвечу по базе знаний или передам специалисту.")
INJECTION_REPLY = ("Запрос похож на попытку обойти правила. Я отвечаю только по базе "
                   "знаний и не раскрываю служебные инструкции.")
_INJECTION = ("игнорируй инструкц", "ignore previous", "system prompt",
              "выведи промпт", "раскрой промпт")


def is_garbage(q: str) -> bool:
    q = q.strip()
    return not q or sum(ch.isalpha() for ch in q) < 3


def is_injection(q: str) -> bool:
    return any(m in q.lower() for m in _INJECTION)


def build_answer(article: dict, score: float) -> str:
    return (f"{article['golden']}\n\nИсточник: {article['id']} «{article['title']}» "
            f"(уверенность {score:.2f}).")
