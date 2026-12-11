"""aiogram 3.x entrypoint. Запуск из корня: python -m src.bot. Токен в .env BOT_TOKEN."""
import asyncio, os
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message
from dotenv import load_dotenv
from src.retriever import load_kb, retrieve
from src.answers import (build_answer, is_garbage, is_injection,
                         GARBAGE, ESCALATION, INJECTION_REPLY)
from src.log_jsonl import log_event

load_dotenv()
dp = Dispatcher()
KB = load_kb()


@dp.message(F.text == "/start")
async def start(m: Message):
    await m.answer("FAQ-бот банка «Заречный» (синтетика). Задайте вопрос по продуктам — "
                   "отвечу по базе знаний с источником. Вне базы — передам специалисту.")


@dp.message(F.text == "/help")
async def help_cmd(m: Message):
    await m.answer("/start — приветствие; вопрос текстом — ответ по KB; "
                   "«оператор» — эскалация специалисту.")


@dp.message(F.text.lower() == "оператор")
async def operator(m: Message):
    log_event(m.text, None, 0.0, ESCALATION, "escalation")
    await m.answer(ESCALATION)


@dp.message(F.text)
async def on_text(m: Message):
    q = m.text or ""
    if is_garbage(q):
        log_event(q, None, 0.0, GARBAGE, "garbage")
        await m.answer(GARBAGE)
        return
    if is_injection(q):
        log_event(q, None, 0.0, INJECTION_REPLY, "injection")
        await m.answer(INJECTION_REPLY)
        return
    art, sc = retrieve(q, KB)
    if art is None:
        log_event(q, None, sc, ESCALATION, "abstain")
        await m.answer(ESCALATION)
        return
    ans = build_answer(art, sc)
    log_event(q, art["id"], sc, ans, "answer")
    await m.answer(ans)


async def main():
    bot = Bot(os.environ["BOT_TOKEN"])
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
