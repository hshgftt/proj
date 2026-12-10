"""运行配置。

只从环境变量读，不引入 pydantic-settings，少一层依赖。
默认 SQLite；生产切 PG 只需设置 DATABASE_URL=postgresql+psycopg://user:pwd@host/db。
"""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

DEFAULT_DATABASE_URL = f"sqlite:///{(DATA_DIR / 'app.db').as_posix()}"


class Settings:
    def __init__(self) -> None:
        self.database_url: str = os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL)
        self.jwt_secret: str = os.getenv("JWT_SECRET", "dev-only-secret-change-in-production")
        self.jwt_algorithm: str = "HS256"
        self.jwt_expire_minutes: int = int(os.getenv("JWT_EXPIRE_MINUTES", "720"))
        self.cors_origins: list[str] = [
            o.strip()
            for o in os.getenv(
                "CORS_ORIGINS",
                "http://localhost:5173,http://127.0.0.1:5173",
            ).split(",")
            if o.strip()
        ]
        self.seed_on_startup: bool = os.getenv("SEED_ON_STARTUP", "1") != "0"


settings = Settings()
