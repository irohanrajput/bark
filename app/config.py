from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "bark"
    env: str = "dev"
    log_level: str = "INFO"
    log_colors: bool = True
    host: str = "127.0.0.1"
    port: int = 8000

    # STT (faster-whisper)
    stt_model: str = "base.en"
    stt_device: str = "cpu"
    stt_compute_type: str = "int8"

    # VAD (energy-based)
    vad_threshold: float = 0.01
    vad_silence_ms: int = 700
    vad_min_speech_ms: int = 300


settings = Settings()
