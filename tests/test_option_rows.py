"""Unittests for gui.option_rows"""
import pytest
from PyQt5.QtCore import QEvent, QPoint, Qt
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import (
    QApplication, QButtonGroup, QLabel, QLineEdit, QRadioButton, QVBoxLayout,
    QWidget,
)

from pymdwizard.gui import styles
from pymdwizard.gui.option_rows import OptionRow, make_option_rows


@pytest.fixture
def card(qtbot):
    """Three choices, each with a description; the second also has a field."""
    widget = QWidget()
    qtbot.addWidget(widget)
    layout = QVBoxLayout(widget)
    group = QButtonGroup(widget)
    parts = []
    for number in range(3):
        radio = QRadioButton("Choice %d" % number)
        radio.setObjectName("radio_%d" % number)
        group.addButton(radio)
        note = QLabel("About choice %d" % number)
        layout.addWidget(radio)
        layout.addWidget(note)
        extra = [note]
        if number == 1:
            field = QLineEdit()
            field.setObjectName("field_1")
            layout.addWidget(field)
            extra.append(field)
        parts.append((radio, extra))
    parts[0][0].setChecked(True)
    rows = make_option_rows(layout, parts)
    widget.resize(400, 400)
    widget.show()
    qtbot.wait(50)
    return widget, rows, parts


def test_each_choice_becomes_one_row_in_place(card):
    widget, rows, parts = card

    assert [type(row) for row in rows] == [OptionRow] * 3
    assert [widget.layout().indexOf(row) for row in rows] == [0, 1, 2]
    for row, (radio, extra) in zip(rows, parts):
        assert row.radio is radio
        assert row.isAncestorOf(radio)
        assert all(row.isAncestorOf(item) for item in extra)


def test_the_radio_buttons_keep_their_names_and_group(card):
    widget, rows, parts = card

    assert [row.radio.objectName() for row in rows] == ["radio_0", "radio_1", "radio_2"]
    assert rows[0].objectName() == "radio_0_row"
    assert rows[0].radio.group() is rows[2].radio.group()


def test_only_the_first_row_has_no_line_above_it(card):
    _widget, rows, _parts = card

    assert [row.property("first") for row in rows] == ["true", "false", "false"]


def test_a_click_on_the_row_background_chooses_it(qtbot, card):
    _widget, rows, _parts = card

    qtbot.mouseClick(rows[2], Qt.LeftButton, pos=QPoint(rows[2].width() - 5, 5))

    assert rows[2].radio.isChecked()
    assert not rows[0].radio.isChecked()


def test_a_click_on_a_description_chooses_the_row(qtbot, card):
    _widget, rows, parts = card
    note = parts[2][1][0]

    qtbot.mouseClick(note, Qt.LeftButton)

    assert rows[2].radio.isChecked()


def test_a_click_on_the_row_sends_the_same_signals_as_a_real_click(qtbot, card):
    _widget, rows, _parts = card

    with qtbot.waitSignal(rows[1].radio.toggled, timeout=1000):
        qtbot.mouseClick(rows[1], Qt.LeftButton, pos=QPoint(rows[1].width() - 5, 5))


def test_a_click_in_a_field_goes_to_the_field(qtbot, card):
    widget, rows, _parts = card
    field = widget.findChild(QLineEdit, "field_1")

    qtbot.mouseClick(field, Qt.LeftButton)

    assert not rows[1].radio.isChecked()
    assert rows[0].radio.isChecked()


def test_a_disabled_choice_cannot_be_chosen_by_clicking_its_row(qtbot, card):
    _widget, rows, _parts = card
    rows[2].radio.setEnabled(False)

    qtbot.mouseClick(rows[2], Qt.LeftButton, pos=QPoint(rows[2].width() - 5, 5))

    assert not rows[2].radio.isChecked()


def test_the_row_is_tinted_while_the_pointer_is_over_it(card):
    _widget, rows, _parts = card

    QApplication.sendEvent(rows[1], QEvent(QEvent.Enter))
    assert rows[1].property("hover") == "true"

    QApplication.sendEvent(rows[1], QEvent(QEvent.Leave))
    assert rows[1].property("hover") == "false"


def test_radio_buttons_without_a_group_stay_exclusive_in_their_rows(qtbot):
    """They were exclusive only because they shared a parent; each row is a
    new parent, so the rows must give them a group."""
    widget = QWidget()
    qtbot.addWidget(widget)
    layout = QVBoxLayout(widget)
    radios = [QRadioButton("Choice %d" % n) for n in range(3)]
    for radio in radios:
        layout.addWidget(radio)
    radios[0].setChecked(True)

    make_option_rows(layout, [(radio, []) for radio in radios])
    radios[2].setChecked(True)

    assert [radio.isChecked() for radio in radios] == [False, False, True]
    assert radios[0].group() is radios[2].group() is not None


def test_every_title_is_bold_and_keeps_the_font_size(qtbot, card):
    widget, rows, _parts = card
    # The bold comes from the stylesheet. It is set on the card, not the
    # application, so it does not reach other tests.
    widget.setStyleSheet(styles.build_stylesheet())
    size = rows[1].radio.font().pointSize()

    rows[1].radio.setChecked(True)

    assert rows[1].radio.property("chosen") == "true"
    assert rows[0].radio.property("chosen") == "false"
    # Every title is bold, chosen or not; the "chosen" property is kept.
    assert rows[1].radio.font().bold()
    assert rows[0].radio.font().bold()
    assert rows[1].radio.font().pointSize() == size


def test_the_title_is_styled_as_a_row_title(card):
    _widget, rows, _parts = card

    assert all(row.radio.property("class") == "rowtitle" for row in rows)
