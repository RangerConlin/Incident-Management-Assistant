"""IncidentMapWindow: the top-level ribbon + map canvas window.

Opened from main.py via `_open_panel(IncidentMapWindow(...), "Incident Map",
preferred_size=(1600, 1000))`. Not an ADS dock — a self-contained floating
top-level window with its own ribbon acting as the menu/toolbar, per the
plan's explicit exception to the "docked panel" convention.
"""

from __future__ import annotations

import logging

from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QVBoxLayout,
    QWidget,
)

from modules.gis.map_window.contextual_strip import ContextualStrip
from modules.gis.map_window.map_canvas import MapCanvas
from modules.gis.map_window.map_toast import MapToast
from modules.gis.map_window.ribbon.home_tab import HomeTab
from modules.gis.map_window.ribbon.incident_tab import IncidentTab
from modules.gis.map_window.ribbon.ribbon_group import RibbonGroup
from modules.gis.map_window.ribbon.ribbon_widget import RibbonWidget
from modules.gis.map_window.search.map_search import MapSearchController
from modules.gis.map_window.tools.buffer_dialog import BufferDialog
from modules.gis.map_window.tools.coordinate_entry_dialog import CoordinateEntryDialog
from modules.gis.map_window.tools.draw_tools import (
    line_to_wkt,
    points_to_wkt,
    polygon_to_wkt,
    rectangle_to_wkt,
)
from modules.gis.map_window.tools.feature_edit_dialog import FeatureEditDialog
from modules.gis.map_window.tools.quick_add_tool import QuickAddController
from modules.gis.map_window.tools.feature_builder import build_drawn_feature
from modules.gis.map_window.tools.operational_geometry_tool import OperationalGeometryController
from modules.gis.map_window.tools.operational_point_tool import OperationalPointController
from modules.gis.models.feature_types import FeatureType
from modules.gis.models.geometry_types import GeometryType
from modules.gis.models.spatial_feature import SpatialFeature
from modules.gis.services.feature_registry import get_default_feature_registry
from modules.gis.services.geometry_service import GeometryBufferError, GeometryService
from modules.gis.services.spatial_repository import SpatialRepository
from modules.gis.services.team_symbols import team_symbol_spec
from utils.incident_cache import incident_cache
from utils.styles import subscribe_theme

logger = logging.getLogger(__name__)


class IncidentMapWindow(QMainWindow):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Incident Map")
        # Keep this well under common laptop resolutions so the window can
        # always be shrunk/moved freely regardless of ribbon content width
        # (the ribbon itself scrolls horizontally when space is tight).
        self.setMinimumSize(900, 600)

        self.feature_registry = get_default_feature_registry()
        self.geometry_service = GeometryService(self.feature_registry)
        try:
            self.repository: SpatialRepository | None = SpatialRepository()
        except RuntimeError:
            self.repository = None
            logger.warning("IncidentMapWindow: no active incident, spatial repository disabled")

        self.search = MapSearchController(self)
        self.quick_add = (
            QuickAddController(self.repository, self.feature_registry) if self.repository else None
        )
        self.operational_points = (
            OperationalPointController(self.repository, self.feature_registry) if self.repository else None
        )
        self.operational_geometry = (
            OperationalGeometryController(self.repository, self.feature_registry) if self.repository else None
        )

        self._selected_feature: SpatialFeature | None = None
        self._features_by_id: dict[str, SpatialFeature] = {}
        self._located_team_ids: set[int] = set()
        self._coordinate_dialog: CoordinateEntryDialog | None = None

        central = QWidget(self)
        self.setCentralWidget(central)
        outer_layout = QVBoxLayout(central)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSpacing(0)

        self.ribbon = RibbonWidget(self)
        outer_layout.addWidget(self.ribbon)

        self.contextual_strip = ContextualStrip(self)
        outer_layout.addWidget(self.contextual_strip)

        self.map_canvas = MapCanvas(self)
        self.map_canvas.mapReady.connect(self._refresh_team_markers)
        self.map_toast = MapToast(self.map_canvas)

        self.home_tab = HomeTab(self)
        self.ribbon.add_tab("home", "Home", self.home_tab)
        self.incident_tab = IncidentTab(self)
        self.ribbon.add_tab("incident", "Incident", self.incident_tab)
        for stub_key, stub_title in (("file", "File"), ("layers", "Layers"), ("view", "View")):
            self.ribbon.add_tab(stub_key, stub_title, self._build_placeholder_tab(stub_title))
        self.ribbon.set_current_tab("home")

        outer_layout.addWidget(self.map_canvas, 1)

        self._build_status_bar()
        self._wire_signals()
        incident_cache.changed.connect(self._on_cache_changed)
        self.destroyed.connect(lambda _=None: self._disconnect_cache())
        subscribe_theme(self, lambda *_: self._refresh_team_markers())

        escape_shortcut = QShortcut(QKeySequence(Qt.Key.Key_Escape), self)
        escape_shortcut.activated.connect(self._on_escape)

        self._refresh_feature_index()
        self._refresh_team_markers()

    def _disconnect_cache(self) -> None:
        try:
            incident_cache.changed.disconnect(self._on_cache_changed)
        except Exception:
            pass

    # ------------------------------------------------------------------
    def _build_placeholder_tab(self, title: str) -> QWidget:
        page = QWidget(self)
        from PySide6.QtWidgets import QHBoxLayout

        layout = QHBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        group = RibbonGroup(title, page)
        group.add_button("Coming soon", large=False)
        layout.addWidget(group)
        layout.addStretch(1)
        return page

    def _build_status_bar(self) -> None:
        bar = self.statusBar()
        self._cursor_label = QLabel("Cursor: -", self)
        self._scale_label = QLabel("Zoom: -", self)
        self._online_label = QLabel("Online", self)
        bar.addWidget(self._cursor_label)
        bar.addPermanentWidget(self._scale_label)
        bar.addPermanentWidget(self._online_label)

    def _wire_signals(self) -> None:
        self.map_canvas.cursorPositionChanged.connect(self._on_cursor_moved)
        self.map_canvas.extentChanged.connect(self._on_extent_changed)
        self.map_canvas.featureSelected.connect(self._on_feature_selected)
        self.map_canvas.featureContextMenuRequested.connect(self._on_feature_context_menu)
        self.map_canvas.drawCompleted.connect(self._on_draw_completed)
        self.map_canvas.mapClickedForPlacement.connect(self._on_map_click_for_placement)
        self.map_canvas.toolChanged.connect(self.contextual_strip.set_active_tool)

        self.search.geocodeResultReady.connect(self._on_geocode_result)

        self.contextual_strip.connect_open_details(self.on_open_feature_details)
        self.contextual_strip.connect_edit_vertices(self.on_edit_vertices)
        self.contextual_strip.connect_buffer(self.open_buffer_dialog)
        self.contextual_strip.connect_delete(self.on_delete_selected_feature)

    def _on_cache_changed(self, collection: str, op: str, doc_id: str) -> None:
        if collection != "teams":
            return
        if op == "deleted":
            self._refresh_team_markers()
            return
        doc = incident_cache.get("teams", doc_id)
        if doc is None:
            self._refresh_team_markers()
            return
        self._apply_team_marker(doc)

    def _refresh_team_markers(self) -> None:
        seen: set[int] = set()
        for doc in incident_cache.get_all("teams"):
            team_id = self._team_int_id(doc)
            if team_id is not None:
                seen.add(team_id)
            self._apply_team_marker(doc)
        for team_id in self._located_team_ids - seen:
            self.map_canvas.remove_team_marker(team_id)
        self._located_team_ids.intersection_update(seen)

    def _apply_team_marker(self, doc: dict) -> None:
        team_id = self._team_int_id(doc)
        if team_id is None:
            return
        lat = doc.get("current_location_lat")
        lon = doc.get("current_location_lon")
        if lat is None or lon is None or doc.get("deleted"):
            if team_id in self._located_team_ids:
                self.map_canvas.remove_team_marker(team_id)
                self._located_team_ids.discard(team_id)
            return
        try:
            lat_value = float(lat)
            lon_value = float(lon)
        except (TypeError, ValueError):
            return
        name = str(doc.get("name") or f"Team {team_id}")
        updated_at = str(doc.get("current_location_updated_at") or "")
        symbol = team_symbol_spec(doc.get("team_type"), doc.get("status"))
        self.map_canvas.upsert_team_marker(team_id, name, lat_value, lon_value, updated_at, symbol)
        self._located_team_ids.add(team_id)

    @staticmethod
    def _team_int_id(doc: dict) -> int | None:
        try:
            return int(doc.get("int_id"))
        except (TypeError, ValueError):
            return None

    # -- Feature index / table ------------------------------------------
    def _refresh_feature_index(self) -> None:
        if self.repository is None:
            return
        features = self.repository.list_features()
        self._features_by_id = {str(f.id): f for f in features if f.id is not None}
        self.search.set_feature_index(features)
        for feature in features:
            coords = self._geometry_wkt_to_latlon_coords(feature.geometry_wkt)
            if coords:
                self.map_canvas.upsert_feature(feature, coords)

    @staticmethod
    def _geometry_wkt_to_latlon_coords(geometry_wkt: str) -> list[tuple[float, float]]:
        from modules.gis.services.geometry_service import wkt_coords

        try:
            _, lonlat = wkt_coords(geometry_wkt)
        except Exception:
            return []
        return [(lat, lon) for lon, lat in lonlat]

    # -- Status bar -------------------------------------------------------
    def _on_cursor_moved(self, lat: float, lon: float) -> None:
        self._cursor_label.setText(f"Cursor: {lat:.5f}, {lon:.5f}")

    def _on_extent_changed(self, _south: float, _west: float, _north: float, _east: float) -> None:
        pass  # zoom/scale surfaced via toolChanged/basemap for this milestone

    # -- Search -----------------------------------------------------------
    def on_geocoder_search(self, text: str) -> None:
        if not text.strip():
            return
        self.search.search_geocoder(text)

    def _on_geocode_result(self, result) -> None:
        if result is None:
            return
        self.map_canvas.center_on(result.latitude, result.longitude, 15)

    def on_search_feature_activated(self, feature_id: str) -> None:
        self._on_feature_selected(feature_id)
        self.on_zoom_to_selection()

    # -- Coordinate Entry -------------------------------------------------
    def open_coordinate_entry_dialog(self) -> None:
        if self._coordinate_dialog is None:
            self._coordinate_dialog = CoordinateEntryDialog(self)
            self._coordinate_dialog.goToRequested.connect(
                lambda lat, lon: self.map_canvas.center_on(lat, lon, 14)
            )
        self._coordinate_dialog.show()
        self._coordinate_dialog.raise_()
        self._coordinate_dialog.activateWindow()

    def on_go_to_my_location(self) -> None:
        QMessageBox.information(
            self, "My Location", "Device location is not available on this workstation; use Coordinate Entry."
        )

    # -- Operational View ---------------------------------------------------
    def on_zoom_to_incident(self) -> None:
        self.map_canvas.center_on_incident()

    def on_zoom_to_teams(self) -> None:
        self._zoom_to_points(
            [
                (doc.get("current_location_lat"), doc.get("current_location_lon"))
                for doc in incident_cache.get_all("teams")
            ]
        )

    def on_zoom_to_tasks(self) -> None:
        self._zoom_to_points(
            [
                (doc.get("latitude"), doc.get("longitude"))
                for doc in incident_cache.get_all("tasks")
            ]
        )

    def _zoom_to_points(self, points: list[tuple[float | None, float | None]]) -> None:
        valid = [(lat, lon) for lat, lon in points if lat is not None and lon is not None]
        if not valid:
            return
        south = min(p[0] for p in valid)
        north = max(p[0] for p in valid)
        west = min(p[1] for p in valid)
        east = max(p[1] for p in valid)
        self.map_canvas.fit_bounds(south, west, north, east)

    # -- Quick Add ---------------------------------------------------------
    def arm_quick_add(self, kind: str) -> None:
        if self.quick_add is None:
            QMessageBox.warning(self, "Quick Add", "No active incident; cannot create features.")
            return
        self._disarm_operational_tools(keep_quick_add=True)
        self.quick_add.arm(kind, on_created=self._on_feature_created)
        self.map_canvas.activate_tool("select")

    def _on_map_click_for_placement(self, lat: float, lon: float) -> None:
        if self.quick_add is not None and self.quick_add.armed_kind is not None:
            kind = self.quick_add.armed_kind
            default_label = self.quick_add.default_label(kind)
            label, ok = QInputDialog.getText(
                self, f"New {default_label}", "Label:", QLineEdit.EchoMode.Normal, default_label
            )
            if not ok:
                return
            self.quick_add.place_at(lat, lon, label=label.strip() or default_label)
            return
        if self.operational_points is not None and self.operational_points.armed_type is not None:
            try:
                self.operational_points.place_at(lat, lon)
            except Exception:
                logger.exception("Failed to persist operational point")
                self.map_toast.show_message(
                    "Could not create the operational point; click again to retry.", is_error=True
                )

    def _on_feature_created(self, feature: SpatialFeature) -> None:
        self._refresh_feature_index()
        self.map_toast.show_message(f"Created {feature.feature_type.value}: {feature.label}")

    # -- Operational Points --------------------------------------------------
    def start_operational_point(self, feature_type_value: str) -> None:
        if self.operational_points is None:
            QMessageBox.warning(self, "Operational Point", "No active incident; cannot create features.")
            return
        self._disarm_operational_tools(keep_points=True)
        try:
            definition = self.operational_points.arm(
                feature_type_value,
                on_created=self._on_feature_created,
            )
        except (KeyError, ValueError):
            logger.warning("Unsupported operational point type: %s", feature_type_value)
            return
        self.map_canvas.activate_tool("select")
        self.map_toast.show_message(f"Click the map to place a {definition.display_name}.")

    def _disarm_operational_tools(
        self,
        *,
        keep_quick_add: bool = False,
        keep_points: bool = False,
        keep_geometry: bool = False,
    ) -> None:
        """Placement modes are mutually exclusive; disarm all but the one being armed."""
        if self.quick_add is not None and not keep_quick_add:
            self.quick_add.disarm()
        if self.operational_points is not None and not keep_points:
            self.operational_points.disarm()
        if self.operational_geometry is not None and not keep_geometry:
            self.operational_geometry.disarm()

    # -- Operational Lines / Areas -------------------------------------------
    def start_operational_line(self, feature_type_value: str, subtype: str | None = None) -> None:
        self._start_operational_geometry(feature_type_value, GeometryType.LINE, subtype)

    def start_operational_area(self, feature_type_value: str, subtype: str | None = None) -> None:
        self._start_operational_geometry(feature_type_value, GeometryType.POLYGON, subtype)

    def _start_operational_geometry(
        self, feature_type_value: str, geometry_type: GeometryType, subtype: str | None = None
    ) -> None:
        if self.operational_geometry is None:
            QMessageBox.warning(self, "Operational Geometry", "No active incident; cannot create features.")
            return
        self._disarm_operational_tools(keep_geometry=True)
        try:
            definition = self.operational_geometry.arm(
                feature_type_value,
                geometry_type,
                subtype=subtype,
                on_created=self._on_feature_created,
            )
        except (KeyError, ValueError):
            logger.warning("Unsupported operational %s type: %s", geometry_type.value, feature_type_value)
            return
        self.map_canvas.cancel_active_draw()
        self.map_canvas.activate_tool(self.operational_geometry.draw_tool_key)
        self.map_toast.show_message(
            f"Click the map to draw a {definition.display_name}; double-click to finish."
        )

    # -- Draw ---------------------------------------------------------------
    def activate_draw_tool(self, tool_key: str) -> None:
        self._disarm_operational_tools()
        self.map_canvas.activate_tool(tool_key)

    def _on_draw_completed(self, tool_key: str, vertices: list[tuple[float, float]]) -> None:
        if self.repository is None:
            return
        lonlat = [(lon, lat) for lat, lon in vertices]
        if self.operational_geometry is not None and self.operational_geometry.armed_type is not None:
            try:
                self.operational_geometry.complete(lonlat)
            except ValueError:
                self.map_toast.show_message("Not enough vertices; keep drawing and double-click to finish.")
                return
            except Exception:
                logger.exception("Failed to persist operational geometry")
                self.map_toast.show_message("Could not create the feature; draw it again to retry.", is_error=True)
                return
            self.map_canvas.activate_tool("select")
            return
        try:
            if tool_key in {"draw_point"}:
                geometry_wkt = points_to_wkt(lonlat)
                geometry_type = GeometryType.POINT
            elif tool_key in {"draw_line", "draw_arc"}:
                geometry_wkt = line_to_wkt(lonlat)
                geometry_type = GeometryType.LINE
            elif tool_key in {"draw_polygon", "draw_circle", "draw_ring"}:
                geometry_wkt = polygon_to_wkt(lonlat)
                geometry_type = GeometryType.POLYGON
            elif tool_key == "draw_rectangle":
                lats = [v[0] for v in vertices]
                lons = [v[1] for v in vertices]
                geometry_wkt = rectangle_to_wkt((min(lons), min(lats)), (max(lons), max(lats)))
                geometry_type = GeometryType.POLYGON
            else:
                return
        except ValueError:
            return

        from datetime import datetime, timezone

        now = datetime.now(timezone.utc)
        lats = [v[0] for v in vertices]
        lons = [v[1] for v in vertices]
        feature = SpatialFeature(
            id=None,
            incident_id=self.repository.incident_id,
            feature_type=FeatureType.PLANNING_SKETCH,
            feature_subtype=tool_key,
            geometry_type=geometry_type,
            label=f"{tool_key.replace('draw_', '').title()} sketch",
            description=None,
            status="active",
            source_module="gis.map_window",
            source_record_type="drawing",
            source_record_id="",
            geometry_wkt=self.geometry_service.normalize_geometry_wkt(geometry_wkt),
            centroid_lat=sum(lats) / len(lats),
            centroid_lon=sum(lons) / len(lons),
            bbox_min_lat=min(lats),
            bbox_min_lon=min(lons),
            bbox_max_lat=max(lats),
            bbox_max_lon=max(lons),
            elevation_m=None,
            start_time=now,
            end_time=None,
            is_planning_only=True,
            is_visible=True,
            is_locked=False,
            is_archived=False,
            layer_key="planning_overlays",
            style_key="planning_sketch",
            created_at=now,
            updated_at=now,
            created_by=None,
            updated_by=None,
        )
        created = self.repository.create_feature(feature)
        self._on_feature_created(created)

    # -- Selection ------------------------------------------------------
    def _on_feature_selected(self, feature_id: str) -> None:
        feature = self._features_by_id.get(feature_id)
        self._selected_feature = feature
        self.contextual_strip.set_selection(feature)
        if feature is not None:
            self.map_canvas.highlight_feature(feature_id)

    def _on_feature_context_menu(self, feature_id: str, lat: float, lon: float) -> None:
        feature = self._features_by_id.get(feature_id)
        if feature is None:
            return
        from PySide6.QtWidgets import QMenu

        menu = QMenu(self)
        editable = feature.is_editable
        menu.addAction("Open Details", self.on_open_feature_details)
        convert_action = menu.addAction("Convert To…")
        convert_action.triggered.connect(lambda: QMessageBox.information(self, "Convert To", "Coming soon."))
        edit_action = menu.addAction("Edit Vertices")
        edit_action.setEnabled(editable and feature.geometry_type != GeometryType.POINT)
        edit_action.triggered.connect(self.on_edit_vertices)
        move_action = menu.addAction("Move")
        move_action.setEnabled(editable)
        move_action.triggered.connect(self.on_move_feature)
        menu.addAction("Duplicate", lambda: self._duplicate_feature(feature))
        menu.addAction("Change Style", lambda: QMessageBox.information(self, "Change Style", "Coming soon."))
        menu.addAction("Bring Forward", lambda: None)
        menu.addAction("Send Backward", lambda: None)
        menu.addAction("Add Buffer…", self.open_buffer_dialog)
        menu.addAction("Copy Coordinates", lambda: self._copy_coordinates(lat, lon))
        menu.addAction("Export Geometry", lambda: self._export_geometry(feature))
        delete_action = menu.addAction("Delete")
        delete_action.setEnabled(editable)
        delete_action.triggered.connect(self.on_delete_selected_feature)
        menu.exec(self.mapToGlobal(self.map_canvas.mapToParent(self.map_canvas.pos())))

    def on_clear_selection(self) -> None:
        self._selected_feature = None
        self.contextual_strip.set_selection(None)

    def on_zoom_to_selection(self) -> None:
        if self._selected_feature is None:
            return
        f = self._selected_feature
        if None in (f.bbox_min_lat, f.bbox_min_lon, f.bbox_max_lat, f.bbox_max_lon):
            return
        self.map_canvas.fit_bounds(f.bbox_min_lat, f.bbox_min_lon, f.bbox_max_lat, f.bbox_max_lon)

    def on_open_feature_details(self) -> None:
        feature = self._selected_feature
        if feature is None or self.repository is None:
            return
        dialog = FeatureEditDialog(feature, self)
        if dialog.exec() != QDialog.DialogCode.Accepted or feature.id is None:
            return
        updates = dialog.values()
        updated = self.repository.update_feature(feature.id, updates)
        if updated is None:
            self.map_toast.show_message("Could not save changes; try again.", is_error=True)
            return
        self._refresh_feature_index()
        self._selected_feature = updated
        self.contextual_strip.set_selection(updated)

    def on_edit_vertices(self) -> None:
        QMessageBox.information(self, "Edit Vertices", "Vertex editing is coming soon.")

    def on_move_feature(self) -> None:
        feature = self._selected_feature
        if feature is not None and feature.geometry_type == GeometryType.POINT:
            self.on_open_feature_details()
            return
        QMessageBox.information(self, "Move", "Move is coming soon.")

    def on_delete_selected_feature(self) -> None:
        if self._selected_feature is None or self.repository is None or self._selected_feature.id is None:
            return
        confirm = QMessageBox.question(self, "Delete Feature", f"Delete '{self._selected_feature.label}'?")
        if confirm != QMessageBox.StandardButton.Yes:
            return
        self.repository.archive_feature(self._selected_feature.id)
        self.map_canvas.remove_feature(self._selected_feature.id)
        self._selected_feature = None
        self.contextual_strip.set_selection(None)
        self._refresh_feature_index()

    def _duplicate_feature(self, feature: SpatialFeature) -> None:
        if self.repository is None:
            return
        from datetime import datetime, timezone
        from dataclasses import replace

        now = datetime.now(timezone.utc)
        duplicate = replace(feature, id=None, label=f"{feature.label} (copy)", created_at=now, updated_at=now)
        created = self.repository.create_feature(duplicate)
        self._on_feature_created(created)

    def _copy_coordinates(self, lat: float, lon: float) -> None:
        from PySide6.QtGui import QGuiApplication

        QGuiApplication.clipboard().setText(f"{lat:.6f}, {lon:.6f}")

    def _export_geometry(self, feature: SpatialFeature) -> None:
        from PySide6.QtGui import QGuiApplication

        QGuiApplication.clipboard().setText(feature.geometry_wkt)

    # -- Buffer -------------------------------------------------------------
    def open_buffer_dialog(self) -> None:
        if self._selected_feature is None:
            QMessageBox.information(self, "Add Buffer", "Select a feature first.")
            return
        dialog = BufferDialog(self._selected_feature.geometry_wkt, self)
        if dialog.exec() != BufferDialog.DialogCode.Accepted:
            return
        results = dialog.result_wkt_list()
        if not results or self.repository is None:
            return
        from datetime import datetime, timezone

        now = datetime.now(timezone.utc)
        for wkt in results:
            feature = SpatialFeature(
                id=None,
                incident_id=self.repository.incident_id,
                feature_type=FeatureType.PLANNING_SKETCH,
                feature_subtype="buffer",
                geometry_type=GeometryType.POLYGON,
                label=f"Buffer of {self._selected_feature.label}",
                description=None,
                status="active",
                source_module="gis.map_window",
                source_record_type="buffer",
                source_record_id=str(self._selected_feature.id or ""),
                geometry_wkt=wkt,
                centroid_lat=self._selected_feature.centroid_lat,
                centroid_lon=self._selected_feature.centroid_lon,
                bbox_min_lat=None,
                bbox_min_lon=None,
                bbox_max_lat=None,
                bbox_max_lon=None,
                elevation_m=None,
                start_time=now,
                end_time=None,
                is_planning_only=True,
                is_visible=True,
                is_locked=False,
                is_archived=False,
                layer_key="planning_overlays",
                style_key="buffer",
                created_at=now,
                updated_at=now,
                created_by=None,
                updated_by=None,
            )
            try:
                created = self.repository.create_feature(feature)
                self._on_feature_created(created)
            except Exception:
                logger.exception("Failed to persist buffer feature")

    # -- Layers -----------------------------------------------------------
    def on_toggle_layer(self, layer_key: str, visible: bool) -> None:
        for feature in self._features_by_id.values():
            if feature.layer_key == layer_key and feature.id is not None:
                if visible:
                    coords = self._geometry_wkt_to_latlon_coords(feature.geometry_wkt)
                    if coords:
                        self.map_canvas.upsert_feature(feature, coords)
                else:
                    self.map_canvas.remove_feature(feature.id)

    def on_open_layer_manager(self) -> None:
        QMessageBox.information(self, "Layer Manager", "A dedicated layer manager is coming soon.")

    # -- Escape -----------------------------------------------------------
    def _on_escape(self) -> None:
        self.map_canvas.reset_tool()
        self.map_canvas.cancel_active_draw()
        self._disarm_operational_tools()
