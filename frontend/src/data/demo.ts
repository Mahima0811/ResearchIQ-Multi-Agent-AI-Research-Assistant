import {
  BarChart3,
  BrainCircuit,
  CheckCircle2,
  Database,
  FileSearch,
  Globe2,
  Library,
  Network,
  ShieldCheck,
  Sparkles
} from "lucide-react";

export const agentSteps = [
  {
    id: "planner",
    title: "Query Planner",
    status: "complete",
    icon: BrainCircuit,
    detail: "Classified the request as research synthesis and created a 5-step evidence plan.",
    score: "98%"
  },
  {
    id: "local",
    title: "Local Knowledge",
    status: "complete",
    icon: Database,
    detail: "Searched indexed notes, lecture PDFs, and saved snippets for high-similarity passages.",
    score: "12 chunks"
  },
  {
    id: "web",
    title: "Web Knowledge",
    status: "running",
    icon: Globe2,
    detail: "Pulling supplementary context from Wikipedia and trusted public references.",
    score: "3 sources"
  },
  {
    id: "ranker",
    title: "Evidence Ranker",
    status: "queued",
    icon: FileSearch,
    detail: "Will score evidence by relevance, source quality, duplication, and citation coverage.",
    score: "pending"
  },
  {
    id: "critic",
    title: "Verification Critic",
    status: "queued",
    icon: ShieldCheck,
    detail: "Checks unsupported claims before the final answer is released.",
    score: "pending"
  }
];

export const evidenceCards = [
  {
    source: "Climate Change Lecture Notes.pdf",
    type: "Local document",
    relevance: 94,
    quote:
      "Greenhouse gases trap outgoing heat, increasing global average temperatures and disrupting weather patterns."
  },
  {
    source: "Wikipedia: Climate change",
    type: "External source",
    relevance: 89,
    quote:
      "Long-term shifts in temperature and weather patterns are primarily driven by human activities since the industrial era."
  },
  {
    source: "Environmental Science Notes.docx",
    type: "Local document",
    relevance: 83,
    quote:
      "Major effects include sea-level rise, biodiversity loss, food security risks, and extreme-weather events."
  }
];

export const analytics = [
  { label: "Local notes", value: 52 },
  { label: "Wikipedia", value: 28 },
  { label: "Reports", value: 20 }
];

export const metrics = [
  { label: "Retrieval score", value: "91%", icon: BarChart3 },
  { label: "Citation coverage", value: "86%", icon: CheckCircle2 },
  { label: "Run latency", value: "8.4s", icon: Sparkles },
  { label: "Indexed files", value: "24", icon: Library }
];

export const workflowNodes = [
  { label: "Plan", icon: BrainCircuit },
  { label: "Retrieve", icon: Database },
  { label: "Rank", icon: Network },
  { label: "Synthesize", icon: Sparkles },
  { label: "Verify", icon: ShieldCheck }
];

