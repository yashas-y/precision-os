/** API types — mirrors backend/app/schemas.py. */

export interface Patient {
  id: string;
  name: string;
  date_of_birth: string | null;
  sex: string;
  conditions: string[];
  allergies: string[];
  created_at: string;
}

export interface DocumentItem {
  id: string;
  filename: string;
  doc_type: string;
  status: "pending" | "processing" | "processed" | "failed";
  summary: string;
  meta: Record<string, unknown>;
  uploaded_at: string;
  processed_at: string | null;
}

export interface LabResult {
  id: string;
  panel: string;
  analyte: string;
  display_name: string;
  value: number;
  unit: string;
  ref_low: number | null;
  ref_high: number | null;
  flag: "low" | "normal" | "high";
  collected_at: string;
}

export interface LabTrendPoint {
  collected_at: string;
  value: number;
  flag: string;
}

export interface LabTrend {
  analyte: string;
  display_name: string;
  unit: string;
  ref_low: number | null;
  ref_high: number | null;
  latest_value: number;
  latest_flag: "low" | "normal" | "high";
  direction: "rising" | "falling" | "stable";
  points: LabTrendPoint[];
}

export interface Medication {
  id: string;
  name: string;
  dosage: string;
  frequency: string;
  route: string;
  purpose: string;
  prescriber: string;
  started_at: string | null;
  stopped_at: string | null;
  active: boolean;
  notes: string;
}

export interface Citation {
  title: string;
  source: string;
  url: string;
  snippet?: string;
}

export interface Interaction {
  drug_a: string;
  drug_b: string;
  severity: "major" | "moderate" | "minor";
  description: string;
  citations: Citation[];
}

export interface TimelineEvent {
  id: string;
  event_type: string;
  title: string;
  description: string;
  severity: "info" | "attention" | "important";
  occurred_at: string;
}

export interface Insight {
  id: string;
  agent: string;
  category: string;
  title: string;
  body: string;
  level: "info" | "attention" | "important";
  citations: Citation[];
  data: Record<string, unknown>;
  created_at: string;
}

export interface FollowUp {
  id: string;
  title: string;
  detail: string;
  due_date: string | null;
  status: string;
  source: string;
}

export interface TrialMatch {
  id: string;
  nct_id: string;
  title: string;
  phase: string;
  status: string;
  condition: string;
  match_reason: string;
  score: number;
  url: string;
}

export interface AgentTraceStep {
  agent: string;
  title: string;
  summary: string;
  data: Record<string, unknown>;
}

export interface ChatSession {
  id: string;
  title: string;
  created_at: string;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  citations: Citation[];
  agent_trace: AgentTraceStep[];
  created_at: string;
}

export interface DashboardSummary {
  patient: Patient;
  abnormal_lab_count: number;
  active_medication_count: number;
  document_count: number;
  pending_followups: FollowUp[];
  recent_insights: Insight[];
  recent_events: TimelineEvent[];
  trial_matches: TrialMatch[];
  key_trends: LabTrend[];
}
