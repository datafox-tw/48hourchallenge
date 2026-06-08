from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "MedBuddy Prototype"
    database_url: str = "sqlite:///./medbuddy.db"
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])

    asr_mode: str = "mock"
    asr_cascade_order: str = "breeze,openai,mock"
    asr_mandarin_cascade_order: str = "openai,breeze,mock"
    asr_taigi_cascade_order: str = "breeze,openai,mock"
    breeze_model_name: str = "MediaTek-Research/Breeze-ASR-26-ct2"
    taigi_breeze_model_name: str = "shooding/taiwan-breeze-asr-26"
    breeze_device: str = "cuda"
    breeze_compute_type: str = "float16"
    breeze_language: str = "zh"
    openai_api_key: str | None = None
    openai_chat_model: str = "gpt-4o-mini"
    tts_mode: str = "cascade"
    openai_tts_model: str = "gpt-4o-mini-tts"
    openai_tts_voice: str = "alloy"

    huatuo_sample_path: Path = Path(__file__).parent / "data" / "huatuo_sample.json"


@lru_cache
def get_settings() -> Settings:
    return Settings()
