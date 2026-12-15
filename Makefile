SOURCE ?=
TOP_K ?= 3
export SOURCE TOP_K QUESTION

.PHONY: help models health preview check test ingest ask

help:
	@printf '%s\n' \
		'make models                  检查 LiteLLM 连通性并列出模型别名' \
		'make health                  向当前配置的聊天模型发送一次测试请求' \
		'make preview [SOURCE=目录]    离线预览，默认使用 RAG_SOURCE_DIR' \
		'make check                   运行 Ruff 检查' \
		'make test                    运行离线单元测试' \
		'make ingest [SOURCE=目录]     向量化入库，默认使用 RAG_SOURCE_DIR' \
		'make ask QUESTION="问题"     检索资料并生成回答，可指定 TOP_K'

models:
	uv run rag gateway models

health:
	uv run rag health

preview:
	uv run rag preview $${SOURCE:+--source "$$SOURCE"}

check:
	uv run ruff check .
	uv run ruff format --check .

test:
	uv run python -m unittest discover -s tests -v

ingest:
	uv run rag ingest $${SOURCE:+--source "$$SOURCE"}

ask:
	uv run rag ask "$$QUESTION" --top-k "$$TOP_K"
