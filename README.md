# StudyLens – AI-Powered Study Assistant

An end-to-end AI-powered study assistant built with Python, Streamlit, PyMuPDF, Sentence Transformers, FAISS, Pandas, and the Gemini API. Upload study PDFs to ask context-aware questions with source citations, generate structured notes, take interactive MCQ quizzes, and track weak topics.

## Features
- **PDF Ingestion & Inspector:** Extracts clean page-by-page text from PDFs using `pymupdf`.
- **Semantic Search (NLP + FAISS):** Splits text into overlapping chunks, encodes with `all-MiniLM-L6-v2` (`sentence-transformers`), and indexes with `faiss-cpu` (`IndexFlatIP` cosine similarity).
- **Grounded RAG Q&A:** Answers questions strictly from retrieved PDF excerpts with page citations and relevance scores via `google-genai`.
- **Notes & Topic Explainer:** Generates short/detailed Markdown notes and beginner-friendly explanations.
- **Interactive Quiz & Study Progress:** Creates MCQs with instant grading, persists attempts, and flags weak topics (<70% accuracy) using `pandas`.

## Development Roadmap
- [x] **Phase 1:** Project setup, PDF upload interface, and text extraction
- [x] **Phase 2:** Text chunking & embeddings generation
- [x] **Phase 3:** FAISS semantic search index
- [x] **Phase 4:** RAG-based AI question answering with source citations
- [x] **Phase 5:** Automatic chapter notes & MCQ quiz generator
- [x] **Phase 6:** Study progress dashboard & weak-topic detection
- [x] **Phase 7:** Unit tests, live Streamlit app, and documentation

## Quick Start (Local)
```bash
python -m venv venv
# Windows PowerShell:
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env  # Add your GEMINI_API_KEY
streamlit run app.py
```

## Running Tests
```bash
pytest -v
```
