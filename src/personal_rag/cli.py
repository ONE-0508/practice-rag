"""命令行入口：展示学习路线，分开执行预览、入库、检索和问答。"""

import argparse
import sys
from dataclasses import replace

OVERVIEW = """个人 RAG 学习项目 · Python + LangChain

入库：原始资料 → Document → 文档切片 → Embedding → Qdrant
问答：用户问题 → Embedding → 检索片段 → Prompt → LLM → 回答与来源

目录职责：
  data/raw/                 你的原始 Markdown/TXT（默认不提交 Git）
  data/examples/            虚构示例资料，用于首次体验
  src/personal_rag/loaders/ 按文件后缀加载资料，统一为 LangChain Document
  src/personal_rag/splitters/ 切片并保留来源、位置
  src/personal_rag/embeddings/ 配置和替换向量模型
  src/personal_rag/vectorstores/ 保存向量、原文和元数据
  src/personal_rag/retrieval/ 根据问题召回片段
  src/personal_rag/generation/ 组装提示词并生成答案
  src/personal_rag/gateway/   查询 LiteLLM 的模型列表与详情
  src/personal_rag/pipelines/ 连接步骤，保存索引构建记录
  src/personal_rag/config.py 集中读取 .env 配置
  notebooks/                逐步查看中间结果的 Jupyter 学习入口
  .runtime/qdrant/           自动生成的本地索引（默认不提交 Git）

建议从这里开始（无需密钥）：
  uv run rag preview --source data/examples

配置 .env 后继续：
  uv run rag gateway models
  uv run rag health
  uv run rag ingest --source data/examples
  uv run rag search "示例人物每周可以学习多久？"
  uv run rag ask "根据示例人物的情况，给出学习建议。"

更新资料后：uv run rag ingest --source data/examples --rebuild
--rebuild 会替换当前集合的索引，原始资料不会被修改；重建失败需重新执行。
完整目录说明和阅读顺序见 README.md。
"""


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="个人 RAG 学习入口：每个命令对应一段可观察的流程。"
    )
    commands = parser.add_subparsers(dest="command")
    commands.add_parser("overview", help="展示整个流程与目录职责")
    gateway = commands.add_parser("gateway", help="只读查询 LiteLLM 网关，不调用模型")
    gateway_commands = gateway.add_subparsers(dest="gateway_command", required=True)
    models = gateway_commands.add_parser("models", help="查看网关实际暴露的模型别名")
    models.add_argument(
        "--details", action="store_true", help="查询模型详情接口，需要相应管理权限"
    )
    models.add_argument("--model", help="按模型别名筛选，保留同名的全部部署")
    commands.add_parser(
        "health",
        help="测试当前聊天模型",
        description="发送一次聊天请求，验证当前 LLM 配置，可能产生模型费用。",
    )
    preview = commands.add_parser("preview", help="只读取和切片，无需密钥，不写入索引")
    preview.add_argument("--source", help="资料文件夹，相对项目根目录或绝对路径")
    preview.add_argument("--limit", type=int, default=3, help="展示前几个片段，默认 3")
    preview.add_argument("--chunk-size", type=int, help="目标切片字符数")
    preview.add_argument("--overlap", type=int, help="相邻片段重叠字符数")
    ingest = commands.add_parser("ingest", help="读取、切片、向量化并持久化")
    ingest.add_argument("--source", help="资料文件夹，相对项目根目录或绝对路径")
    ingest.add_argument(
        "--rebuild",
        action="store_true",
        help="替换当前集合的已有索引，需要重新调用 Embedding",
    )
    for name, help_text in (
        ("search", "只检索，打印原文，不调用 LLM"),
        ("ask", "检索后调用 LLM 生成回答"),
    ):
        command = commands.add_parser(name, help=help_text)
        command.add_argument("question", help="请用引号括起完整问题")
        command.add_argument("--top-k", type=int, help="召回片段数量")
    return parser


def print_documents(documents: list) -> None:
    for index, doc in enumerate(documents, 1):
        print(
            f"\n[{index}] {doc.metadata.get('source')} | 起始位置 {doc.metadata.get('start_index')} | {len(doc.page_content)} 字符"
        )
        print(doc.page_content)


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command in {None, "overview"}:
        print(OVERVIEW)
        return 0
    try:
        if args.command == "gateway":
            from personal_rag.config import load_litellm_settings
            from personal_rag.gateway import LiteLLMGateway

            if args.model is not None and not args.model.strip():
                raise ValueError("--model 不能为空。")
            gateway_settings = load_litellm_settings()
            models = LiteLLMGateway(gateway_settings).list_models(details=args.details)
            if args.model is not None:
                models = [model for model in models if model.name == args.model]
            print(f"模型数：{len(models)}")
            for model in models:
                print(f"\n模型别名：{model.name}")
                if args.details:
                    print(f"上游模型：{model.upstream_model or '未提供'}")
                    print(f"模型类型：{model.mode or '未提供'}")
                    print(f"模型提供方：{model.provider or '未提供'}")
            if not models:
                print("没有匹配的模型；请检查筛选条件、网关配置或 Key 的访问范围。")
            return 0

        from personal_rag.config import load_settings, resolve_path

        settings = load_settings()
        if args.command == "health":
            from personal_rag.generation.answer import check_chat_model

            check_chat_model(settings)
            print(f"聊天模型调用成功：{settings.llm_model}")
            return 0

        if args.command == "preview":
            from personal_rag.loaders import load_documents
            from personal_rag.splitters.text import split_documents

            if args.limit <= 0:
                raise ValueError("--limit 必须大于 0。")
            settings = replace(
                settings,
                chunk_size=args.chunk_size
                if args.chunk_size is not None
                else settings.chunk_size,
                chunk_overlap=args.overlap
                if args.overlap is not None
                else settings.chunk_overlap,
            )
            source = resolve_path(args.source) if args.source else settings.source_dir
            documents = load_documents(source)
            chunks = split_documents(
                documents, settings.chunk_size, settings.chunk_overlap
            )
            print(
                f"资料目录：{source}\n文档数：{len(documents)}；切片数：{len(chunks)}；长度单位：字符"
            )
            print_documents(chunks[: args.limit])
            if not documents:
                print("尚无资料。可先运行：uv run rag preview --source data/examples")
        elif args.command == "ingest":
            from personal_rag.pipelines.ingest import ingest

            source = resolve_path(args.source) if args.source else settings.source_dir
            result = ingest(settings, source, rebuild=args.rebuild)
            print(
                f"入库完成：{result['documents']} 篇文档，{result['chunks']} 个片段。"
            )
            print(f"存储：{settings.storage_dir}；集合：{settings.collection_name}")
        else:
            if not args.question.strip():
                raise ValueError("问题不能为空。")
            if args.top_k is not None:
                settings = replace(settings, top_k=args.top_k)
            from personal_rag.pipelines.query import ask, search

            if args.command == "search":
                print_documents(search(args.question, settings))
            else:
                answer, documents = ask(args.question, settings)
                print(answer)
                print("\n--- 检索原文（编号与提示词一致；模型引用仍需核对）---")
                print_documents(documents)
    except Exception as error:
        print(f"运行失败：{type(error).__name__}: {error}", file=sys.stderr)
        return 1
    return 0
