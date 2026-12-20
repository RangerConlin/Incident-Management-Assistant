from __future__ import annotations

import weakref
from typing import Callable, Dict, Literal, cast

try:  # pragma: no cover - allow running without Qt libraries
    from PySide6.QtCore import QObject, Signal
    from PySide6.QtGui import QColor, QPalette, QBrush
    from PySide6.QtWidgets import QApplication, QWidget
    import shiboken6
except ImportError:  # pragma: no cover
    shiboken6 = None  # type: ignore[assignment]

    class Signal:  # lightweight signal emulation for tests
        def __init__(self, *_, **__):
            self._subs: list[Callable] = []

        def connect(self, callback: Callable) -> None:
            self._subs.append(callback)

        def emit(self, *args, **kwargs) -> None:
            for cb in list(self._subs):
                try:
                    cb(*args, **kwargs)
                except Exception:
                    pass

        def disconnect(self, callback: Callable) -> None:
            if callback in self._subs:
                self._subs.remove(callback)

    class QObject:  # pragma: no cover - stub
        pass

    class QColor:  # simple RGB container
        def __init__(self, *args):
            if not args:
                self._r = self._g = self._b = 0
            elif isinstance(args[0], str):
                value = args[0].lstrip("#")
                if len(value) >= 6:
                    self._r = int(value[0:2], 16)
                    self._g = int(value[2:4], 16)
                    self._b = int(value[4:6], 16)
                else:
                    self._r = self._g = self._b = 0
            else:
                r, g, b = (list(args) + [0, 0, 0])[:3]
                self._r, self._g, self._b = int(r), int(g), int(b)

        def red(self) -> int:
            return self._r

        def green(self) -> int:
            return self._g

        def blue(self) -> int:
            return self._b

    class QBrush:  # pragma: no cover - stub
        def __init__(self, color: "QColor"):
            self._color = color

        def color(self) -> "QColor":
            return self._color

    class QPalette:  # pragma: no cover - stub storing values
        def __init__(self):
            self._colors: Dict[int, QColor] = {}

        def setColor(self, role: int, color: "QColor") -> None:
            self._colors[role] = color

    class _StubSignal:
        def connect(self, *_args, **_kwargs) -> None:
            pass

    class QWidget:  # pragma: no cover - stub
        destroyed = _StubSignal()

    class QApplication:  # pragma: no cover - stub
        def __init__(self, *_args, **_kwargs):
            pass

        def setPalette(self, *_args, **_kwargs) -> None:
            pass

from styles.profiles import get_profile_name, load_profile

_initial_profile = get_profile_name()
if _initial_profile not in {"light", "dark"}:
    _initial_profile = "light"

THEME_NAME: Literal["light", "dark"] = cast(Literal["light", "dark"], _initial_profile)


class StyleBus(QObject):
    """Signal bus for style/theme changes."""

    THEME_CHANGED = Signal(str)


style_bus = StyleBus()


def _ensure_qcolor(value: str | tuple[int, int, int] | QColor) -> QColor:
    if isinstance(value, QColor):
        return value
    if isinstance(value, (tuple, list)):
        r, g, b = (list(value) + [0, 0, 0])[:3]
        return QColor(int(r), int(g), int(b))
    return QColor(str(value))


def _build_palette(profile_module) -> Dict[str, QColor]:
    data = getattr(profile_module, "PALETTE", {})
    return {key: _ensure_qcolor(value) for key, value in data.items()}


def _build_status(profile_module, attribute: str) -> Dict[str, Dict[str, QBrush]]:
    data = getattr(profile_module, attribute, {})
    mapping: Dict[str, Dict[str, QBrush]] = {}
    for key, colors in data.items():
        bg = _ensure_qcolor(colors.get("bg", "#000000"))
        fg = _ensure_qcolor(colors.get("fg", "#ffffff"))
        mapping[key] = {"bg": QBrush(bg), "fg": QBrush(fg)}
    return mapping


def _build_flat_colors(profile_module, attribute: str) -> Dict[str, QColor]:
    data = getattr(profile_module, attribute, {})
    return {key: _ensure_qcolor(value) for key, value in data.items()}


def _build_single_color(profile_module, attribute: str) -> QColor:
    return _ensure_qcolor(getattr(profile_module, attribute, "#000000"))


def _build_color_groups(profile_module, attribute: str) -> Dict[str, Dict[str, QColor]]:
    """Like `_build_status`, but keeps every named color in each group (not just bg/fg)."""
    data = getattr(profile_module, attribute, {})
    return {
        key: {name: _ensure_qcolor(value) for name, value in colors.items()}
        for key, colors in data.items()
    }


def _build_team_types(profile_module) -> Dict[str, QColor]:
    return _build_flat_colors(profile_module, "TEAM_TYPE_COLORS")


def _build_team_type_text_colors(profile_module) -> Dict[str, QColor]:
    return _build_flat_colors(profile_module, "TEAM_TYPE_TEXT_COLORS")


_LIGHT_PROFILE = load_profile("light")
_DARK_PROFILE = load_profile("dark")

_LIGHT_PALETTE: Dict[str, QColor] = _build_palette(_LIGHT_PROFILE)
_DARK_PALETTE: Dict[str, QColor] = _build_palette(_DARK_PROFILE)

_TASK_STATUS_LIGHT: Dict[str, Dict[str, QBrush]] = _build_status(_LIGHT_PROFILE, "TASK_STATUS")
_TASK_STATUS_DARK: Dict[str, Dict[str, QBrush]] = _build_status(_DARK_PROFILE, "TASK_STATUS")

_OBJECTIVE_STATUS_LIGHT: Dict[str, Dict[str, QBrush]] = _build_status(_LIGHT_PROFILE, "OBJECTIVE_STATUS")
_OBJECTIVE_STATUS_DARK: Dict[str, Dict[str, QBrush]] = _build_status(_DARK_PROFILE, "OBJECTIVE_STATUS")

_SEGMENT_PLANNING_STATUS_LIGHT: Dict[str, Dict[str, QBrush]] = _build_status(_LIGHT_PROFILE, "SEGMENT_PLANNING_STATUS")
_SEGMENT_PLANNING_STATUS_DARK: Dict[str, Dict[str, QBrush]] = _build_status(_DARK_PROFILE, "SEGMENT_PLANNING_STATUS")
_SEGMENT_SEARCH_STATUS_LIGHT: Dict[str, Dict[str, QBrush]] = _build_status(_LIGHT_PROFILE, "SEGMENT_SEARCH_STATUS")
_SEGMENT_SEARCH_STATUS_DARK: Dict[str, Dict[str, QBrush]] = _build_status(_DARK_PROFILE, "SEGMENT_SEARCH_STATUS")
_SEGMENT_REVIEW_STATUS_LIGHT: Dict[str, Dict[str, QBrush]] = _build_status(_LIGHT_PROFILE, "SEGMENT_REVIEW_STATUS")
_SEGMENT_REVIEW_STATUS_DARK: Dict[str, Dict[str, QBrush]] = _build_status(_DARK_PROFILE, "SEGMENT_REVIEW_STATUS")

_OBJECTIVE_PRIORITY_LIGHT: Dict[str, Dict[str, QBrush]] = _build_status(_LIGHT_PROFILE, "OBJECTIVE_PRIORITY")
_OBJECTIVE_PRIORITY_DARK: Dict[str, Dict[str, QBrush]] = _build_status(_DARK_PROFILE, "OBJECTIVE_PRIORITY")

_OPERATIONAL_PERIOD_STATUS_LIGHT: Dict[str, Dict[str, QBrush]] = _build_status(_LIGHT_PROFILE, "OPERATIONAL_PERIOD_STATUS")
_OPERATIONAL_PERIOD_STATUS_DARK: Dict[str, Dict[str, QBrush]] = _build_status(_DARK_PROFILE, "OPERATIONAL_PERIOD_STATUS")

_MEETING_STATUS_LIGHT: Dict[str, Dict[str, QBrush]] = _build_status(_LIGHT_PROFILE, "MEETING_STATUS")
_MEETING_STATUS_DARK: Dict[str, Dict[str, QBrush]] = _build_status(_DARK_PROFILE, "MEETING_STATUS")

_EVENT_SCHEDULE_STATUS_LIGHT: Dict[str, Dict[str, QBrush]] = _build_status(_LIGHT_PROFILE, "EVENT_SCHEDULE_STATUS")
_EVENT_SCHEDULE_STATUS_DARK: Dict[str, Dict[str, QBrush]] = _build_status(_DARK_PROFILE, "EVENT_SCHEDULE_STATUS")

_CHECKLIST_STATUS_LIGHT: Dict[str, Dict[str, QBrush]] = _build_status(_LIGHT_PROFILE, "CHECKLIST_STATUS")
_CHECKLIST_STATUS_DARK: Dict[str, Dict[str, QBrush]] = _build_status(_DARK_PROFILE, "CHECKLIST_STATUS")

_SITREP_STATUS_LIGHT: Dict[str, Dict[str, QBrush]] = _build_status(_LIGHT_PROFILE, "SITREP_STATUS")
_SITREP_STATUS_DARK: Dict[str, Dict[str, QBrush]] = _build_status(_DARK_PROFILE, "SITREP_STATUS")

_NARRATIVE_STATUS_LIGHT: Dict[str, Dict[str, QBrush]] = _build_status(_LIGHT_PROFILE, "NARRATIVE_STATUS")
_NARRATIVE_STATUS_DARK: Dict[str, Dict[str, QBrush]] = _build_status(_DARK_PROFILE, "NARRATIVE_STATUS")

_TEAM_STATUS_LIGHT: Dict[str, Dict[str, QBrush]] = _build_status(_LIGHT_PROFILE, "TEAM_STATUS")
_TEAM_STATUS_DARK: Dict[str, Dict[str, QBrush]] = _build_status(_DARK_PROFILE, "TEAM_STATUS")

_CONNECTION_STATUS_LIGHT: Dict[str, Dict[str, QBrush]] = _build_status(_LIGHT_PROFILE, "CONNECTION_STATUS")
_CONNECTION_STATUS_DARK: Dict[str, Dict[str, QBrush]] = _build_status(_DARK_PROFILE, "CONNECTION_STATUS")

_CHAT_BUBBLE_LIGHT: Dict[str, Dict[str, QColor]] = _build_color_groups(_LIGHT_PROFILE, "CHAT_BUBBLE")
_CHAT_BUBBLE_DARK: Dict[str, Dict[str, QColor]] = _build_color_groups(_DARK_PROFILE, "CHAT_BUBBLE")

_RESOURCE_STATUS_LIGHT: Dict[str, Dict[str, QBrush]] = _build_status(_LIGHT_PROFILE, "RESOURCE_STATUS")
_RESOURCE_STATUS_DARK: Dict[str, Dict[str, QBrush]] = _build_status(_DARK_PROFILE, "RESOURCE_STATUS")

_FINANCE_ESTIMATE_STATUS_LIGHT: Dict[str, Dict[str, QBrush]] = _build_status(_LIGHT_PROFILE, "FINANCE_ESTIMATE_STATUS")
_FINANCE_ESTIMATE_STATUS_DARK: Dict[str, Dict[str, QBrush]] = _build_status(_DARK_PROFILE, "FINANCE_ESTIMATE_STATUS")

_VALIDATION_STATUS_LIGHT: Dict[str, Dict[str, QBrush]] = _build_status(_LIGHT_PROFILE, "VALIDATION_STATUS")
_VALIDATION_STATUS_DARK: Dict[str, Dict[str, QBrush]] = _build_status(_DARK_PROFILE, "VALIDATION_STATUS")

_INTEL_SUBJECT_STATUS_LIGHT: Dict[str, Dict[str, QBrush]] = _build_status(_LIGHT_PROFILE, "INTEL_SUBJECT_STATUS")
_INTEL_SUBJECT_STATUS_DARK: Dict[str, Dict[str, QBrush]] = _build_status(_DARK_PROFILE, "INTEL_SUBJECT_STATUS")

_INTEL_ASSESSMENT_STATUS_LIGHT: Dict[str, Dict[str, QBrush]] = _build_status(_LIGHT_PROFILE, "INTEL_ASSESSMENT_STATUS")
_INTEL_ASSESSMENT_STATUS_DARK: Dict[str, Dict[str, QBrush]] = _build_status(_DARK_PROFILE, "INTEL_ASSESSMENT_STATUS")

_INTEL_ITEM_STATUS_LIGHT: Dict[str, Dict[str, QBrush]] = _build_status(_LIGHT_PROFILE, "INTEL_ITEM_STATUS")
_INTEL_ITEM_STATUS_DARK: Dict[str, Dict[str, QBrush]] = _build_status(_DARK_PROFILE, "INTEL_ITEM_STATUS")

_INTEL_LEAD_STATUS_LIGHT: Dict[str, Dict[str, QBrush]] = _build_status(_LIGHT_PROFILE, "INTEL_LEAD_STATUS")
_INTEL_LEAD_STATUS_DARK: Dict[str, Dict[str, QBrush]] = _build_status(_DARK_PROFILE, "INTEL_LEAD_STATUS")

_INTEL_ENTITY_COLORS_LIGHT: Dict[str, Dict[str, QBrush]] = _build_status(_LIGHT_PROFILE, "INTEL_ENTITY_COLORS")
_INTEL_ENTITY_COLORS_DARK: Dict[str, Dict[str, QBrush]] = _build_status(_DARK_PROFILE, "INTEL_ENTITY_COLORS")

_INTEL_PRIORITY_COLORS_LIGHT: Dict[str, Dict[str, QBrush]] = _build_status(_LIGHT_PROFILE, "INTEL_PRIORITY_COLORS")
_INTEL_PRIORITY_COLORS_DARK: Dict[str, Dict[str, QBrush]] = _build_status(_DARK_PROFILE, "INTEL_PRIORITY_COLORS")

_INTEL_TREND_COLORS_LIGHT: Dict[str, QColor] = _build_flat_colors(_LIGHT_PROFILE, "INTEL_TREND_COLORS")
_INTEL_TREND_COLORS_DARK: Dict[str, QColor] = _build_flat_colors(_DARK_PROFILE, "INTEL_TREND_COLORS")

_LIAISON_AGENCY_STATUS_LIGHT: Dict[str, Dict[str, QBrush]] = _build_status(_LIGHT_PROFILE, "LIAISON_AGENCY_STATUS")
_LIAISON_AGENCY_STATUS_DARK: Dict[str, Dict[str, QBrush]] = _build_status(_DARK_PROFILE, "LIAISON_AGENCY_STATUS")

_LIAISON_PRIORITY_LIGHT: Dict[str, Dict[str, QBrush]] = _build_status(_LIGHT_PROFILE, "LIAISON_PRIORITY")
_LIAISON_PRIORITY_DARK: Dict[str, Dict[str, QBrush]] = _build_status(_DARK_PROFILE, "LIAISON_PRIORITY")

_LIAISON_REPORT_STATE_LIGHT: Dict[str, Dict[str, QBrush]] = _build_status(_LIGHT_PROFILE, "LIAISON_REPORT_STATE")
_LIAISON_REPORT_STATE_DARK: Dict[str, Dict[str, QBrush]] = _build_status(_DARK_PROFILE, "LIAISON_REPORT_STATE")

_MEDICAL_PLAN_STATUS_LIGHT: Dict[str, Dict[str, QBrush]] = _build_status(_LIGHT_PROFILE, "MEDICAL_PLAN_STATUS")
_MEDICAL_PLAN_STATUS_DARK: Dict[str, Dict[str, QBrush]] = _build_status(_DARK_PROFILE, "MEDICAL_PLAN_STATUS")

_APPROVAL_STATUS_LIGHT: Dict[str, Dict[str, QBrush]] = _build_status(_LIGHT_PROFILE, "APPROVAL_STATUS")
_APPROVAL_STATUS_DARK: Dict[str, Dict[str, QBrush]] = _build_status(_DARK_PROFILE, "APPROVAL_STATUS")

_APPROVAL_STEP_STATUS_LIGHT: Dict[str, Dict[str, QBrush]] = _build_status(_LIGHT_PROFILE, "APPROVAL_STEP_STATUS")
_APPROVAL_STEP_STATUS_DARK: Dict[str, Dict[str, QBrush]] = _build_status(_DARK_PROFILE, "APPROVAL_STEP_STATUS")

_APPROVAL_AWAITING_ME_COLOR_LIGHT: QColor = _build_single_color(_LIGHT_PROFILE, "APPROVAL_AWAITING_ME_COLOR")
_APPROVAL_AWAITING_ME_COLOR_DARK: QColor = _build_single_color(_DARK_PROFILE, "APPROVAL_AWAITING_ME_COLOR")

_LIAISON_REQUEST_STATUS_LIGHT: Dict[str, Dict[str, QBrush]] = _build_status(_LIGHT_PROFILE, "LIAISON_REQUEST_STATUS")
_LIAISON_REQUEST_STATUS_DARK: Dict[str, Dict[str, QBrush]] = _build_status(_DARK_PROFILE, "LIAISON_REQUEST_STATUS")

_WA_PLANNING_STATUS_LIGHT: Dict[str, Dict[str, QBrush]] = _build_status(_LIGHT_PROFILE, "WA_PLANNING_STATUS")
_WA_PLANNING_STATUS_DARK: Dict[str, Dict[str, QBrush]] = _build_status(_DARK_PROFILE, "WA_PLANNING_STATUS")

_WA_SAFETY_STATUS_LIGHT: Dict[str, Dict[str, QBrush]] = _build_status(_LIGHT_PROFILE, "WA_SAFETY_STATUS")
_WA_SAFETY_STATUS_DARK: Dict[str, Dict[str, QBrush]] = _build_status(_DARK_PROFILE, "WA_SAFETY_STATUS")

_WA_RESOURCE_STATUS_LIGHT: Dict[str, Dict[str, QBrush]] = _build_status(_LIGHT_PROFILE, "WA_RESOURCE_STATUS")
_WA_RESOURCE_STATUS_DARK: Dict[str, Dict[str, QBrush]] = _build_status(_DARK_PROFILE, "WA_RESOURCE_STATUS")

_WA_PRIORITY_LIGHT: Dict[str, Dict[str, QBrush]] = _build_status(_LIGHT_PROFILE, "WA_PRIORITY")
_WA_PRIORITY_DARK: Dict[str, Dict[str, QBrush]] = _build_status(_DARK_PROFILE, "WA_PRIORITY")

_WEATHER_SEVERITY_LIGHT: Dict[str, Dict[str, QBrush]] = _build_status(_LIGHT_PROFILE, "WEATHER_SEVERITY")
_WEATHER_SEVERITY_DARK: Dict[str, Dict[str, QBrush]] = _build_status(_DARK_PROFILE, "WEATHER_SEVERITY")

_light_team_types = _build_team_types(_LIGHT_PROFILE)
_dark_team_types = _build_team_types(_DARK_PROFILE)
if not _dark_team_types:
    _dark_team_types = _light_team_types

_TEAM_TYPE_COLOR_TABLE: Dict[str, Dict[str, QColor]] = {
    "light": _light_team_types,
    "dark": _dark_team_types,
}

TEAM_TYPE_COLORS: Dict[str, QColor] = _TEAM_TYPE_COLOR_TABLE.get(THEME_NAME, _light_team_types)

_TEAM_TYPE_TEXT_COLOR_TABLE: Dict[str, Dict[str, QColor]] = {
    "light": _build_team_type_text_colors(_LIGHT_PROFILE),
    "dark": _build_team_type_text_colors(_DARK_PROFILE),
}


def team_type_text_colors() -> Dict[str, QColor]:
    return _TEAM_TYPE_TEXT_COLOR_TABLE.get(THEME_NAME, {})


_MAP_SYMBOL_COLORS_LIGHT: Dict[str, QColor] = _build_flat_colors(_LIGHT_PROFILE, "MAP_SYMBOL_COLORS")
_MAP_SYMBOL_COLORS_DARK: Dict[str, QColor] = _build_flat_colors(_DARK_PROFILE, "MAP_SYMBOL_COLORS")

_RIBBON_COLORS_LIGHT: Dict[str, QColor] = _build_flat_colors(_LIGHT_PROFILE, "RIBBON_COLORS")
_RIBBON_COLORS_DARK: Dict[str, QColor] = _build_flat_colors(_DARK_PROFILE, "RIBBON_COLORS")


def map_symbol_colors() -> Dict[str, QColor]:
    return _MAP_SYMBOL_COLORS_LIGHT if THEME_NAME == "light" else _MAP_SYMBOL_COLORS_DARK


_MARKER_COLORS_LIGHT: Dict[str, QColor] = _build_flat_colors(_LIGHT_PROFILE, "MARKER_COLORS")
_MARKER_COLORS_DARK: Dict[str, QColor] = _build_flat_colors(_DARK_PROFILE, "MARKER_COLORS")


def marker_colors() -> Dict[str, QColor]:
    return _MARKER_COLORS_LIGHT if THEME_NAME == "light" else _MARKER_COLORS_DARK


def ribbon_colors() -> Dict[str, QColor]:
    return _RIBBON_COLORS_LIGHT if THEME_NAME == "light" else _RIBBON_COLORS_DARK


def get_palette() -> Dict[str, QColor]:
    """Return the active palette colors."""
    return _LIGHT_PALETTE if THEME_NAME == "light" else _DARK_PALETTE


def apply_app_palette(app: QApplication) -> None:
    """Apply the current palette to the application."""
    pal = QPalette()
    p = get_palette()
    pal.setColor(QPalette.Window, p["bg"])
    pal.setColor(QPalette.Base, p["bg"])
    pal.setColor(QPalette.AlternateBase, p["muted"])
    pal.setColor(QPalette.WindowText, p["fg"])
    pal.setColor(QPalette.Text, p["fg"])
    pal.setColor(QPalette.ButtonText, p["fg"])
    pal.setColor(QPalette.Button, p["bg"])
    pal.setColor(QPalette.Highlight, p["accent"])
    pal.setColor(QPalette.BrightText, p["fg"])
    app.setPalette(pal)


def set_theme(name: str) -> None:
    """Set the current theme and emit change signal."""
    global THEME_NAME, TEAM_TYPE_COLORS
    name = name.lower()
    if name not in {"light", "dark"}:
        return
    if name == THEME_NAME:
        return
    THEME_NAME = name
    TEAM_TYPE_COLORS = _TEAM_TYPE_COLOR_TABLE.get(name, _light_team_types)
    style_bus.THEME_CHANGED.emit(name)


def team_status_colors() -> Dict[str, Dict[str, QBrush]]:
    return _TEAM_STATUS_LIGHT if THEME_NAME == "light" else _TEAM_STATUS_DARK


def team_status_light_colors() -> Dict[str, Dict[str, QBrush]]:
    """Return team-status colors from the light palette regardless of theme."""

    return _TEAM_STATUS_LIGHT


def connection_status_colors() -> Dict[str, Dict[str, QBrush]]:
    return _CONNECTION_STATUS_LIGHT if THEME_NAME == "light" else _CONNECTION_STATUS_DARK


def chat_bubble_colors() -> Dict[str, Dict[str, QColor]]:
    return _CHAT_BUBBLE_LIGHT if THEME_NAME == "light" else _CHAT_BUBBLE_DARK


def task_status_colors() -> Dict[str, Dict[str, QBrush]]:
    return _TASK_STATUS_LIGHT if THEME_NAME == "light" else _TASK_STATUS_DARK


def objective_status_colors() -> Dict[str, Dict[str, QBrush]]:
    return _OBJECTIVE_STATUS_LIGHT if THEME_NAME == "light" else _OBJECTIVE_STATUS_DARK


def objective_priority_colors() -> Dict[str, Dict[str, QBrush]]:
    return _OBJECTIVE_PRIORITY_LIGHT if THEME_NAME == "light" else _OBJECTIVE_PRIORITY_DARK


def segment_planning_status_colors() -> Dict[str, Dict[str, QBrush]]:
    return _SEGMENT_PLANNING_STATUS_LIGHT if THEME_NAME == "light" else _SEGMENT_PLANNING_STATUS_DARK


def segment_search_status_colors() -> Dict[str, Dict[str, QBrush]]:
    return _SEGMENT_SEARCH_STATUS_LIGHT if THEME_NAME == "light" else _SEGMENT_SEARCH_STATUS_DARK


def segment_review_status_colors() -> Dict[str, Dict[str, QBrush]]:
    return _SEGMENT_REVIEW_STATUS_LIGHT if THEME_NAME == "light" else _SEGMENT_REVIEW_STATUS_DARK


def operational_period_status_colors() -> Dict[str, Dict[str, QBrush]]:
    return _OPERATIONAL_PERIOD_STATUS_LIGHT if THEME_NAME == "light" else _OPERATIONAL_PERIOD_STATUS_DARK


def meeting_status_colors() -> Dict[str, Dict[str, QBrush]]:
    return _MEETING_STATUS_LIGHT if THEME_NAME == "light" else _MEETING_STATUS_DARK


def event_schedule_status_colors() -> Dict[str, Dict[str, QBrush]]:
    return _EVENT_SCHEDULE_STATUS_LIGHT if THEME_NAME == "light" else _EVENT_SCHEDULE_STATUS_DARK


def checklist_status_colors() -> Dict[str, Dict[str, QBrush]]:
    return _CHECKLIST_STATUS_LIGHT if THEME_NAME == "light" else _CHECKLIST_STATUS_DARK


def sitrep_status_colors() -> Dict[str, Dict[str, QBrush]]:
    return _SITREP_STATUS_LIGHT if THEME_NAME == "light" else _SITREP_STATUS_DARK


def narrative_status_colors() -> Dict[str, Dict[str, QBrush]]:
    return _NARRATIVE_STATUS_LIGHT if THEME_NAME == "light" else _NARRATIVE_STATUS_DARK


def resource_status_colors() -> Dict[str, Dict[str, QBrush]]:
    return _RESOURCE_STATUS_LIGHT if THEME_NAME == "light" else _RESOURCE_STATUS_DARK


def finance_estimate_status_colors() -> Dict[str, Dict[str, QBrush]]:
    """Estimated / Committed / Closed row tints for Finance/Admin tables
    (Estimates, Rate Tables active/inactive)."""
    return _FINANCE_ESTIMATE_STATUS_LIGHT if THEME_NAME == "light" else _FINANCE_ESTIMATE_STATUS_DARK


def validation_status_colors() -> Dict[str, Dict[str, QBrush]]:
    """Ready / Ready with Limitations / Not Ready / Not Evaluated colors
    (Stage 6 team readiness validation)."""
    return _VALIDATION_STATUS_LIGHT if THEME_NAME == "light" else _VALIDATION_STATUS_DARK


def intel_subject_status_colors() -> Dict[str, Dict[str, QBrush]]:
    return _INTEL_SUBJECT_STATUS_LIGHT if THEME_NAME == "light" else _INTEL_SUBJECT_STATUS_DARK


def intel_assessment_status_colors() -> Dict[str, Dict[str, QBrush]]:
    return _INTEL_ASSESSMENT_STATUS_LIGHT if THEME_NAME == "light" else _INTEL_ASSESSMENT_STATUS_DARK


def intel_item_status_colors() -> Dict[str, Dict[str, QBrush]]:
    return _INTEL_ITEM_STATUS_LIGHT if THEME_NAME == "light" else _INTEL_ITEM_STATUS_DARK


def intel_lead_status_colors() -> Dict[str, Dict[str, QBrush]]:
    return _INTEL_LEAD_STATUS_LIGHT if THEME_NAME == "light" else _INTEL_LEAD_STATUS_DARK


def intel_entity_colors() -> Dict[str, Dict[str, QBrush]]:
    return _INTEL_ENTITY_COLORS_LIGHT if THEME_NAME == "light" else _INTEL_ENTITY_COLORS_DARK


def intel_priority_colors() -> Dict[str, Dict[str, QBrush]]:
    return _INTEL_PRIORITY_COLORS_LIGHT if THEME_NAME == "light" else _INTEL_PRIORITY_COLORS_DARK


def intel_trend_colors() -> Dict[str, QColor]:
    return _INTEL_TREND_COLORS_LIGHT if THEME_NAME == "light" else _INTEL_TREND_COLORS_DARK


def liaison_agency_status_colors() -> Dict[str, Dict[str, QBrush]]:
    return _LIAISON_AGENCY_STATUS_LIGHT if THEME_NAME == "light" else _LIAISON_AGENCY_STATUS_DARK


def liaison_priority_colors() -> Dict[str, Dict[str, QBrush]]:
    return _LIAISON_PRIORITY_LIGHT if THEME_NAME == "light" else _LIAISON_PRIORITY_DARK


def liaison_report_state_colors() -> Dict[str, Dict[str, QBrush]]:
    return _LIAISON_REPORT_STATE_LIGHT if THEME_NAME == "light" else _LIAISON_REPORT_STATE_DARK


def medical_plan_status_colors() -> Dict[str, Dict[str, QBrush]]:
    return _MEDICAL_PLAN_STATUS_LIGHT if THEME_NAME == "light" else _MEDICAL_PLAN_STATUS_DARK


def approval_status_colors() -> Dict[str, Dict[str, QBrush]]:
    return _APPROVAL_STATUS_LIGHT if THEME_NAME == "light" else _APPROVAL_STATUS_DARK


def approval_step_status_colors() -> Dict[str, Dict[str, QBrush]]:
    return _APPROVAL_STEP_STATUS_LIGHT if THEME_NAME == "light" else _APPROVAL_STEP_STATUS_DARK


def approval_awaiting_me_color() -> QColor:
    return _APPROVAL_AWAITING_ME_COLOR_LIGHT if THEME_NAME == "light" else _APPROVAL_AWAITING_ME_COLOR_DARK


def liaison_request_status_colors() -> Dict[str, Dict[str, QBrush]]:
    return _LIAISON_REQUEST_STATUS_LIGHT if THEME_NAME == "light" else _LIAISON_REQUEST_STATUS_DARK


def wa_planning_status_colors() -> Dict[str, Dict[str, QBrush]]:
    return _WA_PLANNING_STATUS_LIGHT if THEME_NAME == "light" else _WA_PLANNING_STATUS_DARK


def wa_safety_status_colors() -> Dict[str, Dict[str, QBrush]]:
    return _WA_SAFETY_STATUS_LIGHT if THEME_NAME == "light" else _WA_SAFETY_STATUS_DARK


def wa_resource_status_colors() -> Dict[str, Dict[str, QBrush]]:
    return _WA_RESOURCE_STATUS_LIGHT if THEME_NAME == "light" else _WA_RESOURCE_STATUS_DARK


def wa_priority_colors() -> Dict[str, Dict[str, QBrush]]:
    return _WA_PRIORITY_LIGHT if THEME_NAME == "light" else _WA_PRIORITY_DARK


def weather_severity_colors() -> Dict[str, Dict[str, QBrush]]:
    return _WEATHER_SEVERITY_LIGHT if THEME_NAME == "light" else _WEATHER_SEVERITY_DARK


def notification_colors() -> tuple[dict, dict]:
    profile = _LIGHT_PROFILE if THEME_NAME == "light" else _DARK_PROFILE
    return dict(profile.NOTIFICATION_SEVERITY), dict(profile.NOTIFICATION_CATEGORY)


def form_dialog_stylesheet(object_name: str) -> str:
    """Shared QSS for the app's styled form dialogs (login, new incident, ...).

    Styles plain QLineEdit/QComboBox/QCheckBox controls and the
    `#primaryButton`/`#secondaryButton`/`#fieldLabel`/`#dialogTitle`/
    `#dialogSubtitle` object-name conventions used across those dialogs, plus
    the dialog's own window background keyed by `object_name`. Callers can
    append additional rules (e.g. a branding panel) after this string.
    """
    pal = get_palette()
    bg_window = pal["bg_window"].name()
    bg_raised = pal["bg_raised"].name()
    ctrl_border = pal["ctrl_border"].name()
    ctrl_hover = pal["ctrl_hover"].name()
    ctrl_focus = pal["ctrl_focus"].name()
    fg_primary = pal["fg_primary"].name()
    fg_muted = pal["fg_muted"].name()
    btn_focus = pal["btn_focus"].name()
    btn_focus_hover = pal["btn_focus"].darker(110).name()
    btn_disabled = pal["btn_disabled"].name()

    return f"""
        QDialog#{object_name} {{ background: {bg_window}; }}
        QLabel#dialogTitle {{
            color: {fg_primary};
            font-size: 16px;
            font-weight: 500;
        }}
        QLabel#dialogSubtitle {{
            color: {fg_muted};
            font-size: 12px;
        }}
        QLabel#fieldLabel {{
            color: {fg_muted};
            font-size: 12px;
        }}
        QLineEdit, QComboBox {{
            background: {bg_raised};
            border: 1px solid {ctrl_border};
            border-radius: 6px;
            padding: 0 10px;
            min-height: 32px;
            color: {fg_primary};
            font-size: 13px;
        }}
        QLineEdit:focus, QComboBox:focus {{
            border: 1px solid {ctrl_focus};
        }}
        QCheckBox {{
            color: {fg_muted};
            font-size: 12px;
        }}
        QPushButton#primaryButton {{
            background: {btn_focus};
            border: none;
            border-radius: 6px;
            color: #ffffff;
            font-size: 13px;
            font-weight: 500;
            min-height: 34px;
            padding: 0 16px;
        }}
        QPushButton#primaryButton:hover {{
            background: {btn_focus_hover};
        }}
        QPushButton#primaryButton:disabled {{
            background: {btn_disabled};
            color: {fg_muted};
        }}
        QPushButton#secondaryButton {{
            background: transparent;
            border: 1px solid {ctrl_border};
            border-radius: 6px;
            color: {fg_muted};
            font-size: 12px;
            min-height: 30px;
            padding: 0 12px;
        }}
        QPushButton#secondaryButton:hover {{
            background: {ctrl_hover};
        }}
    """


def _qobject_is_valid(obj: object | None) -> bool:
    if obj is None:
        return False
    if shiboken6 is not None:
        try:
            return bool(shiboken6.isValid(obj))
        except Exception:
            return True
    return True


def subscribe_theme(widget: QWidget, callback: Callable[[str], None]) -> None:
    """Subscribe to theme changes and auto-disconnect on widget destruction."""
    try:
        widget_ref = weakref.ref(widget)
    except TypeError:
        widget_ref = lambda: widget  # type: ignore[assignment]

    try:
        callback_ref = weakref.WeakMethod(callback)  # type: ignore[arg-type]
        strong_callback: Callable[[str], None] | None = None
    except TypeError:
        callback_ref = None
        strong_callback = callback

    def _current_callback() -> Callable[[str], None] | None:
        if callback_ref is not None:
            return callback_ref()
        return strong_callback

    def _disconnect(*_: object) -> None:
        """Safely disconnect the wrapper when the widget is destroyed."""
        try:
            style_bus.THEME_CHANGED.disconnect(_on_theme_changed)
        except Exception:
            # Qt shutdown and deleted receivers can surface as RuntimeError,
            # SystemError, or TypeError depending on the PySide state.
            pass

    def _on_theme_changed(name: str) -> None:
        target = widget_ref()
        if not _qobject_is_valid(target):
            _disconnect()
            return
        active_callback = _current_callback()
        if active_callback is None:
            _disconnect()
            return
        try:
            active_callback(name)
        except (RuntimeError, SystemError):
            if not _qobject_is_valid(target):
                _disconnect()
                return
            raise

    style_bus.THEME_CHANGED.connect(_on_theme_changed)
    try:
        widget.destroyed.connect(_disconnect)
    except Exception:
        # In case the widget does not support the destroyed signal
        pass
    _on_theme_changed(THEME_NAME)


__all__ = [
    "THEME_NAME",
    "StyleBus",
    "style_bus",
    "get_palette",
    "apply_app_palette",
    "set_theme",
    "subscribe_theme",
    "form_dialog_stylesheet",
    "team_status_colors",
    "team_status_light_colors",
    "connection_status_colors",
    "chat_bubble_colors",
    "ribbon_colors",
    "map_symbol_colors",
    "marker_colors",
    "task_status_colors",
    "objective_status_colors",
    "segment_planning_status_colors",
    "segment_search_status_colors",
    "segment_review_status_colors",
    "objective_priority_colors",
    "operational_period_status_colors",
    "meeting_status_colors",
    "event_schedule_status_colors",
    "checklist_status_colors",
    "sitrep_status_colors",
    "narrative_status_colors",
    "resource_status_colors",
    "validation_status_colors",
    "TEAM_TYPE_COLORS",
    "team_type_text_colors",
    "intel_subject_status_colors",
    "intel_assessment_status_colors",
    "intel_item_status_colors",
    "intel_lead_status_colors",
    "intel_entity_colors",
    "intel_priority_colors",
    "intel_trend_colors",
    "liaison_agency_status_colors",
    "liaison_priority_colors",
    "liaison_report_state_colors",
    "liaison_request_status_colors",
    "medical_plan_status_colors",
    "approval_status_colors",
    "approval_step_status_colors",
    "approval_awaiting_me_color",
    "wa_planning_status_colors",
    "wa_safety_status_colors",
    "wa_resource_status_colors",
    "wa_priority_colors",
    "weather_severity_colors",
    "notification_colors",
    "finance_estimate_status_colors",
]
