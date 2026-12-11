from __future__ import annotations

import asyncio
import subprocess
from pathlib import Path

from bot.services.music import get_ffmpeg_exe

VIDEO_EXTENSIONS = {".mp4", ".mov", ".mkv", ".avi", ".webm", ".m4v"}


async def _run_ffmpeg(args: list[str]) -> None:
    ffmpeg_exe = get_ffmpeg_exe()
    cmd = [ffmpeg_exe, "-y", "-hide_banner", "-loglevel", "error", *args]

    def _exec() -> None:
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0:
            raise RuntimeError(f"FFmpeg xatoligi: {proc.stderr.strip()}")

    await asyncio.to_thread(_exec)


async def convert_to_krug(
    input_path: Path, output_path: Path, max_duration: int = 59
) -> Path:
    """Video yoki audioni Telegram dumaloq video (krug / video_note) formatiga o'tkazadi."""
    is_video = input_path.suffix.lower() in VIDEO_EXTENSIONS

    if is_video:
        args = [
            "-i",
            str(input_path),
            "-t",
            str(max_duration),
            "-vf",
            "crop='min(iw,ih)':'min(iw,ih)',scale=480:480,setsar=1",
            "-map",
            "0:v:0",
            "-map",
            "0:a:0?",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "26",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "128k",
            "-movflags",
            "+faststart",
            str(output_path),
        ]
    else:
        filter_complex = (
            "[0:a]showwaves=s=480x240:mode=cline:rate=25:colors=0x38bdf8|0xa855f7[waves];"
            "color=c=0x0f172a:s=480x480:r=25[bg];"
            "[bg][waves]overlay=0:120:shortest=1[v]"
        )
        args = [
            "-i",
            str(input_path),
            "-t",
            str(max_duration),
            "-filter_complex",
            filter_complex,
            "-map",
            "[v]",
            "-map",
            "0:a:0",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "26",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "128k",
            "-movflags",
            "+faststart",
            str(output_path),
        ]

    await _run_ffmpeg(args)
    return output_path


async def convert_to_golos(input_path: Path, output_path: Path) -> Path:
    """Audio yoki videoni Telegram ovozli xabar (golos / OGG Opus) formatiga o'tkazadi."""
    args = [
        "-i",
        str(input_path),
        "-vn",
        "-c:a",
        "libopus",
        "-b:a",
        "64k",
        "-vbr",
        "on",
        "-compression_level",
        "10",
        str(output_path),
    ]
    await _run_ffmpeg(args)
    return output_path


async def _convert_audio_filter(
    input_path: Path, output_path: Path, audio_filter: str | None = None
) -> Path:
    """Video yoki audioni ixtiyoriy FFmpeg audio filtri bilan MP3 formatga o'tkazadi."""
    args = ["-i", str(input_path), "-vn"]
    if audio_filter:
        args.extend(["-af", audio_filter])
    args.extend(["-c:a", "libmp3lame", "-b:a", "192k", str(output_path)])
    await _run_ffmpeg(args)
    return output_path


async def convert_to_mp3(input_path: Path, output_path: Path) -> Path:
    """Video yoki audiodan MP3 audio ajratib oladi."""
    return await _convert_audio_filter(input_path, output_path)


async def convert_to_concert(input_path: Path, output_path: Path) -> Path:
    """Audioni konsert zali (reverb va keng stereo) effektli MP3 formatga o'tkazadi."""
    concert_filter = (
        "aresample=44100,"
        "equalizer=f=90:t=q:w=1.2:g=3,"
        "extrastereo=m=1.45,"
        "aecho=0.7:0.8:45|90|140:0.35|0.25|0.15,"
        "alimiter=limit=0.95"
    )
    return await _convert_audio_filter(input_path, output_path, concert_filter)


async def convert_to_slowed(input_path: Path, output_path: Path) -> Path:
    """Audioni sekinlashgan (Slowed + Reverb) effektli MP3 formatga o'tkazadi."""
    slowed_filter = (
        "aresample=44100,"
        "asetrate=44100*0.85,"
        "aresample=44100,"
        "aecho=0.7:0.82:50|110:0.28|0.16,"
        "alimiter=limit=0.95"
    )
    return await _convert_audio_filter(input_path, output_path, slowed_filter)
