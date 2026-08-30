import { useCallback, useEffect, useState, type ReactNode } from "react";
import {
  Activity,
  AlertTriangle,
  Clock,
  MessageSquare,
  Pause,
  Play,
  RotateCcw,
  Siren,
  Users,
} from "lucide-react";
import { api } from "./api";
import { PatientDrawer } from "./PatientDrawer";
import { PatientIntakeModal } from "./PatientIntakeModal";
import { SendNoteModal } from "./SendNoteModal";
import type { Metrics, PatientDetail, PatientSummary, SimState } from "./types";

function acuityClass(level: number) {
  if (level === 1) return "bg-red-700 text-white";
  if (level === 2) return "bg-orange-600 text-white";
  if (level === 3) return "bg-amber-400 text-amber-950";
  if (level === 4) return "bg-slate-200 text-slate-700";
  return "bg-slate-100 text-slate-600";
}

function trendLabel(t: string) {
  if (t === "deteriorating") return "↓ deteriorating";
  if (t === "improving") return "↑ improving";
  return "→ stable";
}

export default function App() {
  const [patients, setPatients] = useState<PatientSummary[]>([]);
  const [metrics, setMetrics] = useState<Metrics | null>(null);
  const [sim, setSim] = useState<SimState | null>(null);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [detail, setDetail] = useState<PatientDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [showIntake, setShowIntake] = useState(false);
  const [showSendNote, setShowSendNote] = useState(false);

  const refresh = useCallback(async () => {
    const [q, s] = await Promise.all([api.queue(), api.state()]);
    setPatients(q.patients);
    setMetrics(q.metrics);
    setSim(s);
    if (selectedId) {
      try {
        setDetail(await api.patient(selectedId));
      } catch {
        setDetail(null);
      }
    }
  }, [selectedId]);

  useEffect(() => {
    void refresh().catch((e) => setError(e instanceof Error ? e.message : "Load failed"));
  }, [refresh]);

  useEffect(() => {
    if (!sim?.monitoring) return;
    const id = window.setInterval(() => {
      void (async () => {
        await api.advance(1);
        await refresh();
      })();
    }, 2500);
    return () => window.clearInterval(id);
  }, [sim?.monitoring, refresh]);

  const run = async (fn: () => Promise<unknown>) => {
    setBusy(true);
    setError(null);
    try {
      const result = await fn();
      await refresh();
      if (result && typeof result === "object" && "id" in result) {
        const p = result as PatientDetail;
        setSelectedId(p.id);
        setDetail(p);
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Action failed");
    } finally {
      setBusy(false);
    }
  };

  const open = async (id: number) => {
    setSelectedId(id);
    setDetail(await api.patient(id));
  };

  return (
    <div className="min-h-screen bg-slate-100">
      <header className="flex h-14 items-center justify-between border-b border-slate-200 bg-white px-5">
        <div className="flex items-center gap-3">
          <div className="flex h-8 w-8 items-center justify-center rounded bg-vigil-700 text-sm font-bold text-white">V</div>
          <div>
            <div className="text-sm font-semibold tracking-tight text-slate-900">Vigil</div>
            <div className="text-[11px] text-slate-500">ED triage + waiting-room monitoring · prototype</div>
          </div>
        </div>
        <div className="flex items-center gap-4 text-xs text-slate-600">
          <span className="hidden md:inline">Vigil recommends. A clinician decides.</span>
          <span className="font-mono tabular">
            Sim clock {sim?.clock_label ?? "08:00"} · t+{sim?.sim_minute ?? 0}m
          </span>
          {sim?.surge_active && (
            <span className="rounded bg-orange-600 px-2 py-0.5 font-semibold uppercase tracking-wide text-white">Surge</span>
          )}
          {sim?.monitoring && (
            <span className="rounded bg-emerald-700 px-2 py-0.5 font-semibold uppercase tracking-wide text-white">
              Monitoring
            </span>
          )}
        </div>
      </header>

      <div className="flex">
        <main className="min-w-0 flex-1 p-5">
          {error && (
            <div className="mb-3 rounded border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-800">{error}</div>
          )}

          <div className="mb-4 flex flex-wrap gap-2">
            <button
              disabled={busy}
              onClick={() => void run(sim?.monitoring ? api.pause : api.start)}
              className="inline-flex items-center gap-1.5 rounded bg-vigil-700 px-3 py-1.5 text-sm font-medium text-white disabled:opacity-50"
            >
              {sim?.monitoring ? <Pause size={14} /> : <Play size={14} />}
              {sim?.monitoring ? "Pause monitoring" : "Start monitoring"}
            </button>
            <button disabled={busy} onClick={() => void run(() => api.advance(1))} className="rounded border border-slate-300 bg-white px-3 py-1.5 text-sm">
              Advance time
            </button>
            <button disabled={busy} onClick={() => void run(() => api.advance(5))} className="rounded border border-slate-300 bg-white px-3 py-1.5 text-sm">
              +5 min
            </button>
            <button disabled={busy} onClick={() => void run(() => api.advance(10))} className="rounded border border-slate-300 bg-white px-3 py-1.5 text-sm">
              +10 min
            </button>
            <button
              disabled={busy}
              onClick={() => void run(api.deteriorate)}
              className="inline-flex items-center gap-1.5 rounded bg-red-700 px-3 py-1.5 text-sm font-medium text-white"
            >
              <Siren size={14} /> Trigger deterioration
            </button>
            <button
              disabled={busy}
              onClick={() => void run(sim?.surge_active ? api.surgeOff : api.surgeOn)}
              className="rounded bg-orange-600 px-3 py-1.5 text-sm font-medium text-white"
            >
              {sim?.surge_active ? "Deactivate surge" : "Activate surge mode"}
            </button>
            <button disabled={busy} onClick={() => void run(api.arrive)} className="rounded border border-slate-300 bg-white px-3 py-1.5 text-sm">
              Patient arrives
            </button>
            <button
              disabled={busy}
              onClick={() => setShowIntake(true)}
              className="rounded border border-slate-300 bg-white px-3 py-1.5 text-sm"
            >
              New Patient
            </button>
            <button
              disabled={busy || !selectedId}
              onClick={() => setShowSendNote(true)}
              className="inline-flex items-center gap-1.5 rounded border border-vigil-300 bg-vigil-50 px-3 py-1.5 text-sm font-medium text-vigil-800 hover:bg-vigil-100 disabled:opacity-50"
            >
              <MessageSquare size={14} /> Send Note (Wearable)
            </button>
            <button
              disabled={busy}
              onClick={() => void run(api.reset)}
              className="inline-flex items-center gap-1.5 rounded border border-slate-300 bg-white px-3 py-1.5 text-sm"
            >
              <RotateCcw size={14} /> Reset simulation
            </button>
          </div>

          <div className="mb-4 grid grid-cols-2 gap-3 md:grid-cols-4 xl:grid-cols-7">
            <Kpi icon={<Users size={16} />} label="Waiting" value={metrics?.patients_waiting ?? "—"} />
            <Kpi icon={<AlertTriangle size={16} />} label="Critical (L1–2)" value={metrics?.critical ?? "—"} warn />
            <Kpi icon={<Activity size={16} />} label="Urgent (L3)" value={metrics?.urgent ?? "—"} />
            <Kpi
              icon={<Siren size={16} />}
              label="RECHECK NOW"
              value={metrics?.recheck_now ?? "—"}
              alert={(metrics?.recheck_now ?? 0) > 0}
            />
            <Kpi icon={<Clock size={16} />} label="Avg wait" value={`${metrics?.average_wait ?? 0}m`} />
            <Kpi icon={<Clock size={16} />} label="Longest wait" value={`${metrics?.longest_wait ?? 0}m`} />
            <Kpi label="Surge / pressure" value={metrics?.surge_active ? `${metrics.queue_pressure.toFixed(1)}×` : "Off"} />
          </div>

          <div className="overflow-hidden rounded-lg border border-slate-200 bg-white">
            <div className="flex items-center justify-between border-b border-slate-100 px-4 py-2">
              <h1 className="text-sm font-semibold text-slate-900">Clinical priority queue</h1>
              <p className="text-[11px] text-slate-500">Sorted by acuity, alerts, and risk — not arrival order. Synthetic data only.</p>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="bg-slate-50 text-[11px] uppercase tracking-wide text-slate-500">
                  <tr>
                    <th className="px-3 py-2">Patient</th>
                    <th className="px-3 py-2">Age</th>
                    <th className="px-3 py-2">Complaint</th>
                    <th className="px-3 py-2">Acuity</th>
                    <th className="px-3 py-2">Confidence</th>
                    <th className="px-3 py-2">Wait</th>
                    <th className="px-3 py-2">Trend</th>
                    <th className="px-3 py-2">Vitals</th>
                    <th className="px-3 py-2">Alert</th>
                  </tr>
                </thead>
                <tbody>
                  {patients.map((p) => (
                    <tr
                      key={p.id}
                      onClick={() => void open(p.id)}
                      className={`cursor-pointer border-t border-slate-100 hover:bg-vigil-50/70 ${
                        p.recheck_now ? "bg-red-50" : p.status === "intake" ? "bg-violet-50/40" : ""
                      } ${selectedId === p.id ? "ring-inset ring-2 ring-vigil-500" : ""}`}
                    >
                      <td className="px-3 py-2">
                        <div className="font-mono text-xs text-vigil-800">{p.display_id}</div>
                        <div className="text-xs text-slate-500">{p.name}</div>
                        {p.status === "intake" && <div className="text-[10px] font-semibold text-vigil-700">NEEDS DECISION</div>}
                      </td>
                      <td className="px-3 py-2 tabular">{p.age}</td>
                      <td className="max-w-[16rem] px-3 py-2 text-slate-800">{p.chief_complaint}</td>
                      <td className="px-3 py-2">
                        <span className={`inline-flex rounded px-2 py-0.5 text-xs font-semibold ${acuityClass(p.effective_acuity)}`}>
                          L{p.effective_acuity}
                        </span>
                      </td>
                      <td className="px-3 py-2">
                        <div className="tabular text-xs font-medium">{p.current_confidence}%</div>
                        <div className="text-[10px] text-slate-500">{p.current_confidence_label}</div>
                      </td>
                      <td className="px-3 py-2 tabular">{p.wait_minutes}m</td>
                      <td className={`px-3 py-2 text-xs ${p.risk_trend === "deteriorating" ? "font-semibold text-red-700" : "text-slate-600"}`}>
                        {trendLabel(p.risk_trend)}
                      </td>
                      <td className="px-3 py-2 font-mono text-[11px] text-slate-600">
                        SpO₂ {p.vitals.spo2 ?? "—"} · HR {p.vitals.heart_rate ?? "—"} · RR {p.vitals.respiratory_rate ?? "—"}
                      </td>
                      <td className="px-3 py-2">
                        <div className="flex items-center gap-1">
                          {p.recheck_now && (
                            <span className="rounded bg-red-600 px-2 py-0.5 text-[10px] font-bold uppercase text-white">Recheck now</span>
                          )}
                          {p.has_active_alert && (
                            <span className="inline-flex items-center gap-1 rounded bg-sky-100 px-1.5 py-0.5 text-[10px] font-semibold text-sky-800 border border-sky-200">
                              <MessageSquare size={10} /> Note
                            </span>
                          )}
                          {!p.recheck_now && !p.has_active_alert && (
                            <span className="text-xs text-slate-400">—</span>
                          )}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
          <p className="mt-3 max-w-4xl text-[11px] leading-relaxed text-slate-500">
            Competition prototype using synthetic patients and simulated thresholds. Vigil does not diagnose, prescribe,
            admit, or discharge. Not clinically validated. Not a medical device. Traditional triage decides once; Vigil
            makes the first recommendation and keeps watching patients who are still waiting.
          </p>
        </main>

        {showIntake && (
          <PatientIntakeModal
            onClose={() => setShowIntake(false)}
            onCreated={(p) => {
              setShowIntake(false);
              setSelectedId(p.id);
              setDetail(p);
              void refresh();
            }}
          />
        )}
        {showSendNote && detail && (
          <SendNoteModal
            patient={detail}
            onClose={() => setShowSendNote(false)}
            onSent={(p) => {
              setDetail(p);
              void refresh();
            }}
          />
        )}
        {detail && (
          <PatientDrawer
            patient={detail}
            onClose={() => {
              setSelectedId(null);
              setDetail(null);
            }}
            onUpdated={(p) => {
              setDetail(p);
              void refresh();
            }}
            onOpenSendNote={() => setShowSendNote(true)}
          />
        )}
      </div>
    </div>
  );
}

function Kpi({
  label,
  value,
  icon,
  warn,
  alert,
}: {
  label: string;
  value: string | number;
  icon?: ReactNode;
  warn?: boolean;
  alert?: boolean;
}) {
  return (
    <div
      className={`rounded-lg border bg-white px-3 py-3 ${
        alert ? "border-red-300 bg-red-50" : warn ? "border-orange-200" : "border-slate-200"
      }`}
    >
      <div className="flex items-center gap-1.5 text-[11px] uppercase tracking-wide text-slate-500">
        {icon}
        {label}
      </div>
      <div className={`mt-1 text-2xl font-semibold tabular ${alert ? "text-red-700" : "text-slate-900"}`}>{value}</div>
    </div>
  );
}
