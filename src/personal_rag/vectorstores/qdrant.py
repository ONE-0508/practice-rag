"""Qdrant 本地模式，无需 Docker；关闭客户端以释放本地存储锁。"""

from collections.abc import Iterator
from contextlib import closing, contextmanager
from uuid import NAMESPACE_URL, uuid5

from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_qdrant import QdrantVectorStore
from qdrant_client import QdrantClient

from personal_rag.config import Settings
from personal_rag.vectorstores.manifest import check_manifest


def write_index(
    chunks: list[Document],
    embeddings: Embeddings,
    settings: Settings,
    *,
    rebuild: bool = False,
) -> int:
    """首次建立索引；已有同名集合时，必须显式传入 rebuild 才全量重建。"""
    if not chunks:
        raise ValueError("没有可入库的片段；请先准备资料。")
    settings.storage_dir.mkdir(parents=True, exist_ok=True)
    with closing(QdrantClient(path=str(settings.storage_dir))) as client:
        if client.collection_exists(settings.collection_name) and not rebuild:
            raise ValueError(
                "索引已存在。更新资料后使用 ingest --rebuild 全量重建；此操作只替换该集合的索引。"
            )
    ids = [
        str(
            uuid5(
                NAMESPACE_URL,
                f"{chunk.metadata['source']}:{chunk.metadata['start_index']}:{chunk.page_content}",
            )
        )
        for chunk in chunks
    ]
    store = QdrantVectorStore.from_documents(
        documents=chunks,
        embedding=embeddings,
        path=str(settings.storage_dir),
        collection_name=settings.collection_name,
        ids=ids,
        force_recreate=rebuild,
    )
    try:
        return len(chunks)
    finally:
        store.client.close()


@contextmanager
def open_index(
    settings: Settings, embeddings: Embeddings
) -> Iterator[QdrantVectorStore]:
    """打开已有集合，并核对创建索引时使用的 Embedding 模型信息。"""
    if not settings.storage_dir.exists():
        raise ValueError("尚未建立索引，请先运行 ingest。")
    # 模型的语义空间不能仅靠向量维度判断。应用层保存并检查模型签名。
    check_manifest(settings)
    client = QdrantClient(path=str(settings.storage_dir))
    try:
        if not client.collection_exists(settings.collection_name):
            raise ValueError("指定集合不存在，请先运行 ingest。")
        yield QdrantVectorStore(
            client=client,
            collection_name=settings.collection_name,
            embedding=embeddings,
        )
    finally:
        client.close()
