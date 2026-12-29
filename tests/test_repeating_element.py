"""Unittests for gui.repeating_element"""
import pytest
from PyQt5.QtWidgets import QPushButton

from pymdwizard.gui.repeating_element import (
    LABEL_MIN_WIDTH,
    ButtonRowLayout,
    RepeatingElement,
)

TEXT = "Who created the dataset? List the organization and/or person(s)"


def _element(qtbot, italic_text=TEXT, width=600):
    element = RepeatingElement(
        italic_text=italic_text, add_text="Add originator", remove_text="Remove last"
    )
    qtbot.addWidget(element)
    element.resize(width, 300)
    element.show()
    qtbot.wait(30)
    return element


def _row(element):
    """The widget with the description and the buttons, and the three parts."""
    ui = element.ui
    return ui.button_widget, ui.italic_label, ui.addAnother, ui.popOff


# ---------------------------------------------------------------------------
# The button row
# ---------------------------------------------------------------------------

def test_the_row_uses_the_wrapping_layout(qtbot):
    element = _element(qtbot)

    assert isinstance(element.ui.button_widget.layout(), ButtonRowLayout)


def test_with_room_the_buttons_are_beside_the_description(qtbot):
    element = _element(qtbot, width=600)
    row, label, add, pop = _row(element)

    assert add.geometry().top() < label.geometry().bottom()
    assert pop.geometry().left() > add.geometry().right()
    assert add.geometry().left() >= label.geometry().right()
    assert label.width() >= LABEL_MIN_WIDTH


def test_the_buttons_are_at_the_right_edge_when_beside(qtbot):
    element = _element(qtbot, width=600)
    row, label, add, pop = _row(element)

    assert pop.geometry().right() == row.width() - 1


def test_without_room_the_description_is_above_the_buttons(qtbot):
    element = _element(qtbot, width=200)
    row, label, add, pop = _row(element)

    assert add.geometry().top() >= label.geometry().bottom()
    assert label.width() == row.width()


def test_every_part_stays_inside_the_row_at_any_width(qtbot):
    element = _element(qtbot, width=600)
    row, *parts = _row(element)
    widest = max(part.sizeHint().width() for part in parts[1:])

    for width in (600, 400, 300, 250, widest + 12):
        element.resize(width, 300)
        qtbot.wait(30)
        for part in parts:
            assert part.geometry().left() >= 0, (width, part.objectName())
            assert part.geometry().right() <= row.width(), (width, part.objectName())


def test_the_buttons_wrap_when_they_do_not_fit_in_one_row(qtbot):
    element = _element(qtbot, width=600)
    row, label, add, pop = _row(element)
    narrow = max(add.sizeHint().width(), pop.sizeHint().width()) + 12

    element.resize(narrow, 300)
    qtbot.wait(30)

    assert pop.geometry().top() >= add.geometry().bottom()


def test_the_row_needs_only_the_width_of_its_widest_button(qtbot):
    element = _element(qtbot)
    row, label, add, pop = _row(element)
    widest = max(add.sizeHint().width(), pop.sizeHint().width())
    margins = row.layout().contentsMargins()

    minimum = row.layout().minimumSize().width()

    assert minimum >= widest
    assert minimum <= widest + margins.left() + margins.right() + 2


def test_the_row_is_tall_enough_for_the_wrapped_description(qtbot):
    element = _element(qtbot, width=150)
    row, label, add, pop = _row(element)

    assert label.height() >= label.heightForWidth(label.width())
    assert row.height() >= row.layout().heightForWidth(row.width())


def test_the_row_gets_taller_when_it_gets_narrower(qtbot):
    element = _element(qtbot, width=600)
    layout = _row(element)[0].layout()

    assert layout.heightForWidth(150) > layout.heightForWidth(600)


def test_without_a_description_only_the_buttons_are_shown(qtbot):
    element = _element(qtbot, italic_text="", width=600)
    row, label, add, pop = _row(element)

    assert add.isVisible() and pop.isVisible()
    assert pop.geometry().right() == row.width() - 1
    for width in (300, 150):
        element.resize(width, 300)
        qtbot.wait(30)
        assert pop.geometry().right() <= row.width()


def test_hiding_the_buttons_hides_the_row(qtbot):
    element = RepeatingElement(italic_text=TEXT, show_buttons=False)
    qtbot.addWidget(element)
    element.show()

    assert element.ui.button_widget.isHidden()


def test_the_row_layout_is_still_reachable_as_horizontal_layout(qtbot):
    """theme.py adds its own button through ui.horizontalLayout."""
    element = _element(qtbot)

    assert element.ui.horizontalLayout is element.ui.button_widget.layout()


def test_a_button_inserted_before_the_add_button_is_laid_out_with_them(qtbot):
    element = _element(qtbot, width=900)
    row, label, add, pop = _row(element)
    layout = row.layout()
    extra = QPushButton("Search USGS Thesaurus", row)

    layout.insertWidget(layout.indexOf(add), extra)
    element.resize(901, 300)
    qtbot.wait(30)

    assert layout.indexOf(extra) == layout.indexOf(add) - 1
    assert extra.geometry().right() < add.geometry().left()
    assert pop.geometry().right() == row.width() - 1


def test_a_hidden_inserted_button_takes_no_room(qtbot):
    element = _element(qtbot, width=900)
    row, label, add, pop = _row(element)
    layout = row.layout()
    before = add.geometry().left()
    extra = QPushButton("Search USGS Thesaurus", row)
    layout.insertWidget(layout.indexOf(add), extra)
    extra.hide()

    element.resize(901, 300)
    qtbot.wait(30)

    assert abs(add.geometry().left() - before) <= 1


# ---------------------------------------------------------------------------
# The buttons still work
# ---------------------------------------------------------------------------

def test_the_add_button_adds_a_widget_and_the_remove_button_removes_it(qtbot):
    element = _element(qtbot)
    element.ui.addAnother.click()
    before = len(element.widgets)

    element.ui.addAnother.click()
    assert len(element.widgets) == before + 1

    # The last widget is never removed (it is cleared), so remove a second one.
    element.ui.popOff.click()
    assert len(element.widgets) == before


def test_the_button_texts_are_set(qtbot):
    element = _element(qtbot)

    assert element.ui.addAnother.text() == "Add originator"
    assert element.ui.popOff.text() == "Remove last"
    assert element.ui.italic_label.text() == TEXT
