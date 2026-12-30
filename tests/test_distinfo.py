"""Unittests for gui.distinfo (the Distribution page)"""
import pytest
from PyQt5.QtCore import QPoint

from pymdwizard.gui import MetadataRoot
from pymdwizard.gui.card_columns import CardColumns
from pymdwizard.gui.jump_bar import JumpBar
from pymdwizard.gui.styles import cards

CARD_LABELS = ["Distributor", "How others get the data", "Liability and fees"]


@pytest.fixture
def page(qtbot):
    root = MetadataRoot.MetadataRoot()
    qtbot.addWidget(root)
    root.resize(1300, 700)
    root.show()
    root.switch_section(4)     # a page is laid out when it is shown
    qtbot.wait(400)
    return root.distinfo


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

# ---------------------------------------------------------------------------
# The redesigned page
# ---------------------------------------------------------------------------

def test_the_sharing_card_is_above_the_columns_and_not_one_of_them(page):
    shared = page.ui.group_shared

    assert cards.is_card(shared)
    assert shared not in page.card_columns.cards
    assert not page.card_columns.isAncestorOf(shared)
    assert shared.isAncestorOf(page.ui.radio_distyes)
    assert shared.isAncestorOf(page.ui.radio_distno)


def test_the_distributor_is_on_the_left_and_the_rest_on_the_right(page):
    page.card_columns.set_columns(2)

    assert page.card_columns.cards_in_column(0) == [page.ui.fgdc_distrib]
    assert page.card_columns.cards_in_column(1) == [page.ui.groupBox_3, page.ui.group_terms]


def test_liability_and_fees_are_in_one_card(page):
    terms = page.ui.group_terms

    assert terms.title() == "Liability and fees"
    assert terms.isAncestorOf(page.ui.fgdc_distliab)
    assert terms.isAncestorOf(page.ui.fgdc_fees)
    assert not hasattr(page.ui, "group_datafees")


def test_each_way_to_get_the_data_is_a_radio_with_its_fields_indented(page):
    access = page.ui.groupBox_3

    for name in ("radio_online", "radio_dist", "radio_otherdist"):
        assert access.isAncestorOf(getattr(page.ui, name))
    assert page.ui.online_indent.isAncestorOf(page.networkr_list)
    assert page.ui.online_indent.isAncestorOf(page.fgdc_formname)
    assert page.ui.other_indent.isAncestorOf(page.ui.fgdc_custom)


def test_sciencebase_is_a_link_style_action_in_the_distributor_card(page):
    button = page.ui.button_use_sb

    assert page.ui.fgdc_distrib.isAncestorOf(button)
    assert button.property("class") == "link"
    assert button.toolTip()


def test_choosing_to_share_shows_the_cards_and_their_jump_bar_entries(qtbot, page):
    assert page.ui.widget_distinfo.isHidden()

    page.ui.radio_distyes.setChecked(True)

    assert not page.ui.widget_distinfo.isHidden()
    assert all(not button.isHidden() for button in page.jump_bar.buttons)

    page.ui.radio_distno.setChecked(True)

    assert page.ui.widget_distinfo.isHidden()
    assert all(button.isHidden() for button in page.jump_bar.buttons)


def test_the_page_still_round_trips_through_xml(page):
    from lxml import etree

    record = etree.parse("tests/data/USGS_ASC_PolarBears_FGDC.xml")
    xml = record.xpath("distinfo")
    if not xml:
        pytest.skip("the record has no distribution information")
    page.from_xml(xml[0])

    node = page.to_xml()

    assert node.xpath("distrib/cntinfo") or node.xpath("distrib")

def test_the_box_for_another_method_opens_only_when_that_choice_is_selected(page):
    page.ui.radio_distyes.setChecked(True)

    assert page.ui.other_indent.isHidden()

    page.ui.radio_otherdist.setChecked(True)

    assert not page.ui.other_indent.isHidden()
    assert page.ui.fgdc_custom.isEnabled()

    page.ui.radio_online.setChecked(True)

    assert page.ui.other_indent.isHidden()


def test_text_typed_in_the_other_method_box_survives_closing_it(page):
    page.ui.radio_distyes.setChecked(True)
    page.ui.radio_otherdist.setChecked(True)
    page.ui.fgdc_custom.setPlainText("By courier.")

    page.ui.radio_online.setChecked(True)
    page.ui.radio_otherdist.setChecked(True)

    assert page.ui.fgdc_custom.toPlainText() == "By courier."

def test_the_ways_to_get_the_data_are_option_rows(qtbot, page):
    from PyQt5.QtCore import QPoint, Qt
    from pymdwizard.gui.option_rows import OptionRow

    page.ui.radio_distyes.setChecked(True)
    qtbot.wait(100)
    rows = page.access_rows

    assert [row.radio for row in rows] == [
        page.ui.radio_online, page.ui.radio_dist, page.ui.radio_otherdist]
    assert all(isinstance(row, OptionRow) for row in rows)

    qtbot.mouseClick(rows[2], Qt.LeftButton, pos=QPoint(rows[2].width() - 5, 5))

    assert page.ui.radio_otherdist.isChecked()
    assert not page.ui.other_indent.isHidden()
