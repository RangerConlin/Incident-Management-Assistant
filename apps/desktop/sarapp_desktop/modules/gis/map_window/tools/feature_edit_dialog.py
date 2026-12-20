"""FeatureEditDialog: CalTopo/SARTopo-style editor for a selected spatial feature.

Label, description, and — for point features — icon (built-in shape or a
custom uploaded image), color, and location. Location uses the same
LocationBox/ResolvedLocation control as the task detail window, which is the
standard location-entry control for the whole app: move-by-editing-location
rather than drag-on-map. Read-only when the feature isn't editable
(`SpatialFeature.is_editable`).
"""

from __future__ import annotations

import logging
from typing import Any

from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from modules.gis.map_window.marker_icons import (
    CUSTOM_ICON_KEY,
    DEFAULT_COLOR_KEY,
    DEFAULT_ICON_KEY,
    MARKER_ICON_SHAPES,
    decode_marker_icon,
    encode_custom_marker_icon,
    encode_marker_icon,
)
from modules.gis.map_window.tools.marker_icon_uploads import upload_marker_icon
from modules.gis.models.geometry_types import GeometryType
from modules.gis.models.spatial_feature import SpatialFeature
from ui.widgets.location_box import LocationBox, ResolvedLocation
from utils.state import AppState
from utils.styles import marker_colors

logger = logging.getLogger(__name__)

_CUSTOM_ICON_LABEL = "Custom Image…"


class FeatureEditDialog(QDialog):
    """Edits a feature's label/description and, for points, icon/color/location."""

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
        self._browse_icon_btn: QPushButton | None = None
        self._custom_icon_label: QLabel | None = None
        self._custom_icon_attachment_id: int | None = None
        self._location_box: LocationBox | None = None

        if is_point:
            self._build_icon_row(form, feature, editable)
            self._build_location_row(form, feature, editable)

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

    # -- Icon ---------------------------------------------------------------
    def _build_icon_row(self, form: QFormLayout, feature: SpatialFeature, editable: bool) -> None:
        icon_config = decode_marker_icon(feature.feature_subtype) or {
            "icon": DEFAULT_ICON_KEY,
            "color": marker_colors()[DEFAULT_COLOR_KEY].name(),
        }

        self._icon_combo = QComboBox(self)
        for key, display_name in MARKER_ICON_SHAPES.items():
            self._icon_combo.addItem(display_name, key)
        self._icon_combo.addItem(_CUSTOM_ICON_LABEL, CUSTOM_ICON_KEY)
        icon_index = self._icon_combo.findData(icon_config["icon"])
        self._icon_combo.setCurrentIndex(icon_index if icon_index >= 0 else 0)
        self._icon_combo.setEnabled(editable)

        self._color_combo = QComboBox(self)
        for key in marker_colors().keys():
            self._color_combo.addItem(key.title(), key)
        if icon_config["icon"] != CUSTOM_ICON_KEY:
            current_color_key = self._color_key_for_hex(icon_config["color"])
            color_index = self._color_combo.findData(current_color_key)
            self._color_combo.setCurrentIndex(color_index if color_index >= 0 else 0)
        self._color_combo.setEnabled(editable)

        self._browse_icon_btn = QPushButton("Browse…", self)
        self._browse_icon_btn.setEnabled(editable)
        self._browse_icon_btn.clicked.connect(self._on_browse_icon)

        if icon_config["icon"] == CUSTOM_ICON_KEY:
            self._custom_icon_attachment_id = icon_config.get("attachment_id")

        self._custom_icon_label = QLabel(self)
        self._refresh_custom_icon_label()

        icon_row = QHBoxLayout()
        icon_row.addWidget(self._icon_combo, 1)
        icon_row.addWidget(self._browse_icon_btn)
        form.addRow("Icon", icon_row)
        form.addRow("", self._custom_icon_label)
        form.addRow("Color", self._color_combo)

        self._icon_combo.currentIndexChanged.connect(self._on_icon_changed)
        self._on_icon_changed()

    def _on_icon_changed(self) -> None:
        is_custom = self._icon_combo.currentData() == CUSTOM_ICON_KEY
        self._browse_icon_btn.setVisible(is_custom)
        self._custom_icon_label.setVisible(is_custom)
        self._color_combo.setVisible(not is_custom)

    def _on_browse_icon(self) -> None:
        if self._feature.id is None:
            QMessageBox.warning(self, "Custom Icon", "Save the feature before attaching a custom icon.")
            return
        path, _ = QFileDialog.getOpenFileName(
            self, "Choose Icon Image", "", "Images (*.png *.jpg *.jpeg *.svg *.gif)"
        )
        if not path:
            return
        try:
            uploaded_by = str(AppState.get_active_user_id() or "") or None
            doc = upload_marker_icon(self._feature.id, path, uploaded_by)
        except Exception as exc:
            logger.exception("Custom marker icon upload failed")
            QMessageBox.warning(self, "Custom Icon", f"Could not upload the image:\n{exc}")
            return
        self._custom_icon_attachment_id = doc.get("id")
        self._refresh_custom_icon_label()

    def _refresh_custom_icon_label(self) -> None:
        if self._custom_icon_attachment_id is not None:
            self._custom_icon_label.setText(f"Current image: attachment #{self._custom_icon_attachment_id}")
        else:
            self._custom_icon_label.setText("No custom image chosen yet.")

    def _color_key_for_hex(self, color_hex: str) -> str:
        for key, qcolor in marker_colors().items():
            if qcolor.name().lower() == color_hex.lower():
                return key
        return DEFAULT_COLOR_KEY

    # -- Location -------------------------------------------------------------
    def _build_location_row(self, form: QFormLayout, feature: SpatialFeature, editable: bool) -> None:
        self._location_box = LocationBox(parent=self)
        if feature.centroid_lat is not None and feature.centroid_lon is not None:
            self._location_box.set_resolved(
                ResolvedLocation(
                    kind="coordinate",
                    text=f"{feature.centroid_lat:.6f}, {feature.centroid_lon:.6f}",
                    latitude=feature.centroid_lat,
                    longitude=feature.centroid_lon,
                )
            )
        self._location_box.setEnabled(editable)
        form.addRow("Location", self._location_box)

    # -- Result ---------------------------------------------------------------
    def values(self) -> dict[str, Any]:
        """Builds the `update_feature` payload for whatever changed."""
        updates: dict[str, Any] = {
            "label": self._label_edit.text().strip(),
            "description": self._description_edit.toPlainText().strip() or None,
        }
        if self._icon_combo is not None:
            icon_key = self._icon_combo.currentData()
            if icon_key == CUSTOM_ICON_KEY:
                if self._custom_icon_attachment_id is not None:
                    updates["feature_subtype"] = encode_custom_marker_icon(self._custom_icon_attachment_id)
            else:
                color_key = self._color_combo.currentData()
                colors = marker_colors()
                color_hex = colors.get(color_key, colors[DEFAULT_COLOR_KEY]).name()
                updates["feature_subtype"] = encode_marker_icon(icon_key, color_hex)
        if self._location_box is not None:
            resolved = self._location_box.resolved
            if resolved.latitude is not None and resolved.longitude is not None:
                lat, lon = resolved.latitude, resolved.longitude
                updates["geometry_wkt"] = f"POINT({lon:.7f} {lat:.7f})"
                updates["centroid_lat"] = lat
                updates["centroid_lon"] = lon
                updates["bbox_min_lat"] = lat
                updates["bbox_min_lon"] = lon
                updates["bbox_max_lat"] = lat
                updates["bbox_max_lon"] = lon
        return updates
