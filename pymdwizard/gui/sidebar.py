#!/usr/bin/env python
# -*- coding: utf8 -*-
"""
The MetadataWizard (pymdwizard) software was developed by the U.S. Geological
Survey Fort Collins Science Center.

License:            CC0 1.0 Universal
                    https://creativecommons.org/publicdomain/zero/1.0/

PURPOSE
------------------------------------------------------------------------------
The section sidebar: a list of the sections of a record (Identification, Data
Quality, ...) down the left of the window, with the problems found by
validation shown on each entry.

    Sidebar        the list of sections
    SidebarPanel   the list under a header with the name of the application
                   and the metadata standard in use

SCRIPT DEPENDENCIES
------------------------------------------------------------------------------
    This script is part of the pymdwizard package and is not intended to be
    used independently.  All pymdwizard package requirements are needed.
    See imports section for external packages used in this script as well as
    inter-package dependencies

NOTES
------------------------------------------------------------------------------
The list is a QListWidget, so selection and the arrow keys work as they do in
any list, and a hidden entry is skipped by the arrow keys. Each row is painted
by SidebarDelegate: an icon, the name, and on the right a check mark (no
problems) or a pill with the number of errors and a pill with the number of
warnings. The status never relies on color alone: a pill carries a count and a
check mark is a shape. The accessible name of an entry includes its status,
for example "Identification, 1 error".

Entries are in the order of the pages of the stacked widget in MetadataRoot, so
an entry's row is the page index.

Sidebar.section_requested is emitted only when the user selects an entry (a
click or the arrow keys). Sidebar.select is for the program and does not emit
it, so MetadataRoot can keep the selection in step with switch_section without
a loop.
"""

# Standard python libraries.
# (none)

# Non-standard python libraries.
try:
    from PyQt5.QtCore import QPoint, QRectF, QSize, Qt, pyqtSignal
    from PyQt5.QtGui import QColor, QFont, QFontMetrics, QPainter, QPen
    from PyQt5.QtWidgets import (
        QAbstractItemView,
        QLabel,
        QListWidget,
        QListWidgetItem,
        QStyle,
        QStyledItemDelegate,
        QVBoxLayout,
        QWidget,
    )
except ImportError as err:
    raise ImportError(err, __file__)

# Custom import/libraries.
try:
    from pymdwizard.gui.styles import icons
    from pymdwizard.gui.styles.tokens import TOKENS
except ImportError as err:
    raise ImportError(err, __file__)

# (name, icon) of each section, in page order.
SECTIONS = [
    ("Identification", "tag"),
    ("Data Quality", "shield-check"),
    ("Spatial", "map"),
    ("Entity and Attribute", "table"),
    ("Distribution", "share-2"),
    ("Metadata Reference", "info"),
]

# The panel is as wide as "Entity and Attribute", bold, needs next to a pill.
SIDEBAR_WIDTH = 284

STATUS_ROLE = Qt.UserRole + 1
ICON_ROLE = Qt.UserRole + 2

ROW_MIN_HEIGHT = 46
ICON_SIZE = 20
PILL_HEIGHT = 20
PILL_MIN_WIDTH = 24
PILL_GAP = 6


def pill_rects(row_rect, status, font):
    """
    Description:
        Works out where the error pill and the warning pill of a row are
        painted. The delegate and the tests both use it.

    Passed arguments:
        row_rect (QRectF): The inner rectangle of the row (inside its margin).
        status (tuple): (errors, warnings), or None if validation has not run
            (or (0, 0) for no problems).
        font (QFont): The font of the pills.

    Returned objects:
        dict: "errors" and "warnings" map to a QRectF, for each of the two
            that has a count above zero, the error pill at the right edge and
            the warning pill to its left.
    """

    rects = {}
    if not status:
        return rects
    errors, warnings = status
    metrics = QFontMetrics(font)
    right = row_rect.right() - 12
    for kind, count in (("errors", errors), ("warnings", warnings)):
        if not count:
            continue
        width = max(PILL_MIN_WIDTH, metrics.horizontalAdvance(str(count)) + 14)
        rects[kind] = QRectF(
            right - width,
            row_rect.center().y() - PILL_HEIGHT / 2,
            width,
            PILL_HEIGHT,
        )
        right -= width + PILL_GAP
    return rects


def spoken_status(name, status):
    """
    Description:
        Words for a screen reader: the name of the section and its status.

    Passed arguments:
        name (str): The section name, such as "Identification".
        status (tuple): (errors, warnings), or None if validation has not run.

    Returned objects:
        str: "Identification", "Identification, no problems",
            "Identification, 1 error" or "Identification, 2 errors, 1 warning".
    """

    if status is None:
        return name
    errors, warnings = status
    parts = []
    if errors:
        parts.append("%d error%s" % (errors, "" if errors == 1 else "s"))
    if warnings:
        parts.append("%d warning%s" % (warnings, "" if warnings == 1 else "s"))
    return ", ".join([name] + (parts or ["no problems"]))


class SidebarDelegate(QStyledItemDelegate):
    """Paints one row of the sidebar."""

    def sizeHint(self, option, index):
        height = max(ROW_MIN_HEIGHT, QFontMetrics(option.font).height() + 22)
        return QSize(option.rect.width(), height)

    def paint(self, painter, option, index):
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)

        row = QRectF(option.rect).adjusted(6, 2, -6, -2)
        selected = bool(option.state & QStyle.State_Selected)
        hover = bool(option.state & QStyle.State_MouseOver)
        focused = bool(option.state & QStyle.State_HasFocus)

        # Background, the accent bar of the selected entry, the focus outline.
        if selected or hover:
            painter.setPen(Qt.NoPen)
            painter.setBrush(
                QColor(TOKENS["sidebar_active_bg" if selected else "sidebar_hover"])
            )
            painter.drawRoundedRect(row, 8, 8)
        if selected:
            painter.setBrush(QColor(TOKENS["sidebar_accent"]))
            painter.drawRoundedRect(
                QRectF(row.left(), row.top() + 9, 4, row.height() - 18), 2, 2
            )
        if focused:
            painter.setBrush(Qt.NoBrush)
            painter.setPen(QPen(QColor(TOKENS["sidebar_accent"]), 2))
            painter.drawRoundedRect(row.adjusted(1, 1, -1, -1), 8, 8)

        # Icon and name.
        color = TOKENS["surface"] if selected else TOKENS["sidebar_text"]
        pixmap = icons.load_pixmap(index.data(ICON_ROLE), color, ICON_SIZE)
        painter.drawPixmap(
            int(row.left() + 16), int(row.center().y() - ICON_SIZE / 2), pixmap
        )

        font = QFont(option.font)
        font.setBold(selected)
        status = index.data(STATUS_ROLE)
        badge_font = QFont(option.font)
        badge_font.setBold(True)
        badge_font.setPointSizeF(max(badge_font.pointSizeF() - 1, 7))
        pills = pill_rects(row, status, badge_font)

        text_right = min(
            [rect.left() for rect in pills.values()]
            + [row.right() - 12 - 18]
        ) - 8
        text_rect = QRectF(row.left() + 48, row.top(), text_right - row.left() - 48, row.height())
        painter.setFont(font)
        painter.setPen(QColor(color))
        painter.drawText(
            text_rect,
            Qt.AlignVCenter | Qt.AlignLeft,
            QFontMetrics(font).elidedText(
                index.data(Qt.DisplayRole), Qt.ElideRight, int(text_rect.width())
            ),
        )

        # Status: a check mark for no problems, else a pill per kind.
        if status == (0, 0):
            check = icons.load_pixmap("check", TOKENS["sidebar_ok"], 18)
            painter.drawPixmap(
                int(row.right() - 12 - 18), int(row.center().y() - 9), check
            )
        painter.setFont(badge_font)
        for kind, rect in pills.items():
            errors = kind == "errors"
            painter.setPen(Qt.NoPen)
            painter.setBrush(QColor(TOKENS["error" if errors else "sidebar_warn"]))
            painter.drawRoundedRect(rect, PILL_HEIGHT / 2, PILL_HEIGHT / 2)
            painter.setPen(
                QColor(TOKENS["on_accent" if errors else "sidebar_warn_text"])
            )
            painter.drawText(rect, Qt.AlignCenter, str(status[0 if errors else 1]))

        painter.restore()


class Sidebar(QListWidget):
    """
    The list of sections.

    Signals:
        section_requested(int): The user selected the section with this index.
        context_menu_requested(int, QPoint): The user right-clicked the entry
            with this index, at this global position.
    """

    section_requested = pyqtSignal(int)
    context_menu_requested = pyqtSignal(int, QPoint)

    def __init__(self, parent=None, sections=None):
        super().__init__(parent)
        self.setObjectName("sidebar")
        self.setItemDelegate(SidebarDelegate(self))
        self.setMouseTracking(True)
        self.setFixedWidth(SIDEBAR_WIDTH)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setSelectionMode(QAbstractItemView.SingleSelection)
        self.setAccessibleName("Sections")
        self.setAccessibleDescription(
            "The sections of the record. Use the up and down arrow keys, "
            "or Ctrl and a number from 1 to 6."
        )
        # A right click is handled here (context_menu_requested), and not
        # passed on to the section that contains the sidebar.
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(self._on_context_menu)

        self._selecting = False
        for name, icon in sections or SECTIONS:
            item = QListWidgetItem(name)
            item.setData(ICON_ROLE, icon)
            item.setData(STATUS_ROLE, None)
            item.setData(Qt.AccessibleTextRole, name)
            self.addItem(item)
        self.currentRowChanged.connect(self._on_row_changed)

    # -- selection ------------------------------------------------------
    def _on_row_changed(self, row):
        if row >= 0 and not self._selecting:
            self.section_requested.emit(row)

    def select(self, index):
        """Selects an entry without emitting section_requested."""
        self._selecting = True
        try:
            self.setCurrentRow(index)
        finally:
            self._selecting = False

    def selected_index(self):
        """The index of the selected entry, or -1 if there is none."""
        return self.currentRow()

    # -- hiding an optional section ---------------------------------------
    def set_entry_visible(self, index, visible):
        """Shows or hides an entry. The arrow keys skip a hidden entry."""
        self.setRowHidden(index, not visible)

    def is_entry_visible(self, index):
        return not self.isRowHidden(index)

    # -- status -----------------------------------------------------------
    def set_status(self, index, errors, warnings):
        """
        Description:
            Shows the problems found on a page.

        Passed arguments:
            index (int): The entry.
            errors (int): The number of errors on its page.
            warnings (int): The number of warnings on its page.

        Notes:
            With no errors and no warnings the entry shows a check mark.
            The accessible name of the entry is updated.
        """

        item = self.item(index)
        status = (int(errors), int(warnings))
        item.setData(STATUS_ROLE, status)
        item.setData(Qt.AccessibleTextRole, spoken_status(item.text(), status))
        self.viewport().update()

    def clear_status(self):
        """Removes the status of every entry (before validation has run)."""
        for index in range(self.count()):
            item = self.item(index)
            item.setData(STATUS_ROLE, None)
            item.setData(Qt.AccessibleTextRole, item.text())
        self.viewport().update()

    def status(self, index):
        """(errors, warnings) of an entry, or None if validation has not run."""
        return self.item(index).data(STATUS_ROLE)

    def spoken_name(self, index):
        """The accessible name of an entry, with its status."""
        return self.item(index).data(Qt.AccessibleTextRole)

    # -- right click --------------------------------------------------------
    def _on_context_menu(self, position):
        item = self.itemAt(position)
        if item is not None:
            self.context_menu_requested.emit(
                self.row(item), self.viewport().mapToGlobal(position)
            )


class SidebarPanel(QWidget):
    """The sidebar under a header with the application name and the standard."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("sidebar_panel")
        # Needed for a plain QWidget to draw the background of its stylesheet.
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setFixedWidth(SIDEBAR_WIDTH)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.brand = QLabel("Metadata Wizard", self)
        self.brand.setObjectName("sidebar_brand")
        self.standard = QLabel("", self)
        self.standard.setObjectName("sidebar_standard")
        self.sidebar = Sidebar(self)
        layout.addWidget(self.brand)
        layout.addWidget(self.standard)
        layout.addWidget(self.sidebar, 1)

    def set_standard(self, text):
        """Sets the metadata standard shown under the application name."""
        self.standard.setText(text)
