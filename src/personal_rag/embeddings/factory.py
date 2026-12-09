"""使用 LangChain 的 OpenAI 兼容 Embedding 适配器。"""

from langchain_openai import OpenAIEmbeddings

from personal_rag.config import Settings


def create_embeddings(settings: Settings) -> OpenAIEmbeddings:
    if not settings.embedding_api_key:
        raise ValueError("请在 .env 中填写 EMBEDDING_API_KEY；preview 不需要密钥。")
    return OpenAIEmbeddings(
        model=settings.embedding_model,
        api_key=settings.embedding_api_key,
        base_url=settings.embedding_base_url,
        check_embedding_ctx_length=False,
        max_retries=1,
        request_timeout=60,
    )
