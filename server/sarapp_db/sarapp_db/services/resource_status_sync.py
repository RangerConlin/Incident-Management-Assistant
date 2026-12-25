"""Keep a person's check-in roster row (`resource_status`) in sync with
assignments made elsewhere — team membership (Operations) and ICS org
position assignments (Command) — so the Check-In page reflects reality
instead of leaving someone "Pending" forever once they're actually working
a team or position.

This is shared infrastructure, not owned by Operations or Command: both
`operations.py` (team member add/remove) and `incident_org.py` (position
assignment add/end) call into it rather than writing to `resource_status`
directly, matching the "all incident-database writes go through a
BaseRepository subclass" rule.

Resource status is the Check-In page's source of truth (see
`checkin.py`'s `fetch_roster`/`save_checkin`); this module only ever
creates a row if one doesn't exist yet (status "Pending", mirroring what
`save_checkin` would produce) and otherwise updates the existing row in
place — it never invents a competing source of truth.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sarapp_db.mongo.collection_names import IncidentCollections, MasterCollections
from sarapp_db.mongo.database_manager import get_incident_db, get_master_db
from sarapp_db.mongo.repository import BaseRepository

_PERSON_RECORD = "person_record"

# Statuses that represent a deliberate, terminal-ish state unrelated to any
# single assignment (e.g. demobilizing for the day) — clearing an assignment
# must never silently revert one of these back to "Available".
_PRESERVED_STATUSES = {"Demobilized", "Cancelled", "Out of Service", "Preparing for Demobilization"}


class _PersonnelRepository(BaseRepository):
    collection_name = MasterCollections.PERSONNEL


class _ResourceStatusRepository(BaseRepository):
    collection_name = IncidentCollections.RESOURCE_STATUS


def _personnel_repo() -> _PersonnelRepository:
    return _PersonnelRepository(get_master_db())


def _resource_status_repo(incident_id: str) -> _ResourceStatusRepository:
    return _ResourceStatusRepository(get_incident_db(incident_id))


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _find_personnel_status(incident_id: str, person_record: int) -> dict[str, Any] | None:
    return _resource_status_repo(incident_id).find_one({
        "entity_type": "personnel",
        "record_id": person_record,
        "deleted": {"$ne": True},
    })


def set_personnel_assignment(
    incident_id: str,
    person_record: int,
    *,
    assigned_to: str | None = None,
    assignment_reference: Any | None = None,
    bump_to_assigned: bool = True,
    changed_by: str = "Assignment sync",
) -> None:
    """Ensure `person_record` has a check-in row reflecting a live assignment.

    Creates a "Pending" row if the person has never been checked in at all
    (so they have something for the Check-In page to show), then, when
    `assigned_to` is given, sets it as their team/unit display label. When
    `bump_to_assigned` is true and their status hasn't progressed past
    "Pending" yet, advances it to "Assigned" so they stop looking idle once
    they're actually working a team or ICS position.

    `assignment_reference` is a stable identifier for the assignment (e.g. a
    team's `int_id`) kept separate from `assigned_to`'s display label, so a
    later rename of the team/unit can't desync who is matched to it. Callers
    that have no such identifier (e.g. ICS staff positions, which have no
    numeric id to key on) may omit it; it then mirrors `assigned_to`.
    """
    repo = _resource_status_repo(incident_id)
    doc = _find_personnel_status(incident_id, person_record)
    now = _utcnow()
    reference = assignment_reference if assignment_reference is not None else assigned_to

    if doc is None:
        identity = _personnel_repo().find_one({_PERSON_RECORD: person_record})
        status = "Assigned" if bump_to_assigned else "Pending"
        repo.insert_one({
            "entity_type": "personnel",
            "record_id": person_record,
            "resource_id": str(person_record),
            "resource_name": (identity or {}).get("name") or str(person_record),
            "resource_type": "Personnel",
            "status": status,
            "assigned_to": assigned_to,
            "assignment_reference": reference,
            "created_at": now,
            "updated_at": now,
            "status_log": [{"status": status, "timestamp": now, "changed_by": changed_by}],
        })
        return

    updates: dict[str, Any] = {"updated_at": now}
    if assigned_to is not None or assignment_reference is not None:
        updates["assigned_to"] = assigned_to
        updates["assignment_reference"] = reference
    current_status = doc.get("status") or "Pending"
    if bump_to_assigned and current_status == "Pending":
        updates["status"] = "Assigned"
        repo.apply_update(doc["_id"], {
            "$set": updates,
            "$push": {"status_log": {"status": "Assigned", "timestamp": now, "changed_by": changed_by}},
        })
    else:
        repo.update_one(doc["_id"], updates)


def clear_personnel_assignment(
    incident_id: str,
    person_record: int,
    *,
    clear_team: bool = False,
    changed_by: str = "Assignment sync",
) -> None:
    """Reflect that a person's assignment ended by putting them back to
    "Available" — someone taken off a team or out of an ICS position isn't
    doing that work anymore, so they shouldn't still read as "Assigned".

    Leaves `_PRESERVED_STATUSES` alone (e.g. already "Demobilized") so this
    never undoes an unrelated, deliberate status change. Pass `clear_team`
    when the assignment being removed is team membership, so the team
    column is cleared along with the status.
    """
    doc = _find_personnel_status(incident_id, person_record)
    if doc is None:
        return
    current_status = doc.get("status") or "Pending"
    updates: dict[str, Any] = {} if current_status in _PRESERVED_STATUSES else {"status": "Available"}
    if clear_team:
        updates["assigned_to"] = None
        updates["assignment_reference"] = None
    if not updates:
        return
    updates["updated_at"] = _utcnow()
    repo = _resource_status_repo(incident_id)
    if updates.get("status") == "Available" and current_status != "Available":
        repo.apply_update(doc["_id"], {
            "$set": updates,
            "$push": {"status_log": {"status": "Available", "timestamp": updates["updated_at"], "changed_by": changed_by}},
        })
    else:
        repo.update_one(doc["_id"], updates)
