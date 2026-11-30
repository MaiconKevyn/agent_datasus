from dataclasses import dataclass, field
from pathlib import Path

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Settings:
    database: Path
    api_key: str = field(repr=False)
    model: str
    sql_timeout: float = 15
    model_timeout: float = 35
    display_rows: int = 30_000
    partition_timeout: float = 120

    engine: str = "text_to_sql"
    answer_model: str | None = None

    @classmethod
    def load(cls, env_file: Path = ROOT / ".env"):
        values = dotenv_values(env_file, interpolate=False)
        for key in ("DATABASE_PATH", "OPENAI_API_KEY", "SQL_MODEL"):
            if not (values.get(key) or "").strip():
                raise RuntimeError(f"Configure {key} no arquivo .env.")
        path = (env_file.parent / Path(values["DATABASE_PATH"]).expanduser()).resolve()
        if not path.is_file():
            raise RuntimeError("DATABASE_PATH não aponta para um arquivo disponível.")
        engine = values.get("CHAT_ENGINE") or "text_to_sql"
        if engine not in {"text_to_sql", "catalogo"}:
            raise ValueError("CHAT_ENGINE deve ser text_to_sql ou catalogo.")
        return cls(path, values["OPENAI_API_KEY"], values["SQL_MODEL"],
                   engine=engine, answer_model=values.get("ANSWER_MODEL") or None)
