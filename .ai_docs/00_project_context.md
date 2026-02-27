# 物流单据智能提取系统 (Logistics Extractor)
## 1. 业务目标
用户通过网页上传物流单据（PDF或图片），系统调用 Gemini API，提取关键物流信息并以表格呈现。
## 2. 技术栈
- 前端与交互：Streamlit
- AI 模型接口：google-generativeai
- 数据处理：Pydantic, Pandas
## 3. 核心规范 (NFR)
- 必须使用 Gemini 的结构化输出能力来强制输出 JSON。
- 必须在 UI 上提供友好的加载动画和错误提示。
- API 调用逻辑与 UI 渲染逻辑需尽量解耦。
