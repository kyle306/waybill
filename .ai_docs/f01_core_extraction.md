# F01: 核心单据提取模块
- **输入变更：** 接收 PDF 文件的二进制数据（bytes）或文件对象，该 PDF 可能包含单页或多页。
- **AI 模型选取：**
  1. 默认优先使用 `gemini-2.5-flash`。
  2. 调用前通过 `list_models` 获取当前 API 版本下可用且支持 `generateContent` 的模型列表。
  3. 若默认模型不可用，按候选顺序自动回退（如 `gemini-flash-latest`、`gemini-2.0-flash` 及其他可用 Gemini 模型）。
- **处理逻辑：**
  1. 直接调用 Gemini API 的原生 PDF 处理能力。无需将PDF文件转换为其它格式。
  2. 必须将整个 PDF 的所有页面内容作为**同一个上下文**发送给大模型，确保大模型能跨页综合提取信息。
  3. 依然严格按照 `@.ai_docs/waybill_schema.json` 的结构输出唯一的 JSON 结果。
- **输出：** 返回一个经过 Pydantic 校验的 Python 字典或数据类（DataClass）。
