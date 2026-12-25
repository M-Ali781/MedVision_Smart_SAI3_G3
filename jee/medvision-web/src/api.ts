import { userManager } from './auth';
import { CONFIG } from './config';

export interface Problem { status: number; title?: string; detail?: string; errors?: { field: string; message: string }[] }

export class ApiError extends Error {
  constructor(public problem: Problem) {
    super(problem.detail ?? problem.title ?? `Erreur ${problem.status}`);
  }
}

/**
 * Une connexion coupée ou muette ne doit pas bloquer l'écran : une lecture sans réponse après 5 s est abandonnée et
 * retentée (deux fois). Une écriture n'est jamais rejouée, car le serveur a pu la traiter.
 */
export async function send(url: string, init: RequestInit = {}): Promise<Response> {
  if ((init.method ?? 'GET') !== 'GET') return fetch(url, init);
  for (let i = 0; ; i++) {
    try { return await fetch(url, { ...init, signal: AbortSignal.timeout(i < 2 ? 5000 : 20000) }); } catch (e) {
      if (i >= 2) throw e;
      await new Promise(r => setTimeout(r, 300));
    }
  }
}

/** Appel REST via la passerelle, avec le jeton JWT ; les erreurs RFC 7807 sont converties en ApiError. */
export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const user = await userManager.getUser();
  const headers = new Headers(init.headers);
  if (user) headers.set('Authorization', `Bearer ${user.access_token}`);
  if (init.body && !(init.body instanceof FormData)) headers.set('Content-Type', 'application/json');
  const res = await send(`${CONFIG.apiUrl}${path}`, { ...init, headers });
  if (!res.ok) {
    let problem: Problem = { status: res.status };
    try { problem = await res.json(); } catch { /* corps vide */ }
    throw new ApiError({ ...problem, status: res.status });
  }
  return res.status === 204 ? (undefined as T) : res.json();
}

export function multipart(parts: Record<string, Blob | object | undefined>): FormData {
  const fd = new FormData();
  for (const [k, v] of Object.entries(parts)) {
    if (v === undefined) continue;
    fd.append(k, v instanceof Blob ? v : new Blob([JSON.stringify(v)], { type: 'application/json' }));
  }
  return fd;
}

// ---------------------------------------------------------------- types de l'API (Sprint 2, §7)
export type ExamStatus = 'IMPORTED' | 'SEGMENTING' | 'SEGMENTED' | 'IN_REVIEW' | 'VALIDATED' | 'REJECTED';
export interface ExamSummary { id: string; code: string; pseudoPatientCode: string; referenceCategory?: string; status: ExamStatus; source: string; createdAt: string }
export interface ExamResponse extends ExamSummary { image: { width: number; height: number; contentType: string; sizeBytes: number }; hasReferenceMask: boolean; createdBy: string; acquisitionDate?: string }
export interface Page<T> { content: T[]; totalElements: number; totalPages: number; number: number }
export interface Result { resultId: string; model: 'UNET' | 'UNETPP'; modelVersion: string; threshold: number; latencyMs: number; lesionRatio: number; meanConfidence: number; componentCount: number; diceVsReference?: number; iouVsReference?: number }
export interface Prediction { id: string; examId: string; status: string; interModelDice?: number; results: Result[]; errorCode?: string; errorMessage?: string; createdAt: string }
export interface TaskSummary { id: string; examId: string; jobId: string; status: 'TODO' | 'IN_PROGRESS' | 'DONE'; priority: 'NORMAL' | 'HIGH'; interModelDice?: number; assignedTo?: string; createdAt: string; version: number }
export interface MaskView { model: string; result: Result; maskUrl: string }
export interface TaskDetail { task: TaskSummary; imageUrl: string; referenceMaskUrl?: string; width: number; height: number; masks: MaskView[]; decision?: { decision: string; chosenModel?: string; comment?: string; reviewer: string; decidedAt: string } }
export interface StatusChange { fromStatus?: string; toStatus: string; reason: string; changedAt: string }
