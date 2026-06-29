import { ChangeEvent, useEffect, useMemo, useRef, useState } from "react";
import {
  ArrowDownToLine,
  ArrowUpRight,
  BookOpenCheck,
  BrainCircuit,
  ChevronRight,
  ClipboardList,
  FileText,
  Gauge,
  Layers3,
  Library,
  Loader2,
  LogIn,
  MessageSquareText,
  PanelRightOpen,
  Play,
  RefreshCw,
  Search,
  ShieldCheck,
  UploadCloud,
  UserPlus
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis
} from "recharts";
import {
  AgentEvent,
  AnalyticsResponse,
  AskResponse,
  DocumentRecord,
  ResearchMode,
  ReportRecord,
  askResearch,
  getAnalytics,
  getLibrary,
  getReports,
  reportUrl,
  signIn,
  signUp,
  uploadDocument
} from "./services/api";
import { workflowNodes } from "./data/demo";

const DEFAULT_QUERY =
  "What are the main causes and effects of climate change? Use my notes and cite the strongest evidence.";

const emptyAnalytics: AnalyticsResponse = {
  total_runs: 0,
  total_documents: 0,
  average_confidence: 0,
  average_retrieved: 0,
  average_execution_time: 0,
  average_retrieval_latency: 0,
  average_citation_coverage: 0,
  average_sources: 0,
  source_distribution: [],
  recent_runs: []
};

export function App() {
  const [query, setQuery] = useState(DEFAULT_QUERY);
  const [mode, setMode] = useState<ResearchMode>("assignment");
  const [result, setResult] = useState<AskResponse | null>(null);
  const [library, setLibrary] = useState<DocumentRecord[]>([]);
  const [analytics, setAnalytics] = useState<AnalyticsResponse>(emptyAnalytics);
  const [reports, setReports] = useState<ReportRecord[]>([]);
  const [isAsking, setIsAsking] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [authStatus, setAuthStatus] = useState("Guest workspace");
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const workflow = result?.workflow ?? initialWorkflow();
  const sources = result?.sources ?? [];
  const latestReport = result?.run_id && result.run_id !== "running" ? result.run_id : reports.find((report) => report.report_ready)?.run_id;

  const metrics = useMemo(
    () => [
      { label: "Avg confidence", value: `${analytics.average_confidence}%`, icon: Gauge },
      { label: "Indexed docs", value: String(analytics.total_documents), icon: Library },
      { label: "Research runs", value: String(analytics.total_runs), icon: BrainCircuit },
      { label: "Retrieval latency", value: `${(analytics.average_retrieval_latency || 0).toFixed(0)} ms`, icon: BookOpenCheck },
      { label: "Average sources", value: String(analytics.average_sources || 0), icon: ClipboardList },
      { label: "Citation coverage", value: `${analytics.average_citation_coverage || 0}%`, icon: ShieldCheck },
      { label: "Agent execution time", value: `${((analytics.average_execution_time || 0) / 1000).toFixed(1)}s`, icon: Layers3 }
    ],
    [analytics]
  );

  useEffect(() => {
    void refreshData();
  }, []);

  async function refreshData() {
    setIsRefreshing(true);
    setError(null);
    try {
      const [libraryData, analyticsData, reportsData] = await Promise.all([
        getLibrary(),
        getAnalytics(),
        getReports()
      ]);
      setLibrary(libraryData);
      setAnalytics(analyticsData);
      setReports(reportsData);
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Unable to refresh workspace data.");
    } finally {
      setIsRefreshing(false);
    }
  }

  async function handleAsk() {
    setIsAsking(true);
    setError(null);
    
    const initWorkflowList: AgentEvent[] = [
      { node: "planner", title: "Planner Agent", status: "running", detail: "Planner running...", score: "planned" },
      { node: "retriever", title: "Retriever Agent", status: "queued", detail: "Retriever searching...", score: "ready" },
      { node: "web_research", title: "Web Research Agent", status: "queued", detail: "Web searching...", score: "ready" },
      { node: "ranker", title: "Evidence Ranker Agent", status: "queued", detail: "Ranking evidence...", score: "ready" },
      { node: "verifier", title: "Verifier Agent", status: "queued", detail: "Verifier checking...", score: "ready" },
      { node: "writer", title: "Report Writer Agent", status: "queued", detail: "Writing report...", score: "ready" }
    ];

    setResult({
      run_id: "running",
      query,
      answer: "",
      sources: [],
      workflow: initWorkflowList,
      retrieved_documents: [],
      agent_trace: initWorkflowList,
      confidence: 0,
      status: "running",
      analytics: {
        execution_time_ms: 0,
        retrieval_latency_ms: 0,
        citation_coverage_pct: 0,
        sources_count: 0,
        confidence_score: 0
      },
      report: {
        markdown_path: null,
        pdf_path: null,
        markdown_url: null,
        pdf_url: null,
        status: "processing"
      },
      verification: {
        status: "running",
        notes: "",
        claims_verified: 0,
        citations_checked: 0
      }
    });

    const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
    const isLocal = window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1";
    const wsHost = isLocal ? "127.0.0.1:8765" : window.location.host;
    const wsUrl = `${protocol}//${wsHost}/api/runs/stream`;

    try {
      const ws = new WebSocket(wsUrl);
      
      ws.onopen = () => {
        ws.send(JSON.stringify({ query, mode }));
      };
      
      ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        if (data.type === "event") {
          const agentEvent = data.event as AgentEvent;
          setResult((current) => {
            if (!current) return null;
            
            const updatedWorkflow = current.workflow.map(w => 
              w.node === agentEvent.node ? agentEvent : w
            );
            
            const nodeOrder = ["planner", "retriever", "web_research", "ranker", "verifier", "writer"];
            const currentIndex = nodeOrder.indexOf(agentEvent.node);
            if (currentIndex !== -1 && currentIndex < nodeOrder.length - 1) {
              const nextNode = nodeOrder[currentIndex + 1];
              const nextIndex = updatedWorkflow.findIndex(w => w.node === nextNode);
              if (nextIndex !== -1 && updatedWorkflow[nextIndex].status !== "complete") {
                updatedWorkflow[nextIndex] = {
                  ...updatedWorkflow[nextIndex],
                  status: "running",
                  detail: getRunningDetail(nextNode)
                };
              }
            }
            
            return {
              ...current,
              workflow: updatedWorkflow,
              agent_trace: updatedWorkflow
            };
          });
        } else if (data.type === "final") {
          const finalResult = data.result;
          setResult(finalResult);
          setIsAsking(false);
          void refreshData();
          ws.close();
        } else if (data.type === "error") {
          setError(data.detail);
          setIsAsking(false);
          ws.close();
        }
      };
      
      ws.onerror = (err) => {
        console.error("WS error, falling back to HTTP", err);
        void handleAskHTTP();
      };
      
    } catch (exc) {
      console.error("WS initiation failed, falling back to HTTP", exc);
      await handleAskHTTP();
    }
  }

  function getRunningDetail(node: string): string {
    switch (node) {
      case "planner": return "Planner running...";
      case "retriever": return "Retriever searching...";
      case "web_research": return "Web searching...";
      case "ranker": return "Ranking evidence...";
      case "verifier": return "Verifier checking...";
      case "writer": return "Writing report...";
      default: return "Running...";
    }
  }

  async function handleAskHTTP() {
    try {
      const response = await askResearch(query, mode);
      setResult(response);
      await refreshData();
    } catch (exc) {
      const message = exc instanceof Error ? exc.message : "Research workflow failed.";
      setError(message);
      setResult(null);
    } finally {
      setIsAsking(false);
    }
  }

  async function handleUpload(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    if (!file) return;
    setIsUploading(true);
    setError(null);
    try {
      await uploadDocument(file);
      await refreshData();
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Upload failed.");
    } finally {
      setIsUploading(false);
      event.target.value = "";
    }
  }

  async function handleSignIn() {
    setError(null);
    try {
      const response = await signIn();
      setAuthStatus(`Signed in as ${response.user.email}`);
    } catch {
      const response = await signUp();
      setAuthStatus(`Signed up as ${response.user.email}`);
    }
  }

  async function handleSignUp() {
    setError(null);
    try {
      const response = await signUp();
      setAuthStatus(`Signed up as ${response.user.email}`);
    } catch (exc) {
      setError(exc instanceof Error ? exc.message : "Sign up failed.");
    }
  }

  function downloadReport(format: "pdf" | "md" = "pdf") {
    if (!latestReport) {
      setError("Generate a research answer before downloading a report.");
      return;
    }
    window.open(`${reportUrl(latestReport)}&format=${format}`, "_blank", "noopener,noreferrer");
  }

  return (
    <main className="app-shell">
      <aside className="sidebar" aria-label="Primary navigation">
        <button className="brand-lockup brand-button" onClick={() => window.scrollTo({ top: 0, behavior: "smooth" })}>
          <div className="brand-mark">
            <BrainCircuit size={22} />
          </div>
          <div>
            <p className="eyebrow">Multi-agent RAG</p>
            <h1>ResearchIQ</h1>
          </div>
        </button>

        <nav className="nav-list">
          <a className="nav-item active" href="#workspace">
            <MessageSquareText size={18} /> Workspace
          </a>
          <a className="nav-item" href="#library">
            <Library size={18} /> Library
          </a>
          <a className="nav-item" href="#trace">
            <Layers3 size={18} /> Agent Trace
          </a>
          <a className="nav-item" href="#analytics">
            <Gauge size={18} /> Analytics
          </a>
          <a className="nav-item" href="#report">
            <FileText size={18} /> Report Studio
          </a>
        </nav>

        <section className="side-panel">
          <p className="eyebrow">Session</p>
          <strong>{authStatus}</strong>
          <div className="stack-list">
            <span>React</span>
            <span>FastAPI</span>
            <span>LangGraph</span>
            <span>Ollama llama3</span>
          </div>
        </section>
      </aside>

      <section className="content">
        <header className="topbar">
          <div>
            <p className="eyebrow">AI Research Intelligence Agent</p>
            <h2>Source-grounded answers with transparent agent reasoning.</h2>
          </div>
          <div className="topbar-actions">
            <button className="icon-button" aria-label="Refresh" title="Refresh" onClick={refreshData}>
              <RefreshCw size={18} className={isRefreshing ? "spin" : ""} />
            </button>
            <button className="secondary-button" onClick={() => window.scrollTo({ top: 0, behavior: "smooth" })}>
              <PanelRightOpen size={17} /> Back to landing
            </button>
            <button className="secondary-button" onClick={handleSignIn}>
              <LogIn size={17} /> Sign in
            </button>
            <button className="secondary-button" onClick={handleSignUp}>
              <UserPlus size={17} /> Sign up
            </button>
            <button className="primary-button" onClick={handleAsk} disabled={isAsking}>
              {isAsking ? <Loader2 size={17} className="spin" /> : <Play size={17} />}
              Ask AI
            </button>
          </div>
        </header>

        {error && (
          <div className="error-banner" role="alert">
            <strong>Action needed</strong>
            <span>{error}</span>
          </div>
        )}

        <section id="workspace" className="workspace-grid">
          <div className="query-panel">
            <div className="panel-heading">
              <div>
                <p className="eyebrow">Research workspace</p>
                <h3>Ask a research-grade question</h3>
              </div>
              <span className={`status-pill ${isAsking ? "live" : ""}`}>
                {isAsking ? "Running agents" : "Live trace ready"}
              </span>
            </div>

            <div className="query-box">
              <Search size={20} />
              <textarea value={query} onChange={(event) => setQuery(event.target.value)} aria-label="Research question" />
            </div>

            <div className="mode-row" aria-label="Answer mode">
              {(["assignment", "executive", "academic", "brief"] as ResearchMode[]).map((item) => (
                <button className={`mode ${mode === item ? "active" : ""}`} onClick={() => setMode(item)} key={item}>
                  {label(item)}
                </button>
              ))}
            </div>

            <div className="workflow-strip" id="trace">
              {workflowNodes.map((node, index) => (
                <div className="workflow-node" key={node.label}>
                  <div className="node-icon">
                    <node.icon size={18} />
                  </div>
                  <span>{node.label}</span>
                  {index < workflowNodes.length - 1 && <ChevronRight size={16} />}
                </div>
              ))}
            </div>

            <div className="action-row">
              <button className="run-button" onClick={handleAsk} disabled={isAsking || query.trim().length < 5}>
                {isAsking ? <Loader2 size={20} className="spin" /> : <BrainCircuit size={20} />}
                {isAsking ? "Agents researching..." : "Start multi-agent research"}
              </button>
              <button className="secondary-button full" onClick={() => fileInputRef.current?.click()} disabled={isUploading}>
                {isUploading ? <Loader2 size={18} className="spin" /> : <UploadCloud size={18} />}
                Upload source
              </button>
              <input ref={fileInputRef} className="file-input" type="file" accept=".pdf,.docx,.txt,.md" onChange={handleUpload} />
            </div>
          </div>

          <div className="answer-panel">
            <div className="panel-heading">
              <div>
                <p className="eyebrow">Generated answer</p>
                <h3>{result ? "Research synthesis" : "Awaiting first run"}</h3>
              </div>
              <span className="status-pill">{result ? `${result.confidence}% verified` : "No run yet"}</span>
            </div>

            <article className="answer-content">
              {isAsking && !result?.answer ? (
                <p className="empty-state">Planner, retriever, web research, ranker, verifier, and writer agents are preparing a grounded answer.</p>
              ) : result?.answer ? (
                result.answer.split("\n").map((paragraph, index) => <p key={index}>{paragraph}</p>)
              ) : (
                <p className="empty-state">Upload documents or ask a question to generate a cited, source-backed research answer.</p>
              )}
            </article>

            <div className="confidence-wrap">
              <div className="confidence-bar">
                <span style={{ width: `${result?.confidence ?? 0}%` }} />
              </div>
              <strong>{sources.length} retrieved sources</strong>
            </div>

            <div className="citation-row">
              {sources.length ? sources.slice(0, 4).map((source, index) => <span key={`${source.source}-${index}`}>[{index + 1}] {source.source}</span>) : <span>No citations yet</span>}
            </div>
          </div>
        </section>

        <section className="lower-grid">
          <div className="agent-panel">
            <div className="panel-heading">
              <div>
                <p className="eyebrow">Agent timeline</p>
                <h3>Supervisor workflow</h3>
              </div>
              <ShieldCheck size={20} />
            </div>
            <div className="timeline">
              {workflow.map((step) => (
                <div className={`timeline-item ${step.status}`} key={`${step.node}-${step.title}`}>
                  <div className="timeline-icon">
                    {step.status === "running" ? <Loader2 size={18} className="spin" /> : <Layers3 size={18} />}
                  </div>
                  <div>
                    <div className="timeline-title">
                      <strong>{step.title}</strong>
                      <span>{step.score ?? step.status}</span>
                    </div>
                    <p>{step.detail}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="evidence-panel">
            <div className="panel-heading">
              <div>
                <p className="eyebrow">Source drawer</p>
                <h3>Ranked evidence</h3>
              </div>
              <BookOpenCheck size={20} />
            </div>
            <div className="evidence-list">
              {sources.length ? (
                sources.map((card, index) => (
                  <article className="evidence-card" key={`${card.source}-${index}`} style={{ display: "flex", flexDirection: "column", gap: "6px" }}>
                    <div className="evidence-topline">
                      <strong style={{ fontSize: "0.95rem" }}>{card.source}</strong>
                      <span className="status-pill live" style={{ padding: "3px 8px", fontSize: "0.75rem" }}>{card.relevance}% confidence</span>
                    </div>
                    <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.76rem", color: "#8fa1b8" }}>
                      <span>{card.source_type}</span>
                      <span>Page {card.page}</span>
                      <span>Score: {card.score}</span>
                    </div>
                    <p style={{ marginTop: "4px", fontSize: "0.85rem", color: "#edf5ff", fontStyle: "italic" }}>"{card.excerpt}"</p>
                  </article>
                ))
              ) : (
                <p className="empty-state">Source cards appear here after retrieval. Uploaded documents will be cited by name, page, similarity score, and confidence.</p>
              )}
            </div>
          </div>

          <div className="analytics-panel" id="analytics">
            <div className="panel-heading">
              <div>
                <p className="eyebrow">Analytics</p>
                <h3>Research quality</h3>
              </div>
              <ArrowUpRight size={20} />
            </div>
            <div className="metric-grid">
              {metrics.map((metric) => (
                <div className="metric-card" key={metric.label}>
                  <metric.icon size={18} />
                  <strong>{metric.value}</strong>
                  <span>{metric.label}</span>
                </div>
              ))}
            </div>
            <div className="chart-wrap">
              {analytics.source_distribution.length ? (
                <ResponsiveContainer width="100%" height={180}>
                  <BarChart data={analytics.source_distribution}>
                    <CartesianGrid stroke="#233041" vertical={false} />
                    <XAxis dataKey="label" stroke="#7d8ea5" tickLine={false} axisLine={false} />
                    <YAxis stroke="#7d8ea5" tickLine={false} axisLine={false} />
                    <Tooltip
                      cursor={{ fill: "rgba(102, 217, 232, 0.08)" }}
                      contentStyle={{
                        background: "#111927",
                        border: "1px solid #26364c",
                        borderRadius: 8,
                        color: "#e8edf5"
                      }}
                    />
                    <Bar dataKey="value" fill="#66d9e8" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              ) : (
                <p className="empty-state">Analytics will populate after your first research run.</p>
              )}
            </div>
            <div className="recent-list">
              {analytics.recent_runs.map((run) => (
                <button className="recent-item" key={run.run_id} onClick={() => setQuery(run.query)}>
                  <span>{run.query}</span>
                  <strong>{run.confidence}%</strong>
                </button>
              ))}
            </div>
          </div>

          <div className="library-panel" id="library">
            <div className="panel-heading">
              <div>
                <p className="eyebrow">Knowledge library</p>
                <h3>Document ingestion</h3>
              </div>
              <UploadCloud size={20} />
            </div>
            <button className="upload-zone" onClick={() => fileInputRef.current?.click()} disabled={isUploading}>
              <UploadCloud size={28} />
              <strong>{isUploading ? "Indexing document..." : "Drop PDFs, DOCX files, notes, or reports"}</strong>
              <span>Documents are chunked, embedded, indexed, and tied back to citations.</span>
            </button>
            <div className="document-list">
              {library.length ? (
                library.map((document) => (
                  <div className="document-row" key={document.id}>
                    <div>
                      <strong>{document.filename}</strong>
                      <span>{document.source_type} • {document.chunk_count} chunks • {document.status}</span>
                    </div>
                    <span className={`status-pill ${document.status === "indexed" ? "live" : ""}`}>{document.status}</span>
                  </div>
                ))
              ) : (
                <p className="empty-state">No indexed documents yet. Upload at least one source to make local retrieval credible.</p>
              )}
            </div>
          </div>

          <div className="report-panel" id="report">
            <div className="panel-heading">
              <div>
                <p className="eyebrow">Report studio</p>
                <h3>Export-ready output</h3>
              </div>
              <ClipboardList size={20} />
            </div>
            <div className="report-preview">
              <span>{result?.status ?? "No active report"}</span>
              <h4>{result?.query ?? "Generate a report from a verified research run"}</h4>
              <p style={{ minHeight: "60px" }}>
                {result?.answer
                  ? result.answer.slice(0, 260) + "..."
                  : "Reports include the final answer, ranked evidence, citation trail, confidence score, and agent workflow."}
              </p>
              <div style={{ display: "flex", gap: "8px", width: "100%", marginTop: "12px" }}>
                <button className="secondary-button" style={{ flex: 1, marginTop: 0 }} onClick={() => downloadReport("pdf")} disabled={!latestReport}>
                  <ArrowDownToLine size={18} /> Download PDF
                </button>
                <button className="secondary-button" style={{ flex: 1, marginTop: 0 }} onClick={() => downloadReport("md")} disabled={!latestReport}>
                  <ArrowDownToLine size={18} /> Download MD
                </button>
              </div>
            </div>
            <div className="recent-list">
              {reports.map((report) => (
                <button className="recent-item" key={report.run_id} onClick={() => window.open(reportUrl(report.run_id), "_blank")}>
                  <span>{report.query}</span>
                  <strong>{report.confidence}%</strong>
                </button>
              ))}
            </div>
          </div>
        </section>
      </section>
    </main>
  );
}

function label(mode: ResearchMode) {
  return mode.charAt(0).toUpperCase() + mode.slice(1);
}

function initialWorkflow(status: AgentEvent["status"] = "queued"): AgentEvent[] {
  return [
    { node: "planner", title: "Planner Agent", status, detail: "Research strategy waits for the next query.", score: "ready" },
    { node: "retriever", title: "Retriever Agent", status, detail: "Local semantic retrieval will search indexed documents.", score: "ready" },
    { node: "web_research", title: "Web Research Agent", status, detail: "Wikipedia enrichment will run after local retrieval.", score: "ready" },
    { node: "ranker", title: "Evidence Ranker Agent", status, detail: "Evidence will be ranked by relevance and coverage.", score: "ready" },
    { node: "verifier", title: "Verifier Agent", status, detail: "The answer will be scored for support and citation coverage.", score: "ready" },
    { node: "writer", title: "Report Writer Agent", status, detail: "Ollama llama3 will synthesize the grounded answer.", score: "ready" }
  ];
}

