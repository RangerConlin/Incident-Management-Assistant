"""Smoke-tests HomeTab and IncidentTab against a double of IncidentMapWindow.

Earlier ribbon tests (test_ribbon_group.py, test_ribbon_flow_layout.py) only
exercise RibbonGroup/FlowLayout in isolation. This file builds the real
HomeTab/IncidentTab from modules/gis/map_window/ribbon/ against a lightweight
stand-in for IncidentMapWindow, so the actual button wiring in those two
files — not just the generic RibbonGroup API — gets constructed and
clicked.

A real IncidentMapWindow isn't used here: it builds a QWebEngineView-backed
MapCanvas and a SpatialRepository that needs a live incident/DB connection,
neither of which this suite instantiates elsewhere. FakeMapCanvas/FakeWindow
below implement just the surface HomeTab/IncidentTab actually call (see the
`self._window.xxx` references in home_tab.py/incident_tab.py).

Requires QT_QPA_PLATFORM=offscreen (see docs/archive/design-documents/Instructions/
testing_and_qa.md) since it instantiates real Qt widgets.
"""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QApplication, QToolButton

from modules.gis.map_window.ribbon.home_tab import HomeTab
from modules.gis.map_window.ribbon.incident_tab import IncidentTab


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication([])
    yield app


class FakeMapCanvas(QObject):
    toolChanged = Signal(str)

    def __init__(self) -> None:
        super().__init__()
        self.calls: list[tuple] = []

    def activate_tool(self, tool_key: str) -> None:
        self.calls.append(("activate_tool", tool_key))
        self.toolChanged.emit(tool_key)

    def go_to_previous_extent(self) -> None:
        self.calls.append(("go_to_previous_extent",))

    def go_to_next_extent(self) -> None:
        self.calls.append(("go_to_next_extent",))

    def set_basemap(self, key: str) -> None:
        self.calls.append(("set_basemap", key))

    def center_on(self, lat: float, lon: float, zoom: int) -> None:
        self.calls.append(("center_on", lat, lon, zoom))


class FakeSearch(QObject):
    localResultsReady = Signal(list)
    geocodeResultReady = Signal(object)

    def __init__(self) -> None:
        super().__init__()
        self.calls: list[tuple] = []

    def query_local_debounced(self, text: str) -> None:
        self.calls.append(("query_local_debounced", text))


class FakeWindow:
    """Implements exactly the `self._window.*` surface HomeTab/IncidentTab
    reference, recording every call so tests can assert on wiring without
    depending on what each callback actually does in the real window."""

    def __init__(self) -> None:
        self.map_canvas = FakeMapCanvas()
        self.search = FakeSearch()
        self.calls: list[tuple] = []

    def _record(self, name: str, *args) -> None:
        self.calls.append((name,) + args)

    # -- Home tab callbacks ------------------------------------------------
    def on_geocoder_search(self, text: str) -> None:
        self._record("on_geocoder_search", text)

    def on_go_to_my_location(self) -> None:
        self._record("on_go_to_my_location")

    def on_zoom_to_incident(self) -> None:
        self._record("on_zoom_to_incident")

    def on_zoom_to_teams(self) -> None:
        self._record("on_zoom_to_teams")

    def on_zoom_to_tasks(self) -> None:
        self._record("on_zoom_to_tasks")

    def arm_quick_add(self, kind: str) -> None:
        self._record("arm_quick_add", kind)

    def on_clear_selection(self) -> None:
        self._record("on_clear_selection")

    def on_zoom_to_selection(self) -> None:
        self._record("on_zoom_to_selection")

    def on_open_layer_manager(self) -> None:
        self._record("on_open_layer_manager")

    def open_coordinate_entry_dialog(self) -> None:
        self._record("open_coordinate_entry_dialog")

    def on_search_feature_activated(self, feature_id: str) -> None:
        self._record("on_search_feature_activated", feature_id)

    def on_toggle_layer(self, layer_key: str, checked: bool) -> None:
        self._record("on_toggle_layer", layer_key, checked)

    # -- Incident tab callbacks ---------------------------------------------
    def start_operational_point(self, feature_type: str) -> None:
        self._record("start_operational_point", feature_type)

    def start_operational_line(self, feature_type: str, subtype: str | None = None) -> None:
        self._record("start_operational_line", feature_type, subtype)

    def start_operational_area(self, feature_type: str, subtype: str | None = None) -> None:
        self._record("start_operational_area", feature_type, subtype)

    def activate_draw_tool(self, tool_key: str) -> None:
        self._record("activate_draw_tool", tool_key)

    def on_edit_vertices(self) -> None:
        self._record("on_edit_vertices")

    def on_move_feature(self) -> None:
        self._record("on_move_feature")

    def on_delete_selected_feature(self) -> None:
        self._record("on_delete_selected_feature")

    def open_buffer_dialog(self) -> None:
        self._record("open_buffer_dialog")


@pytest.fixture
def fake_window() -> FakeWindow:
    return FakeWindow()


# -- HomeTab --------------------------------------------------------------
def test_home_tab_builds_all_groups(qapp, fake_window):
    tab = HomeTab(fake_window)
    titles = {group._title for group in tab._groups}  # noqa: SLF001 - test-only introspection
    assert titles == {
        "Navigation",
        "Find / Go To",
        "Operational View",
        "Quick Add",
        "Selection",
        "Map Utilities",
    }


def test_home_tab_pan_select_are_primary_buttons(qapp, fake_window):
    tab = HomeTab(fake_window)
    nav_group = next(g for g in tab._groups if g._title == "Navigation")  # noqa: SLF001
    pan_button = nav_group._slots_row.itemAt(0).widget()  # noqa: SLF001
    assert pan_button.text() == "Pan"
    assert pan_button.isChecked()  # Pan starts as the active tool.


def test_home_tab_zoom_pair_activates_map_canvas_tool(qapp, fake_window):
    tab = HomeTab(fake_window)
    canvas = fake_window.map_canvas
    zoom_in = next(b for b in tab.findChildren(QToolButton) if b.text() == "Zoom In")
    zoom_in.click()
    assert ("activate_tool", "zoom_in_box") in canvas.calls


def test_home_tab_search_button_calls_window(qapp, fake_window):
    tab = HomeTab(fake_window)
    search_button = next(b for b in tab.findChildren(QToolButton) if b.text() == "Search")
    search_button.click()
    assert any(call[0] == "on_geocoder_search" for call in fake_window.calls)


def test_home_tab_quick_add_buttons_call_window(qapp, fake_window):
    tab = HomeTab(fake_window)
    marker_button = next(b for b in tab.findChildren(QToolButton) if b.text() == "Marker")
    marker_button.click()
    assert ("arm_quick_add", "marker") in fake_window.calls


def test_home_tab_selection_pair_calls_window(qapp, fake_window):
    tab = HomeTab(fake_window)
    clear_button = next(b for b in tab.findChildren(QToolButton) if b.text() == "Clear")
    clear_button.click()
    assert ("on_clear_selection",) in fake_window.calls


# -- IncidentTab ------------------------------------------------------------
def test_incident_tab_builds_all_groups(qapp, fake_window):
    tab = IncidentTab(fake_window)
    titles = {group._title for group in tab._groups}  # noqa: SLF001
    assert titles == {
        "Operational Points",
        "Operational Lines",
        "Operational Areas",
        "Draw",
        "Edit",
        "Search Generators",
        "Convert",
    }


def test_incident_tab_search_generator_pair_is_one_column(qapp, fake_window):
    tab = IncidentTab(fake_window)
    group = next(g for g in tab._groups if g._title == "Search Generators")  # noqa: SLF001
    column = group._slots_row.itemAt(0).widget()  # noqa: SLF001 - the one pair column
    buttons = column.findChildren(QToolButton)
    assert {b.text() for b in buttons} == {"Search Grid", "Search Pattern"}


def test_incident_tab_draw_tool_click_activates_tool(qapp, fake_window):
    tab = IncidentTab(fake_window)
    point_button = next(b for b in tab.findChildren(QToolButton) if b.text() == "Point")
    point_button.click()
    assert ("activate_draw_tool", "draw_point") in fake_window.calls
