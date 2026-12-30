#!/usr/bin/env python
# -*- coding: utf8 -*-
"""
The MetadataWizard (pymdwizard) software was developed by the U.S. Geological
Survey Fort Collins Science Center.

License:            CC0 1.0 Universal
                    https://creativecommons.org/publicdomain/zero/1.0/

PURPOSE
------------------------------------------------------------------------------
Provide a base class for items that can contain 0 to n elements.


NOTES
------------------------------------------------------------------------------
None
"""

# Non-standard python libraries.
try:
    from PyQt5.QtWidgets import (QWidget, QPlainTextEdit, QHBoxLayout, QLabel,
                                 QLayout, QToolButton, QWidgetItem)
    from PyQt5 import QtCore
    from PyQt5.QtCore import QPoint, QRect, QSize, Qt
    from PyQt5.QtGui import QColor
    from PyQt5.QtWidgets import QStyle, QTabBar
except ImportError as err:
    raise ImportError(err, __file__)

# Custom import/libraries.
try:
    from pymdwizard.core import utils
    from pymdwizard.gui.ui_files import UI_repeating_element
    from pymdwizard.gui.ui_files.spellinghighlighter import Highlighter
    from pymdwizard.gui.styles.tokens import TOKENS
except ImportError as err:
    raise ImportError(err, __file__)


# Narrowest width, in pixels, that the description may get beside the buttons.
LABEL_MIN_WIDTH = 120
# Space, in pixels, between a tab's title and its "x" (tab style).
TAB_X_GAP = 10


def _row_layout(widget):
    """
    Description:
        Returns the layout of a repeated row. DefaultWidget stores its layout
        in an attribute named "layout", which hides QWidget.layout(), so both
        forms are checked.

    Passed arguments:
        widget (QWidget): A repeated row.

    Returned objects:
        QLayout or None.

    Workflow:
        Returns the "layout" attribute if it is a QLayout, else calls
        widget.layout().

    Notes:
        None
    """

    attr = getattr(widget, "layout", None)
    if isinstance(attr, QLayout):
        return attr
    return widget.layout()


class ButtonRowLayout(QLayout):
    """
    Description:
        The row above a repeating element: a description, then the add and
        remove buttons. With room, the buttons sit to the right of the
        description and the description takes the rest of the width. When the
        description would get narrower than LABEL_MIN_WIDTH, the description
        takes the full width and the buttons go on the rows below it, so the
        row never needs more width than its widest button.
    Passed arguments:
        parent (QWidget): The widget that gets the layout.
        spacing (int, optional): Space between items, in pixels.
    Notes:
        Add the description first, then the buttons. The description must be
        a QLabel; an empty one takes no room.
    """

    def __init__(self, parent=None, spacing=6):
        super().__init__(parent)
        self._items = []
        self._spacing = spacing

    # -- QLayout interface -------------------------------------------------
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

    def insertWidget(self, index, widget):
        """Puts a widget at a position, as QBoxLayout.insertWidget does (the
        description is at 0, so an extra button goes at 1 or later)."""
        self.addChildWidget(widget)
        self._items.insert(index, QWidgetItem(widget))
        self.invalidate()

    # -- the parts ---------------------------------------------------------
    def _label(self):
        """The description label, or None when it has no text or is hidden."""
        if not self._items:
            return None
        label = self._items[0].widget()
        if label is None or self._items[0].isEmpty() or not label.text():
            return None
        return label

    def _buttons(self):
        return [item for item in self._items[1:] if not item.isEmpty()]

    def _buttons_width(self):
        """The width of all the buttons in one row, with a space before each."""
        buttons = self._buttons()
        return sum(item.sizeHint().width() + self._spacing for item in buttons)

    def _beside(self, width):
        """Whether the buttons fit beside the description at this width."""
        label = self._label()
        wanted = LABEL_MIN_WIDTH if label is not None else 0
        return width - self._buttons_width() >= wanted

    # -- sizes -------------------------------------------------------------
    def _margins_size(self):
        margins = self.contentsMargins()
        return QSize(margins.left() + margins.right(),
                     margins.top() + margins.bottom())

    def _wrapped_rows(self, width, place=None, top=0):
        """
        Lays the buttons out left to right, wrapping at width. Returns the
        height used. With place (a QPoint offset), also sets the geometry.
        """
        x, y, row_height = 0, 0, 0
        for item in self._buttons():
            hint = item.sizeHint()
            if x + hint.width() > width and row_height > 0:
                x, y, row_height = 0, y + row_height + self._spacing, 0
            if place is not None:
                item.setGeometry(QRect(place + QPoint(x, y + top), hint))
            x += hint.width() + self._spacing
            row_height = max(row_height, hint.height())
        return y + row_height

    def heightForWidth(self, width):
        inner = width - self._margins_size().width()
        label = self._label()
        button_height = max(
            (item.sizeHint().height() for item in self._buttons()), default=0
        )
        if self._beside(inner):
            label_height = (
                max(label.heightForWidth(inner - self._buttons_width()), 0)
                if label is not None
                else 0
            )
            height = max(label_height, button_height)
        else:
            height = self._wrapped_rows(inner)
            if label is not None:
                height += max(label.heightForWidth(inner), 0) + self._spacing
        return height + self._margins_size().height()

    def sizeHint(self):
        label = self._label()
        width = self._buttons_width() - (self._spacing if self._buttons() else 0)
        if label is not None:
            width += label.sizeHint().width() + self._spacing
        width += self._margins_size().width()
        return QSize(width, self.heightForWidth(width))

    def minimumSize(self):
        """The widest button, or the description's narrowest width."""
        widest = max(
            (item.sizeHint().width() for item in self._buttons()), default=0
        )
        label = self._label()
        if label is not None:
            widest = max(widest, label.minimumSizeHint().width())
        size = QSize(widest, 0) + self._margins_size()
        return QSize(size.width(), self.heightForWidth(size.width()))

    def setGeometry(self, rect):
        super().setGeometry(rect)
        margins = self.contentsMargins()
        origin = QPoint(rect.x() + margins.left(), rect.y() + margins.top())
        width = rect.width() - self._margins_size().width()
        label = self._label()
        if self._items and label is None and not self._items[0].isEmpty():
            self._items[0].setGeometry(QRect(origin, QSize(0, 0)))
        buttons = self._buttons()
        if self._beside(width):
            buttons_width = self._buttons_width()
            label_width = max(width - buttons_width, 0)
            label_height = (
                max(label.heightForWidth(label_width), 0) if label else 0
            )
            row_height = max(
                [label_height] + [item.sizeHint().height() for item in buttons]
            )
            if label is not None:
                self._items[0].setGeometry(
                    QRect(origin, QSize(label_width, label_height))
                )
            x = origin.x() + label_width
            for item in buttons:
                hint = item.sizeHint()
                x += self._spacing
                item.setGeometry(QRect(
                    QPoint(x, origin.y() + (row_height - hint.height()) // 2),
                    hint,
                ))
                x += hint.width()
        else:
            top = 0
            if label is not None:
                label_height = max(label.heightForWidth(width), 0)
                self._items[0].setGeometry(
                    QRect(origin, QSize(width, label_height))
                )
                top = label_height + self._spacing
            self._wrapped_rows(width, place=origin, top=top)


class DefaultWidget(QWidget):
    """
    Description:
        The default widget for a repeating element. It acts as a single-
        line text input (despite using QPlainTextEdit) with a label and
        an optional "required" asterisk.

    Passed arguments:
        label (str): The label text next to the input.
        line_name (str): The object name for the text edit.
        required (bool): Whether to display the required asterisk.
        placeholder_text (str): Text displayed when the field is empty.
        spellings (bool): Whether to enable spell checking/highlighting.
        parent (QWidget): The parent widget.

    Returned objects:
        None

    Workflow:
        Initializes a QLabel and a QPlainTextEdit (configured as single-
        line), handles UI setup, event connections (to block returns),
        and optional required label display.

    Notes:
        Inherits from "QWidget". Uses QPlainTextEdit but restricts it
        to single-line input.
    """

    def __init__(
        self,
        label="",
        line_name="na",
        required=False,
        placeholder_text=None,
        spellings=True,
        parent=None,
    ):
        """
        Initialize the DefaultWidget with a label and an input field.
        """

        # Call the base class constructor.
        QWidget.__init__(self, parent=parent)
        self.layout = QHBoxLayout()
        self.qlbl = QLabel(label, self)
        self.added_line = QPlainTextEdit()

        # Set max height to emulate a single QLineEdit.
        max_line_height = self.added_line.fontMetrics().height() + 20
        self.added_line.setMaximumHeight(max_line_height)

        # Disable vertical scrolling to enforce single-line behavior.
        self.added_line.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.added_line.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        # Override mouse move event to prevent vertical scrolling.
        self.added_line.mouseMoveEvent = self.mouse_move
        self.added_line.setLineWrapMode(QPlainTextEdit.NoWrap)

        # Connect text changed signal to handler that blocks returns.
        self.added_line.textChanged.connect(self.remove_returns)

        # Enable spell checking/highlighting if requested.
        if spellings:
            self.highlighter = Highlighter(self.added_line.document())

        # Set placeholder text if provided.
        if placeholder_text is not None:
            self.added_line.setPlaceholderText(placeholder_text)

        # Set the object name for XML parsing/finding.
        self.added_line.setObjectName(line_name)

        # Add widgets to the layout.
        self.layout.addWidget(self.qlbl)
        self.layout.addWidget(self.added_line)

        # Add required asterisk if requested.
        if required:
            self.required_label = QLabel(self)
            self.required_label.setScaledContents(True)
            self.required_label.setAlignment(
                QtCore.Qt.AlignHCenter | QtCore.Qt.AlignVCenter
            )
            self.required_label.setIndent(0)

            # HTML for blue, large asterisk.
            self.required_label.setText(
                QtCore.QCoreApplication.translate(
                    "",
                    '<html><head/><body><p align="center">'
                    + ('<span style=" font-size:18pt; color:%s;">*'
                       % TOKENS["required_marker"])
                    + "</span></p></body></html>",
                )
            )
            self.layout.addWidget(self.required_label)

        # Final layout adjustments.
        self.layout.setContentsMargins(1, 1, 1, 1)
        self.layout.setSpacing(10)
        self.setLayout(self.layout)

    def mouse_move(self, e):
        """
        Description:
            Overrides the QPlainTextEdit mouse move event to ignore
            vertical scrolling, making the widget behave like a QLineEdit.

        Passed arguments:
            e (QMouseEvent): The PyQt mouse event.

        Returned objects:
            None

        Workflow:
            Calls the base "mouseMoveEvent" only if the cursor is within
            the main edit area, then forces the vertical scrollbar to
            remain at its minimum position.

        Notes:
            None
        """

        # Allow base event for horizontal movement.
        if (e.y() < self.added_line.height() - 3 and
                e.x() < self.added_line.width() - 3):
            QPlainTextEdit.mouseMoveEvent(self.added_line, e)

        # Lock vertical scrollbar to top position.
        self.added_line.verticalScrollBar().setValue(
            self.added_line.verticalScrollBar().minimum()
        )

    def remove_returns(self):
        """
        Description:
            Handles text changes by replacing any line returns ("\n")
            with a space (" "), enforcing single-line behavior.

        Passed arguments:
            None

        Returned objects:
            None

        Workflow:
            Disconnects the signal, replaces "\n" with " ", restores the
            cursor position, and reconnects the signal.

        Notes:
            Disconnecting and reconnecting prevents recursive calls.
        """

        # Temporarily disconnect to prevent recursion.
        self.added_line.textChanged.disconnect()

        old_position = self.added_line.textCursor().position()
        curtext = self.added_line.toPlainText()
        newtext = curtext.replace("\n", " ")
        self.added_line.setPlainText(newtext)

        # Restore cursor position.
        cursor = self.added_line.textCursor()
        cursor.setPosition(old_position)
        self.added_line.setTextCursor(cursor)

        # Reconnect the signal.
        self.added_line.textChanged.connect(self.remove_returns)

    def setText(self, text):
        """
        Description:
            Sets the text content of the input field.

        Passed arguments:
            text (str): The text to set.

        Returned objects:
            None

        Workflow:
            Uses a utility function to set text and repositions the
            cursor to the start.

        Notes:
            None
        """

        # Set the text using a utility function (assumed).
        utils.set_text(self.added_line, text)

        # Move cursor to the beginning.
        cursor = self.added_line.textCursor()
        cursor.setPosition(0)
        self.added_line.setTextCursor(cursor)

    def text(self):
        """
        Description:
            Returns the current text content of the input field.

        Passed arguments:
            None

        Returned objects:
            str: The current plain text content.

        Workflow:
            Calls toPlainText() on the QPlainTextEdit widget.

        Notes:
            None
        """

        return self.added_line.toPlainText()


class RepeatingElement(QWidget):
    """
    Description:
        A container widget used to manage a dynamic, repeating list of
        child widgets. It supports vertical stacking or tabbed display.

    Passed arguments:
        which (str): "vertical" or "tab" layout.
        tab_label (str): Base label for tabs if "which='tab'".
        widget (QWidget): The class of the widget to repeat.
        widget_kwargs (dict): Keyword arguments passed to the repeated
                              widget's constructor.
        italic_text (str): Descriptive text shown above the elements.
        add_text (str): Text for the "Add" button.
        remove_text (str): Text for the "Remove" button.
        show_buttons (bool): Whether to display the add/remove buttons.
        add_another (function): Custom function to call for adding a
                                widget (overrides default).
        parent (QWidget): The parent widget.

    Returned objects:
        None

    Workflow:
        1. Initializes UI and determines layout type ("vertical" or "tab").
        2. Sets button texts and handles initial setup/connections.
        3. Provides methods to add, remove, and retrieve child widgets.

    Notes:
        Inherits from "QWidget". Requires "UI_repeating_element" and the
        "DefaultWidget" or similar class for "widget".
    """

    default_params = {
        "Title": "insert title here",
        "Italic Text": "add notes here",
        "Add text": "button add me",
        "Remove text": "button del me",
        "widget": DefaultWidget,
        "spellings": True,
        "widget_kwargs": {"label": "add a text label"},
    }

    def __init__(
        self,
        which="vertical",
        tab_label="tab",
        widget=DefaultWidget,
        widget_kwargs={},
        italic_text="",
        add_text="Add another",
        remove_text="Remove last",
        show_buttons=True,
        add_another=None,
        parent=None,
        link_style=False,
        tab_style=False,
    ):
        """
        Initialize the RepeatingElement container.

        link_style (bool): Vertical lists only. The add action is a link
            under the rows and each row has a "×".
        tab_style (bool): Tabs only. There are no add and remove buttons: a
            "+" tab after the last tab adds one, and the chosen tab has a "×"
            that removes it.
        """

        # Call the base class constructor.
        QWidget.__init__(self, parent=parent)

        # List to hold references to the child widgets.
        self.widgets = []
        self.which = which
        self.tab_label = tab_label
        self.widget = widget
        self.widget_kwargs = widget_kwargs

        # Link style (vertical lists only): the add action is a link under the
        # rows, each row has a "×" to remove it, and there is no "Remove last".
        self.link_style = bool(link_style) and which == "vertical"
        # Tab style (tabs only): a "+" tab adds, the chosen tab has a "×".
        self.tab_style = bool(tab_style) and which == "tab"

        self.build_ui()

        # Set descriptive italic text.
        if italic_text:
            self.ui.italic_label.setText(italic_text)

        # Determine layout type and assign content widgets/layouts.
        if which == "vertical":
            # self.SA is a scroll area (assumed).
            self.SA = self.ui.vertical_widget
            self.content_layout = self.ui.vertical_widget.layout()
            self.tab = False
            # Remove the unused tab widget from the UI.
            self.ui.tab_widget.deleteLater()
        elif which == "tab":
            self.content_widget = self.ui.tab_widget
            self.tab = True
            # A tab widget does not pass a size change of its page on, so a
            # page that grows (a form that opens) would be clipped. Each page
            # is watched (add_another, eventFilter) and fitted (fit_tab_page),
            # and the tab widget follows the chosen page.
            self.ui.tab_widget.currentChanged.connect(self.fit_current_tab)
            # Remove the unused vertical container from the UI.
            self.ui.vertical_widget.deleteLater()

        # Custom function override for adding a widget.
        if add_another is not None:
            self.add_another = add_another

        self.connect_events()

        # Hide buttons if not requested.
        if not show_buttons:
            self.ui.button_widget.hide()

        if self.link_style:
            # Keep the italic row only when it has text; the link is below the rows.
            if not self.ui.italic_label.text():
                self.ui.button_widget.hide()
            # Rows line up with the fields around them, so the list has no
            # inner margins.
            self.ui.vertical_widget.layout().setContentsMargins(0, 0, 0, 0)
            # The outer layout of the .ui file adds a 3 px left margin, which
            # would move the rows right of the fields above them.
            self.ui.verticalLayout_2.setContentsMargins(0, 0, 0, 0)

        # Set button texts.
        self.ui.addAnother.setText(add_text)
        self.ui.popOff.setText(remove_text)

        if self.tab_style:
            self.prepare_tab_style()

        # Set parent context for child widget instantiation.
        self.widget_kwargs["parent"] = self

    def build_ui(self):
        """
        Description:
            Builds and modifies this widget's graphical user interface.

        Passed arguments:
            None

        Returned objects:
            None

        Workflow:
            Initializes the UI and sets layout spacing to zero for the
            vertical stacking container.

        Notes:
            None
        """

        self.ui = UI_repeating_element.Ui_Form()
        self.ui.setupUi(self)

        # The description and the two buttons wrap, so the row never needs
        # more width than its widest button.
        row = self.ui.button_widget
        old = row.layout()
        margins, spacing = old.contentsMargins(), old.spacing()
        while old.count():
            old.takeAt(0)   # the widgets are kept below, the spacer is dropped
        QWidget().setLayout(old)    # a throw-away widget deletes the old layout
        layout = ButtonRowLayout(row, spacing)
        layout.setContentsMargins(margins)
        if self.link_style:
            # The add link goes under the rows (see below); "Remove last" is
            # not used, each row has its own "×" instead.
            layout.addWidget(self.ui.italic_label)
            self.ui.popOff.hide()
            self.ui.addAnother.setProperty("class", "link")
            self.ui.verticalLayout_2.addWidget(
                self.ui.addAnother, 0, QtCore.Qt.AlignLeft
            )
        else:
            for widget in (self.ui.italic_label, self.ui.addAnother, self.ui.popOff):
                layout.addWidget(widget)
        # Code that adds a button to the row (the theme keywords) finds the
        # layout under the name the .ui file gave to the one it replaces.
        self.ui.horizontalLayout = layout

        # Ensure no gap between vertically stacked widgets.
        self.ui.vertical_widget.layout().setSpacing(0)

    def eventFilter(self, watched, event):
        """
        Description:
            Tells the layout around the tabs when the chosen page changes its
            size hint.

        Passed arguments:
            watched (QObject): The object the event is for.
            event (QEvent): The event.

        Returned objects:
            bool: False; the event is not consumed.

        Workflow:
            A page that grows or shrinks makes the tab widget get a layout
            request, which a QTabWidget ignores, so the widgets around it
            keep their old size. Calling updateGeometry() on the tab widget
            passes the change up.

        Notes:
            Only the tab widget is watched (see __init__).
        """

        if (event.type() == QtCore.QEvent.LayoutRequest
                and watched in self.widgets):
            self.fit_tab_page(watched)
        return False

    def fit_tab_page(self, page):
        """
        Description:
            Makes the tab widget as tall as a page needs (tabs only).

        Passed arguments:
            page (QWidget): A page of the tab widget.

        Returned objects:
            None

        Workflow:
            Gives the page a minimum height equal to the height its content
            needs at its width (at least its minimum from the .ui file). The
            tab widget's own size hint keeps an old value when a page grows,
            but a minimum height always reaches the layouts above it.

        Notes:
            The height comes from the page's layout, which a minimum height on
            the page does not change, so a page that gets shorter shrinks too.
        """

        layout = QWidget.layout(page)
        if layout is None:
            return
        # The layout's minimum, not its height for width: that value lags
        # behind a part that was just shown or hidden (seen: 558 px for a step
        # whose layout needs 1171 px), which clipped a page that grew and kept
        # a page that shrank too tall.
        needed = layout.totalMinimumSize().height()
        needed = max(needed, getattr(page, "ui_minimum_height", 0))
        if page.minimumHeight() != needed:
            page.setMinimumHeight(needed)
        # A QTabWidget places its tab bar and pages by hand, not with a
        # layout, so a page's minimum does not reach the layouts above it.
        # The tab widget gets the chosen page's height plus its tab bar.
        tabs = self.ui.tab_widget
        if page is tabs.currentWidget():
            bar = tabs.tabBar().sizeHint().height()
            frame = 2 * tabs.style().pixelMetric(
                QStyle.PM_DefaultFrameWidth, None, tabs)
            tabs.setMinimumHeight(needed + bar + frame)

    def fit_current_tab(self, _index=None):
        """Fits the tab widget to the page that is now chosen (tabs only)."""
        page = self.ui.tab_widget.currentWidget()
        if page in self.widgets:
            self.fit_tab_page(page)

    def prepare_tab_style(self):
        """
        Description:
            Sets up tab style: no add and remove buttons, a "+" tab after
            the last tab, and a "×" on the chosen tab.

        Passed arguments:
            None

        Returned objects:
            None

        Workflow:
            1. Hides the two buttons. The description stays above the tabs
               (as muted text) if there is one, otherwise the row is hidden.
            2. Adds the "+" tab, which holds an empty page and is never in
               self.widgets. Choosing it adds a tab (see tab_changed).

        Notes:
            The tabs of the widgets come before the "+" tab, so the index of
            a tab is the index of its widget in self.widgets.
        """

        self.ui.addAnother.hide()
        self.ui.popOff.hide()
        if self.ui.italic_label.text():
            self.ui.italic_label.setProperty("class", "muted")
        else:
            self.ui.button_widget.hide()

        tabs = self.ui.tab_widget
        self.plus_page = QWidget()
        tabs.addTab(self.plus_page, "")
        bar = tabs.tabBar()
        bar.setTabToolTip(0, self.ui.addAnother.text())
        # The "+" is a label in the tab, so it can be as large as the "x"
        # (a tab's own text cannot be styled on its own). Clicks pass
        # through it to the tab.
        self.plus_label = QLabel("+")
        self.plus_label.setProperty("class", "tabplus")
        self.plus_label.setAttribute(Qt.WA_TransparentForMouseEvents)
        bar.setTabButton(0, QTabBar.LeftSide, self.plus_label)
        # Connected after the "+" tab exists, so adding it adds nothing.
        tabs.currentChanged.connect(self.tab_changed)

    def tab_changed(self, index):
        """
        Description:
            Adds a tab when the "+" tab is chosen, and shows the "×" on the
            chosen tab only.

        Passed arguments:
            index (int): The tab now chosen.

        Returned objects:
            None

        Workflow:
            add_another inserts the new tab before the "+" tab and chooses it.

        Notes:
            Only used when tab_style is True.
        """

        tabs = self.ui.tab_widget
        if index >= 0 and index == tabs.indexOf(self.plus_page):
            self.add_another()
        self.update_remove_buttons()

    def connect_events(self):
        """
        Description:
            Connects the add and remove buttons to their corresponding
            handler functions.

        Passed arguments:
            None

        Returned objects:
            None

        Workflow:
            Connects "addAnother.clicked" to "add_another" and
            "popOff.clicked" to "pop_off".

        Notes:
            None
        """

        # Connect "Add" button to the add handler.
        self.ui.addAnother.clicked.connect(self.add_another)

        # Connect "Remove" button to the remove handler.
        self.ui.popOff.clicked.connect(self.pop_off)

    def add_another(self, clicked=None, tab_label=""):
        """
        Description:
            Adds a new instance of the repeated widget to the container.

        Passed arguments:
            clicked (bool, optional): Ignored; used for signal connection.
            tab_label (str, optional): Specific label for the new tab.

        Returned objects:
            widget (QWidget): The newly created widget instance.

        Workflow:
            1. Instantiates the child widget using "widget_kwargs".
            2. Appends it to self.widgets.
            3. Adds it to the layout (tab or vertical stack) and makes
               it the current item (if tabbed).

        Notes:
            None
        """

        # Instantiate the widget.
        widget = self.widget(**self.widget_kwargs)
        self.widgets.append(widget)
        if self.tab:
            # Its minimum from the .ui file, kept by fit_tab_page.
            widget.ui_minimum_height = widget.minimumHeight()
            widget.installEventFilter(self)

        if self.tab:
            # Handle tab layout.
            if not tab_label:
                # Generate a default tab label.
                tab_label = " ".join([self.tab_label, str(len(self.widgets))])
            if self.tab_style:
                # Before the "+" tab, which stays last.
                at = self.ui.tab_widget.indexOf(self.plus_page)
                self.ui.tab_widget.insertTab(at, widget, tab_label)
                self.add_tab_remove_button(widget)
                self.ui.tab_widget.setCurrentIndex(at)
            else:
                self.ui.tab_widget.addTab(widget, tab_label)

                # Switch to the newly added tab.
                self.ui.tab_widget.setCurrentIndex(
                    self.ui.tab_widget.count() - 1)
        else:
            # Handle vertical layout (insert before the last item).
            self.content_layout.insertWidget(len(self.widgets) - 1, widget)

        if self.link_style:
            self.prepare_link_row(widget)
        if self.link_style or self.tab_style:
            self.update_remove_buttons()

        return widget

    def add_tab_remove_button(self, widget):
        """
        Description:
            Puts a "×" at the right end of the tab of a widget. Tab style only.

        Passed arguments:
            widget (QWidget): The page whose tab gets the button.

        Returned objects:
            None

        Workflow:
            The button removes this page. update_remove_buttons shows it only
            on the chosen tab, and only when there is more than one tab.

        Notes:
            The button is the same "rowremove" control as in a link style list.
        """

        tabs = self.ui.tab_widget
        # A holder with a left margin keeps the "x" clear of the title, so
        # "Source 4" does not read as "Source 4x".
        holder = QWidget()
        holder_layout = QHBoxLayout(holder)
        holder_layout.setContentsMargins(TAB_X_GAP, 0, 0, 0)
        holder_layout.setSpacing(0)
        button = QToolButton(holder)
        holder_layout.addWidget(button)
        button.setProperty("class", "rowremove")
        button.setText("×")
        button.setToolTip(self.ui.popOff.text() or "Remove this one")
        button.setCursor(QtCore.Qt.PointingHandCursor)
        button.clicked.connect(
            lambda _checked=False, w=widget: self.remove_widget(w)
        )
        tabs.tabBar().setTabButton(
            tabs.indexOf(widget), QTabBar.RightSide, holder)
        widget.tab_remove_button = button

    def prepare_link_row(self, widget):
        """
        Description:
            Sets up one row for link style: hides its empty label, removes
            its margins, and adds the "×" button that removes it.

        Passed arguments:
            widget (QWidget): The row just created by "add_another".

        Returned objects:
            None

        Workflow:
            1. A hidden label takes no width, so the field starts at the
               left edge of the list (the empty label was the offset).
            2. The row's own layout margins are zeroed.
            3. A "×" button is added at the right end of the row.

        Notes:
            Only used when link_style is True. The "×" button is shown
            by update_remove_buttons, and only when there is more than
            one row.
        """

        qlbl = getattr(widget, "qlbl", None)
        if qlbl is not None and not qlbl.text():
            qlbl.hide()

        row_layout = _row_layout(widget)
        if row_layout is not None:
            row_layout.setContentsMargins(0, 0, 0, 0)

        remove_button = QToolButton(widget)
        remove_button.setProperty("class", "rowremove")
        remove_button.setText("×")
        remove_button.setToolTip("Remove this one")
        remove_button.setCursor(QtCore.Qt.PointingHandCursor)
        remove_button.clicked.connect(
            lambda _checked=False, w=widget: self.remove_widget(w)
        )
        if row_layout is not None:
            row_layout.addWidget(remove_button, 0, QtCore.Qt.AlignTop)
        widget.remove_button = remove_button

    def update_remove_buttons(self):
        """
        Description:
            Shows the "×" button on each row only when there is more than
            one row.

        Passed arguments:
            None

        Returned objects:
            None

        Workflow:
            Sets the visibility of each row's remove_button.

        Notes:
            With one row, the row is kept (its "×" is hidden), so the list
            always has at least one field, as "Remove last" did.
        """

        show = len(self.widgets) > 1
        if self.tab_style:
            # Only the chosen tab has its "×".
            tabs = self.ui.tab_widget
            chosen = tabs.currentWidget()
            for widget in self.widgets:
                button = getattr(widget, "tab_remove_button", None)
                if button is not None:
                    visible = show and widget is chosen
                    button.setVisible(visible)
                    # The holder too, so a hidden "x" leaves no gap.
                    button.parentWidget().setVisible(visible)
            return
        for widget in self.widgets:
            button = getattr(widget, "remove_button", None)
            if button is not None:
                button.setVisible(show)

    def remove_widget(self, widget):
        """
        Description:
            Removes one row, the one whose "×" was clicked.

        Passed arguments:
            widget (QWidget): The row to remove.

        Returned objects:
            None

        Workflow:
            1. If the row is not in the list, do nothing.
            2. If it is the only row, clear it with clear_widgets().
            3. Otherwise remove it from the list, delete it, and update
               the "×" buttons.

        Notes:
            None
        """

        if widget not in self.widgets:
            return
        if len(self.widgets) == 1:
            self.clear_widgets()
            return
        if self.tab_style:
            self.remove_tab(widget)
            return
        self.widgets.remove(widget)
        widget.deleteLater()
        self.update_remove_buttons()

    def remove_tab(self, widget):
        """
        Description:
            Removes one tab and its page. Tab style only.

        Passed arguments:
            widget (QWidget): The page to remove. It is not the only one.

        Returned objects:
            None

        Workflow:
            1. Takes the tab out at once (not after the event loop), so the
               "+" tab can never be chosen by accident.
            2. If the removed tab was the chosen one, chooses the tab that
               took its place, or the one before it if it was the last.

        Notes:
            Signals are blocked while the tabs change, so removing a tab
            never counts as choosing the "+" tab.
        """

        tabs = self.ui.tab_widget
        index = tabs.indexOf(widget)
        was_chosen = tabs.currentIndex() == index
        tabs.blockSignals(True)
        tabs.removeTab(index)
        self.widgets.remove(widget)
        widget.deleteLater()
        if was_chosen:
            tabs.setCurrentIndex(min(index, len(self.widgets) - 1))
        tabs.blockSignals(False)
        self.update_remove_buttons()

    def pop_off(self):
        """
        Description:
            Removes the last added widget or the currently selected tab
            from the container.

        Passed arguments:
            None

        Returned objects:
            None

        Workflow:
            1. If more than one widget exists, removes the widget,
               deletes its UI object, and removes it from the list.
            2. If only one widget remains, calls clear_widgets().

        Notes:
            If in tab mode, removes the currently active tab.
        """

        if self.widgets and len(self.widgets) > 1:
            if self.tab_style:
                self.remove_tab(self.widgets[self.ui.tab_widget.currentIndex()])
            elif self.which == "tab":
                # Remove the currently selected tab.
                current_tab = self.ui.tab_widget.currentIndex()
                current_widget = self.widgets[current_tab]
                current_widget.deleteLater()
                del self.widgets[current_tab]
            else:
                # Remove the last added widget from the vertical stack.
                last_added = self.widgets.pop()
                last_added.deleteLater()
        elif len(self.widgets) == 1:
            # If only one remains, clear and add a new default.
            self.clear_widgets()

    def get_widgets(self):
        """
        Description:
            Returns the list of currently managed child widgets.

        Passed arguments:
            None

        Returned objects:
            list: The list of QWidget objects managed by this container.

        Workflow:
            Returns self.widgets.

        Notes:
            None
        """

        return self.widgets

    def clear_widgets(self, add_another=True):
        """
        Description:
            Removes and deletes all current child widgets.

        Passed arguments:
            add_another (bool): If True, adds a single default widget
                                after clearing.

        Returned objects:
            None

        Workflow:
            Iterates through self.widgets, calls deleteLater() on
            each, clears the list, and optionally adds a new default.

        Notes:
            None
        """

        # Delete all UI elements.
        if self.tab_style:
            # Take the tabs out at once, leaving only the "+" tab. Signals are
            # blocked: the "+" tab becoming the chosen one adds nothing.
            tabs = self.ui.tab_widget
            tabs.blockSignals(True)
            for widget in self.widgets:
                tabs.removeTab(tabs.indexOf(widget))
            tabs.blockSignals(False)
        for widget in self.widgets:
            widget.deleteLater()

        # Clear the internal list.
        self.widgets = []

        # Optionally add a new default widget.
        if add_another:
            self.add_another()


if __name__ == "__main__":
    """
    Run the code as a stand alone application without importing script.
    """

    # Helper to launch the widget for testing.
    widget_kws = {"label": "hello", "required": True}

    utils.launch_widget(
        RepeatingElement,
        which="vertical",
        tab_label="Processing Step",
        add_text="test add",
        # widget = sourceinput.SourceInput,
        widget_kwargs=widget_kws,
        remove_text="test remove",
        italic_text="some instruction",
    )
