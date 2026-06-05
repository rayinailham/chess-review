from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/chess_review"
    stockfish_path: str = "stockfish"
    stockfish_threads: int = 2
    stockfish_hash_mb: int = 128
    stockfish_movetime_ms: int = 700
    stockfish_critical_movetime_ms: int = 900
    stockfish_multipv: int = 3
    ninerouter_url: str = "http://localhost:20128"
    ninerouter_key: str = ""
    llm_model_explain: str = "openai/gpt-4o-mini"
    llm_model_overview: str = "openai/gpt-4o-mini"


settings = Settings()
