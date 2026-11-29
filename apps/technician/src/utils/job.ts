import { JobStatus } from '../types';

export const SAFETY_CHECKLIST = ['Hazard Assessed', 'Gear Secured', 'Client Confirmed'];

export function normalizeStatus(status: string | null | undefined): JobStatus {
  const value = (status || '').trim().toLowerCase().replace(/[\s-]+/g, '_');
  if (value === 'completed' || value === 'complete' || value === 'done') return 'completed';
  if (value === 'in_progress') return 'in_progress';
  return 'scheduled';
}

export const STATUS_LABEL: Record<JobStatus, string> = {
  scheduled: 'Scheduled',
  in_progress: 'In Progress',
  completed: 'Completed',
};

export interface JobPhoto {
  id: string;
  file_name: string;
  uploaded_at: string;
}

export interface ChecklistState {
  completed: string[];
  safetyRecommendations: string[];
  riskScore: number | null;
  photos: JobPhoto[];
}

const strings = (value: unknown): string[] =>
  Array.isArray(value) ? value.filter((v): v is string => typeof v === 'string') : [];

// jobs.checklists is free-form JSON. Jobs launched from an AI quote hold
// { safety_recommendations, risk_score }; this app adds `completed` and `photos`
// next to them. A plain string array (older builds) is read as completed items.
export function readChecklist(raw: unknown): ChecklistState {
  if (Array.isArray(raw)) {
    return { completed: strings(raw), safetyRecommendations: [], riskScore: null, photos: [] };
  }
  if (raw && typeof raw === 'object') {
    const data = raw as Record<string, unknown>;
    return {
      completed: strings(data.completed),
      safetyRecommendations: strings(data.safety_recommendations),
      riskScore: typeof data.risk_score === 'number' ? data.risk_score : null,
      photos: Array.isArray(data.photos)
        ? (data.photos as JobPhoto[]).filter((p) => p && typeof p.id === 'string')
        : [],
    };
  }
  return { completed: [], safetyRecommendations: [], riskScore: null, photos: [] };
}

// Builds the next checklists value without dropping fields written by the backend.
export function mergeChecklist(
  raw: unknown,
  patch: { completed?: string[]; photo?: JobPhoto }
): Record<string, unknown> {
  const base: Record<string, unknown> = Array.isArray(raw)
    ? { completed: strings(raw) }
    : raw && typeof raw === 'object'
      ? { ...(raw as Record<string, unknown>) }
      : {};

  if (patch.completed) {
    base.completed = patch.completed;
    base.completed_at = new Date().toISOString();
  }
  if (patch.photo) {
    const photos = readChecklist(base).photos.filter((p) => p.id !== patch.photo!.id);
    base.photos = [...photos, patch.photo];
  }
  return base;
}
