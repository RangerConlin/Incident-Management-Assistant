from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from PySide6.QtCore import Qt, QStringListModel, QTimer, Signal
from PySide6.QtWidgets import (
    QCompleter,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from modules.gis.services.spatial_repository import SpatialRepository
from modules.logistics.facilities.models import FacilityRecord
from modules.logistics.facilities.service import FacilitiesService
from utils.coordinates import parse_latlon, parse_mgrs
from utils.geocoding import geocode_address


@dataclass
class ResolvedLocation:
    """What a LocationBox currently holds, in the same shape the task/
    assignment location fields already use (location_kind/location_*)."""

    kind: str = "free_text"  # "facility" | "coordinate" | "geocoded" | "gis_object" | "free_text"
    text: str = ""
    facility_id: str = ""
    geocoded_address: str = ""
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    feature_id: Optional[int] = None


class LocationBox(QWidget):
    """Single-field, context-sensitive location input.

    Typed text is resolved, in order, against: a matching facility, a
    lat/long pair, a USNG/MGRS grid, and finally (on Enter, same as the map
    search box) a geocoded address/POI lookup. A GIS object can still be
    linked explicitly via the adjacent button, since picking one from the
    incident's drawn features is a list action rather than something typed.
    """

    locationResolved = Signal(object)  # ResolvedLocation
    textChanged = Signal(str)

    def __init__(
        self,
        service: Optional[FacilitiesService] = None,
        facility_type: Optional[str] = None,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.service = service or FacilitiesService()
        self.facility_type = facility_type
        self._results: list[FacilityRecord] = []
        self._display_to_result: dict[str, FacilityRecord] = {}
        self._resolved = ResolvedLocation()

        self.line_edit = QLineEdit(self)
        self.line_edit.setPlaceholderText("Facility, address, lat/long, or USNG/MGRS grid...")

        self._model = QStringListModel(self)
        self._completer = QCompleter(self._model, self)
        self._completer.setCaseSensitivity(Qt.CaseInsensitive)
        self._completer.setFilterMode(Qt.MatchContains)
        self._completer.setCompletionMode(QCompleter.PopupCompletion)
        self.line_edit.setCompleter(self._completer)

        self._gis_pick_btn = QPushButton("GIS Object…", self)
        self._gis_clear_btn = QPushButton("Clear", self)
        self._gis_clear_btn.setVisible(False)

        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(self.line_edit, 1)
        row.addWidget(self._gis_pick_btn)
        row.addWidget(self._gis_clear_btn)

        self._status_lbl = QLabel("", self)
        self._status_lbl.setWordWrap(True)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(2)
        outer.addLayout(row)
        outer.addWidget(self._status_lbl)

        self._debounce = QTimer(self)
        self._debounce.setInterval(150)
        self._debounce.setSingleShot(True)
        self._debounce.timeout.connect(self._refresh_facility_matches)

        self.line_edit.textChanged.connect(self._on_text_changed)
        self.line_edit.editingFinished.connect(self._resolve_from_text)
        self._completer.activated[str].connect(self._on_completion_selected)
        self._gis_pick_btn.clicked.connect(self._pick_gis_object)
        self._gis_clear_btn.clicked.connect(self.clear)

    # -- public API -------------------------------------------------------
    @property
    def resolved(self) -> ResolvedLocation:
        return self._resolved

    def set_resolved(self, resolved: ResolvedLocation) -> None:
        """Populate the box from previously-saved data without re-resolving
        or emitting signals (used when loading a record)."""
        self._resolved = resolved
        self.line_edit.blockSignals(True)
        self.line_edit.setText(resolved.text or "")
        self.line_edit.blockSignals(False)
        self._refresh_status_label()
        self._gis_clear_btn.setVisible(bool((resolved.text or "").strip()))

    def clear(self) -> None:
        self._resolved = ResolvedLocation()
        self.line_edit.blockSignals(True)
        self.line_edit.clear()
        self.line_edit.blockSignals(False)
        self._status_lbl.setText("")
        self._gis_clear_btn.setVisible(False)
        self.locationResolved.emit(self._resolved)

    # -- facility matching --------------------------------------------------
    def _on_text_changed(self, text: str) -> None:
        self.textChanged.emit(text)
        self._gis_clear_btn.setVisible(bool(text.strip()))
        self._debounce.start()

    def _refresh_facility_matches(self) -> None:
        query = self.line_edit.text().strip()
        if not query:
            self._model.setStringList([])
            return
        try:
            self._results = self.service.list_facilities(facility_type=self.facility_type, text_search=query)
        except Exception:
            self._results = []
        self._display_to_result.clear()
        values: list[str] = []
        for result in self._results[:25]:
            label = self._format_facility(result)
            values.append(label)
            self._display_to_result[label] = result
        self._model.setStringList(values)
        if values:
            self._completer.complete()

    def _on_completion_selected(self, display_text: str) -> None:
        result = self._display_to_result.get(display_text)
        if result is None:
            return
        self.line_edit.blockSignals(True)
        self.line_edit.setText(result.name)
        self.line_edit.blockSignals(False)
        self._apply_facility(result)

    def _find_exact_facility(self, text: str) -> Optional[FacilityRecord]:
        needle = text.strip().lower()
        if not needle:
            return None
        for result in self._display_to_result.values():
            if result.name.strip().lower() == needle:
                return result
        try:
            matches = self.service.list_facilities(facility_type=self.facility_type, text_search=text)
        except Exception:
            matches = []
        for result in matches:
            if result.name.strip().lower() == needle:
                return result
        return None

    def _apply_facility(self, result: FacilityRecord) -> None:
        self._resolved = ResolvedLocation(
            kind="facility",
            text=result.name,
            facility_id=result.id,
            latitude=result.latitude,
            longitude=result.longitude,
        )
        extra = f"Facility ({result.facility_type})" + (f" — {result.address}" if result.address else "")
        self._refresh_status_label(extra)
        self.locationResolved.emit(self._resolved)

    # -- resolution on Enter/blur -------------------------------------------
    def _resolve_from_text(self) -> None:
        text = self.line_edit.text().strip()
        if not text:
            if self._resolved.kind != "free_text" or self._resolved.text:
                self.clear()
            return
        if self._resolved.text == text and self._resolved.kind in ("facility", "gis_object"):
            return  # already resolved via completer selection or the GIS picker

        exact = self._find_exact_facility(text)
        if exact is not None:
            self.line_edit.blockSignals(True)
            self.line_edit.setText(exact.name)
            self.line_edit.blockSignals(False)
            self._apply_facility(exact)
            return

        latlon = parse_latlon(text)
        if latlon is not None:
            lat, lon = latlon
            self._resolved = ResolvedLocation(kind="coordinate", text=text, latitude=lat, longitude=lon)
            self._refresh_status_label(f"Lat/Long {lat:.6f}, {lon:.6f}")
            self.locationResolved.emit(self._resolved)
            return

        grid = parse_mgrs(text)
        if grid is not None:
            lat, lon = grid
            self._resolved = ResolvedLocation(kind="coordinate", text=text, latitude=lat, longitude=lon)
            self._refresh_status_label(f"USNG/MGRS {lat:.6f}, {lon:.6f}")
            self.locationResolved.emit(self._resolved)
            return

        geocoded = geocode_address(text)
        if geocoded is not None:
            self._resolved = ResolvedLocation(
                kind="geocoded",
                text=geocoded.address,
                geocoded_address=geocoded.address,
                latitude=geocoded.latitude,
                longitude=geocoded.longitude,
            )
            self.line_edit.blockSignals(True)
            self.line_edit.setText(geocoded.address)
            self.line_edit.blockSignals(False)
            self._refresh_status_label("Geocoded address")
            self.locationResolved.emit(self._resolved)
            return

        self._resolved = ResolvedLocation(kind="free_text", text=text)
        self._status_lbl.setText("")
        self.locationResolved.emit(self._resolved)

    # -- GIS object linking --------------------------------------------------
    def _pick_gis_object(self) -> None:
        try:
            features = SpatialRepository().list_features(include_archived=False)
        except Exception as exc:
            QMessageBox.warning(self, "GIS Object", f"Could not load GIS objects:\n{exc}")
            return
        if not features:
            QMessageBox.information(self, "GIS Object", "No GIS objects are available for this incident.")
            return
        dialog = QDialog(self)
        dialog.setWindowTitle("Select GIS Object")
        dialog.resize(640, 420)
        layout = QVBoxLayout(dialog)
        picker = QListWidget(dialog)
        for feature in features:
            feature_id = feature.id
            if feature_id is None:
                continue
            label = str(feature.label or "").strip() or f"Feature {feature_id}"
            subtitle = " | ".join(
                part for part in (f"ID {feature_id}", str(feature.feature_type), str(feature.geometry_type)) if part
            )
            item = QListWidgetItem(f"{label}\n{subtitle}")
            item.setData(Qt.UserRole, int(feature_id))
            item.setData(Qt.UserRole + 1, label)
            item.setData(Qt.UserRole + 2, subtitle)
            picker.addItem(item)
            if self._resolved.feature_id == int(feature_id):
                picker.setCurrentItem(item)
        layout.addWidget(picker, 1)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel, parent=dialog)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        if dialog.exec() != QDialog.Accepted:
            return
        item = picker.currentItem()
        if item is None:
            return
        feature_id = item.data(Qt.UserRole)
        label = str(item.data(Qt.UserRole + 1) or "")
        subtitle = str(item.data(Qt.UserRole + 2) or "")
        if feature_id in (None, ""):
            return
        self._resolved = ResolvedLocation(kind="gis_object", text=label, feature_id=int(feature_id))
        self.line_edit.blockSignals(True)
        self.line_edit.setText(label)
        self.line_edit.blockSignals(False)
        self._refresh_status_label(f"GIS Object ({subtitle})" if subtitle else "GIS Object")
        self.locationResolved.emit(self._resolved)

    # -- helpers -------------------------------------------------------------
    def _refresh_status_label(self, extra: str = "") -> None:
        parts = [extra] if extra else []
        if self._resolved.latitude is not None and self._resolved.longitude is not None and not extra.startswith(
            ("Lat/Long", "USNG/MGRS")
        ):
            parts.append(f"({self._resolved.latitude:.6f}, {self._resolved.longitude:.6f})")
        self._status_lbl.setText("  ".join(parts))

    @staticmethod
    def _format_facility(result: FacilityRecord) -> str:
        context = " • ".join(value for value in [result.facility_type, result.status, result.address] if value)
        return f"{result.name} — {context}" if context else result.name


__all__ = ["LocationBox", "ResolvedLocation"]
