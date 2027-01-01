#!/usr/bin/env python
# -*- coding: utf8 -*-
"""
The MetadataWizard (pymdwizard) software was developed by the U.S. Geological
Survey Fort Collins Science Center.

License:            CC0 1.0 Universal
                    https://creativecommons.org/publicdomain/zero/1.0/

PURPOSE
------------------------------------------------------------------------------
Show a group box as a card: a white block with a rounded border and the title
as its header.

    set_card(group_box)          make it a card
    set_card(group_box, False)   back to the plain group box look
    is_card(group_box)           whether it is a card

NOTES
------------------------------------------------------------------------------
A card is a top-level group box of a page with the "card" property set to
"true". How a card looks is defined only in the application stylesheet
(light.qss), through rules such as QGroupBox[card="true"]. A group box inside a
card has no border of its own, so borders are not nested.

The look is opt-in so the pages can be converted one section at a time (phase 6
of the UI modernization spec). Qt does not re-evaluate a property selector when
the property changes, so the widget is unpolished and polished again after each
change, as set_validation does.
"""

# Standard python libraries.
from html import escape

# Non-standard python libraries.
try:
    from PyQt5.QtCore import Qt
    from PyQt5.QtWidgets import QGroupBox
except ImportError as err:
    raise ImportError(err, __file__)

# Custom import/libraries.
try:
    from pymdwizard.gui.styles.tokens import TOKENS
except ImportError as err:
    raise ImportError(err, __file__)

PROPERTY = "card"


def is_card(widget):
    """Whether a widget is shown as a card."""
    return widget.property(PROPERTY) == "true"


def set_card(widget, on=True):
    """
    Description:
        Shows a group box as a card, or as a plain group box again.

    Passed arguments:
        widget (QGroupBox): The group box.
        on (bool, optional): True for a card (the default).

    Returned objects:
        None

    Notes:
        Raises TypeError for a widget that is not a group box, because the card
        rules in light.qss are for group boxes only.
    """

    if not isinstance(widget, QGroupBox):
        raise TypeError("A card is a QGroupBox, not %s" % type(widget).__name__)
    widget.setProperty(PROPERTY, "true" if on else None)
    style = widget.style()
    style.unpolish(widget)
    style.polish(widget)
    widget.update()


def mark_required(label):
    """
    Description:
        Adds the required marker, a "*" in the accent color, at the end of the
        help line of a card whose one field is required.

    Passed arguments:
        label (QLabel): The help line, the first item of the card. Its text is
            plain text.

    Returned objects:
        None

    Notes:
        Call it once for a label. A card with several fields puts the marker
        after the label of each field that is required instead.
    """

    label.setTextFormat(Qt.RichText)
    label.setText(
        '%s <b><font color="%s">*</font></b>'
        % (escape(label.text(), quote=False), TOKENS["accent"]))


def set_cards(widgets, on=True):
    """Shows each group box of a list as a card (see set_card)."""
    for widget in widgets:
        set_card(widget, on)


def top_level_group_boxes(widget):
    """
    Description:
        Finds the group boxes of a section widget that are not inside another
        group box. A section widget (for example the Abstract widget) wraps its
        group box, and that group box is the card.
    Passed arguments:
        widget (QWidget): The section widget.
    Returned objects:
        list of QGroupBox: The outermost group boxes, in the order Qt finds
            them. The widget itself, if it is a group box.
    """
    if isinstance(widget, QGroupBox):
        return [widget]
    outermost = []
    for box in widget.findChildren(QGroupBox):
        parent = box.parentWidget()
        while parent is not None and parent is not widget:
            if isinstance(parent, QGroupBox):
                break
            parent = parent.parentWidget()
        else:
            outermost.append(box)
    return outermost
