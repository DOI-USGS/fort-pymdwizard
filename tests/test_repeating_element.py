"""Unittests for gui.repeating_element"""
import pytest
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QPushButton, QTabBar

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


def test_inserted_button_sits_left_of_add_and_remove_at_the_right_edge(qtbot):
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


# ---------------------------------------------------------------------------
# Link style (used by the Distribution URL list)
# ---------------------------------------------------------------------------


def _link_element(qtbot, width=600):
    from pymdwizard.gui.repeating_element import DefaultWidget

    element = RepeatingElement(
        widget=DefaultWidget,
        widget_kwargs={"label": "", "line_name": "fgdc_networkr"},
        add_text="Add another URL",
        link_style=True,
    )
    qtbot.addWidget(element)
    element.add_another()
    element.resize(width, 300)
    element.show()
    qtbot.wait(30)
    return element


def test_link_style_puts_the_add_link_under_the_rows(qtbot):
    element = _link_element(qtbot)
    add = element.ui.addAnother
    assert add.property("class") == "link"
    assert add.parent() is element
    assert element.ui.verticalLayout_2.indexOf(add) > element.ui.verticalLayout_2.indexOf(
        element.ui.vertical_widget
    )
    assert element.ui.popOff.isHidden()


def test_link_style_hides_the_empty_label_so_the_field_starts_at_the_left(qtbot):
    element = _link_element(qtbot)
    row = element.get_widgets()[0]
    assert row.qlbl.isHidden()
    assert row.layout.contentsMargins().left() == 0


def test_link_style_keeps_a_label_that_has_text(qtbot):
    from pymdwizard.gui.repeating_element import DefaultWidget

    element = RepeatingElement(
        widget=DefaultWidget,
        widget_kwargs={"label": "URL", "line_name": "fgdc_networkr"},
        link_style=True,
    )
    qtbot.addWidget(element)
    element.add_another()
    assert not element.get_widgets()[0].qlbl.isHidden()


def test_link_style_shows_the_x_only_when_there_is_more_than_one_row(qtbot):
    element = _link_element(qtbot)
    first = element.get_widgets()[0]
    assert first.remove_button.isHidden()
    element.add_another()
    assert not first.remove_button.isHidden()
    assert not element.get_widgets()[1].remove_button.isHidden()


def test_the_x_removes_only_its_own_row(qtbot):
    element = _link_element(qtbot)
    first = element.get_widgets()[0]
    first.setText("one")
    second = element.add_another()
    second.setText("two")
    third = element.add_another()
    third.setText("three")

    middle = element.get_widgets()[1]
    middle.remove_button.click()

    assert element.get_widgets() == [first, third]
    assert [w.text() for w in element.get_widgets()] == ["one", "three"]
    assert element.get_widgets()[0].remove_button.isHidden() is False


def test_the_x_on_the_only_row_clears_it_and_keeps_one_row(qtbot):
    element = _link_element(qtbot)
    row = element.get_widgets()[0]
    row.setText("only")
    row.remove_button.click()
    assert len(element.get_widgets()) == 1
    assert element.get_widgets()[0].text() == ""


def test_default_style_is_unchanged(qtbot):
    element = _element(qtbot)
    assert element.link_style is False
    assert not element.ui.popOff.isHidden()
    assert element.ui.addAnother.property("class") != "link"
    element.add_another()
    assert all(not hasattr(w, "remove_button") for w in element.get_widgets())


def test_link_style_is_ignored_for_tabs(qtbot):
    element = RepeatingElement(which="tab", link_style=True)
    qtbot.addWidget(element)
    assert element.link_style is False


# ---------------------------------------------------------------------------
# Tab style: a "+" tab adds, the chosen tab has a "x"
# ---------------------------------------------------------------------------


def _tab_element(qtbot, steps=1):
    element = RepeatingElement(
        which="tab", tab_label="Step", add_text="Additional Step",
        remove_text="Remove Step", tab_style=True,
    )
    qtbot.addWidget(element)
    element.show()
    for _ in range(steps):
        element.add_another()
    return element


def _tab_texts(element):
    tabs = element.ui.tab_widget
    return [tabs.tabText(i) for i in range(tabs.count())]


def test_tab_style_has_a_plus_tab_after_the_last_step(qtbot):
    element = _tab_element(qtbot, steps=2)
    assert _tab_texts(element) == ["Step 1", "Step 2", ""]
    assert len(element.get_widgets()) == 2


def test_tab_style_hides_the_add_and_remove_buttons(qtbot):
    element = _tab_element(qtbot)
    assert element.ui.addAnother.isHidden()
    assert element.ui.popOff.isHidden()


def test_choosing_the_plus_tab_adds_a_step_and_chooses_it(qtbot):
    element = _tab_element(qtbot, steps=2)
    tabs = element.ui.tab_widget
    tabs.setCurrentIndex(tabs.count() - 1)
    assert _tab_texts(element) == ["Step 1", "Step 2", "Step 3", ""]
    assert tabs.currentWidget() is element.get_widgets()[2]
    assert len(element.get_widgets()) == 3


def test_the_x_shows_only_on_the_chosen_tab_when_there_are_several(qtbot):
    element = _tab_element(qtbot, steps=1)
    first = element.get_widgets()[0]
    assert first.tab_remove_button.isHidden()
    element.add_another()
    second = element.get_widgets()[1]
    assert first.tab_remove_button.isHidden()
    assert not second.tab_remove_button.isHidden()
    element.ui.tab_widget.setCurrentWidget(first)
    assert not first.tab_remove_button.isHidden()
    assert second.tab_remove_button.isHidden()


def test_the_x_removes_its_own_step_and_never_chooses_the_plus_tab(qtbot):
    element = _tab_element(qtbot, steps=3)
    tabs = element.ui.tab_widget
    first, second, third = element.get_widgets()
    tabs.setCurrentWidget(third)
    third.tab_remove_button.click()
    assert element.get_widgets() == [first, second]
    assert _tab_texts(element) == ["Step 1", "Step 2", ""]
    assert tabs.currentWidget() is second
    assert len(element.get_widgets()) == 2


def test_removing_a_step_that_is_not_chosen_keeps_the_chosen_step(qtbot):
    element = _tab_element(qtbot, steps=3)
    tabs = element.ui.tab_widget
    first, second, third = element.get_widgets()
    tabs.setCurrentWidget(third)
    element.remove_widget(first)
    assert tabs.currentWidget() is third
    assert element.get_widgets() == [second, third]


def test_the_x_on_the_only_step_clears_it_and_keeps_one_step(qtbot):
    element = _tab_element(qtbot, steps=1)
    element.remove_widget(element.get_widgets()[0])
    assert len(element.get_widgets()) == 1
    assert _tab_texts(element)[-1] == ""
    assert element.ui.tab_widget.count() == 2


def test_clearing_leaves_only_the_plus_tab_and_adds_nothing_by_itself(qtbot):
    element = _tab_element(qtbot, steps=3)
    element.clear_widgets(add_another=False)
    assert element.get_widgets() == []
    assert _tab_texts(element) == [""]
    element.add_another()
    assert _tab_texts(element) == ["Step 1", ""]


def test_the_description_stays_above_the_tabs_as_muted_text(qtbot):
    element = RepeatingElement(which="tab", tab_style=True, italic_text="Help")
    qtbot.addWidget(element)
    element.show()
    assert element.ui.italic_label.property("class") == "muted"
    assert not element.ui.button_widget.isHidden()
    element = _tab_element(qtbot)
    assert element.ui.button_widget.isHidden()


def test_tabs_without_tab_style_are_unchanged(qtbot):
    element = RepeatingElement(which="tab", tab_label="Step")
    qtbot.addWidget(element)
    element.show()
    element.add_another()
    assert element.tab_style is False
    assert _tab_texts(element) == ["Step 1"]
    assert not element.ui.addAnother.isHidden()
    assert not hasattr(element.get_widgets()[0], "tab_remove_button")


def test_tab_style_is_ignored_for_vertical_lists(qtbot):
    element = RepeatingElement(which="vertical", tab_style=True)
    qtbot.addWidget(element)
    assert element.tab_style is False

def test_the_plus_is_a_large_label_in_the_last_tab(qtbot):
    element = _tab_element(qtbot, steps=2)
    bar = element.ui.tab_widget.tabBar()
    last = element.ui.tab_widget.count() - 1
    label = bar.tabButton(last, QTabBar.LeftSide)
    assert label is element.plus_label
    assert label.text() == "+"
    assert label.property("class") == "tabplus"
    assert label.testAttribute(Qt.WA_TransparentForMouseEvents)
    assert bar.tabToolTip(last) == "Additional Step"


def test_the_x_is_set_apart_from_the_tab_title(qtbot):
    from pymdwizard.gui.repeating_element import TAB_X_GAP
    element = _tab_element(qtbot, steps=2)
    button = element.get_widgets()[1].tab_remove_button
    holder = button.parentWidget()
    assert holder.layout().contentsMargins().left() == TAB_X_GAP
    assert not holder.isHidden()
    element.ui.tab_widget.setCurrentIndex(0)
    assert holder.isHidden()
