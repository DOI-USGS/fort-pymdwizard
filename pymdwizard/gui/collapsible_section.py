#!/usr/bin/env python
# -*- coding: utf8 -*-
"""
The MetadataWizard (pymdwizard) software was developed by the U.S. Geological
Survey Fort Collins Science Center.

License:            CC0 1.0 Universal
                    https://creativecommons.org/publicdomain/zero/1.0/

PURPOSE
------------------------------------------------------------------------------
Provide a small section that can be collapsed behind a one-line header, for
optional fields that most records do not use.


NOTES
------------------------------------------------------------------------------
None
"""

# Non-standard python libraries.
try:
    from PyQt5.QtCore import Qt, pyqtSignal
    from PyQt5.QtWidgets import (QFormLayout, QLabel, QLineEdit, QPushButton,
                                 QVBoxLayout, QWidget)
except ImportError as err:
    raise ImportError(err, __file__)

# Custom import/libraries.
try:
    from pymdwizard.gui.ui_files.growingtextedit import GrowingTextEdit
except ImportError as err:
    raise ImportError(err, __file__)

# The header looks like plain text in the label grey, not like a button. The
# font (and so the Font Size setting) is left to the theme.
HEADER_STYLE = """
QPushButton {
    border: none;
    background: transparent;
    text-align: left;
    padding: 2px 0px;
    color: rgb(90, 90, 90);
}
QPushButton:hover {
    color: rgb(50, 50, 50);
}
"""

COLLAPSED_MARK = "\u25B8"
EXPANDED_MARK = "\u25BE"

# Minimum height of the multi-line fields in a section. The default of
# GrowingTextEdit is taller than these optional fields need.
DETAIL_TEXT_MIN_HEIGHT = 32


class CollapsibleSection(QWidget):
    """
    Description:
        A one-line header that shows or hides a block of content when
        clicked. Starts collapsed.

    Passed arguments:
        title (str): The header text, without the arrow.
        parent (QWidget, optional): The parent widget.

    Returned objects:
        None

    Workflow:
        1. Shows a flat header with an arrow (right when collapsed, down
           when expanded) and the title.
        2. Clicking the header toggles the visibility of "content", an
           empty widget that the caller gives a layout and fields.
        3. Emits "expanded_changed" so a host in a tab or scroll area can
           refresh its size.

    Notes:
        Use "set_expanded(True)" to open the section automatically, for
        example when a loaded record already has content in its fields.
    """

    expanded_changed = pyqtSignal(bool)

    def __init__(self, title, parent=None):
        QWidget.__init__(self, parent)
        self.title = title
        self._expanded = False

        self.header = QPushButton(self)
        self.header.setFlat(True)
        self.header.setCursor(Qt.PointingHandCursor)
        self.header.setStyleSheet(HEADER_STYLE)
        self.header.clicked.connect(self.toggle)

        self.content = QWidget(self)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.header)
        layout.addWidget(self.content)

        self.set_expanded(False)

    def is_expanded(self):
        """
        Description:
            Returns whether the content is currently shown.

        Passed arguments:
            None

        Returned objects:
            bool: True if expanded.

        Workflow:
            Returns the stored state.

        Notes:
            None
        """

        return self._expanded

    def toggle(self, clicked=None):
        """
        Description:
            Switches between collapsed and expanded.

        Passed arguments:
            clicked (bool, optional): Ignored; supplied by the header's
                clicked signal.

        Returned objects:
            None

        Workflow:
            Calls "set_expanded" with the opposite of the current state.

        Notes:
            None
        """

        self.set_expanded(not self._expanded)

    def set_expanded(self, expanded):
        """
        Description:
            Shows or hides the content and updates the header arrow.

        Passed arguments:
            expanded (bool): True to show the content.

        Returned objects:
            None

        Workflow:
            Updates the stored state, the header text and the content's
            visibility, then emits "expanded_changed" if the state
            changed.

        Notes:
            None
        """

        expanded = bool(expanded)
        changed = expanded != self._expanded
        self._expanded = expanded

        mark = EXPANDED_MARK if expanded else COLLAPSED_MARK
        self.header.setText("{} {}".format(mark, self.title))
        self.content.setVisible(expanded)
        self.updateGeometry()

        if changed:
            self.expanded_changed.emit(expanded)


def make_detail_form(section):
    """
    Description:
        Gives a section's content widget a form layout for label and
        field rows.

    Args:
        section (CollapsibleSection): The section to set up.

    Returns:
        QFormLayout: The layout, ready for "add_detail_row".
    """

    form = QFormLayout(section.content)
    form.setContentsMargins(16, 2, 0, 0)
    form.setLabelAlignment(Qt.AlignLeft)
    form.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
    return form


def add_detail_row(form, label_text, shortname, multiline=False,
                   tooltip=None):
    """
    Description:
        Adds one labelled field to a section's form layout.

    Args:
        form (QFormLayout): The layout to add the row to.
        label_text (str): The text shown beside the field.
        shortname (str): The FGDC short name of the element, for example
            "formvern". The field's object name becomes "fgdc_" plus this,
            and the label's "help_" plus this, so both get the standard
            FGDC tooltip and help text.
        multiline (bool): True for a growing multi-line box, False for a
            single-line box.
        tooltip (str, optional): Use this tooltip instead of the standard
            FGDC one. Needed for an element whose description is missing
            from the FGDC lookup (the lookup would raise an error for it).
            The field is then named "detail_" plus the short name, so the
            owner must clear it itself.

    Returns:
        QLineEdit or GrowingTextEdit: The new field.
    """

    label = QLabel(label_text)

    if multiline:
        field = GrowingTextEdit()
        field.heightMin = DETAIL_TEXT_MIN_HEIGHT
        field.sizeChange()
    else:
        field = QLineEdit()

    if tooltip is None:
        label.setObjectName("help_" + shortname)
        field.setObjectName("fgdc_" + shortname)
    else:
        field.setObjectName("detail_" + shortname)
        label.setToolTip(tooltip)
        field.setToolTip(tooltip)

    form.addRow(label, field)
    return field
