#!/usr/bin/env python
# -*- coding: utf8 -*-
"""
The MetadataWizard (pymdwizard) software was developed by the U.S. Geological
Survey Fort Collins Science Center.

License:            CC0 1.0 Universal
                    https://creativecommons.org/publicdomain/zero/1.0/

PURPOSE
------------------------------------------------------------------------------
The spacing of the redesigned pages, in pixels, in one place, and tidy_card,
which applies it inside a card.

    tidy_card(group_box)     space the label, help and field of each field
                             in a card, and the fields from each other

NOTES
------------------------------------------------------------------------------
The values are on a 4 px grid and come from the approved Metadata Reference
mockup. light.qss uses the card values through build_stylesheet ($card_pad_*,
$card_title_*), card_columns uses PAGE_MARGIN and CARD_GAP, and the contact
form uses the grid values.

A card's .ui file puts its labels, help lines and fields side by side in one
layout with one spacing, so a label sat as far from its own field as from the
field above it. Qt Designer cannot give one layout different gaps, so
tidy_card does it after the .ui file is loaded: each label, the help line
under it and its field go into one container with the small gaps inside, and
the card's layout keeps one gap between containers. A hidden field hides its
whole container, and Qt leaves out the gap of a hidden widget, so nothing
leaves a hole. tidy_card is used on the redesigned pages only; the other pages
keep their insides until they are redesigned.
"""

# Non-standard python libraries.
try:
    from PyQt5 import sip
    from PyQt5.QtGui import QFont, QFontMetrics, QGuiApplication
    from PyQt5.QtWidgets import (
        QFrame, QGroupBox, QLabel, QRadioButton, QVBoxLayout, QWidget,
    )
except ImportError as err:
    raise ImportError(err, __file__)

# The page.
PAGE_MARGIN = 16                # around the cards and the page header
CARD_GAP = 16                   # between cards

# A card.
CARD_PAD_SIDE = 20              # left and right
CARD_PAD_TOP = 18               # above the title
CARD_PAD_BOTTOM = 20
TITLE_TO_HELP = 4               # card title to the card's help line
# The style draws a group box title 4 px inside its box, so the box is moved
# left by that much to line the title text up with the content (measured).
TITLE_TEXT_INSET = 4
TITLE_TO_CONTENT = 12           # card title to the content, with no help line
HELP_TO_CONTENT = 16            # the card's help line to the content

# A field: a bold label, an optional help line, then the field.
LABEL_TO_FIELD = 4
LABEL_TO_HELP = 2
HELP_TO_FIELD = 6
BETWEEN_FIELDS = 16
BETWEEN_CHOICES = 8             # radio buttons in a list
CHOICE_TO_INDENT = 4            # a radio button to the fields indented under it

# A grid of fields (the contact form).
GRID_COLUMN_GAP = 16
GRID_ROW_GAP = 14

# A subheading in a card ("Mailing address"), with a divider above it.
DIVIDER_ABOVE = 12              # the fields above to the divider
SUBHEAD_ABOVE = 12              # the divider to the subheading
SUBHEAD_BELOW = 10              # the subheading to the first field

# Object name of the containers tidy_card makes; a second call leaves them.
GROUP_NAME = "card_field_group"


def card_title_height(point_size, family=None):
    """
    Description:
        The height of a card title (bold, point_size) in pixels.

    Passed arguments:
        point_size (float): The title's point size.
        family (str, optional): The font family; the application's if None.

    Returned objects:
        int: The line height.

    Notes:
        With no application yet (a stylesheet built before QApplication), the
        height is estimated from the point size at 96 dpi.
    """

    if QGuiApplication.instance() is None:
        return int(round(point_size * 96 / 72 * 1.25))
    font = QFont(QGuiApplication.font())
    if family:
        font.setFamily(family)
    font.setPointSizeF(point_size)
    font.setBold(True)
    return QFontMetrics(font).height()


def stylesheet_values(title_point_size, family=None):
    """
    Description:
        The card spacing for light.qss, as build_stylesheet fills it in.

    Passed arguments:
        title_point_size (float): The card title's point size.
        family (str, optional): The font family.

    Returned objects:
        dict: card_pad_side, card_pad_top (the space above the content: the
            top padding, the title and the gap to the help line),
            card_pad_bottom, card_title_left and card_title_top.
    """

    title = card_title_height(title_point_size, family)
    return {
        "card_pad_side": CARD_PAD_SIDE,
        "card_pad_top": CARD_PAD_TOP + title + TITLE_TO_HELP,
        "card_pad_bottom": CARD_PAD_BOTTOM,
        "card_title_left": CARD_PAD_SIDE - TITLE_TEXT_INSET,
        "card_title_top": CARD_PAD_TOP,
    }


def _kind(widget):
    """What a widget is in a card: label, help, choice, indent, option or
    other."""
    if isinstance(widget, QLabel):
        cls = widget.property("class")
        if cls == "bold":
            return "label"
        if cls in ("muted", "italic"):
            return "help"
        return "other"
    if isinstance(widget, QRadioButton):
        return "choice"
    if isinstance(widget, QFrame) and widget.property("optionrow") == "true":
        return "option"
    if isinstance(widget, QFrame) and widget.property("indent") == "true":
        return "indent"
    return "other"


def _groups(entries):
    """
    Splits the card's items into groups. entries: (alignment or layout,
    widget or None, kind). Returns a list of (kind of group, [entries]).
      field:   a label, then a help line and one other item, if they follow
      help:    a help line on its own (the card's help line when first)
      choices: radio buttons, each with the indent under it
      options: option rows (make_option_rows), which touch
      other:   anything else, on its own
    """

    groups = []
    index = 0
    while index < len(entries):
        entry = entries[index]
        kind = entry[2]
        if kind == "label":
            group = [entry]
            index += 1
            if index < len(entries) and entries[index][2] == "help":
                group.append(entries[index])
                index += 1
            if index < len(entries) and entries[index][2] in ("other", "indent"):
                group.append(entries[index])
                index += 1
            groups.append(("field", group))
        elif kind in ("choice", "indent") and (
            kind == "choice" or (groups and groups[-1][0] == "choices")
        ):
            if groups and groups[-1][0] == "choices":
                groups[-1][1].append(entry)
            else:
                groups.append(("choices", [entry]))
            index += 1
        elif kind == "option":
            if groups and groups[-1][0] == "options":
                groups[-1][1].append(entry)
            else:
                groups.append(("options", [entry]))
            index += 1
        else:
            groups.append((kind if kind == "help" else "other", [entry]))
            index += 1
    return groups


def _inner_gap(group_kind, before, after):
    """The gap between two neighbours inside a group."""
    if group_kind == "field":
        if before == "label":
            return LABEL_TO_HELP if after == "help" else LABEL_TO_FIELD
        return HELP_TO_FIELD
    if group_kind == "choices":
        return CHOICE_TO_INDENT if after == "indent" else BETWEEN_CHOICES
    return 0


def _layout_kind(layout):
    """A label row (a bold label first, then a "*") counts as a label."""
    for index in range(layout.count()):
        widget = layout.itemAt(index).widget()
        if widget is not None:
            return "label" if _kind(widget) == "label" else "other"
    return "other"


def _is_field_container(widget):
    """A plain widget that holds one field, named help_<element> so the
    right-click help finds it (a group box is a card or a box of its own)."""
    return (
        not isinstance(widget, QGroupBox)
        and widget.objectName().startswith("help_")
        and isinstance(widget.layout(), QVBoxLayout)
    )


def _take_entries(layout):
    """Empties a layout. Returns (entries, stretch_at_end); spacer items are
    dropped, a stretch at the end is remembered.

    An entry is (alignment, widget, kind) for a widget and (layout, None,
    kind) for a layout. A widget's old layout item is deleted at once: Qt
    tells only the first live item of a widget when the widget's size
    changes, so a new item added while the old one lives keeps a cached
    height-for-width that never updates (a form shown or hidden later left
    the card at its old height until the window was resized)."""
    entries = []
    stretch_at_end = False
    while layout.count():
        item = layout.takeAt(0)
        widget = item.widget()
        if widget is not None:
            entries.append((item.alignment(), widget, _kind(widget)))
            sip.delete(item)
        elif item.layout() is not None:
            entries.append((item.layout(), None, _layout_kind(item.layout())))
        else:
            stretch_at_end = not layout.count()
    return entries, stretch_at_end


def _add_members(layout, group_kind, members):
    """Adds the members of a group to a layout with the gaps between them."""
    previous = None
    for placement, widget, kind in members:
        if previous is not None:
            layout.addSpacing(_inner_gap(group_kind, previous, kind))
        if widget is not None:
            layout.addWidget(widget, 0, placement)
        else:
            layout.addLayout(placement)
        previous = kind


def _tidy_field_container(widget):
    """Spaces the label, help line and field inside a help_ container."""
    layout = widget.layout()
    entries, stretch_at_end = _take_entries(layout)
    layout.setSpacing(0)
    for number, (group_kind, members) in enumerate(_groups(entries)):
        if number:
            layout.addSpacing(BETWEEN_FIELDS)
        _add_members(layout, group_kind, members)
    if stretch_at_end:
        layout.addStretch(1)


def tidy_container(widget):
    """
    Description:
        Spaces the label, help line and field inside one container, as
        tidy_card does for the help_ containers of a card.

    Passed arguments:
        widget (QWidget): A container with a QVBoxLayout. Its items are a
            label (a bold QLabel, or a QHBoxLayout that starts with one), an
            optional help line and the field, or more fields.

    Returned objects:
        None

    Notes:
        For a form whose fields sit in rows of a grid, so tidy_card cannot
        reach them. Call it once for each container, after the container has
        its widgets.
    """

    _tidy_field_container(widget)


def tidy_card(card):
    """
    Description:
        Spaces the content of a card as the redesign does (see NOTES).

    Passed arguments:
        card (QGroupBox): The card. Its layout must be a QVBoxLayout.

    Returned objects:
        None

    Workflow:
        1. Takes the card layout's items in order (spacer items are dropped:
           the gaps replace them; a stretch at the end is kept). A label row
           (bold label and "*") counts as a label.
        2. Spaces the inside of each help_ field container the same way.
        3. Groups the items (_groups) and puts each group of more than one
           item into a container with the gaps inside it.
        4. Puts the groups back with BETWEEN_FIELDS between them, which is
           also HELP_TO_CONTENT after the card's help line. With no help
           line or option row first, the top margin makes TITLE_TO_CONTENT
           below the title.

    Notes:
        The widgets keep their object names and stay descendants of the
        card, so findChild and the XML code still find them. Calling it again
        on a card it has tidied does nothing.
    """

    layout = card.layout()
    if not isinstance(layout, QVBoxLayout) or card.property("tidy") == "true":
        return
    card.setProperty("tidy", "true")

    entries, stretch_at_end = _take_entries(layout)
    for _placement, widget, _kind_of in entries:
        if widget is not None and _is_field_container(widget):
            _tidy_field_container(widget)

    layout.setSpacing(BETWEEN_FIELDS)
    groups = _groups(entries)
    margins = layout.contentsMargins()
    # A help line first is TITLE_TO_HELP below the title (the card padding);
    # option rows have their own padding above their title.
    first = groups[0][0] if groups else None
    top = 0 if first in ("help", "options") else TITLE_TO_CONTENT - TITLE_TO_HELP
    layout.setContentsMargins(margins.left(), top, margins.right(),
                              margins.bottom())

    for group_kind, members in groups:
        if len(members) == 1 and group_kind != "options":
            _add_members(layout, group_kind, members)
        else:
            box = QWidget(card)
            box.setObjectName(GROUP_NAME)
            inner = QVBoxLayout(box)
            inner.setContentsMargins(0, 0, 0, 0)
            inner.setSpacing(0)
            _add_members(inner, group_kind, members)
            layout.addWidget(box)
    if stretch_at_end:
        layout.addStretch(1)
