"""Unittests for gui.DataQuality (the Data Quality page)"""
import pytest
from PyQt5.QtCore import QPoint

from pymdwizard.gui import MetadataRoot
from pymdwizard.gui.card_columns import CardColumns
from pymdwizard.gui.jump_bar import JumpBar
from pymdwizard.gui.styles import cards

CARD_LABELS = ["Attribute Accuracy", "Logical Accuracy", "Completeness", "Positional Accuracy", "Lineage", "Source Inputs"]


@pytest.fixture
def page(qtbot):
    root = MetadataRoot.MetadataRoot()
    qtbot.addWidget(root)
    root.resize(1300, 700)
    root.show()
    root.switch_section(1)     # a page is laid out when it is shown
    qtbot.wait(400)
    return root.dataqual


def test_the_cards_are_the_sections_in_page_order(page):
    assert [label for label, _card in page.card_entries] == CARD_LABELS
    assert isinstance(page.card_columns, CardColumns)
    assert page.card_columns.cards == [card for _label, card in page.card_entries]


def test_every_section_has_a_group_box_shown_as_a_card(page):
    for label, section in page.card_entries:
        boxes = cards.top_level_group_boxes(section)
        assert boxes, label
        assert all(cards.is_card(box) for box in boxes), label


def test_the_cards_are_in_the_card_container(page):
    columns = page.card_columns
    assert columns.cards_in_column(0) + columns.cards_in_column(1) == columns.cards
    for _label, card in page.card_entries:
        assert columns.isAncestorOf(card)


def test_the_old_two_column_block_is_gone(page):
    assert page.findChildren(CardColumns) == [page.card_columns]


def test_the_jump_bar_has_a_button_for_each_card(page):
    assert isinstance(page.jump_bar, JumpBar)
    assert [button.text() for button in page.jump_bar.buttons] == CARD_LABELS


def test_the_jump_bar_is_above_the_scroll_area(page):
    scroll = page.scroll_area
    bar = page.jump_bar
    assert not scroll.isAncestorOf(bar)
    assert (
        bar.mapTo(page, QPoint(0, bar.height())).y()
        <= scroll.mapTo(page, QPoint(0, 0)).y()
    )