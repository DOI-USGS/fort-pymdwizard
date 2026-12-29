"""Unittests for gui.sidebar"""
import pytest
from PyQt5.QtCore import QPoint, QRectF, Qt
from PyQt5.QtGui import QContextMenuEvent
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QApplication, QWidget

from pymdwizard.gui import sidebar
from pymdwizard.gui.styles.tokens import TOKENS

NAMES = [
    "Identification",
    "Data Quality",
    "Spatial",
    "Entity and Attribute",
    "Distribution",
    "Metadata Reference",
]


@pytest.fixture
def bar(qtbot):
    widget = sidebar.Sidebar()
    qtbot.addWidget(widget)
    widget.resize(sidebar.SIDEBAR_WIDTH, 400)
    widget.show()
    return widget


def _center(bar, index):
    return bar.visualItemRect(bar.item(index)).center()


def _click(qtbot, bar, index):
    qtbot.mouseClick(bar.viewport(), Qt.LeftButton, pos=_center(bar, index))


# ---------------------------------------------------------------------------
# The entries
# ---------------------------------------------------------------------------

def test_entries_are_the_six_sections_in_page_order(bar):
    assert [bar.item(i).text() for i in range(bar.count())] == NAMES


def test_every_entry_has_an_icon_that_exists(bar):
    from pymdwizard.gui.styles import icons

    import os

    for name, icon in sidebar.SECTIONS:
        assert os.path.exists(icons.icon_path(icon)), name


def test_sidebar_has_a_fixed_width_and_an_accessible_name(bar):
    assert bar.width() == sidebar.SIDEBAR_WIDTH
    assert bar.accessibleName() == "Sections"


# ---------------------------------------------------------------------------
# Selecting
# ---------------------------------------------------------------------------

def test_clicking_an_entry_requests_that_section(qtbot, bar):
    with qtbot.waitSignal(bar.section_requested) as blocker:
        _click(qtbot, bar, 2)
    assert blocker.args == [2]
    assert bar.selected_index() == 2


def test_select_moves_the_selection_without_a_signal(bar):
    requested = []
    bar.section_requested.connect(requested.append)

    bar.select(3)

    assert bar.selected_index() == 3
    assert requested == []


def test_arrow_keys_move_between_entries(bar):
    requested = []
    bar.select(0)
    bar.section_requested.connect(requested.append)
    bar.setFocus()

    QTest.keyClick(bar, Qt.Key_Down)
    QTest.keyClick(bar, Qt.Key_Down)
    QTest.keyClick(bar, Qt.Key_Up)

    assert requested == [1, 2, 1]


def test_arrow_keys_skip_a_hidden_entry(bar):
    requested = []
    bar.select(0)
    bar.set_entry_visible(1, False)
    bar.section_requested.connect(requested.append)
    bar.setFocus()

    QTest.keyClick(bar, Qt.Key_Down)

    assert requested == [2]


def test_an_entry_can_be_hidden_and_shown(bar):
    assert bar.is_entry_visible(2)

    bar.set_entry_visible(2, False)
    assert not bar.is_entry_visible(2)

    bar.set_entry_visible(2, True)
    assert bar.is_entry_visible(2)


# ---------------------------------------------------------------------------
# Status
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "status, spoken",
    [
        (None, "Identification"),
        ((0, 0), "Identification, no problems"),
        ((1, 0), "Identification, 1 error"),
        ((3, 0), "Identification, 3 errors"),
        ((0, 1), "Identification, 1 warning"),
        ((0, 2), "Identification, 2 warnings"),
        ((2, 1), "Identification, 2 errors, 1 warning"),
    ],
)
def test_spoken_status_names_the_section_and_its_problems(status, spoken):
    assert sidebar.spoken_status("Identification", status) == spoken


def test_set_status_updates_the_accessible_name(bar):
    assert bar.spoken_name(0) == "Identification"

    bar.set_status(0, 1, 2)

    assert bar.status(0) == (1, 2)
    assert bar.spoken_name(0) == "Identification, 1 error, 2 warnings"
    # The other entries are not touched.
    assert bar.status(1) is None
    assert bar.spoken_name(1) == "Data Quality"


def test_clear_status_removes_every_status(bar):
    bar.set_status(0, 1, 0)
    bar.set_status(3, 0, 0)

    bar.clear_status()

    assert all(bar.status(i) is None for i in range(bar.count()))
    assert bar.spoken_name(0) == "Identification"


# ---------------------------------------------------------------------------
# What is painted
# ---------------------------------------------------------------------------

def _row(bar, index):
    return QRectF(bar.visualItemRect(bar.item(index))).adjusted(6, 2, -6, -2)


def _pixel(bar, x, y):
    return bar.viewport().grab().toImage().pixelColor(int(x), int(y))


def test_error_and_warning_pills_are_painted_in_their_colors(bar):
    bar.set_status(0, 4, 2)
    pills = sidebar.pill_rects(_row(bar, 0), bar.status(0), bar.font())

    error = _pixel(bar, pills["errors"].left() + 5, pills["errors"].center().y())
    warning = _pixel(bar, pills["warnings"].left() + 5, pills["warnings"].center().y())

    assert error.name().upper() == TOKENS["error"]
    assert warning.name().upper() == TOKENS["sidebar_warn"]
    # The error pill is at the right edge and the warning pill is left of it.
    assert pills["warnings"].right() < pills["errors"].left()


def test_a_pill_is_only_painted_for_a_count_above_zero(bar):
    row = _row(bar, 0)
    assert set(sidebar.pill_rects(row, (3, 0), bar.font())) == {"errors"}
    assert set(sidebar.pill_rects(row, (0, 3), bar.font())) == {"warnings"}
    assert sidebar.pill_rects(row, (0, 0), bar.font()) == {}
    assert sidebar.pill_rects(row, None, bar.font()) == {}


def test_a_wide_count_makes_a_wider_pill(bar):
    row = _row(bar, 0)
    one = sidebar.pill_rects(row, (1, 0), bar.font())["errors"].width()
    many = sidebar.pill_rects(row, (12345, 0), bar.font())["errors"].width()
    assert many > one


def _has_color_near(image, rect, hex_color, distance=40):
    from PyQt5.QtGui import QColor

    target = QColor(hex_color)
    for x in range(int(rect.left()), int(rect.right())):
        for y in range(int(rect.top()), int(rect.bottom())):
            pixel = image.pixelColor(x, y)
            if (
                abs(pixel.red() - target.red())
                + abs(pixel.green() - target.green())
                + abs(pixel.blue() - target.blue())
            ) < distance:
                return True
    return False


def test_a_page_with_no_problems_shows_a_check_mark(bar):
    row = _row(bar, 0)
    check_area = QRectF(row.right() - 12 - 18, row.center().y() - 9, 18, 18)

    bar.set_status(0, 0, 0)
    with_check = bar.viewport().grab().toImage()
    bar.clear_status()
    without = bar.viewport().grab().toImage()

    assert _has_color_near(with_check, check_area, TOKENS["sidebar_ok"])
    assert not _has_color_near(without, check_area, TOKENS["sidebar_ok"])


def test_the_selected_entry_has_an_accent_bar(bar):
    bar.select(1)
    row = _row(bar, 1)
    bar.clearFocus()

    pixel = _pixel(bar, row.left() + 2, row.center().y())

    assert pixel.name().upper() == TOKENS["sidebar_accent"]


# ---------------------------------------------------------------------------
# Right click
# ---------------------------------------------------------------------------

def test_a_right_click_on_an_entry_reports_its_index(qtbot, bar):
    with qtbot.waitSignal(bar.context_menu_requested) as blocker:
        bar.customContextMenuRequested.emit(_center(bar, 4))
    assert blocker.args[0] == 4
    assert isinstance(blocker.args[1], QPoint)


def test_a_right_click_below_the_entries_reports_nothing(bar):
    reported = []
    bar.context_menu_requested.connect(lambda *args: reported.append(args))

    bar.customContextMenuRequested.emit(QPoint(10, bar.height() - 2))

    assert reported == []


def test_a_right_click_is_not_passed_on_to_the_parent(qtbot):
    """The section that holds the sidebar has its own context menu (copy,
    paste, clear). A right click on the sidebar must not open that one."""
    seen = []

    class Parent(QWidget):
        def contextMenuEvent(self, event):
            seen.append(event)

    parent = Parent()
    qtbot.addWidget(parent)
    bar = sidebar.Sidebar(parent)
    parent.resize(400, 400)
    parent.show()
    position = _center(bar, 1)

    event = QContextMenuEvent(
        QContextMenuEvent.Mouse, position, bar.viewport().mapToGlobal(position)
    )
    QApplication.sendEvent(bar.viewport(), event)

    assert seen == []


# ---------------------------------------------------------------------------
# The panel
# ---------------------------------------------------------------------------

def test_panel_has_a_header_above_the_sidebar(qtbot):
    panel = sidebar.SidebarPanel()
    qtbot.addWidget(panel)

    panel.set_standard("FGDC CSDGM")

    assert panel.brand.text() == "Metadata Wizard"
    assert panel.standard.text() == "FGDC CSDGM"
    assert isinstance(panel.sidebar, sidebar.Sidebar)
    assert panel.width() == sidebar.SIDEBAR_WIDTH
