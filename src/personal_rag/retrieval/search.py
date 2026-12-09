"""通过 LangChain Retriever 进行基础向量检索，后续可加入混合检索和重排序。"""

from langchain_core.documents import Document
from langchain_qdrant import QdrantVectorStore


def retrieve(question: str, store: QdrantVectorStore, top_k: int) -> list[Document]:
    if not question.strip():
        raise ValueError("问题不能为空。")
    return store.as_retriever(search_kwargs={"k": top_k}).invoke(question)
