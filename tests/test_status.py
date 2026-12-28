
from lxml import etree
from PyQt5.QtWidgets import QComboBox

from pymdwizard.gui import Status


def test_status_from_xml(qtbot):
    widget = Status.Status()
    qtbot.addWidget(widget)

    test_record_fname = "tests/data/Onshore_Industrial_Wind_Turbine_Locations_for_the_United_States_through_July2013.xml"
    test_record = etree.parse(test_record_fname)
    status = test_record.xpath("idinfo/status")[0]

    widget.from_xml(status)
    assert widget.findChild(QComboBox, "fgdc_progress").currentText() == "Complete"
    assert widget.findChild(QComboBox, "fgdc_update").currentText() == "none planned"


def test_status_to_xml(qtbot):
    widget = Status.Status()
    qtbot.addWidget(widget)

    widget.findChild(QComboBox, "fgdc_progress").currentText()
    widget.findChild(QComboBox, "fgdc_update").currentText()

    stat = widget.to_xml()

    assert (
        etree.tostring(stat, pretty_print=True).decode()
        == """<status>
  <progress>Complete</progress>
  <update>None planned</update>
</status>
"""
    )


def test_progress_offers_exactly_the_fgdc_values(qtbot):
    # The text of each item is written to <progress>, so it must be spelled
    # as the FGDC standard has it ("In work", not "In Work").
    widget = Status.Status()
    qtbot.addWidget(widget)
    box = widget.findChild(QComboBox, "fgdc_progress")
    items = [box.itemText(i) for i in range(box.count())]
    assert [i for i in items if i] == ["Complete", "In work", "Planned"]


def test_status_in_work_round_trip(qtbot):
    widget = Status.Status()
    qtbot.addWidget(widget)
    status = etree.fromstring(
        "<status><progress>In work</progress><update>Annually</update></status>"
    )
    widget.from_xml(status)
    assert widget.findChild(QComboBox, "fgdc_progress").currentText() == "In work"
    assert widget.to_xml().findtext("progress") == "In work"