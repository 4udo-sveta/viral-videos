# config.py
from pathlib import Path

from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

# Сначала грузим .env в os.environ (путь от папки проекта)
_env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(_env_path, override=True)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=_env_path,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    youtube_api_key: str = ""
    gemini_api_key: str = ""
    # Kie.ai API key — если задан, анализ видео идёт через Kie.ai (Gemini 2.5 Pro)
    kie_api_key: str = ""
    # Kie AI — генерация видео Sora (этап 5)
    kie_ai_api_key: str = ""
    kie_ai_base_url: str = "https://api.kie.ai"
    # Zapcap — наложение субтитров (https://zapcap.ai, https://platform.zapcap.ai)
    zapcap_api_key: str = ""
    zapcap_base_url: str = "https://api.zapcap.ai"
    zapcap_template_id: str = ""  # опционально; если пусто — берётся первый шаблон из API
    google_sheets_credentials_path: str = "./credentials/service_account.json"
    google_sheet_id: str = ""

    # Папка для временных загрузок видео (для Gemini)
    downloads_dir: Path = Path("./downloads")
    # Сколько роликов брать в топ по просмотрам
    top_n: int = 5


settings = Settings()
