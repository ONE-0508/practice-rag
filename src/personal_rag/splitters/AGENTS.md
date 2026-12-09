# 文档切片规则

继承上级规则。本目录将 `list[Document]` 转为带来源信息的片段。

## 当前基线

- 使用 `RecursiveCharacterTextSplitter`，优先按段落、换行和中英文分隔符拆分。
- `chunk_size` 与 `chunk_overlap` 的单位是 Python 字符数，不是 token。
- 参数需满足 `chunk_size > 0`、`0 <= chunk_overlap < chunk_size`。
- 配置的 overlap 是期望保留的重叠量，不承诺每对片段都精确重复相同数量的字符。

## 实现边界

- 保留上游 metadata，增加原文中的 `start_index` 和本批次的 `chunk_index`。
- 不混合不同文档的正文，不把片段编号解释成长期稳定的业务 ID。
- 不访问模型、数据库或磁盘索引，保持同输入同配置可复现。
- 加入标题、父子或 token 切片时，明确计量单位、标题继承方式和返回结构。
- 切片参数或策略改变后，提醒调用方重新建立索引，不自动修改旧索引。

## 验证重点

使用中文、英文、长段落、短文和空输入检查片段内容、大小、位置和来源是否正确。
