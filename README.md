# ResearchIQ — Multi-Agent AI Research Assistant

**ResearchIQ** is a premium multi-agent AI research platform that helps users upload documents, ask research questions, retrieve source-backed evidence, verify claims, and generate polished reports through a transparent agent workflow.

It combines a modern React frontend with a FastAPI backend, LangGraph orchestration, Ollama-powered local LLM inference, and semantic document retrieval to create a real product-style research operating system.

---

## Demo Preview

### Workspace
<img width="934" height="433" alt="image" src="https://github.com/user-attachments/assets/e2094716-7a5e-4feb-bbb9-36fc4844daaa" />


### Library
<img width="917" height="421" alt="image" src="https://github.com/user-attachments/assets/75b8b98d-0a86-49ab-abac-61ca33e69c6c" />


### Agent Trace
<img width="936" height="413" alt="image" src="https://github.com/user-attachments/assets/5de9fbfb-50f4-40cd-9d9e-399248e18099" />


### Analytics
<img width="937" height="433" alt="image" src="https://github.com/user-attachments/assets/dfda3bbc-d15d-462b-84dc-a4edef6938ae" />


### Report Studio
<img width="930" height="416" alt="image" src="https://github.com/user-attachments/assets/2e0379cb-3855-4ec3-bcc6-2507899f2b4e" />


---

## Why This Project Stands Out

- **Real multi-agent workflow** with planner, retriever, web research, evidence ranking, verifier, and report writer roles
- **Source-grounded answers** with confidence scoring and traceability
- **Semantic retrieval** over uploaded documents and indexed knowledge
- **Premium React UI** with a polished enterprise-style dashboard
- **Report generation** for executive-ready outputs
- **Placement-ready design** that demonstrates AI + product thinking + backend engineering

---

## Key Features

### Research Workspace
- Ask research-grade questions
- View live agent workflow
- See answer, confidence, and traceable sources
- Upload PDFs, DOCX, and text files
- Download a structured report

### Document Intelligence
- Semantic indexing of uploaded content
- Chunking and embedding pipeline
- Source cards with relevance scores
- Support for local knowledge + web augmentation

### Multi-Agent System
- **Planner Agent** creates the research strategy
- **Retriever Agent** gathers relevant evidence
- **Web Research Agent** adds public context when needed
- **Evidence Ranker Agent** removes duplicates and ranks sources
- **Verifier Agent** checks claim support
- **Report Writer Agent** generates the final report

### Analytics & Traceability
- Query history
- Agent timeline
- Confidence score
- Retrieval metrics
- Indexed document stats
- Source coverage insights

---

## Tech Stack

### Frontend
- React
- TypeScript
- Vite
- Tailwind CSS
- shadcn/ui
- Framer Motion

### Backend
- FastAPI
- LangGraph
- LangChain
- Ollama
- Python

### Retrieval & Storage
- ChromaDB / vector search
- SQLite
- File-based document storage

---

## Architecture

```text
User
  ↓
React Frontend
  ↓
FastAPI Backend
  ↓
LangGraph Orchestration
  ↓
Planner → Retriever → Web Research → Evidence Ranker → Verifier → Report Writer
  ↓
Structured Answer + Sources + Confidence + Report

---

# How It Works

1. **User uploads documents** (PDF, DOCX, TXT) or enters a research question.
2. **Planner Agent** analyzes the query and creates a research strategy.
3. **Retriever Agent** searches indexed documents using semantic search.
4. **Web Research Agent** gathers additional information from trusted public sources (when enabled).
5. **Evidence Ranker Agent** removes duplicate evidence and ranks sources based on relevance and quality.
6. **Verifier Agent** validates whether every claim is supported by retrieved evidence.
7. **Report Writer Agent** synthesizes the final research report with citations and confidence scores.
8. **React Dashboard** displays the answer, agent trace, analytics, evidence, and allows downloading the report.

---

# Folder Structure

```text
ResearchIQ/
│
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── agents/
│   │   │   ├── planner.py
│   │   │   ├── retriever.py
│   │   │   ├── web_research.py
│   │   │   ├── evidence_ranker.py
│   │   │   ├── verifier.py
│   │   │   └── report_writer.py
│   │   │
│   │   ├── services/
│   │   │   ├── embeddings.py
│   │   │   ├── llm.py
│   │   │   ├── vectorstore.py
│   │   │   └── parser.py
│   │   │
│   │   ├── routers/
│   │   ├── models/
│   │   ├── schemas/
│   │   └── core/
│   │
│   ├── data/
│   ├── uploads/
│   ├── tests/
│   ├── requirements.txt
│   └── run_api.py
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── services/
│   │   ├── hooks/
│   │   ├── assets/
│   │   └── App.tsx
│   │
│   ├── public/
│   ├── package.json
│   ├── vite.config.ts
│   └── tailwind.config.js
│
├── docs/
│   ├── screenshots/
│   └── architecture.png
│
├── README.md
├── LICENSE
└── .gitignore
```

---

# Setup Instructions

## Prerequisites

- Python 3.11 or above
- Node.js 18+
- Ollama
- Git

---

# API Endpoints

| Method | Endpoint | Description |
|---------|----------|-------------|
| GET | `/` | Health Check |
| POST | `/ask` | Submit research query |
| POST | `/upload` | Upload research documents |
| GET | `/documents` | List indexed documents |
| GET | `/trace` | Agent execution trace |
| GET | `/analytics` | Research analytics |
| GET | `/report` | Generate downloadable report |

---

# Use Cases

- AI Research Assistant
- MBA Research Projects
- Competitive Intelligence
- Academic Literature Review
- Corporate Knowledge Search
- Investment Research
- Healthcare Research
- Legal Document Analysis
- Executive Brief Generation
- Decision Support Systems

---

# Future Enhancements

- Real-time streaming responses
- Multi-user authentication
- OCR support for scanned PDFs
- Image understanding
- Multi-modal document search
- Knowledge Graph integration
- Voice-based querying
- PDF & DOCX report export
- Docker deployment
- Kubernetes support
- Cloud deployment (AWS / Azure / GCP)
- Team collaboration workspace
- Conversation memory
- Custom LLM selection
- Advanced analytics dashboard

---

# Performance Highlights

- Multi-agent orchestration using LangGraph
- Source-grounded responses with citations
- Transparent reasoning workflow
- Local document semantic retrieval
- Modern React dashboard
- Confidence scoring
- Report generation
- Interactive analytics
- Enterprise-inspired UI
---

# License

This project is intended for educational, research, and portfolio purposes.

---

# Acknowledgements

Built using:

- React
- TypeScript
- Vite
- Tailwind CSS
- FastAPI
- LangGraph
- LangChain
- Ollama
- ChromaDB
- SQLite
- Python
