from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

import extractor as extractor_module
from extractor import (
    DocumentExtractor,
    ExtractionAPIError,
    ExtractionDependencyError,
    ExtractionParseError,
    ExtractionValidationError,
)


def _configure_api_key(api_key: str) -> None:
    genai_client = getattr(extractor_module, "genai", None)
    if genai_client is not None and hasattr(genai_client, "configure"):
        genai_client.configure(api_key=api_key)


def _render_result_json(result_dict: dict) -> None:
    st.subheader("提取结果(JSON)")
    st.json(result_dict)


def main() -> None:
    st.set_page_config(page_title="物流单据智能提取", page_icon="📄", layout="wide")
    st.title("物流单据智能提取系统")
    st.caption("上传 PDF，系统将基于 Gemini + 结构化 Schema 自动提取关键信息。")

    with st.sidebar:
        st.header("鉴权配置")
        api_key = st.text_input("Gemini API Key", type="password", placeholder="请输入你的 API Key")

    if not api_key:
        st.info("请先在左侧输入 Gemini API Key，随后再上传 PDF 并发起提取。")
        st.stop()

    uploaded_file = st.file_uploader("上传物流 PDF 单据", type=["pdf"])

    if st.button("开始智能提取", type="primary"):
        if uploaded_file is None:
            st.warning("请先上传 PDF 文件。")
            return

        status_text = st.empty()

        try:
            status_text.info("状态：正在读取上传文件...")
            pdf_bytes = uploaded_file.read()

            if not pdf_bytes:
                st.error("上传文件为空，请重新上传有效的 PDF 文件。")
                return

            status_text.info("状态：正在初始化 AI 提取器...")
            _configure_api_key(api_key)
            extractor = DocumentExtractor()

            with st.spinner("状态：AI 正在解析 PDF 并提取结构化数据..."):
                result = extractor.extract_from_pdf(pdf_bytes)

            status_text.info("状态：提取完成，正在渲染结果...")
            _render_result_json(result.model_dump(mode="json"))
            status_text.success("状态：处理完成。")
        except (
            ExtractionDependencyError,
            ExtractionAPIError,
            ExtractionParseError,
            ExtractionValidationError,
        ) as exc:
            status_text.error("状态：处理失败。")
            st.error(f"提取失败：{exc}")
            return
        except Exception:
            status_text.error("状态：处理失败。")
            st.error("发生未预期错误，请稍后重试。")
            return



if __name__ == "__main__":
    main()
