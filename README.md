# AI Research Intelligence Agent

A premium React + FastAPI multi-agent research workspace based on the project abstract.

## Current Status

This repository now includes:

- A React + TypeScript + Vite premium research console.
- A FastAPI backend with auth, upload, ask, trace, analytics, library, and report endpoints.
- A LangGraph multi-agent workflow with planner, retriever, web research, ranker, writer, verifier, and report export nodes.
- PDF/DOCX/TXT/Markdown ingestion with SQLite metadata and local vector retrieval.
- Ollama llama3 synthesis with clear API errors when Ollama is unavailable or times out.
- Source evidence cards, confidence scoring, run history, analytics, and downloadable Markdown reports.

## Run Locally

Frontend:

```bash
cd frontend
npm install
npm run dev -- --port 5179
```

Backend:

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8765
```

Frontend runs on `http://127.0.0.1:5179`.
Backend runs on `http://127.0.0.1:8765`.

Before asking research questions, make sure Ollama is running and llama3 is installed:

```bash
ollama pull llama3
ollama serve
```

If another terminal already has Ollama running, only `ollama pull llama3` is needed once.
