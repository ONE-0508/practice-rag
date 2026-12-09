"""读取 UTF-8 Markdown/TXT，过滤协作规则，保留来源和时间，不修改原始文件。"""

from datetime import UTC, datetime
from pathlib import Path

from langchain_core.documents import Document


def load_documents(source_dir: Path) -> list[Document]:
    if not source_dir.is_dir():
        raise ValueError(f"资料目录不存在或不是文件夹：{source_dir}")
    documents = []
    for path in sorted(source_dir.rglob("*")):
        relative = path.relative_to(source_dir)
        if any(part.startswith(".") for part in relative.parts):
            continue
        if (
            path.name in {"AGENTS.md", "AGENTS.override.md"}
            or path.is_symlink()
            or not path.is_file()
            or path.suffix.lower() not in {".md", ".txt"}
        ):
            continue
        try:
            text = path.read_text(encoding="utf-8").strip()
        except UnicodeDecodeError as error:
            raise ValueError(f"文件不是 UTF-8 编码：{path}") from error
        if not text:
            continue
        title = next(
            (line[2:].strip() for line in text.splitlines() if line.startswith("# ")),
            path.stem,
        )
        documents.append(
            Document(
                page_content=text,
                metadata={
                    "source": relative.as_posix(),
                    "title": title,
                    "updated_at": datetime.fromtimestamp(
                        path.stat().st_mtime, UTC
                    ).isoformat(),
                },
            )
        )
    return documents
