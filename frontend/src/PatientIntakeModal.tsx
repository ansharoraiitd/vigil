import { useState } from "react";
import { X } from "lucide-react";
import { api } from "./api";
import type { PatientDetail } from "./types";

const CATEGORIES = [
  { value: "chest_pain", label: "Chest Pain" },
  { value: "respiratory_distress", label: "Respiratory Distress" },
  { value: "stroke_like", label: "Stroke-like Symptoms" },
  { value: "allergic_reaction", label: "Allergic Reaction" },
  { value: "trauma", label: "Trauma" },
  { value: "abdominal_pain", label: "Abdominal Pain" },
  { value: "fever", label: "Fever" },
  { value: "weakness", label: "Weakness" },
  { value: "low_oxygen", label: "Low Oxygen" },
  { value: "pain", label: "Pain (General)" },
  { value: "ambiguous", label: "Ambiguous" },
  { value: "other", label: "Other" },
];

export function PatientIntakeModal({
  onClose,
  onCreated,
}: {
  onClose: () => void;
  onCreated: (p: PatientDetail) => void;
}) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [name, setName] = useState("");
  const [age, setAge] = useState("");
  const [sex, setSex] = useState("U");
  const [chiefComplaint, setChiefComplaint] = useState("");
  const [category, setCategory] = useState("other");
  const [symptomsText, setSymptomsText] = useState("");

  const [historyAvailable, setHistoryAvailable] = useState(true);
  const [historyNotes, setHistoryNotes] = useState("");
  const [medicalHistoryText, setMedicalHistoryText] = useState("");

  const [temp, setTemp] = useState("");
  const [hr, setHr] = useState("");
  const [rr, setRr] = useState("");
  const [sbp, setSbp] = useState("");
  const [dbp, setDbp] = useState("");
  const [spo2, setSpo2] = useState("");
  const [pain, setPain] = useState("0");
  const [mental, setMental] = useState("alert");
  const [distress, setDistress] = useState("none");
  const [reliability, setReliability] = useState("reliable");

  const submit = async () => {
    if (!name.trim() || !chiefComplaint.trim() || !age.trim()) {
      setError("Name, age, and chief complaint are required.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const payload = {
        name: name.trim(),
        age: parseInt(age, 10),
        sex,
        chief_complaint: chiefComplaint.trim(),
        complaint_category: category,
        symptoms: symptomsText
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean),
        history_available: historyAvailable,
        history_notes: historyNotes.trim(),
        medical_history: medicalHistoryText
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean),
        temperature_c: temp ? parseFloat(temp) : null,
        heart_rate: hr ? parseInt(hr, 10) : null,
        respiratory_rate: rr ? parseInt(rr, 10) : null,
        sbp: sbp ? parseInt(sbp, 10) : null,
        dbp: dbp ? parseInt(dbp, 10) : null,
        spo2: spo2 ? parseFloat(spo2) : null,
        pain_score: parseInt(pain, 10) || 0,
        mental_status: mental,
        observed_distress: distress,
        data_reliability: reliability,
      };
      const result = await api.createPatient(payload);
      onCreated(result);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to create patient");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center bg-black/40 pt-12 overflow-y-auto">
      <div className="w-full max-w-2xl rounded-lg border border-slate-200 bg-white shadow-xl mb-12">
        <div className="flex items-center justify-between border-b border-slate-200 px-5 py-3">
          <h2 className="text-sm font-semibold text-slate-900">New Patient Intake</h2>
          <button type="button" onClick={onClose} className="rounded p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-600">
            <X size={16} />
          </button>
        </div>

        <div className="space-y-4 px-5 py-4">
          {/* Demographics */}
          <div>
            <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500 mb-2">Demographics</h3>
            <div className="grid grid-cols-3 gap-3">
              <label className="block text-xs text-slate-600">
                Name *
                <input className="mt-1 w-full rounded border border-slate-300 px-2 py-1.5 text-sm" value={name} onChange={(e) => setName(e.target.value)} />
              </label>
              <label className="block text-xs text-slate-600">
                Age *
                <input type="number" className="mt-1 w-full rounded border border-slate-300 px-2 py-1.5 text-sm" value={age} onChange={(e) => setAge(e.target.value)} />
              </label>
              <label className="block text-xs text-slate-600">
                Sex
                <select className="mt-1 w-full rounded border border-slate-300 px-2 py-1.5 text-sm" value={sex} onChange={(e) => setSex(e.target.value)}>
                  <option value="M">Male</option>
                  <option value="F">Female</option>
                  <option value="U">Unknown</option>
                </select>
              </label>
            </div>
          </div>

          {/* Complaint */}
          <div>
            <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500 mb-2">Chief Complaint</h3>
            <div className="grid grid-cols-2 gap-3">
              <label className="block text-xs text-slate-600">
                Complaint *
                <input className="mt-1 w-full rounded border border-slate-300 px-2 py-1.5 text-sm" value={chiefComplaint} onChange={(e) => setChiefComplaint(e.target.value)} placeholder="e.g. Chest pain radiating to left arm" />
              </label>
              <label className="block text-xs text-slate-600">
                Category
                <select className="mt-1 w-full rounded border border-slate-300 px-2 py-1.5 text-sm" value={category} onChange={(e) => setCategory(e.target.value)}>
                  {CATEGORIES.map((c) => (
                    <option key={c.value} value={c.value}>{c.label}</option>
                  ))}
                </select>
              </label>
            </div>
            <label className="mt-2 block text-xs text-slate-600">
              Symptoms (comma-separated)
              <input className="mt-1 w-full rounded border border-slate-300 px-2 py-1.5 text-sm" value={symptomsText} onChange={(e) => setSymptomsText(e.target.value)} placeholder="e.g. chest pressure, diaphoresis, arm radiation" />
            </label>
          </div>

          {/* Medical History */}
          <div>
            <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500 mb-2">Medical History</h3>
            <label className="flex items-center gap-2 text-xs text-slate-600 mb-2">
              <input type="checkbox" checked={historyAvailable} onChange={(e) => setHistoryAvailable(e.target.checked)} className="rounded border-slate-300" />
              History available
            </label>
            {historyAvailable && (
              <>
                <label className="block text-xs text-slate-600 mb-2">
                  History notes
                  <textarea className="mt-1 w-full rounded border border-slate-300 px-2 py-1.5 text-sm" rows={2} value={historyNotes} onChange={(e) => setHistoryNotes(e.target.value)} placeholder="e.g. Patient reports history of hypertension" />
                </label>
                <label className="block text-xs text-slate-600">
                  Medical conditions (comma-separated)
                  <input className="mt-1 w-full rounded border border-slate-300 px-2 py-1.5 text-sm" value={medicalHistoryText} onChange={(e) => setMedicalHistoryText(e.target.value)} placeholder="e.g. Hypertension, Diabetes, Asthma" />
                </label>
              </>
            )}
          </div>

          {/* Vitals */}
          <div>
            <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500 mb-2">Vitals</h3>
            <div className="grid grid-cols-3 gap-3">
              <label className="block text-xs text-slate-600">
                Temp (°C)
                <input type="number" step="0.1" className="mt-1 w-full rounded border border-slate-300 px-2 py-1.5 text-sm" value={temp} onChange={(e) => setTemp(e.target.value)} placeholder="36.5" />
              </label>
              <label className="block text-xs text-slate-600">
                Heart Rate
                <input type="number" className="mt-1 w-full rounded border border-slate-300 px-2 py-1.5 text-sm" value={hr} onChange={(e) => setHr(e.target.value)} placeholder="80" />
              </label>
              <label className="block text-xs text-slate-600">
                Resp. Rate
                <input type="number" className="mt-1 w-full rounded border border-slate-300 px-2 py-1.5 text-sm" value={rr} onChange={(e) => setRr(e.target.value)} placeholder="16" />
              </label>
              <label className="block text-xs text-slate-600">
                SBP
                <input type="number" className="mt-1 w-full rounded border border-slate-300 px-2 py-1.5 text-sm" value={sbp} onChange={(e) => setSbp(e.target.value)} placeholder="120" />
              </label>
              <label className="block text-xs text-slate-600">
                DBP
                <input type="number" className="mt-1 w-full rounded border border-slate-300 px-2 py-1.5 text-sm" value={dbp} onChange={(e) => setDbp(e.target.value)} placeholder="80" />
              </label>
              <label className="block text-xs text-slate-600">
                SpO₂ (%)
                <input type="number" step="0.1" className="mt-1 w-full rounded border border-slate-300 px-2 py-1.5 text-sm" value={spo2} onChange={(e) => setSpo2(e.target.value)} placeholder="98" />
              </label>
            </div>
            <div className="mt-3 grid grid-cols-4 gap-3">
              <label className="block text-xs text-slate-600">
                Pain (0–10)
                <input type="number" min="0" max="10" className="mt-1 w-full rounded border border-slate-300 px-2 py-1.5 text-sm" value={pain} onChange={(e) => setPain(e.target.value)} />
              </label>
              <label className="block text-xs text-slate-600">
                Mental Status
                <select className="mt-1 w-full rounded border border-slate-300 px-2 py-1.5 text-sm" value={mental} onChange={(e) => setMental(e.target.value)}>
                  <option value="alert">Alert</option>
                  <option value="confused">Confused</option>
                  <option value="lethargic">Lethargic</option>
                  <option value="unresponsive">Unresponsive</option>
                </select>
              </label>
              <label className="block text-xs text-slate-600">
                Distress
                <select className="mt-1 w-full rounded border border-slate-300 px-2 py-1.5 text-sm" value={distress} onChange={(e) => setDistress(e.target.value)}>
                  <option value="none">None</option>
                  <option value="mild">Mild</option>
                  <option value="moderate">Moderate</option>
                  <option value="severe">Severe</option>
                </select>
              </label>
              <label className="block text-xs text-slate-600">
                Reliability
                <select className="mt-1 w-full rounded border border-slate-300 px-2 py-1.5 text-sm" value={reliability} onChange={(e) => setReliability(e.target.value)}>
                  <option value="reliable">Reliable</option>
                  <option value="unreliable">Unreliable</option>
                  <option value="unknown">Unknown</option>
                </select>
              </label>
            </div>
          </div>

          {error && <p className="text-sm text-red-700">{error}</p>}

          <div className="flex justify-end gap-2 border-t border-slate-100 pt-3">
            <button type="button" onClick={onClose} className="rounded border border-slate-300 px-4 py-1.5 text-sm">
              Cancel
            </button>
            <button
              type="button"
              disabled={busy}
              onClick={() => void submit()}
              className="rounded bg-vigil-700 px-4 py-1.5 text-sm font-medium text-white disabled:opacity-50"
            >
              {busy ? "Submitting…" : "Submit Intake"}
            </button>
          </div>

          <p className="text-[10px] text-slate-400">Vigil recommends. A clinician decides. Prototype synthetic data only.</p>
        </div>
      </div>
    </div>
  );
}
