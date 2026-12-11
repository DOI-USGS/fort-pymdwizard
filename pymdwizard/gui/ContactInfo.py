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
from html import escape

# Non-standard python libraries.
try:
    from PyQt5.QtCore import Qt
    from PyQt5.QtWidgets import (QDialog, QMessageBox, QLineEdit, QComboBox,
                                 QRadioButton)
except ImportError as err:
    raise ImportError(err, __file__)

# Custom import/libraries.
try:
    from pymdwizard.core import (utils, xml_utils)
    from pymdwizard.core.xml_utils import xml_node
    from pymdwizard.gui.wiz_widget import WizardWidget
    from pymdwizard.gui.repeating_element import RepeatingElement
    from pymdwizard.gui.ui_files import (UI_ContactInfo,
                                         UI_USGSContactImporter)
except ImportError as err:
    raise ImportError(err, __file__)


class ContactInfo(WizardWidget):
    """
    Description:
        A widget for managing the FGDC "contact information" ("cntinfo")
        metadata element. Inherits from QgsWizardWidget.

    Passed arguments:
        None

    Returned objects:
        None

    Workflow:
        Manages UI elements for contact details (person/org, address,
        phone, email), supports importing USGS contacts via a dialog,
        and performs XML conversion.

    Notes:
        Relies on PyQt's dynamic layout manipulation in
        "switch_primary".
    """

    # Class attributes.
    drag_label = "Contact Information <cntinfo>"
    acceptable_tags = ["ptcontac", "cntinfo"]

    ui_class = UI_ContactInfo.Ui_USGSContactInfoWidget

    def build_ui(self):
        """
        Description:
            Builds the widget from the generated UI class, then replaces
            the single email box with a repeating list of email boxes.

        Passed arguments:
            None

        Returned objects:
            None

        Workflow:
            1. Runs the base class build (generated UI and drag-drop).
            2. Removes the "fgdc_cntemail" line edit from its layout.
            3. Inserts a compact "RepeatingElement" in its place,
               starting with one empty email box. The list supplies its
               own small "+" and "-" buttons at the right end of the row.
            4. Removes the fixed spacer that used to end the row, so the
               boxes still line up with the other fields.

        Notes:
            The FGDC <cntemail> element can occur more than once.
            The list is created in code, like the other repeating lists
            in the wizard, because its small "+" and "-" buttons are set
            up by RepeatingElement and are not part of the generated .ui
            file. The email boxes keep the object name "fgdc_cntemail" so
            tooltips and validation highlighting find them as before.
        """

        WizardWidget.build_ui(self)

        # Take the generated single-line email box out of its layout.
        email_layout = self.ui.horizontalLayout_7
        single_email = self.ui.fgdc_cntemail
        email_layout.removeWidget(single_email)
        single_email.setParent(None)
        single_email.deleteLater()

        # Drop the attribute so utils.populate_widget does not try to
        # fill a deleted widget; from_xml fills the list explicitly.
        del self.ui.fgdc_cntemail

        # Boxes are created through add_email so that every one, including
        # those made by the "+" button, a load or a clear, gets the FGDC
        # tooltip and drag-drop event filters. compact=True puts small "+"
        # and "-" buttons at the right end of the rows instead of the large
        # Add/Remove buttons, since a second email is uncommon.
        self.cntemail_list = RepeatingElement(
            widget_kwargs={
                "label": "",
                "line_name": "fgdc_cntemail",
                "spellings": False,
            },
            add_another=self.add_email,
            compact=True,
            add_tooltip="Add another email address",
            remove_tooltip="Remove the last email address",
        )
        email_layout.insertWidget(0, self.cntemail_list)

        # The list now holds the "+" and "-" buttons itself, so remove the
        # fixed spacer that used to reserve that spot at the right end of
        # the row. The boxes keep lining up with the other fields.
        for index in range(email_layout.count()):
            if email_layout.itemAt(index).spacerItem() is not None:
                email_layout.takeAt(index)
                break

        self.cntemail_list.add_another()

    def add_email(self, clicked=None, tab_label=""):
        """
        Description:
            Adds one email box to the repeating list and applies the
            tooltips and drag-drop event filters to it.

        Passed arguments:
            clicked (bool, optional): Ignored; supplied by the "+"
                button's clicked signal.
            tab_label (str, optional): Ignored; the list is not tabbed.

        Returned objects:
            widget (DefaultWidget): The new email box.

        Workflow:
            Calls "RepeatingElement.add_another", hides the box's own
            label so it lines up with the other fields, runs
            "setup_dragdrop" on this widget so the new box is covered,
            then repositions the list's "+" and "-" buttons.

        Notes:
            Installed as the list's "add_another", which the "+" button,
            "clear_widgets" and "from_xml" all call.
        """

        widget = RepeatingElement.add_another(self.cntemail_list)

        # The section already has an "Email Address" label above the list,
        # so hide this box's own (empty) label and its margins. Otherwise
        # the box is indented relative to the other fields.
        widget.qlbl.hide()
        widget.layout.setContentsMargins(0, 1, 0, 1)

        self.setup_dragdrop(self)

        # The row height may have changed; refresh the button positions.
        self.cntemail_list.update_compact_buttons()
        return widget

    def set_email_hint(self, text):
        """
        Description:
            Adds a short hint after the "Email Address" label, in
            smaller, gray italic text so it does not compete with the
            label.

        Passed arguments:
            text (str): The hint text.

        Returned objects:
            None

        Workflow:
            Rewrites the label as rich text: the original label text
            followed by the hint in parentheses.

        Notes:
            The hint is always visible, so it still shows when the email
            boxes are filled by an import or a loaded record. It is
            display text only and is not written to the XML.
        """

        label = self.ui.label_18
        label.setTextFormat(Qt.RichText)
        label.setText(
            '{} <span style="font-size:small; font-style:italic; '
            'color:#808080;">({})</span>'.format(
                escape(label.text()), escape(text)
            )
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
            Connects the 'Import USGS Contact' button to the lookup
            dialog and the person/organization radio button to the
            layout switch function.

        Notes:
            None
        """

        # Connect the import button to the lookup function.
        self.ui.btn_import_contact.clicked.connect(self.find_usgs_contact)

        # Store a reference to the layout that holds the person/org.
        self.per_or_org = self.ui.fgdc_cntperp

        # Connect the person radio button to the primary switch.
        self.ui.rbtn_perp.toggled.connect(self.switch_primary)

    def find_usgs_contact(self):
        """
        Description:
            Initializes and displays the USGS contact lookup dialog.

        Passed arguments:
            None

        Returned objects:
            None

        Workflow:
            Creates the dialog, loads its UI, connects the OK/Cancel
            buttons, sets the window icon, and displays the dialog.

        Notes:
            None
        """

        # Create the dialog instance.
        self.usgs_contact = QDialog(parent=self)
        utils.set_window_icon(self.usgs_contact)

        # Load the dialog UI.
        self.usgs_contact_ui = UI_USGSContactImporter.Ui_ImportUsgsUser()
        self.usgs_contact_ui.setupUi(self.usgs_contact)

        # Connect dialog buttons to handlers.
        self.usgs_contact_ui.btn_OK.clicked.connect(self.add_contact)
        self.usgs_contact_ui.btn_cancel.clicked.connect(self.cancel)
        utils.set_window_icon(self.usgs_contact)

        # Show the dialog.
        self.usgs_contact.show()

    def add_contact(self):
        """
        Description:
            Fetches USGS contact information based on a provided
            username, loads it into the widget, or shows an error.

        Passed arguments:
            None

        Returned objects:
            None

        Workflow:
            1. Gets username and appends "@usgs.gov" if missing.
            2. Fetches contact data as XML.
            3. If successful, loads data into the widget and closes
               the dialog.
            4. If unsuccessful, displays an appropriate error message.

        Notes:
            None
        """

        # Retrieve username.
        username = self.usgs_contact_ui.le_usgs_ad_name.text()

        # Add "@usgs.gov" if it is not present
        if "@" not in username:
            username = username + "@usgs.gov"
        if not username:
            return

        try:
            # Retrieve contact info from USGS directory as XML.
            cntperp = utils.get_usgs_contact_info(username, as_dictionary=False)

            # Check if contact content is actually present.
            if list(list(cntperp)[0])[0].text.strip():
                # Load the XML into the widget and close the dialog.
                self.from_xml(cntperp)
                self.usgs_contact.deleteLater()
            else:
                # Show error message if name not found.
                msg = QMessageBox(self)
                utils.set_window_icon(msg)
                msg.setIcon(QMessageBox.Information)
                msg.setText("'{}' Not Found".format(username))
                msg.setInformativeText(
                    "The Metadata Wizard was unable to locate the "
                    "provided user name in the USGS directory"
                )
                msg.setWindowTitle("Name Not Found")
                msg.setStandardButtons(QMessageBox.Ok)
                msg.exec_()
        except (ConnectionError, TimeoutError, Exception):
            # Show error for connection/unexpected issues.
            msg_text = (
                "Make sure there is a working Internet connection or "
                "try again later."
            )
            msg = QMessageBox(self)
            utils.set_window_icon(msg)
            msg.setIcon(QMessageBox.Information)
            msg.setText(
                "Issue encountered while searching contact information."
            )
            msg.setInformativeText(msg_text)
            msg.setWindowTitle("Problem encountered")
            msg.setStandardButtons(QMessageBox.Ok)
            msg.exec_()

    def cancel(self):
        """
        Description:
            Closes and deletes the USGS contact lookup dialog.

        Passed arguments:
            None

        Returned objects:
            None

        Workflow:
            Schedules the dialog for deletion.

        Notes:
            None
        """

        self.usgs_contact.deleteLater()

    def switch_primary(self):
        """
        Description:
            Switches the UI layout to designate either Person or
            Organization as the primary contact entity.

        Passed arguments:
            None

        Returned objects:
            None

        Workflow:
            Dynamically moves QLabel and QLineEdit widgets within the
            required and optional layout containers to reflect the
            selected primary entity.

        Notes:
            Relies on PyQt's layout insertWidget method.
        """

        # If 'Person' radio button is checked, make person primary
        if self.ui.rbtn_perp.isChecked():
            # Move Person label and field to required layout.
            self.per_or_org.layout().insertWidget(0, self.ui.lbl_cntper)
            self.ui.required_horizontal_layout.insertWidget(
                0, self.ui.fgdc_cntper
            )

            # Move Organization label and field to optional layout.
            self.per_or_org.layout().insertWidget(2, self.ui.lbl_cntorg)
            self.ui.optional_horizontal_layout.insertWidget(
                0, self.ui.fgdc_cntorg
            )

        # If "Organization" radio button is checked, make organization primary.
        else:
            # Move Organization label and field to required layout.
            self.per_or_org.layout().insertWidget(0, self.ui.lbl_cntorg)
            self.ui.required_horizontal_layout.insertWidget(
                0, self.ui.fgdc_cntorg
            )
            # Move Person label and field to optional layout.
            self.per_or_org.layout().insertWidget(2, self.ui.lbl_cntper)
            self.ui.optional_horizontal_layout.insertWidget(
                0, self.ui.fgdc_cntper
            )

    def to_xml(self):
        """
        Description:
            Encapsulates the widget's content into an XML "cntinfo"
            element tag.

        Passed arguments:
            None

        Returned objects:
            cntinfo (xml.etree.ElementTree.Element): Contact
                information element tag in XML tree.

        Workflow:
            Constructs the "cntinfo" node, handling person/org details
            conditionally based on radio button state, then processes
            position, address (up to 3 lines), city/state/postal,
            country, and electronic contact info.

        Notes:
            Assumes "xml_node" is available. Uses "findChild" to
            retrieve values from various UI elements.
        """

        # Create the parent "cntinfo" XML node.
        cntinfo = xml_node("cntinfo")

        # Get values for person and organization.
        cntper_str = self.findChild(QLineEdit, "fgdc_cntper").text()
        cntorg_str = self.findChild(QLineEdit, "fgdc_cntorg").text()

        # Check which entity is primary (Person or Organization).
        rbtn_perp = self.findChild(QRadioButton, "rbtn_perp")
        if rbtn_perp.isChecked():
            # Person primary: <cntperp>.
            cntperp = xml_node("cntperp", parent_node=cntinfo)
            xml_node("cntper", cntper_str, cntperp)
            if cntorg_str:
                xml_node("cntorg", cntorg_str, cntperp)
        else:
            # Organization primary: <cntorgp>.
            cntorgp = xml_node("cntorgp", parent_node=cntinfo)
            xml_node("cntorg", cntorg_str, cntorgp)
            if cntper_str:
                xml_node("cntper", cntper_str, cntorgp)

        # Add Contact Position (<cntpos>).
        cntpos_str = self.findChild(QLineEdit, "fgdc_cntpos").text()
        if cntpos_str:
            xml_node("cntpos", cntpos_str, cntinfo)

        # Add Contact Address (<cntaddr>).
        cntaddr = xml_node("cntaddr", parent_node=cntinfo)

        # Add Address Type (<addrtype>).
        addrtype_str = self.findChild(QComboBox,
                                      "fgdc_addrtype").currentText()
        xml_node("addrtype", addrtype_str, cntaddr)

        # Add Address Lines (up to 3).
        address_str = self.findChild(QLineEdit, "fgdc_address").text()
        xml_node("address", address_str, cntaddr)
        address2_str = self.findChild(QLineEdit, "fgdc_address2").text()

        if address2_str:
            xml_node("address", address2_str, cntaddr)
        address3_str = self.findChild(QLineEdit, "fgdc_address3").text()
        if address3_str:
            xml_node("address", address3_str, cntaddr)

        # Add City, State, Postal Code.
        for label in ["city", "state", "postal"]:
            widget_str = self.findChild(QLineEdit,
                                        "fgdc_" + label).text()
            try:
                # Create XML node if text is present.
                xml_node(label, widget_str, cntaddr)
            except Exception:
                pass

        # Add Country.
        country_str = self.ui.fgdc_country.text()
        if country_str:
            xml_node("country", country_str, cntaddr)

        # Add Voice and Fax.
        for label in ["cntvoice", "cntfax"]:
            widget_str = self.findChild(QLineEdit,
                                        "fgdc_" + label).text()
            try:
                # cntvoice is required, others only if text is present.
                if label == "cntvoice" or widget_str:
                    xml_node(label, widget_str, cntinfo)
            except Exception:
                pass

        # Add Email (<cntemail> can repeat); skip empty boxes.
        for email_widget in self.cntemail_list.get_widgets():
            email_str = email_widget.text().strip()
            if email_str:
                xml_node("cntemail", email_str, cntinfo)

        # Add Contact Instructions. Optional, and last in the FGDC sequence
        # (after hours, which this form does not edit), so write it only when
        # there is text.
        cntinst_str = self.ui.fgdc_cntinst.text().strip()
        if cntinst_str:
            xml_node("cntinst", cntinst_str, cntinfo)

        return cntinfo

    def from_xml(self, contact_information):
        """
        Description:
            Parse the XML code into the relevant contact information
            elements.

        Passed arguments:
            contact_information (xml.etree.ElementTree.Element): The
                XML element containing contact details ("cntinfo" or
                "ptcontac").

        Returned objects:
            None

        Workflow:
            1. Clears existing content.
            2. Uses "node_to_dict" and "populate_widget" to fill most
               fields.
            3. Manually handles multi-line addresses and complex
               person/organization grouping (<cntperp> or <cntorgp>).

        Notes:
            Uses "xml_utils.search_xpath" for address lines.
        """

        self.clear_widget()

        # Convert the XML node to a dictionary for easy field population.
        contact_dict = xml_utils.node_to_dict(contact_information)

        # Populate simple fields (e.g., position, voice, email).
        utils.populate_widget(self, contact_dict)

        # Manually handle multiple email addresses: node_to_dict keeps
        # only the last <cntemail>, so fill the repeating list directly.
        emails = contact_information.xpath(".//cntemail")
        self.cntemail_list.clear_widgets(add_another=False)
        for email in emails:
            self.cntemail_list.add_another().setText(email.text or "")
        if not emails:
            self.cntemail_list.add_another()

        # Manually handle multiple address lines.
        addresses = xml_utils.search_xpath(
            contact_information, "cntaddr/address", only_first=False
        )
        if len(addresses) >= 1:
            self.ui.fgdc_address.setText(addresses[0].text)
        if len(addresses) >= 2:
            self.ui.fgdc_address2.setText(addresses[1].text)
        if len(addresses) >= 3:
            self.ui.fgdc_address3.setText(addresses[2].text)

        addrtype_widget = self.findChild(QComboBox, "fgdc_addrtype")

        # Dig into the dictionary structure to find necessary details.
        if "cntinfo" in contact_dict:
            contact_dict = contact_dict["cntinfo"]
        if "fgdc_cntinfo" in contact_dict:
            contact_dict = contact_dict["fgdc_cntinfo"]

        # Set address type.
        try:
            addrtype = contact_dict["fgdc_cntaddr"]["fgdc_addrtype"]
            addrtype_widget.setEditText(addrtype)
        except KeyError:
            pass

        # Set the correct primary radio button.
        try:
            if "fgdc_cntorgp" in contact_dict:
                rbtn_orgp = self.findChild(QRadioButton, "rbtn_orgp")
                rbtn_orgp.setChecked(True)
            elif "fgdc_cntperp" in contact_dict:
                rbtn_perp = self.findChild(QRadioButton, "rbtn_perp")
                rbtn_perp.setChecked(True)
        except KeyError:
            pass


if __name__ == "__main__":
    """
    Run the code as a stand alone application without importing script.
    """

    # Helper to launch the widget for testing.
    utils.launch_widget(ContactInfo)
