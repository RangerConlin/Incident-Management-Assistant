from __future__ import annotations
from typing import Dict

NAMED_COLORS: Dict[str, str] = {
    # Signature brand blue used for hyperlinks and key interactive affordances.
    "PRIMARY_BLUE": "#1f6feb",
    # Warm accent that highlights secondary actions and warning banners.
    "ACCENT_ORANGE": "#d29922",
    # Default subdued foreground tone for helper text and labels.
    "MUTED_TEXT": "#6e7781",
    # Standard success colour for confirmations and completion badges.
    "SUCCESS_GREEN": "#2da44e",
    # High visibility red for destructive buttons and critical banners.
    "WARNING_RED": "#cf222e",
    # Informational blue used for tooltips and contextual hints.
    "INFO_BLUE": "#338eda",
    # Alert red used for severe errors and blocking callouts.
    "DANGER_RED": "#d64545",
}

PALETTE: Dict[str, str] = {
    # Base surface and foreground colours that drive widget backgrounds/text.
    "bg":           "#f5f5f5",
    "fg":           "#000000",
    "muted":        "#666666",
    "accent":       "#003a67",
    "success":      "#388e3c",
    "warning":      "#ffa000",
    "error":        "#d32f2f",

    # Window specific surfaces from the semantic palette for legacy widgets.
    # Lightness ladder (lightest -> darkest): bg_window > dock_tab_bg > bg_raised >
    # menu_bar_bg > bg_panel, with a slight cool tint to soften pure-gray contrast,
    # mirroring the dark profile's darkest -> lightest ladder in reverse.
    "bg_window":    "#E4E4E4",
    "bg_panel":     "#B8B8BC",
    "menu_bar_bg":  "#C2C2C6",
    "bg_raised":    "#CACACE",
    "fg_primary":   "#1A1A1A",
    "fg_muted":     "#5A5F6A",
    "dock_tab_bg":  "#D6D6DA",

    # Additional semantic accents used by reports and specialty panels.
    "accent_alt":   "#27AE60",
    "danger":       "#D64545",
    "info":         "#338EDA",

    # Control states for button chrome, hover rings, focus outlines, and dividers.
    "ctrl_bg":      "#EFEFF1",
    "ctrl_border":  "#D8DADD",
    "ctrl_hover":   "#E3E5E8",
    "ctrl_focus":   "#2F80ED",
    "divider":      "#D8DADD",

    # Buttons
    "btn_bg":       "#EFEFF1",
    "btn_border":   "#D8DADD",
    "btn_hover":    "#E3E5E8",
    "btn_focus":    "#2F80ED",
    "btn_disabled": "#D2D4D7",
    "btn_checked":  "#2F80ED",
    "btn_primary_fg": "#FFFFFF",
}

# Additional semantic groupings from the original palette module are exposed so
# reporting or theming tools can continue to reference them.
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

# Team status colours for Qt table rows and other widgets.  These map the
# lowercase workflow statuses used throughout the operations module.
TEAM_STATUS: Dict[str, Dict[str, str]] = {
    "aol":              {"bg": "#1565C0", "fg": "#ffffff"},
    "arrival":          {"bg": "#00B8D4", "fg": "#1a1a1a"},
    "assigned":         {"bg": "#FFC107", "fg": "#1a1a1a"},
    "available":        {"bg": "#43A047", "fg": "#ffffff"},
    "break":            {"bg": "#AB47BC", "fg": "#ffffff"},
    "briefed":          {"bg": "#FFC107", "fg": "#1a1a1a"},
    "crew rest":        {"bg": "#AB47BC", "fg": "#ffffff"},
    "enroute":          {"bg": "#1aa8a8", "fg": "#1a1a1a"},
    "out of service":   {"bg": "#E53935", "fg": "#ffffff"},
    "report writing":   {"bg": "#CE93D8", "fg": "#1a1a1a"},
    "returning":        {"bg": "#0288D1", "fg": "#ffffff"},
    "tol":              {"bg": "#1565C0", "fg": "#ffffff"},
    "wheels down":      {"bg": "#0288D1", "fg": "#ffffff"},
    "post incident":    {"bg": "#CE93D8", "fg": "#1a1a1a"},
    "find":             {"bg": "#FB8C00", "fg": "#1a1a1a"},
    "complete":         {"bg": "#2E7D32", "fg": "#ffffff"},
}

VALIDATION_STATUS: Dict[str, Dict[str, str]] = {
    "ready":                 {"bg": "#098d00", "fg": "#000000"},
    "ready with limitations": {"bg": "#FFC107", "fg": "#1a1a1a"},
    "not ready":             {"bg": "#E53935", "fg": "#ffffff"},
    "not evaluated":         {"bg": "#9e9e9e", "fg": "#000000"},
}

RESOURCE_STATUS: Dict[str, Dict[str, str]] = {
    "Pending":        {"bg": "#efe229", "fg": "#000000"},
    "Enroute":        {"bg": "#006ab6", "fg": "#000000"},
    "Checked In":     {"bg": "#00e113", "fg": "#000000"},
    "Assigned":       {"bg": "#581ab4", "fg": "#ffffff"},
    "Available":      {"bg": "#098d00", "fg": "#000000"},
    "Out of Service": {"bg": "#c73221", "fg": "#010101"},
    "Preparing for Demobilization": {"bg": "#cc8400", "fg": "#000000"},
    "Demobilized":    {"bg": "#888888", "fg": "#363636"},
    "Cancelled":      {"bg": "#E53935", "fg": "#ffffff"},
}

FINANCE_ESTIMATE_STATUS: Dict[str, Dict[str, str]] = {
    "estimated":       {"bg": "#CE93D8", "fg": "#1a1a1a"},
    "committed":       {"bg": "#FFC107", "fg": "#1a1a1a"},
    "satisfied":       {"bg": "#00e113", "fg": "#000000"},
    "closed":          {"bg": "#888888", "fg": "#363636"},
    "active":          {"bg": "#098d00", "fg": "#000000"},
    "inactive":        {"bg": "#c73221", "fg": "#010101"},
}

TASK_STATUS: Dict[str, Dict[str, str]] = {
    "created":          {"bg": "#90A4AE", "fg": "#1a1a1a"},
    "planned":          {"bg": "#CE93D8", "fg": "#1a1a1a"},
    "assigned":         {"bg": "#FFC107", "fg": "#1a1a1a"},
    "in progress":      {"bg": "#00ACC1", "fg": "#ffffff"},
    "complete":         {"bg": "#2E7D32", "fg": "#ffffff"},
    "cancelled":        {"bg": "#E53935", "fg": "#ffffff"},
}

# No prior light-theme variant existed (the desktop dialog this was promoted
# from never themed these at all, dark or light); chosen to match this
# file's general brighter/more-saturated pattern relative to dark.py.
OBJECTIVE_STATUS: Dict[str, Dict[str, str]] = {
    "draft":            {"bg": "#90A4AE", "fg": "#1a1a1a"},
    "active":           {"bg": "#43A047", "fg": "#ffffff"},
    "deferred":         {"bg": "#FFCA28", "fg": "#1a1a1a"},
    "completed":        {"bg": "#1E88E5", "fg": "#ffffff"},
    "cancelled":        {"bg": "#9E9E9E", "fg": "#1a1a1a"},
}

SEGMENT_PLANNING_STATUS: Dict[str, Dict[str, str]] = {
    "draft":                  {"bg": "#B0BEC5", "fg": "#1a1a1a"},
    "ready for evaluation":   {"bg": "#CE93D8", "fg": "#1a1a1a"},
    "evaluated":              {"bg": "#26C6DA", "fg": "#1a1a1a"},
    "ready for assignment":   {"bg": "#FFC107", "fg": "#1a1a1a"},
    "deferred":               {"bg": "#E53935", "fg": "#ffffff"},
}

SEGMENT_SEARCH_STATUS: Dict[str, Dict[str, str]] = {
    "unassigned":             {"bg": "#90A4AE", "fg": "#1a1a1a"},
    "assigned":               {"bg": "#FFC107", "fg": "#1a1a1a"},
    "in progress":            {"bg": "#00ACC1", "fg": "#ffffff"},
    "searched":                {"bg": "#2E7D32", "fg": "#ffffff"},
    "partially searched":     {"bg": "#FB8C00", "fg": "#1a1a1a"},
}

SEGMENT_REVIEW_STATUS: Dict[str, Dict[str, str]] = {
    "pending review":         {"bg": "#B0BEC5", "fg": "#1a1a1a"},
    "needs re-search":        {"bg": "#E53935", "fg": "#ffffff"},
    "closed":                 {"bg": "#2E7D32", "fg": "#ffffff"},
}

OBJECTIVE_PRIORITY: Dict[str, Dict[str, str]] = {
    "low":              {"bg": "#78909C", "fg": "#1a1a1a"},
    "normal":           {"bg": "#1E88E5", "fg": "#ffffff"},
    "high":             {"bg": "#FB8C00", "fg": "#1a1a1a"},
    "urgent":           {"bg": "#E53935", "fg": "#ffffff"},
}

OPERATIONAL_PERIOD_STATUS: Dict[str, Dict[str, str]] = {
    "Planned":          {"bg": "#90A4AE", "fg": "#1a1a1a"},
    "Active":           {"bg": "#43A047", "fg": "#ffffff"},
    "Complete":         {"bg": "#1E88E5", "fg": "#ffffff"},
    "Canceled":         {"bg": "#E53935", "fg": "#ffffff"},
}

MEETING_STATUS: Dict[str, Dict[str, str]] = {
    "draft":            {"bg": "#CE93D8", "fg": "#1a1a1a"},
    "scheduled":        {"bg": "#FFC107", "fg": "#1a1a1a"},
    "ready":            {"bg": "#00ACC1", "fg": "#ffffff"},
    "completed":        {"bg": "#2E7D32", "fg": "#ffffff"},
    "canceled":         {"bg": "#E53935", "fg": "#ffffff"},
}

# Planned Events Toolkit Event Schedule item statuses (Phase 1A/1B). Keys
# match the exact values in plannedtoolkit.py's SCHEDULE_STATUSES.
EVENT_SCHEDULE_STATUS: Dict[str, Dict[str, str]] = {
    "Scheduled":        {"bg": "#90A4AE", "fg": "#1a1a1a"},
    "In Progress":      {"bg": "#00ACC1", "fg": "#ffffff"},
    "Delayed":          {"bg": "#FFC107", "fg": "#1a1a1a"},
    "Completed":        {"bg": "#2E7D32", "fg": "#ffffff"},
    "Cancelled":        {"bg": "#E53935", "fg": "#ffffff"},
}

# Shared, program-wide Checklist system (server status values
# not_started/in_progress/completed/archived — see
# sarapp_db.services.checklist_service.CHECKLIST_STATUSES) — keep these
# four keys in sync with that module if its status set ever changes.
CHECKLIST_STATUS: Dict[str, Dict[str, str]] = {
    "Not Started":      {"bg": "#90A4AE", "fg": "#1a1a1a"},
    "In Progress":      {"bg": "#1976D2", "fg": "#ffffff"},
    "Completed":        {"bg": "#2E7D32", "fg": "#ffffff"},
    "Archived":         {"bg": "#78716C", "fg": "#ffffff"},
}

SITREP_STATUS: Dict[str, Dict[str, str]] = {
    "draft":              {"bg": "#B0BEC5", "fg": "#1a1a1a"},
    "ready_for_review":   {"bg": "#FFC107", "fg": "#1a1a1a"},
    "needs_revision":     {"bg": "#E53935", "fg": "#ffffff"},
    "approved":           {"bg": "#43A047", "fg": "#ffffff"},
    "distributed":        {"bg": "#1E88E5", "fg": "#ffffff"},
    "archived":           {"bg": "#90A4AE", "fg": "#1a1a1a"},
}

# Planning / Tactics & Resources module — Work Assignment planning status,
# safety status, and priority chips (strategy board and detail window).
WA_PLANNING_STATUS: Dict[str, Dict[str, str]] = {
    "Draft":                  {"bg": "#78716C", "fg": "#ffffff"},
    "Under Review":           {"bg": "#1976D2", "fg": "#ffffff"},
    "Approved":               {"bg": "#43A047", "fg": "#ffffff"},
    "Ready for IAP":          {"bg": "#00897B", "fg": "#ffffff"},
    "Assigned to Operations": {"bg": "#5E35B1", "fg": "#ffffff"},
    "In Progress":            {"bg": "#FB8C00", "fg": "#1a1a1a"},
    "Complete":               {"bg": "#43A047", "fg": "#ffffff"},
    "Cancelled":              {"bg": "#B71C1C", "fg": "#ffffff"},
    "Archived":               {"bg": "#9E9E9E", "fg": "#1a1a1a"},
}

WA_SAFETY_STATUS: Dict[str, Dict[str, str]] = {
    "Unchecked":            {"bg": "#78716C", "fg": "#ffffff"},
    "Needs Review":         {"bg": "#FB8C00", "fg": "#1a1a1a"},
    "Hazards Identified":   {"bg": "#E53935", "fg": "#ffffff"},
    "Mitigations Complete": {"bg": "#00897B", "fg": "#ffffff"},
    "Safety Approved":      {"bg": "#43A047", "fg": "#ffffff"},
    "Safety Concern":       {"bg": "#B71C1C", "fg": "#ffffff"},
}

WA_RESOURCE_STATUS: Dict[str, Dict[str, str]] = {
    "Unreviewed":          {"bg": "#78716C", "fg": "#ffffff"},
    "Needs Identified":    {"bg": "#1976D2", "fg": "#ffffff"},
    "Partially Filled":    {"bg": "#FB8C00", "fg": "#1a1a1a"},
    "Filled":              {"bg": "#43A047", "fg": "#ffffff"},
    "Overfilled":          {"bg": "#00897B", "fg": "#ffffff"},
    "Gap Exists":          {"bg": "#E53935", "fg": "#ffffff"},
    "Logistics Requested": {"bg": "#7E57C2", "fg": "#ffffff"},
}

WA_PRIORITY: Dict[str, Dict[str, str]] = {
    "Low":    {"bg": "#78716C", "fg": "#ffffff"},
    "Normal": {"bg": "#1976D2", "fg": "#ffffff"},
    "High":   {"bg": "#FB8C00", "fg": "#1a1a1a"},
    "Urgent": {"bg": "#E53935", "fg": "#ffffff"},
}

NARRATIVE_STATUS: Dict[str, Dict[str, str]] = {
    "critical": {"bg": "#f2b8b5", "fg": "#1a1a1a"},
}

# Login screen's saved-connection library — reachability of a saved server.
CONNECTION_STATUS: Dict[str, Dict[str, str]] = {
    "online":   {"bg": "#43A047", "fg": "#ffffff"},
    "offline":  {"bg": "#E53935", "fg": "#ffffff"},
    "checking": {"bg": "#90A4AE", "fg": "#1a1a1a"},
}

# Incident chat message bubbles — the sender's own messages vs. everyone else's.
CHAT_BUBBLE: Dict[str, Dict[str, str]] = {
    "own":   {"bg": PALETTE["ctrl_focus"], "fg": "#ffffff", "time_fg": "#e4edfc"},
    "other": {"bg": PALETTE["ctrl_bg"], "fg": PALETTE["fg_primary"], "time_fg": PALETTE["fg_muted"]},
}

WEATHER_SEVERITY: Dict[str, Dict[str, str]] = {
    "extreme":  {"bg": "#a3123a", "fg": "#ffffff"},
    "severe":   {"bg": "#c1440e", "fg": "#ffffff"},
    "moderate": {"bg": "#946b00", "fg": "#ffffff"},
    "minor":    {"bg": "#7a6a12", "fg": "#ffffff"},
    "unknown":  {"bg": "#8b96a1", "fg": "#1c232b"},
    "normal":   {"bg": "#1f7a52", "fg": "#ffffff"},
    "go":       {"bg": "#1f7a52", "fg": "#ffffff"},
    "marginal": {"bg": "#946b00", "fg": "#ffffff"},
    "no_go":    {"bg": "#a3123a", "fg": "#ffffff"},
}

TEAM_TYPE_COLORS: Dict[str, str] = {
    "team_type_search_rescue":       "#228b22",
    "team_type_fire":                "#c62828",
    "team_type_ems":                 "#00838f",
    "team_type_law_enforcement":     "#1565c0",
    "team_type_aviation":            "#00a8ff",
    "team_type_emergency_management": "#8e24aa",
    "team_type_public_works":        "#ef6c00",
    "team_type_planned_event":       "#008f6a",
    "team_type_general":             "#7a7a7a",
    "team_type_default":             "#7a7a7a",
    "GT":       "#228b22",
    "UDF":      "#ffeb3b",
    "LSAR":     "#228b22",
    "DF":       "#ffeb3b",
    "GT/UAS":   "#00b987",
    "UDF/UAS":  "#ffd54f",
    "UAS":      "#00cec9",
    "AIR":      "#00a8ff",
    "K9":       "#8b0000",
    "UTIL":     "#7a7a7a",
}

TEAM_TYPE_TEXT_COLORS: Dict[str, str] = {
    "team_text_white":   "#ffffff",
    "team_text_black":   "#000000",
    "team_text_light":   "#f5f5f5",
    "team_text_dark":    "#1a1a1a",
    "team_text_red":     "#b71c1c",
    "team_text_blue":    "#0d47a1",
    "team_text_green":   "#1b5e20",
    "team_text_amber":   "#8d5b00",
    "team_text_cyan":    "#006064",
    "team_text_magenta": "#6a1b9a",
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
    "Not Contacted":     {"bg": "#78909C", "fg": "#1a1a1a"},
    "Contacted":         {"bg": "#1976D2", "fg": "#ffffff"},
    "Awaiting Response": {"bg": "#FB8C00", "fg": "#1a1a1a"},
    "Standby":           {"bg": "#5E35B1", "fg": "#ffffff"},
    "Supporting":        {"bg": "#00897B", "fg": "#ffffff"},
    "Active":            {"bg": "#43A047", "fg": "#ffffff"},
    "Demobilizing":      {"bg": "#8E24AA", "fg": "#ffffff"},
    "Released":          {"bg": "#78716C", "fg": "#ffffff"},
    "Unavailable":       {"bg": "#E53935", "fg": "#ffffff"},
}

LIAISON_PRIORITY: Dict[str, Dict[str, str]] = {
    "Low":      {"bg": "#43A047", "fg": "#ffffff"},
    "Medium":   {"bg": "#1976D2", "fg": "#ffffff"},
    "High":     {"bg": "#FB8C00", "fg": "#1a1a1a"},
    "Critical": {"bg": "#E53935", "fg": "#ffffff"},
}

# ICS-206 Medical Plan version chips, keyed by approval status
# (not_started = editable draft; every other status locks the version).
MEDICAL_PLAN_STATUS: Dict[str, Dict[str, str]] = {
    "not_started": {"bg": "#607D8B", "fg": "#ffffff"},
    "pending":     {"bg": "#FB8C00", "fg": "#1a1a1a"},
    "approved":    {"bg": "#2E7D32", "fg": "#ffffff"},
    "rejected":    {"bg": "#C62828", "fg": "#ffffff"},
}

LIAISON_REPORT_STATE: Dict[str, Dict[str, str]] = {
    "ready":     {"bg": "#2E7D32", "fg": "#ffffff"},
    "not_ready": {"bg": "#FB8C00", "fg": "#1a1a1a"},
}

# Generic approval-chain chip (ICS-205/206, IWI, IAP sign-off inbox/badge).
APPROVAL_STATUS: Dict[str, Dict[str, str]] = {
    "not_started": {"bg": "#607D8B", "fg": "#ffffff"},
    "pending":     {"bg": "#FB8C00", "fg": "#1a1a1a"},
    "approved":    {"bg": "#2E7D32", "fg": "#ffffff"},
    "rejected":    {"bg": "#C62828", "fg": "#ffffff"},
}

# Per-step indicator dot in the approval timeline widget.
APPROVAL_STEP_STATUS: Dict[str, Dict[str, str]] = {
    "waiting":   {"bg": "#9E9E9E", "fg": "#9E9E9E"},
    "active":    {"bg": "#FB8C00", "fg": "#FB8C00"},
    "completed": {"bg": "#2E7D32", "fg": "#2E7D32"},
    "skipped":   {"bg": "#BDBDBD", "fg": "#BDBDBD"},
}

# Highlight color for "it's your turn to sign" badges/timelines.
APPROVAL_AWAITING_ME_COLOR = "#E65100"

# Agency Requests board — status chips. Deliberately a different hue family
# than LIAISON_PRIORITY (blue/orange/red) since both badges sit side by side
# on the same card — reusing a priority hue here would make them unreadable
# as distinct signals.
LIAISON_REQUEST_STATUS: Dict[str, Dict[str, str]] = {
    "Open":        {"bg": "#7C3AED", "fg": "#ffffff"},
    "In Progress": {"bg": "#0891B2", "fg": "#ffffff"},
    "Resolved":    {"bg": "#00897B", "fg": "#ffffff"},
    "Declined":    {"bg": "#78716C", "fg": "#ffffff"},
    "Cancelled":   {"bg": "#78716C", "fg": "#ffffff"},
}

# Planned Event Toolkit — see profiles/dark.py for the rationale.
PLANNED_SCHEDULE_STATUS: Dict[str, Dict[str, str]] = {
    "Scheduled":   {"bg": "#1565C0", "fg": "#ffffff"},
    "In Progress": {"bg": "#0891B2", "fg": "#ffffff"},
    "Completed":   {"bg": "#00897B", "fg": "#ffffff"},
    "Delayed":     {"bg": "#ffc107", "fg": "#1a1a1a"},
    "Cancelled":   {"bg": "#78716C", "fg": "#ffffff"},
}

PLANNED_ASSIGNMENT_STATE: Dict[str, Dict[str, str]] = {
    "Pending":  {"bg": "#78716C", "fg": "#ffffff"},
    "Active":   {"bg": "#0891B2", "fg": "#ffffff"},
    "Promoted": {"bg": "#7C3AED", "fg": "#ffffff"},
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
    "informational": {"accent": "#555555", "background": "#F2F2F2"},
    "routine": {"accent": "#707070", "background": "#F7F7F7"},
    "priority": {"accent": "#9A6B00", "background": "#FFF4D6"},
    "emergency": {"accent": "#B42318", "background": "#FDE7E5"},
}
NOTIFICATION_CATEGORY = {
    "operations": {"label": "OPS", "accent": "#245EAF"},
    "communications": {"label": "COMMS", "accent": "#087EA4"},
    "safety": {"label": "SAFETY", "accent": "#8A6200"},
    "logistics": {"label": "LOG", "accent": "#6F42A6"},
    "planning": {"label": "PLAN", "accent": "#147A45"},
    "administrative": {"label": "ADMIN", "accent": "#606060"},
    "system": {"label": "SYS", "accent": "#606060"},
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
