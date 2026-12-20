"""FeatureEditDialog: CalTopo-style editor for a selected spatial feature.

Label, description, and — for point features — icon, color and coordinates
(move-by-editing-location rather than drag-on-map). Read-only when the
feature isn't editable (`SpatialFeature.is_editable`).
"""

from __future__ import annotations

from typing import Any

from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QVBoxLayout,
    QWidget,
)

from modules.gis.map_window.marker_icons import (
    DEFAULT_COLOR_KEY,
    DEFAULT_ICON_KEY,
    MARKER_ICON_SHAPES,
    decode_marker_icon,
    encode_marker_icon,
)
from modules.gis.models.geometry_types import GeometryType
from modules.gis.models.spatial_feature import SpatialFeature
from utils.styles import marker_colors


class FeatureEditDialog(QDialog):
    """Edits a feature's label/description and, for points, icon/color/position."""

    def __init__(self, feature: SpatialFeature, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Feature Details")
        self._feature = feature
        editable = feature.is_editable
        is_point = feature.geometry_type == GeometryType.POINT

        layout = QVBoxLayout(self)
        form = QFormLayout()
        form.addRow("Type", QLabel(feature.feature_type.value, self))

        self._label_edit = QLineEdit(feature.label, self)
        self._label_edit.setReadOnly(not editable)
        form.addRow("Label", self._label_edit)

        self._description_edit = QPlainTextEdit(feature.description or "", self)
        self._description_edit.setReadOnly(not editable)
        self._description_edit.setFixedHeight(80)
        form.addRow("Description", self._description_edit)

        self._icon_combo: QComboBox | None = None
        self._color_combo: QComboBox | None = None
        self._lat_spin: QDoubleSpinBox | None = None
        self._lon_spin: QDoubleSpinBox | None = None

        if is_point:
            icon_config = decode_marker_icon(feature.feature_subtype) or {
                "icon": DEFAULT_ICON_KEY,
                "color": marker_colors()[DEFAULT_COLOR_KEY].name(),
            }

            self._icon_combo = QComboBox(self)
            for key, display_name in MARKER_ICON_SHAPES.items():
                self._icon_combo.addItem(display_name, key)
            icon_index = self._icon_combo.findData(icon_config["icon"])
            self._icon_combo.setCurrentIndex(icon_index if icon_index >= 0 else 0)
            self._icon_combo.setEnabled(editable)
            form.addRow("Icon", self._icon_combo)

            self._color_combo = QComboBox(self)
            self._color_keys = list(marker_colors().keys())
            for key in self._color_keys:
                self._color_combo.addItem(key.title(), key)
            current_color_key = self._color_key_for_hex(icon_config["color"])
            color_index = self._color_combo.findData(current_color_key)
            self._color_combo.setCurrentIndex(color_index if color_index >= 0 else 0)
            self._color_combo.setEnabled(editable)
            form.addRow("Color", self._color_combo)

            self._lat_spin = QDoubleSpinBox(self)
            self._lat_spin.setRange(-90.0, 90.0)
            self._lat_spin.setDecimals(6)
            self._lat_spin.setValue(feature.centroid_lat or 0.0)
            self._lat_spin.setReadOnly(not editable)
            form.addRow("Latitude", self._lat_spin)

            self._lon_spin = QDoubleSpinBox(self)
            self._lon_spin.setRange(-180.0, 180.0)
            self._lon_spin.setDecimals(6)
            self._lon_spin.setValue(feature.centroid_lon or 0.0)
            self._lon_spin.setReadOnly(not editable)
            form.addRow("Longitude", self._lon_spin)

        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
            if editable
            else QDialogButtonBox.StandardButton.Close,
            self,
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _color_key_for_hex(self, color_hex: str) -> str:
        for key, qcolor in marker_colors().items():
            if qcolor.name().lower() == color_hex.lower():
                return key
        return DEFAULT_COLOR_KEY

    def values(self) -> dict[str, Any]:
        """Builds the `update_feature` payload for whatever changed."""
        updates: dict[str, Any] = {
            "label": self._label_edit.text().strip(),
            "description": self._description_edit.toPlainText().strip() or None,
        }
        if self._icon_combo is not None and self._color_combo is not None:
            icon_key = self._icon_combo.currentData()
            color_key = self._color_combo.currentData()
            colors = marker_colors()
            color_hex = colors.get(color_key, colors[DEFAULT_COLOR_KEY]).name()
            updates["feature_subtype"] = encode_marker_icon(icon_key, color_hex)
        if self._lat_spin is not None and self._lon_spin is not None:
            lat = self._lat_spin.value()
            lon = self._lon_spin.value()
            updates["geometry_wkt"] = f"POINT({lon:.7f} {lat:.7f})"
            updates["centroid_lat"] = lat
            updates["centroid_lon"] = lon
            updates["bbox_min_lat"] = lat
            updates["bbox_min_lon"] = lon
            updates["bbox_max_lat"] = lat
            updates["bbox_max_lon"] = lon
        return updates
