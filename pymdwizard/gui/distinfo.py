#!/usr/bin/env python
# -*- coding: utf8 -*-
"""
The MetadataWizard (pymdwizard) software was developed by the U.S. Geological
Survey Fort Collins Science Center.

License:            CC0 1.0 Universal
                    https://creativecommons.org/publicdomain/zero/1.0/

PURPOSE
------------------------------------------------------------------------------
Provide a pyqt widget for the FGDC component with a shortname matching this
file's name.


NOTES
------------------------------------------------------------------------------
None
"""

# Non-standard python libraries.
try:
    from PyQt5.QtCore import QSize, Qt
    from PyQt5.QtGui import QColor, QFont
    from PyQt5.QtWidgets import (QMenu, QMessageBox, QPushButton, QStyle,
                                 QTabBar, QTabWidget, QWidget)
except ImportError as err:
    raise ImportError(err, __file__)

# Custom import/libraries.
try:
    from pymdwizard.core import (utils, xml_utils)
    from pymdwizard.gui.wiz_widget import WizardWidget, platform_font_pt
    from pymdwizard.gui.ui_files import UI_distinfo
    from pymdwizard.gui.ContactInfo import ContactInfo
    from pymdwizard.gui.metainfo import MetaInfo
    from pymdwizard.gui.digform import DigitalForm
    from pymdwizard.gui.collapsible_section import (CollapsibleSection,
                                                    make_detail_form,
                                                    add_detail_row)
except ImportError as err:
    raise ImportError(err, __file__)

# Text colour of the "+" tab that adds another file format (same green as the
# "+" tab on the Entity and Attribute tab).
ADD_TAB_COLOR = QColor(0, 110, 0)

# The small "x" that removes a format tab: plain gray text that darkens, with
# a light gray square, when the mouse is over it. Qt's own tab close button is
# red on hover, which does not suit the rest of the form.
REMOVE_BUTTON_SIZE = 16
REMOVE_BUTTON_STYLE = """
QPushButton {
    border: none;
    border-radius: 2px;
    background: transparent;
    padding: 0px;
    color: rgb(120, 120, 120);
    font-size: 14px;
}
QPushButton:hover {
    background: rgb(215, 215, 215);
    color: rgb(40, 40, 40);
}
"""

# Height limit for the "Other distribution method" text box, which has no
# maximum in the generated UI and so otherwise fills the group box with a
# large empty panel.
CUSTOM_BOX_MAX_HEIGHT = 60


class FormatTabWidget(QTabWidget):
    """
    Description:
        A tab widget that is only as tall as the selected tab.

    Passed arguments:
        None (same as QTabWidget)

    Returned objects:
        None

    Workflow:
        Takes the size QTabWidget reports, which is as tall as its tallest
        tab, and swaps the tallest tab's height for the selected tab's.

    Notes:
        Without this, one format with its details section open would
        leave every other format with a large blank area below its
        fields. Call "updateGeometry" after the selection or a tab's
        height changes.
    """

    def _fitted(self, size, hint_name):
        """
        Description:
            Adjusts a size so it only counts the selected tab's height.

        Passed arguments:
            size (QSize): The size QTabWidget reported.
            hint_name (str): "sizeHint" or "minimumSizeHint".

        Returned objects:
            QSize: The adjusted size.

        Workflow:
            Subtracts the height difference between the tallest tab and
            the selected one.

        Notes:
            None
        """

        current = self.currentWidget()
        if current is None or self.count() == 0:
            return size

        heights = [getattr(self.widget(index), hint_name)().height()
                   for index in range(self.count())]
        selected = getattr(current, hint_name)().height()
        return QSize(size.width(), size.height() - (max(heights) - selected))

    def __init__(self, parent=None):
        QTabWidget.__init__(self, parent)

        # QTabWidget works out its height for a given width from every
        # page, hidden ones included, which would again make it as tall as
        # the tallest page. Report the plain size hint instead.
        policy = self.sizePolicy()
        policy.setHeightForWidth(False)
        self.setSizePolicy(policy)

    def hasHeightForWidth(self):
        return False

    def sizeHint(self):
        return self._fitted(QTabWidget.sizeHint(self), "sizeHint")

    def minimumSizeHint(self):
        return self._fitted(QTabWidget.minimumSizeHint(self),
                            "minimumSizeHint")


class DistInfo(WizardWidget):
    """
    Description:
        A widget for managing the FGDC "distribution information"
        ("distinfo") metadata element. This includes distributor
        contact, online links, fees, and liability.
        Inherits from WizardWidget.

    Passed arguments:
        root_widget (QWidget, optional): The root metadata widget.

    Returned objects:
        None

    Workflow:
        1. Manages distributor contact using a "ContactInfo" child widget.
        2. Manages one or more file formats, each with its own
           distribution URLs, using a tab of "DigitalForm" per format.
        3. Toggles visibility and content based on radio button choices
           (online, direct, or other distribution).

    Notes:
        The "pull_datasetcontact" method fetches a ScienceBase contact
        template for the distributor.
    """

    # Class attributes.
    drag_label = "Distribution Information <distinfo>"
    acceptable_tags = ["distinfo"]

    # Assumed UI class for instantiation.
    ui_class = UI_distinfo.Ui_fgdc_distinfo

    def __init__(self, root_widget=None):
        # Initialize the parent class.
        super(self.__class__, self).__init__()
        self.root_widget = root_widget
        self.scroll_area = self.ui.scrollArea

    def build_ui(self):
        """
        Description:
            Build and modify this widget's GUI.

        Passed arguments:
            None

        Returned objects:
            None

        Workflow:
            1. Initializes the UI and creates the "ContactInfo" and
               "MetaInfo" child widgets, embedding the contact widget.
            2. Creates the tab widget for file formats, with one
               "DigitalForm" tab and a "+" tab that adds another.
            3. Adds a collapsed "More distribution details" section
               (resource description and technical prerequisites).
            4. Limits the height of the "Other distribution method" box.

        Notes:
            The tabs are built in code, so the generated UI file is not
            changed.
        """

        # Instantiate and setup the UI.
        self.ui = self.ui_class()
        self.ui.setupUi(self)

        # Setup drag-and-drop functionality.
        self.setup_dragdrop(self)

        # Initialize child widgets.
        self.contactinfo = ContactInfo(parent=self)
        self.metainfo = MetaInfo()

        # Embed the contact information widget.
        self.ui.fgdc_distrib.layout().addWidget(self.contactinfo)

        # Hide the main distribution section by default.
        self.ui.widget_distinfo.hide()

        # Keep the "Other distribution method" box from filling the group.
        self.ui.fgdc_custom.setMaximumHeight(CUSTOM_BOX_MAX_HEIGHT)

        # One tab per file format (<digform>), plus a "+" tab at the end.
        # The tabs are only shown while "available online" is chosen (see
        # update_option_fields).
        self.formats = []
        self.format_tabs = FormatTabWidget()
        self.format_tabs.setObjectName("format_tabs")
        self.format_tabs.setElideMode(Qt.ElideRight)
        self.add_tab = QWidget()
        self.add_tab.setObjectName("tab_add_format")
        self.format_tabs.addTab(self.add_tab, "+")
        self.ui.horizontalLayout_6.addWidget(self.format_tabs)
        self.add_format()

        # Selecting the "+" tab adds a format. The x on each tab removes it
        # (see update_format_tabs).
        self.format_tabs.currentChanged.connect(self.on_format_tab_changed)

        # Rarely used, record-level fields below the data fees box.
        self.dist_details = CollapsibleSection(
            "More distribution details (resource description, "
            "technical prerequisites)"
        )
        form = make_detail_form(self.dist_details)
        self.fgdc_resdesc = add_detail_row(
            form, "Resource description:", "resdesc", multiline=True
        )
        self.fgdc_techpreq = add_detail_row(
            form, "Technical prerequisites:", "techpreq", multiline=True
        )
        right_column = self.ui.verticalLayout_6
        right_column.insertWidget(right_column.count() - 1,
                                  self.dist_details)
        self.dist_details.expanded_changed.connect(
            lambda expanded: self.updateGeometry()
        )

        # No option is chosen yet, so none of its fields are shown.
        self.update_option_fields()

        # Give the tab labels the same font as the rest of the form.
        self.update_tab_font()

    def set_stylesheet(self, recursive=False):
        """
        Description:
            Applies the standard stylesheet, then refreshes the tab font.

        Passed arguments:
            recursive (bool): If True, also applies the styles to child
                "WizardWidget" instances.

        Returned objects:
            None

        Workflow:
            Calls the base class method, then "update_tab_font".

        Notes:
            The standard stylesheet sets fonts for labels, fields and
            buttons but not for tab bars, so the tab labels need this to
            follow the Font Size setting. This is also called before the
            tabs exist (while the form is being built), which is ignored.
        """

        WizardWidget.set_stylesheet(self, recursive=recursive)
        self.update_tab_font()

    def update_tab_font(self):
        """
        Description:
            Sets the format tab labels to the font used by the rest of the
            form (the Font Size and font family settings).

        Passed arguments:
            None

        Returned objects:
            None

        Workflow:
            Reads the two settings the way the standard stylesheet does
            and sets that font on the tab bar.

        Notes:
            Does nothing until the tab widget has been created.
        """

        if not hasattr(self, "format_tabs"):
            return

        font = QFont(utils.get_setting("fontfamily", "Arial"))
        font.setPointSize(
            platform_font_pt(int(utils.get_setting("fontsize", 9)))
        )
        self.format_tabs.tabBar().setFont(font)
        self.format_tabs.tabBar().updateGeometry()

    def add_format(self):
        """
        Description:
            Adds another file format tab, just before the "+" tab.

        Passed arguments:
            None

        Returned objects:
            tab (DigitalForm): The new, empty format widget.

        Workflow:
            Creates the widget, inserts it before the "+" tab, selects it
            and refreshes the tab labels and close buttons.

        Notes:
            Tab signals are blocked while the tab is inserted so that Qt
            moving the selection does not trigger another add.
        """

        tab = DigitalForm(parent=self)
        tab.fgdc_formname.textChanged.connect(self.update_tab_labels)
        tab.details.expanded_changed.connect(self.refresh_format_size)

        self.format_tabs.blockSignals(True)
        self.format_tabs.insertTab(len(self.formats), tab, "")
        self.formats.append(tab)
        self.format_tabs.setCurrentWidget(tab)
        self.format_tabs.blockSignals(False)

        self.update_format_tabs()
        return tab

    def on_format_tab_changed(self, index):
        """
        Description:
            Adds a new format when the "+" tab is selected.

        Passed arguments:
            index (int): Index of the newly selected tab.

        Returned objects:
            None

        Workflow:
            If the "+" placeholder was selected, adds a format tab (which
            selects it, so the empty placeholder is never left on
            screen). Otherwise refreshes the tab size.

        Notes:
            Code that removes or clears tabs blocks this signal while it
            works.
        """

        if self.format_tabs.widget(index) is self.add_tab:
            self.add_format()
        else:
            self.refresh_format_size()

    def remove_format_at(self, index, confirm=True):
        """
        Description:
            Removes the format tab at the given index.

        Passed arguments:
            index (int): Tab index of the format to remove.
            confirm (bool): If True, ask first when the tab has content.

        Returned objects:
            None

        Workflow:
            Ignores the "+" tab and the last remaining format. Asks for
            confirmation if the format has anything entered, removes the
            tab, and selects a neighbouring format.

        Notes:
            At least one format always remains.
        """

        tab = self.format_tabs.widget(index)
        if tab not in self.formats or len(self.formats) <= 1:
            return

        if confirm and tab.has_content():
            answer = QMessageBox.question(
                self,
                "Remove file format",
                "Remove this file format? Its format name, links and "
                "details will be deleted.",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            if answer != QMessageBox.Yes:
                return

        was_current = tab is self.format_tabs.currentWidget()
        self.format_tabs.blockSignals(True)
        self.format_tabs.removeTab(index)
        self.formats.remove(tab)
        tab.deleteLater()
        if was_current:
            self.format_tabs.setCurrentIndex(max(index - 1, 0))
        self.format_tabs.blockSignals(False)

        self.update_format_tabs()

    def reset_formats(self):
        """
        Description:
            Reduces the format tabs to a single, empty one.

        Passed arguments:
            None

        Returned objects:
            None

        Workflow:
            Removes every tab after the first (signals blocked), selects
            the first and clears it.

        Notes:
            Used when the form is cleared or a record is loaded.
        """

        self.format_tabs.blockSignals(True)
        for tab in self.formats[1:]:
            self.format_tabs.removeTab(self.format_tabs.indexOf(tab))
            tab.deleteLater()
        self.formats = self.formats[:1]
        self.format_tabs.setCurrentWidget(self.formats[0])
        self.format_tabs.blockSignals(False)

        self.formats[0].clear_widget()
        self.update_format_tabs()

    def load_formats(self, digforms):
        """
        Description:
            Shows one tab per <digform> element.

        Passed arguments:
            digforms (list): The <digform> elements, in order.

        Returned objects:
            None

        Workflow:
            Adds tabs until there is one per element (at least one),
            fills each from its element and selects the first tab.

        Notes:
            Expects the form to have been cleared, so it starts with a
            single empty tab.
        """

        while len(self.formats) < max(1, len(digforms)):
            self.add_format()

        for tab, digform in zip(self.formats, digforms):
            tab.from_xml(digform)

        self.format_tabs.blockSignals(True)
        self.format_tabs.setCurrentWidget(self.formats[0])
        self.format_tabs.blockSignals(False)
        self.update_format_tabs()

    def update_tab_labels(self, text=None):
        """
        Description:
            Labels each format tab with its format name.

        Passed arguments:
            text (str, optional): Ignored; supplied by the name box's
                textChanged signal.

        Returned objects:
            None

        Workflow:
            Uses the Data format text, or "Format N" while it is empty.

        Notes:
            "&" is doubled so Qt does not treat it as a shortcut marker.
        """

        for number, tab in enumerate(self.formats, start=1):
            name = tab.fgdc_formname.text().strip()
            label = name.replace("&", "&&") or "Format {}".format(number)
            self.format_tabs.setTabText(self.format_tabs.indexOf(tab), label)

    def update_format_tabs(self):
        """
        Description:
            Refreshes the tab labels, the "+" tab and the close buttons.

        Passed arguments:
            None

        Returned objects:
            None

        Workflow:
            1. Updates the labels.
            2. Colours the "+" tab and gives it a tooltip.
            3. Replaces the remove buttons: each format tab gets a small
               gray "x" while there are two or more formats, and the "+"
               tab and a lone format get none.
            4. Refreshes the tab size.

        Notes:
            The tabs are not "closable" in Qt's sense, because Qt draws
            its own close button, which is red when the mouse is over it
            and does not match the rest of the form. These are ordinary
            buttons placed on the tabs instead.
        """

        self.update_tab_labels()

        bar = self.format_tabs.tabBar()
        add_index = self.format_tabs.indexOf(self.add_tab)
        self.format_tabs.setTabToolTip(add_index, "Add another file format")
        bar.setTabTextColor(add_index, ADD_TAB_COLOR)

        # The close button goes on the side the platform normally uses.
        position = bar.style().styleHint(
            QStyle.SH_TabBar_CloseButtonPosition, None, bar
        )
        side = (QTabBar.LeftSide if position == QTabBar.LeftSide
                else QTabBar.RightSide)

        # Remove the buttons from the last update, then add new ones.
        for index in range(self.format_tabs.count()):
            old_button = bar.tabButton(index, side)
            if old_button is not None:
                bar.setTabButton(index, side, None)
                old_button.deleteLater()

        if len(self.formats) > 1:
            for tab in self.formats:
                bar.setTabButton(
                    self.format_tabs.indexOf(tab), side,
                    self.make_remove_button(tab)
                )

        self.refresh_format_size()

    def make_remove_button(self, tab):
        """
        Description:
            Creates the small "x" button shown on a format tab.

        Passed arguments:
            tab (DigitalForm): The format the button removes.

        Returned objects:
            button (QPushButton): The styled button.

        Workflow:
            Creates a fixed-size gray button that removes the given
            format when clicked.

        Notes:
            The button finds its tab's index when clicked, because
            indexes change as tabs are added and removed.
        """

        button = QPushButton("\u00d7")
        button.setToolTip("Remove this format")
        button.setCursor(Qt.PointingHandCursor)
        button.setFocusPolicy(Qt.NoFocus)
        button.setFixedSize(REMOVE_BUTTON_SIZE, REMOVE_BUTTON_SIZE)
        button.setStyleSheet(REMOVE_BUTTON_STYLE)
        button.clicked.connect(
            lambda checked=False, tab=tab:
            self.remove_format_at(self.format_tabs.indexOf(tab))
        )
        return button

    def refresh_format_size(self, expanded=None):
        """
        Description:
            Makes the tab area as tall as the selected format needs.

        Passed arguments:
            expanded (bool, optional): Ignored; supplied by a details
                section's expanded_changed signal.

        Returned objects:
            None

        Workflow:
            Asks the tab widget and this widget to recompute their size,
            which "FormatTabWidget" bases on the selected tab only.

        Notes:
            Called when the selection changes, a format is added or
            removed, or a details section opens or closes.
        """

        self.format_tabs.updateGeometry()

        # A size change inside a hidden tab page does not reach the layouts
        # around the tab widget by itself, so invalidate them here.
        group = self.ui.groupBox_3
        for layout in (self.ui.horizontalLayout_6, self.ui.horizontalLayout_7,
                       group.layout(), self.ui.verticalLayout_6):
            layout.invalidate()
        group.updateGeometry()
        self.updateGeometry()

    def clear_widget(self):
        """
        Description:
            Clears all content from this widget.

        Passed arguments:
            None

        Returned objects:
            None

        Workflow:
            Runs the base class clear, reduces the file formats to one
            empty tab and collapses the distribution details.

        Notes:
            None
        """

        WizardWidget.clear_widget(self)
        self.reset_formats()
        self.dist_details.set_expanded(False)

    def contextMenuEvent(self, event):
        """
        Description:
            Offers "Remove this format" when a format tab label is
            right-clicked.

        Passed arguments:
            event (QContextMenuEvent): The context menu event.

        Returned objects:
            None

        Workflow:
            - Format tab label (with two or more formats): a menu with
              "Remove this format", which removes that tab.
            - "+" tab label, or the only format: no menu.
            - Anywhere else: the standard WizardWidget menu.

        Notes:
            The x on each tab is the main way to remove a format; this
            menu is an extra.
        """

        bar = self.format_tabs.tabBar()
        index = -1
        if bar.isVisible():
            index = bar.tabAt(bar.mapFrom(self, event.pos()))

        if index < 0:
            WizardWidget.contextMenuEvent(self, event)
            return

        tab = self.format_tabs.widget(index)
        if tab not in self.formats or len(self.formats) <= 1:
            event.accept()
            return

        self.in_context = True
        menu = QMenu(self)
        remove_action = menu.addAction("Remove this format")
        if menu.exec_(event.globalPos()) == remove_action:
            self.remove_format_at(index)
        self.in_context = False

    def connect_events(self):
        """
        Description:
            Connect the appropriate GUI components with the corresponding
            functions.

        Passed arguments:
            None

        Returned objects:
            None

        Workflow:
            Connects radio button toggles to visibility and state
            handling functions, and the "Use SB Contact" button to the
            "pull_datasetcontact" function.

        Notes:
            None
        """

        self.ui.radio_distyes.toggled.connect(self.include_dist_contacts)
        self.ui.radio_online.toggled.connect(self.online_toggle)
        self.ui.radio_otherdist.toggled.connect(self.other_dist_toggle)
        self.ui.radio_dist.toggled.connect(self.dist_toggle)
        self.ui.button_use_sb.clicked.connect(self.pull_datasetcontact)

    def update_option_fields(self):
        """
        Description:
            Shows only the fields that the chosen distribution option
            saves.

        Passed arguments:
            None

        Returned objects:
            None

        Workflow:
            - "Available online": shows the file format tabs and the data
              fees box.
            - "Other distribution method": shows the description box.
            - "Not available online", or no option yet: shows none of
              these.

        Notes:
            Hidden fields keep what was entered, and it returns when the
            option is chosen again, but only the chosen option's fields
            are written to the file. The distributor contact, liability
            text and "More distribution details" are always shown because
            they are written for every option.
        """

        online = self.ui.radio_online.isChecked()
        other = self.ui.radio_otherdist.isChecked()

        self.format_tabs.setVisible(online)
        self.ui.group_datafees.setVisible(online)
        self.ui.fgdc_custom.setVisible(other)
        self.refresh_format_size()

    def online_toggle(self, b):
        """
        Description:
            Enables/disables elements related to online distribution.

        Passed arguments:
            b (bool): True if the radio button is checked.

        Returned objects:
            None

        Workflow:
            If checked, enables liability and fees. Then updates which
            fields are shown.

        Notes:
            None
        """

        if b:
            # Enable online specific fields.
            self.ui.fgdc_distliab.setEnabled(True)
            self.ui.fgdc_fees.setEnabled(True)

        self.update_option_fields()

    def other_dist_toggle(self, b):
        """
        Description:
            Enables/disables elements related to custom distribution.

        Passed arguments:
            b (bool): True if the radio button is checked.

        Returned objects:
            None

        Workflow:
            If checked, enables the custom text box and liability, and
            disables the fees box (as custom terms often replace fees).
            Then updates which fields are shown.

        Notes:
            None
        """

        if b:
            self.ui.fgdc_custom.setEnabled(True)
            self.ui.fgdc_fees.setEnabled(False)
            self.ui.fgdc_distliab.setEnabled(True)
        else:
            self.ui.fgdc_custom.setEnabled(False)

        self.update_option_fields()

    def dist_toggle(self, b):
        """
        Description:
            Enables/disables elements related to direct distribution.

        Passed arguments:
            b (bool): True if the radio button is checked.

        Returned objects:
            None

        Workflow:
            If checked, enables the liability field and disables fees.
            Then updates which fields are shown.

        Notes:
            None
        """

        if b:
            self.ui.fgdc_distliab.setEnabled(True)
            self.ui.fgdc_fees.setEnabled(False)
        else:
            self.ui.fgdc_distliab.setEnabled(False)

        self.update_option_fields()

    def include_dist_contacts(self, b):
        """
        Description:
            Toggles the visibility of the distribution information
            container based on the radio button state.

        Passed arguments:
            b (bool): True to show the container, False to hide it.

        Returned objects:
            None

        Workflow:
            Shows or hides the "widget_distinfo".

        Notes:
            None
        """

        if b:
            self.ui.widget_distinfo.show()
        else:
            self.ui.widget_distinfo.hide()

    def pull_datasetcontact(self):
        """
        Description:
            Loads the ScienceBase contact information from a template
            file and populates the "ContactInfo" widget.

        Passed arguments:
            None

        Returned objects:
            None

        Workflow:
            1. Locates the template XML file.
            2. Reads the file and extracts the ScienceBase contact info.
            3. Populates the "contactinfo" child widget.
            4. Displays a warning on error (e.g., file read failure).

        Notes:
            None
        """

        try:
            # Pull this contact info from our starter template file.
            template_fname = utils.get_resource_path("CSDGM_Template.xml")
            template_record = xml_utils.fname_to_node(template_fname)

            # Search for the ScienceBase contact information.
            sb_info = xml_utils.search_xpath(
                template_record, "distinfo/distrib/cntinfo"
            )

            # Populate the child widget
            self.contactinfo.from_xml(sb_info)
        except Exception:
            msg = "Having trouble getting ScienceBase contact info now.\n"
            msg += "Check internet connection or try again later."
            QMessageBox.warning(self, "Problem encountered", msg)

    def has_content(self):
        """
        Description:
            Checks if the distribution information section is marked as
            being used.

        Passed arguments:
            None

        Returned objects:
            bool: True if the "Yes" radio button is checked, False
                otherwise.

        Workflow:
            Returns the checked state of the 'Yes' radio button.

        Notes:
            None
        """

        return self.ui.radio_distyes.isChecked()

    def to_xml(self):
        """
        Description:
            Encapsulates the distribution information content into a
            single "distinfo" XML element tag.

        Passed arguments:
            None

        Returned objects:
            distinfo_node (xml.etree.ElementTree.Element): Distribution
                information element tag in XML tree.

        Workflow:
            1. Creates <distinfo> node and appends <distrib>
               (with contact info).
            2. Adds <resdesc> if text was entered.
            3. Conditionally builds <stdorder> (online, one <digform>
               per format tab), <custom> (other), or just <distliab>
               based on radio button state.
            4. Adds <techpreq> if text was entered.

        Notes:
            A format tab after the first that has nothing entered is
            left out, so clicking "+" by mistake does not add an empty
            <digform>.
        """

        # Create the parent "distinfo" XML node.
        distinfo_node = xml_utils.xml_node("distinfo")

        # Create the <distrib> node and append the contact info.
        dist = xml_utils.xml_node("distrib", parent_node=distinfo_node)
        cntinfo = self.contactinfo.to_xml()
        dist.append(cntinfo)

        # <resdesc> (resource description), if entered.
        resdesc = self.fgdc_resdesc.toPlainText().strip()
        if resdesc:
            xml_utils.xml_node("resdesc", text=resdesc,
                               parent_node=distinfo_node)

        # --- Online Distribution (<stdorder>) ---
        if self.ui.radio_online.isChecked():
            # <distliab>
            xml_utils.xml_node(
                "distliab",
                text=self.ui.fgdc_distliab.toPlainText(),
                parent_node=distinfo_node,
            )

            # <stdorder> container, with one <digform> per format tab.
            stdorder = xml_utils.xml_node("stdorder",
                                          parent_node=distinfo_node)
            for number, tab in enumerate(self.formats):
                if number == 0 or tab.has_content():
                    stdorder.append(tab.to_xml())

            # Fees
            xml_utils.xml_node(
                "fees", text=self.ui.fgdc_fees.toPlainText(),
                parent_node=stdorder
            )

        # --- Other Distribution (<custom>) ---
        if self.ui.radio_otherdist.isChecked():
            xml_utils.xml_node(
                "distliab",
                text=self.ui.fgdc_distliab.toPlainText(),
                parent_node=distinfo_node,
            )
            xml_utils.xml_node(
                "custom",
                text=self.ui.fgdc_custom.toPlainText(),
                parent_node=distinfo_node,
            )

        # --- Direct Distribution (Just <distliab>) ---
        if self.ui.radio_dist.isChecked():
            xml_utils.xml_node(
                "distliab",
                text=self.ui.fgdc_distliab.toPlainText(),
                parent_node=distinfo_node,
            )

        # <techpreq> (technical prerequisites), if entered.
        techpreq = self.fgdc_techpreq.toPlainText().strip()
        if techpreq:
            xml_utils.xml_node("techpreq", text=techpreq,
                               parent_node=distinfo_node)

        return distinfo_node

    def from_xml(self, xml_distinfo):
        """
        Description:
            Parse the XML code into the relevant distribution elements.

        Passed arguments:
            xml_distinfo (xml.etree.ElementTree.Element): The XML
                element containing the distribution information.

        Returned objects:
            None

        Workflow:
            1. Checks for "distinfo" tag and sets the "Yes" radio button.
            2. Populates "contactinfo", <resdesc> and <techpreq>, and
               opens the details section if either has text.
            3. Checks for distribution type ("distliab", "custom",
               "stdorder") to set the appropriate radio button.
            4. For online distribution, shows one format tab per
               <digform> and fills the fees.

        Notes:
            <digform> elements from every <stdorder> are shown, so none
            are lost; the fees come from the first <stdorder>.
        """

        self.original_xml = xml_distinfo
        self.clear_widget()

        if xml_distinfo.tag == "distinfo":
            self.original_xml = xml_distinfo
            self.ui.radio_distyes.setChecked(True)

            # Populate Contact Info.
            if xml_distinfo.xpath("distrib/cntinfo"):
                self.contactinfo.from_xml(xml_distinfo.xpath(
                    "distrib/cntinfo")[0])

            # Populate the record-level details; open them if used.
            utils.populate_widget_element(
                self.fgdc_resdesc, xml_distinfo, "resdesc"
            )
            utils.populate_widget_element(
                self.fgdc_techpreq, xml_distinfo, "techpreq"
            )
            if (self.fgdc_resdesc.toPlainText().strip()
                    or self.fgdc_techpreq.toPlainText().strip()):
                self.dist_details.set_expanded(True)

            # Check for Distliab (default for direct distribution).
            if xml_distinfo.xpath("distliab"):
                self.ui.radio_dist.setChecked(True)
                utils.populate_widget_element(
                    widget=self.ui.fgdc_distliab, element=xml_distinfo,
                    xpath="distliab"
                )
                self.ui.fgdc_distliab.sizeChange()

            # Check for Custom (other distribution).
            if xml_distinfo.xpath("custom"):
                self.ui.radio_otherdist.setChecked(True)
                utils.populate_widget_element(
                    widget=self.ui.fgdc_custom, element=xml_distinfo,
                    xpath="custom"
                )

            # Check for Stdorder (online distribution).
            if xml_distinfo.xpath("stdorder"):
                self.ui.radio_online.setChecked(True)

                # One tab per <digform>.
                self.load_formats(xml_distinfo.findall("stdorder/digform"))

                # Populate Fees.
                utils.populate_widget_element(
                    widget=self.ui.fgdc_fees,
                    element=xml_distinfo,
                    xpath="stdorder/fees",
                )


if __name__ == "__main__":
    """
    Run the code as a stand alone application without importing script.
    """

    # Helper to launch the widget for testing.
    utils.launch_widget(DistInfo, "DistInfo testing")
