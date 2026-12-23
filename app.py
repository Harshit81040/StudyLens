"""StudyLens – AI-Powered Study Assistant (Day 1: PDF Upload & Extraction)."""

import streamlit as st
from src.pdf_parser import extract_text_from_pdf

st.set_page_config(
    page_title="StudyLens – AI Study Assistant",
    page_icon="📘",
    layout="wide",
)

with st.sidebar:
    st.title("📘 StudyLens")
    st.caption("AI-Powered Study Assistant")
    st.divider()
    st.subheader("Development Roadmap")
    st.markdown(
        """
        - ✅ **Phase 1:** PDF Upload & Text Extraction
        - ⏳ **Phase 2:** Text Chunking & Embeddings
        - ⏳ **Phase 3:** FAISS Semantic Search
        - ⏳ **Phase 4:** AI Question Answering (RAG)
        - ⏳ **Phase 5:** Notes & Quiz Generator
        - ⏳ **Phase 6:** Study Progress Dashboard
        """
    )

st.title("📘 StudyLens – Study Material Inspector")
st.write(
    "Upload your textbook chapter, lecture slides, or study notes (PDF) to extract "
    "and inspect text cleanly."
)

uploaded_file = st.file_uploader(
    "Choose a PDF file",
    type=["pdf"],
    help="Upload any text-based PDF document.",
)

if uploaded_file is None:
    st.info("👆 Upload a PDF above to get started with Day 1.")
else:
    try:
        file_bytes = uploaded_file.getvalue()
        result = extract_text_from_pdf(file_bytes, filename=uploaded_file.name)

        col1, col2, col3 = st.columns(3)
        col1.metric("Total Pages", result.total_pages)
        col2.metric("Total Characters", f"{result.total_chars:,}")
        word_count = len(result.full_text.split()) if result.full_text else 0
        col3.metric("Approx. Words", f"{word_count:,}")

        if not result.full_text:
            st.warning(
                "No selectable text was found in this PDF. It may be a scanned image PDF."
            )
        else:
            tab_full, tab_pages = st.tabs(["📄 Full Extracted Text", "📑 Page-by-Page View"])

            with tab_full:
                st.download_button(
                    label="⬇️ Download Extracted Text (.txt)",
                    data=result.full_text,
                    file_name=f"{uploaded_file.name.rsplit('.', 1)[0]}_extracted.txt",
                    mime="text/plain",
                )
                st.text_area(
                    "Extracted Content",
                    value=result.full_text,
                    height=450,
                )

            with tab_pages:
                for page in result.pages:
                    with st.expander(
                        f"Page {page.page_number} ({page.char_count:,} chars)",
                        expanded=(page.page_number == 1),
                    ):
                        if page.text:
                            st.text(page.text)
                        else:
                            st.caption("*(Empty page)*")

    except ValueError as err:
        st.error(f"Error reading PDF: {err}")
