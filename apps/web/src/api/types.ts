export interface PublicUser {
  user_id: string;
  username: string;
  display_name: string;
  person_record: number | null;
}

export interface PersonnelSummary {
  person_record: number | null;
  person_id: string;
  first_name?: string;
  last_name?: string;
  name: string;
  rank?: string | null;
  primary_role?: string | null;
}

export interface LoginResponse {
  token: string;
  session_id: string;
  user_id: string;
  person_record: number | null;
  user: PublicUser;
  personnel: PersonnelSummary | null;
}

export interface Incident {
  id: string;
  incident_id?: string;
  number: string;
  name: string;
  status?: string;
  type?: string;
}

export interface TeamTypeDefinition {
  id: number;
  name: string;
  type_short: string;
  category: string;
  description: string;
  background_color: string;
  text_color: string;
  icon_key: string;
  capability_ids: string[];
  minimum_personnel: number;
  minimum_vehicles: number;
  minimum_aircraft: number;
  minimum_equipment: number;
  detail_sections: string[];
  is_drone: boolean;
  is_aviation: boolean;
  is_active: boolean;
}

// GET /api/incidents/{id}/operations/team-assignment-rows — one row per team.
export interface TeamAssignmentRow {
  tt_id: number | null;
  task_id: number | string | null;
  team_id: number;
  sortie: string;
  name: string;
  team_type: string;
  leader: string;
  contact: string;
  status: string;
  ci_status: string;
  assignment: string;
  location: string;
  needs_attention: boolean;
  needs_assistance_flag: boolean;
  emergency_flag: boolean;
  last_checkin_at: string | null;
  checkin_reference_at: string | null;
  team_status_updated: string | null;
  last_updated: string | null;
  vehicle: string;
}

// GET /api/incidents/{id}/operations/task-rows — one row per task.
export interface TaskRow {
  id: number;
  number: string;
  name: string;
  assigned_teams: string[];
  status: string;
  priority: string;
  location: string;
  category: string;
  task_type: string;
  due_datetime: string | null;
  created_at: string | null;
  updated_at: string | null;
  created_by: string;
  operational_period: string;
  primary_team: string;
  team_count: number;
  sortie_count: number;
  last_activity_at: string | null;
}

// GET/PATCH .../operations/teams/{team_id} — full team document.
export interface TeamDetail {
  int_id: number;
  name: string | null;
  callsign: string | null;
  team_leader: number | string | null;
  leader_name?: string | null;
  leader_phone?: string | null;
  leader_person_record?: number | string | null;
  member_person_records: number[];
  phone: string | null;
  team_type: string | null;
  role: string | null;
  priority: string | null;
  assignment: string | null;
  notes: string | null;
  status: string;
  ci_status: string;
  status_updated: string | null;
  current_task_id: number | string | null;
  location: string | null;
  operational_unit_id: number | string | null;
  needs_attention: boolean;
  emergency_flag: boolean;
  last_checkin_at: string | null;
  checkin_reference_at: string | null;
  last_comm_ping: string | null;
  last_comm_ts?: string | null;
  last_contact_ts?: string | null;
  last_update_ts?: string | null;
  vehicles_json: string;
  equipment_json: string;
  aircraft_json: string;
  resource_type_id: number | string | null;
  readiness_status: string | null;
  // Ad hoc fields written by the Operations Section resource-assignment
  // form (no dedicated schema server-side, same as desktop's usage).
  ics_resource_kind?: string | null;
  resource_kind?: string | null;
}

// GET /api/resource-types — master resource-type catalog, used for the
// Operations Section "Resource kind" pulldown.
export interface ResourceType {
  id: number | null;
  name: string;
  category: string;
  is_active: boolean;
}

export interface TaskTeam {
  id: number;
  team_id: number;
  team_name: string;
  team_leader: string;
  team_leader_phone: string;
  sortie_id: string | null;
  is_primary: boolean;
  time_assigned: string | null;
  time_briefed: string | null;
  time_enroute: string | null;
  time_arrived: string | null;
  time_discovery: string | null;
  time_complete: string | null;
  time_cleared: string | null;
}

// GET/PATCH .../operations/tasks/{task_id} — full task document.
export interface TaskDetail {
  int_id: number;
  task_id: string;
  title: string;
  category: string | null;
  task_type: string | null;
  priority: string;
  status: string;
  location: string | null;
  location_kind: string;
  location_facility_id: string | null;
  location_geocoded_address: string | null;
  location_latitude: number | null;
  location_longitude: number | null;
  location_feature_id: string | null;
  assignment: string | null;
  created_by: string;
  created_at: string;
  due_time: string | null;
  task_teams: TaskTeam[];
  active_team_ids: number[];
}

// GET /api/objectives?incident_id=... — see objectives.py's _normalize().
export interface ObjectiveTaskLink {
  id: number;
  task_id: number;
  link_type: string;
  created_at: string;
  created_by: string | null;
}

export interface ObjectiveAuditEntry {
  ts: string;
  action: string;
  field: string | null;
  old_value: unknown;
  new_value: unknown;
  user_id: string | null;
}

export interface Objective {
  _id: string;
  incident_id: string;
  code: string;
  text: string;
  priority: string;
  status: string;
  owner_section: string | null;
  op_period_id: string | null;
  due_time: string | null;
  tags: string[];
  display_order: number;
  narrative: string | null;
  task_links: ObjectiveTaskLink[];
  audit: ObjectiveAuditEntry[];
  open_tasks: number;
  total_tasks: number;
  created_by: string | null;
  updated_by: string | null;
  origin_module: string | null;
  origin_id: string | null;
}

// GET /api/incidents/{id}/planning/operational-periods — operational_periods.py.
export interface OperationalPeriod {
  id: number;
  incident_id: string;
  number: number;
  name: string;
  status: "Planned" | "Active" | "Complete" | "Canceled";
  start_time: string;
  end_time: string;
  briefing_time: string;
  debrief_time: string;
  objectives: string;
  weather_summary: string;
  safety_message: string;
  created_at: string;
  updated_at: string;
}

// GET /api/incidents/{id}/planning/meetings — meetings.py.
export interface MeetingAttendee {
  // Some older meetings were seeded without per-item ids (legacy data) --
  // see MeetingDetailPage's "addressable" guard for what that means for
  // editing/removing such a row.
  id: number | null;
  meeting_id: number | null;
  display_name: string;
  attendee_type: string;
  role: string;
  requirement_status: string;
  attendance_status: string;
}

export interface MeetingChecklistItem {
  id: number | null;
  meeting_id: number | null;
  group_name: string;
  text: string;
  assigned_to: string;
  is_complete: boolean;
  is_not_applicable: boolean;
  sort_order: number;
}

export interface MeetingNote {
  id: number;
  meeting_id: number;
  category: string;
  text: string;
  author: string;
  timestamp: string;
  routing_status: string;
  routed_log_refs: string[];
  routed_at: string | null;
}

export interface Meeting {
  id: number;
  incident_id: string;
  operational_period_id: string | null;
  template_id: string | null;
  title: string;
  meeting_date: string;
  start_time: string;
  end_time: string;
  location: string;
  virtual_link: string;
  owner: string;
  status: string;
  show_on_ics230: boolean;
  freeform_notes: string;
  notes_log_routing_status: string;
  created_at: string;
  updated_at: string;
  attendees: MeetingAttendee[];
  checklist_items: MeetingChecklistItem[];
  structured_notes: MeetingNote[];
}

export interface MeetingTemplate {
  slug: string;
  name: string;
  default_duration_minutes: number;
  agenda_sections: string[];
  required_attendee_roles: string[];
  optional_attendee_roles: string[];
  prep_checklist_items: string[];
  agenda_checklist_items: string[];
  closeout_checklist_items: string[];
  appears_on_ics230_default: boolean;
  active: boolean;
}

// GET /api/incidents/{id}/sitreps — sitrep.py.
export interface SitrepSection {
  section_type: string;
  title: string;
  auto_content: string;
  edited_content: string;
  visibility: string;
  review_status: string;
  last_refreshed_at: string | null;
}

export interface Sitrep {
  id: string;
  incident_id: string;
  sitrep_number: number;
  operational_period_id: string | null;
  created_at: string;
  updated_at: string;
  prepared_by: string;
  status: string;
  audience: string;
  approved_by: string | null;
  approved_at: string | null;
  distributed_at: string | null;
  summary: string;
  current_priority: string;
  current_tempo: string;
  next_update_due: string | null;
  sections: SitrepSection[];
}

export interface SitrepOperationalSummary {
  teams: Record<string, number>;
  tasks: Record<string, number>;
  total_checked_in: number;
  alerts: { message: string; source: string }[];
}

export interface SitrepEvent {
  id: string;
  incident_id: string;
  sitrep_id: string | null;
  timestamp: string;
  event_type: string;
  summary: string;
  source: string;
  impact: string;
  visibility: string;
  include_in_sitrep: boolean;
  include_in_214: boolean;
  reviewed_by: string | null;
  notes: string;
  created_at: string;
  updated_at: string;
}

// GET /api/incidents/{id}/planning/work-assignments — work_assignments.py.
// ICS-215/204-style tactics planner. Only the fields this client's UI uses
// are modeled here (hazards/comms/agency_request_links/log_entries/outputs
// exist on the real doc but have no web UI yet).
export interface WorkAssignmentResourceAssignment {
  id: number;
  resource_kind: string;
  resource_id: string;
  display_name: string;
  status: string;
  assigned_at: string | null;
  released_at: string | null;
  notes: string;
}

export interface WorkAssignmentResourceRequirement {
  id: number;
  resource_type_id: string | null;
  resource_type_text: string;
  capability_id: string | null;
  capability_text: string;
  quantity_required: number;
  quantity_assigned: number;
  quantity_available: number;
  quantity_gap: number;
  unit: string;
  priority: string;
  source_note: string;
  notes: string;
  logistics_request_id: string | null;
  created_at: string;
  updated_at: string;
  assignments: WorkAssignmentResourceAssignment[];
}

export interface WorkAssignmentTaskLink {
  id: number;
  task_id: number;
  link_type: string;
  created_at: string;
  notes: string;
}

// Mirrors work_assignments.py's _hazard_out — the legacy embedded hazard
// shape on each Work Assignment (risk_level/likelihood/severity vocab),
// distinct from the canonical SPE-scored Hazard register above. Hazard
// Dashboard's Consolidated/By Assignment views read these; its Register tab
// reads the canonical Hazard model instead.
export interface WorkAssignmentHazard {
  id: number;
  hazard_type_id: number | null;
  hazard_type_text: string;
  category: string;
  risk_level: string;
  likelihood: string;
  severity: string;
  control_measure: string;
  mitigation_text: string;
  ppe_text: string;
  safety_message: string;
  source: string;
  is_resolved: boolean;
  notes: string;
  created_at: string;
  updated_at: string;
}

// Mirrors routers/safety.py's CAP ORM compatibility surface
// (get_orm_form/update_orm_form/list_orm_hazards/approve_orm_form) — the
// legacy CAPF-160 worksheet view, synthesized from "cap_orm"-sourced rows in
// the same hazards collection the canonical Hazard Register uses (confirmed
// via safety/orm/README.md: the SPE register "replaces the earlier CAP-style
// severity/likelihood ORM form workflow"; these endpoints keep that form
// shape available). No desktop UI exists for this specific form.
export type CapOrmRiskLevel = "L" | "M" | "H" | "EH";
export type CapOrmStatus = "draft" | "pending_mitigation" | "approved";

export interface CapOrmForm {
  id: number;
  incident_id: string;
  op_period: number;
  activity: string;
  prepared_by_id: number | null;
  date_iso: string;
  highest_residual_risk: CapOrmRiskLevel;
  status: CapOrmStatus;
  approval_blocked: boolean;
  created_at: string;
  updated_at: string;
}

export interface CapOrmHazard {
  id: number;
  incident_id: string;
  form_id: number;
  sub_activity: string;
  hazard_outcome: string;
  initial_risk: CapOrmRiskLevel;
  control_text: string;
  residual_risk: CapOrmRiskLevel;
  implement_how: string;
  implement_who: string;
  created_at: string;
  updated_at: string;
}

// Mirrors routers/safety.py's IWI (Illness/Injury "Safety Incident")
// reports — IWICreate's fields exactly. Nested sub-records have no separate
// endpoints; the whole document is read/written as one PUT, so they're
// typed loosely (Record<string, unknown>) rather than modeled field-by-
// field — the UI owns their shape, the server just stores whatever's sent.
export interface IwiSignoffEntry {
  name: string;
  signed_at: string;
}

export interface IwiReport {
  _id: string;
  id: number;
  form_number: number;
  incident_id: string;
  status: "draft" | "submitted" | "reviewed" | "closed";
  op_period: number | null;
  date_of_occurrence: string | null;
  day_of_event: number | null;
  time_of_occurrence: string | null;
  time_reported: string | null;
  reported_by: string | null;
  location_general: string | null;
  location_zone: string | null;
  location_sector: string | null;
  location_specific: string | null;
  incident_types: string[];
  incident_type_other: string | null;
  actual_outcome: string | null;
  actual_severity: string | null;
  activity_impact: string | null;
  activity_suspension_ref: string | null;
  conditions: Record<string, unknown>;
  persons_involved: Record<string, unknown>[];
  injury_details: Record<string, unknown>[];
  equipment: Record<string, unknown>;
  sequence_of_events: Record<string, unknown>[];
  narrative: string | null;
  contributing_factors: Record<string, unknown>;
  immediate_actions: string | null;
  notifications: Record<string, unknown>[];
  corrective_actions: Record<string, unknown>[];
  escalation_decision: string | null;
  escalation_rationale: string | null;
  witnesses: Record<string, unknown>[];
  prepared_by: string | null;
  signoffs: Record<string, IwiSignoffEntry | null>;
  created_at: string;
  updated_at: string;
}

export const IWI_SEVERITIES = ["MINOR", "MODERATE", "SERIOUS", "CRITICAL"] as const;
export const IWI_INCIDENT_TYPES = [
  "Near-Miss",
  "Unsafe Condition",
  "Unsafe Act",
  "Equipment Failure",
  "Medical / Injury",
  "Environmental",
  "Crowd / Public Safety",
] as const;

export interface TaskWorkAssignmentLink {
  id: number;
  assignment_number: string;
  assignment_name: string;
  objective_id: string | null;
  planning_status: string;
  link_id: number;
  link_type: string;
}

export interface WorkAssignment {
  id: number;
  assignment_number: string;
  assignment_name: string;
  objective_id: string | null;
  operational_period_id: number | null;
  branch: string;
  division_group: string;
  location: string;
  location_facility_id: string;
  assignment_kind: string;
  priority: string;
  planning_status: string;
  safety_status: string;
  resource_status: string;
  approval_status: string;
  description: string;
  tactics_summary: string;
  special_instructions: string;
  prepared_by: string | null;
  approved_by: string | null;
  created_at: string;
  updated_at: string;
  is_archived: boolean;
  notes: string;
  resources: WorkAssignmentResourceRequirement[];
  task_links: WorkAssignmentTaskLink[];
  hazards: WorkAssignmentHazard[];
}

export interface SitrepDistribution {
  id: string;
  sitrep_id: string;
  incident_id: string;
  version_name: string;
  audience: string;
  recipient_group: string;
  delivery_method: string;
  approved_by: string | null;
  distributed_by: string;
  distributed_at: string;
  export_file_path: string | null;
  notes: string;
  created_at: string;
}

// Public Information: shared per-incident API, matching the desktop record shape.
export interface PioApproval {
  id: number; reviewer_name: string; reviewer_id: string; action: string; comment: string; timestamp: string;
}
export interface PioMessage {
  id: number; title: string; subtitle: string; type: string; audience: string; priority: string; status: string;
  dateline: string; body: string; next_update_statement: string; boilerplate: string;
  created_by: string; created_at: string; updated_at: string;
  approved_by: string; approved_at: string; published_by: string; published_at: string;
  archived_by: string; archived_at: string; related_operational_period_id: string;
  template_id: number | null; source_media_log_id?: number;
}
export interface PioRecord {
  id: number;
  [key: string]: unknown;
}
export interface PioTimelineEvent {
  id: number; event_time: string; event_text: string; created_by: string;
}

// GET /api/incidents/{id}/resources — checked-in resource_status rows
// (personnel, vehicle, aircraft, equipment share this collection).
export interface ResourceStatusRow {
  entity_type: "personnel" | "vehicle" | "aircraft" | "equipment" | string;
  record_id: number | string;
  resource_name: string;
  resource_type: string;
  status: string;
  assigned_to: string | null;
  assignment_reference: string | null;
  location: string | null;
  notes: string | null;
  eta_utc: string | null;
  checked_in_time: string | null;
  checked_out_time: string | null;
  created_at: string;
  updated_at: string;
  status_log: { status: string; timestamp: string; changed_by: string }[];
  // Present on GET /resource-status/by-entity (a different router than the
  // one above) — needed to PATCH .../resource-status/{id}/status.
  id?: string;
  int_id?: number;
}

// GET /api/incidents/{id}/checkin/teams/checked-state
export interface CheckinTeamRow {
  int_id: number;
  name: string | null;
  status: string | null;
  checked_in: boolean;
  disbanded: boolean;
  member_person_records?: number[];
  vehicles_json?: unknown[];
  equipment_json?: unknown[];
  aircraft_json?: unknown[];
  current_task_id?: number | string | null;
  operational_unit_id?: number | string | null;
}

// GET /api/incidents/{id}/checkin/history/{person_record}
export interface CheckinHistoryItem {
  person_record: number;
  ts: string;
  actor: string;
  event_type: string;
  payload: Record<string, unknown>;
}

// GET /api/incidents/{id}/checkin/roster — personnel roster derived from resource_status.
export interface CheckinRosterRow {
  person_record: number;
  person_id: string;
  name: string;
  rank?: string | null;
  role: string | null;
  team: string;
  phone: string;
  callsign: string;
  status: string;
  checked_in: boolean;
  updated_at: string | null;
}

// GET /api/incidents/{id}/checkin/personnel/search — master personnel lookup.
export interface MasterPersonnelSummary {
  person_record: number;
  person_id: string;
  name: string;
  rank?: string | null;
  primary_role: string | null;
  phone: string | null;
  callsign?: string;
}

export interface MasterVehicle {
  vehicle_record: number;
  vehicle_id: string;
  make: string;
  model: string;
  license_plate: string;
}

export interface MasterAircraft {
  aircraft_record: number;
  aircraft_id: string;
  tail_number: string;
  callsign: string;
  make: string;
  model: string;
}

export interface MasterEquipment {
  equipment_record: number;
  equipment_id: string;
  name: string;
  type: string;
  serial_number: string;
}

// Liaison records retain the API's sequential int_id identifier.
export interface LiaisonRecord {
  int_id: number;
  [key: string]: unknown;
}
export interface LiaisonNarrative {
  ts: string; category: string; author: string; text: string;
}
export interface LiaisonRequest extends LiaisonRecord {
  agency_id: number; code: string; request_type: "Request" | "Offer";
  summary: string; status: string; priority: string; due_date: string;
  objective_ids: string[]; task_ids: number[]; resource_request_ids: string[];
  narrative: LiaisonNarrative[];
}
export interface LiaisonAgencyDetail {
  agency: LiaisonRecord;
  contacts: LiaisonRecord[]; interactions: LiaisonRecord[];
  requests: LiaisonRecord[]; offers: LiaisonRecord[]; feedback: LiaisonRecord[];
  followups: LiaisonRecord[]; restrictions: LiaisonRecord[]; agreements: LiaisonRecord[];
}

export interface LogisticsRecord { [key: string]: unknown; }
export interface RequestItem extends LogisticsRecord {
  id: string; kind: string; description: string; quantity: number; unit: string;
  ref_id?: string | null; special_instructions?: string | null;
}
export interface RequestFulfillment extends LogisticsRecord {
  id: string; status: string; eta_utc?: string | null; note?: string | null;
  supplier_id?: string | null; assigned_team_id?: number | string | null;
  assigned_vehicle_id?: number | string | null; destination_location?: string | null;
  destination_facility_id?: string | null; ts_utc: string;
}
export interface ResourceRequest extends LogisticsRecord {
  id: string; title: string; requesting_section: string; priority: string; status: string;
  needed_by_utc?: string | null; delivery_location?: string | null; delivery_facility_id?: string | null;
  justification?: string | null; comms_requirements?: string | null; links?: string | null;
  created_by_id: string; created_utc: string; last_updated_utc: string; version: number;
}
export interface ResourceRequestDetail extends ResourceRequest {
  items: RequestItem[]; approvals: LogisticsRecord[]; fulfillments: RequestFulfillment[]; audit: LogisticsRecord[];
}
export interface Facility extends LogisticsRecord {
  id: string; name: string; facility_type: string; status: string; address: string;
  latitude: number | null; longitude: number | null; geocoded_address: string; icao_code: string;
  manager_personnel_id: string; manager_name: string; contact_name: string; contact_phone: string;
  notes: string; function_tags: string[]; served_sections: string[]; is_primary: boolean;
  metadata: Record<string, unknown>; created_at: string; updated_at: string;
}
export interface IncidentProfile { id:string; name:string; number:string; type:string; status:string; description:string; start_time:string|null; end_time:string|null; icp_location:string; icp_facility_id:string|null; latitude:number|null; longitude:number|null; is_training:boolean; }
export interface OrgAssignment { id:string; assignment_id:string; position_id:number; person_record:number; person_name:string; assignment_type:string; start_time:string|null; end_time:string|null; }
export interface OrgPosition { id:number; position_id:number; title:string; classification:string; parent_position_id:number|null; sort_order:number; primary:OrgAssignment[]; deputies:OrgAssignment[]; staff_assistants:OrgAssignment[]; }
export interface OrgTemplate { id:number; template_id:number; name:string; description:string|null; payload:Record<string,unknown>[]; }
export interface IapForm { form_id:string; title:string; op_number:number; revision:number; status:string; last_updated:string|null; fields:Record<string,unknown>; attachments:string[]; display_order:number; }
export interface IapPackage { incident_id:string; op_number:number; op_start:string; op_end:string; created_at:string; status:string; notes:string; version_tag:string|null; published_pdf_path:string|null; forms:IapForm[]; }

// GET /api/comms/master-channels — radio channel library (shared across incidents).
export interface MasterChannel {
  id: number | null;
  name: string;
  function: string;
  rx_freq: number;
  tx_freq: number | null;
  rx_tone: string | null;
  tx_tone: string | null;
  system: string | null;
  mode: string;
  notes: string | null;
  line_a: number;
  line_c: number;
  display_name: string;
  band: string;
}

// GET .../channels-plan — an incident's ICS-205 channel assignment row,
// joined with the master channel it points to.
export interface IncidentChannel {
  id: number | null;
  channel_id: string;
  master_id: string;
  channel: string;
  function: string | null;
  band: string | null;
  system: string | null;
  mode: string | null;
  rx_freq: number | null;
  tx_freq: number | null;
  rx_tone: string | null;
  tx_tone: string | null;
  line_a: number;
  line_c: number;
  encryption: string;
  assignment_division: string | null;
  assignment_team: string | null;
  priority: string;
  include_on_205: number;
  remarks: string | null;
  sort_index: number;
  created_at: string;
  updated_at: string;
}

export interface CommunicationsPlan {
  plan_id: string;
  incident_id: string;
  op_period_id: string | null;
  special_instructions: string;
  phone_numbers: Record<string, unknown>[];
  notes: string;
  created_at?: string;
  updated_at?: string;
}

// Approval workflow — matches server/sarapp_db/sarapp_db/api/routers/approvals.py.
// Step/escalation logic lives server-side; this is just the instance shape
// both desktop and web render.
export interface ApprovalStepInstance {
  step_id: string;
  role: string;
  label: string;
  kind: "sequential" | "parallel" | "ack";
  order: number;
  status: "waiting" | "active" | "completed" | "skipped";
  resolved_actor_id: number | null;
  resolved_role: string | null;
  activated_at: string | null;
  completed_at: string | null;
}

export interface ApprovalInstance {
  incident_id: string;
  entity_type: string;
  entity_id: string;
  status: "not_started" | "pending" | "approved" | "rejected";
  steps: ApprovalStepInstance[];
  started_at: string | null;
  completed_at: string | null;
}

// What `start`/`sign` would do on their own, before anyone confirms or
// overrides it — used to show "Submit to <name>?" before committing.
export interface ApprovalPreviewRow {
  step_id: string;
  label: string;
  kind: "sequential" | "parallel" | "ack";
  resolved_actor_id: number | null;
  resolved_actor_name: string | null;
  resolved_role: string | null;
}

export interface ChannelsPlanValidation {
  messages: { level: "conflict" | "warning"; text: string }[];
  conflicts: number;
  warnings: number;
}

export interface CommsContact {
  type: "team" | "personnel";
  id: number | null;
  primary: string;
  secondary: string;
  aliases: string[];
}

// GET/POST .../comms-log — radio/phone traffic log entries.
export interface CommsLogEntry {
  id: number | null;
  comms_id: string;
  ts_utc: string;
  ts_local: string | null;
  direction: string | null;
  priority: string;
  resource_id: number | null;
  resource_label: string;
  frequency: string;
  band: string;
  mode: string;
  from_unit: string;
  to_unit: string;
  message: string;
  action_taken: string;
  follow_up_required: boolean;
  disposition: string;
  operator_user_id: string | null;
  operator_display_name: string | null;
  team_id: number | null;
  task_id: number | null;
  vehicle_id: number | null;
  personnel_id: number | null;
  attachments: string[];
  geotag_lat: number | null;
  geotag_lon: number | null;
  notification_level: string | null;
  is_status_update: boolean;
  created_at: string;
  updated_at: string;
  created_by: string | null;
  updated_by: string | null;
}

export interface FormExportDefinition { form_id: string; label: string; source: string; set: string; }
export interface FormExportRequest { form_id: string; source_id?: string; operational_period_id?: number; prepared_by: string; }

export interface IncidentNotification {
  notification_id: number;
  title: string;
  message: string;
  severity: "informational" | "routine" | "priority" | "emergency";
  category: string;
  source_type: string;
  source_id: string;
  source_label: string | null;
  requires_acknowledgement: boolean;
  read: boolean;
  created_at: string;
}

export interface ChatMessage {
  id: string;
  channel_id: string;
  sender_id: string;
  sender_name: string | null;
  text: string;
  created_at: string;
}

export interface ChatChannelSummary {
  channel_id: string;
  name: string | null;
  type: "group" | "dm";
  participant_ids: string[];
  unread_count: number;
  last_message: ChatMessage | null;
}

// Mirrors gis.py's _feature_out — the SpatialFeaturesRepository row shape.
export interface SpatialFeature {
  id: number;
  incident_id: string;
  feature_type: string;
  feature_subtype: string | null;
  geometry_type: string;
  label: string;
  description: string | null;
  status: string;
  source_module: string;
  source_record_type: string;
  source_record_id: string;
  geometry_wkt: string;
  centroid_lat: number | null;
  centroid_lon: number | null;
  bbox_min_lat: number | null;
  bbox_min_lon: number | null;
  bbox_max_lat: number | null;
  bbox_max_lon: number | null;
  elevation_m: number | null;
  start_time: string | null;
  end_time: string | null;
  is_planning_only: boolean;
  is_visible: boolean;
  is_locked: boolean;
  is_archived: boolean;
  layer_key: string;
  style_key: string | null;
  created_at: string | null;
  updated_at: string | null;
  created_by: string | null;
  updated_by: string | null;
}

// Mirrors routers/medical.py's editable ICS-206 plan API — one Mongo doc per
// (op_period, version), approval-gated (locked once approval_status leaves
// "not_started"). The "served" read endpoints (ics206/aid-stations etc.)
// resolve to whichever version is approved/latest; this is the live
// working-copy shape the builder edits directly.
export interface MedicalPlanAidStation {
  id: number;
  op_period: number;
  version: number;
  facility_id: string;
  name: string;
  type: string;
  level: string;
  contact_frequency: string;
  is_24_7: number;
  location_text: string;
  latitude: number | null;
  longitude: number | null;
  manager_personnel_id: string;
  manager_name: string;
  notes: string;
}

export interface MedicalPlanAmbulance {
  id: number;
  op_period: number;
  source_ref: string | null;
  name: string;
  type: string;
  service_level: number;
  phone: string;
  location: string;
  notes: string;
}

export interface MedicalPlanHospital {
  id: number;
  op_period: number;
  source_ref: string | null;
  name: string;
  address: string;
  phone: string;
  helipad: number;
  burn_center: number;
  level: string;
  adult_trauma_level: number;
  pediatric_trauma_level: number;
  lat: number | null;
  lon: number | null;
  travel_time_min: number | null;
  travel_time_air_min: number | null;
  travel_time_ground_min: number | null;
  notes: string;
}

export interface MedicalPlanAirAmbulance {
  id: number;
  op_period: number;
  name: string;
  phone: string;
  base: string;
  contact: string;
  notes: string;
}

export interface MedicalPlanComms {
  id: number;
  op_period: number;
  channel: string;
  function: string;
  frequency: string;
  mode: string;
  notes: string;
}

export interface MedicalPlanProcedures {
  id: number;
  op_period: number;
  content: string;
}

export interface MedicalPlanSignatures {
  id: number;
  op_period: number;
  prepared_by: string;
  prepared_by_id: string;
  position: string;
  prepared_at: string;
  date: string;
  approved_by: string;
  approved_by_id: string;
  approved_by_position: string;
  approved_at: string;
}

export type MedicalPlanApprovalStatus = "not_started" | "pending" | "approved" | "rejected";

export interface MedicalPlan {
  plan_id: string;
  incident_id: string;
  op_period: number;
  version: number;
  approval_status: MedicalPlanApprovalStatus;
  change_note: string;
  ambulance_services: MedicalPlanAmbulance[];
  hospitals: MedicalPlanHospital[];
  air_ambulance: MedicalPlanAirAmbulance[];
  medical_comms: MedicalPlanComms[];
  procedures: MedicalPlanProcedures;
  signatures: MedicalPlanSignatures;
}

export interface MedicalPlanVersionSummary {
  version: number;
  approval_status: MedicalPlanApprovalStatus;
  change_note: string;
  created_at: string;
  prepared_by: string;
  prepared_at: string;
  approved_by: string;
  approved_at: string;
}

export const MEDICAL_PLAN_TABLES = ["ambulance_services", "hospitals", "air_ambulance", "medical_comms"] as const;
export type MedicalPlanTable = (typeof MEDICAL_PLAN_TABLES)[number];

// Mirrors routers/safety.py's canonical Hazard Register (SPE scoring) — the
// "Safety Risk Manager" collection. score = severity * probability *
// exposure, banded server-side in _spe_band (Slight/Possible/Substantial/
// High/Very High, score floors 1/20/40/60/80).
export interface SpeAssessment {
  severity: number;
  probability: number;
  exposure: number;
  score: number;
  band: string;
  action: string;
}

export interface Hazard {
  id: number;
  incident_id: string;
  hazard_type_id: number | null;
  title: string;
  description: string;
  category: string;
  controls: string[];
  ppe: string[];
  safety_language: string;
  default_spe: SpeAssessment | null;
  spe_residual: SpeAssessment | null;
  location_text: string;
  notes: string;
  op_period_ids: number[];
  task_ids: number[];
  team_ids: number[];
  work_assignment_ids: number[];
  hazard_zone_ids: number[];
  created_by: string | null;
  updated_by: string | null;
  created_at: string;
  updated_at: string;
}

// Mirrors routers/safety.py's ICS208Body — one upserted doc per op_period,
// no auto-generated "briefing blocks" on the backend (that's desktop-only
// assistive UI over the same hazard data); this is just the final saved
// safety message plus its source fields.
export interface Ics208 {
  incident_id?: string;
  op_period: number;
  op_period_from: string | null;
  op_period_to: string | null;
  safety_message: string | null;
  site_safety_plan_required: boolean;
  site_safety_plan_location: string | null;
  weather_summary: string | null;
  prepared_by_name: string | null;
  prepared_by_position: string | null;
  prepared_by_datetime: string | null;
  created_at?: string;
  updated_at?: string;
}

// Mirrors routers/weather.py's WeatherConfigModel — locations, polling
// interval, and the Go/No-Go thresholds desktop's WeatherDetailPanel shows
// as colored threshold tiles. Live forecast/METAR/TAF/HWO are fetched
// directly from NWS client-side on desktop (not proxied by this backend),
// so they aren't modeled here — only what this API actually stores.
export interface WeatherGroundThresholds {
  wind_gust_marginal_mph: number;
  wind_gust_nogo_mph: number;
  visibility_marginal_mi: number;
  visibility_nogo_mi: number;
  ceiling_marginal_ft: number;
  ceiling_nogo_ft: number;
  heat_index_marginal_f: number;
  heat_index_nogo_f: number;
}

export interface WeatherAviationThresholds {
  wind_gust_marginal_kt: number;
  wind_gust_nogo_kt: number;
  visibility_marginal_sm: number;
  visibility_nogo_sm: number;
  ceiling_marginal_ft_agl: number;
  ceiling_nogo_ft_agl: number;
  crosswind_marginal_kt: number;
  crosswind_nogo_kt: number;
}

export interface WeatherThresholds {
  ground: WeatherGroundThresholds;
  aviation: WeatherAviationThresholds;
}

export interface WeatherLocation {
  location_id: string;
  label: string;
  latitude: number | null;
  longitude: number | null;
  icao_codes: string[];
  is_default: boolean;
  source: string;
  source_ref_id: string | null;
  created_at: string | null;
  created_by: string | null;
}

export interface WeatherConfig {
  incident_id: string;
  polling_minutes: number;
  locations: WeatherLocation[];
  thresholds: WeatherThresholds;
  updated_at: string | null;
  updated_by: string | null;
}

// Generic incident attachment storage (GridFS-backed) — matches
// server/sarapp_db/sarapp_db/api/routers/attachments.py's _public_doc
// exactly. owner_type/owner_id is a generic pointer (e.g. owner_type=
// "intel_item", owner_id=<item id>), not Intel-specific, so this lives
// alongside the other cross-module types rather than under the Intel
// block below.
export interface Attachment {
  id: number;
  attachment_id: string;
  incident_id: string;
  owner_type: string;
  owner_id: string;
  category: string;
  filename: string;
  mime_type: string;
  size_bytes: number;
  checksum_sha256: string;
  gridfs_file_id: string;
  uploaded_by: string | null;
  uploaded_at: string;
  description: string | null;
  deleted: boolean;
}

// Intel module — matches server/sarapp_db/sarapp_db/api/routers/intel.py's
// _map_subject/_map_lead/_map_item/_map_observation/_map_assessment exactly
// (field-for-field), not the desktop dataclasses in
// apps/desktop/sarapp_desktop/modules/intel/models/ — those two shapes
// mostly line up but the API response is the actual contract here.
export interface IntelSubject {
  id: string;
  incident_id: string;
  subject_type: string;
  status: string;
  name: string;
  sex: string | null;
  dob: string | null;
  age: number | null;
  race: string | null;
  height: string | null;
  weight: string | null;
  hair_color: string | null;
  eye_color: string | null;
  distinguishing_features: string | null;
  photo_path: string | null;
  lkp_time: string | null;
  lkp_place: string | null;
  pls_time: string | null;
  pls_place: string | null;
  phone: string | null;
  email: string | null;
  address: string | null;
  organization: string | null;
  relationship_to_incident: string | null;
  medical_conditions: string | null;
  medications: string | null;
  mobility_limitations: string | null;
  outdoor_experience: string | null;
  behavioral_notes: string | null;
  communication_needs: string | null;
  sensory_considerations: string | null;
  routine_habits: string | null;
  wandering_history: string | null;
  favorite_places: string | null;
  triggers_or_stressors: string | null;
  recent_changes: string | null;
  equipment_description: string | null;
  clothing_description: string | null;
  vehicle_description: string | null;
  treatment_given: string | null;
  transport_required: string | null;
  transport_method: string | null;
  transport_destination: string | null;
  disposition: string | null;
  plate: string | null;
  plate_state: string | null;
  make: string | null;
  model: string | null;
  year: number | null;
  color: string | null;
  vin: string | null;
  owner_or_operator: string | null;
  tail_number: string | null;
  aircraft_type: string | null;
  make_model: string | null;
  color_markings: string | null;
  pilot_or_operator: string | null;
  route_or_last_contact: string | null;
  departure_point: string | null;
  destination: string | null;
  occupants: string | null;
  fuel_endurance: string | null;
  elt_survival_gear: string | null;
  remarks: string | null;
  description: string | null;
  linked_item_ids: string[];
  linked_task_ids: string[];
  notes: string | null;
  created_by: string;
  created_at: string;
  updated_at: string;
  deleted: boolean;
}

export interface IntelLead {
  id: string;
  incident_id: string;
  lead_number: number | null;
  title: string;
  summary: string;
  source_type: string;
  reported_by: string;
  contact_info: string | null;
  location_text: string | null;
  priority: string;
  status: string;
  assigned_to: string | null;
  assigned_team_id: number | null;
  notes: string | null;
  converted_to_type: string | null;
  converted_to_id: string | null;
  created_by: string;
  created_at: string;
  updated_at: string;
  deleted: boolean;
  source_category: string | null;
  source_display: string | null;
  source_ref_type: string | null;
  source_ref_id: string | null;
  source_subject_id: string | null;
  source_team_id: number | null;
  source_team_name: string | null;
  source_staff_id: string | null;
  source_agency: string | null;
  source_role: string | null;
  source_contact_name: string | null;
  source_phone: string | null;
  source_email: string | null;
  source_address: string | null;
  source_contact_method: string | null;
  source_notes: string | null;
  source_reliability: string | null;
  information_confidence: string | null;
}

export interface IntelObservation {
  obs_id: string;
  observed_at: string;
  observer: string;
  source_team: string | null;
  source_team_id: number | null;
  status: string;
  severity: string;
  confidence: string;
  summary: string;
  detailed_notes: string | null;
  location_text: string | null;
  attachments: string[];
}

export interface IntelItem {
  id: string;
  incident_id: string;
  item_type: string;
  title: string;
  status: string;
  priority: string;
  confidence: string;
  trend: string;
  location_text: string | null;
  linked_subject_ids: string[];
  linked_task_ids: string[];
  linked_team_ids: number[];
  created_by: string;
  created_at: string;
  updated_at: string;
  notes: string | null;
  urgent_response_needed: boolean;
  deleted: boolean;
  observations: IntelObservation[];
  source_lead_id: string | null;
}

export interface IntelAssessment {
  id: string;
  incident_id: string;
  assessment_number: number | null;
  title: string;
  summary: string;
  findings: string;
  recommendations: string | null;
  analyst: string;
  status: string;
  linked_subject_ids: string[];
  linked_item_ids: string[];
  linked_task_ids: string[];
  notes: string | null;
  created_by: string;
  created_at: string;
  updated_at: string;
  deleted: boolean;
}

export interface IntelLogEntry {
  id: string;
  incident_id: string;
  entity_type: string;
  entity_id: string;
  event_type: string;
  summary: string;
  actor: string;
  timestamp: string;
}

export interface IntelDashboardActivity {
  entity_type: string;
  entity_id: string;
  event_type: string;
  summary: string;
  actor: string;
  timestamp: string;
}

export interface IntelDashboardCriticalItem {
  number: string;
  title: string;
  item_type: string;
  priority: string;
  trend: string;
  updated_at: string;
}

export interface IntelDashboardLead {
  title: string;
  priority: string;
  status: string;
  assigned_to: string | null;
  source_type: string;
  updated_at: string;
}

export interface IntelDashboard {
  active_subjects: number;
  open_leads: number;
  total_items: number;
  critical_items: number;
  worsening_items: number;
  improving_items: number;
  open_assessments: number;
  recent_activity: IntelDashboardActivity[];
  critical_item_list: IntelDashboardCriticalItem[];
  open_lead_list: IntelDashboardLead[];
}
