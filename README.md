# StudyLens – AI-Powered Study Assistant

An AI-powered study assistant built with Python, Streamlit, PyMuPDF, Sentence Transformers, FAISS, and the Gemini API. Upload study PDFs to extract content, ask context-aware questions (RAG), generate structured notes and MCQs, and track weak topics.

## Tech Stack
- **Frontend / UI:** Streamlit
- **PDF Parsing:** PyMuPDF (`fitz`)
- **Embeddings & Vector Search:** Sentence Transformers + FAISS *(Phase 2–3)*
- **LLM & Generation:** Gemini API *(Phase 4–5)*
- **Data Processing:** NumPy, Pandas *(Phase 6)*

## Development Roadmap
- [x] **Phase 1 (Day 1):** Project setup, PDF upload interface, and text extraction
- [ ] **Phase 2:** Text chunking & embeddings generation
- [ ] **Phase 3:** FAISS semantic search index
- [ ] **Phase 4:** RAG-based AI question answering with source citations
- [ ] **Phase 5:** Automatic chapter notes & MCQ quiz generator
- [ ] **Phase 6:** Study progress dashboard & weak-topic detection
- [ ] **Phase 7:** Testing, deployment, and documentation

## Quick Start (Local)
```bash
python -m venv venv
# Windows PowerShell:
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

## Running Tests
```bash
pytest -v
```
