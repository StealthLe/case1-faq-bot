"""aiogram 3.x entrypoint. Запуск из корня: python -m src.bot. Токен в .env BOT_TOKEN.
Логика ответа — единый пайплайн src.answers.answer_query (тот же, что в eval-харнессе)."""
import asyncio, os
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message
from dotenv import load_dotenv
from src.retriever import load_kb, Index
from src.answers import answer_query, ESCALATION
from src.log_jsonl import log_event

load_dotenv()
dp = Dispatcher()
KB = load_kb()
INDEX = Index(KB)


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
    res = answer_query(q, KB, INDEX)
    log_event(q, ",".join(res["articles"]) or None, res["score"], res["answer"], res["kind"])
    await m.answer(res["answer"])


async def main():
    bot = Bot(os.environ["BOT_TOKEN"])
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
