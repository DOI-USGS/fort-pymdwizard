"""Unittests for gui.ui_files.growingtextedit"""

import pytest
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import QVBoxLayout, QWidget

from pymdwizard.gui import styles
from pymdwizard.gui.styles.tokens import TOKENS
from pymdwizard.gui.ui_files.growingtextedit import GrowingTextEdit

LIABILITY = (
    "Unless otherwise stated, all data, metadata and related materials "
    "are considered to satisfy the quality standards relative to the "
    "purpose for which the data were collected. Although these data and "
    "associated metadata have been reviewed for accuracy and completeness "
    "and approved for release by the U.S. Geological Survey (USGS), no "
    "warranty expressed or implied is made regarding the display or "
    "utility of the data for other purposes, nor on all computer systems, "
    "nor shall the act of distribution constitute any such warranty."
)


# Each sizing test runs on a plain box and on a box with the app stylesheet.
# The stylesheet adds padding and a border, which the height has to include
# (without it the box scrolled by a pixel or two on text that should fit).
# The stylesheet is set on the box, not the application, so it does not
# reach other tests.
@pytest.fixture(params=["plain", "styled"])
def make_box(qtbot, request):
    def make(width=400):
        box = GrowingTextEdit()
        if request.param == "styled":
            box.setStyleSheet(styles.build_stylesheet())
        qtbot.addWidget(box)
        box.resize(width, box.heightMin)
        box.show()
        qtbot.wait(30)
        return box

    return make


def _set(qtbot, box, text):
    box.setPlainText(text)
    qtbot.wait(30)


def _lines(count):
    return "\n".join("line %d" % n for n in range(count))


# ---------------------------------------------------------------------------
# Height
# ---------------------------------------------------------------------------


def test_empty_box_has_the_minimum_height(make_box):
    box = make_box()
    assert box.height() == box.heightMin


def test_short_text_keeps_the_minimum_height(qtbot, make_box):
    box = make_box()
    _set(qtbot, box, "None")
    assert box.height() == box.heightMin
    assert box.verticalScrollBar().maximum() == 0


def test_wrapped_text_fits_without_a_scrollbar(qtbot, make_box):
    box = make_box(width=400)
    _set(qtbot, box, LIABILITY)
    assert box.height() < box.heightMax
    assert box.verticalScrollBar().maximum() == 0


@pytest.mark.parametrize("count", [3, 5, 8, 10])
def test_text_shorter_than_the_maximum_fits_without_a_scrollbar(
    qtbot, make_box, count
):
    box = make_box()
    _set(qtbot, box, _lines(count))
    assert box.height() < box.heightMax
    assert box.verticalScrollBar().maximum() == 0


def test_box_grows_line_by_line(qtbot, make_box):
    box = make_box()
    heights = []
    for count in (3, 4, 5, 6):
        _set(qtbot, box, _lines(count))
        heights.append(box.height())
    assert heights == sorted(heights)
    assert len(set(heights)) == len(heights)


def test_box_stops_at_the_maximum_height_and_scrolls(qtbot, make_box):
    box = make_box()
    _set(qtbot, box, _lines(200))
    assert box.height() == box.heightMax
    assert box.verticalScrollBar().maximum() > 0


def test_box_shrinks_when_text_is_removed(qtbot, make_box):
    box = make_box()
    _set(qtbot, box, _lines(200))
    _set(qtbot, box, "None")
    assert box.height() == box.heightMin


def test_text_set_before_the_box_is_shown_has_no_scroll_bar(qtbot):
    """A record loads into boxes on pages that are not shown yet. Qt worked
    out the scroll range before the box counted as visible and showed a
    scroll bar on text that fits."""
    host = QWidget()
    layout = QVBoxLayout(host)
    box = GrowingTextEdit()
    box.setStyleSheet(styles.build_stylesheet())
    box.setPlainText(LIABILITY)
    layout.addWidget(box)
    qtbot.addWidget(host)
    host.resize(700, 600)
    host.show()
    qtbot.wait(100)
    assert box.height() < box.heightMax
    assert box.verticalScrollBar().maximum() == 0
    assert not box.verticalScrollBar().isVisible()


def test_text_changed_while_hidden_has_no_scroll_bar_when_shown_again(qtbot):
    """Switching sections hides a page and shows it again."""
    host = QWidget()
    layout = QVBoxLayout(host)
    box = GrowingTextEdit()
    layout.addWidget(box)
    qtbot.addWidget(host)
    host.resize(700, 600)
    host.show()
    qtbot.wait(50)
    host.hide()
    box.setPlainText(LIABILITY + "\n" + _lines(3))
    host.show()
    qtbot.wait(100)
    assert box.verticalScrollBar().maximum() == 0


# ---------------------------------------------------------------------------
# Scroll bar look
# ---------------------------------------------------------------------------


def test_the_scroll_bar_handle_is_drawn_in_the_handle_color(qtbot):
    """The palette makes Fusion's handle white, the same as the box, so the
    stylesheet draws it. The top of the bar, where the handle sits while the
    text is scrolled to the top, has the handle color."""
    box = GrowingTextEdit()
    box.setStyleSheet(styles.build_stylesheet())
    qtbot.addWidget(box)
    box.resize(400, box.heightMin)
    box.show()
    _set(qtbot, box, _lines(200))

    bar = box.verticalScrollBar()
    assert bar.isVisible()
    image = bar.grab().toImage()
    middle = image.pixelColor(image.width() // 2, 12)
    assert middle == QColor(TOKENS["scroll_handle"])
