from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "bark"
    env: str = "dev"
    log_level: str = "INFO"
    host: str = "127.0.0.1"
    port: int = 8000
    
    
    
    # stt fields
    stt_model: str = "base.en"
    stt_device: str = "cpu"
    stt_compute_type:str = "int8"


settings = Settings()
  