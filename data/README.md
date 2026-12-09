# 资料目录

- `raw/`：默认的真实个人资料入口，仅放 UTF-8 Markdown/TXT，内容默认被 Git 忽略。
- `examples/`：随项目提供的完全虚构资料，便于第一次运行和调试。
- 向量与索引不保存在这里，默认位于项目根目录的 `.runtime/qdrant/`。
- 也可在 `.env` 中将 `RAG_SOURCE_DIR` 设置成 Obsidian 仓库的绝对路径，读取器不会改动原文件。
- 当前读取器不展开 `[[双向链接]]`、嵌入笔记、图片、PDF、音频；它们是后续扩展点。
- 各目录的 `AGENTS.md` 是 AI 协作规则；加载器会跳过 `AGENTS.md` 和 `AGENTS.override.md`，不会将规则文件作为知识库正文。
- `raw/` 中仅 `.gitkeep` 和 `AGENTS.md` 是 Git 忽略规则的显式例外，个人资料仍默认不提交。
