import { useEffect, useState } from "react";
import * as api from "../../../api/endpoints";
import { useQuery } from "@tanstack/react-query";

// Field keys mirror desktop's apps/desktop/.../task_detail_widget.py
// _build_assignment_details_tab exactly, since both clients read/write the
// same freeform task_assignment dict (routers/operations.py get/save_task_assignment).
const GROUND_FIELDS: { key: string; label: string; multiline?: boolean }[] = [
  { key: "g_prev", label: "Previous Search Efforts in Area", multiline: true },
  { key: "g_pres", label: "Present Search Efforts in Area", multiline: true },
  { key: "g_time", label: "Time Allocated" },
  { key: "g_size", label: "Size of Assignment" },
  { key: "g_drop", label: "Drop Off Instructions", multiline: true },
  { key: "g_pick", label: "Pickup Instructions", multiline: true },
];

const POD_FIELDS: { key: string; label: string }[] = [
  { key: "g_pod_resp", label: "Expected POD — Responsive Subject" },
  { key: "g_pod_unresp", label: "Expected POD — Unresponsive Subject" },
  { key: "g_pod_clues", label: "Expected POD — Clues" },
];
const POD_OPTIONS = ["", "High", "Medium", "Low"];

const AIR_FIELDS: { key: string; label: string; multiline?: boolean }[] = [
  { key: "a_aoo", label: "WMIRS Area of Operations" },
  { key: "a_dep", label: "Departure Airport" },
  { key: "a_dest", label: "Destination Airport" },
  { key: "a_etd", label: "ETD (HH:MM[:SS])" },
  { key: "a_ete", label: "ETE (HH:MM[:SS])" },
  { key: "a_other_ac", label: "Other Aircraft in Area (Location & Callsign)", multiline: true },
  { key: "a_gt_in_area", label: "Ground Teams in Area (Location & Callsign)", multiline: true },
  { key: "a_obj", label: "Sortie Objectives", multiline: true },
  { key: "a_deliv", label: "Sortie Deliverables", multiline: true },
  { key: "a_actions", label: "Actions To Be Taken on Objectives & Deliverables", multiline: true },
  { key: "a_route", label: "Route of Flight" },
  { key: "a_alt", label: "Altitude Assignment & Restrictions" },
  { key: "a_speed", label: "Airspeed Expected & Restrictions" },
  { key: "a_sep", label: "Aircraft Separation (Adjoining Areas)" },
  { key: "a_emerg", label: "Emergency/Alternate Fields" },
  { key: "a_mlats", label: "Military Low Altitude Training Routes" },
  { key: "a_haz", label: "Hazards to Flight", multiline: true },
  { key: "a_sp_pattern", label: "Search Pattern" },
  { key: "a_sp_vis", label: "Search Visibility (NM)" },
  { key: "a_sp_alt", label: "Search Altitude (AGL)" },
  { key: "a_sp_speed", label: "Search Speed (Knots)" },
  { key: "a_sp_track", label: "Track Spacing (NM)" },
  { key: "a_sp_pod", label: "Probability of Detection (0-100)" },
  { key: "a_sp_tts", label: "Time to Search Area (hrs)" },
  { key: "a_sp_ts", label: "Time Started Search (HH:MM[:SS])" },
  { key: "a_sp_te", label: "Time Ended Search (HH:MM[:SS])" },
  { key: "a_sp_tisa", label: "Time in Search Area (hrs)" },
  { key: "a_sp_tfsa", label: "Time From Search Area (hrs)" },
  { key: "a_sp_total", label: "Total Sortie Time (hrs)" },
];

const TERRAIN_OPTIONS = ["", "Flat", "Rolling Hills", "Rugged Hills", "Mountainous"];
const COVER_OPTIONS = ["", "Open", "Moderate", "Heavy", "Light Snow", "Heavy Snow"];
const TURB_OPTIONS = ["", "Light", "Moderate", "Heavy"];

export default function AssignmentDetailsTab({ incidentId, taskId }: { incidentId: string; taskId: number }) {
  const [subTab, setSubTab] = useState<"ground" | "air">("ground");
  const [data, setData] = useState<Record<string, unknown>>({});
  const [loaded, setLoaded] = useState(false);

  const { data: fetched, isLoading } = useQuery({
    queryKey: ["incident", incidentId, "tasks", taskId, "assignment"],
    queryFn: () => api.getTaskAssignment(incidentId, taskId),
  });

  useEffect(() => {
    if (fetched && !loaded) {
      setData(fetched);
      setLoaded(true);
    }
  }, [fetched, loaded]);

  const field = (key: string) => String(data[key] ?? "");

  const save = (key: string, value: string) => {
    const next = { ...data, [key]: value };
    setData(next);
    api.saveTaskAssignment(incidentId, taskId, next);
  };

  if (isLoading && !loaded) return <p>Loading…</p>;

  return (
    <div>
      <div className="tabs">
        <button className={subTab === "ground" ? undefined : "inactive"} onClick={() => setSubTab("ground")}>
          Ground Information
        </button>
        <button className={subTab === "air" ? undefined : "inactive"} onClick={() => setSubTab("air")}>
          Air Information
        </button>
      </div>

      {subTab === "ground" && (
        <div>
          {GROUND_FIELDS.map((f) => (
            <div className="field" key={f.key}>
              <label>{f.label}</label>
              {f.multiline ? (
                <textarea defaultValue={field(f.key)} onBlur={(e) => save(f.key, e.target.value)} />
              ) : (
                <input defaultValue={field(f.key)} onBlur={(e) => save(f.key, e.target.value)} />
              )}
            </div>
          ))}
          <h3>Expected POD</h3>
          <div className="detail-header">
            {POD_FIELDS.map((f) => (
              <div className="field" key={f.key}>
                <label>{f.label}</label>
                <select value={field(f.key)} onChange={(e) => save(f.key, e.target.value)}>
                  {POD_OPTIONS.map((o) => (
                    <option key={o} value={o}>
                      {o || "—"}
                    </option>
                  ))}
                </select>
              </div>
            ))}
          </div>
        </div>
      )}

      {subTab === "air" && (
        <div>
          <div className="detail-header">
            {AIR_FIELDS.map((f) => (
              <div className="field" key={f.key} style={f.multiline ? { gridColumn: "1 / -1" } : undefined}>
                <label>{f.label}</label>
                {f.multiline ? (
                  <textarea defaultValue={field(f.key)} onBlur={(e) => save(f.key, e.target.value)} />
                ) : (
                  <input defaultValue={field(f.key)} onBlur={(e) => save(f.key, e.target.value)} />
                )}
              </div>
            ))}
            <div className="field">
              <label>Terrain</label>
              <select value={field("a_sp_terrain")} onChange={(e) => save("a_sp_terrain", e.target.value)}>
                {TERRAIN_OPTIONS.map((o) => (
                  <option key={o} value={o}>
                    {o || "—"}
                  </option>
                ))}
              </select>
            </div>
            <div className="field">
              <label>Cover</label>
              <select value={field("a_sp_cover")} onChange={(e) => save("a_sp_cover", e.target.value)}>
                {COVER_OPTIONS.map((o) => (
                  <option key={o} value={o}>
                    {o || "—"}
                  </option>
                ))}
              </select>
            </div>
            <div className="field">
              <label>Turbulence</label>
              <select value={field("a_sp_turb")} onChange={(e) => save("a_sp_turb", e.target.value)}>
                {TURB_OPTIONS.map((o) => (
                  <option key={o} value={o}>
                    {o || "—"}
                  </option>
                ))}
              </select>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
