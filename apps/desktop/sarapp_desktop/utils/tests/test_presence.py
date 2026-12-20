from __future__ import annotations

import logging

import pytest
from PySide6.QtWidgets import QApplication

from utils import presence as presence_module


class _ImmediatePool:
    def start(self, worker) -> None:
        worker.run()


@pytest.fixture
def qapp():
    app = QApplication.instance() or QApplication([])
    yield app


def test_heartbeat_runs_in_thread_pool(monkeypatch, qapp) -> None:
    calls = []
    controller = presence_module.PresenceController()

    monkeypatch.setattr(
        presence_module.QThreadPool, "globalInstance", lambda: _ImmediatePool()
    )
    monkeypatch.setattr(
        "utils.state.AppState.get_active_user_id", lambda: "person-7"
    )
    monkeypatch.setattr(
        "modules.chat.services.send_presence_heartbeat",
        lambda incident_id, *, user_id, status: calls.append(
            (incident_id, user_id, status)
        ),
    )

    controller.start("incident-1")
    controller.stop()

    assert controller._worker is None
    assert calls == [("incident-1", "person-7", "online")]


def test_failed_heartbeat_is_a_warning_without_traceback(
    monkeypatch, qapp, caplog
) -> None:
    controller = presence_module.PresenceController()

    monkeypatch.setattr(
        presence_module.QThreadPool, "globalInstance", lambda: _ImmediatePool()
    )
    monkeypatch.setattr(
        "utils.state.AppState.get_active_user_id", lambda: "person-7"
    )

    def fail(*args, **kwargs):
        raise TimeoutError("server timed out")

    monkeypatch.setattr("modules.chat.services.send_presence_heartbeat", fail)

    with caplog.at_level(logging.WARNING, logger="utils.presence"):
        controller.start("incident-1")
        controller.stop()

    assert controller._worker is None
    assert "Presence heartbeat failed for incident incident-1: server timed out" in caplog.text
    assert "Traceback" not in caplog.text


def test_presence_service_uses_short_timeout(monkeypatch) -> None:
    calls = []

    class Client:
        def post(self, path, *, json, timeout):
            calls.append((path, json, timeout))
            return {"status": "online"}

    monkeypatch.setattr("modules.chat.services._client", lambda: Client())

    from modules.chat import services

    services.send_presence_heartbeat(
        "incident-1", user_id="person-7", status="away"
    )

    assert calls == [
        (
            "/api/incidents/incident-1/presence/heartbeat",
            {"user_id": "person-7", "status": "away"},
            3.0,
        )
    ]
