import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import * as api from "../../../api/endpoints";
import { useSession } from "../../../auth/SessionContext";

function useIcs214ForTask(incidentId: string, taskId: number) {
  return useQuery({
    queryKey: ["incident", incidentId, "ics214", "task", taskId],
    queryFn: () => api.listIcs214EntriesForTask(incidentId, taskId),
  });
}

export default function LogTab({ incidentId, taskId }: { incidentId: string; taskId: number }) {
  const { user, personnel } = useSession();
  const queryClient = useQueryClient();
  const { data: entries = [], isLoading } = useIcs214ForTask(incidentId, taskId);
  const invalidate = () => queryClient.invalidateQueries({ queryKey: ["incident", incidentId, "ics214", "task", taskId] });

  const createEntry = useMutation({
    mutationFn: (body: { text: string; critical_flag: boolean }) =>
      api.createIcs214Entry(incidentId, {
        text: body.text,
        task_ids: [taskId],
        critical_flag: body.critical_flag,
        created_by: String(personnel?.person_record ?? user?.user_id ?? ""),
      }),
    onSuccess: invalidate,
  });
  const voidEntry = useMutation({
    mutationFn: (entryId: string) =>
      api.voidIcs214Entry(incidentId, entryId, String(personnel?.person_record ?? user?.user_id ?? ""), "Voided from task log"),
    onSuccess: invalidate,
  });

  const [text, setText] = useState("");
  const [critical, setCritical] = useState(false);

  const submit = () => {
    if (!text.trim()) return;
    createEntry.mutate({ text: text.trim(), critical_flag: critical }, { onSuccess: () => { setText(""); setCritical(false); } });
  };

  return (
    <div>
      <h3>ICS-214 Activity Log</h3>
      <div style={{ display: "flex", gap: 8, marginBottom: 8 }}>
        <input
          placeholder="Log an activity entry for this task…"
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && submit()}
        />
        <label style={{ display: "flex", alignItems: "center", gap: 4, whiteSpace: "nowrap" }}>
          <input type="checkbox" checked={critical} onChange={(e) => setCritical(e.target.checked)} />
          Critical
        </label>
        <button style={{ width: "auto" }} disabled={!text.trim()} onClick={submit}>
          Add
        </button>
      </div>

      {isLoading ? (
        <p>Loading…</p>
      ) : entries.length === 0 ? (
        <p style={{ opacity: 0.6 }}>No ICS-214 entries for this task yet.</p>
      ) : (
        <div className="message-list" style={{ marginBottom: 20 }}>
          {entries.map((e) => (
            <div key={e.id} className="message" style={e.voided ? { opacity: 0.5 } : undefined}>
              <div className="meta">
                {new Date(e.occurred_at).toLocaleString()} {e.critical_flag && "· CRITICAL"} {e.voided && "· VOIDED"}
              </div>
              {e.text}
              {!e.voided && (
                <div style={{ marginTop: 4 }}>
                  <button className="secondary" style={{ width: "auto", padding: "2px 8px" }} onClick={() => voidEntry.mutate(e.id)}>
                    Void
                  </button>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
