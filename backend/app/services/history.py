from app.db.database import get_db
from app.schemas.research import AgentEvent, AskResponse, SourceEvidence


def save_run(response: AskResponse, report_path: str | None) -> None:
    with get_db() as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO runs
            (id, query, mode, answer, confidence, status, retrieved_count, report_path,
             execution_time_ms, retrieval_latency_ms, citation_coverage_pct, sources_count)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                response.run_id,
                response.query,
                "assignment",
                response.answer,
                response.confidence,
                response.status,
                len(response.sources),
                report_path,
                response.analytics.execution_time_ms,
                response.analytics.retrieval_latency_ms,
                response.analytics.citation_coverage_pct,
                response.analytics.sources_count,
            ),
        )
        conn.execute("DELETE FROM run_sources WHERE run_id = ?", (response.run_id,))
        conn.execute("DELETE FROM workflow_events WHERE run_id = ?", (response.run_id,))
        for source in response.sources:
            conn.execute(
                """
                INSERT INTO run_sources
                (run_id, source, source_type, relevance, excerpt, document_id)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    response.run_id,
                    source.source,
                    source.source_type,
                    source.relevance,
                    source.excerpt,
                    source.document_id,
                ),
            )
        for event in response.workflow:
            conn.execute(
                """
                INSERT INTO workflow_events (run_id, node, title, status, detail, score)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (response.run_id, event.node, event.title, event.status, event.detail, event.score),
            )


def get_trace(run_id: str) -> list[AgentEvent]:
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT node, title, status, detail, score
            FROM workflow_events
            WHERE run_id = ?
            ORDER BY id ASC
            """,
            (run_id,),
        ).fetchall()
    return [AgentEvent(**dict(row)) for row in rows]


def get_reports() -> list[dict]:
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT MIN(id) AS run_id, query, MAX(confidence) AS confidence, status,
                   CASE WHEN MAX(report_path) IS NULL THEN 0 ELSE 1 END AS report_ready,
                   MAX(created_at) AS created_at
            FROM runs
            GROUP BY query
            ORDER BY created_at DESC
            LIMIT 20
            """
        ).fetchall()
    return [dict(row) for row in rows]


def get_report_path(run_id: str) -> str | None:
    with get_db() as conn:
        row = conn.execute("SELECT report_path FROM runs WHERE id = ?", (run_id,)).fetchone()
    return row["report_path"] if row else None


def get_analytics() -> dict:
    with get_db() as conn:
        total_runs = conn.execute("SELECT COUNT(*) AS count FROM runs").fetchone()["count"]
        total_documents = conn.execute("SELECT COUNT(*) AS count FROM documents").fetchone()["count"]
        
        avg = conn.execute(
            """
            SELECT AVG(confidence) AS confidence,
                   AVG(retrieved_count) AS retrieved,
                   AVG(execution_time_ms) AS execution_time,
                   AVG(retrieval_latency_ms) AS retrieval_latency,
                   AVG(citation_coverage_pct) AS citation_coverage,
                   AVG(sources_count) AS sources
            FROM runs
            """
        ).fetchone()
        
        distribution = conn.execute(
            """
            SELECT source_type AS label, COUNT(*) AS value
            FROM run_sources
            GROUP BY source_type
            ORDER BY value DESC
            """
        ).fetchall()
        
        recent = conn.execute(
            """
            SELECT MIN(id) AS run_id, query, MAX(confidence) AS confidence, 
                   MAX(retrieved_count) AS retrieved_count, status, MAX(created_at) AS created_at
            FROM runs
            GROUP BY query
            ORDER BY created_at DESC
            LIMIT 6
            """
        ).fetchall()

    return {
        "total_runs": total_runs,
        "total_documents": total_documents,
        "average_confidence": round(avg["confidence"] or 0),
        "average_retrieved": round(avg["retrieved"] or 0),
        "average_execution_time": round(avg["execution_time"] or 0),
        "average_retrieval_latency": round(avg["retrieval_latency"] or 0),
        "average_citation_coverage": round(avg["citation_coverage"] or 0),
        "average_sources": round(avg["sources"] or 0),
        "source_distribution": [dict(row) for row in distribution],
        "recent_runs": [dict(row) for row in recent],
    }


