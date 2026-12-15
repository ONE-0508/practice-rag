"""遍历资料目录，按文件后缀选择 Loader。"""

from collections.abc import Callable
from pathlib import Path

from langchain_core.documents import Document

from personal_rag.loaders.markdown import load_markdown

_LOADERS: dict[str, Callable[[Path, Path], list[Document]]] = {
    ".md": load_markdown,
    ".txt": load_markdown,
}


def load_documents(source_dir: Path) -> list[Document]:
    """读取资料目录下已支持的文件，返回带来源的文档列表。"""
    if not source_dir.is_dir():
        raise ValueError(f"资料目录不存在或不是文件夹：{source_dir}")

    documents = []
    for path in sorted(source_dir.rglob("*")):
        relative_path = path.relative_to(source_dir)
        if any(part.startswith(".") for part in relative_path.parts):
            continue
        if (
            path.name in {"AGENTS.md", "AGENTS.override.md"}
            or path.is_symlink()
            or not path.is_file()
        ):
            continue

        loader = _LOADERS.get(path.suffix.lower())
        if loader is not None:
            documents.extend(loader(path, relative_path))

    return documents
