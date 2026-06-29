import hashlib
import re
import time
from pathlib import Path

from fastapi import APIRouter, HTTPException, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse

from app.agents.workflow import run_demo_workflow, run_research_workflow, stream_demo_workflow, _build_graph
from app.db.database import get_db
from app.ingestion.pipeline import ingest_upload, list_documents
from app.schemas.research import (
    AnalyticsResponse,
    AskRequest,
    AskResponse,
    AuthRequest,
    AuthResponse,
    DocumentRecord,
    HealthResponse,
    ResearchRunRequest,
    ResearchRunResponse,
    ReportRecord,
    UploadResponse,
    RunAnalytics,
    ReportDetail,
    VerificationDetail,
)
from app.services.history import get_analytics, get_report_path, get_reports, get_trace, save_run
from app.services.ollama import OllamaUnavailableError
from uuid import uuid4

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(status="ok", service="research-intelligence-api")


@router.post("/auth/register", response_model=AuthResponse)
async def register(payload: AuthRequest) -> AuthResponse:
    try:
        with get_db() as conn:
            cursor = conn.execute(
                "INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
                (payload.name or payload.email.split("@")[0], payload.email.lower(), _hash_password(payload.password)),
            )
            user_id = int(cursor.lastrowid)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Registration failed: {exc}") from exc
    return AuthResponse(status="signed_in", user={"id": user_id, "email": payload.email.lower()})


@router.post("/auth/login", response_model=AuthResponse)
async def login(payload: AuthRequest) -> AuthResponse:
    with get_db() as conn:
        user = conn.execute(
            "SELECT id, email, name FROM users WHERE email = ? AND password IN (?, ?)",
            (payload.email.lower(), _hash_password(payload.password), payload.password),
        ).fetchone()
    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    return AuthResponse(status="signed_in", user=dict(user))


@router.post("/ask", response_model=AskResponse)
async def ask(payload: AskRequest) -> AskResponse:
    try:
        return await run_research_workflow(payload)
    except OllamaUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Research workflow failed: {exc}") from exc


@router.post("/runs", response_model=ResearchRunResponse)
async def create_run(payload: ResearchRunRequest) -> ResearchRunResponse:
    try:
        return await run_demo_workflow(payload)
    except OllamaUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.websocket("/runs/stream")
async def stream_run(websocket: WebSocket) -> None:
    await websocket.accept()
    try:
        payload = await websocket.receive_json()
        request = ResearchRunRequest(**payload)
        
        graph = _build_graph()
        run_id = str(uuid4())
        state = {
            "run_id": run_id,
            "query": request.query,
            "mode": request.mode,
            "events": [],
            "status": "complete",
        }
        
        final_state = state
        start_time = time.time()
        
        async for event_data in graph.astream(state):
            for node_name, node_state in event_data.items():
                final_state = {**final_state, **node_state}
                events = node_state.get("events", [])
                if events:
                    await websocket.send_json({
                        "type": "event",
                        "event": events[-1].model_dump()
                    })
                    
        execution_time_ms = (time.time() - start_time) * 1000
        retrieval_latency_ms = final_state.get("retrieval_latency_ms", 0.0)
        
        answer_text = final_state.get("answer", "")
        citation_markers = re.findall(r"\[\d+\]", answer_text)
        sources_count = len(final_state.get("ranked_evidence", []))
        if sources_count > 0:
            unique_markers = len(set(citation_markers))
            citation_coverage_pct = min(100.0, round((unique_markers / sources_count) * 100.0, 1))
        else:
            citation_coverage_pct = 0.0

        response = AskResponse(
            run_id=final_state["run_id"],
            query=final_state["query"],
            answer=final_state["answer"],
            confidence=final_state["confidence"],
            workflow=final_state["events"],
            sources=final_state["ranked_evidence"],
            retrieved_documents=final_state.get("local_evidence", []),
            agent_trace=final_state["events"],
            analytics=RunAnalytics(
                execution_time_ms=round(execution_time_ms, 1),
                retrieval_latency_ms=round(retrieval_latency_ms, 1),
                citation_coverage_pct=citation_coverage_pct,
                sources_count=sources_count,
                confidence_score=final_state["confidence"]
            ),
            report=ReportDetail(
                markdown_path=final_state.get("report_path"),
                pdf_path=final_state.get("report_path").replace(".md", ".pdf") if final_state.get("report_path") else None,
                markdown_url=f"/api/report/{final_state['run_id']}?format=md",
                pdf_url=f"/api/report/{final_state['run_id']}?format=pdf",
                status="ready" if final_state.get("report_path") else "failed"
            ),
            verification=VerificationDetail(
                status=final_state["status"],
                notes=final_state.get("verification_notes", ""),
                claims_verified=sources_count,
                citations_checked=len(citation_markers)
            ),
            status=final_state["status"]
        )
        
        save_run(response, final_state.get("report_path"))
        
        await websocket.send_json({
            "type": "final",
            "result": response.model_dump()
        })
        
    except WebSocketDisconnect:
        return
    except Exception as exc:
        await websocket.send_json({
            "type": "error",
            "detail": str(exc)
        })
    finally:
        try:
            await websocket.close()
        except Exception:
            pass


@router.post("/upload", response_model=UploadResponse)
async def upload(file: UploadFile) -> UploadResponse:
    try:
        return UploadResponse(**await ingest_upload(file))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Upload failed: {exc}") from exc


@router.post("/documents", response_model=UploadResponse)
async def upload_document(file: UploadFile) -> UploadResponse:
    return await upload(file)


@router.get("/library", response_model=list[DocumentRecord])
async def library() -> list[DocumentRecord]:
    return [DocumentRecord(**item) for item in list_documents()]


@router.get("/trace/{run_id}")
async def trace(run_id: str):
    return {"run_id": run_id, "workflow": [event.model_dump() for event in get_trace(run_id)]}


@router.get("/analytics", response_model=AnalyticsResponse)
async def analytics() -> AnalyticsResponse:
    return AnalyticsResponse(**get_analytics())


@router.get("/reports", response_model=list[ReportRecord])
async def reports() -> list[ReportRecord]:
    return [ReportRecord(**item) for item in get_reports()]


@router.get("/report/{run_id}")
async def report(run_id: str, format: str = "md") -> FileResponse:
    path = get_report_path(run_id)
    if not path or not Path(path).exists():
        raise HTTPException(status_code=404, detail="Report is not available for this run.")
        
    if format.lower() == "pdf":
        pdf_path = Path(path).with_suffix(".pdf")
        if pdf_path.exists():
            return FileResponse(
                str(pdf_path),
                filename=f"researchiq-report-{run_id}.pdf",
                media_type="application/pdf"
            )
        else:
            raise HTTPException(status_code=404, detail="PDF report version was not found.")
            
    return FileResponse(
        path,
        filename=f"researchiq-report-{run_id}.md",
        media_type="text/markdown"
    )


def _hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()

