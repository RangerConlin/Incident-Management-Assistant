"""Sends this client's own online/away/unavailable heartbeat to the active
incident's presence roster (`modules/chat/services.py` ->
`POST /incidents/{incident_id}/presence/heartbeat`).

Started/stopped by `incident_cache_loader.activate_incident()`/`shutdown()`
— the same place that drives the IncidentCache/WebSocket lifecycle — so
presence always tracks whichever incident is currently open. A heartbeat
that stops arriving is what tells the server the client went offline (see
`PRESENCE_STALE_AFTER_SECONDS` in `chat.py`); there is no explicit
"I'm leaving" call.
"""

from __future__ import annotations

import logging
from typing import Optional

from PySide6.QtCore import QObject, QRunnable, QThreadPool, QTimer, Signal

logger = logging.getLogger(__name__)

HEARTBEAT_INTERVAL_MS = 20_000
PRESENCE_STATUSES = ("online", "away", "unavailable")


class _HeartbeatSignals(QObject):
    finished = Signal(str, str, object)  # incident_id, status, error


class _HeartbeatRunnable(QRunnable):
    """Send one heartbeat without blocking Qt's UI thread."""

    def __init__(self, incident_id: str, user_id: str, status: str) -> None:
        super().__init__()
        self._incident_id = incident_id
        self._user_id = user_id
        self._status = status
        self.signals = _HeartbeatSignals()

    def run(self) -> None:  # type: ignore[override]
        error: Exception | None = None
        try:
            from modules.chat import services

            services.send_presence_heartbeat(
                self._incident_id, user_id=self._user_id, status=self._status
            )
        except Exception as exc:  # Network failure is reported on the Qt thread.
            error = exc
        self.signals.finished.emit(self._incident_id, self._status, error)


class PresenceController(QObject):
    """App-wide singleton — see `presence` below."""

    statusChanged = Signal(str)

    def __init__(self) -> None:
        super().__init__()
        self._incident_id: Optional[str] = None
        self._status = "online"
        self._timer = QTimer(self)
        self._timer.setInterval(HEARTBEAT_INTERVAL_MS)
        self._timer.timeout.connect(self._send_heartbeat)
        self._worker: _HeartbeatRunnable | None = None
        self._send_pending = False

    @property
    def status(self) -> str:
        return self._status

    def set_status(self, status: str) -> None:
        """User-initiated status change (e.g. from the roster panel's picker)."""
        if status not in PRESENCE_STATUSES or status == self._status:
            return
        self._status = status
        self.statusChanged.emit(status)
        self._send_heartbeat()

    def start(self, incident_id: str) -> None:
        self._incident_id = incident_id
        self._status = "online"
        self._send_heartbeat()
        self._timer.start()

    def stop(self) -> None:
        self._timer.stop()
        self._incident_id = None
        self._send_pending = False

    def _send_heartbeat(self) -> None:
        if not self._incident_id:
            return
        from utils.state import AppState

        user_id = AppState.get_active_user_id()
        if not user_id:
            return
        if self._worker is not None:
            self._send_pending = True
            return

        worker = _HeartbeatRunnable(self._incident_id, str(user_id), self._status)
        worker.signals.finished.connect(self._heartbeat_finished)
        self._worker = worker
        QThreadPool.globalInstance().start(worker)

    def _heartbeat_finished(
        self, incident_id: str, status: str, error: Exception | None
    ) -> None:
        self._worker = None
        if error is not None:
            logger.warning(
                "Presence heartbeat failed for incident %s: %s", incident_id, error
            )

        send_pending = self._send_pending
        self._send_pending = False
        if send_pending and self._incident_id:
            self._send_heartbeat()


presence = PresenceController()

__all__ = ["presence", "PresenceController", "PRESENCE_STATUSES"]
