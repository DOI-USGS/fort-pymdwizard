import pytest

from pymdwizard.gui import spatial_tab


def test_import(qtbot):
    widget = spatial_tab.SpatialTab()
    qtbot.addWidget(widget)

    fname = "tests/data/projections/wgs84.shp"
    widget.populate_from_fname(fname)

    assert widget.spdom.ui.fgdc_northbc.text() == "39.3367"

# ---------------------------------------------------------------------------
# The page as cards with a jump bar
# ---------------------------------------------------------------------------

SPATIAL_CARD_LABELS = ["Spatial Domain", "Spatial Reference", "Data Organization"]


@pytest.fixture
def spatial_page(qtbot):
    from pymdwizard.gui import MetadataRoot

    root = MetadataRoot.MetadataRoot()
    qtbot.addWidget(root)
    root.resize(1300, 700)
    root.show()
    root.switch_section(2)     # a page is laid out when it is shown
    qtbot.wait(400)
    return root.spatial_tab


def test_the_spatial_cards_are_the_sections_in_page_order(spatial_page):
    from pymdwizard.gui.card_columns import CardColumns

    page = spatial_page
    assert [label for label, _card in page.card_entries] == SPATIAL_CARD_LABELS
    assert isinstance(page.card_columns, CardColumns)
    assert page.card_columns.cards == [card for _label, card in page.card_entries]
    assert page.findChildren(CardColumns) == [page.card_columns]


def test_every_spatial_section_has_a_group_box_shown_as_a_card(spatial_page):
    from pymdwizard.gui.styles import cards

    for label, section in spatial_page.card_entries:
        boxes = cards.top_level_group_boxes(section)
        assert boxes, label
        assert all(cards.is_card(box) for box in boxes), label


def test_the_spatial_jump_bar_has_a_button_for_each_card(spatial_page):
    from pymdwizard.gui.jump_bar import JumpBar

    bar = spatial_page.jump_bar
    assert isinstance(bar, JumpBar)
    assert [button.text() for button in bar.buttons] == SPATIAL_CARD_LABELS
    assert not spatial_page.scroll_area.isAncestorOf(bar)
