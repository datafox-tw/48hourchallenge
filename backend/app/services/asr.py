from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from tempfile import NamedTemporaryFile

from app.config import get_settings


MOCK_TRANSCRIPT = "我今天早上吃藥了，血壓一三八八十二。"


@dataclass(frozen=True)
class ASRResult:
    text: str
    source: str
    language: str
    fallback_trace: list[str]


class ASRService:
    def __init__(self) -> None:
        self._breeze_models = {}

    async def transcribe(self, audio_bytes: bytes, filename: str, profile: str = "mandarin") -> ASRResult:
        settings = get_settings()
        mode = settings.asr_mode.lower()
        profile = self._normalize_profile(profile)
        if mode == "cascade":
            return await self._transcribe_cascade(audio_bytes, filename, profile)
        if mode == "mock":
            return self._mock_result(profile, ["mock: ok"])
        if mode == "openai":
            text = await self._transcribe_openai(audio_bytes, filename)
            return ASRResult(text, "openai", self._profile_language(profile), ["openai: ok"])
        if mode == "breeze":
            model_name = self._breeze_model_name(profile)
            text = self._transcribe_breeze(audio_bytes, filename, model_name)
            return ASRResult(text, "breeze", self._profile_language(profile), [f"breeze:{profile}: ok"])
        raise ValueError(f"Unsupported ASR_MODE: {settings.asr_mode}")

    async def _transcribe_cascade(self, audio_bytes: bytes, filename: str, profile: str) -> ASRResult:
        settings = get_settings()
        cascade_order = (
            settings.asr_taigi_cascade_order
            if profile == "taigi"
            else settings.asr_mandarin_cascade_order
        ) or settings.asr_cascade_order
        providers = [
            provider.strip().lower()
            for provider in cascade_order.split(",")
            if provider.strip()
        ]
        trace = []
        for provider in providers:
            try:
                if provider == "mock":
                    trace.append("mock: ok")
                    return self._mock_result(profile, trace)
                if provider == "openai":
                    text = await self._transcribe_openai(audio_bytes, filename)
                    trace.append("openai: ok")
                    return ASRResult(text, "openai", self._profile_language(profile), trace)
                if provider == "breeze":
                    model_name = self._breeze_model_name(profile)
                    text = self._transcribe_breeze(audio_bytes, filename, model_name)
                    trace.append(f"breeze:{profile}: ok")
                    return ASRResult(text, "breeze", self._profile_language(profile), trace)
                trace.append(f"{provider}: unsupported")
            except Exception as exc:
                trace.append(f"{provider}:{profile}: {type(exc).__name__}")

        raise RuntimeError(f"All ASR providers failed: {'; '.join(trace)}")

    def _normalize_profile(self, profile: str) -> str:
        normalized = (profile or "mandarin").strip().lower()
        if normalized in {"taigi", "taiwanese", "hokkien", "minnan"}:
            return "taigi"
        return "mandarin"

    def _profile_language(self, profile: str) -> str:
        if profile == "taigi":
            return "taigi"
        return "zh"

    def _mock_result(self, profile: str, trace: list[str]) -> ASRResult:
        if profile == "taigi":
            return ASRResult("我今仔日早起有食藥，血壓一三八八十二。", "mock", "taigi", trace)
        return ASRResult(MOCK_TRANSCRIPT, "mock", "zh-TW", trace)

    def _breeze_model_name(self, profile: str) -> str:
        settings = get_settings()
        if profile == "taigi":
            return settings.taigi_breeze_model_name
        return settings.breeze_model_name

    async def _transcribe_openai(self, audio_bytes: bytes, filename: str) -> str:
        settings = get_settings()
        if not settings.openai_api_key:
            raise RuntimeError("OPENAI_API_KEY is not configured.")
        try:
            from openai import AsyncOpenAI
        except ImportError:
            raise RuntimeError("Install openai to use OpenAI transcription.") from None

        client = AsyncOpenAI(api_key=settings.openai_api_key)
        audio_file = BytesIO(audio_bytes)
        audio_file.name = filename or "audio.wav"
        result = await client.audio.transcriptions.create(
            model="gpt-4o-mini-transcribe",
            file=audio_file,
            language="zh",
        )
        return result.text

    def _transcribe_breeze(self, audio_bytes: bytes, filename: str, model_name: str) -> str:
        try:
            from faster_whisper import WhisperModel
        except ImportError as exc:
            raise RuntimeError("Install faster-whisper to use ASR_MODE=breeze.") from exc

        settings = get_settings()
        cache_key = (model_name, settings.breeze_device, settings.breeze_compute_type)
        if cache_key not in self._breeze_models:
            self._breeze_models[cache_key] = WhisperModel(
                model_name,
                device=settings.breeze_device,
                compute_type=settings.breeze_compute_type,
            )

        suffix = Path(filename or "audio.wav").suffix or ".wav"
        with NamedTemporaryFile(suffix=suffix) as temp_file:
            temp_file.write(audio_bytes)
            temp_file.flush()
            segments, _info = self._breeze_models[cache_key].transcribe(
                temp_file.name,
                language=settings.breeze_language,
                task="transcribe",
            )
            return "".join(segment.text for segment in segments).strip()


asr_service = ASRService()
