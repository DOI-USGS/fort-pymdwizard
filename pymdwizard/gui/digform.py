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
    from PyQt5.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QVBoxLayout
except ImportError as err:
    raise ImportError(err, __file__)

# Custom import/libraries.
try:
    from pymdwizard.core import (utils, xml_utils)
    from pymdwizard.core.xml_utils import xml_node
    from pymdwizard.gui.wiz_widget import WizardWidget
    from pymdwizard.gui.repeating_element import RepeatingElement
    from pymdwizard.gui.collapsible_section import (CollapsibleSection,
                                                    make_detail_form,
                                                    add_detail_row)
except ImportError as err:
    raise ImportError(err, __file__)

# Used when the Data format box is left empty, because <formname> is required.
DEFAULT_FORMNAME = "Digital Data"


class DigitalForm(WizardWidget):
    """
    Description:
        A widget for managing one FGDC "digital form" ("digform")
        element: a file format and the online link(s) where it can be
        obtained. Inherits from WizardWidget.

    Passed arguments:
        parent (QWidget, optional): The parent widget.

    Returned objects:
        None

    Workflow:
        1. Shows the format name and a list of URLs ("networkr").
        2. Keeps rarely used fields (version, specification, description,
           size, decompression instructions and access instructions) in a
           collapsed "More format details" section that opens by itself
           when the loaded record has content in them.
        3. Writes one <digform> element.

    Notes:
        "DistInfo" shows one of these per tab. Parts of a loaded <digform>
        that this form has no field for (a version date, the "oncomp"
        element and any offline <digtopt>) are copied back unchanged so
        they are not lost.
    """

    # Class attributes.
    drag_label = "Digital Form <digform>"
    acceptable_tags = ["digform"]

    def build_ui(self):
        """
        Description:
            Builds this widget's graphical user interface in code.

        Passed arguments:
            None

        Returned objects:
            None

        Workflow:
            Creates the format name box, the compact URL list and the
            collapsed details section.

        Notes:
            There is no generated UI class for this widget.
        """

        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(4)

        # Data format.
        format_row = QHBoxLayout()
        format_row.setContentsMargins(0, 0, 0, 0)
        format_label = QLabel("Data format:")
        format_label.setObjectName("help_formname")
        self.fgdc_formname = QLineEdit()
        self.fgdc_formname.setObjectName("fgdc_formname")
        format_row.addWidget(format_label)
        format_row.addWidget(self.fgdc_formname)
        layout.addLayout(format_row)

        # Extra space here so the italic URL text below reads as a heading
        # for the URL field under it, not as a caption for the format name.
        layout.addSpacing(8)

        # Online links, with small "+" and "-" buttons.
        self.networkr_list = RepeatingElement(
            italic_text="URL(s) of website or GIS service",
            widget_kwargs={"label": "URL", "line_name": "fgdc_networkr"},
            compact=True,
            prominent=True,
            add_tooltip="Add another URL",
            remove_tooltip="Remove the last URL",
        )
        self.networkr_list.add_another()
        layout.addWidget(self.networkr_list)

        # Rarely used fields, collapsed until they are needed.
        self.details = CollapsibleSection("More format details")
        form = make_detail_form(self.details)
        self.fgdc_formvern = add_detail_row(form, "Version:", "formvern")
        self.fgdc_formspec = add_detail_row(form, "Specification:",
                                            "formspec")
        self.fgdc_formcont = add_detail_row(form, "Description:", "formcont",
                                            multiline=True)
        self.fgdc_transize = add_detail_row(form, "File size (MB):",
                                            "transize")
        # "filedec" is missing from the FGDC tooltip lookup, so it gets its
        # own tooltip and is cleared by this widget (see clear_widget).
        self.fgdc_filedec = add_detail_row(
            form, "Decompression:", "filedec",
            tooltip="File Decompression Technique",
        )
        self.fgdc_accinstr = add_detail_row(form, "Access instructions:",
                                            "accinstr", multiline=True)
        layout.addWidget(self.details)

        # Apply drag-drop event filters, tooltips and the stylesheet.
        self.setup_dragdrop(self)

    def detail_fields(self):
        """
        Description:
            Returns the fields inside the "More format details" section.

        Passed arguments:
            None

        Returned objects:
            list: The detail field widgets.

        Workflow:
            Returns the stored widgets in form order.

        Notes:
            None
        """

        return [
            self.fgdc_formvern,
            self.fgdc_formspec,
            self.fgdc_formcont,
            self.fgdc_transize,
            self.fgdc_filedec,
            self.fgdc_accinstr,
        ]

    @staticmethod
    def _text_of(field):
        """
        Description:
            Returns the stripped text of a line edit or multi-line box.

        Passed arguments:
            field (QLineEdit or QPlainTextEdit): The field.

        Returned objects:
            str: The text, without leading or trailing whitespace.

        Workflow:
            Uses "toPlainText" when the field has it, otherwise "text".

        Notes:
            None
        """

        if hasattr(field, "toPlainText"):
            return field.toPlainText().strip()
        return field.text().strip()

    def urls(self):
        """
        Description:
            Returns the non-empty URLs entered for this format.

        Passed arguments:
            None

        Returned objects:
            list of str: The URLs in order.

        Workflow:
            Reads each box of the URL list and drops empty ones.

        Notes:
            None
        """

        urls = [box.text().strip() for box in self.networkr_list.get_widgets()]
        return [url for url in urls if url]

    def has_content(self):
        """
        Description:
            Checks whether anything has been entered for this format.

        Passed arguments:
            None

        Returned objects:
            bool: True if the format name, a URL or any detail field has
                text.

        Workflow:
            Checks each field in turn.

        Notes:
            Used to decide whether removing a format needs a confirmation.
        """

        if self.fgdc_formname.text().strip() or self.urls():
            return True
        return any(self._text_of(field) for field in self.detail_fields())

    def clear_widget(self):
        """
        Description:
            Clears every field and collapses the details section.

        Passed arguments:
            None

        Returned objects:
            None

        Workflow:
            Runs the base class clear, which also resets the URL list to
            one empty box, then forgets the loaded <digform> and
            collapses the details.

        Notes:
            None
        """

        WizardWidget.clear_widget(self)

        # The base class only clears fields named "fgdc_..."; also clear
        # the Decompression field, which has a different name.
        for field in self.detail_fields():
            utils.set_text(field, "")

        self.original_xml = None
        self.details.set_expanded(False)

    def _first_online_digtopt(self, digform):
        """
        Description:
            Finds the <digtopt> that holds this form's online link(s).

        Passed arguments:
            digform (lxml.etree._Element): A <digform> element, or None.

        Returned objects:
            lxml.etree._Element or None: The first <digtopt> that
                contains an <onlinopt>, or None.

        Workflow:
            Searches the <digform>'s <digtopt> children in order.

        Notes:
            Other <digtopt> elements are kept as they are, not edited.
        """

        if digform is None:
            return None
        for digtopt in digform.findall("digtopt"):
            if digtopt.find("onlinopt") is not None:
                return digtopt
        return None

    def from_xml(self, digform):
        """
        Description:
            Populates this widget from a <digform> element.

        Passed arguments:
            digform (lxml.etree._Element): The <digform> element.

        Returned objects:
            None

        Workflow:
            1. Clears the widget and keeps a copy of the element.
            2. Fills the format name and detail fields.
            3. Fills the URL list and access instructions from the first
               online <digtopt>.
            4. Opens the details section if any detail field has text.

        Notes:
            Ignores elements that are not <digform>.
        """

        self.clear_widget()
        if digform.tag != "digform":
            return

        self.original_xml = deepcopy(digform)

        for shortname in ("formname", "formvern", "formspec", "formcont",
                          "transize", "filedec"):
            widget = getattr(self, "fgdc_" + shortname)
            utils.populate_widget_element(
                widget, digform, "digtinfo/" + shortname
            )

        # Online links and access instructions.
        digtopt = self._first_online_digtopt(digform)
        if digtopt is not None:
            onlinopt = digtopt.find("onlinopt")
            urls = [
                node.text or "" for node in onlinopt.findall(".//networkr")
            ]
            if urls:
                self.networkr_list.clear_widgets(add_another=False)
                for url in urls:
                    self.networkr_list.add_another().setText(url)
            utils.populate_widget_element(
                self.fgdc_accinstr, onlinopt, "accinstr"
            )

        # Open the details if the record has anything in them.
        if any(self._text_of(field) for field in self.detail_fields()):
            self.details.set_expanded(True)

    def to_xml(self):
        """
        Description:
            Encapsulates this widget's content into a <digform> element.

        Passed arguments:
            None

        Returned objects:
            digform (lxml.etree._Element): The <digform> element.

        Workflow:
            1. Writes <digtinfo> in schema order, leaving out empty
               optional fields.
            2. Writes the online <digtopt> with the URLs, access
               instructions and any <oncomp> from the loaded element.
            3. Appends any other <digtopt> from the loaded element
               unchanged.

        Notes:
            Without a URL, access instructions or other <digtopt>, an
            empty online <digtopt> is still written, because <digtopt>
            is required and the validator then asks for a URL.
        """

        original = self.original_xml
        digform = xml_node("digform")

        # --- <digtinfo> (schema order) ---
        digtinfo = xml_node("digtinfo", parent_node=digform)
        formname = self.fgdc_formname.text().strip() or DEFAULT_FORMNAME
        xml_node("formname", formname, digtinfo)

        version = self._text_of(self.fgdc_formvern)
        if version:
            xml_node("formvern", version, digtinfo)
        elif original is not None:
            # A version date has no field here; keep it as loaded.
            formverd = original.find("digtinfo/formverd")
            if formverd is not None:
                formverd = deepcopy(formverd)
                formverd.tail = None
                digtinfo.append(formverd)

        for shortname in ("formspec", "formcont", "filedec", "transize"):
            text = self._text_of(getattr(self, "fgdc_" + shortname))
            if text:
                xml_node(shortname, text, digtinfo)

        # --- <digtopt> ---
        primary = self._first_online_digtopt(original)
        urls = self.urls()
        instructions = self._text_of(self.fgdc_accinstr)

        others = []
        if original is not None:
            others = [d for d in original.findall("digtopt")
                      if d is not primary]

        if urls or instructions or not others:
            digtopt = xml_node("digtopt", parent_node=digform)
            onlinopt = xml_node("onlinopt", parent_node=digtopt)
            computer = xml_node("computer", parent_node=onlinopt)
            networka = xml_node("networka", parent_node=computer)
            for url in urls:
                xml_node("networkr", url, networka)
            if instructions:
                xml_node("accinstr", instructions, onlinopt)
            if primary is not None:
                oncomp = primary.find("onlinopt/oncomp")
                if oncomp is not None:
                    oncomp = deepcopy(oncomp)
                    oncomp.tail = None
                    onlinopt.append(oncomp)

        for other in others:
            other = deepcopy(other)
            other.tail = None
            digform.append(other)

        return digform


if __name__ == "__main__":
    """
    Run the code as a stand alone application without importing script.
    """

    # Helper to launch the widget for testing.
    utils.launch_widget(DigitalForm, "DigitalForm testing")
