"""Unittests for gui.IDInfo (the Identification page)"""
import pytest
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QGroupBox, QLabel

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

# ---------------------------------------------------------------------------
# The text box cards
# ---------------------------------------------------------------------------

TEXT_SECTIONS = ("descript", "purpose", "supplinf", "accconst", "useconst",
                 "datacredit", "native")


def test_the_text_cards_are_spaced_like_the_report_cards(idinfo):
    for name in TEXT_SECTIONS:
        box = cards.top_level_group_boxes(getattr(idinfo, name))[0]
        assert box.property("tidy") == "true", name
        # The help line comes first, right under the title.
        assert box.layout().contentsMargins().top() == 0, name


def test_the_required_text_cards_have_a_marker_after_the_help_line(idinfo):
    abstract = idinfo.descript.abstract.ui.label
    purpose = idinfo.purpose.ui.label_2
    for label in (abstract, purpose):
        assert label.textFormat() == Qt.RichText
        assert label.text().rstrip().endswith("*</font></b>")
    assert "Provide a description of the dataset." in abstract.text()
    # An optional card has none.
    assert "*" not in idinfo.supplinf.ui.label.text()


def test_mark_required_escapes_the_help_text(qtbot):
    label = QLabel("Is a < b & c > d?")
    qtbot.addWidget(label)
    cards.mark_required(label)
    assert "&lt; b &amp; c &gt; d?" in label.text()
    assert label.text().endswith("*</font></b>")


def test_the_text_cards_have_no_fixed_height(idinfo):
    for name in TEXT_SECTIONS:
        box = cards.top_level_group_boxes(getattr(idinfo, name))[0]
        assert box.minimumHeight() == 0, name

# ---------------------------------------------------------------------------
# The point of contact card
# ---------------------------------------------------------------------------

def test_the_contact_question_is_a_yes_no_toggle(idinfo):
    ui = idinfo.ptcontac.ui
    assert ui.rbtn_yes.property("segment") == "first"
    assert ui.rbtn_no.property("segment") == "last"
    assert ui.label.property("class") == "bold"
    assert ui.label_2.property("class") == "muted"
    layout = ui.main_layout
    # The question, then its help line, then the toggle, then the form.
    assert layout.indexOf(ui.label) < layout.indexOf(ui.label_2)
    assert layout.indexOf(ui.label_2) < layout.indexOf(idinfo.ptcontac.cntinfo)


def test_no_hides_the_contact_form_and_writes_no_contact(idinfo, qtbot):
    contact = idinfo.ptcontac
    contact.ui.rbtn_no.click()
    assert contact.cntinfo.isHidden()
    assert contact.to_xml() is None
    contact.ui.rbtn_yes.click()
    assert not contact.cntinfo.isHidden()
    assert contact.to_xml().tag == "ptcontac"
