export type Vitals = {
  temperature_c: number | null;
  heart_rate: number | null;
  respiratory_rate: number | null;
  sbp: number | null;
  dbp: number | null;
  spo2: number | null;
  pain_score: number;
  mental_status: string;
  observed_distress: string;
};

export type PatientSummary = {
  id: number;
  display_id: string;
  case_key: string;
  name: string;
  age: number;
  sex: string;
  chief_complaint: string;
  complaint_category: string;
  symptoms: string[];
  history_available: boolean;
  history_notes: string;
  medical_history: string[];
  voice_message_transcript?: string | null;
  data_reliability: string;
  notes: string;
  status: string;
  is_surge_only: boolean;
  demo_highlight: boolean;
  wait_minutes: number;
  vitals: Vitals;
  original_vigil_acuity: number | null;
  original_vigil_score: number | null;
  original_vigil_explanation: string | null;
  ml_acuity: number | null;
  ml_probabilities: Record<string, number>;
  ml_confidence: number | null;
  current_vigil_acuity: number | null;
  current_vigil_score: number | null;
  current_confidence: number | null;
  current_confidence_label: string | null;
  current_explanation: string | null;
  current_recommended_action: string | null;
  risk_factors: string[];
  uncertainty_reasons: string[];
  risk_trend: string;
  clinician_decision: string;
  clinician_acuity: number | null;
  override_reason: string | null;
  clinician_note: string | null;
  effective_acuity: number;
  recheck_now: boolean;
  has_active_alert: boolean;
  recheck_explanation: string | null;
  alert_changes: string[];
  synthetic: boolean;
  disclaimer: string;
};

export type Assessment = {
  id: number;
  sim_minute: number;
  kind: string;
  ml_acuity: number | null;
  ml_probabilities: Record<string, number>;
  ml_confidence: number | null;
  acuity: number;
  score: number;
  confidence: number;
  confidence_label: string;
  explanation: string;
  recommended_action: string;
  risk_factors: string[];
  uncertainty_reasons: string[];
  vitals: Vitals;
};

export type VitalPoint = Vitals & { id: number; sim_minute: number; note: string };

export type AuditItem = {
  id: number;
  patient_id: number | null;
  sim_minute: number;
  event_type: string;
  message: string;
  payload: Record<string, unknown>;
};

export type PatientDetail = PatientSummary & {
  assessments: Assessment[];
  vital_timeline: VitalPoint[];
  audit: AuditItem[];
  alerts: PatientAlertItem[];
};

export type Metrics = {
  patients_waiting: number;
  intake_pending: number;
  critical: number;
  urgent: number;
  recheck_now: number;
  average_wait: number;
  longest_wait: number;
  surge_active: boolean;
  queue_pressure: number;
  sim_minute: number;
  monitoring: boolean;
};

export type QueueResponse = {
  patients: PatientSummary[];
  metrics: Metrics;
};

export type SimState = {
  sim_minute: number;
  monitoring: boolean;
  surge_active: boolean;
  seed: number;
  queue_pressure: number;
  clock_label: string;
};

export type PatientAlertItem = {
  id: number;
  patient_id: number;
  sim_minute: number;
  alert_type: string;
  message: string;
  severity: string;
  acknowledged: boolean;
  acknowledged_by: string | null;
  acknowledged_at_minute: number | null;
  created_at: string | null;
};

export type PatientIntakePayload = {
  name: string;
  age: number;
  sex: string;
  chief_complaint: string;
  complaint_category: string;
  symptoms: string[];
  history_available: boolean;
  history_notes: string;
  medical_history: string[];
  temperature_c: number | null;
  heart_rate: number | null;
  respiratory_rate: number | null;
  sbp: number | null;
  dbp: number | null;
  spo2: number | null;
  pain_score: number;
  mental_status: string;
  observed_distress: string;
  data_reliability: string;
};
