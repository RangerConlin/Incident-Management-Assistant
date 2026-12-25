import { useState } from "react";
import { Link } from "react-router-dom";
import StatusPill from "../../../components/table/StatusPill";
import { useCreateHazard, useHazardsForTask, useUpdateHazard } from "../../safety/hooks";

type HazardForm = {
  title: string;
  category: string;
  description: string;
  controls: string;
  ppe: string;
  severity: number;
  probability: number;
  exposure: number;
};

const EMPTY_FORM: HazardForm = {
  title: "",
  category: "",
  description: "",
  controls: "",
  ppe: "",
  severity: 1,
  probability: 1,
  exposure: 1,
};

export default function SafetyTab({ incidentId, taskId }: { incidentId: string; taskId: number }) {
  const { data: hazards = [], isLoading } = useHazardsForTask(incidentId, taskId);
  const createHazard = useCreateHazard(incidentId);
  const updateHazard = useUpdateHazard(incidentId);
  const [adding, setAdding] = useState(false);
  const [form, setForm] = useState<HazardForm>(EMPTY_FORM);

  const save = () => {
    createHazard.mutate(
      {
        title: form.title,
        category: form.category,
        description: form.description,
        controls: form.controls.split(",").map((s) => s.trim()).filter(Boolean),
        ppe: form.ppe.split(",").map((s) => s.trim()).filter(Boolean),
        default_spe: { severity: form.severity, probability: form.probability, exposure: form.exposure },
        task_ids: [taskId],
      },
      { onSuccess: () => { setAdding(false); setForm(EMPTY_FORM); } },
    );
  };

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
        <p style={{ opacity: 0.7, margin: 0 }}>Hazards linked to this task's SPE register.</p>
        <div style={{ display: "flex", gap: 8 }}>
          <Link to="/safety/hazards" className="secondary" style={{ width: "auto", padding: "8px 14px", borderRadius: 6 }}>
            Full Hazard Dashboard
          </Link>
          <button style={{ width: "auto" }} onClick={() => setAdding((v) => !v)}>
            {adding ? "Cancel" : "+ Add Hazard"}
          </button>
        </div>
      </div>

      {adding && (
        <div className="detail-header" style={{ marginBottom: 16 }}>
          <div className="field">
            <label>Title</label>
            <input value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} />
          </div>
          <div className="field">
            <label>Category</label>
            <input value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })} />
          </div>
          <div className="field" style={{ gridColumn: "1 / -1" }}>
            <label>Description</label>
            <textarea value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
          </div>
          <div className="field">
            <label>Severity (1–5)</label>
            <input type="number" min={1} max={5} value={form.severity} onChange={(e) => setForm({ ...form, severity: Number(e.target.value) })} />
          </div>
          <div className="field">
            <label>Probability (1–5)</label>
            <input type="number" min={1} max={5} value={form.probability} onChange={(e) => setForm({ ...form, probability: Number(e.target.value) })} />
          </div>
          <div className="field">
            <label>Exposure (1–4)</label>
            <input type="number" min={1} max={4} value={form.exposure} onChange={(e) => setForm({ ...form, exposure: Number(e.target.value) })} />
          </div>
          <div className="field">
            <label>Controls (comma-separated)</label>
            <input value={form.controls} onChange={(e) => setForm({ ...form, controls: e.target.value })} />
          </div>
          <div className="field">
            <label>PPE (comma-separated)</label>
            <input value={form.ppe} onChange={(e) => setForm({ ...form, ppe: e.target.value })} />
          </div>
          <div>
            <button style={{ width: "auto" }} disabled={!form.title || !form.category} onClick={save}>
              Save Hazard
            </button>
          </div>
        </div>
      )}

      {isLoading ? (
        <p>Loading…</p>
      ) : hazards.length === 0 ? (
        <p style={{ opacity: 0.6 }}>No hazards linked to this task yet.</p>
      ) : (
        hazards.map((h) => (
          <div key={h.id} className="list-item" style={{ cursor: "default" }}>
            <div>
              <div style={{ fontWeight: 600 }}>
                {h.title} <span style={{ opacity: 0.6, fontWeight: 400 }}>({h.category})</span>
              </div>
              <div style={{ fontSize: "0.85rem", opacity: 0.7 }}>{h.description}</div>
              {h.controls.length > 0 && (
                <div style={{ fontSize: "0.8rem", opacity: 0.6 }}>Controls: {h.controls.join(", ")}</div>
              )}
            </div>
            <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
              {h.default_spe && (
                <StatusPill domain="spe-band" statusKey={h.default_spe.band} label={`${h.default_spe.score} — ${h.default_spe.band}`} />
              )}
              <button
                className="danger"
                style={{ width: "auto" }}
                onClick={() => updateHazard.mutate({ hazardId: h.id, body: { task_ids: h.task_ids.filter((t) => t !== taskId) } })}
              >
                Unlink
              </button>
            </div>
          </div>
        ))
      )}
    </div>
  );
}
