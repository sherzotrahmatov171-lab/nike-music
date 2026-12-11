from __future__ import annotations

import asyncio
import re
import shutil
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import yt_dlp

SUPPORTED_URL_RE = re.compile(
    r"(https?://(?:www\.|m\.|music\.)?(?:youtube\.com|youtu\.be|instagram\.com|instagr\.am)/\S+)",
    re.IGNORECASE,
)


def extract_supported_url(text: str) -> Optional[str]:
    """Matn ichidan YouTube yoki Instagram havolasini ajratib oladi."""
    match = SUPPORTED_URL_RE.search(text or "")
    return match.group(1) if match else None


def get_ffmpeg_exe() -> str:
    """Tizimdagi yoki imageio-ffmpeg ichidagi ffmpeg yo'lini qaytaradi."""
    system_ffmpeg = shutil.which("ffmpeg")
    if system_ffmpeg:
        return system_ffmpeg
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError as exc:
        raise RuntimeError(
            "ffmpeg topilmadi. 'pip install imageio-ffmpeg' bajaring yoki ffmpeg o'rnating."
        ) from exc


@dataclass
class TrackInfo:
    video_id: str
    title: str
    uploader: str
    duration: int
    url: str


def _format_duration(seconds: int) -> str:
    mins, secs = divmod(max(0, int(seconds)), 60)
    hours, mins = divmod(mins, 60)
    if hours:
        return f"{hours}:{mins:02d}:{secs:02d}"
    return f"{mins}:{secs:02d}"


def format_track_label(track: TrackInfo) -> str:
    dur = _format_duration(track.duration)
    title = track.title[:45] + ("…" if len(track.title) > 45 else "")
    return f"🎵 {title} ({dur})"


def _search_sync(query: str, max_results: int, max_duration: int) -> list[TrackInfo]:
    fetch_count = max(max_results * 2, 12)
    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "extract_flat": "in_playlist",
        "skip_download": True,
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(f"ytsearch{fetch_count}:{query}", download=False)

    entries = info.get("entries", []) if info else []
    results: list[TrackInfo] = []
    seen_ids: set[str] = set()
    for entry in entries:
        if not entry or entry.get("is_live"):
            continue
        duration = int(entry.get("duration") or 0)
        if duration <= 0 or duration > max_duration:
            continue
        vid = entry.get("id") or ""
        if vid and vid in seen_ids:
            continue
        url = entry.get("url") or (f"https://www.youtube.com/watch?v={vid}" if vid else "")
        if not url:
            continue
        if vid:
            seen_ids.add(vid)
        results.append(
            TrackInfo(
                video_id=vid,
                title=entry.get("title") or "Noma'lum qo'shiq",
                uploader=entry.get("uploader") or entry.get("channel") or "",
                duration=duration,
                url=url,
            )
        )
        if len(results) >= max_results:
            break
    return results


async def search_tracks(
    query: str, max_results: int = 6, max_duration: int = 600
) -> list[TrackInfo]:
    """Qo'shiq nomi, ijrochi yoki kuplet/matn bo'yicha qidiradi."""
    results = await asyncio.to_thread(_search_sync, query, max_results, max_duration)
    if len(results) < 3:
        extra = await asyncio.to_thread(
            _search_sync, f"{query} music", max_results, max_duration
        )
        existing_ids = {t.video_id for t in results if t.video_id}
        for track in extra:
            if track.video_id and track.video_id in existing_ids:
                continue
            results.append(track)
            if len(results) >= max_results:
                break
    return results


def _download_audio_sync(url: str, output_dir: Path) -> tuple[Path, str, str, int]:
    ffmpeg_path = get_ffmpeg_exe()
    unique_id = uuid.uuid4().hex[:10]
    out_tmpl = str(output_dir / f"track_{unique_id}.%(ext)s")

    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": out_tmpl,
        "quiet": True,
        "no_warnings": True,
        "ffmpeg_location": ffmpeg_path,
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }
        ],
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)

    mp3_path = output_dir / f"track_{unique_id}.mp3"
    title = (info or {}).get("title") or "Qo'shiq"
    performer = (info or {}).get("artist") or (info or {}).get("uploader") or ""
    duration = int((info or {}).get("duration") or 0)
    return mp3_path, title, performer, duration


async def download_audio(url: str, output_dir: Path) -> tuple[Path, str, str, int]:
    """YouTube'dan audioni MP3 formatida yuklab oladi."""
    return await asyncio.to_thread(_download_audio_sync, url, output_dir)


def _download_video_sync(url: str, output_dir: Path) -> tuple[Path, str, int]:
    ffmpeg_path = get_ffmpeg_exe()
    unique_id = uuid.uuid4().hex[:10]
    out_tmpl = str(output_dir / f"vid_{unique_id}.%(ext)s")

    ydl_opts = {
        "format": (
            "bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/"
            "best[height<=720][ext=mp4]/best[ext=mp4]/best"
        ),
        "outtmpl": out_tmpl,
        "merge_output_format": "mp4",
        "quiet": True,
        "no_warnings": True,
        "ffmpeg_location": ffmpeg_path,
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)

    mp4_path = output_dir / f"vid_{unique_id}.mp4"
    if not mp4_path.exists():
        # Agar boshqa kengaytmada saqlangan bo'lsa, topamiz
        candidates = list(output_dir.glob(f"vid_{unique_id}.*"))
        if not candidates:
            raise RuntimeError("Video fayl yuklanmadi.")
        mp4_path = candidates[0]

    title = (info or {}).get("title") or "Video"
    duration = int((info or {}).get("duration") or 0)
    return mp4_path, title, duration


async def download_video_from_url(
    url: str, output_dir: Path
) -> tuple[Path, str, int]:
    """YouTube yoki Instagram havolasidan videoni yuklab oladi."""
    return await asyncio.to_thread(_download_video_sync, url, output_dir)
