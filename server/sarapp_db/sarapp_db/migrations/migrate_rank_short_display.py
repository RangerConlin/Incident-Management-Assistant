"""Collapse stored "<code> - <name>" rank text down to the short code.

The personnel editor used to store a rank combobox's display text verbatim,
so a rank catalog entry with no ``short_display`` set produced values like
"CPT - Captain" on the person's ``rank`` field. The editor now stores just
the short code/display in that case; this migration rewrites existing
personnel and incident-personnel records to match.

Run with ``SARAPP_MONGO_URI`` set in the environment::

    python -m sarapp_db.migrations.migrate_rank_short_display --dry-run
"""
from __future__ import annotations

import argparse
import logging
import re
import sys

from sarapp_db.mongo.collection_names import IncidentCollections, MasterCollections
from sarapp_db.mongo.database_manager import get_client
from sarapp_db.mongo.repository import BaseRepository

logging.basicConfig(level=logging.INFO, format="%(levelname)s  %(message)s")
log = logging.getLogger(__name__)

_CODE_NAME_PATTERN = re.compile(r"^(?P<code>\S+)\s+-\s+(?P<name>.+)$")


class PersonnelRepository(BaseRepository):
    collection_name = MasterCollections.PERSONNEL
    soft_deletes = False


class IncidentPersonnelRepository(BaseRepository):
    collection_name = IncidentCollections.INCIDENT_PERSONNEL
    soft_deletes = False


def _shortened_rank(value: str) -> str | None:
    match = _CODE_NAME_PATTERN.match(value.strip())
    if not match:
        return None
    return match.group("code")


def _migrate_collection(repo: BaseRepository, dry_run: bool) -> int:
    changed = 0
    for doc in repo.find_many({}):
        rank = str(doc.get("rank") or "")
        shortened = _shortened_rank(rank)
        if shortened is None or shortened == rank:
            continue
        changed += 1
        if not dry_run:
            repo.apply_update(doc["_id"], {"$set": {"rank": shortened}})
    return changed


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    try:
        client = get_client()
    except Exception as exc:
        log.error("Unable to connect to MongoDB: %s", exc)
        sys.exit(1)

    totals = {"personnel_converted": 0, "incident_personnel_converted": 0}
    totals["personnel_converted"] = _migrate_collection(
        PersonnelRepository(client["sarapp_master"]), args.dry_run
    )
    for name in client.list_database_names():
        if not name.startswith("sarapp_incident_"):
            continue
        totals["incident_personnel_converted"] += _migrate_collection(
            IncidentPersonnelRepository(client[name]), args.dry_run
        )
    log.info("Rank migration complete%s: %s", " (dry run)" if args.dry_run else "", totals)


if __name__ == "__main__":
    main()
