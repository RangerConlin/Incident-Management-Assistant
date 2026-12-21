from __future__ import annotations
from typing import Dict

NAMED_COLORS: Dict[str, str] = {
    # Core hyperlink and focus colour tuned for dark backgrounds.
    "PRIMARY_BLUE":  "#58a6ff",
    # Shared accent orange for complementary highlights.
    "ACCENT_ORANGE": "#d29922",
    # Muted descriptive text for labels or placeholder copy.
    "MUTED_TEXT":    "#8b949e",
    # Positive confirmation and health indicators.
    "SUCCESS_GREEN": "#3fb950",
    # Alert tone for risky operations that should pop on dark UI.
    "WARNING_RED":   "#f0883e",
    # Soft blue for neutral information and assistive hints.
    "INFO_BLUE":     "#5eb0ef",
    # Strong error colour for blocking states.
    "DANGER_RED":    "#e5484d",
}

PALETTE: Dict[str, str] = {
    # Core surfaces/foregrounds consumed by the Qt palette helpers.
    "bg":           "#2c2c2c",
    "fg":           "#b4b4b4",
    "muted":        "#888888",
    "accent":       "#90caf9",
    "success":      "#4caf50",
    "warning":      "#ffb300",
    "error":        "#ef5350",

    # Semantic window surfaces used by the legacy styling helpers.
    "bg_window":    "#0F1115",
    "bg_panel":     "#151821",
    "menu_bar_bg":  "#1C2130",
    "bg_raised":    "#1B1F2A",
    "fg_primary":   "#ECEFF4",
    "fg_muted":     "#A4ADBA",
    "dock_tab_bg":  "#1A1E2B",

    # Secondary accent and message tones for reports and charts.
    "accent_alt":   "#4CC38A",
    "danger":       "#E5484D",
    "info":         "#5EB0EF",

    # Control chrome states for hover/focus feedback and separators.
    "ctrl_bg":      "#1B1F2A",
    "ctrl_border":  "#2A2F3A",
    "ctrl_hover":   "#212737",
    "ctrl_focus":   "#5CA3FF",
    "divider":      "#242A36",

    # Buttons
    "btn_bg":       "#2A3042",
    "btn_border":   "#3A4358",
    "btn_hover":    "#353D55",
    "btn_focus":    "#2F80ED",
    "btn_disabled": "#1B1F2A",
    "btn_checked":  "#2F80ED",
    "btn_primary_fg": "#FFFFFF",
}

SURFACE: Dict[str, str] = {
    # Window specific surfaces from the semantic palette for legacy widgets.
    "bg_window": PALETTE["bg_window"],
    "bg_panel": PALETTE["bg_panel"],
    "menu_bar_bg": PALETTE["menu_bar_bg"],
    "bg_raised": PALETTE["bg_raised"],
    "fg_primary": PALETTE["fg_primary"],
    "fg_muted": PALETTE["fg_muted"],
    "dock_tab_bg": PALETTE["dock_tab_bg"],
    # Additional semantic accents used by reports and specialty panels.
    "accent": PALETTE["accent"],
    "accent_alt": PALETTE["accent_alt"],
    "warning": PALETTE["warning"],
    "danger": PALETTE["danger"],
    "info": PALETTE["info"],
    # Control states for button chrome, hover rings, focus outlines, and dividers.
    "ctrl_bg": PALETTE["ctrl_bg"],
    "ctrl_border": PALETTE["ctrl_border"],
    "ctrl_hover": PALETTE["ctrl_hover"],
    "ctrl_focus": PALETTE["ctrl_focus"],
    "divider": PALETTE["divider"],
    # Buttons
    "btn_bg": PALETTE["btn_bg"],
    "btn_border": PALETTE["btn_border"],
    "btn_hover": PALETTE["btn_hover"],
    "btn_focus": PALETTE["btn_focus"],
    "btn_disabled": PALETTE["btn_disabled"],
    "btn_checked": PALETTE["btn_checked"],
}

RIBBON_COLORS: Dict[str, str] = {
    "tab_bar_bg":        PALETTE["menu_bar_bg"],
    "tab_active_bg":     PALETTE["bg_raised"],
    "tab_active_fg":     PALETTE["fg_primary"],
    "tab_inactive_fg":   PALETTE["fg_muted"],
    "tab_hover_bg":      PALETTE["ctrl_hover"],
    "tab_underline":     PALETTE["ctrl_focus"],
    "group_bg":          PALETTE["bg_raised"],
    "group_border":      PALETTE["ctrl_border"],
    "group_label_fg":    PALETTE["fg_muted"],
    "group_separator":   PALETTE["divider"],
    "strip_bg":          PALETTE["bg_panel"],
    "strip_border":      PALETTE["ctrl_border"],
    "tool_active_bg":    PALETTE["btn_checked"],
    "tool_active_fg":    PALETTE["fg_primary"],
}

TEAM_STATUS: Dict[str, Dict[str, str]] = {
    "aol":              {"bg": "#0b3d75", "fg": "#f5f5f5"},
    "arrival":          {"bg": "#1f6088", "fg": "#f0f0f0"},
    "assigned":         {"bg": "#a88f1a", "fg": "#f5f5f5"},
    "available":        {"bg": "#2f6d34", "fg": "#f5f5f5"},
    "break":            {"bg": "#6e2b75", "fg": "#f5f5f5"},
    "briefed":          {"bg": "#a88f1a", "fg": "#f5f5f5"},
    "crew rest":        {"bg": "#6e2b75", "fg": "#f5f5f5"},
    "enroute":          {"bg": "#1aa8a8", "fg": "#f5f5f5"},
    "out of service":   {"bg": "#8c2f2f", "fg": "#f5f5f5"},
    "report writing":   {"bg": "#785b8f", "fg": "#f5f5f5"},
    "returning":        {"bg": "#1f6088", "fg": "#f5f5f5"},
    "tol":              {"bg": "#0b3d75", "fg": "#f5f5f5"},
    "wheels down":      {"bg": "#1f6088", "fg": "#f5f5f5"},
    "post incident":    {"bg": "#785b8f", "fg": "#f5f5f5"},
    "find":             {"bg": "#b2700d", "fg": "#f5f5f5"},
    "complete":         {"bg": "#2f6d34", "fg": "#f5f5f5"},
}

VALIDATION_STATUS: Dict[str, Dict[str, str]] = {
    "ready":                 {"bg": "#1b3a1f", "fg": "#dbdbdb"},
    "ready with limitations": {"bg": "#4a3200", "fg": "#dbdbdb"},
    "not ready":             {"bg": "#4a1200", "fg": "#dbdbdb"},
    "not evaluated":         {"bg": "#2a2a2a", "fg": "#dbdbdb"},
}

RESOURCE_STATUS: Dict[str, Dict[str, str]] = {
    "Pending":        {"bg": "#4e3c00", "fg": "#dbdbdb"},
    "Enroute":        {"bg": "#0d2a4a", "fg": "#dbdbdb"},
    "Checked In":     {"bg": "#1b3a1f", "fg": "#dbdbdb"},
    "Assigned":       {"bg": "#2a1a4e", "fg": "#dbdbdb"},
    "Available":      {"bg": "#003636", "fg": "#dbdbdb"},
    "Out of Service": {"bg": "#4a1200", "fg": "#dbdbdb"},
    "Preparing for Demobilization": {"bg": "#4a3200", "fg": "#dbdbdb"},
    "Demobilized":    {"bg": "#1c2226", "fg": "#dbdbdb"},
    "Cancelled":      {"bg": "#8c2f2f", "fg": "#dbdbdb"},
}

FINANCE_ESTIMATE_STATUS: Dict[str, Dict[str, str]] = {
    "estimated":       {"bg": "#4a2a5c", "fg": "#f5f5f5"},
    "committed":       {"bg": "#4e3c00", "fg": "#dbdbdb"},
    "satisfied":       {"bg": "#1b3a1f", "fg": "#dbdbdb"},
    "closed":          {"bg": "#1c2226", "fg": "#dbdbdb"},
    "active":          {"bg": "#003636", "fg": "#dbdbdb"},
    "inactive":        {"bg": "#4a1200", "fg": "#dbdbdb"},
}

TASK_STATUS: Dict[str, Dict[str, str]] = {
    "created":          {"bg": "#444c55", "fg": "#f5f5f5"},
    "planned":          {"bg": "#6d5478", "fg": "#f5f5f5"},
    "assigned":         {"bg": "#a88f1a", "fg": "#f5f5f5"},
    "in progress":      {"bg": "#1f6088", "fg": "#f5f5f5"},
    "complete":         {"bg": "#2f6d34", "fg": "#f5f5f5"},
    "cancelled":        {"bg": "#8c2f2f", "fg": "#f5f5f5"},
}

# Previously hardcoded inline in modules/command/widgets/objective_detail_dialog.py
# (a hard-rule violation — no light-theme variant existed either); promoted
# here as the canonical source. Dark values match that file's originals
# exactly so existing objective displays don't visually change.
OBJECTIVE_STATUS: Dict[str, Dict[str, str]] = {
    "draft":            {"bg": "#757575", "fg": "#f5f5f5"},
    "active":           {"bg": "#2e7d32", "fg": "#f5f5f5"},
    "deferred":         {"bg": "#f9a825", "fg": "#1a1a1a"},
    "completed":        {"bg": "#1565c0", "fg": "#f5f5f5"},
    "cancelled":        {"bg": "#616161", "fg": "#f5f5f5"},
}

# SAR Toolkit — Search Segment Manager status badges (segment `planning_status`,
# `search_status`, `review_status`; see
# docs/archive/design-documents/toolkit_sar_playbook.md "Search Segment Management").
SEGMENT_PLANNING_STATUS: Dict[str, Dict[str, str]] = {
    "draft":                  {"bg": "#616161", "fg": "#f5f5f5"},
    "ready for evaluation":   {"bg": "#6d5478", "fg": "#f5f5f5"},
    "evaluated":              {"bg": "#1aa8a8", "fg": "#f5f5f5"},
    "ready for assignment":   {"bg": "#a88f1a", "fg": "#f5f5f5"},
    "deferred":               {"bg": "#8c2f2f", "fg": "#f5f5f5"},
}

SEGMENT_SEARCH_STATUS: Dict[str, Dict[str, str]] = {
    "unassigned":             {"bg": "#444c55", "fg": "#f5f5f5"},
    "assigned":               {"bg": "#a88f1a", "fg": "#f5f5f5"},
    "in progress":            {"bg": "#1f6088", "fg": "#f5f5f5"},
    "searched":                {"bg": "#2f6d34", "fg": "#f5f5f5"},
    "partially searched":     {"bg": "#b2700d", "fg": "#f5f5f5"},
}

SEGMENT_REVIEW_STATUS: Dict[str, Dict[str, str]] = {
    "pending review":         {"bg": "#616161", "fg": "#f5f5f5"},
    "needs re-search":        {"bg": "#8c2f2f", "fg": "#f5f5f5"},
    "closed":                 {"bg": "#2f6d34", "fg": "#f5f5f5"},
}

OBJECTIVE_PRIORITY: Dict[str, Dict[str, str]] = {
    "low":              {"bg": "#546e7a", "fg": "#f5f5f5"},
    "normal":           {"bg": "#1565c0", "fg": "#f5f5f5"},
    "high":             {"bg": "#e65100", "fg": "#f5f5f5"},
    "urgent":           {"bg": "#c62828", "fg": "#f5f5f5"},
}

# operational_periods.py's STATUSES tuple ("Planned", "Active", "Complete",
# "Canceled") — kept Title Case (unlike other status dicts) to match that
# router's own casing exactly, since it title-cases any status value it's
# given and compares against this exact tuple.
OPERATIONAL_PERIOD_STATUS: Dict[str, Dict[str, str]] = {
    "Planned":          {"bg": "#444c55", "fg": "#f5f5f5"},
    "Active":           {"bg": "#2e7d32", "fg": "#f5f5f5"},
    "Complete":         {"bg": "#1565c0", "fg": "#f5f5f5"},
    "Canceled":         {"bg": "#8c2f2f", "fg": "#f5f5f5"},
}

# modules/planning/meetings/models.py's MEETING_STATUSES — desktop never
# color-coded this status (plain text only), so these are new, chosen to
# parallel TASK_STATUS's lifecycle coloring convention.
MEETING_STATUS: Dict[str, Dict[str, str]] = {
    "draft":            {"bg": "#6d5478", "fg": "#f5f5f5"},
    "scheduled":        {"bg": "#a88f1a", "fg": "#f5f5f5"},
    "ready":            {"bg": "#1f6088", "fg": "#f5f5f5"},
    "completed":        {"bg": "#2f6d34", "fg": "#f5f5f5"},
    "canceled":         {"bg": "#8c2f2f", "fg": "#f5f5f5"},
}

# Planned Events Toolkit Event Schedule item statuses (Phase 1A/1B). Keys
# match the exact values in plannedtoolkit.py's SCHEDULE_STATUSES.
EVENT_SCHEDULE_STATUS: Dict[str, Dict[str, str]] = {
    "Scheduled":        {"bg": "#5c6b73", "fg": "#f5f5f5"},
    "In Progress":      {"bg": "#1f6088", "fg": "#f5f5f5"},
    "Delayed":          {"bg": "#a88f1a", "fg": "#f5f5f5"},
    "Completed":        {"bg": "#2f6d34", "fg": "#f5f5f5"},
    "Cancelled":        {"bg": "#8c2f2f", "fg": "#f5f5f5"},
}

# Shared, program-wide Checklist system — see light.py's CHECKLIST_STATUS
# comment for the server status values these keys mirror.
CHECKLIST_STATUS: Dict[str, Dict[str, str]] = {
    "Not Started":      {"bg": "#5c6b73", "fg": "#f5f5f5"},
    "In Progress":      {"bg": "#1f6088", "fg": "#f5f5f5"},
    "Completed":        {"bg": "#2f6d34", "fg": "#f5f5f5"},
    "Archived":         {"bg": "#55504a", "fg": "#f5f5f5"},
}

# Exact hex values from modules/command/sitrep/panel.py's _STATUS_COLORS
# dict (hardcoded there, no light variant, same violation pattern as
# objectives' colors were) -- promoted here as the canonical source.
SITREP_STATUS: Dict[str, Dict[str, str]] = {
    "draft":              {"bg": "#888888", "fg": "#f5f5f5"},
    "ready_for_review":   {"bg": "#d4a017", "fg": "#1a1a1a"},
    "needs_revision":     {"bg": "#c0392b", "fg": "#f5f5f5"},
    "approved":           {"bg": "#27ae60", "fg": "#f5f5f5"},
    "distributed":        {"bg": "#2980b9", "fg": "#f5f5f5"},
    "archived":           {"bg": "#7f8c8d", "fg": "#1a1a1a"},
}

# Planning / Tactics & Resources module — Work Assignment planning status,
# safety status, and priority chips (strategy board and detail window).
WA_PLANNING_STATUS: Dict[str, Dict[str, str]] = {
    "Draft":                  {"bg": "#3f3f46", "fg": "#f5f5f5"},
    "Under Review":           {"bg": "#1d4ed8", "fg": "#ffffff"},
    "Approved":               {"bg": "#15803d", "fg": "#ffffff"},
    "Ready for IAP":          {"bg": "#0f766e", "fg": "#ffffff"},
    "Assigned to Operations": {"bg": "#4338ca", "fg": "#ffffff"},
    "In Progress":            {"bg": "#b45309", "fg": "#ffffff"},
    "Complete":               {"bg": "#15803d", "fg": "#ffffff"},
    "Cancelled":              {"bg": "#7f1d1d", "fg": "#ffffff"},
    "Archived":               {"bg": "#52525b", "fg": "#f5f5f5"},
}

WA_SAFETY_STATUS: Dict[str, Dict[str, str]] = {
    "Unchecked":            {"bg": "#52525b", "fg": "#f5f5f5"},
    "Needs Review":         {"bg": "#b45309", "fg": "#ffffff"},
    "Hazards Identified":   {"bg": "#b91c1c", "fg": "#ffffff"},
    "Mitigations Complete": {"bg": "#0f766e", "fg": "#ffffff"},
    "Safety Approved":      {"bg": "#15803d", "fg": "#ffffff"},
    "Safety Concern":       {"bg": "#991b1b", "fg": "#ffffff"},
}

# Work Assignment's own resource-fill status — distinct from the
# personnel/team check-in RESOURCE_STATUS dict above; values must match
# RESOURCE_STATUS_VALUES in modules/planning/.../work_assignment_models.py.
WA_RESOURCE_STATUS: Dict[str, Dict[str, str]] = {
    "Unreviewed":          {"bg": "#52525b", "fg": "#f5f5f5"},
    "Needs Identified":    {"bg": "#1d4ed8", "fg": "#ffffff"},
    "Partially Filled":    {"bg": "#b45309", "fg": "#ffffff"},
    "Filled":              {"bg": "#15803d", "fg": "#ffffff"},
    "Overfilled":          {"bg": "#0f766e", "fg": "#ffffff"},
    "Gap Exists":          {"bg": "#b91c1c", "fg": "#ffffff"},
    "Logistics Requested": {"bg": "#7c3aed", "fg": "#ffffff"},
}

WEATHER_SEVERITY: Dict[str, Dict[str, str]] = {
    "extreme":  {"bg": "#ef4f6e", "fg": "#1a0508"},
    "severe":   {"bg": "#ff8a4c", "fg": "#241000"},
    "moderate": {"bg": "#f0b73a", "fg": "#241a00"},
    "minor":    {"bg": "#e8d24c", "fg": "#221f00"},
    "unknown":  {"bg": "#6b7885", "fg": "#e7edf3"},
    "normal":   {"bg": "#4fd6a0", "fg": "#00241a"},
    "go":       {"bg": "#4fd6a0", "fg": "#00241a"},
    "marginal": {"bg": "#f0b73a", "fg": "#241a00"},
    "no_go":    {"bg": "#ef4f6e", "fg": "#1a0508"},
}

WA_PRIORITY: Dict[str, Dict[str, str]] = {
    "Low":    {"bg": "#3f3f46", "fg": "#f5f5f5"},
    "Normal": {"bg": "#1d4ed8", "fg": "#ffffff"},
    "High":   {"bg": "#b45309", "fg": "#ffffff"},
    "Urgent": {"bg": "#b91c1c", "fg": "#ffffff"},
}

NARRATIVE_STATUS: Dict[str, Dict[str, str]] = {
    "critical": {"bg": "#5c1a1a", "fg": "#f5f5f5"},
}

# Login screen's saved-connection library — reachability of a saved server.
CONNECTION_STATUS: Dict[str, Dict[str, str]] = {
    "online":   {"bg": "#2f6d34", "fg": "#f5f5f5"},
    "offline":  {"bg": "#8c2f2f", "fg": "#f5f5f5"},
    "checking": {"bg": "#444c55", "fg": "#f5f5f5"},
}

# Incident chat message bubbles — the sender's own messages vs. everyone else's.
CHAT_BUBBLE: Dict[str, Dict[str, str]] = {
    "own":   {"bg": PALETTE["ctrl_focus"], "fg": "#ffffff", "time_fg": "#d7e6fb"},
    "other": {"bg": PALETTE["bg_raised"], "fg": PALETTE["fg_primary"], "time_fg": PALETTE["fg_muted"]},
}

TEAM_TYPE_COLORS: Dict[str, str] = {
    "team_type_search_rescue":       "#2f6d34",
    "team_type_fire":                "#a03a3a",
    "team_type_ems":                 "#1f7a83",
    "team_type_law_enforcement":     "#3583c4",
    "team_type_aviation":            "#3583c4",
    "team_type_emergency_management": "#785b8f",
    "team_type_public_works":        "#b2700d",
    "team_type_planned_event":       "#2d8f6d",
    "team_type_general":             "#5a5a5a",
    "team_type_default":             "#5a5a5a",
    "GT":       "#2f6d34",
    "UDF":      "#bfa523",
    "LSAR":     "#2f6d34",
    "DF":       "#bfa523",
    "GT/UAS":   "#2d8f6d",
    "UDF/UAS":  "#c59b3f",
    "UAS":      "#1f7a83",
    "AIR":      "#3583c4",
    "K9":       "#a03a3a",
    "UTIL":     "#5a5a5a",
}

TEAM_TYPE_TEXT_COLORS: Dict[str, str] = {
    "team_text_white":   "#ffffff",
    "team_text_black":   "#000000",
    "team_text_light":   "#f5f5f5",
    "team_text_dark":    "#1a1a1a",
    "team_text_red":     "#ff6b6b",
    "team_text_blue":    "#74b9ff",
    "team_text_green":   "#69db7c",
    "team_text_amber":   "#ffd43b",
    "team_text_cyan":    "#66d9e8",
    "team_text_magenta": "#e599f7",
}

# Intel module — subject/assessment/item/lead row tints and entity/priority/
# trend accents. "bg" is a semi-transparent row-tint overlay (ARGB hex);
# "fg" is the solid accent used for legend dots and status text.
INTEL_SUBJECT_STATUS: Dict[str, Dict[str, str]] = {
    "missing":  {"bg": "#78b42828", "fg": "#b42828"},
    "located":  {"bg": "#6428a050", "fg": "#28a050"},
    "deceased": {"bg": "#5a646464", "fg": "#646464"},
}

INTEL_ASSESSMENT_STATUS: Dict[str, Dict[str, str]] = {
    "draft":       {"bg": "#6e1e50b4", "fg": "#1e50b4"},
    "in progress": {"bg": "#641478c8", "fg": "#1478c8"},
    "complete":    {"bg": "#6428a050", "fg": "#28a050"},
    "archived":    {"bg": "#50646464", "fg": "#646464"},
}

INTEL_ITEM_STATUS: Dict[str, Dict[str, str]] = {
    "critical":   {"bg": "#82b42828", "fg": "#b42828"},
    "high":       {"bg": "#6ec87814", "fg": "#c87814"},
    "worsening":  {"bg": "#6eb45014", "fg": "#b45014"},
    "improving":  {"bg": "#6428a050", "fg": "#28a050"},
    "ruled_out":  {"bg": "#50646464", "fg": "#646464"},
}

INTEL_LEAD_STATUS: Dict[str, Dict[str, str]] = {
    "unassigned_high": {"bg": "#82b42828", "fg": "#b42828"},
    "unassigned":      {"bg": "#6eb46414", "fg": "#b46414"},
    "new":             {"bg": "#641e50b4", "fg": "#1e50b4"},
    "assigned":        {"bg": "#5a1464a0", "fg": "#1464a0"},
    "converted":       {"bg": "#6428a050", "fg": "#28a050"},
    "closed":          {"bg": "#4b646464", "fg": "#646464"},
}

# Keyed by Intel log/dashboard entity_type. "fg" doubles as the icon/text
# accent used on activity rows and legends.
INTEL_ENTITY_COLORS: Dict[str, Dict[str, str]] = {
    "subject":     {"bg": "#5ab42828", "fg": "#cf4444"},
    "lead":        {"bg": "#50b48c14", "fg": "#d29922"},
    "item":        {"bg": "#501e64c8", "fg": "#4a9eff"},
    "assessment":  {"bg": "#4628a050", "fg": "#2da44e"},
    "observation": {"bg": "#46148cb4", "fg": "#1ab0d0"},
    "attachment":  {"bg": "#46643cb4", "fg": "#9b6fd4"},
    "report":      {"bg": "#3c646464", "fg": "#8b949e"},
    "form":        {"bg": "#3c507850", "fg": "#6da06d"},
}

# Opaque chip colors for the Intel dashboard's priority badges.
INTEL_PRIORITY_COLORS: Dict[str, Dict[str, str]] = {
    "critical": {"fg": "#cf222e", "bg": "#3d1414"},
    "high":     {"fg": "#d29922", "bg": "#3d2c08"},
    "medium":   {"fg": "#338eda", "bg": "#0d2a42"},
    "low":      {"fg": "#6e7781", "bg": "#1c2128"},
}

# Flat trend accent used by the Intel dashboard's critical-item trend label.
INTEL_TREND_COLORS: Dict[str, str] = {
    "worsening": "#cf4444",
    "improving": "#2da44e",
    "stable":    "#8b949e",
    "unknown":   "#8b949e",
}

# Opaque pill colors for the web Intel module's per-record status/confidence/
# trend badges — same "dark bg, bright fg" chip style as INTEL_PRIORITY_COLORS
# above (reused verbatim: bad=critical's pair, warn=high's pair, info=
# medium's pair, neutral=low's pair), plus one new "good" pair for states
# like Located/Converted/Complete that priority has no equivalent for. Keys
# are lowercase to match generate_web_status_colors.py's slugify step.
INTEL_SUBJECT_STATUS_COLORS: Dict[str, Dict[str, str]] = {
    "active":   {"fg": "#338eda", "bg": "#0d2a42"},
    "located":  {"fg": "#2da44e", "bg": "#123d1e"},
    "deceased": {"fg": "#cf222e", "bg": "#3d1414"},
    "archived": {"fg": "#6e7781", "bg": "#1c2128"},
}

INTEL_LEAD_STATUS_COLORS: Dict[str, Dict[str, str]] = {
    "new":          {"fg": "#338eda", "bg": "#0d2a42"},
    "assigned":     {"fg": "#d29922", "bg": "#3d2c08"},
    "in progress":  {"fg": "#d29922", "bg": "#3d2c08"},
    "closed":       {"fg": "#6e7781", "bg": "#1c2128"},
    "converted":    {"fg": "#2da44e", "bg": "#123d1e"},
    "rejected":     {"fg": "#cf222e", "bg": "#3d1414"},
}

INTEL_CONFIDENCE_COLORS: Dict[str, Dict[str, str]] = {
    "confirmed":   {"fg": "#2da44e", "bg": "#123d1e"},
    "probable":    {"fg": "#338eda", "bg": "#0d2a42"},
    "possible":    {"fg": "#6e7781", "bg": "#1c2128"},
    "unconfirmed": {"fg": "#6e7781", "bg": "#1c2128"},
    "ruled out":   {"fg": "#cf222e", "bg": "#3d1414"},
}

INTEL_TREND_STATUS_COLORS: Dict[str, Dict[str, str]] = {
    "improving": {"fg": "#2da44e", "bg": "#123d1e"},
    "stable":    {"fg": "#6e7781", "bg": "#1c2128"},
    "worsening": {"fg": "#cf222e", "bg": "#3d1414"},
    "unknown":   {"fg": "#6e7781", "bg": "#1c2128"},
}

INTEL_ASSESSMENT_STATUS_COLORS: Dict[str, Dict[str, str]] = {
    "draft":       {"fg": "#6e7781", "bg": "#1c2128"},
    "in progress": {"fg": "#d29922", "bg": "#3d2c08"},
    "complete":    {"fg": "#2da44e", "bg": "#123d1e"},
    "archived":    {"fg": "#6e7781", "bg": "#1c2128"},
}

# Liaison module — bold, saturated opaque fills for agency-status chips,
# priority badges, and the Reporting Board's ready/not-ready state.
LIAISON_AGENCY_STATUS: Dict[str, Dict[str, str]] = {
    "Not Contacted":     {"bg": "#52525b", "fg": "#f5f5f5"},
    "Contacted":         {"bg": "#1d4ed8", "fg": "#ffffff"},
    "Awaiting Response": {"bg": "#b45309", "fg": "#ffffff"},
    "Standby":           {"bg": "#4338ca", "fg": "#ffffff"},
    "Supporting":        {"bg": "#0f766e", "fg": "#ffffff"},
    "Active":            {"bg": "#15803d", "fg": "#ffffff"},
    "Demobilizing":      {"bg": "#7e22ce", "fg": "#ffffff"},
    "Released":          {"bg": "#3f3f46", "fg": "#f5f5f5"},
    "Unavailable":       {"bg": "#b91c1c", "fg": "#ffffff"},
}

LIAISON_PRIORITY: Dict[str, Dict[str, str]] = {
    "Low":      {"bg": "#15803d", "fg": "#ffffff"},
    "Medium":   {"bg": "#1d4ed8", "fg": "#ffffff"},
    "High":     {"bg": "#c2410c", "fg": "#ffffff"},
    "Critical": {"bg": "#b91c1c", "fg": "#ffffff"},
}

# ICS-206 Medical Plan version chips, keyed by approval status
# (not_started = editable draft; every other status locks the version).
MEDICAL_PLAN_STATUS: Dict[str, Dict[str, str]] = {
    "not_started": {"bg": "#475569", "fg": "#ffffff"},
    "pending":     {"bg": "#b45309", "fg": "#ffffff"},
    "approved":    {"bg": "#16a34a", "fg": "#ffffff"},
    "rejected":    {"bg": "#b91c1c", "fg": "#ffffff"},
}

LIAISON_REPORT_STATE: Dict[str, Dict[str, str]] = {
    "ready":     {"bg": "#16a34a", "fg": "#ffffff"},
    "not_ready": {"bg": "#b45309", "fg": "#ffffff"},
}

# Generic approval-chain chip (ICS-205/206, IWI, IAP sign-off inbox/badge).
APPROVAL_STATUS: Dict[str, Dict[str, str]] = {
    "not_started": {"bg": "#475569", "fg": "#ffffff"},
    "pending":     {"bg": "#b45309", "fg": "#ffffff"},
    "approved":    {"bg": "#16a34a", "fg": "#ffffff"},
    "rejected":    {"bg": "#b91c1c", "fg": "#ffffff"},
}

# Per-step indicator dot in the approval timeline widget.
APPROVAL_STEP_STATUS: Dict[str, Dict[str, str]] = {
    "waiting":   {"bg": "#9CA3AF", "fg": "#9CA3AF"},
    "active":    {"bg": "#D97706", "fg": "#D97706"},
    "completed": {"bg": "#16a34a", "fg": "#16a34a"},
    "skipped":   {"bg": "#6B7280", "fg": "#6B7280"},
}

# Highlight color for "it's your turn to sign" badges/timelines.
APPROVAL_AWAITING_ME_COLOR = "#F97316"

# Agency Requests board — status chips. Deliberately a different hue family
# than LIAISON_PRIORITY (blue/orange/red) since both badges sit side by side
# on the same card — reusing a priority hue here would make them unreadable
# as distinct signals.
LIAISON_REQUEST_STATUS: Dict[str, Dict[str, str]] = {
    "Open":        {"bg": "#6d28d9", "fg": "#ffffff"},
    "In Progress": {"bg": "#0e7490", "fg": "#ffffff"},
    "Resolved":    {"bg": "#0f766e", "fg": "#ffffff"},
    "Declined":    {"bg": "#52525b", "fg": "#f5f5f5"},
    "Cancelled":   {"bg": "#52525b", "fg": "#f5f5f5"},
}

# Planned Event Toolkit — schedule activity status and recurring Quick
# Assignment lifecycle. Delayed is amber (needs a decision), Cancelled/Pending
# are neutral, and Promoted reuses the violet family so "handed to Operations"
# reads as distinct from any in-flight status.
PLANNED_SCHEDULE_STATUS: Dict[str, Dict[str, str]] = {
    "Scheduled":   {"bg": "#1d4ed8", "fg": "#ffffff"},
    "In Progress": {"bg": "#0e7490", "fg": "#ffffff"},
    "Completed":   {"bg": "#0f766e", "fg": "#ffffff"},
    "Delayed":     {"bg": "#a88f1a", "fg": "#ffffff"},
    "Cancelled":   {"bg": "#52525b", "fg": "#f5f5f5"},
}

PLANNED_ASSIGNMENT_STATE: Dict[str, Dict[str, str]] = {
    "Pending":  {"bg": "#52525b", "fg": "#f5f5f5"},
    "Active":   {"bg": "#0e7490", "fg": "#ffffff"},
    "Promoted": {"bg": "#6d28d9", "fg": "#ffffff"},
}

# Map symbology (Incident Map window) — stroke/fill hue per style_key.
# Keys match modules/gis/map_window/symbology.py. The basemap is a raster
# that does not follow the app theme, so light and dark use the same hues.
MAP_SYMBOL_COLORS: Dict[str, str] = {
    # Planned-event lines
    "primary_event_route":     "#1a9c2e",
    "alternate_event_route":   "#1a9c2e",
    "pedestrian_flow":         "#1e6bd6",
    "vehicle_flow":            "#7a3fe0",
    "shuttle_route":           "#f59a23",
    "emergency_access_route":  "#e11d1d",
    "detour_route":            "#f0801a",
    "evacuation_route":        "#e91e8c",
    "staff_service_route":     "#1565c0",
    "road_closure":            "#c1121f",
    "soft_closure":            "#f57c00",
    "barricade_line":          "#111111",
    "queue_divider":           "#616161",
    "temporary_barrier":       "#7b4a2a",
    "course_edge":             "#29b6f6",
    "no_cross_line":           "#e11d1d",
    "crossing_control_zone":   "#f5b301",
    # Planned-event polygons
    "ceremony_area":           "#2f6fe0",
    "spectator_area":          "#29b6f6",
    "vendor_area":             "#8e5bd6",
    "volunteer_area":          "#2e9e3f",
    "staff_area":              "#8d6748",
    "logistics_area":          "#6b7280",
    "general_parking":         "#e6c229",
    "accessible_parking":      "#1e6bd6",
    "overflow_parking":        "#e6c229",
    "queue_area":              "#f57c00",
    "restricted_area":         "#d32f2f",
    "emergency_keep_clear":    "#d32f2f",
    "hazard_area":             "#d32f2f",
    "rehab_area":              "#1fa9a0",
    "command_area":            "#6a3fd0",
}

# Marker icon color swatches (Incident Map window quick-add markers). Same
# hues in light and dark, same rationale as MAP_SYMBOL_COLORS above.
MARKER_COLORS: Dict[str, str] = {
    "red":    "#d32f2f",
    "orange": "#f57c00",
    "yellow": "#f5b301",
    "green":  "#2e9e3f",
    "blue":   "#1e6bd6",
    "purple": "#7a3fe0",
    "black":  "#111111",
    "white":  "#f5f5f5",
}


# Public Information release lifecycle; shared with the browser client.
PIO_STATUS = {
    "Draft": dict(OBJECTIVE_STATUS["draft"]),
    "Pending Approval": dict(OBJECTIVE_STATUS["deferred"]),
    "Returned for Revision": dict(OBJECTIVE_STATUS["deferred"]),
    "Approved": dict(OBJECTIVE_STATUS["active"]),
    "Published": dict(OBJECTIVE_STATUS["completed"]),
    "Needs Corrections": dict(OBJECTIVE_STATUS["cancelled"]),
    "Archived": dict(OBJECTIVE_STATUS["draft"]),
}


# IAP package lifecycle (an operational period's assembled form package);
# shared with the browser client. Same five-stage shape as PIO_STATUS above.
IAP_STATUS = {
    "draft": dict(OBJECTIVE_STATUS["draft"]),
    "in_review": dict(OBJECTIVE_STATUS["deferred"]),
    "approved": dict(OBJECTIVE_STATUS["active"]),
    "published": dict(OBJECTIVE_STATUS["completed"]),
    "superseded": dict(OBJECTIVE_STATUS["cancelled"]),
}


# Logistics workflow tokens shared by desktop profiles and browser status pills.
LOGISTICS_REQUEST_STATUS = {
    "DRAFT": dict(OBJECTIVE_STATUS["draft"]),
    "SUBMITTED": dict(OBJECTIVE_STATUS["deferred"]),
    "REVIEWED": dict(OBJECTIVE_STATUS["deferred"]),
    "APPROVED": dict(OBJECTIVE_STATUS["active"]),
    "ASSIGNED": dict(OBJECTIVE_STATUS["active"]),
    "INTRANSIT": dict(OBJECTIVE_STATUS["active"]),
    "DELIVERED": dict(OBJECTIVE_STATUS["completed"]),
    "PARTIAL": dict(OBJECTIVE_STATUS["deferred"]),
    "DENIED": dict(OBJECTIVE_STATUS["cancelled"]),
    "CANCELLED": dict(OBJECTIVE_STATUS["cancelled"]),
    "CLOSED": dict(OBJECTIVE_STATUS["completed"]),
}
LOGISTICS_REQUEST_PRIORITY = {
    "ROUTINE": dict(OBJECTIVE_PRIORITY["normal"]),
    "HIGH": dict(OBJECTIVE_PRIORITY["high"]),
    "IMMEDIATE": dict(OBJECTIVE_PRIORITY["urgent"]),
}
NOTIFICATION_SEVERITY = {
    "informational": {"accent": "#8A8A8A", "background": "#1E1E1E"},
    "routine": {"accent": "#A0A0A0", "background": "#282828"},
    "priority": {"accent": "#D9A938", "background": "#3A2E1A"},
    "emergency": {"accent": "#D93838", "background": "#3A1A1A"},
}
NOTIFICATION_CATEGORY = {
    "operations": {"label": "OPS", "accent": "#5B91E3"},
    "communications": {"label": "COMMS", "accent": "#49B5E3"},
    "safety": {"label": "SAFETY", "accent": "#D9A938"},
    "logistics": {"label": "LOG", "accent": "#A16BE0"},
    "planning": {"label": "PLAN", "accent": "#45D984"},
    "administrative": {"label": "ADMIN", "accent": "#A0A0A0"},
    "system": {"label": "SYS", "accent": "#A0A0A0"},
}
FACILITY_STATUS = {
    "active": dict(OBJECTIVE_STATUS["active"]),
    "planned": dict(OBJECTIVE_STATUS["draft"]),
    "closed": dict(OBJECTIVE_STATUS["cancelled"]),
}

__all__ = [
    "LOGISTICS_REQUEST_STATUS",
    "LOGISTICS_REQUEST_PRIORITY",
    "FACILITY_STATUS",
    "PIO_STATUS",
    "IAP_STATUS",
    "MAP_SYMBOL_COLORS",
    "MARKER_COLORS",
    "NAMED_COLORS",
    "PALETTE",
    "SURFACE",
    "RESOURCE_STATUS",
    "TEAM_STATUS",
    "TASK_STATUS",
    "OBJECTIVE_STATUS",
    "OBJECTIVE_PRIORITY",
    "SEGMENT_PLANNING_STATUS",
    "SEGMENT_SEARCH_STATUS",
    "SEGMENT_REVIEW_STATUS",
    "OPERATIONAL_PERIOD_STATUS",
    "MEETING_STATUS",
    "EVENT_SCHEDULE_STATUS",
    "CHECKLIST_STATUS",
    "SITREP_STATUS",
    "NARRATIVE_STATUS",
    "CONNECTION_STATUS",
    "CHAT_BUBBLE",
    "WEATHER_SEVERITY",
    "TEAM_TYPE_COLORS",
    "TEAM_TYPE_TEXT_COLORS",
    "INTEL_SUBJECT_STATUS",
    "INTEL_ASSESSMENT_STATUS",
    "INTEL_ITEM_STATUS",
    "INTEL_LEAD_STATUS",
    "INTEL_ENTITY_COLORS",
    "INTEL_PRIORITY_COLORS",
    "INTEL_TREND_COLORS",
    "INTEL_SUBJECT_STATUS_COLORS",
    "INTEL_LEAD_STATUS_COLORS",
    "INTEL_CONFIDENCE_COLORS",
    "INTEL_TREND_STATUS_COLORS",
    "INTEL_ASSESSMENT_STATUS_COLORS",
    "LIAISON_AGENCY_STATUS",
    "LIAISON_PRIORITY",
    "LIAISON_REPORT_STATE",
    "MEDICAL_PLAN_STATUS",
    "APPROVAL_STATUS",
    "APPROVAL_STEP_STATUS",
    "APPROVAL_AWAITING_ME_COLOR",
    "NOTIFICATION_SEVERITY",
    "NOTIFICATION_CATEGORY",
    "LIAISON_REQUEST_STATUS",
    "PLANNED_SCHEDULE_STATUS",
    "PLANNED_ASSIGNMENT_STATE",
    "WA_PLANNING_STATUS",
    "WA_SAFETY_STATUS",
    "WA_RESOURCE_STATUS",
    "WA_PRIORITY",
]
