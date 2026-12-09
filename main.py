"""项目入口：一个用于学习完整 RAG 流程的个人知识库。

从这里开始阅读，然后查看 README.md 中的完整目录职责表。

入库：loaders → splitters → embeddings → vectorstores
问答：retrieval → generation
编排：pipelines 负责连接步骤，cli 负责接收命令和展示结果。

运行示例：
    uv run python main.py
    uv run python main.py preview --source data/examples
    uv run python main.py ingest --source data/examples
    uv run python main.py search "示例人物有什么学习目标？"
    uv run python main.py ask "请根据示例人物的时间安排提出学习建议。"

preview 无需模型密钥；ingest/search 需要 Embedding 配置；ask 还需要 LLM 配置。
"""

from personal_rag.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
