import { useState } from "react";
import { useCommsLog, useAddCommsLogEntry, COMMS_PRIORITY_OPTIONS } from "../../communications/log/hooks";

export default function CommunicationsTab({ incidentId, taskId }: { incidentId: string; taskId: number }) {
  const { data: entries = [], isLoading } = useCommsLog(incidentId, { task_id: taskId });
  const addEntry = useAddCommsLogEntry(incidentId);
  const [message, setMessage] = useState("");
  const [priority, setPriority] = useState("Routine");

  const submit = () => {
    if (!message.trim()) return;
    addEntry.mutate(
      { message: message.trim(), priority, task_id: taskId },
      { onSuccess: () => setMessage("") },
    );
  };

  return (
    <div>
      <div style={{ display: "flex", gap: 8, marginBottom: 16 }}>
        <input
          placeholder="Log a comms entry for this task…"
          value={message}
          onChange={(e) => setMessage(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && submit()}
        />
        <select style={{ maxWidth: 140 }} value={priority} onChange={(e) => setPriority(e.target.value)}>
          {COMMS_PRIORITY_OPTIONS.map((p) => (
            <option key={p} value={p}>
              {p}
            </option>
          ))}
        </select>
        <button style={{ width: "auto" }} disabled={!message.trim()} onClick={submit}>
          Log
        </button>
      </div>

      {isLoading ? (
        <p>Loading…</p>
      ) : entries.length === 0 ? (
        <p style={{ opacity: 0.6 }}>No communications logged for this task yet.</p>
      ) : (
        <div className="message-list">
          {entries.map((e) => (
            <div key={e.comms_id} className="message">
              <div className="meta">
                {new Date(e.ts_utc).toLocaleString()} · {e.priority}
                {e.from_unit || e.to_unit ? ` · ${e.from_unit} → ${e.to_unit}` : ""}
              </div>
              {e.message}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
