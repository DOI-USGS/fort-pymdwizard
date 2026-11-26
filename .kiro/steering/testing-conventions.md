---
inclusion: fileMatch
fileMatchPattern: "tests/**"
---

# Testing Conventions

## Stack

- **pytest** as the test runner
- **pytest-qt** for PyQt5 widget testing (provides `qtbot` fixture)
- **pytest-mock** for mocking (provides `mocker` fixture)
- **pytest-cov** for coverage reporting

## Running Tests

```bash
# Run all tests
pytest tests/

# Run a specific test file
pytest tests/test_contactinfo_gui.py

# Run with coverage
pytest tests/ --cov=pymdwizard

# Run only tests whose names match an expression (fast feedback)
pytest tests/test_mainwindow.py -k "dialog or preview"
```

- Use the project's Python interpreter (see `python-env.md`).
- **Speed.** Every test that builds `PyMdWizardMainForm` creates the whole
  main window, so window tests are slow: the full suite takes about
  5 minutes, `test_mainwindow.py` plus `test_xml_utils.py` takes 2 to 5
  minutes, while tests that don't build a window finish in seconds. While
  developing, run a subset with `-k`; run the full suite before pushing.
- **Reading results.** Judge a run by pytest's summary line ("N passed...").
  Qt WebEngine prints teardown messages ("Release of profile requested but
  WebEnginePage still not deleted") and an all-passing run can still exit
  with code 1. `conftest.py` cleans up the web pages on purpose; the noise
  is not a failure.

## File Layout

```
tests/
  data/              # Sample XML records and data files used by tests
  test_*.py          # Test modules (one per feature/module being tested)
```

## Naming Conventions

- Test files: `test_<module_or_feature>.py`
- Test functions: `test_<what_is_being_tested>()`
- No test classes — use plain functions

## Core Module Tests

For testing non-GUI logic (xml_utils, data_io, etc.):

```python
"""Unittests for core.data_io"""

import pymdwizard

def test_read_csv():
    fname = "tests/data/iris.csv"
    df = pymdwizard.core.data_io.read_csv(fname)
    assert df.shape == (150, 5)
    assert list(df.columns) == ["sepal_length", "sepal_width", ...]
```

Key patterns:
- Import via `pymdwizard` or directly from `pymdwizard.core`
- Use relative paths from project root for test data files (`"tests/data/..."`)
- Simple assertions on return values

## GUI Widget Tests

For testing PyQt widgets, use the `qtbot` fixture from pytest-qt:

```python
from PyQt5.QtWidgets import QLineEdit
from pymdwizard.gui import ContactInfo

def test_contactinfo_from_xml(qtbot):
    widget = ContactInfo.ContactInfo()
    qtbot.addWidget(widget)

    # Load test XML
    test_record = etree.parse("tests/data/some_record.xml")
    contact = test_record.xpath("idinfo/ptcontac/cntinfo")[0]

    # Populate widget from XML
    widget.from_xml(contact)

    # Assert widget state
    assert widget.findChild(QLineEdit, "fgdc_cntper").text() == "Jay Diffendorfer"
```

### Widget test pattern

1. Instantiate the widget
2. Register it with `qtbot.addWidget(widget)` (ensures cleanup)
3. Either populate via `from_xml()` or set values manually
4. Assert on widget state or XML output

### Round-trip test pattern (from_xml -> to_xml)

```python
def test_contactinfo_to_xml(qtbot):
    widget = ContactInfo.ContactInfo()
    qtbot.addWidget(widget)

    # Set widget values
    widget.findChild(QLineEdit, "fgdc_cntper").setText("Jay Diffendorfer")
    widget.findChild(QLineEdit, "fgdc_postal").setText("80225")

    # Convert to XML and assert structure
    cntinfo = widget.to_xml()
    assert cntinfo.xpath("cntperp/cntper")[0].text == "Jay Diffendorfer"
```

### Comparing full XML output

```python
from lxml import etree

cntinfo = widget.to_xml()
assert etree.tostring(cntinfo, pretty_print=True).decode() == """<cntinfo>
  <cntperp>
    <cntper>Jay Diffendorfer</cntper>
  </cntperp>
</cntinfo>
"""
```

## Mocking Modal Dialogs

Any call to `exec_()` on a dialog blocks a headless test run, so every modal
dialog a test can reach must be patched. Use `mocker.patch.object` to
suppress dialog popups during tests:

```python
from PyQt5.QtWidgets import QMessageBox

def test_mainwindow_from_xml(qtbot, mocker):
    widget = MainWindow.PyMdWizardMainForm()
    qtbot.addWidget(widget)

    with mocker.patch.object(QMessageBox, "question", return_value=QMessageBox.No):
        widget.open_file("tests/data/some_record.xml")
        # ... assertions ...
```

For multiple dialogs in one test:

```python
with mocker.patch.object(QMessageBox, "question", return_value=QMessageBox.No), \
     mocker.patch.object(QMessageBox, "warning", return_value=QMessageBox.Cancel), \
     mocker.patch.object(QMessageBox, "information", return_value=QMessageBox.Cancel):
    widget.open_file(fname)
    widget.validate()
```

### Custom dialogs (`ContentLossDialog`)

The content-loss warnings use `ContentLossDialog` (`gui/content_loss_dialog.py`),
not `QMessageBox`. It records the key of the button pressed in `clicked_key`
(`None` if closed without choosing). Simulate a click by patching `exec_`:

```python
Dialog = MainWindow.ContentLossDialog

def _click_button_matching(mocker, substring):
    def fake_exec(self):
        self.clicked_key = None
        for key, button in self.buttons.items():
            if substring in button.text():
                self.clicked_key = key
                break
        return 0

    mocker.patch.object(Dialog, "exec_", fake_exec)
```

- `test_mainwindow.py` has an autouse fixture that patches `exec_` on both
  `QMessageBox` and `ContentLossDialog` (as if the dialog were closed without
  choosing), so opening a record can never block a test. A test that checks a
  dialog installs its own patch on top.
- When a test only needs the import or save logic, stub the form instead of
  populating it: `mocker.patch.object(widget.metadata_root, "to_xml",
  return_value=xml_utils.string_to_node("<metadata>...</metadata>"))`.

## Asserting on Rich Text

Dialog text is HTML. Reduce it to plain text and assert on content and order,
not exact markup, so tests survive style changes (see `_plain()` in
`test_mainwindow.py`). Assert on markup only for properties that matter, such
as HTML-escaping of record values or the absence of a `<small>` tag.

## Keep Test Files Out of the Repo

Opening a record can write files next to it (`<record>.original.xml`,
`<record>.dropped.txt`). Never open a committed fixture in place from a test
that loads or saves it: copy it to `tmp_path` first.

```python
def test_load(qtbot, tmp_path):
    fname = tmp_path / "record.xml"
    shutil.copy("tests/data/USGS_ASC_PolarBears_FGDC.xml", fname)
    widget.load_file_content(str(fname))
```

## QSettings in Tests

When a test depends on QSettings, save and restore the original value:

```python
from pytestqt.qt_compat import qt_api

def test_settings(qtbot, mocker):
    settings = qt_api.QtCore.QSettings("USGS_2.2.0", "pymdwizard_2.2.0")
    original_value = settings.value("template_fname")
    settings.setValue("template_fname", "tests/data/some_record.xml")

    # ... test logic ...

    # Restore original setting
    if original_value is None:
        settings.remove("template_fname")
    else:
        settings.setValue("template_fname", original_value)
```

## XMLRecord / XMLNode Tests

```python
from pymdwizard.core import xml_utils

def test_open_save(tmp_path):
    # Work on a copy: save() reserializes the whole file, which would
    # otherwise change the committed fixture.
    fname = str(tmp_path / "record.xml")
    shutil.copy("tests/data/USGS_ASC_PolarBears_FGDC.xml", fname)

    md = xml_utils.XMLRecord(fname)

    # Navigate with dot notation
    assert md.metadata.idinfo.citation.citeinfo.geoform.text == "Tabular Digital Data"

    # Modify and save
    md.metadata.idinfo.citation.citeinfo.geoform.text = "testing"
    md.save()

    # Reload the saved copy and verify
    md = xml_utils.XMLRecord(fname)
    assert md.metadata.idinfo.citation.citeinfo.geoform.text == "testing"
```

## Skipping Tests

Use `pytest.mark.skip` for tests that depend on external services:

```python
@pytest.mark.skip(reason="ScienceBase integration has been removed from the GUI")
def test_url_read():
    ...
```

Tests that call a live external service (ITIS, DataCite/Crossref, the USGS
People Picker) are marked `@pytest.mark.network`. `conftest.py` skips them
automatically when there is no internet, and `pytest --no-network` skips them
always. Mock the network boundary where you can so the test runs offline.

## Test Data

- Place test XML and data files in `tests/data/`
- Use real FGDC records where possible for realistic testing
- Reference files with relative paths from the project root

## File Placement (one file per module)

- One test file per module under test: tests for `core/foo.py` live in
  `tests/test_foo.py`. Extend the existing test file rather than creating a
  new sidecar file (e.g. do NOT add `test_foo_feature.py` alongside
  `test_foo.py`).
- Do not split a single module's tests across multiple files by test type
  (unit vs property) or by feature area. Property tests, unit tests, and
  edge-case tests for the same module belong in the same file, grouped with
  section comments.
- If a module has no existing test file, create one named exactly
  `test_<module>.py`.
- When work is done in parallel and files were temporarily split to avoid
  write conflicts, consolidate them into the conventional layout before
  considering the task complete.
