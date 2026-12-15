SOURCE ?= data/examples
TOP_K ?= 3
export SOURCE TOP_K QUESTION

.PHONY: help models preview check test ingest ask

help:
	@printf '%s\n' \
		'make models                  检查 LiteLLM 连通性并列出模型别名' \
		'make preview [SOURCE=目录]    离线预览资料和切片' \
		'make check                   运行 Ruff 检查' \
		'make test                    运行离线单元测试' \
		'make ingest [SOURCE=目录]     调用 Embedding 并写入索引' \
		'make ask QUESTION="问题"     检索资料并生成回答，可指定 TOP_K'

models:
	uv run rag gateway models

preview:
	uv run rag preview --source "$$SOURCE"

check:
	uv run ruff check .
	uv run ruff format --check .

test:
	uv run python -m unittest discover -s tests -v

ingest:
	uv run rag ingest --source "$$SOURCE"

ask:
	uv run rag ask "$$QUESTION" --top-k "$$TOP_K"
