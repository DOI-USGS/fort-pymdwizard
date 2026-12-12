---
inclusion: fileMatch
fileMatchPattern: "pymdwizard/gui/**"
---

# PyQt Widget Patterns

## Base Class: WizardWidget

All GUI widgets inherit from `WizardWidget` (in `pymdwizard/gui/wiz_widget.py`), which extends `QWidget`. It provides:

- XML serialization lifecycle (`to_xml`, `from_xml`)
- Drag-and-drop of XML snippets between widgets
- Context menus (copy/paste/clear/help)
- Stylesheet management (normal/focus states)
- Widget hierarchy traversal for auto XML generation

## Widget Lifecycle

Every widget follows this initialization sequence (called by `WizardWidget.__init__`):

1. `build_ui()` - Instantiate UI, set object name, create child widgets
2. `set_stylesheet()` - Apply styling
3. `connect_events()` - Wire signals to slots

### Required overrides in subclasses

| Method | Purpose |
|--------|---------|
| `build_ui()` | Set up UI class, add child widgets to layout |
| `to_xml()` | Convert widget state to an lxml Element |
| `from_xml(element)` | Populate widget from an lxml Element |

### Optional overrides

| Method | Purpose |
|--------|---------|
| `connect_events()` | Connect signals/slots (default is no-op) |
| `has_content()` | Return False to skip this widget in XML output |
| `clear_widget()` | Custom clearing logic beyond the default |

## Class Attributes

```python
class MyWidget(WizardWidget):
    drag_label = "My Section <mysection>"   # Label shown during drag
    acceptable_tags = ["mysection"]          # XML tags accepted on drop
    ui_class = UI_MyWidget.Ui_MyWidgetForm   # Generated UI class
```

## UI File Pattern

UI is defined in Qt Designer `.ui` files, compiled to Python classes in `pymdwizard/gui/ui_files/`:

```python
# In build_ui():
self.ui = UI_MyWidget.Ui_MyWidgetForm()
self.ui.setupUi(self)
```

Widget object names in the .ui file that map to FGDC XML elements must be prefixed with `fgdc_`:
- `fgdc_cntper` -> maps to `<cntper>` element
- `fgdc_abstract` -> maps to `<abstract>` element

## Simple Widget (delegating pattern)

For thin wrappers around a child widget:

```python
class Descript(WizardWidget):
    drag_label = "Abstract <abstract>"
    acceptable_tags = ["abstract"]

    def build_ui(self):
        self.ui = UI_descript.Ui_fgdc_descript()
        self.ui.setupUi(self)
        self.setObjectName("fgdc_descript")

        # Create and embed child widget
        self.abstract = Abstract()
        self.ui.verticalLayout.addWidget(self.abstract)

    def to_xml(self):
        return self.abstract.to_xml()

    def from_xml(self, abstract):
        self.abstract.from_xml(abstract)
```

## Complex Widget (full pattern)

For widgets that build XML manually:

```python
class ContactInfo(WizardWidget):
    drag_label = "Contact Information <cntinfo>"
    acceptable_tags = ["ptcontac", "cntinfo"]
    ui_class = UI_ContactInfo.Ui_USGSContactInfoWidget

    def connect_events(self):
        self.ui.btn_import_contact.clicked.connect(self.find_usgs_contact)
        self.ui.rbtn_perp.toggled.connect(self.switch_primary)

    def to_xml(self):
        cntinfo = xml_node("cntinfo")
        cntper_str = self.findChild(QLineEdit, "fgdc_cntper").text()
        # ... build XML tree using xml_node() ...
        return cntinfo

    def from_xml(self, contact_information):
        self.clear_widget()
        contact_dict = xml_utils.node_to_dict(contact_information)
        utils.populate_widget(self, contact_dict)
        # ... handle complex fields manually ...
```

## XML <-> Widget Bridge

### Widget to XML (`to_xml`)
- Use `xml_utils.xml_node(tag, text, parent_node)` to build elements
- Read widget values via `self.findChild(QLineEdit, "fgdc_tagname").text()`
- Return the root lxml Element

### XML to Widget (`from_xml`)
- Call `self.clear_widget()` first
- Use `xml_utils.node_to_dict(element)` to flatten XML to a dict
- Use `utils.populate_widget(self, dict)` for automatic field population
- Handle complex nested structures manually after auto-population

## Signal/Slot Conventions

- Connect signals in `connect_events()`, not in `build_ui()`
- Use `.clicked.connect()` for buttons
- Use `.toggled.connect()` for radio buttons and checkboxes
- Use `.currentIndexChanged.connect()` for combo boxes
- Use `.textChanged.connect()` sparingly (can be noisy)

## Drag and Drop

Widgets accept drops of XML text that match their `acceptable_tags`:
- `dragEnterEvent` validates the XML tag against `acceptable_tags`
- `dropEvent` calls `from_xml()` with the parsed element
- Dragging serializes `to_xml()` output as MIME text/plain

## Standalone Testing

Every widget module includes a `__main__` block for isolated testing:

```python
if __name__ == "__main__":
    utils.launch_widget(MyWidget, "My Widget testing")
```

## Widget Size Constants

```python
WIDGET_WIDTH = 805
COLLAPSED_HEIGHT = 75    # Use -1 if widget doesn't collapse
EXPANDED_HEIGHT = 385
```

## Repeating Elements

For FGDC elements that can repeat (e.g., multiple keywords, multiple contacts), use `repeating_element.RepeatingElement`. It manages add/remove of widget instances in a list layout.

## Dialog Pattern

For modal dialogs (e.g., USGS contact import):

```python
self.dialog = QDialog(parent=self)
utils.set_window_icon(self.dialog)
self.dialog_ui = UI_MyDialog.Ui_MyDialog()
self.dialog_ui.setupUi(self.dialog)
self.dialog_ui.btn_OK.clicked.connect(self.on_accept)
self.dialog_ui.btn_cancel.clicked.connect(self.dialog.deleteLater)
self.dialog.show()
```
