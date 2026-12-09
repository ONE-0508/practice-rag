# 源码目录规则

继承项目根目录规则。本目录采用 `src` 布局，业务代码统一位于 `personal_rag` 包。

## 组织方式

- 使用 `from personal_rag...` 导入项目模块，通过 UV 安装的包运行。
- 不通过修改 `sys.path`、引用其他工程源码或使用其他工程虚拟环境解决导入问题。
- 根目录 `main.py` 只转交 CLI；`personal_rag/__main__.py` 提供模块运行入口。
- 子包按 RAG 阶段组织，新功能优先放在对应阶段，而不是堆入 CLI。
- 可复用逻辑保存在 `.py` 模块，Notebook 调用同一实现，避免维护两套流程。

## 验证

修改导入或入口后，运行 `uv run python main.py` 和 `uv run rag --help`；涉及资料处理再运行离线预览。
