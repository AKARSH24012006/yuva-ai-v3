// These mirror backend/app/schemas/*.py exactly. If a field changes on the
// backend, update it here in the same PR — there is no codegen yet (Phase 5
// candidate: openapi-typescript against /api/openapi.json).

export type UserRole = "student" | "teacher" | "parent" | "admin";

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
}

export interface StudentProfile {
  id: string;
  education_level: string | null;
  institution: string | null;
  cgpa: number | null;
  interests: string[] | null;
  target_domains: string[] | null;
  bio: string | null;
}

export interface AgentChatRequest {
  session_id?: string | null;
  message: string;
  agent?: string;
}

export interface RetrievedSource {
  title: string;
  category: string;
  source_url: string | null;
  relevance: number;
}

export interface AgentChatResponse {
  session_id: string;
  agent: string;
  reply: string;
  confidence: number | null;
  sources: RetrievedSource[];
}

export interface AuthToken {
  access_token: string;
  token_type: string;
}

// Pipeline (multi-agent collaboration) — mirrors backend /agents/pipeline
export interface PipelineStage {
  agent: string;
  reply: string;
  confidence: number;
  sources: RetrievedSource[];
}

export interface PipelineChatResponse {
  final_reply: string;
  final_confidence: number;
  conflicts_detected: string[];
  stages: PipelineStage[];
}

