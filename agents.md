# AGENTS

## Overview
- Incident-Management-Assistant is a desktop-first incident management suite built with **PySide6**.
- Python modules in `modules/` provide UI panels, FastAPI routers, and repository-based persistence.
- `apps/desktop/sarapp_desktop/main.py` boots the Qt app, builds the menu tree, and loads ADS docks/widgets.
- Domain data lives in `data/`. Active backend is **MongoDB** via the `sarapp_db` package in `server/sarapp_db/sarapp_db/`.
- The shared FastAPI app lives in `server/sarapp_db/sarapp_db/api/app.py` and is served by the LAN server, cloud server, and built-in offline server runtimes.
- Legacy SQLite files and repositories still exist for modules and utilities that have not fully cut over yet; if you encounter any of these, flag them for migration and deletion.
- Tests live in `tests/` and `modules/**/tests` using `pytest`.
- Master product roadmap: `docs/archive/design-documents/designplan.md`.
- Use **"incident"** everywhere, never "mission".
- Do not create new git branches or forks without being instructed to.
- Do not start or restart the mobile emulator without specific instructions to
- Versioning is tracked per deployable component, not per file. The versioned components are the desktop client, LAN server, cloud server, cloud router, and web client. Start each at `0.0.1` when versioning is introduced, and increment the affected component version with each commit/change that modifies that component. The mobile app is exempt from per-change version-code increments: update its version code only when packaging a mobile build. Each program/app must display its current component version somewhere in its footer/status area.

## Hard Rules
- No new QML files. Treat existing QML-facing bridges/docstrings as legacy compatibility unless explicitly asked to remove or migrate them.
- No `backend/` directory. Files belong under the existing root/module structure such as `modules/`, `services/`, `server/`, or `data/` as appropriate.
- `services/cloud_server/` is the hosted VPS/container server. It runs the same shared `sarapp_db` FastAPI app as the LAN server, connects to its own MongoDB container, and exposes the app under the existing connect-code URL shape (`/r/<code>/...`) so clients do not distinguish LAN vs cloud. Keep incident/master router, schema, and database changes in `server/sarapp_db/sarapp_db/`; `services/cloud_server/` only owns hosted packaging, connect-code path handling, and the per-server dashboard. `services/cloud_router/` is the separate reverse-tunnel proxy that cloud servers and LAN servers each register with; it owns the public `/r/<code>/...` URL — do not merge its tunnel/proxy code with `services/cloud_server/`. Unlike `services/cloud_router/`, `services/cloud_server/` owns incident/system data for its hosted server. `services/cloud_router/` also optionally owns an embedded central master-catalog database (`services/cloud_router/master_db/`, see below) — the one exception to "no database in cloud_router." See `docs/archive/design-documents/Instructions/cloud_router_architecture.md`.
- Database framework belongs under `data/`, not `core/`.
- Never create demo/fake data unless instructed; only migrate or use data that already exists.
- Do not add backward-compatibility shims, alias fields, or legacy fallback reads/writes in production code. If a data shape change needs help, use a one-time conversion/migration script to rewrite existing data into the new canonical format, then keep the app code on the canonical shape only.
- Never wire MongoDB directly into the UI. Architecture is UI -> API server -> MongoDB.
- `SARAPP_MONGO_URI` is never hardcoded; read it from the environment only.
- All incident-database writes go through a `sarapp_db.mongo.repository.BaseRepository` subclass. Routers must never call `insert_one`/`update_one`/`delete_one` directly on a raw collection.
- Delivered-notification storage and desktop/mobile delivery is shared infrastructure owned by `sarapp_db.services.notification_service` (`emit_notification`) and `sarapp_db.services.trigger_engine`, not by any single feature module. Any module that needs to notify someone (safety, logistics, comms, planned events, etc.) calls `emit_notification` and never adds its own notification collection, model, or CRUD endpoint — see `docs/archive/design-documents/Instructions/planned_events_phase0_audit.md` §1.6 item 1 for the decision history.
- All tables must support user-resizable columns and show a clear outer border around the selected row; follow `docs/archive/design-documents/Instructions/tabledesign.md` when creating or modifying tables.
- User-facing timestamps must be human readable and must not display precision smaller than seconds; trim milliseconds, microseconds, and nanoseconds from UI text.
- Never hardcode colors (hex strings, `QColor(r, g, b[, a])`, etc.) in widget/panel code. Every color, including conditional/status row tints, badge chips, and legend swatches, must be defined in `styles/profiles/dark.py` and `styles/profiles/light.py` and consumed through an accessor in `styles/styles.py` (re-exported via `utils/styles.py`), following the existing `TEAM_STATUS`/`RESOURCE_STATUS`/`TASK_STATUS`/`INTEL_*` dict patterns. Widgets that recolor based on domain status must call `subscribe_theme` so they repaint on theme switch instead of only at construction time.

## Directory Orientation
- `bridge/`: QObject bridges. Keep slots/signals friendly for widget bindings.
- `modules/`: Functional areas. Follow the local structure already established in each module.
- `notifications/`, `panels/`, `ui/`, `ui_bootstrap/`: Shared widgets, dialogs, and bootstrap code.
- `styles/`, `utils/styles.py`: Shared palette and styling helpers.
- `utils/`: App state, logging, filesystem, theme, and incident context. Extend instead of duplicating.
- `server/sarapp_db/sarapp_db/`: Installable MongoDB package with collection constants, indexes, database manager, and API routers.
- `server/sarapp_db/sarapp_db/export_import/`: Universal incident export/import package format (zip of collections + GridFS attachments) used by the `incident_transfer` router to move a whole incident between servers as a file.
- `server/`: Built-in offline server runtime used by the desktop client.
- `services/lan_server/`: Standalone LAN server runtime and console tooling.
- `services/cloud_server/`: Hosted Docker/Traefik cloud server wrapper, per-server dashboard, and Mongo backup import/export tooling. Dials out to and registers with `services/cloud_router/`, the same way a LAN server does.
- `services/cloud_router/`: Reverse-tunnel proxy. Owns the public `/r/<CONNECT_CODE>/...` URL and forwards traffic to whichever LAN/cloud server has registered that connect code. No incident data, no shared files/imports with `services/cloud_server/`. Also optionally owns an embedded central master-catalog database (`services/cloud_router/master_db/`, see above) — the one exception to "no database."
- `apps/web/`: React/Vite SPA, a full-CRUD browser clone of the desktop app built module by module (see `docs/archive/design-documents/Instructions/product_structure.md` "Client Surfaces"). The one place in this repo with Node/JS tooling — has its own `AGENTS.md`, which also documents the pattern each new module follows. Talks to the same shared FastAPI app as every other client; no separate backend. Its build (`apps/web/dist`) is served by `create_app()` at `/app` when present.

## Coding Defaults
- Target Python 3.11.
- Use PEP 8, type hints, dataclasses where they fit, logging, and repository/service boundaries.
- Prefer PySide6 widgets for UI work and open panels through established factories so ADS behavior stays consistent.
- UI code uses `utils/api_client.py`; do not add direct DB access to widgets or bridges.
- The shared FastAPI surface is `server/sarapp_db/sarapp_db/api/app.py`; keep architecture notes and new server-facing work aligned with that entry point.
- When touching incident/master routers under `server/sarapp_db/sarapp_db/api/routers/`, do not duplicate them under `services/cloud_server/`; the cloud server imports the shared app from `server/sarapp_db/sarapp_db/api/app.py`.

## Testing Expectations
- Run or update relevant `pytest` coverage with each code change.
- Use `QT_QPA_PLATFORM=offscreen` for CI/headless Qt runs.
- Stub `CHECKIN_DATA_DIR` when tests need isolated data paths.
- If tests repeatedly fail with the same error that is related to the environment and not the code, stop running the tests and flag it.

## Instruction Index
- Shared GitHub project management and AI handoff workflow: `docs/archive/design-documents/Instructions/github_project_management.md`.
- Backlog / queued follow-up work: `backlog.md`
- Legacy compatibility candidates (unverified, may be dead): `docs/archive/design-documents/legacycode.md`
- Active compatibility shims (confirmed still live, pending caller migration): `docs/archive/design-documents/activeshims.md`
- Table UI standards: `docs/archive/design-documents/Instructions/tabledesign.md`
- Database architecture and incident context: `docs/archive/design-documents/Instructions/database_architecture.md`
- API/router rules and mirroring requirements: `docs/archive/design-documents/Instructions/api_router_rules.md`
- Mongo cutover status snapshots: `docs/archive/design-documents/Instructions/mongo_cutover_status.md`
- IncidentCache/CatalogCache cutover status: `docs/archive/design-documents/Instructions/cache_cutover_status.md`
- Mongo schema decisions: `docs/archive/design-documents/Instructions/mongodb_schema_decisions.md`
- Desktop/UI patterns and runtime notes: `docs/archive/design-documents/Instructions/ui_desktop_patterns.md`
- Python coding standards: `docs/archive/design-documents/Instructions/python_coding_standards.md`
- Testing and environment setup: `docs/archive/design-documents/Instructions/testing_and_qa.md`
- Text encoding hygiene: `docs/archive/design-documents/Instructions/text_encoding_hygiene.md`
- Product structure, module inventory, and roadmap: `docs/archive/design-documents/Instructions/product_structure.md`
- Planned real-time architecture: `docs/archive/design-documents/Instructions/realtime_architecture_roadmap.md`
- Cloud server hosting architecture: `docs/archive/design-documents/Instructions/cloud_router_architecture.md`
- VPS deployment packaging and Traefik (per-service Docker packaging, how this VPS's Traefik actually discovers containers, routing conventions): `docs/archive/design-documents/Instructions/vps_deployment.md`
- Planned Events Toolkit Phase 0 audit (reuse matrix, domain boundaries, hardening backlog): `docs/archive/design-documents/Instructions/planned_events_phase0_audit.md`
- Finance/Admin architecture (canonical Budget/Estimate/Actual-Cost model, Rate Tables, debrief/Resource Request integration, migration): `docs/archive/design-documents/Instructions/finance_architecture.md`

## Updating Instructions
- `AGENTS.md` is the repo-wide entry point. Keep it short, stable, and limited to universal rules plus pointers to focused instruction docs.
- `backlog.md` is the repo backlog/reference list for pending work. Consult it when orienting on open follow-ups, and update it when durable backlog items are added, completed, or materially re-scoped.  If you complete an item, remove it from the list, do not just make a comment.
- `docs/archive/design-documents/legacycode.md` is the inventory for *unverified* legacy-compatibility candidates — code suspected of being dead but not yet confirmed. `docs/archive/design-documents/activeshims.md` is the companion inventory for shims *confirmed* to still have live callers, kept intentionally until those callers migrate off them. An entry lives in exactly one of the two: investigate a `legacycode.md` candidate and find it has zero callers -> delete the code and remove the entry; find it still has callers -> move the entry to `activeshims.md` instead of leaving it on the candidate list. Update either file when such code is added, re-scoped, verified, or removed.
- When architecture, workflow, migration status, coding standards, or UI conventions change, update the relevant file under `docs/archive/design-documents/Instructions/` in the same work when practical.
- If you add a new durable rule that future agents must follow, either add it to `AGENTS.md` if it is truly repo-wide and mandatory, or add it to the appropriate instruction doc and reference it here.
- Add nested `AGENTS.md` files only when a specific subtree needs extra local rules.
- `CLAUDE.md` is a thin pointer that imports this file; do not duplicate instruction content there.

## Definition Of Done
- Code matches repo patterns and relevant instruction docs.
- Tests are updated and passing, or any unrun coverage is called out.
- New assets are registered if required.
- Docs/instruction files are updated when workflows or architecture change.
- No new `backend/` directories, QML files, hardcoded Mongo URIs, or direct UI-to-Mongo wiring.
