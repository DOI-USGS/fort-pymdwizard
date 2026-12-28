#!/usr/bin/env python
# -*- coding: utf8 -*-
"""
The MetadataWizard (pymdwizard) software was developed by the U.S. Geological
Survey Fort Collins Science Center.

License:            CC0 1.0 Universal
                    https://creativecommons.org/publicdomain/zero/1.0/

PURPOSE
------------------------------------------------------------------------------
The widget for the main metadata root item.
This is the container for an FGDC record without the application wrapper,
menu bar, etc.


NOTES
------------------------------------------------------------------------------
None
"""

# Non-standard python libraries.
try:
    from lxml import etree
    from PyQt5.QtGui import (QKeySequence, QPainter, QPixmap)
    from PyQt5.QtWidgets import QHBoxLayout, QMenu, QShortcut, QWidget
    from PyQt5.QtCore import Qt, QTimeLine
except ImportError as err:
    raise ImportError(err, __file__)

# Custom import/libraries.
try:
    from pymdwizard.core import (utils, xml_utils)
    from pymdwizard.gui.wiz_widget import WizardWidget, platform_font_pt
    from pymdwizard.gui.ui_files import UI_MetadataRoot
    from pymdwizard.gui.IDInfo import IdInfo
    from pymdwizard.gui.spatial_tab import SpatialTab
    from pymdwizard.gui.EA import EA
    from pymdwizard.gui.DataQuality import DataQuality
    from pymdwizard.gui.metainfo import MetaInfo
    from pymdwizard.gui.distinfo import DistInfo
    from pymdwizard.gui.sidebar import SidebarPanel
except ImportError as err:
    raise ImportError(err, __file__)

# The page index of each optional section, for use_section.
OPTIONAL_SECTION_INDEX = {"dataqual": 1, "spatial": 2, "eainfo": 3, "distinfo": 4}

# What the sidebar header says for each schema.
STANDARD_NAMES = {"fgdc": "FGDC CSDGM", "bdp": "FGDC Biological Data Profile"}


def section_index_for_xpath(xpath):
    """
    Description:
        Gives the index of the page (section) that shows the element at an
        xpath of the record.

    Passed arguments:
        xpath (str): The xpath of an element, such as
            "metadata/idinfo/citation/citeinfo/title". The first segment is
            the root, the second the section.

    Returned objects:
        int: 0 Identification, 1 Data Quality, 2 Spatial, 3 Entity and
            Attribute, 4 Distribution, 5 Metadata Reference. None if the
            xpath is not in any section.

    Notes:
        The bounding coordinates (idinfo/spdom) are part of idinfo in the
        record but are shown on the Spatial page.
    """

    parts = str(xpath).split("/")
    section = parts[1] if len(parts) > 1 else ""
    if section == "idinfo":
        subsection = parts[2] if len(parts) > 2 else ""
        return 2 if subsection == "spdom" else 0
    return {
        "dataqual": 1,
        "spdoinfo": 2,
        "spref": 2,
        "eainfo": 3,
        "distinfo": 4,
        "metainfo": 5,
    }.get(section)


class MetadataRoot(WizardWidget):
    """
    Description:
        The root widget for the entire metadata document, corresponding
        to the FGDC <metadata> tag. It manages the top-level sections
        and handles schema switching.

    Passed arguments:
        parent (QWidget, optional): The parent widget.

    Returned objects:
        None

    Workflow:
        1. Initializes top-level section widgets (idinfo, dataqual, etc.).
        2. Manages which section is currently visible based on button clicks.
        3. Provides XML serialization/deserialization for the entire
           metadata structure.

    Notes:
        Inherits from "WizardWidget". Uses the "FaderWidget" for
        smooth section transitions.
    """

    # Class attributes.
    drag_label = "Metadata <metadata>"
    acceptable_tags = ["abstract"]

    ui_class = UI_MetadataRoot.Ui_metadata_root

    def __init__(self, parent=None):
        # Default to the plain FGDC schema. The Biological Data Profile (BDP)
        # is used when the author includes taxonomy or chooses it by hand.
        self.schema = "fgdc"

        # True when BDP was chosen explicitly (the metadata standard boxes,
        # or a loaded record that declares BDP) rather than switched on
        # automatically because taxonomy was included.
        self.bdp_by_choice = False

        # True while a record is being loaded, so that populating the
        # widgets does not trigger automatic schema switches.
        self._loading = False

        # Call the constructor of the base class (QWidget/WizardWidget).
        super(self.__class__, self).__init__(parent=parent)

        # Flags to track which optional sections are in use.
        self.use_dataqual = True
        self.use_spatial = True
        self.use_eainfo = True
        self.use_distinfo = True

        # Show or hide the schema-specific fields to match the default.
        self.switch_schema(self.schema)

    def build_ui(self):
        """
        Description:
            Builds and modifies this widget's GUI, initializing all
            top-level section widgets.

        Passed arguments:
            None

        Returned objects:
            None

        Workflow:
            1. Initializes the UI.
            2. Creates instances of all section widgets (IdInfo, etc.).
            3. Adds each section widget to its corresponding page in the
               stacked widget.

        Notes:
            None
        """

        self.ui = self.ui_class()
        self.ui.setupUi(self)

        # The section tabs (Identification, Data Quality, ...) have their
        # own stylesheet with a fixed 13 pt font. Scale it like the Font
        # Size setting so the tabs are the same size on macOS as on Windows.
        tab_style = self.ui.frame.styleSheet()
        self.ui.frame.setStyleSheet(
            tab_style.replace("13pt", "%dpt" % platform_font_pt(13))
        )

        # The sidebar lists the sections. It replaces the row of section
        # buttons, which stays hidden until nothing refers to it.
        self.sidebar_panel = SidebarPanel(self)
        self.sidebar = self.sidebar_panel.sidebar
        self.place_sidebar()

        # Enable drag and drop functionality.
        self.setup_dragdrop(self, enable=True)

        # Initialize and place the top-level section widgets.
        self.idinfo = IdInfo(root_widget=self, parent=self)
        self.ui.page_idinfo.layout().addWidget(self.idinfo)

        self.dataqual = DataQuality()
        self.ui.page_dataqual.layout().addWidget(self.dataqual)

        self.spatial_tab = SpatialTab(root_widget=self)
        self.ui.page_spatial.layout().addWidget(self.spatial_tab)

        self.eainfo = EA()
        self.ui.page_eainfo.layout().addWidget(self.eainfo)

        self.metainfo = MetaInfo(root_widget=self)
        self.ui.page_metainfo.layout().addWidget(self.metainfo)

        self.distinfo = DistInfo(root_widget=self)
        self.ui.page_distinfo.layout().addWidget(self.distinfo)

    def place_sidebar(self):
        """
        Description:
            Puts the sidebar to the left of the pages, at the edge of the
            widget, and hides the old row of section buttons.

        Passed arguments:
            None

        Returned objects:
            None

        Notes:
            The pages keep the margins the whole widget had, so they look
            the same as before.
        """

        root_layout = self.layout()
        column = self.ui.verticalLayout_2
        margins = root_layout.contentsMargins()
        root_layout.setContentsMargins(0, 0, 0, 0)
        column.setContentsMargins(margins)
        root_layout.takeAt(root_layout.indexOf(column))
        column.setParent(None)

        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)
        row.addWidget(self.sidebar_panel)
        row.addLayout(column, 1)
        root_layout.addLayout(row)

        self.ui.frame.hide()

    def connect_events(self):
        """
        Description:
            Connects the sidebar and the top-level section header buttons
            to the section handlers, and sets up Ctrl+1 to Ctrl+6.

        Passed arguments:
            None

        Returned objects:
            None

        Workflow:
            Connects the "pressed" signal of each section button to
            "self.section_changed".

        Notes:
            None
        """

        # The sidebar asks for a section; switch_section keeps it selected.
        self.sidebar.section_requested.connect(self.switch_section)
        self.sidebar.context_menu_requested.connect(self.section_menu)

        # Ctrl+1 to Ctrl+6 open the sections in order. (Ctrl+N is File >
        # New.) A hidden section's shortcut does nothing.
        self.section_shortcuts = []
        for index in range(self.sidebar.count()):
            shortcut = QShortcut(QKeySequence("Ctrl+%d" % (index + 1)), self)
            shortcut.setContext(Qt.ApplicationShortcut)
            shortcut.activated.connect(
                lambda index=index: self.go_to_section(index)
            )
            self.section_shortcuts.append(shortcut)

        # Connect section buttons to the handler function.
        self.ui.idinfo_button.pressed.connect(self.section_changed)
        self.ui.dataquality_button.pressed.connect(self.section_changed)
        self.ui.spatial_button.pressed.connect(self.section_changed)
        self.ui.eainfo_button.pressed.connect(self.section_changed)
        self.ui.distinfo_button.pressed.connect(self.section_changed)
        self.ui.metainfo_button.pressed.connect(self.section_changed)

        # The page showing at the start is Identification.
        self.sidebar.select(self.ui.fgdc_metadata.currentIndex())

    def section_changed(self):
        """
        Description:
            Handles the event when a user clicks a top-level section
            header button, determining the new section index.

        Passed arguments:
            None

        Returned objects:
            None

        Workflow:
            1. Gets the object name of the button that triggered the event.
            2. Looks up the corresponding index.
            3. Calls `switch_section` with the new index.

        Notes:
            Uses "self.sender()" to identify the calling object.
        """

        # Get the name of the button that was pressed.
        button_name = self.sender().objectName()

        index_lookup = {
            "idinfo_button": 0,
            "dataquality_button": 1,
            "spatial_button": 2,
            "eainfo_button": 3,
            "distinfo_button": 4,
            "metainfo_button": 5,
        }

        # Determine the index of the new section.
        new_index = index_lookup[button_name]
        self.switch_section(which_index=new_index)

    def go_to_section(self, which_index):
        """
        Description:
            Shows a section, unless it is hidden (an optional section that
            is not included). Used by the Ctrl+1 to Ctrl+6 shortcuts.

        Passed arguments:
            which_index (int): The index of the section.

        Returned objects:
            None
        """

        if self.sidebar.is_entry_visible(which_index):
            self.switch_section(which_index)

    def section_widget(self, which_index):
        """
        Description:
            The section widget shown on the page with this index.

        Passed arguments:
            which_index (int): 0 to 5, in page order.

        Returned objects:
            WizardWidget: the section (IdInfo, DataQuality, SpatialTab, EA,
                DistInfo or MetaInfo).
        """

        return [
            self.idinfo,
            self.dataqual,
            self.spatial_tab,
            self.eainfo,
            self.metainfo,
            self.distinfo,
        ][which_index]

    def section_menu(self, which_index, global_position):
        """
        Description:
            Shows the menu for a right click on a sidebar entry: Copy, Paste
            and Clear content. Copy and Clear content act on that section
            only. Paste puts the content on the clipboard into the record,
            as it did from the section buttons.

        Passed arguments:
            which_index (int): The sidebar entry that was clicked.
            global_position (QPoint): Where to show the menu.

        Returned objects:
            None
        """

        section = self.section_widget(which_index)
        menu = QMenu(self)
        copy_action = menu.addAction("&Copy")
        copy_action.setStatusTip("Copy to the Clipboard")
        paste_action = menu.addAction("&Paste")
        paste_action.setStatusTip("Paste from the Clipboard")
        menu.addSeparator()
        clear_action = menu.addAction("Clear content")

        action = menu.exec_(global_position)
        if action == copy_action:
            section.copy_mime()
        elif action == paste_action:
            self.paste_mime()
        elif action == clear_action:
            section.clear_widget()

    def switch_section(self, which_index):
        """
        Description:
            Performs the actual switching of the displayed section in
            the stacked widget, including applying a fade effect.

        Passed arguments:
            which_index (int): The index of the section to display.

        Returned objects:
            new_widget (QWidget): The newly displayed section widget.

        Workflow:
            1. Updates the checked state of the section buttons.
            2. Creates a "FaderWidget" for a smooth transition effect.
            3. Sets the new current index on the stacked widget.

        Notes:
            None
        """

        # Keep the sidebar selection in step, whoever asked for the section.
        self.sidebar.select(which_index)

        # Update button checked state (exclusive check).
        if which_index == 0:
            self.ui.idinfo_button.setChecked(True)
        elif which_index == 1:
            self.ui.dataquality_button.setChecked(True)
        elif which_index == 2:
            self.ui.spatial_button.setChecked(True)
        elif which_index == 3:
            self.ui.eainfo_button.setChecked(True)
        elif which_index == 4:
            self.ui.distinfo_button.setChecked(True)
        elif which_index == 5:
            self.ui.metainfo_button.setChecked(True)

        # Get the old and new widgets for the transition.
        old_widget = self.ui.fgdc_metadata.currentWidget()
        new_widget = self.ui.fgdc_metadata.widget(which_index)

        # Create fader for visual effect.
        FaderWidget(old_widget, new_widget)

        # Set the new current section.
        self.ui.fgdc_metadata.setCurrentIndex(which_index)

        return new_widget

    def switch_schema(self, schema):
        """
        Description:
            Switches the metadata schema between straight FGDC and BDP
            (Biological Data Profile) by updating child widgets.

        Passed arguments:
            schema (str): The name of the schema to switch to.

        Returned objects:
            None

        Workflow:
            1. Updates the internal self.schema flag.
            2. Calls switch_schema on relevant child widgets.

        Notes:
            Not all sections require schema-specific changes.
        """

        self.schema = schema
        self.sidebar_panel.set_standard(STANDARD_NAMES.get(schema, schema))

        # Propagate the schema change to child widgets.
        self.idinfo.switch_schema(schema)
        self.spatial_tab.switch_schema(schema)

    def set_schema(self, schema, explicit=False):
        """
        Description:
            Switches the schema and updates the Metadata Standard Name
            and Version boxes on the Metadata Reference tab to match.

        Passed arguments:
            schema (str): "fgdc" or "bdp".
            explicit (bool): True if the author chose this schema
                directly (so it should not be undone automatically).
                False if it was switched on automatically, for example
                because taxonomy was included.

        Returned objects:
            None

        Workflow:
            Records whether BDP was an explicit choice, propagates the
            schema to the child widgets, and syncs the standard boxes.

        Notes:
            Use "switch_schema" to change only the child widgets.
        """

        self.bdp_by_choice = explicit and schema == "bdp"
        self.switch_schema(schema)
        self.metainfo.show_schema(schema)

    def has_bdp_only_content(self):
        """
        Description:
            Checks whether the form holds content that only the
            Biological Data Profile (BDP) can store.

        Passed arguments:
            None

        Returned objects:
            bool: True if Taxonomy is included ("Yes") or the Geographic
                Description has text.

        Workflow:
            Checks the Taxonomy "Yes" button and the Geographic
            Description field.

        Notes:
            Plain FGDC has no <taxonomy> or <descgeog> element.
        """

        if self.idinfo.taxonomy.has_content():
            return True
        descgeog = self.spatial_tab.spdom.ui.fgdc_descgeog.text()
        return bool(descgeog.strip())

    def taxonomy_changed(self, included):
        """
        Description:
            Keeps the schema in step with the Taxonomy Yes/No choice.

        Passed arguments:
            included (bool): True if Taxonomy was set to "Yes".

        Returned objects:
            None

        Workflow:
            "Yes" switches to BDP automatically. "No" switches back to
            plain FGDC, unless BDP was chosen explicitly or other
            BDP-only content (Geographic Description) remains.

        Notes:
            Ignored while a record is loading.
        """

        if self._loading:
            return

        if included:
            if self.schema != "bdp":
                self.set_schema("bdp", explicit=False)
        elif (
            self.schema == "bdp"
            and not self.bdp_by_choice
            and not self.has_bdp_only_content()
        ):
            self.set_schema("fgdc")

    def use_section(self, which, value):
        """
        Description:
            Enables or disables (shows or hides) top-level optional
            sections.

        Passed arguments:
            which (str): Which section to change:
                ["dataqual", "spatial", "eainfo", "distinfo"].
            value (bool): Whether to enable (True) or disable (False).

        Returned objects:
            None

        Workflow:
            Updates the internal flag and calls "setVisible" on the
            corresponding widget.

        Notes:
            None
        """

        if which == "dataqual":
            self.use_dataqual = value
            self.dataqual.setVisible(value)
        if which == "spatial":
            self.use_spatial = value
            self.spatial_tab.setVisible(value)
        if which == "eainfo":
            self.use_eainfo = value
            self.eainfo.setVisible(value)
        if which == "distinfo":
            self.use_distinfo = value
            self.distinfo.setVisible(value)

        # Show or hide the sidebar entry. If the section on screen is the one
        # that was hidden, go to Identification.
        index = OPTIONAL_SECTION_INDEX.get(which)
        if index is not None:
            self.sidebar.set_entry_visible(index, value)
            if not value and self.ui.fgdc_metadata.currentIndex() == index:
                self.switch_section(0)

    def to_xml(self):
        """
        Description:
            Converts the entire widget's contents into a single FGDC
            <metadata> XML element structure.

        Passed arguments:
            None

        Returned objects:
            metadata_node (lxml.etree._Element): The root XML node.

        Workflow:
            1. Creates the <metadata> root node.
            2. Calls to_xml() on each child widget.
            3. Appends the resulting XML nodes to the root, skipping
               optional sections if disabled or empty.

        Notes:
            Checks for has_content() for optional spatial sections.
        """

        # Create the root <metadata> node.
        metadata_node = xml_utils.xml_node(tag="metadata")

        # Append required and enabled sections.
        idinfo = self.idinfo.to_xml()
        metadata_node.append(idinfo)

        if self.use_dataqual:
            dataqual = self.dataqual.to_xml()
            metadata_node.append(dataqual)

        # Check for content before appending spatial sections.
        if self.spatial_tab.spdoinfo.has_content() and self.use_spatial:
            spdoinfo = self.spatial_tab.spdoinfo.to_xml()
            metadata_node.append(spdoinfo)

        if self.spatial_tab.spref.has_content() and self.use_spatial:
            spref = self.spatial_tab.spref.to_xml()
            metadata_node.append(spref)

        if self.eainfo.has_content() and self.use_eainfo:
            eainfo = self.eainfo.to_xml()
            metadata_node.append(eainfo)

        if self.use_distinfo:
            distinfo = self.distinfo.to_xml()
            metadata_node.append(distinfo)

        # Append the required <metainfo> section.
        metainfo = self.metainfo.to_xml()
        metadata_node.append(metainfo)

        return metadata_node

    def from_xml(self, metadata_element):
        """
        Description:
            Populates the entire widget structure from an FGDC
            <metadata> XML element.

        Passed arguments:
            metadata_element (lxml.etree._Element): The XML node to load.

        Returned objects:
            None

        Workflow:
            1. For a full record, starts from the plain FGDC schema.
            2. Calls "populate_section" for each top-level section
               widget. The record's <metstdn> sets the schema.
            3. If the record holds BDP-only content (taxonomy or a
               geographic description) but does not declare BDP,
               switches to BDP so that content is not dropped on save.

        Notes:
            Automatic schema switches are suppressed while loading.
        """

        self._loading = True
        try:
            # A full record decides its own schema; don't inherit the
            # previous record's.
            if not isinstance(metadata_element, etree._Element):
                self.bdp_by_choice = False
                self.set_schema("fgdc")

            # Load content into all top-level sections.
            self.populate_section(
                metadata_element, "spdoinfo", self.spatial_tab.spdoinfo
            )

            self.populate_section(
                metadata_element, "spref", self.spatial_tab.spref
            )

            self.populate_section(metadata_element, "idinfo",
                                  self.idinfo)

            self.populate_section(
                metadata_element, "dataqual", self.dataqual
            )

            self.populate_section(metadata_element, "eainfo",
                                  self.eainfo)

            self.populate_section(
                metadata_element, "distinfo", self.distinfo
            )

            self.populate_section(
                metadata_element, "metainfo", self.metainfo
            )
        finally:
            self._loading = False

        # A record that holds BDP-only content must be BDP.
        if self.schema != "bdp" and self.has_bdp_only_content():
            self.set_schema("bdp", explicit=False)

    def populate_section(self, metadata_element, section_name, widget):
        """
        Description:
            Locates a section's XML and populates the corresponding widget.
            Handles cases where the passed element IS the section itself.

        Passed arguments:
            metadata_element (XML Element): The parent XML node or the
                section node itself.
            section_name (str): The tag name of the section (e.g., "idinfo").
            widget (WizardWidget): The widget corresponding to the section.

        Returned objects:
            bool: Returns True if the element passed was the section
                itself (used internally for recursion, not directly useful).

        Workflow:
            1. Determines if "metadata_element" is the section node itself.
            2. If not, searches for the section via XPath.
            3. Calls widget.from_xml(section) if found, or
               widget.clear_widget() if not found (and not the single
               section case).

        Notes:
            The "just_this_one" logic is to support loading from a single
            section's XML rather than the full <metadata> file.
        """

        # Check if the passed element is the section itself.
        just_this_one = isinstance(metadata_element, etree._Element)

        if just_this_one and metadata_element.tag == section_name:
            section = metadata_element
        elif just_this_one:
            return True
        else:
            # Search for the section within the parent element.
            section = xml_utils.search_xpath(metadata_element, section_name)

        if section is not None:
            # Populate the widget with the found XML section.
            widget.from_xml(section)
        elif not just_this_one:
            # Clear the widget if the section is not found.
            widget.clear_widget()


class FaderWidget(QWidget):
    """
    Description:
        A utility widget used to create a visual fade-out transition
        when switching between two widgets in a layout.

    Passed arguments:
        old_widget (QWidget): The widget currently being displayed.
        new_widget (QWidget): The widget about to be displayed.

    Returned objects:
        None

    Workflow:
        1. Captures the "old_widget" content as a "QPixmap".
        2. Initializes a "QTimeLine" to manage the animation duration.
        3. Fades the "QPixmap"'s opacity from 1.0 to 0.0, redrawing
           in "paintEvent".
        4. Closes itself when the fade animation finishes.

    Notes:
        This is a temporary overlay widget.
    """

    def __init__(self, old_widget, new_widget):

        QWidget.__init__(self, new_widget)

        # Capture the content of the old widget as a pixmap.
        self.old_pixmap = QPixmap(new_widget.size())
        old_widget.render(self.old_pixmap)
        self.pixmap_opacity = 1.0

        # Setup the animation timeline.
        self.timeline = QTimeLine()
        self.timeline.valueChanged.connect(self.animate)
        self.timeline.finished.connect(self.close)
        self.timeline.setDuration(450)  # milliseconds
        self.timeline.start()

        self.resize(new_widget.size())
        self.show()

    def paintEvent(self, event):
        """
        Overridden Qt paint event to draw the fading pixmap.
        """

        painter = QPainter()
        painter.begin(self)

        # Apply the current opacity to the old widget's pixmap.
        painter.setOpacity(self.pixmap_opacity)
        painter.drawPixmap(0, 0, self.old_pixmap)
        painter.end()

    def animate(self, value):
        """
        Slot connected to the QTimeLine's valueChanged signal.
        Updates the opacity based on the timeline value.
        """

        # Value goes from 0.0 to 1.0; opacity goes from 1.0 to 0.0.
        self.pixmap_opacity = 1.0 - value

        # Trigger a redraw.
        self.repaint()


if __name__ == "__main__":
    """
    Run the code as a stand alone application without importing script.
    """

    # Helper to launch the widget for testing.
    utils.launch_widget(MetadataRoot, "MetadataRoot testing")
