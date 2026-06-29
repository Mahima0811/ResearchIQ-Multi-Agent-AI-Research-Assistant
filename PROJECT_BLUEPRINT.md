# AI Research Intelligence Agent

## Positioning

Build this as a research intelligence workspace, not a simple chatbot.

The project should demonstrate multi-agent AI orchestration, retrieval augmented generation, source-grounded summarization, workflow transparency, and business-style analytics. The target story for resumes and MBA/data science placements:

> Designed and built a React + FastAPI multi-agent research intelligence platform that ingests documents, retrieves evidence, ranks sources, generates cited reports, and visualizes agent reasoning using LangGraph, local LLMs, vector search, and real-time workflow streaming.

## Upgrade From Abstract

The abstract currently describes a student helper that searches notes, calls Wikipedia, summarizes, and generates a final answer. Keep that foundation, but upgrade the project into a premium multi-agent product with these differentiators:

- Real multi-agent workflow instead of one sequential chain.
- React dashboard instead of Streamlit.
- Traceable agent timeline showing every step taken.
- Source-grounded answers with citations and confidence signals.
- Document upload, indexing, search, and collection management.
- Research report export for assignments, MBA case notes, and business briefs.
- Analytics dashboard showing source mix, retrieval scores, latency, and agent performance.

## Agent System

Use a supervisor-orchestrator pattern.

1. Query Planner Agent
   - Interprets the user question.
   - Classifies intent: explain, compare, summarize, case analysis, literature scan, report draft.
   - Creates a research plan and required subtasks.

2. Local Knowledge Agent
   - Searches uploaded PDFs, DOCX files, notes, and saved snippets.
   - Uses semantic search over a vector database.
   - Returns ranked passages with source metadata.

3. Web Knowledge Agent
   - Fetches Wikipedia and optional trusted public sources.
   - Keeps external evidence separate from local notes.
   - Stores source title, URL, summary, and retrieval timestamp.

4. Evidence Ranker Agent
   - Scores retrieved passages by relevance, freshness, source type, and duplication.
   - Selects the best evidence set for the answer.

5. Synthesis Agent
   - Produces a clean answer, executive summary, or structured report.
   - Adds citations tied to retrieved chunks.

6. Critic and Verification Agent
   - Checks whether the answer is supported by evidence.
   - Flags weak claims, missing citations, and contradictions.
   - Can trigger another retrieval pass when evidence is insufficient.

7. Export Agent
   - Converts the final output into Markdown, PDF-ready HTML, or DOCX-ready structure.
   - Creates outputs such as assignment answer, case brief, comparison matrix, or study notes.

## Recommended Tech Stack

Frontend:
- React + TypeScript + Vite
- Tailwind CSS
- shadcn/ui or a custom premium component layer
- TanStack Query for API state
- Zustand for lightweight client state
- Recharts for analytics
- React Flow or Mermaid rendering for agent workflow visualization

Backend:
- Python + FastAPI
- LangGraph for workflow orchestration
- Ollama for local LLM execution
- SQLite for app data and run history
- ChromaDB or FAISS for vector search
- SentenceTransformers or Ollama embeddings for local embeddings
- WebSocket or Server-Sent Events for live agent progress

Core integrations:
- Wikipedia API
- PDF/DOCX/TXT ingestion
- Optional arXiv or Crossref integration as a premium stretch feature

## Premium UI Direction

Create a dark, glass-neutral research console with restrained color, sharp spacing, and dense-but-readable panels.

Primary screens:

1. Research Workspace
   - Query composer
   - Agent timeline
   - Final answer panel
   - Source drawer with citations

2. Knowledge Library
   - Upload documents
   - View indexed files
   - Inspect extracted chunks
   - Delete/re-index documents

3. Agent Trace
   - Graph view of LangGraph nodes
   - Step-by-step event log
   - Tool calls, retrieved chunks, scores, and decisions

4. Analytics
   - Number of runs
   - Average retrieval score
   - Source distribution
   - Answer confidence
   - Latency by agent step

5. Report Studio
   - Choose output style: assignment, executive brief, MBA case note, literature summary
   - Edit generated answer
   - Export or copy final output

## Minimum Viable Version

Build these first:

1. React premium dashboard shell.
2. FastAPI backend with health endpoint.
3. Document upload and text extraction.
4. Local vector search.
5. LangGraph workflow with planner, retriever, synthesizer, critic.
6. Wikipedia retrieval.
7. Live run timeline streamed to the UI.
8. Cited final answer.
9. Run history stored in SQLite.

## Standout Features

Add these after the MVP:

- Citation heatmap showing which source chunks influenced the answer.
- Research quality score based on citation coverage and source diversity.
- Multi-format answer modes: concise, detailed, academic, executive.
- Compare mode for topics like "AI agents vs RAG systems".
- Dataset mode where the user uploads CSV files and asks research questions over both documents and data.
- Human-in-the-loop checkpoint before final answer generation.
- Agent replay so recruiters can see how the workflow reasoned step by step.
- Resume-ready demo dataset with climate change, business strategy, and AI research examples.

## Suggested Folder Structure

```text
AI_Research/
  frontend/
    src/
      components/
      features/
      pages/
      services/
      stores/
      styles/
  backend/
    app/
      agents/
      api/
      core/
      db/
      ingestion/
      retrieval/
      schemas/
      services/
    tests/
  data/
    uploads/
    vector_store/
  docs/
    architecture.md
    demo_script.md
    resume_points.md
```

## Resume Bullets

- Built a multi-agent research intelligence platform using React, FastAPI, LangGraph, Ollama, and vector search to generate cited research reports from uploaded documents and public sources.
- Implemented a supervisor-based AI workflow with planner, retrieval, ranking, synthesis, and verification agents, improving answer traceability and reducing unsupported claims.
- Designed a premium analytics dashboard to visualize source coverage, retrieval scores, latency, and agent execution traces for explainable AI workflows.
- Developed a local-first RAG pipeline with document ingestion, chunking, embeddings, SQLite run history, and live streaming of agent events to the frontend.

## First Build Order

1. Scaffold frontend and backend.
2. Create UI shell and visual design system.
3. Build backend health check and run API.
4. Implement file upload and document extraction.
5. Add vector indexing and search.
6. Build LangGraph multi-agent workflow.
7. Stream agent events into React.
8. Add citations and report rendering.
9. Polish demo data, README, screenshots, and resume bullets.

