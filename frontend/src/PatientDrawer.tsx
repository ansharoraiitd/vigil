import { Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { CheckCircle, MessageSquare } from "lucide-react";
import { useEffect, useState } from "react";
import { api } from "./api";
import type { PatientAlertItem, PatientDetail } from "./types";

function AcuityBadge({ level }: { level: number | null }) {
  if (!level) return <span className="text-slate-400">—</span>;
  const map: Record<number, string> = {
    1: "bg-red-700 text-white",
    2: "bg-orange-600 text-white",
    3: "bg-amber-400 text-amber-950",
    4: "bg-slate-200 text-slate-800",
    5: "bg-slate-100 text-slate-600",
  };
  return (
    <span className={`inline-flex h-7 min-w-7 items-center justify-center rounded px-2 text-xs font-semibold ${map[level]}`}>
      L{level}
    </span>
  );
}

export function PatientDrawer({
  patient,
  onClose,
  onUpdated,
  onOpenSendNote,
}: {
  patient: PatientDetail;
  onClose: () => void;
  onUpdated: (p: PatientDetail) => void;
  onOpenSendNote?: () => void;
}) {
  const [action, setAction] = useState<"accept" | "override">("accept");
  const [acuity, setAcuity] = useState(patient.current_vigil_acuity ?? 3);
  const [reason, setReason] = useState("");
  const [note, setNote] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    setAcuity(patient.current_vigil_acuity ?? 3);
    setReason(patient.override_reason ?? "");
    setNote(patient.clinician_note ?? "");
    setAction("accept");
    setError(null);
  }, [patient.id]);

  const submit = async () => {
    setBusy(true);
    setError(null);
    try {
      const next = await api.decide(patient.id, {
        action,
        acuity: action === "override" ? acuity : undefined,
        reason: action === "override" ? reason : undefined,
        note: note || undefined,
      });
      onUpdated(next);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Decision failed");
    } finally {
      setBusy(false);
    }
  };

  const reassess = async () => {
    setBusy(true);
    setError(null);
    try {
      onUpdated(await api.reassess(patient.id));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Reassess failed");
    } finally {
      setBusy(false);
    }
  };

  const v = patient.vitals;
  const chart = patient.vital_timeline.map((pt) => ({
    t: pt.sim_minute,
    spo2: pt.spo2,
    hr: pt.heart_rate,
    rr: pt.respiratory_rate,
  }));

  return (
    <aside className="flex h-[calc(100vh-3.5rem)] w-[28rem] shrink-0 flex-col border-l border-slate-200 bg-white">
      <div className="flex items-start justify-between gap-3 border-b border-slate-200 px-5 py-4">
        <div>
          <div className="flex items-center gap-2">
            <span className="font-mono text-xs text-vigil-700">{patient.display_id}</span>
            {patient.recheck_now && (
              <span className="rounded bg-red-600 px-1.5 py-0.5 text-[10px] font-bold uppercase tracking-wide text-white">
                Recheck now
              </span>
            )}
          </div>
          <h2 className="mt-1 text-lg font-semibold text-slate-900">{patient.name}</h2>
          <p className="text-sm text-slate-500">
            {patient.age}y · {patient.sex} · synthetic record
          </p>
        </div>
        <div className="flex items-center gap-2">
          {onOpenSendNote && (
            <button
              type="button"
              onClick={onOpenSendNote}
              title="Simulate patient sending a note from wearable"
              className="inline-flex items-center gap-1 rounded border border-vigil-200 bg-vigil-50 px-2 py-1 text-xs font-medium text-vigil-700 hover:bg-vigil-100"
            >
              <MessageSquare size={12} />
              Send note
            </button>
          )}
          <button type="button" onClick={onClose} className="rounded px-2 py-1 text-sm text-slate-500 hover:bg-slate-100">
            Close
          </button>
        </div>
      </div>

      <div className="flex-1 space-y-5 overflow-y-auto px-5 py-4">
        {patient.recheck_now && patient.recheck_explanation && (
          <section className="rounded-lg border border-red-200 bg-red-50 p-3">
            <h3 className="text-xs font-bold uppercase tracking-wide text-red-800">What changed</h3>
            <pre className="mt-2 whitespace-pre-wrap font-sans text-sm text-red-950">{patient.recheck_explanation}</pre>
          </section>
        )}

        <section>
          <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500">Chief complaint</h3>
          <p className="mt-1 text-sm font-medium text-slate-900">{patient.chief_complaint}</p>
          <p className="mt-1 text-xs text-slate-500">{patient.symptoms.join(" · ")}</p>
        </section>

        <section>
          <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500">Current vitals</h3>
          <div className="mt-2 grid grid-cols-3 gap-2">
            {[
              ["SpO₂", v.spo2 != null ? `${v.spo2}%` : "—"],
              ["HR", v.heart_rate ?? "—"],
              ["RR", v.respiratory_rate ?? "—"],
              ["BP", v.sbp != null ? `${v.sbp}/${v.dbp ?? "—"}` : "—"],
              ["Temp", v.temperature_c != null ? `${v.temperature_c}°C` : "—"],
              ["Pain", `${v.pain_score}/10`],
            ].map(([k, val]) => (
              <div key={k} className="rounded-md bg-slate-50 px-2 py-2">
                <div className="text-[10px] uppercase text-slate-500">{k}</div>
                <div className="tabular text-sm font-semibold">{val}</div>
              </div>
            ))}
          </div>
          <p className="mt-2 text-xs text-slate-500">
            Mental status: {v.mental_status} · Distress: {v.observed_distress} · Reliability: {patient.data_reliability}
          </p>
        </section>

        {patient.voice_message_transcript && (
          <section>
            <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500 flex items-center gap-1.5">
              <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4m-4-8a3 3 0 01-3-3V5a3 3 0 116 0v6a3 3 0 01-3 3z" /></svg>
              Patient Voice Message
            </h3>
            <div className="mt-2 rounded-lg bg-blue-50 border border-blue-100 p-3">
              <div className="flex items-center gap-2 mb-2">
                <button className="flex items-center justify-center w-6 h-6 bg-blue-600 text-white rounded-full hover:bg-blue-700 transition">
                  <svg className="w-3 h-3 ml-0.5" fill="currentColor" viewBox="0 0 24 24"><path d="M8 5v14l11-7z" /></svg>
                </button>
                <div className="h-1.5 bg-blue-200 rounded-full flex-1 overflow-hidden">
                  <div className="h-full bg-blue-500 w-1/3"></div>
                </div>
                <span className="text-[10px] text-blue-800 font-mono">0:14</span>
              </div>
              <p className="text-sm italic text-blue-900 border-l-2 border-blue-300 pl-2">
                "{patient.voice_message_transcript}"
              </p>
            </div>
          </section>
        )}

        <section>
          <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500">Medical History</h3>
          {patient.history_available ? (
            <div className="mt-2">
              <p className="text-sm text-slate-700 mb-2">{patient.history_notes}</p>
              {patient.medical_history && patient.medical_history.length > 0 && (
                <div className="flex flex-wrap gap-1.5 mt-1">
                  {patient.medical_history.map((condition, idx) => (
                    <span key={idx} className="inline-flex items-center rounded-md bg-slate-100 px-2 py-1 text-xs font-medium text-slate-700 border border-slate-200">
                      {condition}
                    </span>
                  ))}
                </div>
              )}
            </div>
          ) : (
            <p className="mt-1 text-sm text-slate-500 italic">No prior history available (zero-history / first-time patient).</p>
          )}
        </section>

        {patient.alerts && patient.alerts.length > 0 && (
          <section>
            <div className="flex items-center justify-between">
              <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500 flex items-center gap-1.5">
                <MessageSquare size={12} className="text-vigil-600" />
                Patient Notes
              </h3>
              <span className="text-[11px] font-medium text-slate-500">
                {patient.alerts.filter((a) => !a.acknowledged).length > 0
                  ? `${patient.alerts.filter((a) => !a.acknowledged).length} New`
                  : "All acknowledged"}
              </span>
            </div>
            <div className="mt-2 space-y-2">
              {patient.alerts.map((alert: PatientAlertItem) => (
                <div
                  key={alert.id}
                  className={`rounded-lg border p-3 ${
                    alert.acknowledged
                      ? "border-slate-200 bg-slate-50/70"
                      : "border-sky-200 bg-sky-50/50 shadow-sm"
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <div className="flex items-center gap-1.5">
                      <span
                        className={`inline-flex items-center gap-1 rounded px-1.5 py-0.5 text-[10px] font-bold uppercase tracking-wider ${
                          alert.acknowledged
                            ? "bg-slate-200 text-slate-700"
                            : "bg-sky-600 text-white"
                        }`}
                      >
                        {alert.acknowledged ? "✓ ACKNOWLEDGED" : "🔵 NEW NOTE"}
                      </span>
                    </div>
                    <span className="font-mono text-[10px] text-slate-400">t+{alert.sim_minute}m</span>
                  </div>
                  <p className="mt-2 text-sm font-medium text-slate-800">"{alert.message}"</p>
                  {alert.acknowledged ? (
                    <div className="mt-2.5 rounded border border-emerald-100 bg-emerald-50 px-2.5 py-1.5 text-xs text-emerald-800">
                      <div className="flex items-center gap-1 font-medium">
                        <CheckCircle size={12} className="text-emerald-600" />
                        Seen by care team
                      </div>
                      <div className="mt-0.5 text-[11px] text-emerald-700">
                        Acknowledged by {alert.acknowledged_by || "Care Team"} at t+{alert.acknowledged_at_minute}m
                      </div>
                    </div>
                  ) : (
                    <div className="mt-3 flex items-center justify-between border-t border-sky-100 pt-2">
                      <span className="text-[11px] text-slate-500">Patient awaiting acknowledgement</span>
                      <button
                        type="button"
                        onClick={async (e) => {
                          e.stopPropagation();
                          await api.acknowledgeAlert(patient.id, alert.id);
                          onUpdated(await api.patient(patient.id));
                        }}
                        className="rounded bg-vigil-700 px-3 py-1 text-xs font-semibold text-white shadow-sm hover:bg-vigil-800"
                      >
                        Acknowledge
                      </button>
                    </div>
                  )}
                </div>
              ))}
            </div>
          </section>
        )}

        {patient.ml_acuity != null && (
          <section className="rounded-lg border border-purple-200 bg-purple-50 p-3">
            <div className="flex items-center justify-between">
              <h3 className="text-xs font-semibold uppercase tracking-wide text-purple-900">ML Prediction</h3>
              <AcuityBadge level={patient.ml_acuity} />
            </div>
            <p className="mt-2 text-sm text-slate-800">
              Model Confidence: <strong>{patient.ml_confidence != null ? `${(patient.ml_confidence * 100).toFixed(0)}%` : "—"}</strong>
            </p>
            <div className="mt-2 text-sm leading-relaxed text-slate-700">
              <div className="font-semibold text-xs text-purple-900 uppercase tracking-wide mb-1">Class Probabilities</div>
              <div className="grid grid-cols-5 gap-1 mt-1">
                {patient.ml_probabilities && Object.entries(patient.ml_probabilities).map(([level, prob]) => (
                  <div key={level} className="text-center rounded bg-white p-1 shadow-sm text-xs">
                    <div className="text-slate-500 font-semibold">L{level}</div>
                    <div className="font-mono text-purple-700">{(prob * 100).toFixed(0)}%</div>
                  </div>
                ))}
              </div>
            </div>
          </section>
        )}

        <section className="rounded-lg border border-vigil-100 bg-vigil-50/60 p-3">
          <div className="flex items-center justify-between">
            <h3 className="text-xs font-semibold uppercase tracking-wide text-vigil-800">Vigil assessment</h3>
            <AcuityBadge level={patient.current_vigil_acuity} />
          </div>
          <p className="mt-2 text-sm text-slate-800">
            Confidence: <strong>{patient.current_confidence}%</strong> · {patient.current_confidence_label}
          </p>
          {(patient.uncertainty_reasons.length > 0 || (patient.current_confidence ?? 100) < 60) && (
            <div className="mt-2 rounded bg-white/80 p-2 text-xs text-amber-900">
              <div className="font-semibold">Reasons for uncertainty</div>
              <ul className="mt-1 list-disc pl-4">
                {patient.uncertainty_reasons.map((u) => (
                  <li key={u}>{u}</li>
                ))}
              </ul>
            </div>
          )}
          <p className="mt-2 text-sm leading-relaxed text-slate-700">{patient.current_explanation}</p>
          <p className="mt-2 text-sm font-medium text-slate-900">{patient.current_recommended_action}</p>
          <p className="mt-2 text-[11px] text-slate-500">
            Original Vigil recommendation (never overwritten): Level {patient.original_vigil_acuity}
          </p>
          <p className="mt-1 text-[11px] italic text-slate-500">Prototype scoring assumptions — not clinically validated.</p>
        </section>

        <section>
          <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500">Clinician decision</h3>
          <p className="mt-1 text-sm">
            Status: <strong>{patient.clinician_decision}</strong>
            {patient.clinician_acuity ? ` · recorded acuity L${patient.clinician_acuity}` : ""}
          </p>
          {patient.override_reason && <p className="mt-1 text-sm text-slate-700">Override reason: {patient.override_reason}</p>}
          <div className="mt-3 space-y-2 rounded-md border border-slate-200 p-3">
            <p className="text-xs font-medium text-slate-600">Vigil recommends. A clinician decides.</p>
            <div className="flex gap-2">
              <button
                type="button"
                className={`rounded px-3 py-1.5 text-sm ${action === "accept" ? "bg-vigil-700 text-white" : "bg-slate-100"}`}
                onClick={() => setAction("accept")}
              >
                Accept recommendation
              </button>
              <button
                type="button"
                className={`rounded px-3 py-1.5 text-sm ${action === "override" ? "bg-orange-600 text-white" : "bg-slate-100"}`}
                onClick={() => setAction("override")}
              >
                Override
              </button>
            </div>
            {action === "override" && (
              <>
                <label className="block text-xs text-slate-600">
                  Clinician acuity
                  <select
                    className="mt-1 w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
                    value={acuity}
                    onChange={(e) => setAcuity(Number(e.target.value))}
                  >
                    {[1, 2, 3, 4, 5].map((n) => (
                      <option key={n} value={n}>
                        Level {n}
                      </option>
                    ))}
                  </select>
                </label>
                <label className="block text-xs text-slate-600">
                  Override reason (required)
                  <textarea
                    className="mt-1 w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
                    rows={2}
                    value={reason}
                    onChange={(e) => setReason(e.target.value)}
                  />
                </label>
              </>
            )}
            <label className="block text-xs text-slate-600">
              Note (optional)
              <input
                className="mt-1 w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
                value={note}
                onChange={(e) => setNote(e.target.value)}
              />
            </label>
            {error && <p className="text-sm text-red-700">{error}</p>}
            <div className="flex gap-2">
              <button
                type="button"
                disabled={busy}
                onClick={() => void submit()}
                className="rounded bg-slate-900 px-3 py-1.5 text-sm font-medium text-white disabled:opacity-50"
              >
                Record decision
              </button>
              <button
                type="button"
                disabled={busy}
                onClick={() => void reassess()}
                className="rounded border border-slate-300 px-3 py-1.5 text-sm"
              >
                Reassess now
              </button>
            </div>
          </div>
        </section>

        <section>
          <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500">Risk timeline</h3>
          <div className="mt-2 h-36">
            {chart.length > 1 ? (
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={chart}>
                  <XAxis dataKey="t" tick={{ fontSize: 10 }} />
                  <YAxis tick={{ fontSize: 10 }} domain={[70, 100]} />
                  <Tooltip />
                  <Line type="monotone" dataKey="spo2" stroke="#7c3aed" dot={false} name="SpO₂" />
                  <Line type="monotone" dataKey="hr" stroke="#ea580c" dot={false} name="HR" />
                  <Line type="monotone" dataKey="rr" stroke="#0369a1" dot={false} name="RR" />
                </LineChart>
              </ResponsiveContainer>
            ) : (
              <p className="text-sm text-slate-500">Timeline grows as monitoring captures vital changes.</p>
            )}
          </div>
        </section>

        <section>
          <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500">Previous assessments</h3>
          <ul className="mt-2 space-y-2">
            {patient.assessments.map((a) => (
              <li key={a.id} className="rounded border border-slate-100 p-2 text-xs">
                <div className="flex justify-between font-medium">
                  <span>
                    t+{a.sim_minute}m · {a.kind} · L{a.acuity}
                  </span>
                  <span>{a.confidence}%</span>
                </div>
                <p className="mt-1 text-slate-600 line-clamp-3">{a.explanation}</p>
              </li>
            ))}
          </ul>
        </section>

        <section>
          <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500">Audit history</h3>
          <ul className="mt-2 space-y-1.5 border-l border-slate-200 pl-3">
            {patient.audit.map((e) => (
              <li key={e.id} className="text-xs text-slate-600">
                <span className="font-mono text-[10px] text-slate-400">t+{e.sim_minute}m</span>{" "}
                <span className="font-semibold text-slate-800">{e.event_type}</span> — {e.message}
              </li>
            ))}
          </ul>
        </section>
      </div>
    </aside>
  );
}
