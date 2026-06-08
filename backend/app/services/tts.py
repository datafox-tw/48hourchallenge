import base64
from dataclasses import dataclass

from app.config import get_settings


@dataclass(frozen=True)
class TTSResult:
    audio_data_url: str | None
    source: str
    fallback_trace: list[str]


async def synthesize_reply_data_url(text: str) -> TTSResult:
    settings = get_settings()
    mode = settings.tts_mode.lower()
    if mode == "off":
        return TTSResult(None, "off", ["tts: off"])
    if mode not in {"openai", "cascade"}:
        raise ValueError(f"Unsupported TTS_MODE: {settings.tts_mode}")

    trace = []
    if not settings.openai_api_key:
        trace.append("openai: missing_api_key")
        if mode == "openai":
            return TTSResult(None, "none", trace)
        return TTSResult(None, "browser_fallback", trace)
    try:
        from openai import AsyncOpenAI
    except ImportError:
        trace.append("openai: import_error")
        if mode == "openai":
            return TTSResult(None, "none", trace)
        return TTSResult(None, "browser_fallback", trace)

    client = AsyncOpenAI(api_key=settings.openai_api_key)
    try:
        response = await client.audio.speech.create(
            model=settings.openai_tts_model,
            voice=settings.openai_tts_voice,
            input=text,
            response_format="mp3",
        )
        audio_bytes = response.read()
    except Exception as exc:
        trace.append(f"openai: {type(exc).__name__}")
        if mode == "openai":
            return TTSResult(None, "none", trace)
        return TTSResult(None, "browser_fallback", trace)

    encoded = base64.b64encode(audio_bytes).decode("ascii")
    trace.append("openai: ok")
    return TTSResult(f"data:audio/mpeg;base64,{encoded}", "openai", trace)
