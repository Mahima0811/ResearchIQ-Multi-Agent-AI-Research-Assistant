import re
import time
from typing import TypedDict
from uuid import uuid4

from langgraph.graph import END, StateGraph

from app.core.config import settings
from app.retrieval.search import rank_evidence, semantic_search
from app.schemas.research import (
    AgentEvent,
    AskRequest,
    AskResponse,
    ResearchRunRequest,
    ResearchRunResponse,
    SourceEvidence,
    VerificationDetail,
    ReportDetail,
    RunAnalytics
)
from app.services.history import save_run
from app.services.ollama import generate_with_ollama
from app.services.reports import create_report
from app.services.web_research import wikipedia_research


class ResearchState(TypedDict, total=False):
    run_id: str
    query: str
    mode: str
    plan: str
    local_evidence: list[SourceEvidence]
    web_evidence: list[SourceEvidence]
    ranked_evidence: list[SourceEvidence]
    answer: str
    confidence: int
    status: str
    report_path: str
    events: list[AgentEvent]
    verification_notes: str
    retrieval_latency_ms: float


async def run_research_workflow(payload: AskRequest) -> AskResponse:
    start_time = time.time()
    graph = _build_graph()
    state = await graph.ainvoke(
        {
            "run_id": str(uuid4()),
            "query": payload.query,
            "mode": payload.mode,
            "events": [],
            "status": "complete",
        }
    )
    
    execution_time_ms = (time.time() - start_time) * 1000
    retrieval_latency_ms = state.get("retrieval_latency_ms", 0.0)
    
    # Calculate citation coverage percentage
    answer_text = state.get("answer", "")
    citation_markers = re.findall(r"\[\d+\]", answer_text)
    sources_count = len(state.get("ranked_evidence", []))
    if sources_count > 0:
        unique_markers = len(set(citation_markers))
        citation_coverage_pct = min(100.0, round((unique_markers / sources_count) * 100.0, 1))
    else:
        citation_coverage_pct = 0.0

    response = AskResponse(
        run_id=state["run_id"],
        query=state["query"],
        answer=state["answer"],
        confidence=state["confidence"],
        workflow=state["events"],
        sources=state["ranked_evidence"],
        retrieved_documents=state.get("local_evidence", []),
        agent_trace=state["events"],
        analytics=RunAnalytics(
            execution_time_ms=round(execution_time_ms, 1),
            retrieval_latency_ms=round(retrieval_latency_ms, 1),
            citation_coverage_pct=citation_coverage_pct,
            sources_count=sources_count,
            confidence_score=state["confidence"]
        ),
        report=ReportDetail(
            markdown_path=state.get("report_path"),
            pdf_path=state.get("report_path").replace(".md", ".pdf") if state.get("report_path") else None,
            markdown_url=f"/api/report/{state['run_id']}?format=md",
            pdf_url=f"/api/report/{state['run_id']}?format=pdf",
            status="ready" if state.get("report_path") else "failed"
        ),
        verification=VerificationDetail(
            status=state["status"],
            notes=state.get("verification_notes", ""),
            claims_verified=sources_count,
            citations_checked=len(citation_markers)
        ),
        status=state["status"]
    )
    save_run(response, state.get("report_path"))
    return response


async def run_demo_workflow(payload: ResearchRunRequest) -> ResearchRunResponse:
    result = await run_research_workflow(AskRequest(query=payload.query, mode=payload.mode))
    return ResearchRunResponse(
        run_id=result.run_id,
        query=result.query,
        answer=result.answer,
        confidence=result.confidence,
        workflow=result.workflow,
        sources=result.sources,
        retrieved_documents=result.retrieved_documents,
        agent_trace=result.agent_trace,
        analytics=result.analytics,
        report=result.report,
        verification=result.verification,
        status=result.status,
        mode=payload.mode
    )


async def stream_demo_workflow(payload: ResearchRunRequest):
    result = await run_research_workflow(AskRequest(query=payload.query, mode=payload.mode))
    for event in result.workflow:
        yield event


def _build_graph():
    graph = StateGraph(ResearchState)
    graph.add_node("planner", _planner_agent)
    graph.add_node("retriever", _retriever_agent)
    graph.add_node("web_research", _web_research_agent)
    graph.add_node("ranker", _evidence_ranker_agent)
    graph.add_node("verifier", _verifier_agent)
    graph.add_node("writer", _report_writer_agent)
    graph.add_node("report", _report_export_agent)

    graph.set_entry_point("planner")
    graph.add_edge("planner", "retriever")
    graph.add_edge("retriever", "web_research")
    graph.add_edge("web_research", "ranker")
    graph.add_edge("ranker", "verifier")
    graph.add_edge("verifier", "writer")
    graph.add_edge("writer", "report")
    graph.add_edge("report", END)
    return graph.compile()


async def _planner_agent(state: ResearchState) -> ResearchState:
    query = state["query"]
    mode = state["mode"]
    
    prompt = f"""You are the Query Planner Agent.
Interpret the user question and create a research plan.
Question: {query}
Research Mode: {mode}

Generate a concise, professional research strategy (max 3 sentences).
"""
    plan = await generate_with_ollama(prompt, "You are a helpful planner.", max_tokens=150)
    
    return _with_event(
        state,
        "planner",
        "Planner Agent",
        "complete",
        f"Selected mode: {mode}. Plan: {plan}",
        "planned",
        {"plan": plan},
    )


async def _retriever_agent(state: ResearchState) -> ResearchState:
    start_time = time.time()
    local_evidence = semantic_search(state["query"], settings.max_retrieval_chunks)
    latency_ms = (time.time() - start_time) * 1000
    
    detail = (
        f"Retrieved {len(local_evidence)} relevant chunks from indexed documents in {latency_ms:.1f}ms."
        if local_evidence
        else "No indexed local document chunks matched the query."
    )
    return _with_event(
        state,
        "retriever",
        "Retriever Agent",
        "complete",
        detail,
        f"{len(local_evidence)} chunks",
        {"local_evidence": local_evidence, "retrieval_latency_ms": latency_ms},
    )


async def _web_research_agent(state: ResearchState) -> ResearchState:
    web_evidence = await wikipedia_research(state["query"])
    detail = (
        f"Added {len(web_evidence)} Wikipedia evidence snippets."
        if web_evidence
        else "Wikipedia research returned no usable evidence for this query."
    )
    return _with_event(
        state,
        "web_research",
        "Web Research Agent",
        "complete",
        detail,
        f"{len(web_evidence)} sources",
        {"web_evidence": web_evidence},
    )


async def _evidence_ranker_agent(state: ResearchState) -> ResearchState:
    evidence = rank_evidence([*state.get("local_evidence", []), *state.get("web_evidence", [])])
    
    seen = set()
    unique_evidence = []
    for item in evidence:
        norm = " ".join(item.excerpt.strip().lower().split())
        if norm not in seen:
            seen.add(norm)
            unique_evidence.append(item)
            
    selected = unique_evidence[:settings.max_retrieval_chunks]
    average = round(sum(item.relevance for item in selected) / max(len(selected), 1)) if selected else 0
    return _with_event(
        state,
        "ranker",
        "Evidence Ranker Agent",
        "complete",
        f"Ranked and filtered {len(selected)} unique source chunks. Average relevance: {average}%.",
        f"{average}%",
        {"ranked_evidence": selected},
    )


async def _verifier_agent(state: ResearchState) -> ResearchState:
    ranked_evidence = state.get("ranked_evidence", [])
    query = state["query"]
    plan = state.get("plan", "")
    
    evidence_text = "\n".join([f"- [{i+1}] ({e.source_type}): {e.excerpt}" for i, e in enumerate(ranked_evidence)])
    
    prompt = f"""You are the Verifier Agent.
Your task is to analyze the research query, the planner's strategy, and the retrieved evidence to:
1. Assess confidence (0-100).
2. Generate verification notes highlighting the strengths/weaknesses of the retrieved sources.

Query: {query}
Plan: {plan}
Retrieved Evidence:
{evidence_text}

Response format:
Confidence: <score between 0 and 100>
Notes: <verification notes>
"""
    response_text = await generate_with_ollama(
        prompt, 
        "You are the Verifier Agent. Be objective and critical. Do not write markdown tags.", 
        max_tokens=250
    )
    
    confidence = 70
    notes = response_text
    
    conf_match = re.search(r"Confidence:\s*(\d+)", response_text, re.IGNORECASE)
    if conf_match:
        try:
            confidence = int(conf_match.group(1))
            confidence = max(0, min(100, confidence))
        except ValueError:
            pass
            
    notes_match = re.search(r"Notes:\s*(.*)", response_text, re.IGNORECASE | re.DOTALL)
    if notes_match:
        notes = notes_match.group(1).strip()
        
    status = "complete" if confidence >= 55 else "needs_review"
    
    return _with_event(
        state,
        "verifier",
        "Verifier Agent",
        status,
        f"Verification score: {confidence}%. Notes: {notes}",
        f"{confidence}%",
        {"confidence": confidence, "verification_notes": notes, "status": status},
    )


async def _report_writer_agent(state: ResearchState) -> ResearchState:
    ranked_evidence = state.get("ranked_evidence", [])
    query = state["query"]
    plan = state.get("plan", "")
    confidence = state.get("confidence", 70)
    verification_notes = state.get("verification_notes", "")
    
    context = "\n\n".join(
        f"[{index + 1}] {source.source} ({source.source_type}, relevance {source.relevance}%): {source.excerpt}"
        for index, source in enumerate(ranked_evidence)
    )
    
    prompt = f"""You are the Report Writer Agent.
Generate a structured research report for:
Query: {query}

Research plan: {plan}
Confidence: {confidence}%
Verification notes: {verification_notes}

Source evidence:
{context}

You MUST output the report in this EXACT structure, including all headings:
# Executive Summary
<write summary here>

# Key Findings
<write key findings bullet list here>

# Evidence Table
| Citation | Source | Source Type | Relevance | Snippet |
|---|---|---|---|---|
<generate table rows with citations [1], [2], etc., source name, type, relevance %, and brief snippet summary>

# Source Citations
<cite each source matching the citation list [1], [2], etc.>

# Confidence
Confidence Score: {confidence}%
<elaborate on confidence score>

# Verification Notes
{verification_notes}

# Recommendations
<write recommendations here based on findings>
"""

    answer = await generate_with_ollama(
        prompt,
        "You are a professional Report Writer. Follow the exact Markdown headings requested. Never hallucinate citations.",
        max_tokens=800,
    )
    
    return _with_event(
        state,
        "writer",
        "Report Writer Agent",
        "complete",
        "Synthesized the final structured report with citations, evidence table, and recommendations.",
        "drafted",
        {"answer": answer},
    )


async def _report_export_agent(state: ResearchState) -> ResearchState:
    report_path = create_report(
        state["run_id"],
        state["query"],
        state["answer"],
        state["ranked_evidence"],
        state["events"],
        state["confidence"],
    )
    return _with_event(
        state,
        "report",
        "Report Export Agent",
        "complete",
        "Generated downloadable Markdown and PDF research reports.",
        "ready",
        {"report_path": str(report_path)},
    )


def _with_event(
    state: ResearchState,
    node: str,
    title: str,
    status: str,
    detail: str,
    score: str | None,
    updates: dict,
) -> ResearchState:
    current_events = state.get("events", [])
    filtered_events = [e for e in current_events if e.node != node]
    new_event = AgentEvent(node=node, title=title, status=status, detail=detail, score=score)
    events = [*filtered_events, new_event]
    return {**state, **updates, "events": events}

