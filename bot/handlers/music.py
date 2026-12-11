from __future__ import annotations

import logging
import uuid
from aiogram import F, Router
from aiogram.types import (
    CallbackQuery,
    FSInputFile,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

from bot.config import Config
from bot.handlers.media import build_media_action_keyboard
from bot.services.music import TrackInfo, download_audio, format_track_label, search_tracks
from bot.state import state

logger = logging.getLogger(__name__)
router = Router()


async def _send_downloaded_track(
    target_message: Message, track: TrackInfo, config: Config, user_id: int
) -> bool:
    """Bitta qo'shiqni MP3 qilib yuklaydi va Telegramga yuboradi."""
    mp3_path = None
    try:
        mp3_path, title, performer, duration = await download_audio(
            track.url, config.download_dir
        )
        sent = await target_message.answer_audio(
            audio=FSInputFile(mp3_path),
            title=title,
            performer=performer or None,
            duration=duration or None,
            reply_markup=build_media_action_keyboard(),
        )
        if sent.audio:
            state.last_media[user_id] = (sent.audio.file_id, ".mp3")
        return True
    except Exception as exc:
        logger.exception("Yuklashda xatolik (%s): %s", track.title, exc)
        return False
    finally:
        if mp3_path and mp3_path.exists():
            mp3_path.unlink(missing_ok=True)


async def _run_search_and_reply(
    reply_target: Message, query: str, config: Config
) -> None:
    wait_msg = await reply_target.answer("🔍 Qidirilmoqda...")
    try:
        tracks = await search_tracks(
            query, max_results=6, max_duration=config.max_audio_duration
        )
    except Exception as exc:
        logger.exception("Qidiruvda xatolik: %s", exc)
        await wait_msg.edit_text(
            "❌ Qidiruvda xatolik yuz berdi. Birozdan so'ng qayta urinib ko'ring."
        )
        return

    if not tracks:
        await wait_msg.edit_text(
            "😔 Afsus, bu so'rov bo'yicha qo'shiq topilmadi. Boshqa nom yoki kuplet yozib ko'ring."
        )
        return

    search_id = uuid.uuid4().hex[:8]
    state.search_cache[search_id] = tracks
    # Keshni haddan tashqari kattalashishidan saqlash
    if len(state.search_cache) > 200:
        oldest_key = next(iter(state.search_cache))
        state.search_cache.pop(oldest_key, None)

    buttons = [
        [
            InlineKeyboardButton(
                text=format_track_label(track),
                callback_data=f"dl:{search_id}:{idx}",
            )
        ]
        for idx, track in enumerate(tracks)
    ]
    if len(tracks) > 1:
        buttons.append(
            [
                InlineKeyboardButton(
                    text=f"🎧 Hammasini tinglash ({len(tracks)} ta qo'shiq)",
                    callback_data=f"dl_all:{search_id}",
                )
            ]
        )
    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
    await wait_msg.edit_text(
        f"🎶 <b>«{query}»</b> bo'yicha topilgan qo'shiqlar:\nTinglash uchun keraklisini yoki hammasini tanlang:",
        reply_markup=keyboard,
        parse_mode="HTML",
    )


@router.message(F.text & ~F.text.startswith("/"))
async def search_music_handler(message: Message, config: Config) -> None:
    if not message.from_user or not message.text:
        return

    query = message.text.strip()
    if len(query) < 2:
        await message.answer("Qo'shiq nomi yoki bir-ikki qator matnini yozing.")
        return

    await _run_search_and_reply(message, query, config)


@router.callback_query(F.data.startswith("artist:"))
async def artist_quick_search(callback: CallbackQuery, config: Config) -> None:
    if not callback.from_user or not callback.message or not callback.data:
        return

    artist_name = callback.data.split(":", 1)[1]
    await callback.answer(f"🔍 {artist_name} qidirilmoqda...")
    await _run_search_and_reply(callback.message, artist_name, config)


@router.callback_query(F.data.startswith("dl_all:"))
async def download_all_tracks_callback(
    callback: CallbackQuery, config: Config
) -> None:
    if not callback.from_user or not callback.message or not callback.data:
        return

    user_id = callback.from_user.id
    search_id = callback.data.split(":", 1)[1]
    tracks = state.search_cache.get(search_id)
    if not tracks:
        await callback.answer(
            "Qidiruv natijasi eskirgan. Qaytadan qidiring.", show_alert=True
        )
        return

    await callback.answer(f"⏳ {len(tracks)} ta qo'shiq yuklanmoqda...")
    status_msg = await callback.message.answer(
        f"🎧 <b>{len(tracks)} ta qo'shiq</b> navbat bilan yuborilmoqda...",
        parse_mode="HTML",
    )
    sent_count = 0
    try:
        for track in tracks:
            if await _send_downloaded_track(callback.message, track, config, user_id):
                sent_count += 1
        if sent_count == 0:
            await callback.message.answer("❌ Qo'shiqlarni yuklab olishda xatolik yuz berdi.")
    finally:
        try:
            await status_msg.delete()
        except Exception:
            pass


@router.callback_query(F.data.startswith("dl:"))
async def download_track_callback(callback: CallbackQuery, config: Config) -> None:
    if not callback.from_user or not callback.message or not callback.data:
        return

    user_id = callback.from_user.id
    parts = callback.data.split(":")
    if len(parts) != 3:
        await callback.answer("Noto'g'ri so'rov.", show_alert=True)
        return

    _, search_id, idx_str = parts
    tracks = state.search_cache.get(search_id)
    if not tracks or not idx_str.isdigit() or int(idx_str) >= len(tracks):
        await callback.answer(
            "Qidiruv natijasi eskirgan. Qaytadan qidiring.", show_alert=True
        )
        return

    track = tracks[int(idx_str)]
    await callback.answer("⏳ Yuklanmoqda...")
    status_msg = await callback.message.answer(
        f"⬇️ Yuklanmoqda: <b>{track.title}</b>", parse_mode="HTML"
    )
    try:
        ok = await _send_downloaded_track(callback.message, track, config, user_id)
        if not ok:
            await callback.message.answer(
                "❌ Qo'shiqni yuklab olishda xatolik yuz berdi."
            )
    finally:
        try:
            await status_msg.delete()
        except Exception:
            pass
