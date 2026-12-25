import { useMemo } from "react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import * as api from "../../../api/endpoints";

// Intel items carry linked_task_ids as plain numeric-id strings (matches
// desktop's apps/desktop/.../intel_item_detail_window.py int(tid) parsing);
// there's no server-side task_id filter on /intel/items, so this is a
// client-side filter over the incident's items (see backend survey).
export default function IntelTab({ incidentId, taskId }: { incidentId: string; taskId: number }) {
  const { data: items = [], isLoading } = useQuery({
    queryKey: ["incident", incidentId, "intel", "items", "all"],
    queryFn: () => api.listIntelItems(incidentId),
  });

  const linked = useMemo(
    () => items.filter((item) => item.linked_task_ids.some((tid) => Number(tid) === taskId)),
    [items, taskId],
  );

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
        <p style={{ opacity: 0.7, margin: 0 }}>Intel items (clues, hazards, assessments) linked to this task.</p>
        <Link to="/intel/items" className="secondary" style={{ width: "auto", padding: "8px 14px", borderRadius: 6 }}>
          Full Intel Items Board
        </Link>
      </div>

      {isLoading ? (
        <p>Loading…</p>
      ) : linked.length === 0 ? (
        <p style={{ opacity: 0.6 }}>No intel items linked to this task yet.</p>
      ) : (
        linked.map((item) => (
          <div key={item.id} className="list-item" style={{ cursor: "default" }}>
            <div>
              <Link to={`/intel/items/${item.id}`} style={{ fontWeight: 600 }}>
                {item.title}
              </Link>
              <div style={{ fontSize: "0.85rem", opacity: 0.7 }}>
                {item.item_type} · {item.status} · {item.priority} priority
              </div>
            </div>
          </div>
        ))
      )}
    </div>
  );
}
