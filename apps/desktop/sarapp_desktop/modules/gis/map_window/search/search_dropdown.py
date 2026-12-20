"""SearchResultsDropdown: inline popup listing local-feature and geocoder
results under the Find/Go To search box.

Replaces the old BottomPanel "Search Results" tab. A frameless popup
anchored under the search box; closes on an item click or when it loses
focus (standard QWidget Popup behavior).
"""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QListWidget, QListWidgetItem, QWidget

from modules.gis.models.spatial_feature import SpatialFeature
from utils.geocoding import GeocodeResult

_MAX_HEIGHT = 260
_MIN_WIDTH = 220


class SearchResultsDropdown(QListWidget):
    featureActivated = Signal(str)
    geocodeActivated = Signal(object)  # GeocodeResult

    def __init__(self, anchor: QWidget) -> None:
        super().__init__(anchor.window())
        self._anchor = anchor
        self.setWindowFlags(Qt.WindowType.Popup)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.itemClicked.connect(self._on_item_clicked)

        self._local_features: list[SpatialFeature] = []
        self._geocode_result: GeocodeResult | None = None
        self._geocode_queried = False

    # -- public API -----------------------------------------------------
    def set_local_results(self, features: list[SpatialFeature]) -> None:
        self._local_features = features
        self._rebuild()

    def set_geocode_result(self, result: GeocodeResult | None) -> None:
        self._geocode_result = result
        self._geocode_queried = True
        self._rebuild()

    # -- internals ------------------------------------------------------
    def _rebuild(self) -> None:
        self.clear()
        if self._local_features:
            self._add_header("Local Features")
            for feature in self._local_features:
                item = QListWidgetItem(f"   {feature.label}")
                item.setData(Qt.ItemDataRole.UserRole, ("feature", feature.id))
                self.addItem(item)
        if self._geocode_queried:
            self._add_header("Geocoder")
            if self._geocode_result is None:
                item = QListWidgetItem("   No match found.")
                item.setFlags(Qt.ItemFlag.NoItemFlags)
                self.addItem(item)
            else:
                item = QListWidgetItem(f"   {self._geocode_result.address}")
                item.setData(Qt.ItemDataRole.UserRole, ("geocode", None))
                self.addItem(item)

        if self.count() == 0:
            self.hide()
            return
        self._reposition()
        self.show()

    def _add_header(self, text: str) -> None:
        item = QListWidgetItem(f"\u2014 {text} \u2014")
        item.setFlags(Qt.ItemFlag.NoItemFlags)
        self.addItem(item)

    def _reposition(self) -> None:
        point = self._anchor.mapToGlobal(self._anchor.rect().bottomLeft())
        self.move(point)
        self.setFixedWidth(max(self._anchor.width(), _MIN_WIDTH))
        row_height = self.sizeHintForRow(0) if self.count() else 20
        self.setFixedHeight(min(row_height * self.count() + 4, _MAX_HEIGHT))

    def _on_item_clicked(self, item: QListWidgetItem) -> None:
        payload = item.data(Qt.ItemDataRole.UserRole)
        if not payload:
            return
        kind, value = payload
        self.hide()
        if kind == "feature" and value is not None:
            self.featureActivated.emit(str(value))
        elif kind == "geocode" and self._geocode_result is not None:
            self.geocodeActivated.emit(self._geocode_result)
