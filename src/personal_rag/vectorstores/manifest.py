"""存储层的索引清单：记录模型签名，防止同维度的不同模型混用。"""

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

from personal_rag.config import Settings


def manifest_path(settings: Settings) -> Path:
    name = hashlib.sha256(settings.collection_name.encode()).hexdigest()[:16]
    return settings.storage_dir / f"manifest-{name}.json"


def save_manifest(
    settings: Settings, *, source: Path, document_count: int, chunk_count: int
) -> None:
    manifest_path(settings).write_text(
        json.dumps(
            {
                "collection": settings.collection_name,
                "embedding_model": settings.embedding_model,
                "embedding_base_url": settings.embedding_base_url.rstrip("/"),
                "source_dir": str(source),
                "document_count": document_count,
                "chunk_count": chunk_count,
                "chunk_size": settings.chunk_size,
                "chunk_overlap": settings.chunk_overlap,
                "built_at": datetime.now(UTC).isoformat(),
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )


def check_manifest(settings: Settings) -> None:
    path = manifest_path(settings)
    if not path.exists():
        raise ValueError(
            "索引记录不存在或上次入库未完成，请重新运行 ingest --rebuild。"
        )
    data = json.loads(path.read_text(encoding="utf-8"))
    if data["embedding_model"] != settings.embedding_model or data[
        "embedding_base_url"
    ] != settings.embedding_base_url.rstrip("/"):
        raise ValueError(
            "Embedding 模型或服务地址已变化，请使用新配置运行 ingest --rebuild。"
        )
