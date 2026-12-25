"""Adding someone to a team or an ICS org position must be reflected on the
Check-In page — the roster is driven entirely by `resource_status`
(`checkin.py`'s `fetch_roster`), so `operations.py` and `incident_org.py`
must sync it via `sarapp_db.services.resource_status_sync` instead of only
writing their own collections.
"""
from __future__ import annotations

import sys, pathlib
sys.path.append(str(pathlib.Path(__file__).resolve().parents[4]))

import os
os.environ.setdefault("SARAPP_MONGO_URI", "mongodb://localhost:27017")

from fastapi.testclient import TestClient

from sarapp_db.api.app import create_app
from sarapp_db.mongo.database_manager import get_incident_db, get_master_db


INCIDENT_ID = "TEST_RESOURCE_STATUS_SYNC"
PERSON_RECORD = 90001


def _reset():
    incident_db = get_incident_db(INCIDENT_ID)
    incident_db["teams"].delete_many({})
    incident_db["resource_status"].delete_many({})
    incident_db["incident_org_positions"].delete_many({})
    master_db = get_master_db()
    master_db["personnel"].delete_many({"person_record": PERSON_RECORD})
    master_db["personnel"].insert_one({
        "person_record": PERSON_RECORD,
        "person_id": "P-SYNC-1",
        "name": "Sync Testerson",
        "rank": "Capt",
    })


def _resource_status_row(incident_id: str, person_record: int) -> dict | None:
    return get_incident_db(incident_id)["resource_status"].find_one({
        "entity_type": "personnel",
        "record_id": person_record,
    })


def test_adding_team_member_checks_them_into_roster():
    _reset()
    app = create_app()
    with TestClient(app) as client:
        create_res = client.post(
            f"/api/incidents/{INCIDENT_ID}/operations/teams",
            json={"name": "GT-1 Alpha", "team_type": "GT"},
        )
        assert create_res.status_code == 201, create_res.text
        team_id = create_res.json()["int_id"]

        update_res = client.patch(
            f"/api/incidents/{INCIDENT_ID}/operations/teams/{team_id}",
            json={"member_person_records": [PERSON_RECORD]},
        )
        assert update_res.status_code == 200, update_res.text

    row = _resource_status_row(INCIDENT_ID, PERSON_RECORD)
    assert row is not None
    assert row["status"] == "Assigned"
    assert row["assigned_to"] == "GT-1 Alpha"
    # The stable id, not just the display name, must be cached so a later
    # team rename can't desync who is matched to this assignment.
    assert row["assignment_reference"] == team_id

    roster_res = TestClient(app).get(f"/api/incidents/{INCIDENT_ID}/checkin/roster")
    roster = next(r for r in roster_res.json() if r["person_record"] == PERSON_RECORD)
    assert roster["status"] == "Assigned"
    assert roster["team"] == "GT-1 Alpha"
    assert roster["team_id"] == team_id

    _reset()


def test_renaming_team_resyncs_existing_members_display_label():
    """A rename alone (no member_person_records in the PATCH body) must not
    leave existing members' cached `assigned_to` pointing at the old name —
    see operations.py's `update_team`: the add/remove diff only touches
    members that changed, so a plain rename needs its own resync path.
    """
    _reset()
    app = create_app()
    with TestClient(app) as client:
        create_res = client.post(
            f"/api/incidents/{INCIDENT_ID}/operations/teams",
            json={
                "name": "GT-1 Alpha",
                "team_type": "GT",
                "member_person_records": [PERSON_RECORD],
            },
        )
        team_id = create_res.json()["int_id"]

        rename_res = client.patch(
            f"/api/incidents/{INCIDENT_ID}/operations/teams/{team_id}",
            json={"name": "GT-1 Renamed"},
        )
        assert rename_res.status_code == 200, rename_res.text

    row = _resource_status_row(INCIDENT_ID, PERSON_RECORD)
    assert row is not None
    assert row["assigned_to"] == "GT-1 Renamed"
    assert row["assignment_reference"] == team_id

    roster_res = TestClient(app).get(f"/api/incidents/{INCIDENT_ID}/checkin/roster")
    roster = next(r for r in roster_res.json() if r["person_record"] == PERSON_RECORD)
    assert roster["team"] == "GT-1 Renamed"
    assert roster["team_id"] == team_id

    _reset()


def test_removing_team_member_clears_team_and_marks_available():
    _reset()
    app = create_app()
    with TestClient(app) as client:
        create_res = client.post(
            f"/api/incidents/{INCIDENT_ID}/operations/teams",
            json={"name": "GT-2 Bravo", "team_type": "GT", "member_person_records": [PERSON_RECORD]},
        )
        team_id = create_res.json()["int_id"]

        remove_res = client.patch(
            f"/api/incidents/{INCIDENT_ID}/operations/teams/{team_id}",
            json={"member_person_records": []},
        )
        assert remove_res.status_code == 200, remove_res.text

    row = _resource_status_row(INCIDENT_ID, PERSON_RECORD)
    assert row is not None
    assert row["assigned_to"] is None
    assert row["status"] == "Available"

    _reset()


def test_removing_team_member_does_not_undo_demobilized_status():
    _reset()
    app = create_app()
    with TestClient(app) as client:
        create_res = client.post(
            f"/api/incidents/{INCIDENT_ID}/operations/teams",
            json={"name": "GT-3 Charlie", "team_type": "GT", "member_person_records": [PERSON_RECORD]},
        )
        team_id = create_res.json()["int_id"]

        client.put(
            f"/api/incidents/{INCIDENT_ID}/checkin/{PERSON_RECORD}",
            json={"status": "Demobilized"},
        )

        remove_res = client.patch(
            f"/api/incidents/{INCIDENT_ID}/operations/teams/{team_id}",
            json={"member_person_records": []},
        )
        assert remove_res.status_code == 200, remove_res.text

    row = _resource_status_row(INCIDENT_ID, PERSON_RECORD)
    assert row is not None
    assert row["status"] == "Demobilized"

    _reset()


def test_org_position_assignment_checks_person_in():
    _reset()
    app = create_app()
    with TestClient(app) as client:
        position_res = client.post(
            f"/api/incidents/{INCIDENT_ID}/org/positions",
            json={"title": "Safety Officer", "classification": "section"},
        )
        assert position_res.status_code == 201, position_res.text
        position_id = position_res.json()["position_id"]

        assign_res = client.post(
            f"/api/incidents/{INCIDENT_ID}/org/assignments",
            json={"position_id": position_id, "person_record": PERSON_RECORD, "assignment_type": "primary"},
        )
        assert assign_res.status_code == 201, assign_res.text

    row = _resource_status_row(INCIDENT_ID, PERSON_RECORD)
    assert row is not None
    assert row["status"] == "Assigned"

    _reset()


def test_ending_org_position_assignment_marks_available():
    _reset()
    app = create_app()
    with TestClient(app) as client:
        position_res = client.post(
            f"/api/incidents/{INCIDENT_ID}/org/positions",
            json={"title": "Safety Officer", "classification": "section"},
        )
        position_id = position_res.json()["position_id"]

        assign_res = client.post(
            f"/api/incidents/{INCIDENT_ID}/org/assignments",
            json={"position_id": position_id, "person_record": PERSON_RECORD, "assignment_type": "primary"},
        )
        assignment_id = assign_res.json()["assignment_id"]

        end_res = client.patch(f"/api/incidents/{INCIDENT_ID}/org/assignments/{assignment_id}/end", json={})
        assert end_res.status_code == 200, end_res.text

    row = _resource_status_row(INCIDENT_ID, PERSON_RECORD)
    assert row is not None
    assert row["status"] == "Available"

    _reset()
