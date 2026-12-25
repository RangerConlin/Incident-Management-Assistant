"""Themed splash screen shown while the app loads, before the main window appears."""

from __future__ import annotations

from pathlib import Path
from typing import Mapping

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPainter, QPixmap
from PySide6.QtWidgets import QApplication, QSplashScreen

_BRAND_DIR = Path(__file__).resolve().parent.parent / "assets" / "branding"
_LOGO_PATHS = {
    "dark": _BRAND_DIR / "horizon_full_logo_dark.png",
    "light": _BRAND_DIR / "horizon_full_logo_light.png",
}

_WIDTH = 480
_HEIGHT = 300


def _build_pixmap(tokens: Mapping[str, str], theme_name: str) -> QPixmap:
    pixmap = QPixmap(_WIDTH, _HEIGHT)
    pixmap.fill(QColor(tokens["bg_panel"]))

    painter = QPainter(pixmap)
    try:
        painter.setRenderHint(QPainter.Antialiasing, True)

        logo_path = _LOGO_PATHS.get(theme_name, _LOGO_PATHS["dark"])
        if logo_path.exists():
            logo = QPixmap(str(logo_path)).scaledToHeight(200, Qt.SmoothTransformation)
            logo_x = (pixmap.width() - logo.width()) // 2
            logo_y = (pixmap.height() - logo.height()) // 2 - 20
            painter.drawPixmap(logo_x, logo_y, logo)
    finally:
        painter.end()

    return pixmap


class SplashScreen(QSplashScreen):
    """Frameless splash shown from app launch until the main window is ready.

    Call `set_status()` as startup moves through its phases (connecting,
    signing in, loading incident data, building the workspace) so the window
    gives feedback instead of sitting there blank.
    """

    def __init__(self, tokens: Mapping[str, str], theme_name: str = "dark"):
        super().__init__(_build_pixmap(tokens, theme_name))
        self.setWindowFlag(Qt.WindowStaysOnTopHint, True)
        self._status_color = QColor(tokens["fg_muted"])
        self.set_status("Starting...")

    def set_status(self, text: str) -> None:
        self.showMessage(text, Qt.AlignHCenter | Qt.AlignBottom, self._status_color)
        app = QApplication.instance()
        if app is not None:
            app.processEvents()
