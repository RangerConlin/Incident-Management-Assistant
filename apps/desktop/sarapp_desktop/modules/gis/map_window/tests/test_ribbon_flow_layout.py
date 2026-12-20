"""FlowLayout row-stretch behavior used by the ribbon so sibling groups that
wrapped their own buttons onto a different number of rows still bottom-align.

Requires QT_QPA_PLATFORM=offscreen (see docs/archive/design-documents/Instructions/
testing_and_qa.md) since it instantiates real Qt widgets.
"""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtWidgets import QApplication, QLabel, QWidget

from modules.gis.map_window.ribbon.flow_layout import FlowLayout


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication([])
    yield app


def _labeled(parent: QWidget, text: str, height: int) -> QLabel:
    label = QLabel(text, parent)
    # setMinimumSize (not setFixedSize): a real ribbon button only sets a
    # minimum, so the layout is still free to stretch it to a row's shared
    # height. setFixedSize would cap maximumSize too, and Qt would then
    # center the widget inside the geometry FlowLayout gives it rather than
    # growing it, masking the behavior under test.
    label.setMinimumSize(40, height)
    return label


def test_default_flow_layout_keeps_each_items_own_height(qapp):
    host = QWidget()
    layout = FlowLayout(host, margin=0, spacing=4)
    short = _labeled(host, "short", 20)
    tall = _labeled(host, "tall", 40)
    layout.addWidget(short)
    layout.addWidget(tall)
    host.resize(200, 100)
    host.show()

    assert short.geometry().height() == 20
    assert tall.geometry().height() == 40


def test_stretch_row_height_matches_items_in_the_same_row(qapp):
    host = QWidget()
    layout = FlowLayout(host, margin=0, spacing=4, stretch_row_height=True)
    short = _labeled(host, "short", 20)
    tall = _labeled(host, "tall", 40)
    layout.addWidget(short)
    layout.addWidget(tall)
    # Wide enough that both items land on the same row.
    host.resize(200, 100)
    host.show()

    assert short.geometry().y() == tall.geometry().y()
    assert short.geometry().height() == tall.geometry().height() == 40


def test_stretch_row_height_does_not_affect_items_on_different_rows(qapp):
    host = QWidget()
    layout = FlowLayout(host, margin=0, spacing=4, stretch_row_height=True)
    first_row = _labeled(host, "a", 40)
    second_row = _labeled(host, "b", 20)
    layout.addWidget(first_row)
    layout.addWidget(second_row)
    # Narrow enough that the second item wraps onto its own row.
    host.resize(50, 100)
    host.show()

    assert second_row.geometry().y() > first_row.geometry().y()
    assert second_row.geometry().height() == 20
