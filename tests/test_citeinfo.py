"""Tests for the Citeinfo (citation) widget.

Covers the from_xml -> widget round trip (populating the widget from an FGDC
citeinfo element) and the to_xml serialization.
"""

from lxml import etree
from PyQt5.QtWidgets import QLineEdit

from pymdwizard.gui import citeinfo

POLARBEARS_FIXTURE = "tests/data/USGS_ASC_PolarBears_FGDC.xml"


def test_citation_from_xml(qtbot):
    """from_xml populates the citation fields from a real FGDC citeinfo node.

    Replaces a previously commented-out test that referenced the old
    Citation.Citation class; the current widget is citeinfo.Citeinfo.
    """
    widget = citeinfo.Citeinfo()
    qtbot.addWidget(widget)

    record = etree.parse(POLARBEARS_FIXTURE)
    citeinfo_node = record.xpath("idinfo/citation/citeinfo")[0]

    widget.from_xml(citeinfo_node)

    # Title, publication date, and geoform come through from the record.
    assert widget.ui.fgdc_title.toPlainText().startswith(
        "Catalogue of Polar Bear"
    )
    assert widget.ui.pubdate_widget.ui.fgdc_caldate.text() == "20101231"
    assert widget.ui.fgdc_geoform.currentText() == "Tabular Digital Data"


def test_citation_to_xml(qtbot):
    widget = citeinfo.Citeinfo()
    qtbot.addWidget(widget)

    widget.ui.fgdc_title.setPlainText("test title")
    widget.ui.pubdate_widget.set_date("1234")
    widget.ui.fgdc_geoform.setCurrentText("book")

    widget.ui.radio_seriesyes.setChecked(True)
    series = widget.findChild(QLineEdit, "fgdc_sername")
    series2 = widget.findChild(QLineEdit, "fgdc_issue")
    series.setText("Name 25")
    series2.setText("Issue 45")

    cit = widget.to_xml()

    assert (
        etree.tostring(cit, pretty_print=True).decode()
        == """<citeinfo>
  <origin/>
  <pubdate>1234</pubdate>
  <title>test title</title>
  <geoform>book</geoform>
  <serinfo>
    <sername>Name 25</sername>
    <issue>Issue 45</issue>
  </serinfo>
</citeinfo>
"""
    )

# ---------------------------------------------------------------------------
# The redesigned form: info icons, the two questions, the DOI row, stacking
# ---------------------------------------------------------------------------

DATA_RELEASE = """<citeinfo>
  <origin>Emily J. Sturdivant</origin>
  <origin>Erika E. Lentz</origin>
  <pubdate>2017</pubdate>
  <title>High-resolution orthomosaic image of Black Beach</title>
  <edition>1.0</edition>
  <geoform>raster digital data</geoform>
  <serinfo>
    <sername>data release</sername>
    <issue>DOI:10.5066/F7KW5F04</issue>
  </serinfo>
  <pubinfo>
    <pubplace>Woods Hole, MA</pubplace>
    <publish>U.S. Geological Survey</publish>
  </pubinfo>
  <othercit>The first link is the landing page.</othercit>
  <onlink>https://doi.org/10.5066/F7KW5F04</onlink>
  <onlink>https://www.sciencebase.gov/catalog/item/59b00efbe4b020cdf7d4db60</onlink>
  <lworkcit>
    <citeinfo>
      <origin>Emily J. Sturdivant</origin>
      <pubdate>2017</pubdate>
      <title>Topographic, imagery, and raw data</title>
      <geoform>publication</geoform>
      <pubinfo>
        <pubplace>Reston, VA</pubplace>
        <publish>U.S. Geological Survey</publish>
      </pubinfo>
      <onlink>https://doi.org/10.5066/F7KW5F04</onlink>
    </citeinfo>
  </lworkcit>
</citeinfo>
"""


def test_a_data_release_record_round_trips(qtbot):
    widget = citeinfo.Citeinfo()
    qtbot.addWidget(widget)
    widget.from_xml(etree.fromstring(DATA_RELEASE))
    assert widget.ui.fgdc_title.toPlainText().startswith("High-resolution")
    assert widget.ui.pubdate_widget.get_date() == "2017"
    assert [w.text() for w in widget.fgdc_origin.get_widgets()] == [
        "Emily J. Sturdivant", "Erika E. Lentz"]
    assert len(widget.onlink_list.get_widgets()) == 2
    assert widget.ui.radio_seriesyes.isChecked()
    assert widget.ui.fgdc_publish.text() == "U.S. Geological Survey"
    assert widget.ui.fgdc_pubplace.text() == "Woods Hole, MA"
    assert widget.ui.radio_lworkyes.isChecked()
    assert widget.lworkcit_widget.ui.fgdc_pubplace.text() == "Reston, VA"

    again = widget.to_xml()
    assert again.xpath("origin/text()") == ["Emily J. Sturdivant",
                                            "Erika E. Lentz"]
    assert again.xpath("pubinfo/publish/text()") == ["U.S. Geological Survey"]
    assert again.xpath("pubinfo/pubplace/text()") == ["Woods Hole, MA"]
    assert again.xpath("lworkcit/citeinfo/pubinfo/pubplace/text()") == [
        "Reston, VA"]
    assert [c.tag for c in again] == [
        "origin", "origin", "pubdate", "title", "edition", "geoform",
        "serinfo", "pubinfo", "othercit", "onlink", "onlink", "lworkcit"]


def test_the_publication_question_starts_on_yes(qtbot):
    widget = citeinfo.Citeinfo()
    qtbot.addWidget(widget)
    widget.show()
    assert widget.ui.radio_pubinfoyes.isChecked()
    assert not widget.ui.pub_ext.isHidden()
    # A blank "Yes" writes no publication information.
    assert widget.to_xml().find("pubinfo") is None


def test_clearing_the_form_goes_back_to_yes_and_no_series(qtbot):
    widget = citeinfo.Citeinfo()
    qtbot.addWidget(widget)
    widget.from_xml(etree.fromstring(DATA_RELEASE))
    widget.ui.radio_pubinfono.setChecked(True)
    widget.clear_widget()
    assert widget.ui.radio_pubinfoyes.isChecked()
    assert widget.ui.radio_seriesno.isChecked()


def test_the_publisher_is_above_the_publication_place(qtbot):
    widget = citeinfo.Citeinfo()
    qtbot.addWidget(widget)
    layout = widget.ui.pub_ext.layout()
    assert (layout.indexOf(widget.ui.pub_publish_box)
            < layout.indexOf(widget.ui.pub_place_box))


def test_the_doi_button_is_hidden_on_the_dataset_citation_only(qtbot):
    widget = citeinfo.Citeinfo(doi_import=False)
    qtbot.addWidget(widget)
    widget.show()
    assert widget.ui.doi_row.isHidden()
    # The larger work inside it, and a form made as usual, have the button.
    assert not widget.lworkcit_widget.ui.doi_row.isHidden()
    other = citeinfo.Citeinfo(include_lwork=False)
    qtbot.addWidget(other)
    other.show()
    assert not other.ui.doi_row.isHidden()


def test_the_help_that_explains_a_field_is_in_an_icon(qtbot):
    widget = citeinfo.Citeinfo()
    qtbot.addWidget(widget)
    widget.show()
    assert set(widget.help_icons) == {
        "title", "pubdate", "origin", "onlink", "geoform", "series", "lwork"}
    assert widget.help_icons["title"].help_text.startswith(
        "A good title includes")
    assert widget.help_icons["geoform"].help_text.startswith(
        "Type directly in box below")
    for note in (widget.ui.label_34, widget.ui.label_38, widget.ui.label_36,
                 widget.ui.label_44, widget.ui.label_66):
        assert note.isHidden()


def test_the_hints_that_say_how_to_fill_a_field_stay_printed(qtbot):
    widget = citeinfo.Citeinfo()
    qtbot.addWidget(widget)
    widget.show()
    assert not widget.ui.lbl_pubdate_hint.isHidden()
    assert widget.ui.lbl_pubdate_hint.text() == "(YYYYMMDD)"
    assert not widget.ui.label_50.isHidden()
    assert widget.ui.label_50.text() == (
        "Enter Publisher and Publication Place here")


def test_a_form_inside_another_form_has_no_title_or_frame(qtbot):
    card = citeinfo.Citeinfo()
    inside = citeinfo.Citeinfo(nested=True)
    qtbot.addWidget(card)
    qtbot.addWidget(inside)
    assert card.ui.fgdc_citeinfo.title() == "Citation"
    assert card.ui.fgdc_citeinfo.property("plain") is None
    assert inside.ui.fgdc_citeinfo.title() == ""
    assert inside.ui.fgdc_citeinfo.property("plain") == "true"
    assert card.lworkcit_widget.ui.fgdc_citeinfo.property("plain") == "true"


def test_the_columns_stack_when_the_form_is_narrow(qtbot):
    widget = citeinfo.Citeinfo()
    qtbot.addWidget(widget)
    widget.resize(1000, 900)
    widget.show()
    qtbot.wait(50)
    grid = widget.ui.grid_questions
    place = grid.getItemPosition(grid.indexOf(widget.ui.fgdc_pubinfo))
    assert place[:2] == (0, 1)
    widget.resize(600, 900)
    qtbot.waitUntil(lambda: widget._stacked, timeout=2000)
    place = grid.getItemPosition(grid.indexOf(widget.ui.fgdc_pubinfo))
    assert place[:2] == (1, 0)
    title_grid = widget.ui.grid_title
    place = title_grid.getItemPosition(title_grid.indexOf(widget.ui.help_pubdate))
    assert place[:2] == (1, 0)
    widget.resize(1000, 900)
    qtbot.waitUntil(lambda: not widget._stacked, timeout=2000)
    place = grid.getItemPosition(grid.indexOf(widget.ui.fgdc_pubinfo))
    assert place[:2] == (0, 1)


def test_the_cross_reference_form_is_labelled_for_a_publication(qtbot):
    from pymdwizard.gui import crossref
    widget = crossref.Crossref()
    qtbot.addWidget(widget)
    assert widget.nested
    assert widget.ui.lbl_dataset_title.text() == "Crossref Title"
    assert widget.ui.label_53.text() == "Format"
    assert widget.ui.label_49.text() == (
        "Can you provide more publication information?")
    assert widget.ui.label_43.text() == "Is this publication part of a series?"
    assert widget.help_icons["title"].isHidden()
    assert widget.ui.fgdc_lworkcit.isHidden()
