# F02: Streamlit UI 与联调模块
## 1. 界面布局与交互规范
- **侧边栏 (Sidebar)：** 必须包含一个 `type="password"` 的输入框，用于接收 Gemini API Key。若未输入，主界面需提示并阻断后续执行 (`st.stop()`)。
- **主区域 (Main)：** 包含一个文件上传器 (`st.file_uploader`)，仅接受 PDF 文件。
- **触发器：** 包含一个“开始智能提取”按钮。点击后显示加载动画 (`st.spinner`)。
## 2. 联调规范
- UI 层必须严格解耦，不得包含任何底层 API 请求逻辑。
- 必须实例化并调用 `@src/extractor.py` 中的类/函数来处理上传的文件流。
## 3. 渲染与异常拦截
- 成功：捕获底层返回的 Pydantic 模型，转为 Pandas DataFrame 并用 `st.dataframe` 渲染。
- 失败：捕获底层抛出的自定义异常，使用 `st.error` 友善展示报错信息。
