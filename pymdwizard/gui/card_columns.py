#!/usr/bin/env python
# -*- coding: utf8 -*-
"""
The MetadataWizard (pymdwizard) software was developed by the U.S. Geological
Survey Fort Collins Science Center.

License:            CC0 1.0 Universal
                    https://creativecommons.org/publicdomain/zero/1.0/

PURPOSE
------------------------------------------------------------------------------
A container that holds the cards of a page (the group boxes of its sections)
in one column when the page is narrow and in two columns when it is wide.

SCRIPT DEPENDENCIES
------------------------------------------------------------------------------
    This script is part of the pymdwizard package and is not intended to be
    used independently.  All pymdwizard package requirements are needed.
    See imports section for external packages used in this script as well as
    inter-package dependencies

NOTES
------------------------------------------------------------------------------
Cards are moved between the columns and never recreated, so their widgets, their
values and their object names are untouched, and nothing is cleared when the
window is resized.

The cards stay in page order. In two columns the first cards fill the left
column and the rest fill the right, split where the two columns are closest in
height. Reading order and the Tab order are therefore the page order in both
layouts. (The first sketch put each card in the shorter column, which mixes up
the order.)

The container switches to two columns at TWO_COLUMN_MIN pixels and back to one
column below TWO_COLUMN_MIN - HYSTERESIS. When the widest card has a minimum
width of more than half of TWO_COLUMN_MIN, the threshold is raised to two of
those cards side by side, so no card is squeezed below its minimum width.
The gap keeps the layout from flipping
back and forth when the page height changes and a scroll bar appears or
disappears, which changes the width by about 15 pixels.

A card that is too wide for half the page (a card with tabs that hold a long
form) or too tall for one column (the citation) can be passed in full_width.
Those cards must be the first cards of the page, the last cards, or both. The
first ones sit above the columns and the last ones under them, and they span
the whole width, so the other cards still get two columns, and the page order
is the same in both layouts. They are left out of the threshold above.

The change is applied by a zero-delay timer, after the resize that asked for
it, because moving widgets while a resize is being handled can trigger another
resize.
"""

# Non-standard python libraries.
try:
    from PyQt5.QtCore import QEvent, Qt, QTimer
    from PyQt5.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget
except ImportError as err:
    raise ImportError(err, __file__)

# Custom import/libraries.
try:
    from pymdwizard.gui.styles import spacing
except ImportError as err:
    raise ImportError(err, __file__)

TWO_COLUMN_MIN = 1060
HYSTERESIS = 24
# Between cards, across and down.
GAP = spacing.CARD_GAP
# Space around the cards and the jump bar of a page: left, top, right, bottom.
PAGE_MARGINS = (spacing.PAGE_MARGIN,) * 4


def split_point(heights):
    """
    Description:
        Finds where to split a list of cards, in page order, into a left and
        a right column so the two columns are closest in height.

    Passed arguments:
        heights (list of int): The height of each card, in page order.

    Returned objects:
        int: The number of cards in the left column. At least 1 when there
            are two or more cards, so both columns have a card.
    """

    if len(heights) < 2:
        return len(heights)
    total = sum(heights)
    best_index, best_difference = 1, None
    left = 0
    for index in range(1, len(heights)):
        left += heights[index - 1]
        difference = abs(total - 2 * left)
        if best_difference is None or difference < best_difference:
            best_index, best_difference = index, difference
    return best_index


class CardColumns(QWidget):
    """
    Holds cards in one or two columns, depending on its width.

    Passed arguments:
        cards (list of QWidget): The cards, in page order.
        parent (QWidget, optional): The parent widget.
        two_column_min (int, optional): The width at which two columns start.
    """

    def __init__(self, cards, parent=None, two_column_min=TWO_COLUMN_MIN,
                 full_width=()):
        super().__init__(parent)
        self.setObjectName("card_columns")
        self.cards = list(cards)
        # Cards that span the whole width: the first cards of the page sit
        # above the columns and the last cards below them, so the page order
        # is the same in one column and in two.
        self.full_width = [card for card in self.cards if card in list(full_width)]
        first = 0
        while first < len(self.cards) and self.cards[first] in self.full_width:
            first += 1
        last = len(self.cards)
        while last > first and self.cards[last - 1] in self.full_width:
            last -= 1
        self.top_cards = self.cards[:first]
        self.flow_cards = self.cards[first:last]
        self.bottom_cards = self.cards[last:]
        if self.top_cards + self.bottom_cards != self.full_width:
            raise ValueError(
                "Full width cards must be the first or the last cards")
        self.two_column_min = two_column_min
        self.column_count = 0
        self._apply_scheduled = False

        page = QVBoxLayout(self)
        page.setContentsMargins(0, 0, 0, 0)
        page.setSpacing(GAP)
        # The full width cards at the top, one above the other, over the
        # columns.
        self.top = QWidget(self)
        top = QVBoxLayout(self.top)
        top.setContentsMargins(0, 0, 0, 0)
        top.setSpacing(GAP)
        for card in self.top_cards:
            top.addWidget(card)
        page.addWidget(self.top)
        self.top.setVisible(bool(self.top_cards))
        self.flow = QWidget(self)
        row = QHBoxLayout(self.flow)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(GAP)
        page.addWidget(self.flow)
        self.columns = []
        for _ in range(2):
            column = QWidget(self.flow)
            layout = QVBoxLayout(column)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.setSpacing(GAP)
            row.addWidget(column, 1, Qt.AlignTop)
            self.columns.append(column)
        # The full width cards, one above the other, under the columns.
        self.bottom = QWidget(self)
        bottom = QVBoxLayout(self.bottom)
        bottom.setContentsMargins(0, 0, 0, 0)
        bottom.setSpacing(GAP)
        for card in self.bottom_cards:
            bottom.addWidget(card)
        page.addWidget(self.bottom)
        self.bottom.setVisible(bool(self.bottom_cards))
        page.addStretch(1)

        self.set_columns(1)

    # -- the layout -------------------------------------------------------
    def set_columns(self, count):
        """
        Description:
            Arranges the cards in one or two columns.

        Passed arguments:
            count (int): 1 or 2.

        Returned objects:
            None

        Notes:
            Does nothing if the cards are already arranged that way.
        """

        if count not in (1, 2):
            raise ValueError("A page has one or two columns, not %r" % (count,))
        if count == self.column_count:
            return
        self.column_count = count

        for column in self.columns:
            layout = column.layout()
            while layout.count():
                layout.takeAt(0)    # the card stays alive, a child of column

        flow = self.flow_cards
        if count == 1:
            groups = [flow, []]
        else:
            point = split_point([card.sizeHint().height() for card in flow])
            groups = [flow[:point], flow[point:]]

        for column, group in zip(self.columns, groups):
            for card in group:
                column.layout().addWidget(card)
            column.layout().addStretch(1)
        self.columns[1].setVisible(count == 2)

    def cards_in_column(self, index):
        """The cards in a column (0 left, 1 right), in page order. The full
        width cards are in neither column."""
        layout = self.columns[index].layout()
        return [
            layout.itemAt(i).widget()
            for i in range(layout.count())
            if layout.itemAt(i).widget() is not None
        ]

    # -- following the width ------------------------------------------------
    def wanted_columns(self):
        """
        The number of columns the current width calls for. Two from
        two_column_threshold(); back to one only below that minus HYSTERESIS.
        """
        threshold = self.two_column_threshold()
        if self.width() >= threshold:
            return 2
        if self.column_count == 2 and self.width() >= threshold - HYSTERESIS:
            return 2
        return 1

    def two_column_threshold(self):
        """
        The width at which two columns start: two_column_min, or more when
        the widest card could not fit in half the width. A card is never
        squeezed below its minimum width, which would make the page scroll
        sideways, so a page with a wide card stays in one column until the
        window is wide enough for two columns of that card.
        """
        widest = max(
            (
                max(card.minimumSizeHint().width(), card.minimumWidth())
                for card in self.flow_cards     # full width cards span both
                if not card.isHidden()
            ),
            default=0,
        )
        return max(self.two_column_min, 2 * widest + GAP)

    def _schedule_apply(self):
        if self.wanted_columns() != self.column_count and not self._apply_scheduled:
            self._apply_scheduled = True
            QTimer.singleShot(0, self._apply)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._schedule_apply()

    def event(self, event):
        # A card can get wider or narrower without the container being resized
        # (a card shown or hidden, text added to a card).
        handled = super().event(event)
        if event.type() == QEvent.LayoutRequest:
            self._schedule_apply()
        return handled

    def _apply(self):
        self._apply_scheduled = False
        self.set_columns(self.wanted_columns())
