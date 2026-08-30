import type { PatientDetail, PatientIntakePayload, QueueResponse, SimState } from "./types";

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, {
    ...init,
    headers: { "Content-Type": "application/json", ...(init?.headers || {}) },
  });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail || JSON.stringify(body);
    } catch {
      /* ignore */
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export const api = {
  queue: () => req<QueueResponse>("/api/patients"),
  patient: (id: number) => req<PatientDetail>(`/api/patients/${id}`),
  decide: (id: number, body: { action: string; acuity?: number; reason?: string; note?: string }) =>
    req<PatientDetail>(`/api/patients/${id}/decision`, { method: "POST", body: JSON.stringify(body) }),
  reassess: (id: number) => req<PatientDetail>(`/api/patients/${id}/reassess`, { method: "POST" }),
  state: () => req<SimState>("/api/simulation/state"),
  start: () => req<SimState>("/api/simulation/start", { method: "POST" }),
  pause: () => req<SimState>("/api/simulation/pause", { method: "POST" }),
  advance: (minutes: number) =>
    req<SimState>("/api/simulation/advance", { method: "POST", body: JSON.stringify({ minutes }) }),
  deteriorate: () => req<PatientDetail>("/api/simulation/deteriorate", { method: "POST" }),
  surgeOn: () => req<SimState>("/api/simulation/surge", { method: "POST" }),
  surgeOff: () => req<SimState>("/api/simulation/surge/off", { method: "POST" }),
  arrive: () => req<PatientDetail>("/api/simulation/arrive", { method: "POST" }),
  reset: () => req<SimState>("/api/simulation/reset", { method: "POST" }),
  createPatient: (body: Record<string, unknown>) =>
    req<PatientDetail>("/api/patients", { method: "POST", body: JSON.stringify(body) }),
  sendAlert: (patientId: number, body: { alert_type: string; message: string; severity: string }) =>
    req<PatientDetail>(`/api/patients/${patientId}/alerts`, { method: "POST", body: JSON.stringify(body) }),
  acknowledgeAlert: (patientId: number, alertId: number) =>
    req<Record<string, unknown>>(`/api/patients/${patientId}/alerts/${alertId}/acknowledge`, {
      method: "POST",
      body: JSON.stringify({ acknowledged_by: "clinician" }),
    }),
  sendPatientNote: (patientId: number, body: { alert_type: string; message: string; severity?: string }) =>
    req<PatientDetail>(`/api/wearable/${patientId}/note`, {
      method: "POST",
      body: JSON.stringify({ ...body, severity: body.severity || "informational" }),
    }),
};
