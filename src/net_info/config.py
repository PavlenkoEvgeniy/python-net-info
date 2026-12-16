"""Application configuration and shared constants."""

from dataclasses import dataclass
from typing import Tuple

APP_DIR_NAME = "net-info"
SUPPORTED_LANGUAGES: Tuple[str, ...] = ("en", "ru")


@dataclass
class AppConfig:
    """Application configuration shared by the UI and use cases."""

    name: str = "Net Info"
    version: str = "0.1.1"
    settings_dir_name: str = APP_DIR_NAME
    supported_languages: Tuple[str, ...] = SUPPORTED_LANGUAGES
    default_check_updates: bool = True
    window_width: int = 1180
    window_height: int = 760
    update_check_startup_delay_ms: int = 1500
    request_timeout_seconds: float = 6.0
    max_response_bytes: int = 1_000_000


config = AppConfig()
