export type ResearchMode = "assignment" | "executive" | "academic" | "brief";

export type AgentEvent = {
  node: string;
  title: string;
  status: "queued" | "running" | "complete" | "needs_review" | "error";
  detail: string;
  score?: string | null;
};

export type SourceEvidence = {
  source: string;
  source_type: string;
  relevance: number;
  confidence: number;
  excerpt: string;
  document_id?: number | null;
  page: number;
  score: number;
};

export type AskResponse = {
  run_id: string;
  query: string;
  answer: string;
  confidence: number;
  workflow: AgentEvent[];
  sources: SourceEvidence[];
  retrieved_documents: SourceEvidence[];
  agent_trace: AgentEvent[];
  analytics: {
    execution_time_ms: number;
    retrieval_latency_ms: number;
    citation_coverage_pct: number;
    sources_count: number;
    confidence_score: number;
  };
  report: {
    markdown_path: string | null;
    pdf_path: string | null;
    markdown_url: string | null;
    pdf_url: string | null;
    status: string;
  };
  verification: {
    status: string;
    notes: string;
    claims_verified: number;
    citations_checked: number;
  };
  status: string;
};

export type DocumentRecord = {
  id: number;
  filename: string;
  source_type: string;
  status: string;
  chunk_count: number;
  error?: string | null;
  created_at: string;
};

export type AnalyticsResponse = {
  total_runs: number;
  total_documents: number;
  average_confidence: number;
  average_retrieved: number;
  average_execution_time: number;
  average_retrieval_latency: number;
  average_citation_coverage: number;
  average_sources: number;
  source_distribution: Array<{ label: string; value: number }>;
  recent_runs: Array<{
    run_id: string;
    query: string;
    confidence: number;
    retrieved_count: number;
    status: string;
    created_at: string;
  }>;
};


export type ReportRecord = {
  run_id: string;
  query: string;
  confidence: number;
  status: string;
  report_ready: boolean;
  created_at: string;
};

const API_BASE = "/api";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, init);
  if (!response.ok) {
    let detail = `Request failed with ${response.status}`;
    try {
      const payload = await response.json();
      detail = payload.detail || detail;
    } catch {
      detail = response.statusText || detail;
    }
    throw new Error(detail);
  }
  return response.json() as Promise<T>;
}

export async function askResearch(query: string, mode: ResearchMode) {
  return request<AskResponse>("/ask", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query, mode })
  });
}

export async function uploadDocument(file: File) {
  const formData = new FormData();
  formData.append("file", file);
  return request<DocumentRecord>("/upload", {
    method: "POST",
    body: formData
  });
}

export async function getLibrary() {
  return request<DocumentRecord[]>("/library");
}

export async function getAnalytics() {
  return request<AnalyticsResponse>("/analytics");
}

export async function getReports() {
  return request<ReportRecord[]>("/reports");
}

export async function signIn() {
  return request<{ status: string; user: { id: number; email: string } }>("/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email: "demo@researchiq.local", password: "demo1234" })
  });
}

export async function signUp() {
  return request<{ status: string; user: { id: number; email: string } }>("/auth/register", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      name: "ResearchIQ Demo User",
      email: "demo@researchiq.local",
      password: "demo1234"
    })
  });
}

export function reportUrl(runId: string) {
  return `${API_BASE}/report/${runId}`;
}
