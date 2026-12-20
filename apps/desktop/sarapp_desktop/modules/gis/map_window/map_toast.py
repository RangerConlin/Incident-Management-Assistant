"""MapToast: small transient status message overlaid on the map canvas.

Replaces the old BottomPanel "Log" tab. One message at a time, auto-dismissing,
no history kept — this is tool feedback ("click the map to place...", "could
not create feature...") rather than anything worth keeping a log of.
"""

from __future__ import annotations

from PySide6.QtCore import Property, QEasingCurve, QEvent, QPropertyAnimation, QTimer, Qt
from PySide6.QtWidgets import QFrame, QGraphicsOpacityEffect, QHBoxLayout, QLabel, QWidget

from utils.styles import get_palette, ribbon_colors, subscribe_theme

_DEFAULT_DURATION_MS = 4000
_MARGIN = 16


class MapToast(QFrame):
    def __init__(self, anchor: QWidget) -> None:
        super().__init__(anchor)
        self._anchor = anchor
        self.setObjectName("mapToast")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 8, 14, 8)
        self._label = QLabel("", self)
        self._label.setWordWrap(True)
        layout.addWidget(self._label)

        self._opacity_effect = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(self._opacity_effect)
        self._opacity = 0.0
        self._opacity_effect.setOpacity(0.0)

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._fade_out)

        self._is_error = False
        self._apply_theme()
        subscribe_theme(self, lambda *_: self._apply_theme())

        anchor.installEventFilter(self)
        self.hide()

    # -- opacity animation property --------------------------------------
    def _get_opacity(self) -> float:
        return self._opacity

    def _set_opacity(self, value: float) -> None:
        self._opacity = value
        self._opacity_effect.setOpacity(value)

    opacity = Property(float, _get_opacity, _set_opacity)  # type: ignore[assignment]

    # -- public API ---------------------------------------------------------
    def show_message(self, text: str, *, is_error: bool = False, duration_ms: int = _DEFAULT_DURATION_MS) -> None:
        self._label.setText(text)
        self._is_error = is_error
        self._apply_theme()
        self._reflow()
        self.show()
        self.raise_()
        self._animate(to=1.0, duration=150)
        self._timer.start(max(1000, duration_ms))

    # -- internals ------------------------------------------------------
    def eventFilter(self, obj, event):  # noqa: N802
        if obj is self._anchor and event.type() == QEvent.Type.Resize:
            self._reflow()
        return super().eventFilter(obj, event)

    def _reflow(self) -> None:
        self.setMaximumWidth(max(self._anchor.width() - 2 * _MARGIN, 0))
        self.adjustSize()
        x = (self._anchor.width() - self.width()) // 2
        y = self._anchor.height() - self.height() - _MARGIN
        self.move(max(x, 0), max(y, 0))

    def _fade_out(self) -> None:
        self._animate(to=0.0, duration=200, finished_cb=self.hide)

    def _animate(self, *, to: float, duration: int, finished_cb=None) -> None:
        anim = QPropertyAnimation(self, b"opacity", self)
        anim.setDuration(duration)
        anim.setStartValue(self._opacity)
        anim.setEndValue(to)
        anim.setEasingCurve(QEasingCurve.Type.InOutQuad)
        if finished_cb is not None:
            anim.finished.connect(finished_cb)
        anim.start(QPropertyAnimation.DeletionPolicy.DeleteWhenStopped)

    def _apply_theme(self) -> None:
        colors = ribbon_colors()
        bg = colors["strip_bg"]
        border = get_palette()["danger"] if self._is_error else colors["strip_border"]
        self.setStyleSheet(
            "QFrame#mapToast {"
            f" background-color: {bg.name()};"
            f" border: 1px solid {border.name()};"
            " border-radius: 6px;"
            "}"
        )
