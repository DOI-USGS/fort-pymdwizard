#!/usr/bin/env python
# -*- coding: utf8 -*-
"""
The MetadataWizard (pymdwizard) software was developed by the U.S. Geological
Survey Fort Collins Science Center.

License:            CC0 1.0 Universal
                    https://creativecommons.org/publicdomain/zero/1.0/

PURPOSE
------------------------------------------------------------------------------
An info icon that shows the help of a field, so the help does not take a line
under the label of the field.

    InfoIcon       the icon, with the help as its tooltip
    attach_info    moves the help line under a label into an icon beside it
    fit_to_text    keeps a question that wraps as wide as its text, so an icon
                   after it stays next to it

SCRIPT DEPENDENCIES
------------------------------------------------------------------------------
    This script is part of the pymdwizard package and is not intended to be
    used independently.  All pymdwizard package requirements are needed.
    See imports section for external packages used in this script as well as
    inter-package dependencies

NOTES
------------------------------------------------------------------------------
The rule for which help becomes an icon: a help line that explains what a field
is goes in an icon; a short hint that says how to fill the field in (a date
format, "type directly in the box") stays printed.

The tooltip is rich text, so Qt wraps it. A click on the icon shows it at once
instead of after the usual delay. The icon has no keyboard focus, so it adds
no tab stops to a form.
"""

# Standard python libraries.
from html import escape

# Non-standard python libraries.
try:
    from PyQt5.QtCore import QEvent, QObject, Qt
    from PyQt5.QtWidgets import QLabel, QToolTip
except ImportError as err:
    raise ImportError(err, __file__)

# Custom import/libraries.
try:
    from pymdwizard.gui.styles import icons
    from pymdwizard.gui.styles.tokens import TOKENS
except ImportError as err:
    raise ImportError(err, __file__)

ICON_SIZE = 16
# The room a label gets after its text, when it is limited to its text width.
TEXT_SLACK = 6


class InfoIcon(QLabel):
    """
    Description:
        A small round "i" icon. Hovering over it, or clicking it, shows the
        help text.

    Passed arguments:
        text (str): The help text. Plain text; it is escaped.
        parent (QWidget, optional): The parent widget.
    """

    def __init__(self, text, parent=None):
        super().__init__(parent)
        self.setObjectName("info_icon")
        self.setFixedSize(ICON_SIZE, ICON_SIZE)
        self.setPixmap(icons.load_pixmap("info", TOKENS["muted"], ICON_SIZE))
        self.setCursor(Qt.WhatsThisCursor)
        self.setFocusPolicy(Qt.NoFocus)
        self.help_text = ""
        self.set_help(text)

    def set_help(self, text):
        """Sets the help text, shown as the tooltip."""
        self.help_text = text
        self.setToolTip("<p>%s</p>" % escape(text))

    def mousePressEvent(self, event):
        """Shows the help at once."""
        QToolTip.showText(event.globalPos(), self.toolTip(), self)
        super().mousePressEvent(event)


def attach_info(head, help_label):
    """
    Description:
        Moves the text of a help line into an info icon at the end of the label
        row above it.

    Passed arguments:
        head (QHBoxLayout): The label row: the label, a "*" for a required
            field, then a spacer that is last.
        help_label (QLabel): The help line under the label row, an item of
            the layout of its parent widget.

    Returned objects:
        InfoIcon: The icon.

    Notes:
        The help label is taken out of its layout and hidden, not deleted, so
        code that still names it (the cross reference form hides some) works.
    """

    icon = InfoIcon(help_label.text())
    head.insertWidget(max(head.count() - 1, 0), icon)
    parent = help_label.parentWidget()
    if parent is not None and parent.layout() is not None:
        parent.layout().removeWidget(help_label)
    help_label.hide()
    return icon


class _TextWidth(QObject):
    """Keeps a label no wider than its text. The font of a label is not final
    when the form is built (the style sheet reaches it when it is shown), so
    the width is measured again when the label is shown or its font changes."""

    EVENTS = (QEvent.Show, QEvent.FontChange, QEvent.StyleChange)

    def __init__(self, label):
        super().__init__(label)
        self.label = label
        label.installEventFilter(self)
        self.update()

    def update(self):
        label = self.label
        label.ensurePolished()
        width = label.fontMetrics().horizontalAdvance(label.text())
        limit = width + TEXT_SLACK
        if label.maximumWidth() != limit:
            label.setMaximumWidth(limit)

    def eventFilter(self, watched, event):
        if watched is self.label and event.type() in self.EVENTS:
            self.update()
        return False


def fit_to_text(question):
    """
    Description:
        Limits a word-wrapped label to the width of its text.

    Passed arguments:
        question (QLabel): The label. Its row gives it a stretch, so it takes
            the room of the row up to this width and wraps when the row is
            narrower.

    Returned objects:
        None

    Notes:
        The width follows the font of the label. Call it again after the text
        changes.
    """

    fitter = getattr(question, "_text_width", None)
    if fitter is None:
        question._text_width = _TextWidth(question)
    else:
        fitter.update()