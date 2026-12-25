"""FastAPI router for the Operations module (tasks, teams, debriefs)."""
from __future__ import annotations

import json
import re
import uuid
from datetime import datetime, timezone
from typing import Any, Optional

from fastapi import APIRouter, HTTPException

from sarapp_db.mongo.client import get_db
from sarapp_db.mongo.collection_names import IncidentCollections, MasterCollections
from sarapp_db.mongo.database_manager import get_master_db
from sarapp_db.mongo.repository import BaseRepository
from sarapp_db.services.resource_status_sync import clear_personnel_assignment, set_personnel_assignment

router = APIRouter()


class TasksRepository(BaseRepository):
    collection_name = IncidentCollections.OPERATIONS_TASKS


class TeamsRepository(BaseRepository):
    collection_name = IncidentCollections.TEAMS


class DebriefsRepository(BaseRepository):
    # Uses its own `archived` flag for soft-delete-like behavior; `delete_debrief`
    # below is a genuine hard delete, matching prior behavior.
    collection_name = IncidentCollections.OPERATIONS_TASK_DEBRIEFS
    soft_deletes = False


def _tasks_repo(incident_id: str) -> TasksRepository:
    return TasksRepository(get_db(f"sarapp_incident_{incident_id}"))


def _teams_repo(incident_id: str) -> TeamsRepository:
    return TeamsRepository(get_db(f"sarapp_incident_{incident_id}"))


def _debriefs_repo(incident_id: str) -> DebriefsRepository:
    return DebriefsRepository(get_db(f"sarapp_incident_{incident_id}"))


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _new_id() -> str:
    return uuid.uuid4().hex


def _audit_entry(field_changed: str, old_value: Any, new_value: Any, changed_by: str = "") -> dict:
    return {
        "ts_utc": _now(),
        "field_changed": field_changed,
        "old_value": "" if old_value is None else str(old_value),
        "new_value": "" if new_value is None else str(new_value),
        "changed_by_display": changed_by or "",
    }


def _push_task_audit(tasks_repo: "TasksRepository", task_doc_id: str, entries: list[dict]) -> None:
    """Append Task Log entries for the Log tab's audit trail (doc['audit'])."""
    if entries:
        tasks_repo.apply_update(task_doc_id, {"$push": {"audit": {"$each": entries}}})


# Read-only raw collection access — no broadcast needed for reads, so these
# keep talking to the collection directly rather than through a repository.
def _tasks(incident_id: str):
    return get_db(f"sarapp_incident_{incident_id}")[IncidentCollections.OPERATIONS_TASKS]


def _teams(incident_id: str):
    return get_db(f"sarapp_incident_{incident_id}")[IncidentCollections.TEAMS]


def _debriefs(incident_id: str):
    return get_db(f"sarapp_incident_{incident_id}")[IncidentCollections.OPERATIONS_TASK_DEBRIEFS]


def _personnel(incident_id: str):
    return get_db(f"sarapp_incident_{incident_id}")["incident_personnel"]


def _find_by_int_id(repo: BaseRepository, int_id: int) -> Optional[dict]:
    return repo.find_one({"int_id": int_id})


def _find_air_ops_branch_position_id(incident_id: str) -> Optional[int]:
    """Return the active Air Operations Branch position_id for chain-of-command
    auto-assignment of aircraft (team_type == "AIR") teams, or None if the
    incident has no Air Operations Branch yet."""
    col = get_db(f"sarapp_incident_{incident_id}")[IncidentCollections.INCIDENT_ORG]
    doc = col.find_one({
        "classification": "branch",
        "title": {"$regex": "air operations", "$options": "i"},
    })
    return doc.get("position_id") if doc else None


def _find_incident_person(incident_id: str, person_record) -> Optional[dict]:
    """Look up an incident-scoped personnel copy by person_record."""
    col = _personnel(incident_id)
    try:
        return col.find_one({"person_record": int(person_record)})
    except (TypeError, ValueError):
        return None


_RANK_CODE_NAME_PATTERN = re.compile(r"^(?P<code>\S+)\s+-\s+.+$")


def _shorten_rank(rank: str) -> str:
    """Collapse a legacy "<code> - <name>" rank value down to the code.

    Some personnel records still carry the old combined form from before
    the rank catalog's short display was enforced everywhere; never render
    the long form even if a record hasn't been migrated yet.
    """
    match = _RANK_CODE_NAME_PATTERN.match(rank)
    return match.group("code") if match else rank


def _format_name_with_rank(name: str | None, rank: str | None) -> str:
    """Return ``name`` prefixed with ``rank`` for display, e.g. "Capt Jane Smith"."""
    clean_name = (name or "").strip()
    clean_rank = _shorten_rank((rank or "").strip())
    if not clean_rank:
        return clean_name
    if not clean_name:
        return clean_rank
    if clean_name.lower().startswith(clean_rank.lower() + " "):
        return clean_name
    return f"{clean_rank} {clean_name}"


def _resolve_leader(incident_id: str, team_doc: dict) -> tuple[str, str]:
    """Return (leader_name, leader_phone) resolved from personnel if needed."""
    leader_name = team_doc.get("leader_name") or ""
    leader_phone = team_doc.get("leader_phone") or team_doc.get("phone") or ""
    pid = team_doc.get("leader_person_record") or team_doc.get("leader_personnel_id")
    if pid and (not leader_name or not leader_phone):
        p = _find_incident_person(incident_id, pid)
        if p:
            if not leader_name:
                base_name = p.get("name") or (
                    ((p.get("first_name") or "") + " " + (p.get("last_name") or "")).strip()
                )
                leader_name = _format_name_with_rank(base_name, p.get("rank"))
            if not leader_phone:
                leader_phone = p.get("phone") or ""
    return leader_name, leader_phone


def _strip(doc: dict) -> dict:
    doc.pop("_id", None)
    return doc


def _ensure_int_ids(col) -> int:
    # Backfill bookkeeping only (assigns int_id to legacy docs that predate
    # it) — not a user-facing write, so it doesn't go through a repository
    # or broadcast.
    max_doc = col.find_one({"int_id": {"$exists": True}}, sort=[("int_id", -1)])
    counter = max_doc["int_id"] if max_doc else 0
    for doc in col.find({"int_id": {"$exists": False}}):
        counter += 1
        col.update_one({"_id": doc["_id"]}, {"$set": {"int_id": counter}})
    return counter


def _next_int_id(col) -> int:
    _ensure_int_ids(col)
    max_doc = col.find_one({"int_id": {"$exists": True}}, sort=[("int_id", -1)])
    return (max_doc["int_id"] if max_doc else 0) + 1


PRIORITY_MAP = {1: "Low", 2: "Medium", 3: "High", 4: "Critical"}
PRIORITY_INT_MAP = {"low": 1, "medium": 2, "high": 3, "critical": 4}
STATUS_TO_DB = {
    "created": "Draft", "draft": "Draft", "planned": "Planned",
    "assigned": "Assigned", "in progress": "In Progress",
    "complete": "Completed", "completed": "Completed", "cancelled": "Cancelled",
}
STATUS_LABEL = {
    "completed": "complete", "complete": "complete", "draft": "created", "created": "created",
    "planned": "planned", "assigned": "assigned", "in progress": "in progress", "cancelled": "cancelled",
}

TS_STATUS_COLS = {
    "assigned": "time_assigned", "briefed": "time_briefed",
    "enroute": "time_enroute", "arrival": "time_arrived", "on scene": "time_arrived",
    "find": "time_discovery", "discovery": "time_discovery",
    "complete": "time_complete", "returning": "time_cleared", "rtb": "time_cleared",
}

# Canonical status_key -> display text for the persisted `status` field.
# Every value here has a matching lowercase key in TEAM_STATUS
# (styles/profiles/dark.py|light.py) so the desktop status board's row
# coloring (which looks status up by `status.lower()`) matches. Any
# status_key not listed here already round-trips correctly through
# `status_key.title()` (e.g. "find" -> "Find", "break" -> "Break"), so this
# only needs to cover the aliases that don't: "on scene"/rtb are display
# overrides that predate this dict, "avail"/"free"/"unassigned" are the
# clearing-branch aliases for "available", "discovery" is TS_STATUS_COLS'
# alias for "find", and "oos"/"out of service" previously fell through to
# `.title()` -> "Oos", which matched neither the mobile button's "Out of
# Service" label nor any TEAM_STATUS color key.
TEAM_STATUS_DISPLAY: dict[str, str] = {
    "enroute": "En Route", "arrival": "On Scene", "on scene": "On Scene", "rtb": "Returning",
    "avail": "Available", "free": "Available", "unassigned": "Available",
    "discovery": "Find",
    "oos": "Out of Service", "out of service": "Out of Service",
}

# Reverse of TS_STATUS_COLS, most-advanced stage first: the task_team's
# current status display text, inferred from the latest timestamp column
# that's actually set. Used as the "old" value in a status-change audit
# entry — a task_team always has at least time_assigned set (stamped at
# creation, see add_task_team), so this only falls through to "Assigned"
# defensively.
_TT_STATUS_COL_ORDER: list[tuple[str, str]] = [
    ("time_cleared", "returning"),
    ("time_complete", "complete"),
    ("time_discovery", "find"),
    ("time_arrived", "arrival"),
    ("time_enroute", "enroute"),
    ("time_briefed", "briefed"),
    ("time_assigned", "assigned"),
]


def _team_status_from_tt(tt: dict) -> str:
    for col, status_key in _TT_STATUS_COL_ORDER:
        if tt.get(col):
            return TEAM_STATUS_DISPLAY.get(status_key, status_key.title())
    return "Assigned"


def _normalize_incident_person(doc: dict) -> dict:
    return {
        "person_record": doc.get("person_record"),
        "name": doc.get("name") or "",
        "rank": doc.get("rank"),
        "callsign": doc.get("callsign"),
        "role": doc.get("role"),
        "primary_role": doc.get("role"),
        "phone": doc.get("phone"),
        "email": doc.get("email"),
        "organization": doc.get("organization"),
        "person_id": doc.get("person_id") or doc.get("badge_number") or "",
        "is_medic": bool(doc.get("is_medic", False)),
    }


# ---------------------------------------------------------------------------
# Incident-scoped personnel (check-in copies of master roster records,
# keyed by the master record's int_id — see _find_incident_person)
# ---------------------------------------------------------------------------
# Personnel module is not yet migrated onto BaseRepository (see CLAUDE.md);
# left as raw collection writes, unchanged, deliberately out of this pass's
# scope.

@router.get("/incidents/{incident_id}/operations/personnel/{person_record}")
def get_incident_person(incident_id: str, person_record: int) -> dict:
    doc = _find_incident_person(incident_id, person_record)
    if not doc:
        raise HTTPException(404, f"Person {person_record} not found in incident {incident_id}")
    return _normalize_incident_person(doc)


@router.patch("/incidents/{incident_id}/operations/personnel/{person_record}")
def update_incident_person(incident_id: str, person_record: int, body: dict[str, Any]) -> dict:
    col = _personnel(incident_id)
    doc = _find_incident_person(incident_id, person_record)
    if not doc:
        raise HTTPException(404, f"Person {person_record} not found in incident {incident_id}")
    updates = {k: v for k, v in body.items() if k in ("is_medic", "rank")}
    if updates:
        col.update_one({"_id": doc["_id"]}, {"$set": updates})
        doc.update(updates)
    return _normalize_incident_person(doc)


@router.post("/incidents/{incident_id}/operations/personnel/sync-from-master")
def sync_incident_personnel_from_master(incident_id: str) -> dict:
    """Refresh every incident-scoped personnel copy from its master record.

    Called when an incident is loaded, so copies that missed a push-down
    sync (because a different incident was active at edit time) catch up.
    """
    from sarapp_db.mongo.database_manager import get_master_db
    from sarapp_db.mongo.collection_names import MasterCollections

    incident_col = _personnel(incident_id)
    master_col = get_master_db()[MasterCollections.PERSONNEL]
    updated = 0
    for copy_doc in incident_col.find({"person_record": {"$exists": True}}):
        master_doc = master_col.find_one({"person_record": copy_doc["person_record"]})
        if not master_doc:
            continue
        sync_fields = {
            "name": master_doc.get("name"),
            "rank": master_doc.get("rank"),
            "callsign": master_doc.get("callsign"),
            "role": master_doc.get("primary_role") or master_doc.get("role"),
            "phone": master_doc.get("phone"),
            "email": master_doc.get("email"),
            "organization": master_doc.get("organization"),
            "person_id": master_doc.get("person_id") or "",
            "is_medic": bool(master_doc.get("is_medic", False)),
        }
        incident_col.update_one({"_id": copy_doc["_id"]}, {"$set": sync_fields})
        updated += 1
    return {"updated": updated}


# ---------------------------------------------------------------------------
# Tasks
# ---------------------------------------------------------------------------

@router.get("/incidents/{incident_id}/operations/tasks")
def list_tasks(incident_id: str) -> list[dict]:
    col = _tasks(incident_id)
    _ensure_int_ids(col)
    return [_strip(d) for d in col.find(sort=[("int_id", 1)])]


@router.post("/incidents/{incident_id}/operations/tasks", status_code=201)
def create_task(incident_id: str, body: dict[str, Any]) -> dict:
    repo = _tasks_repo(incident_id)
    int_id = _next_int_id(repo._col)
    # Auto-generate task_id if not supplied
    task_id_str = body.get("task_id")
    if not task_id_str:
        task_id_str = f"T-{int_id:03d}"
    doc = {
        "int_id": int_id,
        "task_id": task_id_str,
        "title": body.get("title", "<New Task>"),
        "category": body.get("category"),
        "task_type": body.get("task_type"),
        "priority": body.get("priority", "Medium"),
        "status": body.get("status", "Draft"),
        "location": body.get("location"),
        "location_kind": body.get("location_kind", "free_text"),
        "location_facility_id": body.get("location_facility_id"),
        "location_geocoded_address": body.get("location_geocoded_address"),
        "location_latitude": body.get("location_latitude"),
        "location_longitude": body.get("location_longitude"),
        "location_feature_id": body.get("location_feature_id"),
        "assignment": body.get("assignment"),
        "created_by": body.get("created_by", ""),
        "created_at": _now(),
        "due_time": body.get("due_time"),
        "task_teams": [],
        "active_team_ids": [],
        "personnel": [],
        "vehicles": [],
        "aircraft": [],
        "comms": [],
        "task_assignment": {},
    }
    origin_module = body.get("origin_module")
    origin_id = body.get("origin_id")
    if origin_module and origin_id:
        # Only stamped when a caller actually supplies both halves of the
        # origin reference (e.g. promoting a Planned Events Quick
        # Assignment) -- `origin_ref` backs the sparse unique index that
        # makes promotion exactly-once (see indexes.py), which requires the
        # field to be entirely absent on ordinary tasks rather than present
        # with a null value.
        doc["origin_module"] = origin_module
        doc["origin_id"] = origin_id
        doc["origin_ref"] = f"{origin_module}:{origin_id}"
    doc = repo.insert_one(doc)
    return _strip(doc)


@router.get("/incidents/{incident_id}/operations/tasks/{task_id}")
def get_task(incident_id: str, task_id: int) -> dict:
    col = _tasks(incident_id)
    doc = col.find_one({"int_id": task_id})
    if not doc:
        raise HTTPException(404, f"Task {task_id} not found")
    return _strip(doc)


_AUDIT_FIELD_LABELS = {
    "task_id": "Task ID", "title": "Title", "category": "Category", "task_type": "Type",
    "priority": "Priority", "status": "Status", "location": "Location", "location_facility_id": "Location Facility",
    "location_kind": "Location Type", "location_geocoded_address": "Geocoded Address",
    "location_latitude": "Location Latitude", "location_longitude": "Location Longitude",
    "location_feature_id": "Location GIS Object", "assignment": "Assignment",
}


@router.patch("/incidents/{incident_id}/operations/tasks/{task_id}")
def update_task(incident_id: str, task_id: int, body: dict[str, Any]) -> dict:
    repo = _tasks_repo(incident_id)
    doc = _find_by_int_id(repo, task_id)
    if not doc:
        raise HTTPException(404, f"Task {task_id} not found")
    body = dict(body)
    body.pop("int_id", None)
    body.pop("team_leader", None)
    body.pop("team_phone", None)
    changed_by = str(body.pop("changed_by", "") or "")
    entries = [
        _audit_entry(label, doc.get(field), new_val, changed_by)
        for field, label in _AUDIT_FIELD_LABELS.items()
        if field in body and (new_val := body[field]) != doc.get(field)
    ]
    update: dict[str, Any] = {"$set": body}
    if entries:
        update["$push"] = {"audit": {"$each": entries}}
    repo.apply_update(doc["_id"], update)
    return _strip(repo.find_by_id(doc["_id"]))


@router.get("/incidents/{incident_id}/operations/task-rows")
def fetch_task_rows(incident_id: str) -> list[dict]:
    """Summary rows for the Task Status board.

    Mirrors the fields modules/statusboards/team_task_desk.py's local join
    computes for desktop's panel (minus linked_strategy_summary, which
    needs a Planning-module round-trip this endpoint doesn't make) so
    other callers — the web client, projection_dashboard — see the same
    shape desktop effectively has, not just the original handful of
    columns. Dates are returned raw (not pre-formatted); each client
    formats for its own display.
    """
    col = _tasks(incident_id)
    _ensure_int_ids(col)
    teams_col = _teams(incident_id)
    _ensure_int_ids(teams_col)
    rows = []
    for doc in col.find(sort=[("int_id", 1)]):
        task_int_id = doc["int_id"]
        task_str_id = doc.get("task_id") or str(task_int_id)
        task_team_records = list(doc.get("task_teams") or doc.get("assigned_teams") or [])
        assigned = []
        primary_team = ""
        team_count = 0
        teams_iter = teams_col.find({"current_task_id": {"$in": [task_int_id, task_str_id]}})
        for team in teams_iter:
            sortie_id = None
            is_primary = False
            for tt in reversed(task_team_records):
                if tt.get("team_id") in (team.get("int_id"), team.get("team_id")):
                    sortie_id = tt.get("sortie_id")
                    is_primary = bool(tt.get("is_primary"))
                    break
            assigned.append(team.get("name") or team.get("callsign") or sortie_id or f"Team {team.get('int_id')}")
            team_count += 1
            if is_primary and not primary_team:
                primary_team = team.get("name") or team.get("callsign") or f"Team {team.get('int_id')}"
        priority = doc.get("priority", "")
        try:
            priority = PRIORITY_MAP.get(int(priority), str(priority))
        except (ValueError, TypeError):
            pass
        created_at = doc.get("created_at")
        updated_at = doc.get("updated_at")
        rows.append({
            "id": task_int_id,
            "number": doc.get("task_id") or f"T-{task_int_id}",
            "name": doc.get("title") or "",
            "assigned_teams": assigned,
            "status": STATUS_LABEL.get(str(doc.get("status") or "").lower(), str(doc.get("status") or "").lower()),
            "priority": priority,
            "location": doc.get("location") or "",
            "category": doc.get("category") or "",
            "task_type": doc.get("task_type") or "",
            "due_datetime": doc.get("due_time"),
            "created_at": created_at,
            "updated_at": updated_at,
            "created_by": doc.get("created_by") or "",
            "operational_period": doc.get("operational_period") or doc.get("operational_period_id") or "",
            "primary_team": primary_team,
            "team_count": team_count,
            # Matches team_task_desk.py's own field exactly, including its
            # name: this counts task_team assignment records, not distinct
            # sorties — that's what desktop actually shows today.
            "sortie_count": len(task_team_records),
            "last_activity_at": updated_at or created_at,
        })
    return rows


@router.get("/incidents/{incident_id}/operations/tasks-for-assignment")
def list_tasks_for_assignment(incident_id: str) -> list[dict]:
    col = _tasks(incident_id)
    rows = []
    for doc in col.find(sort=[("int_id", 1)]):
        priority = doc.get("priority", "")
        if isinstance(priority, int):
            priority = PRIORITY_MAP.get(priority, str(priority))
        rows.append({
            "id": doc["int_id"],
            "task_id": doc.get("task_id"),
            "title": doc.get("title"),
            "status": STATUS_LABEL.get(str(doc.get("status") or "").lower(), ""),
            "priority": priority,
            "location": doc.get("location") or "",
        })
    return rows


# ---------------------------------------------------------------------------
# Task status
# ---------------------------------------------------------------------------

@router.patch("/incidents/{incident_id}/operations/tasks/{task_id}/status")
def set_task_status(incident_id: str, task_id: int, body: dict[str, Any]) -> dict:
    status_key = str(body.get("status_key", "")).lower()
    to_db = {
        "created": "Draft", "planned": "Planned", "assigned": "Assigned",
        "in progress": "In Progress", "complete": "Completed", "cancelled": "Cancelled",
    }.get(status_key, body.get("status_key", ""))
    repo = _tasks_repo(incident_id)
    doc = _find_by_int_id(repo, task_id)
    if not doc:
        raise HTTPException(404, f"Task {task_id} not found")
    repo.update_one(doc["_id"], {"status": to_db})
    return _strip(repo.find_by_id(doc["_id"]))


# ---------------------------------------------------------------------------
# Teams
# ---------------------------------------------------------------------------

@router.get("/incidents/{incident_id}/operations/teams")
def list_teams(incident_id: str) -> list[dict]:
    col = _teams(incident_id)
    _ensure_int_ids(col)
    return [_strip(d) for d in col.find(sort=[("int_id", 1)])]


@router.post("/incidents/{incident_id}/operations/teams", status_code=201)
def create_team(incident_id: str, body: dict[str, Any]) -> dict:
    if "members_json" in body:
        raise HTTPException(422, "Use member_person_records for team personnel")
    repo = _teams_repo(incident_id)
    int_id = _next_int_id(repo._col)
    operational_unit_id = body.get("operational_unit_id")
    if operational_unit_id is None and str(body.get("team_type") or "").strip().upper() == "AIR":
        # Aircraft teams auto-slot under the Air Operations Branch for chain
        # of command - unless the caller already picked a unit explicitly.
        operational_unit_id = _find_air_ops_branch_position_id(incident_id)
    doc = {
        "int_id": int_id,
        "name": body.get("name"),
        "callsign": body.get("callsign"),
        "team_leader": body.get("team_leader"),
        "leader_phone": body.get("leader_phone"),
        "phone": body.get("phone"),
        "team_type": body.get("team_type"),
        "role": body.get("role"),
        "priority": body.get("priority"),
        "notes": body.get("notes"),
        "status": body.get("status", "Available"),
        "ci_status": body.get("ci_status", "Available"),
        "status_updated": None,
        "current_task_id": body.get("current_task_id"),
        "location": body.get("location"),
        "operational_unit_id": operational_unit_id,
        "needs_attention": bool(body.get("needs_attention", False)),
        "emergency_flag": False,
        "last_checkin_at": None,
        "checkin_reference_at": None,
        "last_comm_ping": None,
        "member_person_records": [
            int(value) for value in (body.get("member_person_records") or [])
        ],
        "vehicles_json": body.get("vehicles_json", "[]"),
        "equipment_json": body.get("equipment_json", "[]"),
        "aircraft_json": body.get("aircraft_json", "[]"),
        "resource_type_id": body.get("resource_type_id"),
        "readiness_status": body.get("readiness_status"),
    }
    doc = repo.insert_one(doc)
    if doc["member_person_records"]:
        team_name = doc.get("name") or doc.get("callsign") or f"Team {int_id}"
        for person_record in doc["member_person_records"]:
            set_personnel_assignment(
                incident_id, person_record, assigned_to=team_name, assignment_reference=int_id
            )
    return _strip(doc)


@router.get("/incidents/{incident_id}/operations/teams/{team_id}")
def get_team(incident_id: str, team_id: int) -> dict:
    col = _teams(incident_id)
    doc = col.find_one({"int_id": team_id})
    if not doc:
        raise HTTPException(404, f"Team {team_id} not found")
    doc = _strip(doc)
    leader_name, leader_phone = _resolve_leader(incident_id, doc)
    doc["leader_name"] = leader_name
    doc["leader_phone"] = leader_phone
    return doc


@router.patch("/incidents/{incident_id}/operations/teams/{team_id}")
def update_team(incident_id: str, team_id: int, body: dict[str, Any]) -> dict:
    repo = _teams_repo(incident_id)
    doc = _find_by_int_id(repo, team_id)
    if not doc:
        raise HTTPException(404, f"Team {team_id} not found")
    body.pop("int_id", None)
    if "members_json" in body:
        raise HTTPException(422, "Use member_person_records for team personnel")
    previous_members: set[int] = set()
    new_members: set[int] | None = None
    if "member_person_records" in body:
        new_members = {int(value) for value in (body.get("member_person_records") or [])}
        body["member_person_records"] = sorted(new_members)
        previous_members = set(_parse_id_list(doc.get("member_person_records")))
    if "team_type" in body and "operational_unit_id" not in body:
        # If this edit is changing the team to an aircraft type and isn't
        # also explicitly picking a unit, auto-slot under the Air
        # Operations Branch for chain of command (see create_team above).
        if str(body.get("team_type") or "").strip().upper() == "AIR":
            air_ops_id = _find_air_ops_branch_position_id(incident_id)
            if air_ops_id is not None:
                body["operational_unit_id"] = air_ops_id
    name_changed = "name" in body or "callsign" in body
    repo.update_one(doc["_id"], body)
    updated = _strip(repo.find_by_id(doc["_id"]))
    team_name = updated.get("name") or updated.get("callsign") or f"Team {team_id}"

    if new_members is not None:
        for person_record in new_members - previous_members:
            set_personnel_assignment(
                incident_id, person_record, assigned_to=team_name, assignment_reference=team_id
            )
        for person_record in previous_members - new_members:
            clear_personnel_assignment(incident_id, person_record, clear_team=True)

    # A rename/callsign change alone doesn't touch member_person_records, so
    # the diff above wouldn't re-stamp anyone already on the team — do that
    # here or every current member's cached `assigned_to` label goes stale
    # (see resource_status_sync.py: `assignment_reference` is the stable id
    # clients should match on, but `assigned_to` is still shown as text).
    if name_changed:
        still_members = (
            new_members
            if new_members is not None
            else set(_parse_id_list(updated.get("member_person_records")))
        )
        for person_record in still_members:
            set_personnel_assignment(
                incident_id,
                person_record,
                assigned_to=team_name,
                assignment_reference=team_id,
                bump_to_assigned=False,
            )

    return updated


@router.delete("/incidents/{incident_id}/operations/teams/{team_id}")
def delete_team(incident_id: str, team_id: int) -> dict:
    teams_repo = _teams_repo(incident_id)
    tasks_repo = _tasks_repo(incident_id)
    doc = _find_by_int_id(teams_repo, team_id)
    if doc:
        teams_repo.soft_delete(doc["_id"])
    for task in tasks_repo.find_many({"task_teams": {"$elemMatch": {"team_id": team_id}}}):
        tasks_repo.apply_update(
            task["_id"],
            {"$pull": {"task_teams": {"team_id": team_id}, "active_team_ids": team_id}},
        )
    return {"ok": True}


@router.get("/incidents/{incident_id}/operations/teams/search")
def find_teams_by_label(incident_id: str, label: str = "") -> list[dict]:
    col = _teams(incident_id)
    if not label:
        return []
    import re
    pattern = re.compile(f"^{re.escape(label.strip())}$", re.IGNORECASE)
    return [_strip(d) for d in col.find({"$or": [{"name": pattern}, {"callsign": pattern}]})]


@router.patch("/incidents/{incident_id}/operations/teams/{team_id}/status")
def set_team_status(incident_id: str, team_id: int, body: dict[str, Any]) -> dict:
    """Update team status and optionally stamp a task_teams timestamp."""
    teams_repo = _teams_repo(incident_id)
    tasks_repo = _tasks_repo(incident_id)
    status_key = str(body.get("status_key", "")).lower()
    now = _now()
    display = TEAM_STATUS_DISPLAY.get(status_key, status_key.title())

    team = _find_by_int_id(teams_repo, team_id)
    if not team:
        raise HTTPException(404, f"Team {team_id} not found")

    # Any status change resets the Last Update timer baseline (all clients).
    updates: dict = {
        "status": display,
        "status_updated": now,
        "last_checkin_at": now,
        "checkin_reference_at": now,
    }
    current_task_id = team.get("current_task_id")

    if status_key in {"available", "avail", "free", "unassigned"}:
        # Clear current task assignment
        if current_task_id is not None:
            # Stamp time_cleared on latest task_team for this team/task
            task = _find_by_int_id(tasks_repo, current_task_id)
            if task:
                tt_list = task.get("task_teams") or []
                for i in range(len(tt_list) - 1, -1, -1):
                    if tt_list[i].get("team_id") == team_id:
                        if not tt_list[i].get("time_cleared"):
                            tasks_repo.update_one(task["_id"], {f"task_teams.{i}.time_cleared": now})
                        break
            if task:
                tasks_repo.apply_update(task["_id"], {"$pull": {"active_team_ids": team_id}})
        updates["current_task_id"] = None

    elif status_key in TS_STATUS_COLS and current_task_id is not None:
        col_name = TS_STATUS_COLS[status_key]
        task = _find_by_int_id(tasks_repo, current_task_id)
        if task:
            tt_list = task.get("task_teams") or []
            for i in range(len(tt_list) - 1, -1, -1):
                if tt_list[i].get("team_id") == team_id:
                    if not tt_list[i].get(col_name):
                        entry = _audit_entry(
                            f"Team Status ({tt_list[i].get('team_name') or team_id})",
                            _team_status_from_tt(tt_list[i]),
                            display,
                            str(body.get("changed_by") or ""),
                        )
                        tasks_repo.apply_update(
                            task["_id"],
                            {"$set": {f"task_teams.{i}.{col_name}": now}, "$push": {"audit": entry}},
                        )
                    break

    teams_repo.update_one(team["_id"], updates)
    return _strip(teams_repo.find_by_id(team["_id"]))


@router.patch("/incidents/{incident_id}/operations/teams/{team_id}/checkin")
def touch_team_checkin(incident_id: str, team_id: int, body: dict[str, Any]) -> dict:
    repo = _teams_repo(incident_id)
    doc = _find_by_int_id(repo, team_id)
    if not doc:
        raise HTTPException(404, f"Team {team_id} not found")
    updates = {
        "last_checkin_at": body.get("checkin_time") or _now(),
        "checkin_reference_at": body.get("reference_time") or body.get("checkin_time") or _now(),
    }
    repo.update_one(doc["_id"], updates)
    return _strip(repo.find_by_id(doc["_id"]))


@router.patch("/incidents/{incident_id}/operations/teams/{team_id}/comm-ping")
def reset_team_comm_timer(incident_id: str, team_id: int, body: dict[str, Any]) -> dict:
    repo = _teams_repo(incident_id)
    doc = _find_by_int_id(repo, team_id)
    if not doc:
        raise HTTPException(404, f"Team {team_id} not found")
    ts = body.get("when") or body.get("ts") or _now()
    repo.update_one(doc["_id"], {"last_comm_ping": ts})
    return _strip(repo.find_by_id(doc["_id"]))


# ---------------------------------------------------------------------------
# Team GAR (Green-Amber-Red) risk assessment — template-driven scoring
# ---------------------------------------------------------------------------
# GAR is assessed per team, not per task: a task can carry multiple teams,
# each with its own risk posture. An assessment is normally made once per
# operational period (at team briefing/activation) but can be redone anytime
# conditions change — every save appends a new entry rather than overwriting,
# so "current" is simply the most recent entry and history falls out for free.
#
# The scoring rubric itself is not hardcoded: each incident has a default
# GAR template (an admin-editable master-library document — see
# gar_templates.py) and a specific assessment can override that default,
# since a multi-agency incident may have teams that each score against their
# own org's rubric. The assessment stores a full denormalized snapshot of
# the template's resolved selections/score/band so editing a template later
# never rewrites the meaning of past assessments.


class IncidentProfileRepository(BaseRepository):
    collection_name = IncidentCollections.INCIDENT_PROFILE
    soft_deletes = False


def _profile_repo(incident_id: str) -> IncidentProfileRepository:
    return IncidentProfileRepository(get_db(f"sarapp_incident_{incident_id}"))


def _active_op_period_id(incident_id: str) -> Optional[int]:
    from sarapp_db.api.routers.operational_periods import get_active_period

    period = get_active_period(incident_id)
    return period.get("id") if period else None


def _gar_templates_repo():
    from sarapp_db.api.routers.gar_templates import GarTemplatesRepository

    return GarTemplatesRepository(get_master_db())


def _default_gar_template_id(incident_id: str) -> Optional[int]:
    doc = _profile_repo(incident_id).find_one({"incident_id": incident_id})
    value = doc.get("default_gar_template_id") if doc else None
    return int(value) if value is not None else None


@router.get("/incidents/{incident_id}/operations/gar-default-template")
def get_default_gar_template(incident_id: str) -> dict:
    return {"template_id": _default_gar_template_id(incident_id)}


@router.patch("/incidents/{incident_id}/operations/gar-default-template")
def set_default_gar_template(incident_id: str, body: dict[str, Any]) -> dict:
    repo = _profile_repo(incident_id)
    doc = repo.find_one({"incident_id": incident_id})
    if not doc:
        raise HTTPException(404, f"Incident '{incident_id}' not found")
    template_id = body.get("template_id")
    repo.update_one(doc["_id"], {"default_gar_template_id": template_id})
    return {"template_id": template_id}


def _score_gar(incident_id: str, body: dict[str, Any]) -> dict[str, Any]:
    from sarapp_db.api.routers.gar_templates import score_selections

    template_id = body.get("template_id")
    if template_id is None:
        template_id = _default_gar_template_id(incident_id)
    if template_id is None:
        raise HTTPException(422, "No GAR template specified and the incident has no default template set.")
    template = _gar_templates_repo().find_one({"id": int(template_id)})
    if template is None:
        raise HTTPException(404, f"GAR template {template_id} not found")

    selections = body.get("selections") or []
    if not isinstance(selections, list) or not selections:
        raise HTTPException(422, "At least one GAR row selection is required.")
    try:
        result = score_selections(template, selections)
    except ValueError as exc:
        raise HTTPException(422, str(exc))

    return {
        **result,
        "template_id": int(template_id),
        "template_name": template.get("name") or "",
        "notes": str(body.get("notes") or ""),
        "assessed_by": str(body.get("assessed_by") or ""),
        "assessed_at": _now(),
        "operational_period_id": _active_op_period_id(incident_id),
    }


@router.get("/incidents/{incident_id}/operations/teams/{team_id}/gar")
def get_team_gar(incident_id: str, team_id: int) -> dict:
    col = _teams(incident_id)
    doc = col.find_one({"int_id": team_id})
    if not doc:
        raise HTTPException(404, f"Team {team_id} not found")
    history = list(doc.get("gar_assessments") or [])
    current = history[-1] if history else None
    return {"current": current, "history": history}


@router.post("/incidents/{incident_id}/operations/teams/{team_id}/gar", status_code=201)
def save_team_gar(incident_id: str, team_id: int, body: dict[str, Any]) -> dict:
    repo = _teams_repo(incident_id)
    team = _find_by_int_id(repo, team_id)
    if not team:
        raise HTTPException(404, f"Team {team_id} not found")
    assessment = _score_gar(incident_id, body)
    previous_history = list(team.get("gar_assessments") or [])
    previous_score = previous_history[-1].get("score") if previous_history else None
    audit_entry = _audit_entry("GAR Score", previous_score, assessment["score"], assessment["assessed_by"])
    repo.apply_update(
        team["_id"],
        {"$push": {"gar_assessments": assessment, "audit": {"$each": [audit_entry]}}},
    )
    updated = repo.find_by_id(team["_id"])
    history = list(updated.get("gar_assessments") or [])
    return {"current": history[-1] if history else None, "history": history}


def _parse_json_list_field(value: Any) -> list[str]:
    """Parse a team's vehicles_json/aircraft_json string field into display names.

    Mirrors the shape apps/web's ReferenceListEditor already expects
    (a JSON array of plain strings) rather than inventing a richer schema.
    """
    try:
        parsed = json.loads(value or "[]")
    except (TypeError, ValueError):
        return []
    return [str(v) for v in parsed] if isinstance(parsed, list) else []


@router.get("/incidents/{incident_id}/operations/team-assignment-rows")
def fetch_team_assignment_rows(incident_id: str) -> list[dict]:
    """Summary rows for the Team Status board."""
    teams_col = _teams(incident_id)
    tasks_col = _tasks(incident_id)
    _ensure_int_ids(teams_col)
    _ensure_int_ids(tasks_col)
    # Incident creation time is the earliest possible team baseline timestamp.
    incident_col = get_db(f"sarapp_incident_{incident_id}")["incident_profile"]
    profile = incident_col.find_one({"incident_id": incident_id}) or {}
    incident_created_at = profile.get("created_at") or profile.get("updated_at")
    rows = []
    for team in teams_col.find(sort=[("int_id", 1)]):
        team_int_id = team["int_id"]
        team_str_id = team.get("team_id") or str(team_int_id)
        current_task_ref = team.get("current_task_id")
        assignment = ""
        task_location = ""
        sortie_display = ""
        if current_task_ref is not None:
            task = (tasks_col.find_one({"task_id": current_task_ref})
                    if isinstance(current_task_ref, str)
                    else tasks_col.find_one({"int_id": current_task_ref}))
            if task:
                task_number = task.get("task_id") or ""
                task_title = task.get("title") or ""
                if task_number and task_title:
                    assignment = f"{task_number} - {task_title}"
                else:
                    assignment = task_number or task_title
                task_location = task.get("location") or ""
                for tt in reversed(task.get("task_teams") or task.get("assigned_teams") or []):
                    ref = tt.get("team_id")
                    if ref == team_str_id or ref == team_int_id:
                        sortie_display = tt.get("sortie_id") or ""
                        break
        leader_name, leader_phone = _resolve_leader(incident_id, team)
        status = str(team.get("status") or "available").strip().lower()
        status = {"en route": "enroute", "on scene": "arrival", "rtb": "returning"}.get(status, status)
        location = team.get("location") or task_location or ""
        team_type = str(team.get("team_type") or "").upper()
        is_aircraft = team_type == "AIR"
        display_name = (team.get("callsign") if is_aircraft else None) or team.get("name") or f"Team {team_int_id}"
        vehicle_names = _parse_json_list_field(team.get("aircraft_json") if is_aircraft else team.get("vehicles_json"))
        rows.append({
            "tt_id": None,
            "vehicle": ", ".join(vehicle_names),
            "task_id": current_task_ref,
            "team_id": team_int_id,
            "sortie": sortie_display,
            "name": display_name,
            "team_type": team_type,
            "leader": leader_name,
            "contact": leader_phone,
            "status": status,
            "ci_status": team.get("ci_status") or "Available",
            "assignment": assignment,
            "location": location,
            "needs_attention": bool(team.get("needs_attention")),
            "needs_assistance_flag": bool(team.get("needs_attention")),
            "emergency_flag": bool(team.get("emergency_flag")),
            "last_checkin_at": team.get("last_checkin_at"),
            "checkin_reference_at": team.get("checkin_reference_at") or team.get("last_checkin_at") or team.get("created_at") or incident_created_at,
            "team_status_updated": team.get("status_updated"),
            "last_updated": team.get("last_checkin_at") or team.get("status_updated") or team.get("created_at") or incident_created_at,
        })
    return rows


# ---------------------------------------------------------------------------
# Task-team assignments
# ---------------------------------------------------------------------------

def _next_tt_id(task_teams: list) -> int:
    if not task_teams:
        return 1
    return max((tt.get("id") or 0) for tt in task_teams) + 1


@router.get("/incidents/{incident_id}/operations/tasks/{task_id}/teams")
def list_task_teams(incident_id: str, task_id: int) -> list[dict]:
    col = _tasks(incident_id)
    doc = col.find_one({"int_id": task_id})
    if not doc:
        raise HTTPException(404, f"Task {task_id} not found")
    teams_col = _teams(incident_id)
    out: list[dict] = []
    for tt in (doc.get("task_teams") or []):
        tt = dict(tt)
        team = teams_col.find_one({"int_id": tt.get("team_id")})
        if team:
            leader_name, leader_phone = _resolve_leader(incident_id, team)
            tt["team_leader"] = leader_name or tt.get("team_leader") or ""
            tt["team_leader_phone"] = leader_phone or tt.get("team_leader_phone") or ""
            tt["team_name"] = team.get("name") or tt.get("team_name") or f"Team {tt.get('team_id')}"
        out.append(tt)
    return out


@router.post("/incidents/{incident_id}/operations/tasks/{task_id}/teams", status_code=201)
def add_task_team(incident_id: str, task_id: int, body: dict[str, Any]) -> dict:
    tasks_repo = _tasks_repo(incident_id)
    teams_repo = _teams_repo(incident_id)
    task = _find_by_int_id(tasks_repo, task_id)
    if not task:
        raise HTTPException(404, f"Task {task_id} not found")

    team_id = body.get("team_id")
    sortie_id = body.get("sortie_id")
    primary = body.get("primary", False)

    # Create team if not specified
    if team_id is None:
        team_doc = create_team(incident_id, {})
        team_id = team_doc["int_id"]
        # Trigger ICS-214 stream creation via body flag
        body["auto_created"] = True

    existing_teams = task.get("task_teams") or []
    is_primary = 1 if (primary or not existing_teams) else 0
    now = _now()
    tt_id = _next_tt_id(existing_teams)

    # Get team info for embedding
    team = _find_by_int_id(teams_repo, team_id)
    team_name = team.get("name") if team else None
    leader_name, leader_contact = _resolve_leader(incident_id, team or {})

    # A team can only be actively on one task at a time. If it's still
    # parked on a previous task (current_task_id wasn't cleared because the
    # caller never called remove_task_team), strip it from there now so it
    # doesn't show as assigned to both.
    if team is not None:
        previous_task_ref = team.get("current_task_id")
        if previous_task_ref is not None and previous_task_ref != task_id:
            previous_task = (
                tasks_repo.find_one({"task_id": previous_task_ref})
                if isinstance(previous_task_ref, str)
                else _find_by_int_id(tasks_repo, previous_task_ref)
            )
            if previous_task is not None and previous_task["_id"] != task["_id"]:
                tasks_repo.apply_update(
                    previous_task["_id"],
                    {
                        "$pull": {
                            "task_teams": {"team_id": team_id},
                            "active_team_ids": team_id,
                        }
                    },
                )

    tt = {
        "id": tt_id,
        "team_id": team_id,
        "team_name": team_name or f"Team {team_id}",
        "team_leader": leader_name or "",
        "team_leader_phone": leader_contact or "",
        "sortie_id": sortie_id,
        "is_primary": bool(is_primary),
        "time_assigned": now,
        "time_briefed": None,
        "time_enroute": None,
        "time_arrived": None,
        "time_discovery": None,
        "time_complete": None,
        "time_cleared": None,
    }
    tasks_repo.apply_update(
        task["_id"],
        {
            "$push": {
                "task_teams": tt,
                "audit": {"$each": [_audit_entry("Team", None, tt["team_name"], str(body.get("changed_by") or ""))]},
            },
            "$addToSet": {"active_team_ids": team_id},
        },
    )
    # Update team's current_task_id
    if team is not None:
        teams_repo.update_one(team["_id"], {"current_task_id": task_id})
    return {"tt_id": tt_id, "team_id": team_id, **tt}


@router.patch("/incidents/{incident_id}/operations/tasks/{task_id}/teams/{tt_id}/status")
def set_task_team_status(incident_id: str, task_id: int, tt_id: int, body: dict[str, Any]) -> dict:
    tasks_repo = _tasks_repo(incident_id)
    teams_repo = _teams_repo(incident_id)
    status_key = str(body.get("status_key", "")).lower()
    now = _now()
    task = _find_by_int_id(tasks_repo, task_id)
    if not task:
        raise HTTPException(404, f"Task {task_id} not found")
    tt_list = task.get("task_teams") or []
    idx = next((i for i, t in enumerate(tt_list) if t.get("id") == tt_id), None)
    if idx is None:
        raise HTTPException(404, f"Task team {tt_id} not found")

    updates: dict = {}
    col_name = TS_STATUS_COLS.get(status_key)
    if col_name:
        existing_ts = tt_list[idx].get(col_name)
        if not existing_ts:
            updates[f"task_teams.{idx}.{col_name}"] = now
    elif status_key == "available":
        for col in ["time_assigned", "time_briefed", "time_enroute", "time_arrived", "time_discovery", "time_complete", "time_cleared"]:
            updates[f"task_teams.{idx}.{col}"] = None

    # Update team status display
    display = TEAM_STATUS_DISPLAY.get(status_key, status_key.title())
    team_id = tt_list[idx].get("team_id")
    if team_id is not None:
        team = _find_by_int_id(teams_repo, team_id)
        if team:
            teams_repo.update_one(
                team["_id"],
                {
                    "status": display,
                    "status_updated": now,
                    "last_checkin_at": now,
                    "checkin_reference_at": now,
                },
            )

    entry = _audit_entry(
        f"Team Status ({tt_list[idx].get('team_name') or team_id})",
        _team_status_from_tt(tt_list[idx]),
        display,
        str(body.get("changed_by") or ""),
    )
    if updates:
        tasks_repo.apply_update(task["_id"], {"$set": updates, "$push": {"audit": entry}})
    else:
        tasks_repo.apply_update(task["_id"], {"$push": {"audit": entry}})

    return {"ok": True, "status_key": status_key, "team_id": team_id}


@router.patch("/incidents/{incident_id}/operations/tasks/{task_id}/teams/{tt_id}/primary")
def set_primary_team(incident_id: str, task_id: int, tt_id: int, body: dict[str, Any] | None = None) -> dict:
    repo = _tasks_repo(incident_id)
    task = _find_by_int_id(repo, task_id)
    if not task:
        raise HTTPException(404)
    tt_list = task.get("task_teams") or []
    updates = {}
    new_primary_name = None
    for i, tt in enumerate(tt_list):
        is_new_primary = tt.get("id") == tt_id
        updates[f"task_teams.{i}.is_primary"] = is_new_primary
        if is_new_primary:
            new_primary_name = tt.get("team_name")
    update: dict[str, Any] = {"$set": updates} if updates else {}
    if new_primary_name is not None:
        entry = _audit_entry("Primary Team", None, new_primary_name, str((body or {}).get("changed_by") or ""))
        update["$push"] = {"audit": entry}
    if update:
        repo.apply_update(task["_id"], update)
    return {"ok": True}


@router.patch("/incidents/{incident_id}/operations/tasks/{task_id}/teams/{tt_id}/sortie")
def update_sortie_id(incident_id: str, task_id: int, tt_id: int, body: dict[str, Any]) -> dict:
    repo = _tasks_repo(incident_id)
    task = _find_by_int_id(repo, task_id)
    if not task:
        raise HTTPException(404)
    tt_list = task.get("task_teams") or []
    idx = next((i for i, t in enumerate(tt_list) if t.get("id") == tt_id), None)
    if idx is None:
        raise HTTPException(404)
    old_sortie = tt_list[idx].get("sortie_id")
    new_sortie = body.get("sortie_id")
    update: dict[str, Any] = {"$set": {f"task_teams.{idx}.sortie_id": new_sortie}}
    if new_sortie != old_sortie:
        team_name = tt_list[idx].get("team_name")
        update["$push"] = {
            "audit": _audit_entry(f"Sortie Number ({team_name})", old_sortie, new_sortie, str(body.get("changed_by") or ""))
        }
    repo.apply_update(task["_id"], update)
    return {"ok": True}


@router.delete("/incidents/{incident_id}/operations/tasks/{task_id}/teams/{tt_id}")
def remove_task_team(incident_id: str, task_id: int, tt_id: int, changed_by: str = "") -> dict:
    tasks_repo = _tasks_repo(incident_id)
    teams_repo = _teams_repo(incident_id)
    task = _find_by_int_id(tasks_repo, task_id)
    if not task:
        raise HTTPException(404)
    tt_list = task.get("task_teams") or []
    removed_tt = next((tt for tt in tt_list if tt.get("id") == tt_id), None)
    was_primary = bool(removed_tt and removed_tt.get("is_primary", False))
    removed_team_id = removed_tt.get("team_id") if removed_tt else None
    pull_spec: dict[str, Any] = {"task_teams": {"id": tt_id}}
    if removed_team_id is not None:
        pull_spec["active_team_ids"] = removed_team_id
    update: dict[str, Any] = {"$pull": pull_spec}
    if removed_tt is not None:
        update["$push"] = {
            "audit": _audit_entry("Team", removed_tt.get("team_name"), None, changed_by)
        }
    tasks_repo.apply_update(task["_id"], update)
    # If was primary and others remain, promote the first remaining
    if was_primary:
        task2 = tasks_repo.find_by_id(task["_id"])
        remaining = task2.get("task_teams") or [] if task2 else []
        if remaining:
            promote_idx = 0
            tasks_repo.update_one(task["_id"], {f"task_teams.{promote_idx}.is_primary": True})
    # Clear the team's stale assignment pointer, but only if it still points
    # here — avoids clobbering a newer assignment made after this removal.
    if removed_team_id is not None:
        removed_team = _find_by_int_id(teams_repo, removed_team_id)
        if removed_team and removed_team.get("current_task_id") == task_id:
            teams_repo.update_one(removed_team["_id"], {"current_task_id": None})
    return {"ok": True}


# ---------------------------------------------------------------------------
# Task personnel / vehicles / aircraft — rolled up from the teams assigned
# to the task (there is no separate task-level assignment step; a person,
# vehicle, or aircraft shows up here because their team is on this task).
# ---------------------------------------------------------------------------

def _parse_id_list(value: Any) -> list[int]:
    if value in (None, ""):
        return []
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except Exception:
            return []
    if not isinstance(value, (list, tuple)):
        return []
    out: list[int] = []
    for item in value:
        try:
            out.append(int(item))
        except (TypeError, ValueError):
            continue
    return out


def _task_team_docs(incident_id: str, task_id: int) -> list[dict]:
    """Full team documents for every team currently assigned to the task."""
    task = _tasks(incident_id).find_one({"int_id": task_id})
    if not task:
        return []
    teams_col = _teams(incident_id)
    team_ids = [tt.get("team_id") for tt in (task.get("task_teams") or []) if tt.get("team_id") is not None]
    out: list[dict] = []
    for tid in team_ids:
        team = teams_col.find_one({"int_id": tid})
        if team:
            out.append(team)
    return out


@router.get("/incidents/{incident_id}/operations/tasks/{task_id}/personnel")
def list_task_personnel(incident_id: str, task_id: int) -> list[dict]:
    """Personnel rolled up from every team's roster on this task."""
    out: list[dict] = []
    for team in _task_team_docs(incident_id, task_id):
        team_name = team.get("name") or f"Team {team.get('int_id')}"
        member_ids = _parse_id_list(team.get("member_person_records"))
        for pid in member_ids:
            person = _find_incident_person(incident_id, pid)
            if not person:
                continue
            name = person.get("name") or (
                ((person.get("first_name") or "") + " " + (person.get("last_name") or "")).strip()
            )
            out.append({
                "active": True,
                "name": name,
                "id": person.get("master_id") if person.get("master_id") is not None else person.get("sqlite_id"),
                "rank": person.get("rank") or "",
                "role": person.get("role") or "",
                "organization": person.get("organization") or "",
                "phone": person.get("phone") or "",
                "team_name": team_name,
            })
    return out


@router.get("/incidents/{incident_id}/operations/tasks/{task_id}/vehicles")
def list_task_vehicles(incident_id: str, task_id: int) -> list[dict]:
    """Vehicles rolled up from every team's roster on this task."""
    return _task_vehicle_rows(_task_team_docs(incident_id, task_id))


def _task_vehicle_rows(teams: list[dict]) -> list[dict]:
    master_vehicles = get_master_db()[MasterCollections.VEHICLES]
    vehicle_ids = [
        vehicle_id
        for team in teams
        for vehicle_id in _parse_id_list(team.get("vehicles_json") or team.get("vehicle_ids"))
    ]
    docs = list(master_vehicles.find({
        "$or": [
            {"int_id": {"$in": vehicle_ids}},
            {"vehicle_id": {"$in": vehicle_ids}},
        ]
    })) if vehicle_ids else []
    by_id: dict[int, dict] = {}
    for doc in docs:
        for value in (doc.get("int_id"), doc.get("vehicle_id")):
            try:
                by_id[int(value)] = doc
            except (TypeError, ValueError):
                continue
    out: list[dict] = []
    for vehicle_id in vehicle_ids:
        vehicle = by_id.get(vehicle_id)
        if not vehicle:
            continue
        out.append({
            "active": True,
            "id": vehicle.get("vehicle_id") or vehicle.get("int_id"),
            "license_plate": vehicle.get("license_plate") or "",
            "type": vehicle.get("type") or "",
            "organization": vehicle.get("organization") or "",
        })
    return out


@router.get("/incidents/{incident_id}/operations/tasks/{task_id}/aircraft")
def list_task_aircraft(incident_id: str, task_id: int) -> list[dict]:
    """Aircraft rolled up from every team's roster on this task."""
    return _task_aircraft_rows(_task_team_docs(incident_id, task_id))


def _task_aircraft_rows(teams: list[dict]) -> list[dict]:
    master_aircraft = get_master_db()[MasterCollections.AIRCRAFT]
    aircraft_ids = [
        aircraft_id
        for team in teams
        for aircraft_id in _parse_id_list(team.get("aircraft_json") or team.get("aircraft_ids"))
    ]
    docs = list(master_aircraft.find({"int_id": {"$in": aircraft_ids}})) if aircraft_ids else []
    by_id: dict[int, dict] = {}
    for doc in docs:
        try:
            by_id[int(doc.get("int_id"))] = doc
        except (TypeError, ValueError):
            continue
    out: list[dict] = []
    for aircraft_id in aircraft_ids:
        aircraft = by_id.get(aircraft_id)
        if not aircraft:
            continue
        out.append({
            "active": True,
            "callsign": aircraft.get("callsign") or "",
            "tail_number": aircraft.get("tail_number") or "",
            "type": aircraft.get("type") or "",
            "organization": aircraft.get("organization") or "",
        })
    return out


@router.get("/incidents/{incident_id}/operations/tasks/{task_id}/assets")
def list_task_assets(incident_id: str, task_id: int) -> dict[str, list[dict]]:
    """Return vehicle and aircraft rollups using one task/team lookup."""
    teams = _task_team_docs(incident_id, task_id)
    return {
        "vehicles": _task_vehicle_rows(teams),
        "aircraft": _task_aircraft_rows(teams),
    }


# ---------------------------------------------------------------------------
# Comms
# ---------------------------------------------------------------------------

@router.get("/incidents/{incident_id}/operations/tasks/{task_id}/comms")
def list_task_comms(incident_id: str, task_id: int) -> list[dict]:
    col = _tasks(incident_id)
    doc = col.find_one({"int_id": task_id})
    comms = (doc.get("comms") or []) if doc else []

    # Join channel details from the incident channels plan so the UI gets
    # name, frequencies, tones, mode, etc. rather than just incident_channel_id.
    channels_by_id: dict[int, dict] = {}
    try:
        from sarapp_db.api.routers.communications import (
            _incident_channels_repo,
            _master_channels_by_id,
            _map_incident_channel,
            _radio_channels_repo,
        )
        master_by_id = _master_channels_by_id(_radio_channels_repo())
        for ch_doc in _incident_channels_repo(incident_id).find_many(
            {"incident_id": incident_id, "deleted": {"$ne": True}}
        ):
            ch_doc.pop("_id", None)
            mapped = _map_incident_channel(ch_doc, master_by_id)
            ch_id = mapped.get("id")
            if ch_id is not None:
                channels_by_id[int(ch_id)] = mapped
    except Exception:
        pass

    result = []
    for comm in comms:
        ch_id = comm.get("incident_channel_id")
        ch: dict = channels_by_id.get(int(ch_id), {}) if ch_id is not None else {}
        result.append({
            "id": comm.get("id"),
            "incident_channel_id": ch_id,
            "channel_name": ch.get("channel", ""),
            "channel_type": comm.get("channel_type") or "",
            "zone": ch.get("system", ""),
            "channel_number": ch.get("id"),
            "function": comm.get("function") or ch.get("function", ""),
            "rx_frequency": ch.get("rx_freq"),
            "rx_tone": ch.get("rx_tone"),
            "tx_frequency": ch.get("tx_freq"),
            "tx_tone": ch.get("tx_tone"),
            "mode": ch.get("mode", ""),
            "remarks": comm.get("remarks") or "",
        })
    return result


@router.post("/incidents/{incident_id}/operations/tasks/{task_id}/comms", status_code=201)
def add_task_comm(incident_id: str, task_id: int, body: dict[str, Any]) -> dict:
    repo = _tasks_repo(incident_id)
    task = _find_by_int_id(repo, task_id)
    if not task:
        raise HTTPException(404)
    comms = task.get("comms") or []
    comm_id = (max((c.get("id") or 0) for c in comms) + 1) if comms else 1
    comm = {
        "id": comm_id,
        "incident_channel_id": body.get("incident_channel_id"),
        "channel_type": body.get("channel_type"),
        "function": body.get("function"),
        "remarks": body.get("remarks"),
    }
    repo.apply_update(task["_id"], {"$push": {"comms": comm}})
    return {"id": comm_id, **comm}


@router.patch("/incidents/{incident_id}/operations/tasks/{task_id}/comms/{comm_id}")
def update_task_comm(incident_id: str, task_id: int, comm_id: int, body: dict[str, Any]) -> dict:
    repo = _tasks_repo(incident_id)
    task = _find_by_int_id(repo, task_id)
    if not task:
        raise HTTPException(404)
    comms = task.get("comms") or []
    idx = next((i for i, c in enumerate(comms) if c.get("id") == comm_id), None)
    if idx is None:
        raise HTTPException(404)
    updates = {}
    if "incident_channel_id" in body:
        updates[f"comms.{idx}.incident_channel_id"] = body["incident_channel_id"]
    if "function" in body:
        updates[f"comms.{idx}.function"] = body["function"]
    if "channel_type" in body:
        updates[f"comms.{idx}.channel_type"] = body["channel_type"]
    if updates:
        repo.update_one(task["_id"], updates)
    return {"ok": True}


@router.delete("/incidents/{incident_id}/operations/tasks/{task_id}/comms/{comm_id}")
def remove_task_comm(incident_id: str, task_id: int, comm_id: int) -> dict:
    repo = _tasks_repo(incident_id)
    task = _find_by_int_id(repo, task_id)
    if task:
        repo.apply_update(task["_id"], {"$pull": {"comms": {"id": comm_id}}})
    return {"ok": True}


# ---------------------------------------------------------------------------
# Task assignment
# ---------------------------------------------------------------------------

@router.get("/incidents/{incident_id}/operations/tasks/{task_id}/assignment")
def get_task_assignment(incident_id: str, task_id: int) -> dict:
    col = _tasks(incident_id)
    doc = col.find_one({"int_id": task_id})
    return doc.get("task_assignment") or {} if doc else {}


@router.put("/incidents/{incident_id}/operations/tasks/{task_id}/assignment")
def save_task_assignment(incident_id: str, task_id: int, body: dict[str, Any]) -> dict:
    repo = _tasks_repo(incident_id)
    task = _find_by_int_id(repo, task_id)
    if not task:
        raise HTTPException(404)
    repo.update_one(task["_id"], {"task_assignment": body})
    updated = repo.find_by_id(task["_id"])
    return updated.get("task_assignment") or {}




# ---------------------------------------------------------------------------
# Debriefs
# ---------------------------------------------------------------------------

@router.get("/incidents/{incident_id}/operations/tasks/{task_id}/debriefs")
def list_task_debriefs(incident_id: str, task_id: int) -> list[dict]:
    col = _debriefs(incident_id)
    return [_strip(d) for d in col.find({"task_id": task_id, "archived": {"$ne": True}})]


@router.post("/incidents/{incident_id}/operations/tasks/{task_id}/debriefs", status_code=201)
def create_debrief(incident_id: str, task_id: int, body: dict[str, Any]) -> dict:
    repo = _debriefs_repo(incident_id)
    int_id = _next_int_id(repo._col)
    doc = {
        "int_id": int_id,
        "task_id": task_id,
        "sortie_number": body.get("sortie_number", ""),
        "debriefer_id": body.get("debriefer_id", ""),
        "types": body.get("types", []),
        "forms": {},
        "linked_clue_ids": [],
        "linked_subject_ids": [],
        "archived": False,
        "created_at": _now(),
    }
    doc = repo.insert_one(doc)
    return _strip(doc)


@router.get("/incidents/{incident_id}/operations/debriefs/{debrief_id}")
def get_debrief(incident_id: str, debrief_id: int) -> dict:
    col = _debriefs(incident_id)
    doc = col.find_one({"int_id": debrief_id})
    if not doc:
        raise HTTPException(404)
    return _strip(doc)


@router.patch("/incidents/{incident_id}/operations/debriefs/{debrief_id}")
def update_debrief_header(incident_id: str, debrief_id: int, body: dict[str, Any]) -> dict:
    repo = _debriefs_repo(incident_id)
    doc = _find_by_int_id(repo, debrief_id)
    if not doc:
        raise HTTPException(404)
    body.pop("int_id", None)
    repo.update_one(doc["_id"], body)
    return _strip(repo.find_by_id(doc["_id"]))


@router.put("/incidents/{incident_id}/operations/debriefs/{debrief_id}/forms/{form_key}")
def save_debrief_form(incident_id: str, debrief_id: int, form_key: str, body: dict[str, Any]) -> dict:
    repo = _debriefs_repo(incident_id)
    doc = _find_by_int_id(repo, debrief_id)
    if not doc:
        raise HTTPException(404)
    repo.update_one(doc["_id"], {f"forms.{form_key}": body})
    return {"ok": True}


@router.post("/incidents/{incident_id}/operations/debriefs/{debrief_id}/archive")
def archive_debrief(incident_id: str, debrief_id: int) -> dict:
    repo = _debriefs_repo(incident_id)
    doc = _find_by_int_id(repo, debrief_id)
    if doc:
        repo.update_one(doc["_id"], {"archived": True})
    return {"ok": True}


@router.delete("/incidents/{incident_id}/operations/debriefs/{debrief_id}")
def delete_debrief(incident_id: str, debrief_id: int) -> dict:
    repo = _debriefs_repo(incident_id)
    doc = _find_by_int_id(repo, debrief_id)
    if doc:
        repo.delete_one(doc["_id"])
    return {"ok": True}


# ---------------------------------------------------------------------------
# Audit
# ---------------------------------------------------------------------------

@router.get("/incidents/{incident_id}/operations/tasks/{task_id}/audit")
def list_task_audit(incident_id: str, task_id: int, page: int = 1, page_size: int = 50) -> list[dict]:
    """Returns audit entries embedded in the task document."""
    col = _tasks(incident_id)
    doc = col.find_one({"int_id": task_id})
    entries = list(reversed(doc.get("audit") or [])) if doc else []
    start = (page - 1) * page_size
    return entries[start:start + page_size]


@router.get("/incidents/{incident_id}/operations/tasks/{task_id}/team-status-log")
def list_team_status_log(incident_id: str, task_id: int) -> list[dict]:
    """Returns team assignment timestamps for the status log view."""
    col = _tasks(incident_id)
    doc = col.find_one({"int_id": task_id})
    if not doc:
        return []
    rows = []
    for tt in doc.get("task_teams") or []:
        rows.append({
            "tt_id": tt.get("id"),
            "team_id": tt.get("team_id"),
            "team_name": tt.get("team_name", ""),
            "time_assigned": tt.get("time_assigned"),
            "time_briefed": tt.get("time_briefed"),
            "time_enroute": tt.get("time_enroute"),
            "time_arrived": tt.get("time_arrived"),
            "time_discovery": tt.get("time_discovery"),
            "time_complete": tt.get("time_complete"),
            "time_cleared": tt.get("time_cleared"),
        })
    return rows
