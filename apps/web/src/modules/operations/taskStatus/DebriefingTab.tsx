import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import * as api from "../../../api/endpoints";

// Matches desktop's _debrief_type_labels (task_detail_widget.py) — same
// canonical keys stored on the shared debrief doc.
const DEBRIEF_TYPES: { key: string; label: string }[] = [
  { key: "ground", label: "Ground (SAR)" },
  { key: "area", label: "Area Search Supplement" },
  { key: "tracking", label: "Tracking Team Supplement" },
  { key: "hasty", label: "Hasty Search Supplement" },
  { key: "air_general", label: "Air (General)" },
  { key: "air_sar", label: "Air (SAR Worksheet)" },
];

function useTaskDebriefs(incidentId: string, taskId: number) {
  return useQuery({
    queryKey: ["incident", incidentId, "tasks", taskId, "debriefs"],
    queryFn: () => api.listTaskDebriefs(incidentId, taskId),
  });
}

export default function DebriefingTab({ incidentId, taskId }: { incidentId: string; taskId: number }) {
  const queryClient = useQueryClient();
  const { data: debriefs = [], isLoading } = useTaskDebriefs(incidentId, taskId);
  const invalidate = () => queryClient.invalidateQueries({ queryKey: ["incident", incidentId, "tasks", taskId, "debriefs"] });

  const createDebrief = useMutation({
    mutationFn: (body: { sortie_number: string; debriefer_id: string; types: string[] }) =>
      api.createDebrief(incidentId, taskId, body),
    onSuccess: invalidate,
  });
  const archiveDebrief = useMutation({
    mutationFn: (debriefId: number) => api.archiveDebrief(incidentId, debriefId),
    onSuccess: invalidate,
  });

  const [adding, setAdding] = useState(false);
  const [sortie, setSortie] = useState("");
  const [debriefer, setDebriefer] = useState("");
  const [types, setTypes] = useState<string[]>([]);

  const toggleType = (key: string) =>
    setTypes((prev) => (prev.includes(key) ? prev.filter((k) => k !== key) : [...prev, key]));

  const submit = () => {
    if (types.length === 0) return;
    createDebrief.mutate(
      { sortie_number: sortie, debriefer_id: debriefer, types },
      {
        onSuccess: () => {
          setAdding(false);
          setSortie("");
          setDebriefer("");
          setTypes([]);
        },
      },
    );
  };

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "flex-end", marginBottom: 12 }}>
        <button style={{ width: "auto" }} onClick={() => setAdding((v) => !v)}>
          {adding ? "Cancel" : "+ New Debrief"}
        </button>
      </div>

      {adding && (
        <div className="detail-header" style={{ marginBottom: 16 }}>
          <div className="field">
            <label>Sortie Number</label>
            <input value={sortie} onChange={(e) => setSortie(e.target.value)} />
          </div>
          <div className="field">
            <label>Debriefer</label>
            <input value={debriefer} onChange={(e) => setDebriefer(e.target.value)} />
          </div>
          <div className="field" style={{ gridColumn: "1 / -1" }}>
            <label>Debrief Types</label>
            <div style={{ display: "flex", flexWrap: "wrap", gap: 12 }}>
              {DEBRIEF_TYPES.map((t) => (
                <label key={t.key} style={{ display: "flex", alignItems: "center", gap: 4, fontSize: "0.9rem" }}>
                  <input type="checkbox" checked={types.includes(t.key)} onChange={() => toggleType(t.key)} />
                  {t.label}
                </label>
              ))}
            </div>
          </div>
          <div>
            <button style={{ width: "auto" }} disabled={types.length === 0} onClick={submit}>
              Create
            </button>
          </div>
        </div>
      )}

      {isLoading ? (
        <p>Loading…</p>
      ) : debriefs.length === 0 ? (
        <p style={{ opacity: 0.6 }}>No debriefs recorded for this task yet.</p>
      ) : (
        debriefs.map((d) => (
          <div key={d.int_id} className="list-item" style={{ cursor: "default" }}>
            <div>
              <div style={{ fontWeight: 600 }}>
                Sortie {d.sortie_number || "—"} {d.debriefer_id && `· Debriefed by ${d.debriefer_id}`}
              </div>
              <div style={{ fontSize: "0.85rem", opacity: 0.7 }}>
                {d.types.map((k) => DEBRIEF_TYPES.find((t) => t.key === k)?.label ?? k).join(", ")}
              </div>
              <div style={{ fontSize: "0.8rem", opacity: 0.6 }}>{new Date(d.created_at).toLocaleString()}</div>
            </div>
            <button className="secondary" style={{ width: "auto" }} onClick={() => archiveDebrief.mutate(d.int_id)}>
              Archive
            </button>
          </div>
        ))
      )}
    </div>
  );
}
