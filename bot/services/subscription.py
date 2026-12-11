from __future__ import annotations

import logging
from aiogram import Bot
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from bot.config import Config

logger = logging.getLogger(__name__)

ALLOWED_STATUSES = {"member", "administrator", "creator"}


async def is_user_subscribed(bot: Bot, user_id: int, config: Config) -> bool:
    """Majburiy obuna o'chirilgan: barcha foydalanuvchilarga ruxsat beriladi."""
    return True


def build_subscription_keyboard(config: Config) -> InlineKeyboardMarkup:
    """Majburiy obuna tugmalarini yaratadi."""
    buttons: list[list[InlineKeyboardButton]] = []
    if config.required_channel_url:
        buttons.append(
            [
                InlineKeyboardButton(
                    text=f"📢 {config.required_channel_title}",
                    url=config.required_channel_url,
                )
            ]
        )
    buttons.append(
        [
            InlineKeyboardButton(
                text="✅ Obuna bo'ldim (Tekshirish)",
                callback_data="check_subscription",
            )
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def subscription_required_text(config: Config) -> str:
    return (
        f"❗️ Botdan foydalanish uchun quyidagi kanal/foydalanuvchiga obuna bo'lishingiz shart:\n\n"
        f"👤 <b>{config.required_channel_title}</b>\n\n"
        f"Obuna bo'lgach, <b>«✅ Obuna bo'ldim (Tekshirish)»</b> tugmasini bosing."
    )
