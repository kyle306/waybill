# Logistics Extractor

基于 Gemini 的物流单据（PDF）智能提取工具。用户上传单页/多页 PDF 后，系统会调用 Gemini 进行结构化抽取，并在 Streamlit 页面直接展示 JSON 结果。

## 功能概览
- 支持上传 PDF 文件（单页或多页）。
- 使用 Gemini 原生 PDF 能力处理整份文档（同一上下文）。
- 返回 JSON 并通过 Pydantic 做二次校验。
- UI 提供 API Key 鉴权、处理状态提示、加载动画、错误提示。
- 模型选择支持可用性探测与自动回退。

## 项目结构
```text
.
├── app.py                      # Streamlit UI 入口
├── requirements.txt            # 依赖列表
├── src/
│   ├── extractor.py            # 核心提取逻辑（Gemini 调用、回退、校验）
│   └── models.py               # Pydantic 数据模型
├── tests/
│   ├── test_extractor.py       # 核心提取测试
│   └── test_app.py             # UI 测试（streamlit.testing）
└── .ai_docs/                   # 需求与规范文档
    ├── 00_project_context.md
    ├── NFR.md
    ├── f01_core_extraction.md
    ├── f02_ui_integration.md
    └── waybill_schema.json
```

## 快速开始

### 1. 安装依赖
```bash
pip install -r requirements.txt
```

### 2. 启动应用
```bash
streamlit run app.py
```

### 3. 使用流程
1. 在左侧输入 Gemini API Key。
2. 上传 PDF 文件。
3. 点击“开始智能提取”。
4. 查看页面返回的 JSON 结果。

## 测试

### 核心提取测试
```bash
pytest tests/test_extractor.py
```

### UI 测试
```bash
pytest tests/test_app.py
```

说明：`tests/test_app.py` 使用 `streamlit.testing.v1.AppTest`。若本地未安装 `streamlit`，该测试会跳过。

## 模型与提取策略
- 默认模型：`gemini-2.5-flash`。
- 调用前会通过 `list_models` 发现可用模型，并按候选顺序自动回退。
- API 返回要求 `application/json`。
- 若首轮提取结果“几乎全空（大量 null + 空数组）”，会触发一次强化重试；仍为空则返回明确失败。

## 常见问题
- `google-generativeai is not installed`：先执行 `pip install -r requirements.txt`。
- `models/... is not found`：通常是模型不可用，系统会自动尝试回退；如仍失败，请检查 API Key 权限与可用模型。
- `Gemini JSON failed schema validation`：模型返回结构不符合数据契约，系统会自动重试一次；仍失败时建议更换样本 PDF 或检查文档质量。

## 需求文档
项目规范与需求详见：
- `.ai_docs/00_project_context.md`
- `.ai_docs/NFR.md`
- `.ai_docs/f01_core_extraction.md`
- `.ai_docs/f02_ui_integration.md`
- `.ai_docs/waybill_schema.json`
