"""CoordinateEntryDialog: manual lat/lon entry with a Go To action and a
UTM/MGRS/DMS readout for whatever point was last entered.

Moved out of the old BottomPanel's "Coordinates" tab so it no longer needs a
permanently docked strip; it opens on demand from the ribbon's "Coords"
button and stays open (non-modal) so the user can keep panning.
"""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QVBoxLayout,
    QWidget,
)

from utils.coordinates import format_dms, latlon_to_mgrs, latlon_to_utm


class CoordinateEntryDialog(QDialog):
    goToRequested = Signal(float, float)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Coordinate Entry")
        self.setModal(False)

        layout = QVBoxLayout(self)
        form = QFormLayout()
        self._lat_edit = QLineEdit(self)
        self._lon_edit = QLineEdit(self)
        form.addRow("Latitude", self._lat_edit)
        form.addRow("Longitude", self._lon_edit)
        layout.addLayout(form)

        self._utm_label = QLabel("UTM: -", self)
        self._mgrs_label = QLabel("MGRS: -", self)
        self._dms_label = QLabel("DMS: -", self)
        for label in (self._utm_label, self._mgrs_label, self._dms_label):
            layout.addWidget(label)

        buttons = QDialogButtonBox(self)
        go_button = buttons.addButton("Go To", QDialogButtonBox.ButtonRole.ActionRole)
        go_button.clicked.connect(self._on_go)
        buttons.addButton(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.close)
        layout.addWidget(buttons)

    def _on_go(self) -> None:
        try:
            lat = float(self._lat_edit.text())
            lon = float(self._lon_edit.text())
        except ValueError:
            return
        self._show_coordinates(lat, lon)
        self.goToRequested.emit(lat, lon)

    def _show_coordinates(self, lat: float, lon: float) -> None:
        self._lat_edit.setText(f"{lat:.6f}")
        self._lon_edit.setText(f"{lon:.6f}")
        try:
            self._utm_label.setText(f"UTM: {latlon_to_utm(lat, lon)}")
        except ValueError:
            self._utm_label.setText("UTM: (out of range)")
        try:
            self._mgrs_label.setText(f"MGRS: {latlon_to_mgrs(lat, lon)}")
        except ValueError:
            self._mgrs_label.setText("MGRS: (out of range)")
        self._dms_label.setText(f"DMS: {format_dms(lat, True)}  {format_dms(lon, False)}")
