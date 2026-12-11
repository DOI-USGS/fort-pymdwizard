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
    from PyQt5.QtGui import QFont
    from PyQt5.QtWidgets import (QWidget, QPlainTextEdit, QHBoxLayout, QLabel,
                                 QPushButton, QSizePolicy, QVBoxLayout)
    from PyQt5 import QtCore
    from PyQt5.QtCore import Qt
except ImportError as err:
    raise ImportError(err, __file__)

# Custom import/libraries.
try:
    from pymdwizard.core import utils
    from pymdwizard.gui.ui_files import UI_repeating_element
    from pymdwizard.gui.ui_files.spellinghighlighter import Highlighter
except ImportError as err:
    raise ImportError(err, __file__)


# Compact add/remove buttons ("+" and "-") shown beside the rows when a
# RepeatingElement is created with compact=True. A thin light outline and grey
# text that darkens on hover; the font (and so the Font Size setting) is left
# to the theme.
COMPACT_BUTTON_STYLE = """
QPushButton {
    border: 1px solid rgb(190, 190, 190);
    border-radius: 2px;
    background: transparent;
    padding: 0px;
    color: rgb(110, 110, 110);
}
QPushButton:hover {
    border-color: rgb(120, 120, 120);
    color: rgb(50, 50, 50);
}
"""

# Size of each compact button. The width matches the spot at the right end of
# a field row where required fields show their asterisk, so rows with and
# without the buttons line up.
COMPACT_BUTTON_WIDTH = 15
COMPACT_BUTTON_HEIGHT = 20

# The more visible variant (prominent=True), for lists where a second entry is
# common, such as the URLs of a file format: a slightly wider button with a
# darker outline and a bold symbol on white. The symbol has a fixed pixel
# size because the button itself is a fixed size.
PROMINENT_BUTTON_STYLE = """
QPushButton {
    border: 1px solid rgb(165, 165, 165);
    border-radius: 2px;
    background: white;
    padding: 0px;
    color: rgb(95, 95, 95);
    font-weight: bold;
    font-size: 16px;
}
QPushButton:hover {
    border-color: rgb(110, 110, 110);
    background: rgb(238, 238, 238);
    color: rgb(50, 50, 50);
}
"""
PROMINENT_BUTTON_WIDTH = 20
PROMINENT_BUTTON_HEIGHT = 20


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
        max_line_height = self.added_line.fontMetrics().height() + 10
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
            font = QFont()
            font.setFamily("Arial")
            font.setPointSize(9)
            font.setBold(False)
            font.setItalic(False)
            font.setWeight(50)
            self.required_label.setFont(font)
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
                    '<span style=" font-size:18pt; color:#55aaff;">*'
                    "</span></p></body></html>",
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
        compact (bool): If True, replace the large Add/Remove buttons with
                        small "+" and "-" buttons at the right end of the
                        rows. Only applies to the "vertical" layout.
        add_tooltip (str): Tooltip for the "+" button (compact only).
        remove_tooltip (str): Tooltip for the "-" button (compact only).
        prominent (bool): If True, the compact buttons are a little larger
                          with a darker outline and a bold symbol, for lists
                          where a second entry is common (compact only).

    Returned objects:
        None

    Workflow:
        1. Initializes UI and determines layout type ("vertical" or "tab").
        2. Sets button texts and handles initial setup/connections.
        3. Provides methods to add, remove, and retrieve child widgets.

    Notes:
        Inherits from "QWidget". Requires "UI_repeating_element" and the
        "DefaultWidget" or similar class for "widget".

        In compact mode the "-" button is hidden while there is only one
        row, and the "+" and "-" buttons call "add_another" and "pop_off",
        so a custom "add_another" function is used for both buttons.
        The italic text, if any, is still shown above the rows.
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
        compact=False,
        add_tooltip="Add another",
        remove_tooltip="Remove the last one",
        prominent=False,
    ):
        """
        Initialize the RepeatingElement container.
        """

        # Call the base class constructor.
        QWidget.__init__(self, parent=parent)

        # List to hold references to the child widgets.
        self.widgets = []
        self.which = which
        self.tab_label = tab_label
        self.widget = widget
        self.widget_kwargs = widget_kwargs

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
            # Remove the unused vertical container from the UI.
            self.ui.vertical_widget.deleteLater()

        # Custom function override for adding a widget.
        if add_another is not None:
            self.add_another = add_another

        self.connect_events()

        # Hide buttons if not requested.
        if not show_buttons:
            self.ui.button_widget.hide()

        # Set button texts.
        self.ui.addAnother.setText(add_text)
        self.ui.popOff.setText(remove_text)

        # Set parent context for child widget instantiation.
        self.widget_kwargs["parent"] = self

        # Compact "+" / "-" buttons replace the large buttons (vertical only).
        self.compact = bool(compact) and which == "vertical"
        self.prominent = bool(prominent)
        if self.prominent:
            self.button_width = PROMINENT_BUTTON_WIDTH
            self.button_height = PROMINENT_BUTTON_HEIGHT
            self.button_style = PROMINENT_BUTTON_STYLE
        else:
            self.button_width = COMPACT_BUTTON_WIDTH
            self.button_height = COMPACT_BUTTON_HEIGHT
            self.button_style = COMPACT_BUTTON_STYLE
        if self.compact:
            self.build_compact_buttons(
                add_tooltip, remove_tooltip, show_buttons
            )

    def build_compact_buttons(self, add_tooltip, remove_tooltip, show_buttons):
        """
        Description:
            Replaces the large Add/Remove buttons with small "+" and "-"
            buttons placed beside the rows.

        Passed arguments:
            add_tooltip (str): Tooltip for the "+" button.
            remove_tooltip (str): Tooltip for the "-" button.
            show_buttons (bool): False to leave the buttons out entirely.

        Returned objects:
            None

        Workflow:
            1. Hides the large buttons (and the whole button row unless
               there is italic text to keep).
            2. Zeroes the list's inner margins so rows line up with
               neighbouring fields.
            3. Puts the rows and a column of "+" / "-" buttons side by side.
            4. Fixes the list's height policy to its contents.

        Notes:
            The column has no stretch spacer and no alignment set on it.
            Either would let the list absorb spare height in a tall
            window, leaving the rows floating away from the "+" button;
            the fixed height policy keeps the list exactly as tall as
            its rows. Button positions are set by "update_compact_buttons".
        """

        ui = self.ui

        # Hide the large buttons; keep the row only if it holds italic text.
        ui.addAnother.hide()
        ui.popOff.hide()
        if not ui.italic_label.text():
            ui.button_widget.hide()
        else:
            # Keep the italic text close to the first row it describes.
            ui.horizontalLayout.setContentsMargins(0, 0, 0, 0)
            ui.verticalLayout_2.setSpacing(2)

        ui.verticalLayout_2.setContentsMargins(0, 0, 0, 0)
        ui.verticalLayout_4.setContentsMargins(0, 0, 0, 0)

        # Rows on the left, button column on the right.
        side_by_side = QHBoxLayout()
        side_by_side.setContentsMargins(0, 0, 0, 0)
        side_by_side.setSpacing(0)
        ui.verticalLayout_2.removeWidget(ui.vertical_widget)
        side_by_side.addWidget(ui.vertical_widget)

        self.btn_add = self._make_compact_button(
            "+", add_tooltip, self.add_another
        )
        self.btn_remove = self._make_compact_button(
            "\u2212", remove_tooltip, self.pop_off
        )
        self.compact_column = QVBoxLayout()
        self.compact_column.setContentsMargins(0, 0, 0, 0)
        self.compact_column.addWidget(self.btn_add)
        self.compact_column.addWidget(self.btn_remove)
        side_by_side.addLayout(self.compact_column)
        ui.verticalLayout_2.addLayout(side_by_side)

        # Keep the list exactly as tall as its rows.
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)

        if not show_buttons:
            self.btn_add.hide()
            self.btn_remove.hide()

        self.update_compact_buttons()

    def _make_compact_button(self, text, tooltip, handler):
        """
        Description:
            Creates one of the small "+" / "-" buttons.

        Passed arguments:
            text (str): The button's symbol.
            tooltip (str): Tooltip explaining what the button does.
            handler (callable): Called when the button is clicked.

        Returned objects:
            button (QPushButton): The styled, fixed-size button.

        Workflow:
            Creates the button, fixes its size to the right-end spot of a
            field row, applies the shared style and connects the click.

        Notes:
            None
        """

        button = QPushButton(text, self)
        button.setToolTip(tooltip)
        button.setCursor(Qt.PointingHandCursor)
        button.setFixedSize(self.button_width, self.button_height)
        button.setStyleSheet(self.button_style)
        button.clicked.connect(handler)
        return button

    def update_compact_buttons(self):
        """
        Description:
            Positions the compact buttons beside the rows and shows the
            "-" button only when there are two or more rows.

        Passed arguments:
            None

        Returned objects:
            None

        Workflow:
            Centres the "+" button on the first row and spaces the "-"
            button so it sits beside the second row, using the row height.
            Does nothing when the list is not compact.

        Notes:
            Called after every add, remove and clear. A host that changes
            the row height after adding a row (for example by hiding a
            label) should call it again.
        """

        if not self.compact:
            return

        row_height = self.button_height
        if self.widgets:
            row_height = max(row_height, self.widgets[0].sizeHint().height())

        gap = row_height - self.button_height
        self.compact_column.setContentsMargins(0, gap // 2, 0, 0)
        self.compact_column.setSpacing(max(2, gap))
        self.btn_remove.setVisible(len(self.widgets) > 1)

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

        # Ensure no gap between vertically stacked widgets.
        self.ui.vertical_widget.layout().setSpacing(0)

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
            # Handle tab layout.
            if not tab_label:
                # Generate a default tab label.
                tab_label = " ".join([self.tab_label, str(len(self.widgets))])
            self.ui.tab_widget.addTab(widget, tab_label)

            # Switch to the newly added tab.
            self.ui.tab_widget.setCurrentIndex(self.ui.tab_widget.count() - 1)
        else:
            # Handle vertical layout (insert before the last item).
            self.content_layout.insertWidget(len(self.widgets) - 1, widget)

        self.update_compact_buttons()
        return widget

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
            if self.which == "tab":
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

        self.update_compact_buttons()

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
        for widget in self.widgets:
            widget.deleteLater()

        # Clear the internal list.
        self.widgets = []

        # Optionally add a new default widget.
        if add_another:
            self.add_another()

        self.update_compact_buttons()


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
