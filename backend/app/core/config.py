from pathlib import Path

from pydantic import BaseModel


class Settings(BaseModel):
    app_name: str = "AI Research Intelligence Agent"
    allowed_origins: list[str] = ["http://127.0.0.1:5179", "http://localhost:5179"]
    base_dir: Path = Path(__file__).resolve().parents[3]
    data_dir: Path = base_dir / "data"
    upload_dir: Path = data_dir / "uploads"
    report_dir: Path = data_dir / "reports"
    database_path: Path = data_dir / "researchiq.sqlite3"
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "llama3"
    max_retrieval_chunks: int = 8
    chunk_size: int = 950
    chunk_overlap: int = 160


settings = Settings()
settings.upload_dir.mkdir(parents=True, exist_ok=True)
settings.report_dir.mkdir(parents=True, exist_ok=True)
