# 个人 RAG 学习项目

这是一个使用 **Python + LangChain** 搭建的个人知识库工程。目标是亲手观察 RAG 的每个阶段，而不是把所有步骤藏进一个方法中。

第一版从本地 Markdown/TXT（包括 Obsidian 的笔记文件）开始，完成：

```text
入库流程：资料文件 → Document → 文档切片 → Embedding → Qdrant 本地索引
问答流程：用户问题 → Embedding → 向量检索 → 原文上下文 → Prompt → LLM → 回答与来源
```

已有可运行的基线流程，后续可以在对应模块中加入标题切片、本地 Embedding、混合检索、重排序和评估。

## 1. 从哪里开始

1. 先读本文件的目录说明和学习路线。
2. 打开根目录 `main.py`，这是程序入口，注释介绍流程与命令。
3. 执行 `preview`，在没有 API Key 的情况下观察文档和切片。
4. 配置模型后分别执行 `ingest`、`search`、`ask`，逐步观察结果。
5. 想逐格运行时，打开 `notebooks/00_rag_walkthrough.ipynb`。

## 2. 目录结构与职责

```text
langchain-personal-rag/
├── AGENTS.md                         AI 协作总规则：目标、环境、模块边界和验证
├── README.md                         项目总入口：目的、目录、命令、学习顺序
├── Makefile                          网关检查、离线验证、入库和问答入口
├── main.py                           Python 程序入口，默认展示流程和职责
├── pyproject.toml                    UV 依赖、项目元信息和 rag 命令注册
├── uv.lock                           依赖锁文件，保持安装可复现
├── .python-version                   项目使用 Python 3.12
├── .env.example                      RAG 与 Docker 共用的配置模板，不含真实密钥
├── .env                              RAG 与 Docker 共用的本地配置，不提交 Git
├── docker-compose.yml                模型网关、配置中心、观测平台及其依赖
├── docker/
│   └── litellm.yaml                  网关基础配置与可选追踪回调
├── .gitignore                        排除密钥、真实资料、索引和虚拟环境
├── .vscode/
│   ├── AGENTS.md                     编辑器与项目解释器配置规则
│   └── settings.json                 默认使用本项目 .venv 中的 Python
├── data/
│   ├── AGENTS.md                     资料边界与虚构/真实数据的维护规则
│   ├── README.md                     资料目录的使用说明
│   ├── raw/                          你的原始个人资料，默认读取这里
│   │   └── AGENTS.md                 原始资料的只读、隐私和入库规则
│   └── examples/                     完全虚构的演示资料
│       └── AGENTS.md                 示例内容与验证规则
├── notebooks/
│   ├── AGENTS.md                     课件格式、Jupyter 内核和演示规则
│   └── 00_rag_walkthrough.ipynb       逐步查看加载、切片的学习 Notebook
├── src/
│   ├── AGENTS.md                     源码布局、导入和运行入口规则
│   └── personal_rag/
│       ├── AGENTS.md                 核心包的数据约定、配置与 CLI 边界
│       ├── __init__.py               Python 包标记
│       ├── __main__.py               支持 python -m personal_rag
│       ├── cli.py                    命令解析、流程总览和结果展示
│       ├── config.py                 统一读取 .env，校验参数和解析路径
│       ├── gateway/
│       │   ├── AGENTS.md             只读查询、密钥过滤和 HTTP 验证规则
│       │   └── litellm.py            查询 LiteLLM 模型列表与详情 → GatewayModel
│       ├── loaders/
│       │   ├── AGENTS.md             文件读取、元数据和过滤规则
│       │   ├── registry.py           遍历资料目录并按后缀选择 Loader
│       │   └── markdown.py           解析单个 Markdown/TXT → Document
│       ├── splitters/
│       │   ├── AGENTS.md             切片单位、来源继承和验证规则
│       │   └── text.py               Document → 带来源和起始位置的 chunks
│       ├── embeddings/
│       │   ├── AGENTS.md             模型适配与向量空间一致性规则
│       │   └── factory.py            创建向量模型适配器，统一模型调用入口
│       ├── vectorstores/
│       │   ├── AGENTS.md             索引、清单、重建和客户端生命周期规则
│       │   ├── qdrant.py             向量库创建、写入、打开和客户端关闭
│       │   └── manifest.py           保存模型签名和本次索引构建信息
│       ├── retrieval/
│       │   ├── AGENTS.md             召回、排序和检索效果验证规则
│       │   └── search.py             问题 → Retriever → Top-K 文档片段
│       ├── generation/
│       │   ├── AGENTS.md             提示词、事实依据和引用规则
│       │   └── answer.py             片段 → Prompt → ChatModel → 文本回答
│       └── pipelines/
│           ├── AGENTS.md             跨阶段编排和失败语义规则
│           ├── ingest.py             显式串联加载、切片、向量化、入库
│           └── query.py              显式串联检索与生成，可只检索不生成
├── .runtime/                         运行时生成，不提交 Git
│   └── qdrant/                       向量、原文、元数据和索引清单
└── .venv/                            UV 创建的工程专属虚拟环境
```

各子包的 `__init__.py` 标记模块边界并简述职责。`.env`、`.runtime/`、`.venv/` 是本地配置或运行产物，不是手写业务代码。

### AI 协作规则入口

根目录及重要子目录共有 16 份 `AGENTS.md`。根规则描述共同约定，子目录规则补充各自的职责、输入输出、实现边界和验证重点；修改前应阅读目标目录及其祖先目录的规则。

- 规则文件指导支持该约定的 AI 编程助手，不是 Python 运行配置。
- `.venv/`、`.runtime/` 等生成目录不维护规则文件，由根规则统一说明。
- 加载器会跳过任意资料子目录中的 `AGENTS.md` 和 `AGENTS.override.md`，它们不进入切片和向量化流程。
- `data/raw/AGENTS.md` 是 Git 忽略规则的显式例外，真实个人资料仍默认忽略。

分工原则：

- `loaders` 对外提供 `load_documents(source_dir)`。入口按文件后缀选择 Loader，将 `.md` 和 `.txt` 交给 Markdown Loader，并汇总 `Document(page_content, metadata)`。
- `splitters` 只负责切片，保留来源，不访问数据库。
- `embeddings` 只负责创建和配置向量模型，不负责回答问题。
- `vectorstores` 管存取与持久化，不组织提示词。
- `retrieval` 只选择相关原文，不调用聊天模型。
- `generation` 只消费已经检索出的原文，使用 LCEL 连接 `Prompt | ChatModel | StrOutputParser`。
- `pipelines` 负责连接步骤，是学习整个流程时最值得逐行阅读的位置。
- `cli` 处理命令行交互，业务逻辑放在上述模块中。
- `gateway` 查询 LiteLLM 的模型信息，供 CLI、Notebook 和后续模型选择逻辑复用；实际模型调用仍由 `embeddings` 和 `generation` 负责。

## 3. 安装与首次运行

使用 UV 管理依赖，所有命令均在项目根目录执行：

```bash
cd /Users/mac/code/langchain-personal-rag
uv sync --locked
uv run python main.py
uv run rag --help
```

不需要先配置 API Key，即可运行加载和切片：

```bash
uv run rag preview --source data/examples
uv run rag preview --source data/examples --chunk-size 150 --overlap 30 --limit 5
```

`preview` 展示文档数、切片数、来源、字符位置和片段原文，不创建向量库，不访问模型服务。比较两次结果，观察切片长度和重叠参数的影响。

### 用 Makefile 测试

在项目根目录运行 `make` 查看目标列表。`make models` 查询 LiteLLM 的模型列表，`make preview` 离线预览资料，`make check` 运行 Ruff 检查，`make test` 运行离线单元测试。

运行 `make health` 或 `uv run rag health` 可测试聊天模型。命令使用 `LLM_BASE_URL`、`LLM_API_KEY` 和 `LLM_MODEL` 发送一次短消息。收到文本回复时显示模型名，失败时返回非零退出码。测试只涉及聊天模型，可能产生模型费用。

`make preview` 和 `make ingest` 默认使用 `RAG_SOURCE_DIR`。可以用 `SOURCE=目录` 指定本次运行的资料来源，例如 `make preview SOURCE=data/examples`。

配置好 Embedding 和聊天模型后，可以用虚构示例资料测试入库和问答。下面显式使用 `data/examples`，并用同一个临时目录保存和读取测试索引。`TOP_K` 默认为 `3`。这两步会调用已配置的模型服务，可能计费。

```bash
(
  RAG_STORAGE_DIR="$(mktemp -d)" && export RAG_STORAGE_DIR &&
    make ingest SOURCE=data/examples &&
    make ask QUESTION="小林每周可以投入多少时间学习？请引用资料。"
)
```

以后安装新依赖统一使用 `uv add <package>`，开发依赖使用 `uv add --dev <package>`。不要用其他项目的虚拟环境。

## 4. 配置 Embedding 与聊天模型

```bash
cp .env.example .env
```

编辑 `.env`，填写两组模型配置：

| 配置 | 使用阶段 | 作用 |
| --- | --- | --- |
| `EMBEDDING_API_KEY` / `BASE_URL` / `MODEL` | 入库、检索、问答 | 把文档片段和问题映射到同一个向量空间 |
| `LLM_API_KEY` / `BASE_URL` / `MODEL` | 问答 | 根据检索到的原文生成回答 |

实际变量名带完整前缀，例如 `EMBEDDING_BASE_URL`、`LLM_MODEL`，以模板为准。默认模板使用 OpenAI 接口地址及示例模型名；换用兼容服务时，需要同时确认地址、密钥、模型支持情况。Embedding 和 LLM 可以使用不同服务。

密钥不会写入索引清单。使用云端 Embedding 会发送片段正文及查询，使用云端 LLM 会发送问题及检索原文；先用虚构资料验证。

## 5. 运行完整流程

### 5.1 入库

```bash
uv run rag ingest --source data/examples
```

阅读顺序：`pipelines/ingest.py` → `loaders/registry.py` → `loaders/markdown.py` → `splitters/text.py` → `embeddings/factory.py` → `vectorstores/qdrant.py`。

向量库通过 LangChain 适配器调用 Embedding 模型，并一起保存向量、片段原文和来源元数据。默认使用 Qdrant 本地模式，不需要独立数据库服务或 Docker。

### 5.2 只检索

```bash
uv run rag search "小林每周可以投入多少时间学习？" --top-k 3
```

这一步使用 Embedding，不调用 LLM。先核对召回的原文是否真的相关，再研究回答效果。向量检索的 Top-K 是排序结果，不保证每个片段都相关。

### 5.3 检索后生成

```bash
uv run rag ask "根据小林的背景和时间安排，建议他如何开始学习 RAG？"
```

阅读 `pipelines/query.py` 和 `generation/answer.py`。模型收到的是问题和检索出的原文；向量用于找资料。输出包含回答和本次召回原文，提示词要求使用 `[1]` 形式引用，但模型生成的引用仍需核对。

### 5.4 使用自己的 Obsidian 资料

可以先把几篇 `.md` 文件复制到 `data/raw/`，或在 `.env` 中设置：

```dotenv
RAG_SOURCE_DIR=/你的/Obsidian仓库路径
```

然后运行 `uv run rag preview` 和 `uv run rag ingest`。这里是运行命令时读取文件，不包含自动监听、自动同步。读取器不修改原笔记，并跳过隐藏目录（例如 `.obsidian`）、隐藏文件、文件符号链接和空文件。

### 5.5 修改资料后重建

```bash
uv run rag ingest --source data/examples --rebuild
```

第一版使用全量重建：已有集合时，普通 `ingest` 会拒绝覆盖；显式 `--rebuild` 才会替换当前集合的索引，不修改原资料。源目录改变、删除笔记、修改切片参数或更换 Embedding 模型后，应重建；重建使用当前指定的整个资料目录。

重建不是事务操作，期间失败可能留下不完整索引，需要修复配置后重新执行。切换 Embedding 模型后，检索会检查索引清单中的模型名与服务地址；同名模型被服务商替换等情况仍需要自行重建。

## 6. Notebook 学习入口

在 VS Code 中打开 `notebooks/00_rag_walkthrough.ipynb`，选择 **本项目 `.venv/bin/python`** 作为 Jupyter 内核，不使用系统 Python 或其他工程环境。开发依赖中包含 `ipykernel`。

Notebook 默认只执行本地加载和切片，没有自动入库或收费的模型调用；它调用工程里的同一套函数，方便观察 `Document` 和 metadata。

## 7. 学习与扩展路线

| 阶段 | 先观察什么 | 后续改哪里 |
| --- | --- | --- |
| 加载 | 正文、来源、时间是否准确 | `loaders/`：加入 PDF、网页或更完整的清理 |
| 切片 | 片段能否独立理解，长度与重叠的影响 | `splitters/`：标题切片、父子切片、token 计量 |
| 向量化 | 同模型如何编码文档和问题 | `embeddings/`：加入本地模型适配器 |
| 存储 | 原文、元数据和向量分别保存什么 | `vectorstores/`：服务模式、增量更新和删除 |
| 检索 | 正确资料是否进入 Top-K | `retrieval/`：关键词检索、混合检索、重排序 |
| 生成 | 答案是否有依据、引用是否正确 | `generation/`：提示词、流式输出、回答校验 |
| 评估 | 检索问题还是生成问题导致回答错误 | 后续新增 `evaluation/`，维护问题与预期来源 |

当前基线没有实现重排序、混合检索、增量同步、OCR、自动评估、聊天记忆和 Web 界面。Markdown 中的双向链接、嵌入笔记与附件也不会自动展开。Qdrant 本地路径同一时间由一个进程访问；Notebook、CLI 不要同时打开同一个索引，后续多进程服务可改用 Qdrant 服务模式。

建议先准备 20 个真实问题，记录预期命中的资料，再逐个引入改进。原资料、切片质量、检索质量和生成质量应分别观察。

## 8. 可选：Docker 基础服务

`docker-compose.yml` 提供本机学习环境，Python CLI 仍用 `uv run` 执行，Qdrant 仍保存到 `.runtime/qdrant`。需要 Docker Engine / Docker Desktop 和 Docker Compose v2，建议给 Docker 分配至少 8 GB 内存；首次拉取镜像与 Langfuse 数据库迁移可能较慢。

| 服务 | 对应阶段与职责 | 宿主机访问地址 |
| --- | --- | --- |
| LiteLLM | 入库/检索的 Embedding、生成阶段的 LLM，统一为 OpenAI 兼容接口 | `http://localhost:4000/v1` |
| Nacos 2.5.1 | 配置中心，预留切片参数、Top-K、模型别名等项目配置 | `http://localhost:8848/nacos` |
| Langfuse v3 Web / Worker | 模型调用追踪、数据集、评分与评估任务的平台 | `http://localhost:3000` |
| PostgreSQL / ClickHouse / Redis | LiteLLM 管理数据、Langfuse 业务与观测数据及任务队列；LiteLLM 与 Langfuse 分库 | 仅容器网络 |
| MinIO | Langfuse 的事件与媒体对象存储 | S3：`http://localhost:9090`；控制台：`http://localhost:9091` |

所有发布端口绑定 `127.0.0.1`，面向同一台电脑上的浏览器和 CLI。容器间使用服务名通信，例如 `http://litellm:4000/v1` 和 `http://langfuse-web:3000`；容器内的 `localhost` 指向容器自身。

### 8.1 配置并启动

```bash
# 仅首次创建；已有 .env 时补齐模板中的缺失项，不要覆盖已有配置。
cp -n .env.example .env
```

编辑根目录 `.env`，替换模板中的演示凭据。LiteLLM 启动后，在管理 UI 中填写上游服务地址、模型名和密钥。

普通服务密码、`LANGFUSE_SALT` 和 `LANGFUSE_NEXTAUTH_SECRET` 可分别用 `openssl rand -hex 24` 生成；`LITELLM_MASTER_KEY` 在随机值前加 `sk-`。`LANGFUSE_ENCRYPTION_KEY` 使用 `openssl rand -hex 32`，`NACOS_AUTH_TOKEN` 使用 `openssl rand -base64 32`。PostgreSQL 密码嵌入数据库 URL，使用生成的十六进制值可避免特殊字符转义问题。

Python CLI 与 Docker Compose 共用根目录 `.env`，全部配置项在 `.env.example` 中维护；Compose 从项目根目录运行时自动读取 `.env`，并仅把各服务声明的变量传入对应容器。Python 配置入口只读取 RAG 所需的变量。不要把真实上游密钥填入受版本管理的模板或 YAML。LiteLLM 使用 `main-stable` 滚动稳定标签，MinIO 使用 Langfuse 官方 Compose 采用的 `cgr.dev/chainguard/minio:latest`，其余镜像固定版本；需要严格复现时，将 `LITELLM_IMAGE`、`MINIO_IMAGE` 改为自行验证过的版本标签或镜像 digest。

LiteLLM 管理 UI 需要数据库。先在 `.env` 的 `LITELLM_DATABASE_PASSWORD` 中填写独立生成的十六进制密码，再为它创建账号和数据库；复用现有 PostgreSQL 容器，但不使用 Langfuse 的数据库。以下步骤仅在首次配置时执行，已有 PostgreSQL 持久卷也适用：

```bash
docker compose up -d postgres
docker compose exec postgres psql -U langfuse -d postgres
```

进入 `psql` 后依次输入：

```sql
CREATE USER litellm;
\password litellm
```

按提示输入与 `.env` 中 `LITELLM_DATABASE_PASSWORD` 相同的密码两次，再执行：

```sql
CREATE DATABASE litellm OWNER litellm;
\q
```

Compose 通过 `DATABASE_URL` 将连接信息传给 LiteLLM，容器内地址为 `postgres:5432/litellm`。仅填写 `.env` 不会创建数据库账号；已有账号不要重复创建，修改密码时也需通过 `\password litellm` 同步更新。然后启动其他服务：

```bash
# 校验配置，不启动容器、不调用模型；数据库密码留空时会明确报错。
docker compose config --quiet
docker compose up -d
docker compose ps
docker compose logs --tail=100 nacos langfuse-web langfuse-worker litellm
```

LiteLLM 首次启动需完成数据库迁移。在日志确认迁移成功、出现 `Application startup complete` 后，打开 `http://localhost:4000/ui/`，使用用户名 `admin` 和 `.env` 中的 `LITELLM_MASTER_KEY` 登录；登录密码不是 `LITELLM_DATABASE_PASSWORD`。从旧版无数据库配置升级时，在创建数据库后执行 `docker compose up -d --force-recreate litellm`。配置校验或进程健康并不代表管理 UI 登录已经验证成功。

Compose 默认启用 `STORE_MODEL_IN_DB=True`。登录管理 UI 后，按需添加聊天和 Embedding 模型，填写提供方、上游模型名、服务地址和密钥，并为每个模型设置供 RAG 调用的别名。通过 UI 添加的模型会保存到 `litellm` 数据库。旧版本通过环境变量配置的模型，可以在管理 UI 中按原别名重新添加。

如果此前拉取 `minio/minio` 出现 `pull access denied`，请使用当前配置中的 `cgr.dev/chainguard/minio`；健康检查也已配套改为该镜像自带的 `mc ready local`。更新后执行 `docker compose pull minio`，再执行 `docker compose up -d` 即可重试，无需删除持久卷。

Langfuse 首次打开后注册本地账号、创建组织和项目，并在项目设置生成 Public Key / Secret Key。MinIO 使用 `.env` 中的 `MINIO_ROOT_USER` 和 `MINIO_ROOT_PASSWORD` 登录。Nacos 首次访问按控制台提示初始化 `nacos` 管理员密码；`NACOS_AUTH_TOKEN` 是签发访问令牌的服务端密钥，并非管理员登录密码。

### 8.2 让现有 RAG 使用网关

在管理 UI 添加所需的模型后，在项目根目录 `.env` 中把两个服务地址指向 LiteLLM。两个 API Key 都填写同一文件中的 `LITELLM_MASTER_KEY`，两个模型名填写管理 UI 中的别名。以下示例使用 `rag-embedding` 和 `rag-chat`。

```dotenv
EMBEDDING_API_KEY=<你的 LITELLM_MASTER_KEY>
EMBEDDING_BASE_URL=http://localhost:4000/v1
EMBEDDING_MODEL=rag-embedding
LLM_API_KEY=<你的 LITELLM_MASTER_KEY>
LLM_BASE_URL=http://localhost:4000/v1
LLM_MODEL=rag-chat
```

可使用下面的请求确认网关鉴权与别名；它只列出模型，不调用上游模型：

```bash
curl -fsS http://localhost:4000/v1/models \
  -H 'Authorization: Bearer <你的 LITELLM_MASTER_KEY>'
```

通过网关后，索引清单中的 Embedding 地址和模型名也会变化；已有索引需对同一资料目录显式执行 `ingest --rebuild`。以后即使 `rag-embedding` 别名不变，只要它映射的上游模型发生变化，也必须重建索引，确保文档与查询处于同一向量空间。

#### 在项目中查询网关配置

`src/personal_rag/gateway/litellm.py` 专门获取运行中 LiteLLM 的模型信息，方便在向量化和生成之前检查模型别名是否已配置。它接收 `LiteLLMSettings`，返回不包含密钥的 `GatewayModel`，由 CLI 的 `gateway models` 命令调用，也可在 Notebook 中单独使用。

根目录 `.env` 中的连接配置为：

```dotenv
LITELLM_BASE_URL=http://localhost:4000
LITELLM_API_KEY=
LITELLM_TIMEOUT=10
```

`LITELLM_API_KEY` 留空时复用同文件的 `LITELLM_MASTER_KEY`；填写专用 Key 时以专用 Key 为准。`LITELLM_TIMEOUT` 单位为秒，必须大于 0。地址也可写成 `http://localhost:4000/v1`，模块会统一处理 `/v1` 后缀。连接信息由 `config.py` 的 `load_litellm_settings()` 按需读取，进程环境变量优先，查询模块不直接读取环境变量；原有 RAG 配置仍由 `load_settings()` 加载。

```bash
# GET /v1/models：列出当前 Key 可见的模型别名。
uv run rag gateway models

# GET /model/info：查询别名、上游模型名、类型和提供方。
uv run rag gateway models --details
uv run rag gateway models --details --model rag-embedding
uv run rag gateway models --help
```

详情接口需要对应的模型管理读取权限；普通调用 Key 可能只能查看列表。缺失的详情字段显示“未提供”，不会根据模型名称猜测类型。上游模型名可能仍是服务端保留的 `os.environ/...` 引用，以网关实际返回为准。

在 Python / Notebook 中复用：

```python
from personal_rag.config import load_litellm_settings
from personal_rag.gateway import LiteLLMGateway

gateway = LiteLLMGateway(load_litellm_settings())
models = gateway.list_models(details=True)
for model in models:
    print(model.name, model.upstream_model, model.mode, model.provider)

chat_model = gateway.get_model("rag-chat")
```

每次查询都会读取网关当前响应；构造实例和导入模块不联网。模型映射通过管理 UI 配置，RAG 使用 `.env` 中 `LLM_MODEL` 和 `EMBEDDING_MODEL` 指定的别名。查询不会执行 Embedding 或聊天请求，不代表上游模型连通性、费用统计或回答效果已经验证。管理响应中的密钥、上游地址及其他未选取字段不会返回给调用方。

网关模块的离线模拟验证命令：`uv run python -m unittest discover -s tests -v`。

### 8.3 Nacos 与 Langfuse 的接入边界

Nacos 可先在 `public` 命名空间创建 `Data ID=personal-rag.json`、`Group=DEFAULT_GROUP`、类型 `JSON` 的配置，例如：

```json
{
  "RAG_CHUNK_SIZE": 600,
  "RAG_CHUNK_OVERLAP": 100,
  "RAG_TOP_K": 4,
  "EMBEDDING_MODEL": "rag-embedding",
  "LLM_MODEL": "rag-chat"
}
```

**当前 Python 程序仍只读取进程环境变量和 `.env`，不会读取 Nacos。** 上述配置用于准备配置中心；后续需在统一配置入口 `config.py` 接入读取、校验与失败处理，明确配置优先级。仅部署 Nacos 不会让配置自动生效，也没有实现动态刷新。

需要先观察模型调用时，将 Langfuse 项目 API Keys 填入 `.env` 的 `LANGFUSE_PUBLIC_KEY` / `LANGFUSE_SECRET_KEY`，取消 `docker/litellm.yaml` 末尾回调配置的注释，再重建 `litellm` 容器。此后可用虚构资料执行 `ingest` / `ask`，在 Langfuse 查看经网关上报的调用；模型调用会访问实际服务并可能产生费用，追踪内容也会保存到本地 Langfuse 存储。

网关回调只覆盖经过它的模型请求。**加载、切片、检索、生成的完整 RAG 链路追踪，以及评估数据集与评分逻辑，尚未接入 Python。** 后续需增加 Langfuse SDK / LangChain 回调和评估流程；启动平台不会自动生成这些数据，也不代表回答质量已经评估通过。

### 8.4 停止与持久化

```bash
docker compose down
```

普通 `down` 保留命名卷中的 Nacos 配置、LiteLLM 管理数据和 Langfuse 数据。`down -v` 会删除本套服务的卷和数据，只在确定需要清空时使用。保留 `.env` 中的加密密钥、盐和存储凭据；已有持久卷时，仅修改环境变量不会同步修改数据库中的账号密码。修改后需要按对应服务的迁移方式处理。

## 9. 参考资料

- [LangChain 文档](https://docs.langchain.com/oss/python/langchain/overview)
- [RAG From Scratch](https://github.com/langchain-ai/rag-from-scratch)
- [Qdrant LangChain 集成](https://qdrant.tech/documentation/frameworks/langchain/)
- [LiteLLM Proxy 文档](https://docs.litellm.ai/docs/simple_proxy)
- [Nacos Docker](https://github.com/nacos-group/nacos-docker/tree/v2.5.1)
- [Langfuse v3.160.0 官方 Compose](https://github.com/langfuse/langfuse/blob/v3.160.0/docker-compose.yml)

验证环境和格式：`uv run ruff check .`、`uv run ruff format --check .`。
