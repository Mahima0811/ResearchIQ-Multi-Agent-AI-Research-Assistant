# Architecture

ResearchIQ is designed as a local-first multi-agent research workspace.

## Frontend

- React + TypeScript + Vite
- Premium dashboard shell with workspace, library, agent trace, analytics, and report studio
- WebSocket-ready API layer for live agent events

## Backend

- FastAPI service
- LangGraph-ready agent orchestration package
- Document ingestion route
- Research run route
- WebSocket run streaming route

## Agent Flow

```mermaid
flowchart LR
  User["User query"] --> Planner["Query Planner"]
  Planner --> Local["Local Knowledge Agent"]
  Planner --> Web["Web Knowledge Agent"]
  Local --> Ranker["Evidence Ranker"]
  Web --> Ranker
  Ranker --> Synthesis["Synthesis Agent"]
  Synthesis --> Critic["Verification Critic"]
  Critic --> Report["Final Answer + Citations"]
```

## Next Implementation Steps

1. Replace demo workflow with a LangGraph `StateGraph`.
2. Add document extraction for PDF, DOCX, TXT, and Markdown.
3. Add embeddings and vector search.
4. Persist runs, evidence, and documents in SQLite.
5. Connect frontend actions to the real backend run API.

