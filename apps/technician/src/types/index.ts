// Shapes below mirror the FastAPI responses (apps/api/app/schemas/domain.py).

export type UserRole = 'Owner' | 'Admin' | 'Manager' | 'Technician';

// GET /users/me
export interface User {
  id: string;
  email: string;
  name: string | null;
  role: UserRole;
  tenantId: string;
  tenantName: string | null;
  locale: string | null;
}

// JobResponse. The API stores status as free text; the web app writes
// 'scheduled' | 'in_progress' | 'completed', older seed rows use 'Completed'.
export interface Job {
  id: string;
  tenant_id: string;
  client_id: string;
  title: string;
  status: string | null;
  location: string | null;
  checklists: unknown;
  scheduled_at: string | null;
  created_at: string;
}

export type JobStatus = 'scheduled' | 'in_progress' | 'completed';

// JobUpdate. Technicians may only send status and checklists.
export interface JobUpdate {
  status?: JobStatus;
  checklists?: unknown;
}

// ClientResponse (GET /customers/{id})
export interface Client {
  id: string;
  tenant_id: string;
  name: string;
  email: string;
  phone: string | null;
  address: string | null;
  created_at: string;
}

// ImageMetadataResponse (POST /storage/upload)
export interface ImageMetadata {
  id: string;
  tenant_id: string;
  user_id: string | null;
  file_name: string;
  file_type: string;
  file_size: number;
  bucket_path: string;
  created_at: string;
}

// RiskRequestPayload (POST /ai/analyze). At least one of the first three is required.
export interface RiskAnalysisRequest {
  text_description?: string;
  image_urls?: string[];
  pdf_text?: string;
  species?: string;
  location?: string;
  locale?: string;
}

// AIResponseSchema, limited to the fields the field app shows.
export interface RiskAnalysis {
  risk_score: number;
  estimated_height_meters: number;
  removal_difficulty: string;
  estimated_crew_size: number;
  estimated_labor_hours: number;
  equipment_required: string[] | null;
  confidence: number;
  explanation: string;
  safety_recommendations: string[];
  requires_human_review: boolean;
  // 'fallback' means the figures were generated without AI and are placeholders.
  analysis_source?: 'gemini' | 'fallback';
  fallback_reason?: 'no_api_key' | 'gemini_unavailable' | 'invalid_ai_output' | null;
}

export interface PhotoAsset {
  uri: string;
  name: string;
  mimeType: string;
}

export type RootStackParamList = {
  Login: undefined;
  Home: undefined;
  JobDetails: { jobId: string };
};
