"""Unittests for gui.metainfo (the Metadata Reference page)"""
import pytest
from PyQt5.QtCore import QPoint

from pymdwizard.gui import MetadataRoot
from pymdwizard.gui.card_columns import CardColumns
from pymdwizard.gui.jump_bar import JumpBar
from pymdwizard.gui.styles import cards

# The standard's name and version are one card.
CARD_LABELS = [
    "Metadata Contact",
    "Metadata Standard",
    "Metadata Date",
]


@pytest.fixture
def metainfo(qtbot):
    root = MetadataRoot.MetadataRoot()
    qtbot.addWidget(root)
    root.resize(1300, 700)
    root.show()
    root.switch_section(5)     # a page is laid out when it is shown
    qtbot.wait(400)
    return root.metainfo


def test_the_cards_are_the_group_boxes_in_page_order(metainfo):
    assert [label for label, _card in metainfo.card_entries] == CARD_LABELS
    assert isinstance(metainfo.card_columns, CardColumns)
    assert metainfo.card_columns.cards == [card for _label, card in metainfo.card_entries]


def test_every_card_is_shown_as_a_card(metainfo):
    for label, card in metainfo.card_entries:
        assert cards.is_card(card), label


def test_the_cards_were_moved_into_the_card_container(metainfo):
    columns = metainfo.card_columns
    assert columns.cards_in_column(0) + columns.cards_in_column(1) == columns.cards
    for _label, card in metainfo.card_entries:
        assert columns.isAncestorOf(card)


def test_the_old_two_column_block_is_gone(metainfo):
    """The widget is deleted later, so look for it in the page."""
    names = [w.objectName() for w in metainfo.findChildren(type(metainfo.card_columns))]
    assert names == ["card_columns"]


def test_the_jump_bar_has_a_button_for_each_card(metainfo):
    assert isinstance(metainfo.jump_bar, JumpBar)
    assert [button.text() for button in metainfo.jump_bar.buttons] == CARD_LABELS


def test_the_jump_bar_is_above_the_scroll_area(metainfo):
    scroll = metainfo.ui.idinfo_scroll_area
    bar = metainfo.jump_bar
    assert not scroll.isAncestorOf(bar)
    assert (
        bar.mapTo(metainfo, QPoint(0, bar.height())).y()
        <= scroll.mapTo(metainfo, QPoint(0, 0)).y()
    )