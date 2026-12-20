"""RibbonGroup: single-row primary buttons and paired secondary columns.

Requires QT_QPA_PLATFORM=offscreen (see docs/archive/design-documents/Instructions/
testing_and_qa.md) since it instantiates real Qt widgets.
"""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtWidgets import QApplication

from modules.gis.map_window.ribbon.ribbon_group import (
    PAIR_GAP,
    PRIMARY_HEIGHT,
    SECONDARY_HEIGHT,
    RibbonGroup,
)


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication([])
    yield app


def test_primary_button_is_full_row_height(qapp):
    group = RibbonGroup("Navigation")
    button = group.add_button("Pan")
    # PRIMARY_HEIGHT is a floor (setMinimumSize), never a forced ceiling —
    # Qt's own sizeHint (icon + font metrics) decides the real height, so a
    # label is never clipped.
    assert button.minimumSize().height() == PRIMARY_HEIGHT
    assert button.maximumHeight() > PRIMARY_HEIGHT


def test_button_pair_column_matches_primary_height(qapp):
    group = RibbonGroup("Navigation")
    top, bottom = group.add_button_pair(
        dict(text="Zoom In"),
        dict(text="Zoom Out"),
    )
    # Each half is shorter than a primary button, but the column the pair
    # lives in is close to the same footprint a primary button would take.
    assert top.minimumSize().height() < PRIMARY_HEIGHT
    assert bottom.minimumSize().height() < PRIMARY_HEIGHT
    column = top.parentWidget()
    assert column is bottom.parentWidget()
    assert column.sizeHint().height() >= 2 * SECONDARY_HEIGHT + PAIR_GAP


def test_button_pair_preserves_checkable_and_click(qapp):
    group = RibbonGroup("Navigation")
    calls: list[str] = []
    top, bottom = group.add_button_pair(
        dict(text="Zoom In", checkable=True, on_click=lambda: calls.append("in")),
        dict(text="Zoom Out", checkable=True, on_click=lambda: calls.append("out")),
    )
    assert top.isCheckable()
    assert bottom.isCheckable()
    top.click()
    bottom.click()
    assert calls == ["in", "out"]


def test_group_never_grows_taller_with_more_slots(qapp):
    group = RibbonGroup("Quick Add")
    group.add_button("Marker")
    one_slot_height = group.expanded_target_size().height()
    group.add_button("Hazard")
    group.add_button("Clue")
    group.add_button("Task Area")
    # Cache is populated lazily and once; force recomputation to compare.
    group._expanded_size = None  # noqa: SLF001 - test-only introspection
    four_slot_height = group.expanded_target_size().height()
    assert one_slot_height == four_slot_height
