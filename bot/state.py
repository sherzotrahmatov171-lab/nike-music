from __future__ import annotations

from dataclasses import dataclass, field
from bot.services.music import TrackInfo


@dataclass
class BotState:
    # search_id -> list[TrackInfo]
    search_cache: dict[str, list[TrackInfo]] = field(default_factory=dict)
    # user_id -> (telegram_file_id, extension)
    last_media: dict[int, tuple[str, str]] = field(default_factory=dict)
    # user_id -> "krug" | "golos"
    pending_action: dict[int, str] = field(default_factory=dict)


state = BotState()
