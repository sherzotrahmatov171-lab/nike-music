from __future__ import annotations

import logging
import uuid
from pathlib import Path
from typing import Optional

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.types import (
    CallbackQuery,
    FSInputFile,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

from bot.config import Config
from bot.services.media import convert_to_golos, convert_to_krug, convert_to_mp3
from bot.services.music import download_video_from_url, extract_supported_url
from bot.services.subscription import (
    build_subscription_keyboard,
    is_user_subscribed,
    subscription_required_text,
)
from bot.state import state

logger = logging.getLogger(__name__)
router = Router()

KRUG_KEYWORDS = {"kruk", "krug"}
GOLES_KEYWORDS = {"goles", "golos"}


def build_media_action_keyboard(include_mp3: bool = False) -> InlineKeyboardMarkup:
    rows = [
        [
            InlineKeyboardButton(
                text="🔵 Krug qilish", callback_data="media_to:krug"
            ),
            InlineKeyboardButton(
                text="🎤 Golos qilish", callback_data="media_to:golos"
            ),
        ]
    ]
    if include_mp3:
        rows.append(
            [
                InlineKeyboardButton(
                    text="🎵 MP3 (Audio) olish", callback_data="media_to:mp3"
                )
            ]
        )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def extract_media_from_message(msg: Message) -> Optional[tuple[str, str]]:
    if msg.video:
        return msg.video.file_id, ".mp4"
    if msg.video_note:
        return msg.video_note.file_id, ".mp4"
    if msg.audio:
        ext = Path(msg.audio.file_name or "audio.mp3").suffix or ".mp3"
        return msg.audio.file_id, ext
    if msg.voice:
        return msg.voice.file_id, ".ogg"
    if msg.document and msg.document.mime_type:
        mime = msg.document.mime_type.lower()
        if mime.startswith("video/"):
            ext = Path(msg.document.file_name or "video.mp4").suffix or ".mp4"
            return msg.document.file_id, ext
        if mime.startswith("audio/"):
            ext = Path(msg.document.file_name or "audio.mp3").suffix or ".mp3"
            return msg.document.file_id, ext
    return None


async def _convert_and_send(
    bot: Bot,
    chat_id: int,
    file_id: str,
    ext: str,
    mode: str,
    config: Config,
) -> None:
    uid = uuid.uuid4().hex[:10]
    in_path = config.download_dir / f"in_{uid}{ext}"
    out_ext = ".mp4" if mode == "krug" else (".mp3" if mode == "mp3" else ".ogg")
    out_path = config.download_dir / f"out_{uid}{out_ext}"

    status_msg = await bot.send_message(
        chat_id,
        "⏳ Tayyorlanmoqda, biroz kuting...",
    )
    try:
        tg_file = await bot.get_file(file_id)
        if not tg_file.file_path:
            raise RuntimeError("Telegram fayl manzilini olib bo'lmadi.")
        await bot.download_file(tg_file.file_path, destination=in_path)

        if mode == "krug":
            await convert_to_krug(
                in_path, out_path, max_duration=config.krug_max_duration
            )
            await bot.send_video_note(
                chat_id=chat_id,
                video_note=FSInputFile(out_path),
                length=480,
            )
        elif mode == "mp3":
            await convert_to_mp3(in_path, out_path)
            await bot.send_audio(
                chat_id=chat_id,
                audio=FSInputFile(out_path),
            )
        else:
            await convert_to_golos(in_path, out_path)
            await bot.send_voice(
                chat_id=chat_id,
                voice=FSInputFile(out_path),
            )
    except Exception as exc:
        logger.exception("Media konvertatsiyada xatolik: %s", exc)
        await bot.send_message(
            chat_id,
            "❌ Faylni aylantirishda xatolik yuz berdi. Fayl hajmi 20 MB dan katta bo'lmasligiga ishonch hosil qiling.",
        )
    finally:
        try:
            await status_msg.delete()
        except Exception:
            pass
        for path in (in_path, out_path):
            if path.exists():
                path.unlink(missing_ok=True)


async def _handle_mode_request(
    message: Message, mode: str, config: Config
) -> None:
    if not message.from_user:
        return
    user_id = message.from_user.id

    if not await is_user_subscribed(message.bot, user_id, config):
        await message.answer(
            subscription_required_text(config),
            reply_markup=build_subscription_keyboard(config),
            parse_mode="HTML",
        )
        return

    media_info: Optional[tuple[str, str]] = None
    if message.reply_to_message:
        media_info = extract_media_from_message(message.reply_to_message)

    if not media_info:
        media_info = state.last_media.get(user_id)

    if media_info:
        state.pending_action.pop(user_id, None)
        file_id, ext = media_info
        await _convert_and_send(
            message.bot, message.chat.id, file_id, ext, mode, config
        )
        return

    state.pending_action[user_id] = mode
    label = "dumaloq video (krug)" if mode == "krug" else "ovozli xabar (golos)"
    await message.answer(
        f"📥 Endi menga qo'shiq (audio) yoki video yuboring — men uni darhol <b>{label}</b> qilib beraman!",
        parse_mode="HTML",
    )


@router.message(Command("krug", "kruk"))
async def cmd_krug(message: Message, config: Config) -> None:
    await _handle_mode_request(message, "krug", config)


@router.message(Command("golos", "goles"))
async def cmd_golos(message: Message, config: Config) -> None:
    await _handle_mode_request(message, "golos", config)


@router.message(F.text.func(lambda t: bool(t) and t.strip().lower() in KRUG_KEYWORDS))
async def text_krug(message: Message, config: Config) -> None:
    await _handle_mode_request(message, "krug", config)


@router.message(F.text.func(lambda t: bool(t) and t.strip().lower() in GOLES_KEYWORDS))
async def text_goles(message: Message, config: Config) -> None:
    await _handle_mode_request(message, "golos", config)


@router.message(F.text.func(lambda t: bool(t) and extract_supported_url(t) is not None))
async def handle_social_link(message: Message, config: Config) -> None:
    if not message.from_user or not message.text:
        return
    user_id = message.from_user.id

    if not await is_user_subscribed(message.bot, user_id, config):
        await message.answer(
            subscription_required_text(config),
            reply_markup=build_subscription_keyboard(config),
            parse_mode="HTML",
        )
        return

    url = extract_supported_url(message.text)
    if not url:
        return

    lower_words = set(message.text.lower().split())
    target_mode: Optional[str] = None
    if lower_words & KRUG_KEYWORDS:
        target_mode = "krug"
    elif lower_words & GOLES_KEYWORDS:
        target_mode = "golos"
    else:
        pending = state.pending_action.pop(user_id, None)
        if pending in {"krug", "golos"}:
            target_mode = pending

    status_msg = await message.answer("⏳ Havola yuklanmoqda, biroz kuting...")
    video_path: Optional[Path] = None
    converted_path: Optional[Path] = None
    try:
        video_path, title, duration = await download_video_from_url(
            url, config.download_dir
        )
        uid = uuid.uuid4().hex[:10]

        if target_mode == "krug":
            converted_path = config.download_dir / f"link_krug_{uid}.mp4"
            await convert_to_krug(
                video_path, converted_path, max_duration=config.krug_max_duration
            )
            await message.answer_video_note(
                video_note=FSInputFile(converted_path),
                length=480,
            )
        elif target_mode == "golos":
            converted_path = config.download_dir / f"link_golos_{uid}.ogg"
            await convert_to_golos(video_path, converted_path)
            await message.answer_voice(voice=FSInputFile(converted_path))
        else:
            sent = await message.answer_video(
                video=FSInputFile(video_path),
                caption=f"🎬 <b>{title}</b>",
                duration=duration or None,
                parse_mode="HTML",
                reply_markup=build_media_action_keyboard(include_mp3=True),
            )
            if sent.video:
                state.last_media[user_id] = (sent.video.file_id, ".mp4")
    except Exception as exc:
        logger.exception("Havolani yuklashda xatolik (%s): %s", url, exc)
        await message.answer(
            "❌ Havoladan yuklab olishda xatolik yuz berdi. Havola ochiq (public) va hajmi 50 MB dan oshmasligiga ishonch hosil qiling."
        )
    finally:
        try:
            await status_msg.delete()
        except Exception:
            pass
        for path in (video_path, converted_path):
            if path and path.exists():
                path.unlink(missing_ok=True)


@router.message(
    F.video | F.video_note | F.audio | F.voice | F.document
)
async def handle_uploaded_media(message: Message, config: Config) -> None:
    if not message.from_user:
        return
    user_id = message.from_user.id

    if not await is_user_subscribed(message.bot, user_id, config):
        await message.answer(
            subscription_required_text(config),
            reply_markup=build_subscription_keyboard(config),
            parse_mode="HTML",
        )
        return

    media_info = extract_media_from_message(message)
    if not media_info:
        return

    file_id, ext = media_info
    state.last_media[user_id] = (file_id, ext)

    pending = state.pending_action.pop(user_id, None)
    if pending in {"krug", "golos"}:
        await _convert_and_send(
            message.bot, message.chat.id, file_id, ext, pending, config
        )
        return

    is_video = bool(
        message.video
        or message.video_note
        or (
            message.document
            and message.document.mime_type
            and message.document.mime_type.lower().startswith("video/")
        )
    )
    await message.reply(
        "Fayl qabul qilindi! Uni qaysi formatga aylantiray?",
        reply_markup=build_media_action_keyboard(include_mp3=is_video),
    )


@router.callback_query(F.data.startswith("media_to:"))
async def cb_media_to(callback: CallbackQuery, config: Config) -> None:
    if not callback.from_user or not callback.message:
        return
    user_id = callback.from_user.id

    if not await is_user_subscribed(callback.bot, user_id, config):
        await callback.answer("Avval kanalga obuna bo'ling!", show_alert=True)
        return

    mode = callback.data.split(":", 1)[1]
    media_info = None
    if callback.message.reply_to_message:
        media_info = extract_media_from_message(callback.message.reply_to_message)
    if not media_info:
        media_info = extract_media_from_message(callback.message)
    if not media_info:
        media_info = state.last_media.get(user_id)

    if not media_info:
        await callback.answer(
            "Media topilmadi. Iltimos, qayta yuboring.", show_alert=True
        )
        return

    await callback.answer("Tayyorlanmoqda...")
    file_id, ext = media_info
    await _convert_and_send(
        callback.bot, callback.message.chat.id, file_id, ext, mode, config
    )
