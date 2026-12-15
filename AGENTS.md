# 项目协作规则

## 适用范围

本文件适用于整个 `langchain-personal-rag` 项目。修改具体目录前，同时阅读该目录及其祖先目录的 `AGENTS.md`；子目录规则只补充本目录的细节。用户当前明确指令优先于这些项目约定。

## 项目目标

使用 Python 和 LangChain 学习完整 RAG 流程。优先保证步骤清楚、输入输出可观察、模块分工明确，便于学习者逐行阅读和扩展。

- 入库：原始资料 → Document → 切片 → Embedding → Qdrant。
- 问答：问题 → Embedding → 检索原文 → Prompt → LLM → 回答与来源。
- 当前只处理本地 UTF-8 Markdown/TXT，使用 Qdrant 本地模式。
- 混合检索、重排序、增量同步和自动评估属于后续扩展，未实现时不得描述为已有能力。

## 沟通与修改范围

- 用中文解释，说明修改对应 RAG 的哪个阶段，以及为什么需要修改。
- 用户只是在提问时，只回答，不新增、修改或删除文件；明确要求开发或修改时，在授权范围内执行。
- 阅读 `README.md` 和相关实现后再修改，保留与当前任务无关的改动。
- 不为简单功能引入复杂抽象；新增模块时说明职责、输入、输出和调用位置。
- 路径、命令或能力变化时，同步更新 README、CLI 帮助及受影响的目录规则。

## Python 与依赖

- 使用 UV 管理工程，运行命令使用 `uv run ...`。
- 安装依赖使用 `uv add <package>`，开发依赖使用 `uv add --dev <package>`；提交相关 `pyproject.toml` 与 `uv.lock` 变化。
- 默认 Python 版本见 `.python-version`，解释器必须来自本项目 `.venv`。
- 教学课件使用 Jupyter Notebook，并选择本项目 `.venv/bin/python` 作为内核。

## 模块边界

| 目录 | 职责 |
| --- | --- |
| `src/personal_rag/loaders/` | 只读资料，输出带元数据的 Document |
| `src/personal_rag/splitters/` | 切片并保留来源和位置 |
| `src/personal_rag/embeddings/` | 配置向量模型适配器 |
| `src/personal_rag/vectorstores/` | 保存和打开向量、原文、元数据及索引清单 |
| `src/personal_rag/retrieval/` | 召回相关原文 |
| `src/personal_rag/generation/` | 格式化上下文并生成回答 |
| `src/personal_rag/pipelines/` | 连接上述步骤 |
| `src/personal_rag/gateway/` | 只读查询 LiteLLM 的模型别名与详情 |

配置统一由 `config.py` 读取，CLI 负责命令和结果展示。底层模块不要反向依赖 `pipelines` 或 `cli`。

网关连接配置通过 `load_litellm_settings()` 独立加载，避免网关配置影响离线预览。查询网关只读取模型描述字段，不返回完整管理响应或上游密钥，不自动切换 RAG 模型。

Docker 基础服务由根目录 `docker-compose.yml` 编排，`docker/litellm.yaml` 配置模型网关。Python 与 Docker Compose 共用根目录 `.env`，全部配置模板统一维护在 `.env.example`，不包含真实密钥。LiteLLM 管理 UI 使用共享 PostgreSQL 服务中独立的 `litellm` 数据库和账号，密码由 `LITELLM_DATABASE_PASSWORD` 提供；账号与数据库按 README 手动创建，不复用 Langfuse 业务库。Python 仍通过 UV 在宿主机运行，Qdrant 保持本地模式；Nacos 配置读取、完整 RAG 链路追踪及评估代码未实现时，不描述为已接入。

LiteLLM 默认启用 `STORE_MODEL_IN_DB=True`。在管理 UI 中配置上游服务和模型，并保存到 `litellm` 数据库。`.env` 中的 RAG 模型变量填写客户端访问地址、密钥和模型名，使用网关时填写 LiteLLM 的访问地址、密钥和模型别名。

## 数据与副作用

- 原始笔记只读；个人资料、`.env`、向量索引和虚拟环境不提交 Git。
- Docker 持久卷不提交 Git；网关健康检查不调用真实模型，部署校验不得隐式启动收费模型请求。
- `AGENTS.md`、`AGENTS.override.md` 是协作规则，不作为知识库正文加载；资料目录中的 `AGENTS.md` 可以纳入版本管理。
- `preview` 保持离线，只加载和切片，不创建索引、不调用模型服务。
- 索引覆盖保留显式 `--rebuild` 语义；验证默认使用虚构资料、临时索引和模拟模型。
- 不把真实密钥、个人资料或完整上下文写入示例、测试快照和调试输出。
- `.venv/`、`.runtime/`、`__pycache__/`、`.ruff_cache/` 是生成目录，不在其中维护源码或新增 `AGENTS.md`。

## 验证与交付

- 按实际改动验证，不为纯文档修改调用模型或重建索引。
- 代码检查：`uv run ruff check .`、`uv run ruff format --check .`。
- 离线预览：`uv run rag preview --source data/examples --chunk-size 150 --overlap 30 --limit 3`。
- 逻辑变化验证中间结果；涉及存储时使用临时目录，确保客户端正常关闭。
- 区分代码检查、模拟模型验证、真实服务验证和效果评估，不将模拟验证描述成真实模型效果通过。
