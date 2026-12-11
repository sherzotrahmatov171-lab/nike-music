from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

from bot.config import Config

router = Router()


def build_popular_artists_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🔥 Miyagi & Andy Panda",
                    callback_data="artist:Miyagi & Andy Panda",
                ),
                InlineKeyboardButton(
                    text="🎧 Xcho",
                    callback_data="artist:Xcho",
                ),
            ],
            [
                InlineKeyboardButton(
                    text="🎤 HammAli & Navai",
                    callback_data="artist:HammAli & Navai",
                ),
                InlineKeyboardButton(
                    text="🎶 Jah Khalib",
                    callback_data="artist:Jah Khalib",
                ),
            ],
            [
                InlineKeyboardButton(
                    text="🇺🇿 Konsta",
                    callback_data="artist:Konsta",
                ),
                InlineKeyboardButton(
                    text="🌟 Shoxrux",
                    callback_data="artist:Shoxrux",
                ),
            ],
            [
                InlineKeyboardButton(
                    text="🇺🇿 O'zbek xitlari",
                    callback_data="artist:Ozbekcha xit qoshiqlar 2025",
                ),
                InlineKeyboardButton(
                    text="🌍 Jahon xitlari",
                    callback_data="artist:Top Global Hits 2025",
                ),
            ],
        ]
    )

HELP_TEXT = (
    "🎶 <b>Musiqa va Media Bot</b>\n\n"
    "Nimalar qila olaman:\n"
    "1️⃣ <b>Qo'shiqlarni tinglash:</b> Qo'shiq nomini yoki bir-ikki kuplet/so'zini yozing — "
    "xohlagan qo'shiqni yoki <b>hammasini</b> birdaniga MP3 qilib tinglashingiz mumkin.\n"
    "2️⃣ <b>Konsert rejimi:</b> Qo'shiq ostidagi <b>«🏟 Konsert rejimi»</b> tugmasini bosing "
    "yoki <code>/konsert</code> (<code>konsert</code>) yozing.\n"
    "3️⃣ <b>Sekinlashgan rejim (Slowed):</b> <b>«🐢 Sekinlashgan»</b> tugmasini bosing "
    "yoki <code>/sekin</code> / <code>/slowed</code> yozing.\n"
    "4️⃣ <b>Krug (dumaloq video):</b> <b>«🔵 Krug qilish»</b> tugmasini bosing "
    "yoki <code>/krug</code> (<code>kruk</code>) yozing.\n"
    "5️⃣ <b>Golos (ovozli xabar):</b> <b>«🎤 Golos qilish»</b> tugmasini bosing "
    "yoki <code>/golos</code> (<code>goles</code>) yozing.\n"
    "6️⃣ <b>YouTube va Instagram:</b> Havola (link) tashlang — videoni yuklab, "
    "<b>Krug</b>, <b>Golos</b>, <b>Konsert</b>, <b>Slowed</b> yoki <b>MP3</b> qilib beraman!"
)


@router.message(CommandStart())
async def cmd_start(message: Message, config: Config) -> None:
    if not message.from_user:
        return

    await message.answer(
        f"Assalomu alaykum, <b>{message.from_user.first_name}</b>!\n\n{HELP_TEXT}",
        reply_markup=build_popular_artists_keyboard(),
        parse_mode="HTML",
    )


@router.message(Command("help", "top"))
async def cmd_help(message: Message, config: Config) -> None:
    if not message.from_user:
        return
    await message.answer(
        HELP_TEXT,
        reply_markup=build_popular_artists_keyboard(),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "check_subscription")
async def cb_check_subscription(callback: CallbackQuery, config: Config) -> None:
    if not callback.from_user or not callback.message:
        return
    await callback.answer("Obuna talab qilinmaydi ✅", show_alert=False)
    await callback.message.edit_text(
        HELP_TEXT,
        reply_markup=build_popular_artists_keyboard(),
        parse_mode="HTML",
    )
