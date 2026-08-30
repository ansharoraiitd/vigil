import { useState } from "react";
import { CheckCircle2, MessageSquare, Send, X } from "lucide-react";
import { api } from "./api";
import type { PatientDetail } from "./types";

const QUICK_OPTIONS = [
  "Pain has increased",
  "Breathing feels worse",
  "Feeling dizzy",
  "Feeling nauseous",
  "Feeling worse than when I arrived",
  "Need assistance",
  "Have something important to tell the nurse",
];

export function SendNoteModal({
  patient,
  onClose,
  onSent,
}: {
  patient: PatientDetail;
  onClose: () => void;
  onSent: (p: PatientDetail) => void;
}) {
  const [selectedQuick, setSelectedQuick] = useState<string>("");
  const [customNote, setCustomNote] = useState<string>("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [submitted, setSubmitted] = useState(false);

  const handleSubmit = async () => {
    const message = [selectedQuick, customNote.trim()].filter(Boolean).join(" — ");
    if (!message) {
      setError("Please select an option or type a note.");
      return;
    }

    setBusy(true);
    setError(null);
    try {
      const updated = await api.sendPatientNote(patient.id, {
        alert_type: "patient_note",
        message,
        severity: "informational",
      });
      setSubmitted(true);
      onSent(updated);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to send note");
      setBusy(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
      <div className="w-full max-w-md rounded-xl border border-slate-200 bg-white p-5 shadow-2xl">
        <div className="flex items-center justify-between border-b border-slate-100 pb-3">
          <div className="flex items-center gap-2">
            <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-vigil-100 text-vigil-700">
              <MessageSquare size={16} />
            </div>
            <div>
              <h2 className="text-sm font-bold text-slate-900">Message Care Team</h2>
              <p className="text-[11px] text-slate-500">Vigil Patient Communication · {patient.name}</p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-600"
          >
            <X size={16} />
          </button>
        </div>

        {submitted ? (
          <div className="py-6 text-center">
            <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-emerald-100 text-emerald-700">
              <CheckCircle2 size={24} />
            </div>
            <h3 className="mt-3 text-base font-semibold text-slate-900">Note Sent to Care Team</h3>
            <p className="mt-1 text-xs text-slate-600">
              Your care team has received your note in the waiting-room queue. When a clinician reviews it, an acknowledgement will appear in your timeline.
            </p>
            <button
              type="button"
              onClick={onClose}
              className="mt-5 w-full rounded-lg bg-slate-900 py-2 text-xs font-semibold text-white hover:bg-slate-800"
            >
              Done
            </button>
          </div>
        ) : (
          <div className="mt-4 space-y-4">
            <div>
              <label className="block text-xs font-medium text-slate-700">
                What would you like the care team to know?
              </label>
              <div className="mt-2 grid grid-cols-1 gap-1.5 sm:grid-cols-2">
                {QUICK_OPTIONS.map((opt) => (
                  <button
                    key={opt}
                    type="button"
                    onClick={() => setSelectedQuick(selectedQuick === opt ? "" : opt)}
                    className={`rounded-lg border px-2.5 py-2 text-left text-xs font-medium transition ${
                      selectedQuick === opt
                        ? "border-vigil-600 bg-vigil-50 text-vigil-900"
                        : "border-slate-200 bg-slate-50 text-slate-700 hover:border-slate-300 hover:bg-slate-100"
                    }`}
                  >
                    {opt}
                  </button>
                ))}
              </div>
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-700">
                Additional details (optional)
              </label>
              <textarea
                rows={3}
                value={customNote}
                onChange={(e) => setCustomNote(e.target.value)}
                placeholder="Describe how you are feeling or any assistance you need..."
                className="mt-1 w-full rounded-lg border border-slate-200 p-2 text-xs text-slate-900 placeholder:text-slate-400 focus:border-vigil-600 focus:outline-none"
              />
            </div>

            {error && <p className="text-xs text-red-600">{error}</p>}

            <div className="flex items-center justify-end gap-2 border-t border-slate-100 pt-3">
              <button
                type="button"
                onClick={onClose}
                className="rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-600 hover:bg-slate-50"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={busy || (!selectedQuick && !customNote.trim())}
                onClick={() => void handleSubmit()}
                className="inline-flex items-center gap-1.5 rounded-lg bg-vigil-700 px-4 py-1.5 text-xs font-semibold text-white shadow-sm hover:bg-vigil-800 disabled:opacity-50"
              >
                <Send size={13} />
                {busy ? "Sending..." : "Send Note"}
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
