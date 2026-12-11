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
from bot.services.subscription import (
    build_subscription_keyboard,
    is_user_subscribed,
    subscription_required_text,
)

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
                    text="🌍 Jahon xitlari (Top Hits)",
                    callback_data="artist:Top Global Hits 2025",
                ),
            ],
        ]
    )

HELP_TEXT = (
    "🎶 <b>Musiqa va Media Bot</b>\n\n"
    "Nimalar qila olaman:\n"
    "1️⃣ <b>Qo'shiq topish:</b> Qo'shiq nomini yoki bir-ikki kuplet/so'zini yozing — "
    "men sizga qo'shiqni topib MP3 qilib beraman.\n"
    "2️⃣ <b>YouTube va Instagram:</b> YouTube yoki Instagram havolasini (link) tashlang — "
    "videoni yuklab beraman, xohlasangiz darhol <b>Krug</b>, <b>Golos</b> yoki <b>MP3</b> qilib beraman.\n"
    "3️⃣ <b>Krug (dumaloq video):</b> Qo'shiq yoki videoga reply qilib <code>kruk</code> / "
    "<code>krug</code> deb yozing, yoki <code>/krug</code> kamandasini ishlating.\n"
    "4️⃣ <b>Golos (ovozli xabar):</b> Qo'shiq yoki videoga reply qilib <code>goles</code> / "
    "<code>golos</code> deb yozing, yoki <code>/golos</code> kamandasini ishlating.\n\n"
    "💡 Shuningdek, qo'shiq yoki video yuborsangiz, ostidagi tugmalar orqali ham "
    "bir bosishda <b>Krug</b> yoki <b>Golos</b> qilishingiz mumkin!"
)


@router.message(CommandStart())
async def cmd_start(message: Message, config: Config) -> None:
    if not message.from_user:
        return
    subscribed = await is_user_subscribed(
        message.bot, message.from_user.id, config
    )
    if not subscribed:
        await message.answer(
            subscription_required_text(config),
            reply_markup=build_subscription_keyboard(config),
            parse_mode="HTML",
        )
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
    if not await is_user_subscribed(message.bot, message.from_user.id, config):
        await message.answer(
            subscription_required_text(config),
            reply_markup=build_subscription_keyboard(config),
            parse_mode="HTML",
        )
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
    subscribed = await is_user_subscribed(
        callback.bot, callback.from_user.id, config
    )
    if subscribed:
        await callback.answer("Obuna tasdiqlandi! ✅", show_alert=False)
        await callback.message.edit_text(
            f"✅ Obuna tasdiqlandi!\n\n{HELP_TEXT}",
            reply_markup=build_popular_artists_keyboard(),
            parse_mode="HTML",
        )
    else:
        await callback.answer(
            "Siz hali obuna bo'lmagansiz! Avval obuna bo'ling.",
            show_alert=True,
        )
