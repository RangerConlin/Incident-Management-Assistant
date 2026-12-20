"""FlowLayout: lays out child widgets left-to-right, wrapping to a new row
when a widget doesn't fit the available width — the standard Qt "flow
layout" recipe. Used so ribbon groups always stay fully visible (wrapping
to a second row instead of being hidden behind an overflow button or
squeezed into illegible text)."""

from __future__ import annotations

from PySide6.QtCore import QMargins, QPoint, QRect, QSize, Qt
from PySide6.QtWidgets import QLayout, QSizePolicy, QWidget


class FlowLayout(QLayout):
    def __init__(
        self,
        parent: QWidget | None = None,
        margin: int = 0,
        spacing: int = 4,
        *,
        stretch_row_height: bool = False,
    ) -> None:
        """stretch_row_height: resize every item in a wrapped row to that
        row's tallest item instead of leaving each at its own natural
        height. Used for the tab-level layout of whole RibbonGroups, so
        groups that happened to wrap their own buttons onto a different
        number of rows still bottom-align (RibbonGroup anchors its label to
        the bottom of the extra space via a stretch). Left off (default) for
        a group's own button row, where buttons are already a uniform
        height and stretching could distort a fixed-height widget like a
        combo box."""
        super().__init__(parent)
        if parent is not None:
            self.setContentsMargins(QMargins(margin, margin, margin, margin))
        self.setSpacing(spacing)
        self._items: list = []
        self._stretch_row_height = stretch_row_height

    def __del__(self) -> None:
        while self.count():
            self.takeAt(0)

    def addItem(self, item) -> None:  # noqa: N802 - Qt override
        self._items.append(item)

    def count(self) -> int:  # noqa: N802 - Qt override
        return len(self._items)

    def itemAt(self, index: int):  # noqa: N802 - Qt override
        if 0 <= index < len(self._items):
            return self._items[index]
        return None

    def takeAt(self, index: int):  # noqa: N802 - Qt override
        if 0 <= index < len(self._items):
            return self._items.pop(index)
        return None

    def expandingDirections(self) -> Qt.Orientation:  # noqa: N802 - Qt override
        return Qt.Orientation(0)

    def hasHeightForWidth(self) -> bool:  # noqa: N802 - Qt override
        return True

    def heightForWidth(self, width: int) -> int:  # noqa: N802 - Qt override
        return self._do_layout(QRect(0, 0, width, 0), test_only=True)

    def setGeometry(self, rect: QRect) -> None:  # noqa: N802 - Qt override
        super().setGeometry(rect)
        self._do_layout(rect, test_only=False)

    def sizeHint(self) -> QSize:  # noqa: N802 - Qt override
        return self.minimumSize()

    def minimumSize(self) -> QSize:  # noqa: N802 - Qt override
        size = QSize()
        for item in self._items:
            size = size.expandedTo(item.minimumSize())
        margins = self.contentsMargins()
        size += QSize(margins.left() + margins.right(), margins.top() + margins.bottom())
        return size

    def _do_layout(self, rect: QRect, test_only: bool) -> int:
        left, top, right, bottom = self.getContentsMargins()
        effective_rect = rect.adjusted(left, top, -right, -bottom)
        row_right = effective_rect.right() + 1
        spacing = self.spacing()

        if not self._stretch_row_height:
            x = effective_rect.x()
            y = effective_rect.y()
            line_height = 0
            for item in self._items:
                # Deliberately not skipping on widget.isVisible(): that's
                # False for any not-yet-polished/shown widget (e.g. right
                # after construction, before the window is ever shown),
                # which would make height calculations silently collapse to
                # 0.
                item_size = item.sizeHint().expandedTo(item.minimumSize())
                next_x = x + item_size.width() + spacing
                if x + item_size.width() > row_right and line_height > 0:
                    x = effective_rect.x()
                    y = y + line_height + spacing
                    next_x = x + item_size.width() + spacing
                    line_height = 0

                if not test_only:
                    item.setGeometry(QRect(QPoint(x, y), item_size))

                x = next_x
                line_height = max(line_height, item_size.height())

            return y + line_height - rect.y() + bottom

        # stretch_row_height: first pass groups items into rows using the
        # same wrap decision as above, then a second pass stretches every
        # item in a row to that row's tallest natural height, so sibling
        # groups that wrapped onto a different number of button rows still
        # share a bottom edge.
        rows: list[list[tuple[object, QSize]]] = []
        row: list[tuple[object, QSize]] = []
        x = effective_rect.x()
        line_height = 0
        for item in self._items:
            item_size = item.sizeHint().expandedTo(item.minimumSize())
            if x + item_size.width() > row_right and line_height > 0:
                rows.append(row)
                row = []
                x = effective_rect.x()
                line_height = 0
            row.append((item, item_size))
            x += item_size.width() + spacing
            line_height = max(line_height, item_size.height())
        if row:
            rows.append(row)

        y = effective_rect.y()
        for row in rows:
            row_height = max(size.height() for _item, size in row)
            x = effective_rect.x()
            for item, item_size in row:
                if not test_only:
                    item.setGeometry(QRect(QPoint(x, y), QSize(item_size.width(), row_height)))
                x += item_size.width() + spacing
            y += row_height + spacing

        total_height = (y - spacing) if rows else y
        return total_height - rect.y() + bottom
