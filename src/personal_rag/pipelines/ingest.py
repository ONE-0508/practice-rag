"""入库流程：读取 → 切片 → 创建 Embedding 适配器 → 写入向量库。"""

from pathlib import Path

from personal_rag.config import Settings
from personal_rag.embeddings.factory import create_embeddings
from personal_rag.loaders.markdown import load_documents
from personal_rag.splitters.text import split_documents
from personal_rag.vectorstores.manifest import manifest_path, save_manifest
from personal_rag.vectorstores.qdrant import write_index


def ingest(
    settings: Settings, source: Path, *, rebuild: bool = False
) -> dict[str, int]:
    documents = load_documents(source)
    chunks = split_documents(documents, settings.chunk_size, settings.chunk_overlap)
    if not chunks:
        raise ValueError("资料目录中没有非空的 Markdown/TXT 文件。")
    embeddings = create_embeddings(settings)
    # 重建失败时不让残留的旧 manifest 把半成品索引误认为完整索引。
    if rebuild:
        manifest_path(settings).unlink(missing_ok=True)
    count = write_index(chunks, embeddings, settings, rebuild=rebuild)
    save_manifest(
        settings, source=source, document_count=len(documents), chunk_count=count
    )
    return {"documents": len(documents), "chunks": count}
