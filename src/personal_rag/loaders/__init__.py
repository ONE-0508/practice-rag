"""加载层：把不同来源的内容转成 LangChain Document。"""

from personal_rag.loaders.registry import load_documents

__all__ = ["load_documents"]
