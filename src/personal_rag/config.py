"""集中读取配置；其他模块只消费 Settings，不自行读取环境变量。"""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def resolve_path(value: str | Path) -> Path:
    """统一把相对路径解释为项目根目录下的路径。"""
    path = Path(value).expanduser()
    return (path if path.is_absolute() else PROJECT_ROOT / path).resolve()


@dataclass(frozen=True)
class Settings:
    source_dir: Path
    storage_dir: Path
    collection_name: str
    chunk_size: int
    chunk_overlap: int
    top_k: int
    embedding_api_key: str
    embedding_base_url: str
    embedding_model: str
    llm_api_key: str
    llm_base_url: str
    llm_model: str

    def __post_init__(self) -> None:
        if self.chunk_size <= 0:
            raise ValueError("RAG_CHUNK_SIZE 必须大于 0。")
        if not 0 <= self.chunk_overlap < self.chunk_size:
            raise ValueError("重叠字符数必须满足 0 <= overlap < chunk_size。")
        if self.top_k <= 0:
            raise ValueError("RAG_TOP_K 必须大于 0。")


def load_settings() -> Settings:
    """读取项目 .env，已设置的进程环境变量优先。"""
    load_dotenv(PROJECT_ROOT / ".env", override=False)
    return Settings(
        source_dir=resolve_path(os.getenv("RAG_SOURCE_DIR", "data/raw")),
        storage_dir=resolve_path(os.getenv("RAG_STORAGE_DIR", ".runtime/qdrant")),
        collection_name=os.getenv("RAG_COLLECTION", "personal_notes"),
        chunk_size=int(os.getenv("RAG_CHUNK_SIZE", "600")),
        chunk_overlap=int(os.getenv("RAG_CHUNK_OVERLAP", "100")),
        top_k=int(os.getenv("RAG_TOP_K", "4")),
        embedding_api_key=os.getenv("EMBEDDING_API_KEY", "").strip(),
        embedding_base_url=os.getenv("EMBEDDING_BASE_URL", "https://api.openai.com/v1"),
        embedding_model=os.getenv("EMBEDDING_MODEL", "text-embedding-3-small"),
        llm_api_key=os.getenv("LLM_API_KEY", "").strip(),
        llm_base_url=os.getenv("LLM_BASE_URL", "https://api.openai.com/v1"),
        llm_model=os.getenv("LLM_MODEL", "gpt-4.1-mini"),
    )
