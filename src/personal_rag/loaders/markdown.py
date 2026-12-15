"""读取单个 UTF-8 Markdown 或纯文本文件。"""

from datetime import UTC, datetime
from pathlib import Path

from langchain_core.documents import Document


def load_markdown(path: Path, relative_path: Path) -> list[Document]:
    """将单个笔记转为文档，空文件返回空列表。"""
    try:
        text = path.read_text(encoding="utf-8").strip()
    except UnicodeDecodeError as error:
        raise ValueError(f"文件不是 UTF-8 编码：{path}") from error
    if not text:
        return []

    title = next(
        (line[2:].strip() for line in text.splitlines() if line.startswith("# ")),
        path.stem,
    )
    return [
        Document(
            page_content=text,
            metadata={
                "source": relative_path.as_posix(),
                "title": title,
                "updated_at": datetime.fromtimestamp(
                    path.stat().st_mtime, UTC
                ).isoformat(),
            },
        )
    ]
