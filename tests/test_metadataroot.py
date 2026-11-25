
import os

import pytest
from lxml import etree
from PyQt5.QtWidgets import QPlainTextEdit

from pymdwizard.gui import MetadataRoot


def test_datacredit_from_xml(qtbot):
    widget = MetadataRoot.MetadataRoot()
    qtbot.addWidget(widget)

    test_record_fname = "tests/data/GenericFGDCTemplate_FGDCtemp.xml"
    test_record = etree.parse(test_record_fname)

    widget.from_xml(test_record)
    assert (
        widget.findChild(QPlainTextEdit, "fgdc_logic").toPlainText()
        == "No formal logical accuracy tests were conducted. testing"
    )


def test_datacredit_to_xml(qtbot):
    widget = MetadataRoot.MetadataRoot()
    qtbot.addWidget(widget)

    widget.findChild(QPlainTextEdit, "fgdc_logic").setPlainText("this is a test")

    dc = widget.to_xml()

    assert dc.xpath("dataqual/logic")[0].text == "this is a test"


# ---------------------------------------------------------------------------
# XML invariance: the UI redesign must not change the XML a record produces.
# ---------------------------------------------------------------------------

SNAPSHOT_RECORDS = [
    "GenericFGDCTemplate_FGDCtemp.xml",
    "Onshore_Industrial_Wind_Turbine_Locations_for_the_United_States_through_July2013.xml",
    "USGS_ASC_PolarBears_FGDC.xml",
]


@pytest.mark.parametrize("record_name", SNAPSHOT_RECORDS)
def test_to_xml_matches_snapshot(qtbot, record_name):
    """
    Loading a record and writing it back must give the stored snapshot.

    To accept an intended change, set UPDATE_XML_SNAPSHOTS=1 and run this
    test once, then review the snapshot diff before committing it.
    """
    widget = MetadataRoot.MetadataRoot()
    qtbot.addWidget(widget)
    widget.from_xml(etree.parse("tests/data/" + record_name))

    actual = etree.tostring(
        widget.to_xml(), pretty_print=True, encoding="utf-8"
    ).decode("utf-8")
    snapshot_fname = "tests/data/to_xml_snapshots/" + record_name

    if os.environ.get("UPDATE_XML_SNAPSHOTS") == "1":
        with open(snapshot_fname, "w", encoding="utf-8", newline="\n") as f:
            f.write(actual)

    with open(snapshot_fname, encoding="utf-8", newline="") as f:
        expected = f.read()

    # Compare without regard to line-ending conversion done by git.
    assert actual.replace("\r\n", "\n") == expected.replace("\r\n", "\n")
