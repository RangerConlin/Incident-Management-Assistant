"""Home ribbon tab: Navigation, Find/Go To, Operational View, Quick Add, Selection, Map Utilities."""

from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtWidgets import QLineEdit, QMenu, QWidget

from modules.gis.map_window.map_canvas import BASEMAPS, TOOL_PAN, TOOL_SELECT, TOOL_ZOOM_IN_BOX, TOOL_ZOOM_OUT_BOX
from modules.gis.map_window.ribbon.ribbon_group import RibbonGroup
from modules.gis.map_window.ribbon.ribbon_tab_page import RibbonTabPage
from modules.gis.map_window.search.search_dropdown import SearchResultsDropdown
from modules.gis.services.layer_registry import get_default_layer_registry
from styles.map_icons import (
    icon_clear,
    icon_clue,
    icon_coordinate_entry,
    icon_extent,
    icon_hazard,
    icon_marker,
    icon_measure,
    icon_my_location,
    icon_next_extent,
    icon_pan,
    icon_prev_extent,
    icon_search,
    icon_select,
    icon_task_area,
    icon_zoom_in,
    icon_zoom_out,
    icon_zoom_to_selection,
)

if TYPE_CHECKING:
    from modules.gis.map_window.incident_map_window import IncidentMapWindow


class HomeTab(RibbonTabPage):
    def __init__(self, window: "IncidentMapWindow", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._window = window
        self._layer_registry = get_default_layer_registry()

        self.add_group(self._build_navigation_group())
        self.add_group(self._build_find_group())
        self.add_group(self._build_operational_view_group())
        self.add_group(self._build_quick_add_group())
        self.add_group(self._build_selection_group())
        self.add_group(self._build_map_utilities_group())

    # -- Navigation -------------------------------------------------------
    def _build_navigation_group(self) -> RibbonGroup:
        group = RibbonGroup("Navigation", self)
        canvas = self._window.map_canvas

        pan_btn = group.add_button(
            "Pan",
            icon=icon_pan(),
            checkable=True,
            on_click=lambda: canvas.activate_tool(TOOL_PAN),
        )
        select_btn = group.add_button(
            "Select",
            icon=icon_select(),
            checkable=True,
            on_click=lambda: canvas.activate_tool(TOOL_SELECT),
        )
        # Opposite-action pairs share one column of two small buttons
        # instead of each taking a full primary slot.
        zoom_in_btn, zoom_out_btn = group.add_button_pair(
            dict(
                text="Zoom In",
                icon=icon_zoom_in(),
                checkable=True,
                tooltip="Zoom in by drawing a box",
                on_click=lambda: canvas.activate_tool(TOOL_ZOOM_IN_BOX),
            ),
            dict(
                text="Zoom Out",
                icon=icon_zoom_out(),
                checkable=True,
                tooltip="Zoom out by drawing a box",
                on_click=lambda: canvas.activate_tool(TOOL_ZOOM_OUT_BOX),
            ),
        )
        group.add_button_pair(
            dict(
                text="Prev",
                icon=icon_prev_extent(),
                tooltip="Previous extent",
                on_click=canvas.go_to_previous_extent,
            ),
            dict(
                text="Next",
                icon=icon_next_extent(),
                tooltip="Next extent",
                on_click=canvas.go_to_next_extent,
            ),
        )

        tool_buttons = {TOOL_PAN: pan_btn, TOOL_SELECT: select_btn, TOOL_ZOOM_IN_BOX: zoom_in_btn, TOOL_ZOOM_OUT_BOX: zoom_out_btn}

        def _sync_checked(new_tool: str) -> None:
            for tool_key, button in tool_buttons.items():
                button.setChecked(tool_key == new_tool)

        canvas.toolChanged.connect(_sync_checked)
        pan_btn.setChecked(True)
        return group

    # -- Find / Go To -------------------------------------------------------
    def _build_find_group(self) -> RibbonGroup:
        group = RibbonGroup("Find / Go To", self)
        search_edit = QLineEdit(self)
        search_edit.setPlaceholderText("Search features or address…")
        search_edit.setMinimumWidth(160)
        search_edit.textEdited.connect(self._window.search.query_local_debounced)
        search_edit.returnPressed.connect(lambda: self._window.on_geocoder_search(search_edit.text()))
        group.add_widget(search_edit)

        self._search_dropdown = SearchResultsDropdown(search_edit)
        self._window.search.localResultsReady.connect(self._search_dropdown.set_local_results)
        self._window.search.geocodeResultReady.connect(self._search_dropdown.set_geocode_result)
        self._search_dropdown.featureActivated.connect(self._window.on_search_feature_activated)
        self._search_dropdown.geocodeActivated.connect(
            lambda result: self._window.map_canvas.center_on(result.latitude, result.longitude, 15)
        )

        group.add_button(
            "Search",
            icon=icon_search(),
            on_click=lambda: self._window.on_geocoder_search(search_edit.text()),
        )
        group.add_button(
            "Coords",
            icon=icon_coordinate_entry(),
            tooltip="Coordinate Entry",
            on_click=self._window.open_coordinate_entry_dialog,
        )
        group.add_button(
            "Location",
            icon=icon_my_location(),
            tooltip="My Location",
            on_click=self._window.on_go_to_my_location,
        )
        return group

    # -- Operational View -----------------------------------------------------
    def _build_operational_view_group(self) -> RibbonGroup:
        group = RibbonGroup("Operational View", self, wrap=True)
        extent_icon = icon_extent()
        group.add_button("Incident", icon=extent_icon, tooltip="Incident Extent", on_click=self._window.on_zoom_to_incident)
        group.add_button("Teams", icon=extent_icon, tooltip="Teams Extent", on_click=self._window.on_zoom_to_teams)
        group.add_button("Tasks", icon=extent_icon, tooltip="Tasks Extent", on_click=self._window.on_zoom_to_tasks)
        return group

    # -- Quick Add -----------------------------------------------------------
    def _build_quick_add_group(self) -> RibbonGroup:
        group = RibbonGroup("Quick Add", self, wrap=True)
        group.add_button("Marker", icon=icon_marker(), on_click=lambda: self._window.arm_quick_add("marker"))
        group.add_button("Hazard", icon=icon_hazard(), on_click=lambda: self._window.arm_quick_add("hazard"))
        group.add_button("Clue", icon=icon_clue(), on_click=lambda: self._window.arm_quick_add("clue"))
        group.add_button(
            "Task Area",
            icon=icon_task_area(),
            on_click=lambda: self._window.arm_quick_add("task_area"),
        )
        return group

    # -- Selection -------------------------------------------------------
    def _build_selection_group(self) -> RibbonGroup:
        group = RibbonGroup("Selection", self)
        group.add_button_pair(
            dict(text="Clear", icon=icon_clear(), tooltip="Clear Selection", on_click=self._window.on_clear_selection),
            dict(text="Zoom", icon=icon_zoom_to_selection(), tooltip="Zoom to Selection", on_click=self._window.on_zoom_to_selection),
        )
        return group

    # -- Map Utilities -----------------------------------------------------
    def _build_map_utilities_group(self) -> RibbonGroup:
        group = RibbonGroup("Map Utilities", self, wrap=True)
        group.add_button("Measure", icon=icon_measure(), checkable=True)

        basemap_menu = QMenu(self)
        for key, config in BASEMAPS.items():
            action = basemap_menu.addAction(str(config["label"]))
            action.triggered.connect(lambda _checked=False, k=key: self._window.map_canvas.set_basemap(k))
        group.add_menu_button("Basemap", basemap_menu)

        layers_menu = QMenu(self)
        for layer in self._layer_registry.list_layers():
            action = layers_menu.addAction(layer.name)
            action.setCheckable(True)
            action.setChecked(True)
            action.toggled.connect(lambda checked, lk=layer.layer_key: self._window.on_toggle_layer(lk, checked))
        layers_menu.addSeparator()
        open_manager_action = layers_menu.addAction("Open Layer Manager…")
        open_manager_action.triggered.connect(self._window.on_open_layer_manager)
        group.add_menu_button("Layers", layers_menu)
        return group
