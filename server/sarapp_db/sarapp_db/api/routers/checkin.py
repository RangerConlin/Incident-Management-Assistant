"""Personnel check-in roster API router (per-incident)."""

from __future__ import annotations

from datetime import datetime, timezone
import logging
from typing import Any

from fastapi import APIRouter, Body, HTTPException, Query

from sarapp_db.mongo.database_manager import get_incident_db, get_master_db
from sarapp_db.mongo.collection_names import MasterCollections, IncidentCollections
from sarapp_db.mongo.int_id import _ensure_int_ids, _ensure_record_ids, next_record_id
from sarapp_db.mongo.repository import BaseRepository
from sarapp_db.sync.readthrough import refresh_collection_before_read

router = APIRouter()
logger = logging.getLogger(__name__)
DERIVED_CHECKED_IN_STATUSES = {
    "Available",
    "Assigned",
    "Out of Service",
    "Preparing for Demobilization",
    "Checked In",
}

_PERSON_RECORD = "person_record"


class PersonnelRepository(BaseRepository):
    collection_name = MasterCollections.PERSONNEL
    soft_deletes = False


class TeamsRepository(BaseRepository):
    collection_name = IncidentCollections.TEAMS
    soft_deletes = False


class ResourceStatusRepository(BaseRepository):
    collection_name = IncidentCollections.RESOURCE_STATUS


class IncidentPersonnelRepository(BaseRepository):
    collection_name = IncidentCollections.INCIDENT_PERSONNEL
    soft_deletes = False


def _personnel_repo() -> PersonnelRepository:
    return PersonnelRepository(get_master_db())


def _teams_repo(incident_id: str) -> TeamsRepository:
    return TeamsRepository(get_incident_db(incident_id))


def _resource_status_repo(incident_id: str) -> ResourceStatusRepository:
    return ResourceStatusRepository(get_incident_db(incident_id))


def _incident_personnel_repo(incident_id: str) -> IncidentPersonnelRepository:
    return IncidentPersonnelRepository(get_incident_db(incident_id))


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _is_checked_in_status(status: Any) -> bool:
    return str(status or "").strip() in DERIVED_CHECKED_IN_STATUSES


_PROFILE_QR_FIELDS = {
    "person_id", "name", "first_name", "last_name", "organization",
    "home_unit", "primary_role", "rank", "callsign", "title", "phone",
    "email", "radio_id", "is_medic", "status", "notes", "photo_url",
    "emergency_info", "contact_info", "certifications",
}


def _validated_profile_qr(body: dict[str, Any]) -> dict[str, Any]:
    raw = body.get("profile")
    if not isinstance(raw, dict):
        raise HTTPException(422, "profile must be an object")
    profile = {key: raw[key] for key in _PROFILE_QR_FIELDS if key in raw}
    person_id = str(profile.get("person_id") or "").strip()
    first_name = str(profile.get("first_name") or "").strip()
    last_name = str(profile.get("last_name") or "").strip()
    name = str(profile.get("name") or "").strip() or " ".join(
        part for part in (first_name, last_name) if part
    )
    if not person_id or not name:
        raise HTTPException(422, "profile person_id and name are required")
    profile.update({"person_id": person_id, "name": name})
    profile["first_name"] = first_name
    profile["last_name"] = last_name
    profile["is_medic"] = bool(profile.get("is_medic", False))
    for nested in ("emergency_info", "contact_info"):
        if not isinstance(profile.get(nested, {}), dict):
            raise HTTPException(422, f"{nested} must be an object")
    if not isinstance(profile.get("certifications", []), list):
        raise HTTPException(422, "certifications must be an array")
    return profile


def _person_id_matches(repo: PersonnelRepository, person_id: str) -> list[dict[str, Any]]:
    matches = repo.find_many({"person_id": person_id}, include_deleted=True)
    if person_id.isdigit():
        seen = {row.get("_id") for row in matches}
        for row in repo.find_many({"person_id": int(person_id)}, include_deleted=True):
            if row.get("_id") not in seen:
                matches.append(row)
    return matches


def _profile_differences(profile: dict[str, Any], existing: dict[str, Any]) -> list[str]:
    return sorted(
        key for key, value in profile.items()
        if value not in (None, "", [], {}) and existing.get(key) != value
    )


@router.post("/resource-qr/preview")
def preview_resource_qr(incident_id: str, body: dict[str, Any] = Body(...)) -> dict[str, Any]:
    if str(body.get("resource_kind") or "personnel").lower() != "personnel":
        raise HTTPException(422, "Only personnel profile QRs are currently supported")
    profile = _validated_profile_qr(body)
    matches = _person_id_matches(_personnel_repo(), profile["person_id"])
    if len(matches) > 1:
        return {"match_status": "ambiguous", "profile": profile, "differences": []}
    existing = _normalize_person(matches[0]) if matches else None
    return {
        "match_status": "matched" if existing else "new",
        "profile": profile,
        "existing_master": existing,
        "differences": _profile_differences(profile, existing) if existing else [],
    }


@router.post("/resource-qr/apply")
def apply_resource_qr(incident_id: str, body: dict[str, Any] = Body(...)) -> dict[str, Any]:
    if str(body.get("resource_kind") or "personnel").lower() != "personnel":
        raise HTTPException(422, "Only personnel profile QRs are currently supported")
    profile = _validated_profile_qr(body)
    team_id = body.get("team_id")
    team: dict[str, Any] | None = None
    teams_repo: TeamsRepository | None = None
    if team_id not in (None, ""):
        try:
            normalized_team_id = int(team_id)
        except (TypeError, ValueError):
            raise HTTPException(422, "team_id must be an integer") from None
        teams_repo = _teams_repo(incident_id)
        _ensure_int_ids(teams_repo._col)
        team = teams_repo.find_one({"int_id": normalized_team_id})
        if not team:
            raise HTTPException(404, "Team not found")
        team_id = normalized_team_id
    personnel_repo = _personnel_repo()
    matches = _person_id_matches(personnel_repo, profile["person_id"])
    if len(matches) > 1:
        raise HTTPException(409, "Several personnel records share this Person ID")
    if matches:
        master = matches[0]
        master_action = "matched"
    else:
        now = _utcnow()
        master = personnel_repo.insert_one({
            "person_record": next_record_id(personnel_repo._col, _PERSON_RECORD),
            **profile,
            "created_at": now,
            "updated_at": now,
        })
        master_action = "created"
    person_record = int(master[_PERSON_RECORD])
    check_in = bool(body.get("check_in", True))
    if check_in:
        save_checkin(incident_id, person_record, {
            "status": "Checked In",
            "arrival_time": body.get("arrival_time") or _utcnow(),
            "team_id": team_id,
            "changed_by": body.get("approved_by_person_record") or "QR approval",
        })
    incident_repo = _incident_personnel_repo(incident_id)
    existing_incident = incident_repo.find_one({_PERSON_RECORD: person_record})
    incident_fields = {**profile, "incident_id": incident_id, _PERSON_RECORD: person_record}
    if existing_incident:
        incident_repo.update_one(existing_incident["_id"], incident_fields)
        incident_action = "updated"
    else:
        from sarapp_db.mongo.master_link import build_master_link
        from sarapp_db.mongo.server_identity import get_server_id
        incident_fields["master_link"] = build_master_link(
            master_collection="personnel", master_id=master["_id"],
            master_server_origin=get_server_id(),
        )
        incident_repo.insert_one(incident_fields)
        incident_action = "created"
    if team is not None and teams_repo is not None:
        members = [int(value) for value in team.get("member_person_records") or []]
        if person_record not in members:
            teams_repo.update_one(team["_id"], {"member_person_records": [*members, person_record]})
    return {
        "person_record": person_record,
        "master_action": master_action,
        "incident_person_action": incident_action,
        "checkin_action": "checked_in" if check_in else "unchanged",
        "team_id": team_id if team_id not in (None, "") else None,
        "status": "Checked In" if check_in else None,
    }


def _normalize_person(doc: dict[str, Any]) -> dict[str, Any]:
    d = dict(doc)
    d.pop("_id", None)
    d["person_record"] = d.get("person_record")
    d["person_id"] = d.get("person_id") or ""
    d["primary_role"] = d.get("primary_role") or d.get("role") or d.get("rank")
    d["phone"] = d.get("phone") or d.get("contact")
    return d


def _normalize_checkin(doc: dict[str, Any]) -> dict[str, Any]:
    d = dict(doc)
    d.pop("_id", None)
    d["status"] = d.get("status") or d.get("ci_status") or d.get("planning_status") or d.get("personnel_status") or "Pending"
    d["checked_in"] = _is_checked_in_status(d["status"])
    d["checkin_status"] = "Checked In" if d["checked_in"] else "Not Checked In"
    return d


def _person_resource_status_doc(incident_id: str, person_record: int) -> dict[str, Any] | None:
    return _resource_status_repo(incident_id).find_one({
        "entity_type": "personnel",
        "record_id": person_record,
        "deleted": {"$ne": True},
    })


def _resource_status_to_checkin(doc: dict[str, Any]) -> dict[str, Any]:
    status = doc.get("status") or "Pending"
    normalized = {
        _PERSON_RECORD: doc.get("record_id"),
        "status": status,
        "ci_status": status,
        "personnel_status": "Available" if _is_checked_in_status(status) else "Pending",
        "arrival_time": doc.get("checked_in_time") or doc.get("created_at") or doc.get("updated_at") or _utcnow(),
        "location": doc.get("location") or "ICP",
        "notes": doc.get("notes"),
        "team_id": doc.get("assignment_reference"),
        "role_on_team": None,
        "created_at": doc.get("created_at"),
        "updated_at": doc.get("updated_at"),
        "planning_status": status,
    }
    return _normalize_checkin(normalized)


def _status_log_to_history(doc: dict[str, Any]) -> list[dict[str, Any]]:
    person_record = doc.get("record_id")
    items: list[dict[str, Any]] = []
    for entry in doc.get("status_log") or []:
        status = entry.get("status")
        ts = entry.get("timestamp") or entry.get("ts") or doc.get("updated_at") or ""
        items.append({
            _PERSON_RECORD: person_record,
            "actor": entry.get("changed_by") or "",
            "event_type": "STATUS_CHANGE",
            "ts": ts,
            "payload": {"status": status},
        })
    items.sort(key=lambda row: str(row.get("ts") or ""), reverse=True)
    return items


# ---------------------------------------------------------------------------
# Master personnel lookup (used during check-in search)
# ---------------------------------------------------------------------------

@router.get("/personnel/search")
def search_personnel(
    incident_id: str,
    q: str = Query(""),
    limit: int = Query(50),
) -> list[dict[str, Any]]:
    refresh_collection_before_read(MasterCollections.PERSONNEL)
    repo = _personnel_repo()
    _ensure_record_ids(repo._col, _PERSON_RECORD)
    term = (q or "").strip().lower()
    docs = repo.find_many({}, sort=[("name", 1)])
    results = []
    for d in docs:
        if term:
            haystack = "|".join(filter(None, [
                d.get("person_id") or "",
                d.get("name") or "",
                d.get("callsign") or "",
                d.get("phone") or "",
            ])).lower()
            if term not in haystack:
                continue
        results.append(_normalize_person(d))
        if len(results) >= limit:
            break
    return results


@router.get("/personnel/{person_record}")
def get_person_identity(incident_id: str, person_record: int) -> dict[str, Any]:
    refresh_collection_before_read(MasterCollections.PERSONNEL)
    repo = _personnel_repo()
    doc = repo.find_one({_PERSON_RECORD: person_record})
    if not doc:
        raise HTTPException(status_code=404, detail="Person not found")
    return _normalize_person(doc)


# ---------------------------------------------------------------------------
# Roster filters reference data
# ---------------------------------------------------------------------------

@router.get("/roles")
def get_distinct_roles(incident_id: str) -> list[str]:
    values: list[Any] = []
    personnel_repo = _personnel_repo()
    for field in ("primary_role", "role"):
        vals = personnel_repo._col.distinct(field, {field: {"$nin": [None, ""]}})
        values.extend(vals)
    return sorted({str(v).strip() for v in values if v})


@router.get("/teams")
def get_distinct_teams(incident_id: str) -> list[dict[str, Any]]:
    repo = _teams_repo(incident_id)
    _ensure_int_ids(repo._col)
    docs = repo.find_many({}, sort=[("name", 1)])
    result = []
    for d in docs:
        tid = d.get("int_id")
        name = d.get("name") or str(tid)
        if tid is None:
            continue
        # Response key stays "team_id" for API compatibility with existing
        # clients; the value is now the team's real identifier (int_id).
        result.append({"team_id": str(tid), "team_name": name})
    return result


# ---------------------------------------------------------------------------
# Check-in roster
# ---------------------------------------------------------------------------

@router.get("/roster")
def fetch_roster(
    incident_id: str,
    q: str = Query(""),
    ci_status: str = Query(""),
    personnel_status: str = Query(""),
    role: str = Query(""),
    team: str = Query(""),
    include_no_show: bool = Query(False),
) -> list[dict[str, Any]]:
    """Return the personnel roster from resource_status (entity_type=personnel)."""
    from sarapp_db.mongo.collection_names import IncidentCollections
    from sarapp_db.mongo.database_manager import get_incident_db

    rs_col = get_incident_db(incident_id)[IncidentCollections.RESOURCE_STATUS]
    rs_query: dict[str, Any] = {"entity_type": "personnel", "deleted": {"$ne": True}}

    if not include_no_show:
        rs_query["status"] = {"$nin": ["Cancelled"]}

    rs_docs = list(rs_col.find(rs_query, sort=[("updated_at", -1)]))
    personnel_repo = _personnel_repo()
    result = []

    for d in rs_docs:
        prec = d.get("record_id")
        if prec is None:
            continue
        try:
            prec = int(prec)
        except (TypeError, ValueError):
            pass

        identity = personnel_repo.find_one({_PERSON_RECORD: prec}) if prec is not None else None
        if identity is None and prec is not None:
            identity = {_PERSON_RECORD: prec, "name": str(prec)}

        name = d.get("resource_name") or (identity or {}).get("name") or str(prec or "")
        visible_id = (identity or {}).get("person_id") or ""
        callsign = (identity or {}).get("callsign") or ""
        phone = (identity or {}).get("phone") or ""
        rank = (identity or {}).get("rank") or ""

        if q:
            t = q.strip().lower()
            haystack = "|".join(filter(None, [visible_id, name, callsign, phone])).lower()
            if t not in haystack:
                continue

        row_status = d.get("status") or "Pending"
        assigned_to = d.get("assigned_to")
        assignment_reference = d.get("assignment_reference")

        if ci_status and ci_status not in ("All", ""):
            # Map legacy check-in status values to resource_status canonical values
            _ci_map = {"CheckedIn": "Checked In"}
            canonical = _ci_map.get(ci_status, ci_status)
            if row_status != canonical:
                continue

        if role and role != "All":
            row_role = (identity or {}).get("primary_role") or (identity or {}).get("role")
            if row_role != role:
                continue

        if team and team not in ("All", "—", ""):
            if not assigned_to or team.lower() not in str(assigned_to).lower():
                continue

        is_demob = row_status == "Demobilized"
        is_not_coming = row_status == "Cancelled"

        result.append({
            _PERSON_RECORD: prec,
            "person_id": visible_id,
            "name": name,
            "rank": rank,
            "role": (identity or {}).get("primary_role") or (identity or {}).get("role"),
            "team": assigned_to or "—",
            "team_id": assignment_reference,
            "phone": phone,
            "callsign": callsign,
            "status": row_status,
            "ci_status": "CheckedIn" if row_status == "Checked In" else row_status,
            "checked_in": _is_checked_in_status(row_status),
            "updated_at": d.get("updated_at"),
            "row_class": "row-demob" if is_demob else None,
            "ui_flags": {
                "hidden_by_default": is_not_coming,
                "grayed": is_demob,
            },
        })

    result.sort(key=lambda r: (r.get("name") or "").lower())
    return result


# ---------------------------------------------------------------------------
# Check-in record CRUD
# ---------------------------------------------------------------------------

@router.get("/{person_record}")
def fetch_checkin(incident_id: str, person_record: int) -> dict[str, Any]:
    doc = _person_resource_status_doc(incident_id, person_record)
    if not doc:
        raise HTTPException(status_code=404, detail="Check-in record not found")
    return _resource_status_to_checkin(doc)


@router.put("/{person_record}")
def save_checkin(
    incident_id: str, person_record: int, body: dict[str, Any] = Body(...)
) -> dict[str, Any]:
    repo = _resource_status_repo(incident_id)
    logger.info(
        "checkin save start incident_id=%s person_record=%s body_keys=%s",
        incident_id,
        person_record,
        sorted(body.keys()),
    )
    body.pop("_id", None)
    body[_PERSON_RECORD] = person_record

    if body.get("team_id") in ("—", ""):
        body["team_id"] = None

    existing = _person_resource_status_doc(incident_id, person_record)
    status = body.get("status") or body.get("ci_status") or body.get("planning_status") or "Pending"
    changed_by = str(body.get("changed_by") or "Check-In")
    now = _utcnow()
    resource_doc = {
        "entity_type": "personnel",
        "record_id": person_record,
        "resource_id": str(person_record),
        "resource_name": str(person_record),
        "resource_type": "Personnel",
        "status": status,
        "assigned_to": body.get("team_id"),
        "assignment_reference": body.get("team_id"),
        "location": body.get("location"),
        "notes": body.get("notes"),
        "checked_in_time": body.get("arrival_time"),
        "updated_at": now,
    }
    if existing:
        logger.info(
            "checkin save updating incident_id=%s person_record=%s existing_id=%s",
            incident_id,
            person_record,
            existing.get("_id"),
        )
        updates = dict(resource_doc)
        if status != existing.get("status"):
            repo.apply_update(
                existing["_id"],
                {
                    "$set": updates,
                    "$push": {"status_log": {"status": status, "timestamp": now, "changed_by": changed_by}},
                },
            )
        else:
            repo.update_one(existing["_id"], updates)
        doc = repo.find_by_id(existing["_id"])
    else:
        logger.info(
            "checkin save inserting incident_id=%s person_record=%s",
            incident_id,
            person_record,
        )
        resource_doc["created_at"] = now
        resource_doc["status_log"] = [{"status": status, "timestamp": now, "changed_by": changed_by}]
        doc = repo.insert_one(resource_doc)

    # Mirror contact fields back to master personnel and keep incident_personnel in sync.
    try:
        personnel_repo = _personnel_repo()
        ident = personnel_repo.find_one({_PERSON_RECORD: person_record})
        if ident:
            if ident.get("name"):
                repo.update_one(doc["_id"], {"resource_name": ident["name"], "resource_id": ident.get("person_id") or str(person_record)})
                doc = repo.find_by_id(doc["_id"])
            updates: dict[str, Any] = {}
            if body.get("incident_phone"):
                updates["phone"] = body["incident_phone"]
            if body.get("incident_callsign"):
                updates["callsign"] = body["incident_callsign"]
            if body.get("role_on_team"):
                updates["primary_role"] = body["role_on_team"]

            today = _utcnow()[:10]
            history = ident.get("incident_history") or []
            if not any(h.get("incident_id") == incident_id and h.get("date") == today for h in history):
                updates["incident_history"] = history + [{"incident_id": incident_id, "date": today}]

            if updates:
                personnel_repo.update_one(ident["_id"], updates)
                logger.info(
                    "checkin save mirrored personnel fields incident_id=%s person_record=%s update_keys=%s",
                    incident_id,
                    person_record,
                    sorted(updates.keys()),
                )

            from sarapp_db.mongo.master_link import build_master_link
            from sarapp_db.mongo.server_identity import get_server_id

            incident_personnel_repo = _incident_personnel_repo(incident_id)
            copy_fields = {
                "incident_id": incident_id,
                "name": ident.get("name"),
                "rank": ident.get("rank"),
                "callsign": updates.get("callsign", ident.get("callsign")),
                "role": updates.get("primary_role", ident.get("primary_role") or ident.get("role")),
                "phone": updates.get("phone", ident.get("phone")),
                "email": ident.get("email"),
                "organization": ident.get("organization"),
                "person_id": ident.get("person_id") or "",
                "is_medic": bool(ident.get("is_medic", False)),
            }
            existing_incident_personnel = incident_personnel_repo.find_one({_PERSON_RECORD: person_record})
            existing_link = (existing_incident_personnel or {}).get("master_link")
            if existing_link is None:
                copy_fields["master_link"] = build_master_link(
                    master_collection="personnel",
                    master_id=ident["_id"],
                    master_server_origin=get_server_id(),
                )
            incident_personnel_repo.upsert_one({_PERSON_RECORD: person_record}, copy_fields)
            logger.info(
                "checkin save upserted incident_personnel incident_id=%s person_record=%s",
                incident_id,
                person_record,
            )
    except Exception:
        logger.exception(
            "checkin save mirror failed incident_id=%s person_record=%s",
            incident_id,
            person_record,
        )
        pass

    logger.info(
        "checkin save complete incident_id=%s person_record=%s doc_keys=%s",
        incident_id,
        person_record,
        sorted(doc.keys()) if isinstance(doc, dict) else None,
    )
    return _resource_status_to_checkin(doc)


# ---------------------------------------------------------------------------
# Team check-in / disband (ICS-211 workflow)
# ---------------------------------------------------------------------------

def _find_team_by_int_id(teams_repo: "TeamsRepository", team_id: str) -> dict[str, Any]:
    """Resolve the `{team_id}` path segment (the team's int_id) to its document.

    The path segment is still named `team_id` for URL-compatibility with
    existing callers, but teams are identified by `int_id` — see the
    field-dashboard/team-id consolidation notes.
    """
    _ensure_int_ids(teams_repo._col)
    try:
        int_id = int(team_id)
    except (TypeError, ValueError):
        raise HTTPException(status_code=404, detail="Team not found") from None
    team_doc = teams_repo.find_one({"int_id": int_id})
    if not team_doc:
        raise HTTPException(status_code=404, detail="Team not found")
    return team_doc


@router.post("/teams/{team_id}/checkin")
def team_checkin(
    incident_id: str, team_id: str, body: dict[str, Any] = Body(...)
) -> dict[str, Any]:
    """Check in a team and optionally its assets."""
    teams_repo = _teams_repo(incident_id)
    team_doc = _find_team_by_int_id(teams_repo, team_id)

    now = _utcnow()
    keep_together = body.get("keep_together", True)
    checked_in_by = body.get("checked_in_by")
    checkin_notes = body.get("checkin_notes")
    bulk_checkin_id = body.get("bulk_checkin_id")

    status = body.get("status") or (
        "Assigned"
        if any(team_doc.get(field) not in (None, "", [], {}) for field in ("current_task_id", "operational_unit_id", "assignment"))
        else "Available"
    )
    updates: dict[str, Any] = {
        "status": status,
        "checked_in_at": now,
        "checked_in_by": checked_in_by,
    }
    if checkin_notes:
        updates["checkin_notes"] = checkin_notes
    if bulk_checkin_id:
        updates["bulk_checkin_id"] = bulk_checkin_id

    if not keep_together:
        updates["disbanded"] = True
        updates["disbanded_at"] = now
        updates["disbanded_by"] = checked_in_by
    teams_repo.update_one(team_doc["_id"], updates)

    updated = teams_repo.find_by_id(team_doc["_id"])
    updated.pop("_id", None)
    return updated


@router.post("/teams/{team_id}/disband")
def team_disband(
    incident_id: str, team_id: str, body: dict[str, Any] = Body(...)
) -> dict[str, Any]:
    """Disband a team (separate from check-in)."""
    teams_repo = _teams_repo(incident_id)
    team_doc = _find_team_by_int_id(teams_repo, team_id)

    now = _utcnow()
    disbanded_by = body.get("disbanded_by")

    updates = {
        "disbanded": True,
        "disbanded_at": now,
        "disbanded_by": disbanded_by,
    }
    teams_repo.update_one(team_doc["_id"], updates)

    updated = teams_repo.find_by_id(team_doc["_id"])
    updated.pop("_id", None)
    return updated


@router.get("/teams/checked-state")
def list_teams_by_checkin_state(
    incident_id: str,
    checked_in: bool = Query(False),
    include_disbanded: bool = Query(False),
) -> list[dict[str, Any]]:
    repo = _teams_repo(incident_id)
    _ensure_int_ids(repo._col)
    query: dict[str, Any] = {}
    if checked_in:
        query["status"] = {"$in": sorted(DERIVED_CHECKED_IN_STATUSES)}
    else:
        query["status"] = {"$nin": sorted(DERIVED_CHECKED_IN_STATUSES)}
    if not include_disbanded:
        query["disbanded"] = {"$ne": True}
    docs = repo.find_many(query, sort=[("name", 1)])
    result = []
    for d in docs:
        d.pop("_id", None)
        d["checked_in"] = _is_checked_in_status(d.get("status"))
        d["disbanded"] = bool(d.get("disbanded", False))
        result.append(d)
    return result


# ---------------------------------------------------------------------------
# Planning statuses
# ---------------------------------------------------------------------------

@router.get("/planning-statuses")
def list_planning_status_resources(
    incident_id: str,
    status: str = Query(""),
) -> list[dict[str, Any]]:
    repo = _resource_status_repo(incident_id)
    planning_stati = ["Requested", "Ordered", "Enroute", "Available", "Assigned", "Cancelled", "Pending", "Staged"]
    clause: dict[str, Any] = {"$in": planning_stati}
    if status and status in planning_stati:
        clause = status
    query: dict[str, Any] = {"entity_type": "personnel", "status": clause, "deleted": {"$ne": True}}
    docs = repo.find_many(query, sort=[("updated_at", -1)])
    result = []
    for d in docs:
        result.append(_resource_status_to_checkin(d))
    return result


@router.patch("/{person_record}")
def patch_checkin(
    incident_id: str, person_record: int, body: dict[str, Any] = Body(...)
) -> dict[str, Any]:
    repo = _resource_status_repo(incident_id)
    existing = _person_resource_status_doc(incident_id, person_record)
    if not existing:
        raise HTTPException(status_code=404, detail="Check-in record not found")
    patch = {k: v for k, v in body.items() if k not in ("_id", _PERSON_RECORD)}
    if not patch:
        raise HTTPException(status_code=400, detail="No updatable fields provided")
    updates: dict[str, Any] = {"updated_at": _utcnow()}
    field_map = {
        "status": "status",
        "ci_status": "status",
        "planning_status": "status",
        "arrival_time": "checked_in_time",
        "location": "location",
        "notes": "notes",
        "team_id": "assignment_reference",
    }
    for src, dst in field_map.items():
        if src in patch:
            updates[dst] = patch[src]
    repo.update_one(existing["_id"], updates)
    doc = repo.find_by_id(existing["_id"])
    return _resource_status_to_checkin(doc)


@router.patch("/{person_record}/status")
def patch_checkin_status(
    incident_id: str, person_record: int, body: dict[str, Any] = Body(...)
) -> dict[str, Any]:
    repo = _resource_status_repo(incident_id)
    logger.info(
        "checkin status patch start incident_id=%s person_record=%s body_keys=%s",
        incident_id,
        person_record,
        sorted(body.keys()),
    )
    existing = _person_resource_status_doc(incident_id, person_record)
    if not existing:
        raise HTTPException(status_code=404, detail="Check-in record not found")

    patch: dict[str, Any] = {}
    if "status" in body:
        patch["status"] = body["status"]
    elif "ci_status" in body:
        patch["status"] = body["ci_status"]
    elif "planning_status" in body:
        patch["status"] = body["planning_status"]

    if not patch:
        raise HTTPException(status_code=400, detail="No updatable fields provided")

    now = _utcnow()
    patch["updated_at"] = now
    repo.apply_update(
        existing["_id"],
        {
            "$set": patch,
            "$push": {"status_log": {"status": patch["status"], "timestamp": now, "changed_by": "Check-In"}},
        },
    )
    doc = repo.find_by_id(existing["_id"])

    if patch.get("status") == "Demobilized":
        # Auto-stop location tracking the moment a tracking person leaves
        # field-active status, without waiting for the mobile device to say
        # so (IC staff may demobilize someone while their phone is still
        # pinging). Same "clear, don't fall back to another member" behavior
        # as the mobile-initiated stop endpoint — see mobile_location.py.
        teams_repo = _teams_repo(incident_id)
        team_doc = teams_repo.find_one({"current_location_person_record": person_record})
        if team_doc:
            teams_repo.update_one(
                team_doc["_id"],
                {
                    "current_location_lat": None,
                    "current_location_lon": None,
                    "current_location_updated_at": None,
                    "current_location_person_record": None,
                },
            )

    logger.info(
        "checkin status patch complete incident_id=%s person_record=%s status=%s",
        incident_id,
        person_record,
        patch.get("status"),
    )
    return _resource_status_to_checkin(doc)


# ---------------------------------------------------------------------------
# History
# ---------------------------------------------------------------------------

@router.post("/history")
def log_history(
    incident_id: str, body: dict[str, Any] = Body(...)
) -> dict[str, Any]:
    person_record = body.get(_PERSON_RECORD)
    if person_record is None:
        raise HTTPException(status_code=400, detail="person_record is required")
    person_record = int(person_record)
    repo = _resource_status_repo(incident_id)
    doc = _person_resource_status_doc(incident_id, person_record)
    if not doc:
        raise HTTPException(status_code=404, detail="Check-in record not found")
    entry = {
        "status": (body.get("payload") or {}).get("status") or doc.get("status") or "Pending",
        "timestamp": body.get("ts") or _utcnow(),
        "changed_by": body.get("actor") or "",
        "event_type": body.get("event_type") or "NOTE",
        "payload": body.get("payload") or {},
    }
    repo.apply_update(doc["_id"], {"$push": {"status_log": entry}, "$set": {"updated_at": entry["timestamp"]}})
    return {
        _PERSON_RECORD: person_record,
        "actor": entry["changed_by"],
        "event_type": entry["event_type"],
        "ts": entry["timestamp"],
        "payload": entry["payload"],
    }


@router.get("/history/{person_record}")
def list_history(incident_id: str, person_record: int) -> list[dict[str, Any]]:
    doc = _person_resource_status_doc(incident_id, person_record)
    if not doc:
        return []
    return _status_log_to_history(doc)


# ---------------------------------------------------------------------------
# Resource Package check-in integration (Stage 4)
#
# When a person/vehicle/other resource checks in, look up standing
# associations/packages involving it and show which other expected
# package/associated resources haven't checked in yet, let the operator
# confirm which actually arrived (with substitution/omission), check in
# only the confirmed ones, and avoid duplicate check-in. Absent package
# members are never auto-checked-in.
# ---------------------------------------------------------------------------

_PACKAGE_CHECKED_IN_STATUSES = DERIVED_CHECKED_IN_STATUSES


class PackageActivationsRepository(BaseRepository):
    collection_name = IncidentCollections.PACKAGE_ACTIVATIONS


def _package_activations_repo(incident_id: str) -> PackageActivationsRepository:
    return PackageActivationsRepository(get_incident_db(incident_id))


def _package_entity_type(resource_type: str) -> str:
    return resource_type


def _resource_status_doc(incident_id: str, resource_type: str, resource_id: int) -> dict[str, Any] | None:
    return _resource_status_repo(incident_id).find_one(
        {"entity_type": _package_entity_type(resource_type), "record_id": resource_id}
    )


def _member_status(incident_id: str, member: dict[str, Any], master_db) -> dict[str, Any]:
    from sarapp_db.mongo.resource_kinds import find_resource, resource_display_name

    resource_type = member.get("resource_type", "")
    resource_id = int(member.get("resource_id") or 0)
    master_doc = find_resource(master_db, resource_type, resource_id)
    label = resource_display_name(master_doc, resource_type) or str(resource_id)
    rs_doc = _resource_status_doc(incident_id, resource_type, resource_id)
    status = (rs_doc or {}).get("status")
    checked_in = str(status or "") in _PACKAGE_CHECKED_IN_STATUSES
    return {
        "resource_type": resource_type,
        "resource_id": resource_id,
        "label": label,
        "membership": member.get("membership", "fixed"),
        "role": member.get("role", ""),
        "checked_in": checked_in,
        "status": status,
        "committed_to_team": status == "Assigned" and bool((rs_doc or {}).get("assignment_reference")),
        "unavailable": status in ("Out of Service", "Unavailable", "Cancelled"),
    }


def _package_status_payload(incident_id: str, package_doc: dict[str, Any], master_db) -> dict[str, Any]:
    members = [_member_status(incident_id, m, master_db) for m in (package_doc.get("resources") or [])]
    return {
        "package_id": package_doc.get("_id"),
        "package_name": package_doc.get("name", ""),
        "default_team_designation": package_doc.get("default_team_designation", ""),
        "members": members,
        "checked_in_count": sum(1 for m in members if m["checked_in"]),
        "total_count": len(members),
    }


def _packages_repo():
    from sarapp_db.api.routers.resource_packages import ResourcePackagesRepository

    return ResourcePackagesRepository(get_master_db())


@router.get("/package-suggestions/{resource_type}/{resource_id}")
def package_suggestions(incident_id: str, resource_type: str, resource_id: int) -> list[dict[str, Any]]:
    """Standing packages involving this resource, each annotated with which
    members have/haven't checked in yet at this incident."""
    repo = _packages_repo()
    docs = repo.find_many(
        {
            "is_active": True,
            "resources": {"$elemMatch": {"resource_type": resource_type, "resource_id": resource_id}},
        },
        sort=[("name", 1)],
    )
    return [_package_status_payload(incident_id, d, repo._db) for d in docs]


@router.get("/packages/{package_id}/status")
def package_status(incident_id: str, package_id: str) -> dict[str, Any]:
    """Per-member checked-in status for one package, independent of any
    single triggering resource (used by Team Builder's "Add from Package")."""
    repo = _packages_repo()
    doc = repo.find_by_id(package_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="Resource package not found")
    return _package_status_payload(incident_id, doc, repo._db)


def _check_in_one(incident_id: str, resource_type: str, resource_id: int, *, activated_by: str) -> None:
    """Check in a single resource, reusing the same idempotent (no-duplicate)
    logic each resource kind's own check-in endpoint already uses."""
    if resource_type == "personnel":
        existing = _person_resource_status_doc(incident_id, resource_id)
        if existing is not None and str(existing.get("status") or "") in _PACKAGE_CHECKED_IN_STATUSES:
            return  # already checked in -- never duplicate the record
        save_checkin(incident_id, resource_id, {"status": "Checked In", "arrival_time": _utcnow()})
        return

    from sarapp_db.api.routers.incident_resources import check_in_resource

    existing = _resource_status_doc(incident_id, resource_type, resource_id)
    if existing is not None and str(existing.get("status") or "") in _PACKAGE_CHECKED_IN_STATUSES:
        return  # already checked in -- never duplicate the record
    check_in_resource(incident_id, resource_type, str(resource_id), {"changed_by": activated_by})


class PackageActivationMember(dict):
    """Typed alias kept as a plain dict -- see ActivatePackageRequest."""


@router.post("/packages/{package_id}/activate", status_code=201)
def activate_package(
    incident_id: str, package_id: str, body: dict[str, Any] = Body(...)
) -> dict[str, Any]:
    """Confirm which of a package's members actually arrived, with optional
    substitutions and omissions, and check in only the confirmed set.

    Body:
        confirmed: [{resource_type, resource_id}, ...]  -- original package
            members the operator confirms arrived as-is.
        substitutions: [{original: {resource_type, resource_id},
                          substitute: {resource_type, resource_id}}, ...]
        omitted: [{resource_type, resource_id}, ...]  -- original package
            members the operator confirms did NOT arrive. Never checked in.
        activated_by: str
    """
    repo = _packages_repo()
    package_doc = repo.find_by_id(package_id)
    if package_doc is None:
        raise HTTPException(status_code=404, detail="Resource package not found")

    activated_by = str(body.get("activated_by") or "")
    confirmed = body.get("confirmed") or []
    substitutions = body.get("substitutions") or []
    omitted = body.get("omitted") or []

    for member in confirmed:
        _check_in_one(incident_id, member["resource_type"], int(member["resource_id"]), activated_by=activated_by)
    for sub in substitutions:
        substitute = sub["substitute"]
        _check_in_one(incident_id, substitute["resource_type"], int(substitute["resource_id"]), activated_by=activated_by)

    now = _utcnow()
    activation_doc = {
        "incident_id": incident_id,
        "package_id": package_id,
        "package_name": package_doc.get("name", ""),
        "activated_at": now,
        "activated_by": activated_by,
        "confirmed_members": confirmed,
        "substitutions": substitutions,
        "omitted_members": omitted,
    }
    saved = _package_activations_repo(incident_id).insert_one(activation_doc)
    saved.pop("_id", None)
    return saved


@router.get("/packages/activations")
def list_package_activations(incident_id: str) -> list[dict[str, Any]]:
    docs = _package_activations_repo(incident_id).find_many({}, sort=[("activated_at", -1)])
    for d in docs:
        d.pop("_id", None)
    return docs
