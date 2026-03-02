# 物流单据智能提取系统 (Logistics Extractor)
## 1. 业务目标
用户通过网页上传物流单据（PDF），系统调用 Gemini API 提取关键信息，并在 UI 直接展示结构化 JSON 结果。

## 2. 技术栈
- 前端与交互：Streamlit
- AI 模型接口：google-generativeai
- 数据处理与校验：Pydantic

## 3. 当前业务范围
- 输入：单页或多页 PDF（bytes 或文件对象）。
- 提取：基于 Gemini 原生 PDF 能力，按单次上下文处理整份文档。
- 输出：返回并展示经过 Pydantic 校验的 JSON 数据。
