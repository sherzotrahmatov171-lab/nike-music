from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Config:
    bot_token: str
    required_channel: str
    required_channel_url: str
    required_channel_title: str
    max_audio_duration: int
    krug_max_duration: int
    download_dir: Path


def load_config() -> Config:
    bot_token = os.getenv("BOT_TOKEN", "").strip()
    if not bot_token:
        raise RuntimeError(
            "BOT_TOKEN topilmadi! .env faylida BOT_TOKEN ni kiriting."
        )

    required_channel = os.getenv("REQUIRED_CHANNEL", "").strip()
    required_channel_url = os.getenv("REQUIRED_CHANNEL_URL", "").strip()
    required_channel_title = os.getenv(
        "REQUIRED_CHANNEL_TITLE", "Rahmatov SHerzod Bunyodovich"
    ).strip()

    if not required_channel_url and required_channel.startswith("@"):
        required_channel_url = f"https://t.me/{required_channel.lstrip('@')}"

    download_dir = Path(os.getenv("DOWNLOAD_DIR", "downloads"))
    download_dir.mkdir(parents=True, exist_ok=True)

    return Config(
        bot_token=bot_token,
        required_channel=required_channel,
        required_channel_url=required_channel_url,
        required_channel_title=required_channel_title,
        max_audio_duration=int(os.getenv("MAX_AUDIO_DURATION", "600")),
        krug_max_duration=int(os.getenv("KRUG_MAX_DURATION", "59")),
        download_dir=download_dir,
    )
