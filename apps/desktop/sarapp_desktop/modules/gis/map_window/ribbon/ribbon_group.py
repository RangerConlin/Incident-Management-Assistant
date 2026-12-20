"""RibbonGroup: a labeled cluster of tool buttons/dropdowns within a ribbon
tab.

Every group is exactly one row tall (PRIMARY_HEIGHT of button content) —
buttons never wrap inside a group, the classic Office/CAD ribbon rule. A
primary action (add_button/add_menu_button) is a full-height single button.
A pair of related or opposite actions (Zoom In/Zoom Out, Previous/Next,
Clear/Zoom to Selection) is added with add_button_pair: two small buttons
stacked in one column, sharing the same footprint a single primary button
would take, instead of each getting its own full-size button. If a whole
group doesn't fit the tab's row at all (see RibbonTabPage), it collapses to
one small dropdown button that reveals the same content in a popup — a
group is never simply hidden or scrolled.
"""

from __future__ import annotations

from typing import Callable

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMenu,
    QSizePolicy,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from styles.tokens import ICON_SIZE_MD, ICON_SIZE_SM
from utils.styles import ribbon_colors, subscribe_theme

_LARGE_ICON_FONT_PX = 20

# Every group's button row is this tall, full stop — a primary button fills
# it; a pair of secondary buttons splits it in half with PAIR_GAP between.
PRIMARY_HEIGHT = 42
PAIR_GAP = 2
SECONDARY_HEIGHT = (PRIMARY_HEIGHT - PAIR_GAP) // 2


def _button_min_size(button: QToolButton, text: str, *, large: bool) -> QSize:
    """Size a button to fully fit its own label, with minimal padding —
    never smaller than the content needs, never padded out beyond it.

    A blanket pixel floor (e.g. "every button is at least 64px wide")
    forces long labels like "Communications Site" to be squeezed and
    mid-word-ellipsized. Measuring each button's own text means it never
    truncates. Height is fixed (PRIMARY_HEIGHT or SECONDARY_HEIGHT): groups
    never wrap, so only the group's total width grows with its content.
    """
    text_width = button.fontMetrics().horizontalAdvance(text)
    if large:
        return QSize(max(40, text_width + 10), PRIMARY_HEIGHT)
    return QSize(text_width + 20, SECONDARY_HEIGHT)


class RibbonGroup(QFrame):
    """A titled group of controls (buttons/dropdowns) inside a ribbon tab page."""

    def __init__(self, title: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("ribbonGroup")
        self._title = title
        self._collapsed = False
        self._expanded_size: QSize | None = None
        self._popup: QWidget | None = None
        self._popup_layout: QVBoxLayout | None = None

        outer = QVBoxLayout(self)
        outer.setContentsMargins(5, 3, 5, 2)
        outer.setSpacing(2)
        self._outer = outer

        # A single row of slots — never wraps. Each slot is either one
        # primary button or one add_button_pair column; both are exactly
        # PRIMARY_HEIGHT tall, so the row (and the whole group) never grows
        # taller no matter how many slots it holds.
        self._content = QWidget(self)
        self._slots_row = QHBoxLayout(self._content)
        self._slots_row.setContentsMargins(0, 0, 0, 0)
        self._slots_row.setSpacing(4)
        outer.addWidget(self._content)

        # When RibbonTabPage stretches this group taller than its own
        # natural height (to match a taller sibling in the same row — e.g.
        # one holding a combo box), this stretch sinks the label into that
        # extra space so every group's label sits on the same bottom edge.
        outer.addStretch(1)

        self._label = QLabel(title, self)
        self._label.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        outer.addWidget(self._label)

        # Collapsed groups should be true overflow affordances, not wide
        # renamed copies of the full group. The tooltip keeps the full name.
        short_titles = {
            "Navigation": "Nav",
            "Find / Go To": "Find",
            "Operational View": "View",
            "Quick Add": "Add",
            "Selection": "Sel",
            "Map Utilities": "Map",
            "Operational Points": "Points",
            "Operational Lines": "Lines",
            "Operational Areas": "Areas",
        }
        short_title = short_titles.get(title, title.split(" ")[0][:6])
        self._collapse_button = QToolButton(self)
        self._collapse_button.setObjectName("ribbonGroupCollapsed")
        self._collapse_button.setText(f"{short_title} ▾")
        self._collapse_button.setToolTip(f"Show {title} options")
        self._collapse_button.setAutoRaise(True)
        self._collapse_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._collapse_button.clicked.connect(self._show_popup)
        self._collapse_button.hide()
        outer.addWidget(self._collapse_button)

        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)

        subscribe_theme(self, self._on_theme_changed)

    def sizeHint(self) -> QSize:  # noqa: N802 - Qt override
        return self.expanded_target_size()

    def minimumSizeHint(self) -> QSize:  # noqa: N802 - Qt override
        return self.expanded_target_size()

    # ------------------------------------------------------------------
    def _make_button(
        self,
        text: str,
        *,
        icon_text: str = "",
        icon: QIcon | None = None,
        checkable: bool = False,
        tooltip: str = "",
        on_click: Callable[[], None] | None = None,
        large: bool,
    ) -> QToolButton:
        button = QToolButton(self._content)
        button.setToolTip(tooltip or text)
        button.setCheckable(checkable)
        button.setAutoRaise(True)
        if icon is not None:
            button.setIcon(icon)
            icon_size = ICON_SIZE_MD if large else ICON_SIZE_SM
            button.setIconSize(QSize(icon_size, icon_size))
            button.setText(text)
            if large:
                button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            else:
                button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        else:
            button.setText(icon_text or text)
            if large:
                button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
                if icon_text:
                    button.setObjectName("ribbonIconButton")
            else:
                button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        size = _button_min_size(button, icon_text or text, large=large)
        button.setMinimumSize(size)
        button.setMaximumHeight(size.height())
        button.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        if on_click is not None:
            button.clicked.connect(on_click)
        return button

    def add_button(
        self,
        text: str,
        *,
        icon_text: str = "",
        icon: QIcon | None = None,
        checkable: bool = False,
        tooltip: str = "",
        on_click: Callable[[], None] | None = None,
        large: bool = True,
    ) -> QToolButton:
        """A primary action: one full-height button."""
        button = self._make_button(
            text,
            icon_text=icon_text,
            icon=icon,
            checkable=checkable,
            tooltip=tooltip,
            on_click=on_click,
            large=large,
        )
        self._slots_row.addWidget(button)
        return button

    def add_button_pair(
        self,
        top: dict,
        bottom: dict,
    ) -> tuple[QToolButton, QToolButton]:
        """Two related or opposite actions (e.g. Zoom In/Zoom Out) stacked
        as small buttons sharing one column, instead of each taking a full
        primary slot. Each of top/bottom takes the same keyword arguments
        as add_button (text, icon, tooltip, on_click, checkable)."""
        column = QWidget(self._content)
        column.setFixedHeight(PRIMARY_HEIGHT)
        column_layout = QVBoxLayout(column)
        column_layout.setContentsMargins(0, 0, 0, 0)
        column_layout.setSpacing(PAIR_GAP)

        top_button = self._make_button(**top, large=False)
        bottom_button = self._make_button(**bottom, large=False)
        column_layout.addWidget(top_button)
        column_layout.addWidget(bottom_button)

        self._slots_row.addWidget(column)
        return top_button, bottom_button

    def add_menu_button(
        self,
        text: str,
        menu: QMenu,
        *,
        tooltip: str = "",
        large: bool = True,
    ) -> QToolButton:
        button = QToolButton(self._content)
        button.setText(text)
        button.setToolTip(tooltip or text)
        button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        button.setMenu(menu)
        button.setAutoRaise(True)
        if large:
            button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        else:
            button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        # Menu buttons also need room for the drop-down arrow indicator.
        min_size = _button_min_size(button, text, large=large)
        min_size.setWidth(min_size.width() + 14)
        button.setMinimumSize(min_size)
        button.setMaximumHeight(min_size.height())
        button.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self._slots_row.addWidget(button)
        return button

    def add_combo(self, items: list[tuple[str, object]], *, tooltip: str = "") -> QComboBox:
        combo = QComboBox(self._content)
        for label, data in items:
            combo.addItem(label, data)
        if tooltip:
            combo.setToolTip(tooltip)
        combo.setMinimumWidth(80)
        combo.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self._slots_row.addWidget(combo, 0, Qt.AlignmentFlag.AlignVCenter)
        return combo

    def add_widget(self, widget: QWidget) -> None:
        widget.setParent(self._content)
        # AlignVCenter: an arbitrary widget (e.g. a QLineEdit) keeps its own
        # natural height and centers within the row instead of being
        # stretched to PRIMARY_HEIGHT, which a plain text field has no
        # maximumHeight to resist.
        self._slots_row.addWidget(widget, 0, Qt.AlignmentFlag.AlignVCenter)

    def add_stretch(self) -> None:
        pass  # no-op: a single fixed row has no concept of trailing stretch

    def add_vertical_separator(self) -> None:
        pass  # no-op: a rule mid-row reads as clutter at this density

    # -- Collapse / expand ------------------------------------------------
    def expanded_target_size(self) -> QSize:
        """The group's footprint when fully expanded — constant regardless
        of window size, since a group's own row never wraps. Used by
        RibbonTabPage to decide, once per resize, which groups fit in the
        row and which must collapse. Computed once and cached: recomputing
        while the group happens to be collapsed (its content currently
        living in the popup) would measure the wrong thing."""
        if self._expanded_size is None:
            self._expanded_size = self._compute_expanded_size()
        return self._expanded_size

    def _compute_expanded_size(self) -> QSize:
        count = self._slots_row.count()
        if count == 0:
            content_width = 0
            content_height = 0
        else:
            spacing = self._slots_row.spacing()
            widget_sizes = [
                self._slots_row.itemAt(i).widget().sizeHint().expandedTo(
                    self._slots_row.itemAt(i).widget().minimumSize()
                )
                for i in range(count)
            ]
            content_width = sum(size.width() for size in widget_sizes) + spacing * (count - 1)
            content_height = max(size.height() for size in widget_sizes)

        margins = self._outer.contentsMargins()
        label_height = self._label.sizeHint().height()
        collapsed_width = self._collapse_button.sizeHint().width()
        width = max(content_width, collapsed_width) + margins.left() + margins.right()
        # Two spacing gaps, not one: the outer layout is content, a stretch
        # spacer (to bottom-anchor the label when a sibling group stretches
        # this one taller), then the label.
        height = (
            content_height
            + self._outer.spacing() * 2
            + label_height
            + margins.top()
            + margins.bottom()
        )
        return QSize(width, height)

    def set_collapsed(self, collapsed: bool) -> None:
        if collapsed == self._collapsed:
            return
        self._collapsed = collapsed
        if collapsed:
            self._content.hide()
            self._label.hide()
            self._collapse_button.show()
            if self._popup is not None and self._popup.isVisible():
                self._popup.hide()
        else:
            if self._popup is not None:
                self._popup.hide()
            if self._content.parent() is not self:
                self._content.setParent(self)
                self._outer.insertWidget(0, self._content)
            self._content.show()
            self._label.show()
            self._collapse_button.hide()

    def is_collapsed(self) -> bool:
        return self._collapsed

    def collapsed_target_width(self) -> int:
        return self._collapse_button.sizeHint().width()

    def collapsed_target_size(self) -> QSize:
        margins = self._outer.contentsMargins()
        hint = self._collapse_button.sizeHint()
        return QSize(
            hint.width() + margins.left() + margins.right(),
            hint.height() + margins.top() + margins.bottom(),
        )

    def target_size_for_state(self, collapsed: bool) -> QSize:
        return self.collapsed_target_size() if collapsed else self.expanded_target_size()

    def _show_popup(self) -> None:
        if self._popup is None:
            self._popup = QWidget(self, Qt.WindowType.Popup)
            self._popup_layout = QVBoxLayout(self._popup)
            self._popup_layout.setContentsMargins(6, 6, 6, 6)
            self._popup_layout.setSpacing(2)
        if self._content.parent() is not self._popup:
            self._content.setParent(self._popup)
            self._popup_layout.addWidget(self._content)
        self._content.show()
        pos = self._collapse_button.mapToGlobal(self._collapse_button.rect().bottomLeft())
        self._popup.move(pos)
        self._popup.show()
        self._popup.adjustSize()

    # ------------------------------------------------------------------
    def _on_theme_changed(self, _name: str) -> None:
        colors = ribbon_colors()
        group_bg = colors["group_bg"]
        group_border = colors["group_border"]
        label_fg = colors["group_label_fg"]
        self.setStyleSheet(
            "QFrame#ribbonGroup {"
            f" background-color: {group_bg.name()};"
            f" border-right: 1px solid {group_border.name()};"
            "}"
            "QToolButton#ribbonIconButton {"
            f" font-size: {_LARGE_ICON_FONT_PX}px;"
            "}"
            "QToolButton#ribbonGroupCollapsed {"
            f" color: {label_fg.name()};"
            f" background-color: {group_bg.name()};"
            f" border: 1px solid {group_border.name()};"
            " border-radius: 3px; padding: 4px 8px;"
            "}"
        )
        self._label.setStyleSheet(f"color: {label_fg.name()}; font-size: 10px;")
