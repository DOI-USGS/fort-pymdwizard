"""Unittests for gui.IDInfo (the Identification page)"""
import pytest
from PyQt5.QtWidgets import QGroupBox

from pymdwizard.gui import MetadataRoot
from pymdwizard.gui.card_columns import CardColumns
from pymdwizard.gui.jump_bar import JumpBar
from pymdwizard.gui.styles import cards

CARD_LABELS = [
    "Citation",
    "Abstract",
    "Purpose",
    "Supplemental Information",
    "Keywords",
    "Status",
    "Time Period",
    "Access Constraints",
    "Use Constraints",
    "Point of Contact",
    "Taxonomy",
    "Data Credit",
    "Native Environment",
    "Cross Reference",
]


@pytest.fixture
def idinfo(qtbot):
    root = MetadataRoot.MetadataRoot()
    qtbot.addWidget(root)
    root.resize(1300, 700)
    root.show()
    return root.idinfo


# ---------------------------------------------------------------------------
# The cards
# ---------------------------------------------------------------------------

def test_the_cards_are_the_sections_in_page_order(idinfo):
    assert [label for label, _section in idinfo.card_entries] == CARD_LABELS
    assert idinfo.card_columns.cards == [
        section for _label, section in idinfo.card_entries
    ]


def test_every_section_has_one_group_box_shown_as_a_card(idinfo):
    for label, section in idinfo.card_entries:
        boxes = cards.top_level_group_boxes(section)
        assert len(boxes) == 1, label
        assert cards.is_card(boxes[0]), label


def test_group_boxes_inside_a_card_are_not_cards(idinfo):
    for _label, section in idinfo.card_entries:
        outer = cards.top_level_group_boxes(section)[0]
        for box in outer.findChildren(QGroupBox):
            assert not cards.is_card(box)


def test_the_cards_are_in_one_card_container(idinfo):
    columns = idinfo.card_columns
    assert isinstance(columns, CardColumns)
    shown = (columns.top_cards + columns.cards_in_column(0)
             + columns.cards_in_column(1) + columns.bottom_cards)
    assert sorted(card.objectName() for card in shown) == sorted(
        section.objectName() for _label, section in idinfo.card_entries
    )


def test_the_citation_is_a_full_width_card_above_the_columns(idinfo):
    columns = idinfo.card_columns
    assert columns.top_cards == [idinfo.citation]
    assert columns.top.isAncestorOf(idinfo.citation)
    assert idinfo.citation not in (
        columns.cards_in_column(0) + columns.cards_in_column(1))


def test_no_section_has_a_fixed_width(idinfo):
    """The Status section was locked at 310 px, so its card did not fill the
    column."""
    for label, section in idinfo.card_entries:
        assert section.maximumWidth() > 10000, label


def test_the_old_fixed_containers_are_gone(idinfo):
    for name in ("fgdc_citation", "two_column", "two_column_left",
                 "two_column_right", "help_crossref"):
        assert not hasattr(idinfo.ui, name), name


# ---------------------------------------------------------------------------
# The jump bar
# ---------------------------------------------------------------------------

def test_the_jump_bar_has_a_button_for_each_card(idinfo):
    bar = idinfo.jump_bar
    assert isinstance(bar, JumpBar)
    assert [button.text() for button in bar.buttons] == CARD_LABELS
    assert [card for _label, card in bar.entries] == idinfo.card_columns.cards


def test_the_jump_bar_is_above_the_scroll_area_so_it_does_not_scroll_away(idinfo):
    scroll = idinfo.ui.idinfo_scroll_area
    assert idinfo.jump_bar.parentWidget() is idinfo
    assert scroll.isAncestorOf(idinfo.card_columns)
    assert not scroll.isAncestorOf(idinfo.jump_bar)
    assert idinfo.jump_bar.geometry().bottom() < scroll.geometry().top()


def test_the_jump_bar_scrolls_to_a_card(qtbot, idinfo):
    scroll = idinfo.ui.idinfo_scroll_area
    scroll.verticalScrollBar().setValue(0)

    idinfo.jump_bar.buttons[-1].click()

    qtbot.waitUntil(lambda: scroll.verticalScrollBar().value() > 0, timeout=2000)
    assert idinfo.jump_bar.current_index() == len(CARD_LABELS) - 1


# ---------------------------------------------------------------------------
# The page
# ---------------------------------------------------------------------------

def test_the_jump_bar_is_only_as_tall_as_its_rows(qtbot, idinfo):
    """The bar must keep its own height and leave the rest to the scroll area
    (it took 395 px for two rows of buttons)."""
    bar = idinfo.jump_bar
    qtbot.waitUntil(
        lambda: bar.height() == bar.heightForWidth(bar.width()), timeout=2000
    )
