import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import * as api from "../../../api/endpoints";
import LocationBox from "../../../components/LocationBox";
import StatusPill from "../../../components/table/StatusPill";
import { useSession } from "../../../auth/SessionContext";
import PlanningTab from "./PlanningTab";
import TeamsTab from "./TeamsTab";
import AssignmentDetailsTab from "./AssignmentDetailsTab";
import SafetyTab from "./SafetyTab";
import CommunicationsTab from "./CommunicationsTab";
import DebriefingTab from "./DebriefingTab";
import IntelTab from "./IntelTab";
import LogTab from "./LogTab";
import AttachmentsPanel from "../../../components/attachments/AttachmentsPanel";
import {
  TASK_CATEGORIES,
  TASK_PRIORITIES,
  TASK_STATUS_OPTIONS,
  TASK_TYPES_BY_CATEGORY,
  taskStatusLabel,
  useSetTaskStatus,
  useTaskDetail,
  useUpdateTask,
} from "./hooks";

type Tab =
  | "overview"
  | "teams"
  | "assignment"
  | "safety"
  | "communications"
  | "debriefing"
  | "attachments"
  | "intel"
  | "log"
  | "planning";

const TABS: { key: Tab; label: string }[] = [
  { key: "overview", label: "Overview" },
  { key: "teams", label: "Teams" },
  { key: "planning", label: "Planning" },
  { key: "assignment", label: "Assignment Details" },
  { key: "safety", label: "Safety" },
  { key: "communications", label: "Communications" },
  { key: "debriefing", label: "Debriefing" },
  { key: "attachments", label: "Attachments" },
  { key: "intel", label: "Intel" },
  { key: "log", label: "Log" },
];

export default function TaskDetailPage() {
  const { taskId } = useParams();
  const { incidentId, user, personnel } = useSession();
  const navigate = useNavigate();
  const [tab, setTab] = useState<Tab>("overview");
  const [narrativeDraft, setNarrativeDraft] = useState("");

  const id = Number(taskId);
  const { data: task, isLoading, error } = useTaskDetail(incidentId!, id);
  const updateTask = useUpdateTask(incidentId!);
  const setStatus = useSetTaskStatus(incidentId!);

  const { data: narratives = [], refetch: refetchNarratives } = useQuery({
    queryKey: ["incident", incidentId, "tasks", id, "narratives"],
    queryFn: () => api.listNarratives(incidentId!, id),
    enabled: Boolean(incidentId),
  });

  if (!incidentId) return null;
  if (isLoading) return <p>Loading task…</p>;
  if (error || !task) return <p className="error">Could not load this task.</p>;

  const save = (body: Record<string, unknown>) => updateTask.mutate({ taskId: id, body });

  const primaryTeam = task.task_teams.find((tt) => tt.is_primary);

  const submitNarrative = async () => {
    if (!narrativeDraft.trim()) return;
    await api.createNarrative(incidentId, {
      task_id: id,
      timestamp: new Date().toISOString(),
      narrative: narrativeDraft.trim(),
      entered_by: String(personnel?.person_record ?? user?.user_id ?? ""),
    });
    setNarrativeDraft("");
    refetchNarratives();
  };

  return (
    <div className="detail-page">
      <button className="secondary" style={{ width: "auto", marginBottom: 12 }} onClick={() => navigate("/ops/tasks")}>
        ← Task Status Board
      </button>
      <h2>
        {task.task_id} — {task.title}
      </h2>

      <div className="detail-tabs">
        {TABS.map((t) => (
          <button
            key={t.key}
            className={`detail-tab ${tab === t.key ? "active" : ""}`}
            onClick={() => setTab(t.key)}
          >
            {t.label}
          </button>
        ))}
      </div>

      {tab === "overview" && (
        <>
          <div className="detail-header">
            <div className="field">
              <label>Category</label>
              <select
                value={task.category ?? ""}
                onChange={(e) => save({ category: e.target.value, task_type: null })}
              >
                <option value="">Select a category…</option>
                {task.category && !TASK_CATEGORIES.includes(task.category) && (
                  <option value={task.category}>{task.category}</option>
                )}
                {TASK_CATEGORIES.map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
            </div>
            <div className="field">
              <label>Type</label>
              <select
                value={task.task_type ?? ""}
                disabled={!task.category}
                onChange={(e) => save({ task_type: e.target.value })}
              >
                <option value="">{task.category ? "Select a type…" : "Select a category first"}</option>
                {task.task_type && !(TASK_TYPES_BY_CATEGORY[task.category ?? ""] ?? []).includes(task.task_type) && (
                  <option value={task.task_type}>{task.task_type}</option>
                )}
                {(TASK_TYPES_BY_CATEGORY[task.category ?? ""] ?? []).map((t) => (
                  <option key={t} value={t}>
                    {t}
                  </option>
                ))}
              </select>
            </div>
            <div className="field">
              <label>Priority</label>
              <select value={task.priority ?? ""} onChange={(e) => save({ priority: e.target.value })}>
                <option value="">Select a priority…</option>
                {task.priority && !TASK_PRIORITIES.includes(task.priority) && (
                  <option value={task.priority}>{task.priority}</option>
                )}
                {TASK_PRIORITIES.map((p) => (
                  <option key={p} value={p}>
                    {p}
                  </option>
                ))}
              </select>
            </div>
            <div className="field">
              <label>Status</label>
              <div style={{ display: "flex", alignItems: "center", gap: 8, minWidth: 0 }}>
                <StatusPill domain="task" statusKey={task.status.toLowerCase()} label={taskStatusLabel(task.status)} />
                <select
                  style={{ flex: 1, minWidth: 0 }}
                  value=""
                  onChange={(e) => e.target.value && setStatus.mutate({ taskId: id, statusKey: e.target.value })}
                >
                  <option value="">Change status…</option>
                  {TASK_STATUS_OPTIONS.map((s) => (
                    <option key={s.key} value={s.key}>
                      {s.label}
                    </option>
                  ))}
                </select>
              </div>
            </div>
            <div className="field">
              <label>Task ID</label>
              <input defaultValue={task.task_id} onBlur={(e) => save({ task_id: e.target.value })} />
            </div>
            <div className="field">
              <label>Primary Team</label>
              <input value={primaryTeam?.team_name ?? "None assigned"} readOnly />
            </div>
            <div className="field" style={{ gridColumn: "1 / -1" }}>
              <label>Title</label>
              <input defaultValue={task.title} onBlur={(e) => save({ title: e.target.value })} />
            </div>
            <div className="field">
              <label>Location</label>
              <LocationBox
                incidentId={incidentId}
                value={{
                  location: task.location,
                  location_kind: task.location_kind,
                  location_facility_id: task.location_facility_id,
                  location_geocoded_address: task.location_geocoded_address,
                  location_latitude: task.location_latitude,
                  location_longitude: task.location_longitude,
                  location_feature_id: task.location_feature_id,
                }}
                onChange={(patch) => save({ ...patch })}
              />
            </div>
            <div className="field" style={{ gridColumn: "1 / -1" }}>
              <label>Assignment</label>
              <textarea defaultValue={task.assignment ?? ""} onBlur={(e) => save({ assignment: e.target.value })} />
            </div>
          </div>

          <h3>Narrative</h3>
          <div className="field" style={{ flexDirection: "row", gap: 8 }}>
            <input
              placeholder="Add a narrative entry…"
              value={narrativeDraft}
              onChange={(e) => setNarrativeDraft(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && submitNarrative()}
            />
            <button style={{ width: "auto" }} disabled={!narrativeDraft.trim()} onClick={submitNarrative}>
              Add
            </button>
          </div>
          <div className="message-list" style={{ maxHeight: 220 }}>
            {narratives.slice(0, 10).map((n) => (
              <div key={n.id} className="message">
                <div className="meta">
                  {n.entered_by_display || n.entered_by} · {new Date(n.timestamp).toLocaleString()}
                </div>
                {n.narrative}
              </div>
            ))}
            {narratives.length === 0 && <p style={{ opacity: 0.6 }}>No narrative entries yet.</p>}
          </div>
        </>
      )}

      {tab === "teams" && <TeamsTab incidentId={incidentId} task={task} />}

      {tab === "planning" && <PlanningTab incidentId={incidentId} task={task} />}

      {tab === "assignment" && <AssignmentDetailsTab incidentId={incidentId} taskId={id} />}

      {tab === "safety" && <SafetyTab incidentId={incidentId} taskId={id} />}

      {tab === "communications" && <CommunicationsTab incidentId={incidentId} taskId={id} />}

      {tab === "debriefing" && <DebriefingTab incidentId={incidentId} taskId={id} />}

      {tab === "attachments" && <AttachmentsPanel incidentId={incidentId} ownerType="task" ownerId={String(id)} />}

      {tab === "intel" && <IntelTab incidentId={incidentId} taskId={id} />}

      {tab === "log" && <LogTab incidentId={incidentId} taskId={id} />}
    </div>
  );
}
