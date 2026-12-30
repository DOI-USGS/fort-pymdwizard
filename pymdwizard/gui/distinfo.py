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

# Standard python libraries.
from copy import deepcopy

# Non-standard python libraries.
try:
    from PyQt5.QtWidgets import QMessageBox
except ImportError as err:
    raise ImportError(err, __file__)

# Custom import/libraries.
try:
    from pymdwizard.core import (utils, xml_utils)
    from pymdwizard.gui.wiz_widget import WizardWidget
    from pymdwizard.gui.ui_files import UI_distinfo
    from pymdwizard.gui.ContactInfo import ContactInfo
    from pymdwizard.gui.metainfo import MetaInfo
    from pymdwizard.gui.repeating_element import RepeatingElement
    from pymdwizard.gui.card_columns import CardColumns, PAGE_MARGINS
    from pymdwizard.gui.jump_bar import add_jump_bar
    from pymdwizard.gui.option_rows import make_option_rows
    from pymdwizard.gui.styles import cards, spacing
except ImportError as err:
    raise ImportError(err, __file__)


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
        2. Manages multiple distribution URLs using "RepeatingElement".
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
            Initializes the UI, creates child widgets ("ContactInfo",
            "MetaInfo"), embeds the "ContactInfo" widget, creates the
            "RepeatingElement" for URLs, and adds an initial URL field.

        Notes:
            None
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

        # The box for another distribution method opens when that choice is
        # selected (other_dist_toggle).
        self.ui.other_indent.hide()

        # The three ways to get the data are quiet option rows: a click
        # anywhere on a row chooses it.
        self.access_rows = make_option_rows(self.ui.verticalLayout, [
            (self.ui.radio_online, [self.ui.online_indent]),
            (self.ui.radio_dist, [self.ui.dist_indent]),
            (self.ui.radio_otherdist, [self.ui.other_indent]),
        ])

        # Create a vertical container for formname and networkr list
        from PyQt5.QtWidgets import QLabel, QLineEdit, QHBoxLayout, QVBoxLayout, QWidget
        online_container = QWidget()
        online_vlayout = QVBoxLayout(online_container)
        online_vlayout.setContentsMargins(0, 0, 0, 0)

        # Add formname input field
        self.formname_widget = QWidget()
        formname_layout = QVBoxLayout(self.formname_widget)
        formname_layout.setContentsMargins(0, 0, 0, 0)
        formname_layout.setSpacing(4)
        formname_label = QLabel("Data format")
        formname_label.setProperty("class", "bold")
        self.fgdc_formname = QLineEdit()
        self.fgdc_formname.setEnabled(False)
        self.fgdc_formname.setObjectName("fgdc_formname")
        formname_label.setBuddy(self.fgdc_formname)
        formname_layout.addWidget(formname_label)
        formname_layout.addWidget(self.fgdc_formname)
        online_vlayout.addWidget(self.formname_widget)

        # Initialize the RepeatingElement for distribution URLs (networkr).
        # The URL list gets a label above it like every other field; its own
        # row then holds only the add and remove buttons, and each URL field
        # has no label of its own beside it.
        # The label and the list use the same spacing as the Data format
        # label and field above.
        networkr_widget = QWidget()
        networkr_layout = QVBoxLayout(networkr_widget)
        networkr_layout.setContentsMargins(0, 0, 0, 0)
        networkr_layout.setSpacing(4)
        networkr_label = QLabel("URL of the website or GIS service")
        networkr_label.setProperty("class", "bold")
        networkr_layout.addWidget(networkr_label)
        self.networkr_list = RepeatingElement(
            add_text="Add another URL",
            link_style=True,
            widget_kwargs={"label": "", "line_name": "fgdc_networkr"},
        )
        self.networkr_list.add_another()
        networkr_layout.addWidget(self.networkr_list)
        online_vlayout.addWidget(networkr_widget)

        # Add the container to the layout.
        self.ui.horizontalLayout_6.addWidget(online_container)

        # The three cards of the distribution details, in the order they have
        # had: the distributor on the left on a wide window, the ways to get
        # the data and the liability and fees on the right. They are in one
        # column on a narrow window. The "Will this dataset be shared?" card
        # stays above them, always visible, and is not part of the columns.
        self.card_entries = [
            ("Distributor", self.ui.fgdc_distrib),
            ("How others get the data", self.ui.groupBox_3),
            ("Liability and fees", self.ui.group_terms),
        ]
        cards.set_cards([self.ui.group_shared])
        cards.set_cards([card for _label, card in self.card_entries])
        # The gaps inside the cards (labels, help lines, fields, choices).
        for card in [self.ui.group_shared] + [c for _l, c in self.card_entries]:
            spacing.tidy_card(card)
        self.card_columns = CardColumns(
            [card for _label, card in self.card_entries],
            parent=self.ui.widget_distinfo,
        )
        cards_layout = self.ui.widget_distinfo.layout()
        cards_layout.setContentsMargins(0, 0, 0, 0)
        while cards_layout.count():
            cards_layout.takeAt(0)      # the cards stay alive, children of the widget
        cards_layout.addWidget(self.card_columns)
        self.ui.verticalLayout_3.setContentsMargins(*PAGE_MARGINS)
        # The sharing card and the cards below it are as far apart as cards.
        self.ui.verticalLayout_3.setSpacing(spacing.CARD_GAP)
        self.jump_bar = add_jump_bar(
            self.ui.verticalLayout_10, self.ui.scrollArea,
            self.card_entries, parent=self, margins=PAGE_MARGINS,
        )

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

    def online_toggle(self, b):
        """
        Description:
            Enables/disables elements related to online distribution.

        Passed arguments:
            b (bool): True if the radio button is checked.

        Returned objects:
            None

        Workflow:
            If checked, enables/shows formname, URL list, liability, and fees.
            If unchecked, disables/hides formname and URL list.

        Notes:
            None
        """

        if b:
            # Enable/show online specific fields.
            self.fgdc_formname.setEnabled(True)
            self.networkr_list.setEnabled(True)
            self.ui.fgdc_distliab.setEnabled(True)
            self.ui.fgdc_fees.setEnabled(True)
        else:
            # Disable formname and URL list.
            self.fgdc_formname.setEnabled(False)
            self.networkr_list.setEnabled(False)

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

        Notes:
            None
        """

        self.ui.other_indent.setVisible(b)
        if b:
            self.ui.fgdc_custom.setEnabled(True)
            self.ui.fgdc_fees.setEnabled(False)
            self.ui.fgdc_distliab.setEnabled(True)
        else:
            self.ui.fgdc_custom.setEnabled(False)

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

        Notes:
            None
        """

        if b:
            self.ui.fgdc_distliab.setEnabled(True)
            self.ui.fgdc_fees.setEnabled(False)
        else:
            self.ui.fgdc_distliab.setEnabled(False)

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
        # The jump bar lists only the cards that are shown.
        self.jump_bar.refresh()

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
            2. Re-inserts legacy tags like <resdesc> and <techpreq>.
            3. Conditionally builds <stdorder> (online), <custom>
               (other), or just <distliab> based on radio button state.

        Notes:
            None
        """

        # Create the parent "distinfo" XML node.
        distinfo_node = xml_utils.xml_node("distinfo")

        # Create the <distrib> node and append the contact info.
        dist = xml_utils.xml_node("distrib", parent_node=distinfo_node)
        cntinfo = self.contactinfo.to_xml()
        dist.append(cntinfo)

        # Re-insert original <resdesc> if it exists.
        if self.original_xml is not None:
            resdesc = xml_utils.search_xpath(self.original_xml, "resdesc")
            if resdesc is not None:
                resdesc.tail = None
                distinfo_node.append(deepcopy(resdesc))

        # --- Online Distribution (<stdorder>) ---
        if self.ui.radio_online.isChecked():
            # <distliab>
            xml_utils.xml_node(
                "distliab",
                text=self.ui.fgdc_distliab.toPlainText(),
                parent_node=distinfo_node,
            )

            # <stdorder> container
            stdorder = xml_utils.xml_node("stdorder",
                                          parent_node=distinfo_node)
            digform = xml_utils.xml_node("digform",
                                         parent_node=stdorder)

            # Create <digtinfo> with <formname> from widget
            digtinfo = xml_utils.xml_node("digtinfo",
                                          parent_node=digform)
            formname_text = self.fgdc_formname.text() or "Digital Data"
            xml_utils.xml_node(
                "formname", parent_node=digtinfo, text=formname_text
            )

            # Re-insert optional digtinfo children (formvern, formverd, etc.)
            if self.original_xml is not None:
                original_digtinfo = xml_utils.search_xpath(
                    self.original_xml, "stdorder/digform/digtinfo"
                )
                if original_digtinfo is not None:
                    for child in original_digtinfo:
                        if child.tag != "formname":
                            child_copy = deepcopy(child)
                            child_copy.tail = None
                            digtinfo.append(child_copy)

            # <digtopt> -> <onlinopt> -> <computer> -> <networka>.
            digtopt = xml_utils.xml_node("digtopt", parent_node=digform)
            onlinopt = xml_utils.xml_node("onlinopt", parent_node=digtopt)
            computer = xml_utils.xml_node("computer", parent_node=onlinopt)
            networka = xml_utils.xml_node("networka", parent_node=computer)

            # Insert all <networkr> nodes from the repeating element.
            for networkr in self.networkr_list.get_widgets():
                if networkr.text() != "":
                    xml_utils.xml_node(
                        "networkr", parent_node=networka,
                        text=networkr.text()
                    )

            # Fees
            xml_utils.xml_node(
                "fees", text=self.ui.fgdc_fees.toPlainText(),
                parent_node=stdorder
            )

            # Re-insert optional online attributes (<accinstr>, <oncomp>).
            if self.original_xml is not None:
                accinstr = xml_utils.search_xpath(
                    self.original_xml,
                    "stdorder/digform/digtopt/onlinopt/accinstr",
                )
                if accinstr is not None:
                    accinstr.tail = None
                    onlinopt.append(deepcopy(accinstr))
            if self.original_xml is not None:
                oncomp = xml_utils.search_xpath(
                    self.original_xml,
                    "stdorder/digform/digtopt/onlinopt/oncomp",
                )
                if oncomp is not None:
                    oncomp.tail = None
                    onlinopt.append(deepcopy(oncomp))

            # Re-insert any additional <digform> elements beyond the first one
            if self.original_xml is not None:
                additional_digforms = self.original_xml.xpath("stdorder/digform")[1:]
                for digform in additional_digforms:
                    digform_copy = deepcopy(digform)
                    digform_copy.tail = None
                    stdorder.append(digform_copy)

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

        # Re-insert original <techpreq> if it exists.
        if self.original_xml is not None:
            techpreq = xml_utils.search_xpath(self.original_xml,
                                              "techpreq")
            if techpreq is not None:
                techpreq.tail = None
                distinfo_node.append(deepcopy(techpreq))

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
            2. Populates "contactinfo".
            3. Checks for distribution type ("distliab", "custom",
               "stdorder") to set the appropriate radio button.
            4. Populates fields like liability, fees, and the list of
               "networkr" URLs.

        Notes:
            None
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

                # Populate formname from first <digform>
                utils.populate_widget_element(
                    widget=self.fgdc_formname,
                    element=xml_distinfo,
                    xpath="stdorder/digform[1]/digtinfo/formname",
                )

                # Find all <networkr> URLs from the first <digform> only.
                networkrs = xml_distinfo.findall(
                    "stdorder/digform[1]/digtopt/"
                    "onlinopt/computer/networka/networkr"
                )

                if networkrs:
                    # Clear default and add widgets for each URL found.
                    self.networkr_list.clear_widgets(add_another=False)

                    for networkr in networkrs:
                        networkr_widget = self.networkr_list.add_another()
                        networkr_widget.setText(networkr.text)
                else:
                    # If none found, keep the default single empty widget.
                    self.networkr_list.add_another()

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
