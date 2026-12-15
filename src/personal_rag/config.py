"""集中读取配置；其他模块只消费 Settings，不自行读取环境变量。"""

import os
from dataclasses import dataclass, field
from math import isfinite
from pathlib import Path
from urllib.parse import urlsplit

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class LiteLLMSettings:
    """只读查询网关的连接配置，与 RAG 的模型调用配置独立。"""

    base_url: str = "http://localhost:4000"
    api_key: str = field(default="", repr=False)
    timeout: float = 10.0

    def __post_init__(self) -> None:
        base_url = self.base_url.strip().rstrip("/")
        try:
            parts = urlsplit(base_url)
            port = parts.port
        except ValueError:
            raise ValueError(
                "LITELLM_BASE_URL 必须是有效的 HTTP(S) 网关地址。"
            ) from None
        if (
            parts.scheme not in {"http", "https"}
            or not parts.hostname
            or parts.username is not None
            or parts.password is not None
            or parts.query
            or parts.fragment
            or any(char.isspace() for char in base_url)
            or port == 0
        ):
            raise ValueError(
                "LITELLM_BASE_URL 必须是 HTTP(S) 地址，不能包含凭据、查询参数或片段。"
            )
        # 接受 OpenAI 风格的 /v1 地址，但管理接口位于网关根路径下。
        if base_url.endswith("/v1"):
            base_url = base_url[:-3]
        object.__setattr__(self, "base_url", base_url)
        if not self.api_key.strip():
            raise ValueError("请填写 LITELLM_API_KEY 或 LITELLM_MASTER_KEY。")
        if "\r" in self.api_key or "\n" in self.api_key:
            raise ValueError("LiteLLM API Key 不能包含换行符。")
        if not isfinite(self.timeout) or self.timeout <= 0:
            raise ValueError("LITELLM_TIMEOUT 必须是大于 0 的有限秒数。")


def load_litellm_settings() -> LiteLLMSettings:
    """按需读取网关配置；查询专用 Key 为空时复用现有 Master Key。"""
    load_dotenv(PROJECT_ROOT / ".env", override=False)
    try:
        timeout = float(os.getenv("LITELLM_TIMEOUT", "10"))
    except ValueError:
        raise ValueError("LITELLM_TIMEOUT 必须是大于 0 的有限秒数。") from None
    return LiteLLMSettings(
        base_url=os.getenv("LITELLM_BASE_URL", "http://localhost:4000"),
        api_key=os.getenv("LITELLM_API_KEY", "").strip()
        or os.getenv("LITELLM_MASTER_KEY", "").strip(),
        timeout=timeout,
    )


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
