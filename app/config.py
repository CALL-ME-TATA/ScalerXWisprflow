"""Runtime configuration. Every secret is optional: the app starts and works without any keys."""

from __future__ import annotations

import os
from datetime import date, datetime
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "production"
    log_level: str = "INFO"
    data_dir: Path = Path("./data")
    timezone: str = "Asia/Kolkata"
    access_token: SecretStr | None = Field(default=None, description="If set, the app asks for this token once")
    public_url: str | None = Field(
        default=None, description="https address customers open pay links on, e.g. https://pakka.example.com"
    )
    seed_demo_data: bool = True

    # Speech to text (incoming customer notes)
    sarvam_api_key: SecretStr | None = None
    sarvam_url: str = "https://api.sarvam.ai/speech-to-text"
    sarvam_model: str = "saaras:v3"
    sarvam_mode: str = "codemix"
    # Wispr Flow voice interface API: the owner's own speech (fixes, replies, questions, notes)
    wispr_api_key: SecretStr | None = None
    wispr_url: str = "https://platform-api.wisprflow.ai/api/v1/dash/api"
    wispr_languages: str | None = None  # e.g. "hi,en"; default follows the app language
    max_dictation_seconds: int = 120

    # Who transcribes incoming customer notes first: wispr | sarvam.
    # Wispr Flow is the default; Sarvam is used when it is the only key set.
    primary_asr: str = "wispr"
    # Second transcription for the cross-check: auto | none | wispr | sarvam | sarvam-translit | http
    # auto = the other engine when its key is set (Sarvam also supplies word timestamps)
    second_asr: str = "auto"
    second_asr_url: str | None = None  # e.g. a self-hosted IndicConformer endpoint returning {"transcript": "..."}

    # Optional LLM for field extraction (any OpenAI-compatible API)
    llm_api_key: SecretStr | None = None
    llm_base_url: str = "https://api.openai.com/v1"
    llm_model: str = "gpt-4o-mini"
    llm_timeout_seconds: float = 20.0

    # Limits
    max_upload_mb: int = 20
    max_audio_seconds: int = 600
    asr_chunk_seconds: float = 28.0  # Sarvam's real-time endpoint accepts up to 30 s
    min_voiced_seconds: float = 1.0
    rate_limit_per_minute: int = 60

    @property
    def audio_dir(self) -> Path:
        return self.data_dir / "audio"

    @property
    def db_path(self) -> Path:
        return self.data_dir / "pakka.db"

    @property
    def sarvam_enabled(self) -> bool:
        return bool(self.sarvam_api_key and self.sarvam_api_key.get_secret_value().strip())

    @property
    def wispr_enabled(self) -> bool:
        return bool(self.wispr_api_key and self.wispr_api_key.get_secret_value().strip())

    @property
    def speech_enabled(self) -> bool:
        """Audio notes work with either key: Wispr Flow alone is enough."""
        return self.wispr_enabled or self.sarvam_enabled

    @property
    def primary_asr_mode(self) -> str:
        if self.primary_asr == "sarvam" and self.sarvam_enabled:
            return "sarvam"
        if self.wispr_enabled:
            return "wispr"
        if self.sarvam_enabled:
            return "sarvam"
        return "none"

    @property
    def second_asr_mode(self) -> str:
        primary = self.primary_asr_mode
        if self.second_asr != "auto":
            mode = self.second_asr
            ok = {
                "wispr": self.wispr_enabled and primary != "wispr",
                "sarvam": self.sarvam_enabled and primary != "sarvam",
                "sarvam-translit": self.sarvam_enabled,
                "http": bool(self.second_asr_url),
            }.get(mode, False)
            return mode if ok else "none"
        if primary == "wispr":
            return "sarvam" if self.sarvam_enabled else "none"
        if primary == "sarvam":
            return "wispr" if self.wispr_enabled else "sarvam-translit"
        return "none"

    @property
    def llm_enabled(self) -> bool:
        return bool(self.llm_api_key and self.llm_api_key.get_secret_value().strip())

    @property
    def auth_enabled(self) -> bool:
        return bool(self.access_token and self.access_token.get_secret_value().strip())

    def today(self) -> date:
        return datetime.now(ZoneInfo(self.timezone)).date()

    def now(self) -> datetime:
        return datetime.now(ZoneInfo(self.timezone))

    def now_iso(self) -> str:
        return self.now().isoformat(timespec="seconds")


def serverless() -> bool:
    """Vercel (and AWS Lambda) only allow writing under /tmp."""
    return bool(os.environ.get("VERCEL") or os.environ.get("AWS_LAMBDA_FUNCTION_NAME"))


@lru_cache
def get_settings() -> Settings:
    s = Settings()
    if serverless() and "DATA_DIR" not in os.environ:
        s.data_dir = Path("/tmp/pakka")
    s.data_dir.mkdir(parents=True, exist_ok=True)
    s.audio_dir.mkdir(parents=True, exist_ok=True)
    return s
