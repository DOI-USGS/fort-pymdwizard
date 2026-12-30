
import os

import pytest
from lxml import etree
from PyQt5.QtCore import Qt, QPoint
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

# ---------------------------------------------------------------------------
# The sidebar (phase 5)
# ---------------------------------------------------------------------------

SECTION_NAMES = [
    "Identification",
    "Data Quality",
    "Spatial",
    "Entity and Attribute",
    "Distribution",
    "Metadata Reference",
]


@pytest.fixture
def root(qtbot):
    widget = MetadataRoot.MetadataRoot()
    qtbot.addWidget(widget)
    widget.resize(1300, 700)
    widget.show()
    return widget


def _current_page(root):
    return root.ui.fgdc_metadata.currentIndex()


def test_sidebar_lists_the_sections_in_page_order(root):
    names = [root.sidebar.item(i).text() for i in range(root.sidebar.count())]
    assert names == SECTION_NAMES
    assert root.ui.fgdc_metadata.count() == len(SECTION_NAMES)


def test_sidebar_starts_on_identification(root):
    assert _current_page(root) == 0
    assert root.sidebar.selected_index() == 0


def test_sidebar_is_at_the_left_edge_and_the_old_buttons_are_gone(root):
    assert root.sidebar_panel.mapTo(root, root.sidebar_panel.rect().topLeft()).x() == 0
    assert root.sidebar_panel.height() == root.height()
    assert not hasattr(root.ui, "frame")
    assert not hasattr(root.ui, "idinfo_button")
    # The pages keep the margin the whole widget had, to the right of it.
    stack_left = root.ui.fgdc_metadata.mapTo(root, root.ui.fgdc_metadata.rect().topLeft()).x()
    assert stack_left == root.sidebar_panel.width() + 3


def test_selecting_an_entry_shows_its_page(qtbot, root):
    rect = root.sidebar.visualItemRect(root.sidebar.item(4))
    qtbot.mouseClick(root.sidebar.viewport(), Qt.LeftButton, pos=rect.center())

    assert _current_page(root) == 4
    assert root.sidebar.selected_index() == 4


@pytest.mark.parametrize("index", range(6))
def test_switch_section_keeps_the_selected_entry_in_step(root, index):
    root.switch_section(index)

    assert _current_page(root) == index
    assert root.sidebar.selected_index() == index


def test_hiding_a_section_hides_its_entry(root):
    root.use_section("spatial", False)
    assert not root.sidebar.is_entry_visible(2)

    root.use_section("spatial", True)
    assert root.sidebar.is_entry_visible(2)


@pytest.mark.parametrize(
    "which, index",
    [("dataqual", 1), ("spatial", 2), ("eainfo", 3), ("distinfo", 4)],
)
def test_each_optional_section_has_its_own_entry(root, which, index):
    root.use_section(which, False)

    hidden = [i for i in range(6) if not root.sidebar.is_entry_visible(i)]
    assert hidden == [index]


def test_hiding_the_section_on_screen_goes_to_identification(root):
    root.switch_section(3)

    root.use_section("eainfo", False)

    assert _current_page(root) == 0
    assert root.sidebar.selected_index() == 0


def test_hiding_another_section_leaves_the_page_alone(root):
    root.switch_section(3)

    root.use_section("distinfo", False)

    assert _current_page(root) == 3


def test_ctrl_number_shortcuts_open_the_sections_in_order(root):
    keys = [shortcut.key().toString() for shortcut in root.section_shortcuts]
    assert keys == ["Ctrl+%d" % n for n in range(1, 7)]
    assert all(
        shortcut.context() == Qt.ApplicationShortcut
        for shortcut in root.section_shortcuts
    )

    root.section_shortcuts[4].activated.emit()
    assert _current_page(root) == 4
    root.section_shortcuts[0].activated.emit()
    assert _current_page(root) == 0


def test_a_hidden_sections_shortcut_does_nothing(root):
    root.use_section("spatial", False)
    root.switch_section(1)

    root.section_shortcuts[2].activated.emit()

    assert _current_page(root) == 1


def test_sidebar_header_names_the_standard_in_use(root):
    assert root.sidebar_panel.standard.text() == "FGDC CSDGM"

    root.set_schema("bdp")
    assert root.sidebar_panel.standard.text() == "FGDC Biological Data Profile"

    root.set_schema("fgdc")
    assert root.sidebar_panel.standard.text() == "FGDC CSDGM"


def _pick_menu_action(mocker, text):
    """Makes the next menu the sidebar shows pick the action with this text."""
    from PyQt5.QtWidgets import QMenu

    def fake_exec(self, *args):
        for action in self.actions():
            if action.text().replace("&", "") == text:
                return action
        return None

    mocker.patch.object(QMenu, "exec_", fake_exec)


SECTION_ATTRIBUTES = [
    "idinfo", "dataqual", "spatial_tab", "eainfo", "metainfo", "distinfo",
]


@pytest.mark.parametrize("index", range(6))
def test_section_widget_is_the_section_on_that_page(root, index):
    assert root.section_widget(index) is getattr(root, SECTION_ATTRIBUTES[index])


@pytest.mark.parametrize("index", range(6))
def test_right_click_clear_content_clears_only_that_section(root, mocker, index):
    """Spatial used to be missing from the section menu, so Clear content on
    it cleared the whole record. Each section must clear only itself."""
    section = root.section_widget(index)
    own = mocker.patch.object(section, "clear_widget")
    whole = mocker.patch.object(root, "clear_widget")
    _pick_menu_action(mocker, "Clear content")

    root.sidebar.context_menu_requested.emit(index, QPoint(0, 0))

    own.assert_called_once()
    whole.assert_not_called()


def test_right_click_copy_copies_only_that_section(root, mocker):
    own = mocker.patch.object(root.spatial_tab, "copy_mime")
    whole = mocker.patch.object(root, "copy_mime")
    _pick_menu_action(mocker, "Copy")

    root.sidebar.context_menu_requested.emit(2, QPoint(0, 0))

    own.assert_called_once()
    whole.assert_not_called()


def test_right_click_paste_pastes_into_the_record(root, mocker):
    paste = mocker.patch.object(root, "paste_mime")
    _pick_menu_action(mocker, "Paste")

    root.sidebar.context_menu_requested.emit(1, QPoint(0, 0))

    paste.assert_called_once()


def test_dismissed_menu_changes_nothing(root, mocker):
    cleared = mocker.patch.object(root.spatial_tab, "clear_widget")
    _pick_menu_action(mocker, "no such action")

    root.sidebar.context_menu_requested.emit(2, QPoint(0, 0))

    cleared.assert_not_called()


def test_right_click_on_the_sidebar_does_not_open_the_whole_record_menu(root, mocker):
    """The sidebar takes the right click, so the record's own menu (copy,
    paste, clear content for the whole record) is not opened."""
    from PyQt5.QtGui import QContextMenuEvent
    from PyQt5.QtWidgets import QApplication, QMenu

    record_menu = mocker.patch.object(MetadataRoot.WizardWidget, "contextMenuEvent")
    # The sidebar's own menu is shown. Its exec_ blocks until the user picks
    # something, so a test must never let it run (see testing-conventions).
    section_menu = mocker.patch.object(QMenu, "exec_", return_value=None)

    position = root.sidebar.visualItemRect(root.sidebar.item(2)).center()
    event = QContextMenuEvent(
        QContextMenuEvent.Mouse, position, root.sidebar.viewport().mapToGlobal(position)
    )
    QApplication.sendEvent(root.sidebar.viewport(), event)

    record_menu.assert_not_called()
    section_menu.assert_called_once()

@pytest.mark.parametrize(
    "xpath, index",
    [
        ("metadata/idinfo/citation/citeinfo/title", 0),
        ("metadata/idinfo/keywords/theme/themekey", 0),
        ("metadata/idinfo/spdom/bounding/westbc", 2),
        ("metadata/idinfo", 0),
        ("metadata/dataqual/logic", 1),
        ("metadata/spdoinfo/ptvctinf", 2),
        ("metadata/spref/horizsys", 2),
        ("metadata/eainfo/detailed/attr", 3),
        ("metadata/distinfo/stdorder", 4),
        ("metadata/metainfo/metd", 5),
        ("metadata/somethingelse/x", None),
        ("metadata", None),
        ("", None),
    ],
)
def test_section_index_for_xpath(xpath, index):
    assert MetadataRoot.section_index_for_xpath(xpath) == index

# ---------------------------------------------------------------------------
# The page header: title, intro line and "* Required" legend
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "attr, title",
    [
        ("idinfo", "Identification"),
        ("dataqual", "Data Quality"),
        ("spatial_tab", "Spatial"),
        ("distinfo", "Distribution"),
        ("metainfo", "Metadata Reference"),
    ],
)
def test_each_page_header_has_a_title_an_intro_and_the_legend(root, attr, title):
    ui = getattr(root, attr).ui

    assert ui.page_title.text() == title
    assert ui.page_title.property("class") == "pagetitle"
    assert ui.label_5.property("class") == "pageintro"
    assert "<" not in ui.label_5.text()          # plain text, no inline colors
    assert ui.label_5.text().startswith("Provide")
    assert (ui.label_4.text(), ui.label_3.text()) == ("*", "Required")
    assert ui.label_4.property("class") == ui.label_3.property("class") == "legend"

def test_every_page_header_is_laid_out_alike(qtbot, root):
    """The title, "*" and "Required" are at the same place on every page, and
    "*" is as wide as its text (on one page it stretched and left a gap)."""
    from PyQt5.QtCore import QPoint

    places = {}
    for index, attr in [(0, "idinfo"), (1, "dataqual"), (2, "spatial_tab"),
                        (4, "distinfo"), (5, "metainfo")]:
        root.switch_section(index)
        qtbot.wait(400)     # a page is laid out when it is shown
        page = getattr(root, attr)
        assert page.ui.page_title.isVisible(), attr
        container = page.parentWidget()
        ui = page.ui

        def at(widget):
            point = widget.mapTo(container, QPoint(0, 0))
            return point.x(), point.y()

        star_right = at(ui.label_4)[0] + ui.label_4.width()
        places[attr] = (
            at(ui.page_title),
            at(ui.label_5)[1] - at(ui.page_title)[1] - ui.page_title.height(),
            at(ui.label_4)[1],
            at(ui.label_3)[0] - star_right,
            ui.label_4.width() <= ui.label_4.sizeHint().width(),
        )

    assert len(set(places.values())) == 1, places
