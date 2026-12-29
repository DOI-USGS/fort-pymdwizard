#!/usr/bin/env python
# -*- coding: utf8 -*-
"""
The MetadataWizard (pymdwizard) software was developed by the U.S. Geological
Survey Fort Collins Science Center.

License:            CC0 1.0 Universal
                    https://creativecommons.org/publicdomain/zero/1.0/

PURPOSE
------------------------------------------------------------------------------
The jump bar: a row of buttons at the top of a long page, one per card, that
scrolls the page to that card and shows which card is in view.

    FlowLayout   lays buttons out in a row and wraps them onto more rows
    JumpBar      the bar, for a QScrollArea and a list of (label, card) pairs

SCRIPT DEPENDENCIES
------------------------------------------------------------------------------
    This script is part of the pymdwizard package and is not intended to be
    used independently.  All pymdwizard package requirements are needed.
    See imports section for external packages used in this script as well as
    inter-package dependencies

NOTES
------------------------------------------------------------------------------
The jump bar hides and moves nothing on the page. It only scrolls.

The bar is shown only when it helps: the page has more than three visible
cards and its content is at least 1.5 times as tall as the visible area. Showing
the bar makes the visible area shorter, which raises the ratio, and hiding it
does the opposite. A page whose ratio is between the two values therefore keeps
whichever state it is in, and the bar does not flicker at the threshold.

The buttons are in a FlowLayout, so on a narrow window they wrap onto more rows
and the bar never needs more width than its widest button. A row of buttons in
a plain horizontal layout made the window of the first prototype 1463 px wide.

The card in view is the one whose top is the lowest that is still at or above
the top of the visible area (plus a small tolerance). That works with two
columns, where the tops of the cards are not in page order; two cards with the
same top give the earlier one. At the end of the scroll range the last card is
shown. The check is delayed by 50 ms so scrolling stays smooth.

After a click the clicked button stays highlighted until the user scrolls
somewhere else, even when the page cannot scroll far enough to put the last
cards at the top.
"""

# Non-standard python libraries.
try:
    from PyQt5.QtCore import QPoint, QRect, QSize, Qt, QTimer
    from PyQt5.QtWidgets import (
        QButtonGroup, QLayout, QSizePolicy, QToolButton, QWidget,
    )
except ImportError as err:
    raise ImportError(err, __file__)

# Show the bar only with more cards than this ("more than three").
MIN_ENTRIES = 3
# The content must be at least this many times the height of the visible area.
MIN_CONTENT_RATIO = 1.5
# Space kept above a card after a jump, in pixels.
JUMP_MARGIN = 12
# A card counts as "at the top" when it is this close below the top, in pixels.
TOP_TOLERANCE = 40
# Wait before working out the card in view while scrolling, in milliseconds.
UPDATE_DELAY = 50


class FlowLayout(QLayout):
    """Lays widgets out left to right and wraps to a new row when out of room."""

    def __init__(self, parent=None, hspacing=8, vspacing=8):
        super().__init__(parent)
        self._items = []
        self._hspacing = hspacing
        self._vspacing = vspacing

    def addItem(self, item):
        self._items.append(item)

    def count(self):
        return len(self._items)

    def itemAt(self, index):
        return self._items[index] if 0 <= index < len(self._items) else None

    def takeAt(self, index):
        return self._items.pop(index) if 0 <= index < len(self._items) else None

    def expandingDirections(self):
        return Qt.Orientations()

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, width):
        return self._arrange(QRect(0, 0, width, 0), False)

    def setGeometry(self, rect):
        super().setGeometry(rect)
        self._arrange(rect, True)

    def sizeHint(self):
        return self.minimumSize()

    def minimumSize(self):
        """The widest button and the height of a row: the layout wraps."""
        size = QSize()
        for item in self._items:
            if not item.isEmpty():
                size = size.expandedTo(item.minimumSize())
        margins = self.contentsMargins()
        return size + QSize(
            margins.left() + margins.right(), margins.top() + margins.bottom()
        )

    def _arrange(self, rect, apply):
        """Places the items; returns the height they need in rect's width."""
        x, y, row_height = rect.x(), rect.y(), 0
        for item in self._items:
            if item.isEmpty():          # a hidden widget takes no room
                continue
            hint = item.sizeHint()
            if x + hint.width() > rect.right() + 1 and row_height > 0:
                x = rect.x()
                y += row_height + self._vspacing
                row_height = 0
            if apply:
                item.setGeometry(QRect(QPoint(x, y), hint))
            x += hint.width() + self._hspacing
            row_height = max(row_height, hint.height())
        return y + row_height - rect.y()


class JumpBar(QWidget):
    """
    A row of buttons that scrolls a page to one of its cards.

    Passed arguments:
        scroll_area (QScrollArea): The page's scroll area.
        entries (list of (str, QWidget)): The label and the card of each
            button, in page order.
        parent (QWidget, optional): The parent widget.

    Notes:
        Call refresh() after a card is shown or hidden.
    """

    def __init__(self, scroll_area, entries, parent=None):
        super().__init__(parent)
        self.setObjectName("jump_bar")
        self.setAccessibleName("Jump to a card")
        self.scroll_area = scroll_area
        self.entries = list(entries)
        self._pinned = None             # (index, scroll value) after a click

        # The bar needs exactly the height of its rows at its width. Without
        # this, a parent layout takes the size hint (every button in its own
        # row) and gives the bar a share of the spare height.
        # (A stacked widget between the bar and the window does not pass a
        # height for width on, so the size hint is made to match the width too.)
        policy = QSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        policy.setHeightForWidth(True)
        self.setSizePolicy(policy)
        self._hint_height = -1

        layout = FlowLayout(self, 8, 8)
        layout.setContentsMargins(0, 0, 0, 0)
        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        self.buttons = []
        for index, (label, _card) in enumerate(self.entries):
            button = QToolButton(self)
            button.setText(label)
            button.setCheckable(True)
            button.setAccessibleName("Go to " + label)
            button.setProperty("class", "jump")
            button.clicked.connect(lambda _checked=False, i=index: self.jump_to(i))
            self.group.addButton(button, index)
            self.buttons.append(button)
            layout.addWidget(button)

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(UPDATE_DELAY)
        self._timer.timeout.connect(self.update_current)

        bar = self.scroll_area.verticalScrollBar()
        bar.valueChanged.connect(self._timer.start)
        bar.rangeChanged.connect(lambda _minimum, _maximum: self.update_visibility())
        self.refresh()

    # -- size ----------------------------------------------------------------
    def sizeHint(self):
        """The widest button, and the height the rows need at the current width."""
        layout = self.layout()
        width = max(self.width(), layout.minimumSize().width())
        return QSize(layout.minimumSize().width(), self.heightForWidth(width))

    def minimumSizeHint(self):
        return self.sizeHint()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        height = self.sizeHint().height()
        if height != self._hint_height:
            self._hint_height = height
            self.updateGeometry()

    # -- which entries count -------------------------------------------------
    def _content(self):
        return self.scroll_area.widget()

    def visible_entries(self):
        """The indexes of the entries whose card is visible, in page order."""
        content = self._content()
        return [
            index
            for index, (_label, card) in enumerate(self.entries)
            if card.isVisibleTo(content)
        ]

    def refresh(self):
        """Hides the buttons of hidden cards and re-checks the bar."""
        shown = set(self.visible_entries())
        for index, button in enumerate(self.buttons):
            button.setVisible(index in shown)
        self.updateGeometry()
        self.update_visibility()
        self.update_current()

    # -- showing the bar only when it helps -----------------------------------
    def needs_a_bar(self):
        """
        Whether the page is long enough: its content is at least
        MIN_CONTENT_RATIO times the height of the visible area.
        """
        bar = self.scroll_area.verticalScrollBar()
        page = bar.pageStep()
        if page <= 0:
            return False
        content = bar.maximum() + page
        return content >= MIN_CONTENT_RATIO * page

    def update_visibility(self):
        """Shows the bar for a long page with more than three visible cards."""
        self.setVisible(
            len(self.visible_entries()) > MIN_ENTRIES and self.needs_a_bar()
        )

    # -- scrolling ---------------------------------------------------------
    def _top(self, card):
        return card.mapTo(self._content(), QPoint(0, 0)).y()

    def jump_to(self, index):
        """Scrolls the page so that a card is at the top, and highlights it."""
        card = self.entries[index][1]
        bar = self.scroll_area.verticalScrollBar()
        bar.setValue(max(0, self._top(card) - JUMP_MARGIN))
        self.buttons[index].setChecked(True)
        self._pinned = (index, bar.value())

    def update_current(self):
        """Highlights the button of the card in view."""
        indexes = self.visible_entries()
        if not indexes:
            return
        bar = self.scroll_area.verticalScrollBar()
        value = bar.value()

        # Right after a click the clicked card stays highlighted.
        if self._pinned is not None:
            if self._pinned[1] == value:
                return
            self._pinned = None

        if bar.maximum() > 0 and value >= bar.maximum():
            current = indexes[-1]
        else:
            above = [
                (self._top(self.entries[i][1]), i)
                for i in indexes
                if self._top(self.entries[i][1]) - TOP_TOLERANCE <= value
            ]
            # The lowest top wins; with equal tops (two columns) the earlier card.
            current = (
                max(above, key=lambda pair: (pair[0], -pair[1]))[1]
                if above
                else indexes[0]
            )
        self.buttons[current].setChecked(True)

    def current_index(self):
        """The index of the highlighted entry, or -1 if there is none."""
        return self.group.checkedId()


def _holds(item, widget):
    """Whether a layout item is the widget, or a layout that holds it."""
    if item.widget() is widget:
        return True
    layout = item.layout()
    return layout is not None and any(
        _holds(layout.itemAt(i), widget) for i in range(layout.count())
    )


def add_jump_bar(page_layout, scroll_area, entries, parent=None, margins=None):
    """
    Description:
        Puts a jump bar in a page's layout, directly above the item that holds
        the scroll area, so the bar does not scroll away.
    Passed arguments:
        page_layout (QBoxLayout): The page's top vertical layout.
        scroll_area (QScrollArea): The page's scroll area, in page_layout or in
            a layout inside it.
        entries (list of (str, QWidget)): The label and card of each button.
        parent (QWidget, optional): The parent widget of the bar.
        margins (tuple of int, optional): left, top, right and bottom space
            around the bar.
    Returned objects:
        JumpBar: The bar.
    """
    bar = JumpBar(scroll_area, entries, parent=parent)
    if margins is not None:
        bar.setContentsMargins(*margins)
    for index in range(page_layout.count()):
        if _holds(page_layout.itemAt(index), scroll_area):
            page_layout.insertWidget(index, bar)
            return bar
    raise ValueError("The scroll area is not in the page layout")
