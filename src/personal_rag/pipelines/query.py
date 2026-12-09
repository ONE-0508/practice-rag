"""问答流程：问题向量化 → 检索原文 → 组织上下文 → 调用 LLM。"""

from langchain_core.documents import Document

from personal_rag.config import Settings
from personal_rag.embeddings.factory import create_embeddings
from personal_rag.generation.answer import generate_answer
from personal_rag.retrieval.search import retrieve
from personal_rag.vectorstores.qdrant import open_index


def search(question: str, settings: Settings) -> list[Document]:
    embeddings = create_embeddings(settings)
    with open_index(settings, embeddings) as store:
        return retrieve(question, store, settings.top_k)


def ask(question: str, settings: Settings) -> tuple[str, list[Document]]:
    if not settings.llm_api_key:
        raise ValueError("请先配置 LLM_API_KEY；也可以用 search 单独观察检索结果。")
    documents = search(question, settings)
    answer = generate_answer(question, documents, settings)
    return answer, documents
