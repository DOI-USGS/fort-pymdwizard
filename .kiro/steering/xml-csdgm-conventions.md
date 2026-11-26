---
inclusion: fileMatch
fileMatchPattern: "pymdwizard/core/**"
---

# XML and CSDGM Conventions

## FGDC CSDGM Standard

This application creates metadata in the **Content Standard for Digital Geospatial Metadata (CSDGM)** format, endorsed by the Federal Geographic Data Committee (FGDC). Two schema variants are supported:

- **fgdc** — standard CSDGM schema
- **bdp** — Biological Data Profile (extends CSDGM with biological elements)

Schema and XSLT files live in `pymdwizard/resources/`.

## CSDGM Document Structure

A complete FGDC record has this top-level structure:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<metadata>
  <idinfo>        <!-- Identification Information (required) -->
  <dataqual>      <!-- Data Quality Information -->
  <spdoinfo>      <!-- Spatial Data Organization Information -->
  <spref>         <!-- Spatial Reference Information -->
  <eainfo>        <!-- Entity and Attribute Information -->
  <distinfo>      <!-- Distribution Information -->
  <metainfo>      <!-- Metadata Reference Information (required) -->
</metadata>
```

Each section maps to a widget in `pymdwizard/gui/`.

## lxml Usage Patterns

### Creating XML elements

Use `xml_utils.xml_node()` — the project's standard element factory:

```python
from pymdwizard.core.xml_utils import xml_node

# Create a standalone element
cntinfo = xml_node("cntinfo")

# Create with text content
xml_node("cntper", "John Smith", parent_node=cntinfo)

# Insert at specific position
xml_node("cntpos", "Ecologist", parent_node=cntinfo, index=1)

# Create a comment node
xml_node("", "This is a comment", parent_node=cntinfo, comment=True)
```

Do NOT use `etree.SubElement()` or `etree.Element()` directly — always use `xml_node()`.

### Loading XML

```python
from pymdwizard.core import xml_utils

# From file path, URL, or string — auto-detected
element = xml_utils.xml_document_loader(xml_locator)

# High-level wrapper with dot-notation navigation
md = xml_utils.XMLRecord("path/to/record.xml")
title = md.metadata.idinfo.citation.citeinfo.title.text
```

### Searching with XPath

```python
# Returns first match or None
result = xml_utils.search_xpath(node, "idinfo/citation/citeinfo/title")

# Returns all matches as a list
results = xml_utils.search_xpath(node, "//keyword", only_first=False)

# Get text content safely (returns "" if not found)
text = xml_utils.get_text_content(node, "idinfo/citation/citeinfo/title")
```

### Converting between formats

```python
# Element -> dict (keys prefixed with "fgdc_" by default)
d = xml_utils.node_to_dict(element, add_fgdc=True)

# Element -> pretty string
s = xml_utils.node_to_string(element)

# String -> Element
el = xml_utils.string_to_node(xml_string)

# File -> Element
el = xml_utils.fname_to_node("path/to/file.xml")

# Element list -> DataFrame
df = xml_utils.element_to_df(element.xpath("//keyword"))
```

### Saving XML

```python
xml_utils.save_to_file(element, "output.xml")
```

## XMLRecord and XMLNode Classes

`XMLRecord` wraps a full metadata document for convenient navigation and manipulation:

```python
md = xml_utils.XMLRecord("record.xml")

# Dot-notation access to elements
md.metadata.idinfo.citation.citeinfo.title.text = "New Title"

# Find/replace across the tree
count = md.metadata.find_string("polar", ignorecase=True)
count = md.metadata.replace_string("Polar Bear", "Grizzly Bear")

# Validate against schema
errors_df = md.validate(schema="fgdc", as_dataframe=True)

# Save back to file
md.save()
```

`XMLNode` represents a single element with children accessible as attributes:
- `.text` — the element's text content
- `.tag` — the element's tag name
- `.children` — list of child XMLNodes
- `.to_xml()` — convert back to lxml Element
- `.add_child(node)` — append a child XMLNode

## Validation

```python
from pymdwizard.core import fgdc_utils

# Validate an lxml element against FGDC schema
# Returns list of (xpath, error_message, line_number) or DataFrame
errors = fgdc_utils.validate_xml(element, xsl_fname="fgdc", as_dataframe=True)
```

Schema options for `xsl_fname`:
- `"fgdc"` — standard FGDC CSDGM
- `"bdp"` — Biological Data Profile
- Full file path to a custom schema

## XML Security

The project uses safe parsing defaults to prevent XXE attacks:

```python
parser = etree.XMLParser(
    ns_clean=True,
    recover=True,
    encoding="utf-8",
    resolve_entities=False,
    no_network=True
)
```

Always use `xml_utils.string_to_node()` rather than raw `etree.fromstring()` to ensure these protections.

## The fgdc_ Prefix Convention

Throughout the codebase, the `fgdc_` prefix bridges XML tags to PyQt widgets:

- XML element `<cntper>` maps to widget named `fgdc_cntper`
- `node_to_dict(element, add_fgdc=True)` produces keys like `"fgdc_cntper"`
- `utils.populate_widget()` matches dict keys to widget object names
- This allows automatic population of widgets from XML without manual field mapping

## Control Character Handling

`xml_utils.remove_control_characters(s)` strips control characters (except newlines and tabs) before inserting text into XML nodes. This is called automatically by `xml_node()` when text is provided.

## Common FGDC XPath Patterns

```python
# Title
"idinfo/citation/citeinfo/title"

# Abstract
"idinfo/descript/abstract"

# Bounding coordinates
"idinfo/spdom/bounding/westbc"
"idinfo/spdom/bounding/eastbc"
"idinfo/spdom/bounding/northbc"
"idinfo/spdom/bounding/southbc"

# Contact info
"idinfo/ptcontac/cntinfo"
"metainfo/metc/cntinfo"

# Keywords
"idinfo/keywords/theme/themekey"
"idinfo/keywords/place/placekey"

# Entity/Attribute
"eainfo/detailed/attr"

# Data quality
"dataqual/logic"
"dataqual/complete"
```
