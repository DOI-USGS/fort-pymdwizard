#!/usr/bin/env python
# -*- coding: utf8 -*-
"""
The MetadataWizard (pymdwizard) software was developed by the U.S. Geological
Survey Fort Collins Science Center.
License:            CC0 1.0 Universal
                    https://creativecommons.org/publicdomain/zero/1.0/

PURPOSE
------------------------------------------------------------------------------
Quiet option rows: a radio button and the widgets that belong to its choice,
drawn as one row that can be clicked anywhere to choose it.

    OptionRow                  one row
    make_option_rows(layout, rows)
                               replaces radio buttons and their widgets in a
                               layout with rows, in the same place

SCRIPT DEPENDENCIES
------------------------------------------------------------------------------
    This script is part of the pymdwizard package and is not intended to be
    used independently.  All pymdwizard package requirements are needed.
    See imports section for external packages used in this script as well as
    inter-package dependencies

NOTES
------------------------------------------------------------------------------
The radio button stays the real control: it keeps its object name, its group,
its signals and keyboard use (arrow keys move between the choices), so the
code that reads it does not change. A row only adds two things: a click on the
row's own background or on a label in it chooses the radio button, and the row
has the "hover" property while the pointer is over it.

A click on a field in the row goes to the field, not the row. A field of a
choice that is not chosen is usually disabled, and a disabled widget gets no
click, so clicking it does nothing.

The look is in light.qss: QFrame[optionrow="true"], with [hover="true"] and
[first="true"]. The radio button gets the "rowtitle" class and a "chosen"
property, which makes it bold while it is checked.
"""

# Non-standard python libraries.
try:
    from PyQt5.QtCore import QEvent, QObject, Qt
    from PyQt5.QtWidgets import QButtonGroup, QFrame, QLabel, QVBoxLayout
except ImportError as err:
    raise ImportError(err, __file__)


class _RowClicks(QObject):
    """Event filter on a row and its labels: a press chooses the radio."""

    def __init__(self, row):
        super().__init__(row)
        self.row = row

    def eventFilter(self, watched, event):
        kind = event.type()
        if kind == QEvent.MouseButtonPress and event.button() == Qt.LeftButton:
            radio = self.row.radio
            if radio.isEnabled() and not radio.isChecked():
                radio.click()       # emits clicked and toggled, as a real click does
            radio.setFocus(Qt.MouseFocusReason)
            return watched is self.row
        if watched is self.row and kind == QEvent.Enter:
            self.row.set_hover(True)
        elif watched is self.row and kind == QEvent.Leave:
            self.row.set_hover(False)
        return False


class OptionRow(QFrame):
    """
    One quiet option row: a radio button above the widgets of its choice.

    Passed arguments:
        radio (QRadioButton): The choice. It is moved into the row.
        widgets (list of QWidget): The widgets that belong to the choice (a
            description, the fields that open for it). They are moved into the
            row, below the radio button, in order.
        parent (QWidget, optional): The parent widget.
    """

    def __init__(self, radio, widgets=(), parent=None):
        super().__init__(parent)
        self.setProperty("optionrow", "true")
        self.setProperty("hover", "false")
        self.radio = radio
        self.widgets = list(widgets)
        if radio.objectName():
            self.setObjectName(radio.objectName() + "_row")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 10, 8, 10)
        layout.setSpacing(8)
        radio.setProperty("class", "rowtitle")
        # The title is bold while the choice is made. Qt ignores a font weight
        # under :checked, and a font set in code is replaced by the stylesheet
        # whenever the widget is styled again (a card moved to the other
        # column), so a "chosen" property carries the state and the
        # stylesheet makes the title bold.
        radio.toggled.connect(lambda on, button=radio: _set_chosen(button, on))
        _set_chosen(radio, radio.isChecked())
        layout.addWidget(radio)
        for widget in self.widgets:
            layout.addWidget(widget)

        self._clicks = _RowClicks(self)
        self.installEventFilter(self._clicks)
        for label in self.findChildren(QLabel):
            label.installEventFilter(self._clicks)
        self.setAttribute(Qt.WA_Hover, True)

    def set_hover(self, on):
        """Sets the hover property and redraws the row."""
        value = "true" if on else "false"
        if self.property("hover") != value:
            self.setProperty("hover", value)
            self.style().unpolish(self)
            self.style().polish(self)
            self.update()


def _set_chosen(widget, on):
    """Sets the "chosen" property and styles the widget again."""
    value = "true" if on else "false"
    if widget.property("chosen") != value:
        widget.setProperty("chosen", value)
        widget.style().unpolish(widget)
        widget.style().polish(widget)
        widget.update()


def make_option_rows(layout, rows):
    """
    Description:
        Replaces radio buttons and their widgets in a layout with option rows,
        at the place of the first radio button.

    Passed arguments:
        layout (QBoxLayout): The layout that holds the radio buttons and
            their widgets.
        rows (list of (QRadioButton, list of QWidget)): Each choice and the
            widgets that belong to it, in the order to show them.

    Returned objects:
        list of OptionRow: The rows, in order. The first has the "first"
            property, so no line is drawn above it.
    """
    position = layout.indexOf(rows[0][0])
    # Radio buttons without a group are exclusive only among siblings with the
    # same parent. Each row is a new parent, so they get a group of their own
    # first; otherwise two choices could be checked at once.
    radios = [radio for radio, _widgets in rows]
    if any(radio.group() is None for radio in radios):
        group = QButtonGroup(layout.parentWidget())
        group.setExclusive(True)
        for radio in radios:
            if radio.group() is None:
                group.addButton(radio)
    made = []
    for index, (radio, widgets) in enumerate(rows):
        for widget in [radio] + list(widgets):
            layout.removeWidget(widget)
        row = OptionRow(radio, widgets, parent=layout.parentWidget())
        row.setProperty("first", "true" if index == 0 else "false")
        layout.insertWidget(position + index, row)
        made.append(row)
    layout.setSpacing(0)
    return made
