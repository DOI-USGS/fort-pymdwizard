#!/usr/bin/env python
# -*- coding: utf8 -*-
"""
The MetadataWizard (pymdwizard) software was developed by the U.S. Geological
Survey Fort Collins Science Center.
License:            CC0 1.0 Universal
                    https://creativecommons.org/publicdomain/zero/1.0/

PURPOSE
------------------------------------------------------------------------------
Lay out the header of a section page the same way on every page: the title and
the intro line on the left, "* Required" at the top right.

SCRIPT DEPENDENCIES
------------------------------------------------------------------------------
    This script is part of the pymdwizard package and is not intended to be
    used independently.  All pymdwizard package requirements are needed.
    See imports section for external packages used in this script as well as
    inter-package dependencies

NOTES
------------------------------------------------------------------------------
Each page's .ui file built its header with its own margins and containers, so
the title and the legend sat a few pixels apart from page to page, and on one
page the "*" label stretched and left a gap before "Required". tidy_page sets
the margins here, after the .ui file is loaded, so the pages cannot drift
apart again. The widgets keep their object names: page_title, label_5 (the
intro), label_4 ("*") and label_3 ("Required").
"""

# Non-standard python libraries.
try:
    from PyQt5.QtCore import Qt
    from PyQt5.QtWidgets import QSizePolicy
except ImportError as err:
    raise ImportError(err, __file__)

# Custom import/libraries.
try:
    from pymdwizard.gui.card_columns import PAGE_MARGINS
except ImportError as err:
    raise ImportError(err, __file__)

# Space around the header text: left and right match the cards below it.
HEADER_MARGINS = (PAGE_MARGINS[0], PAGE_MARGINS[1], PAGE_MARGINS[2], 4)
# Space between "*" and "Required".
LEGEND_SPACING = 4
# Space between the title and the intro line, as between a card title and its
# help line.
TITLE_SPACING = 4


def tidy_page(container, page):
    """
    Description:
        Gives a section page the same outer margins and header layout as the
        other pages.

    Passed arguments:
        container (QWidget): The widget of the sidebar's page stack that holds
            the section (for example page_idinfo in MetadataRoot.ui).
        page (QWidget): The section widget. Its ui must have page_title,
            label_4 and label_3.

    Returned objects:
        None

    Notes:
        The page's own top layout gets no margins, so the header and the
        cards below it are placed only by HEADER_MARGINS and PAGE_MARGINS.
    """
    if container.layout() is not None:
        container.layout().setContentsMargins(0, 0, 0, 0)
    page.layout().setContentsMargins(0, 0, 0, 0)

    ui = page.ui
    header = ui.page_title.parentWidget()
    header.layout().setContentsMargins(*HEADER_MARGINS)
    # The header is exactly as tall as its text, so no page can hand it
    # spare height that would push the title and the intro apart.
    header.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
    text = ui.header_text
    text.setSpacing(TITLE_SPACING)
    text.setContentsMargins(0, 0, 0, 0)
    text.setAlignment(Qt.AlignTop)
    for label in (ui.page_title, ui.label_5):
        policy = QSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        policy.setHeightForWidth(label.wordWrap())
        label.setSizePolicy(policy)
        label.setMinimumSize(0, 0)
        label.setMargin(0)
        label.setIndent(0)
        # A label centers its text in its height by default, and the height
        # differs from page to page, so the text is pinned to the top.
        label.setAlignment(Qt.AlignLeft | Qt.AlignTop)

    # The legend: two labels as wide as their text, 4 px apart.
    star, legend = ui.label_4, ui.label_3
    for label in (star, legend):
        label.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        label.setMinimumSize(0, 0)
    holder = star.parentWidget()
    if holder is not header:
        holder.setMinimumSize(0, 0)
        holder.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        holder.layout().setContentsMargins(0, 0, 0, 0)
    row = _layout_holding(holder.layout() if holder is not header else header.layout(), star)
    if row is not None:
        row.setSpacing(LEGEND_SPACING)
        row.setContentsMargins(0, 0, 0, 0)


def _layout_holding(layout, widget):
    """The layout, at any depth below layout, that has widget as a direct item."""
    if layout is None:
        return None
    for index in range(layout.count()):
        item = layout.itemAt(index)
        if item.widget() is widget:
            return layout
        found = _layout_holding(item.layout(), widget)
        if found is not None:
            return found
    return None
