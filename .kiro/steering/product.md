 # Metadata Wizard (fort-pymdwizard)

A PyQt5 desktop application for creating, editing, previewing, and validating
FGDC CSDGM geospatial metadata XML records. Developed by the USGS Fort Collins
Science Center.

- Version: 2.2.1 (November 2026)
- Python: 3.13 (supports 3.10–3.13)
- GUI framework: PyQt5 (+ PyQtWebEngine)
- License: CC0 1.0 Universal (public domain)
- Package manager: Conda (`environment.yml`)

## Key features

- Auto-population of metadata sections (spatial reference, entity/attributes)
  from data files (CSV, Excel, Shapefiles)
- USGS contact information and ITIS taxonomic data integration
- Built-in FGDC validator with GUI error highlighting
- Drag-and-drop of sections and subsections
- Cross-platform, with Windows as the primary target (installer distribution)

## Architecture

```
pymdwizard/
  MetadataWizard.py    # CLI launcher and entry point
  __init__.py          # Package root, defines __version__
  core/                # Non-GUI logic: XML, data I/O, spatial, validation
  gui/                 # PyQt5 widgets, each mapping to an FGDC element
    ui_files/          # Auto-generated UI classes from Qt Designer .ui files
  resources/           # Icons, templates, FGDC schemas, XSLT, spelling
tests/                 # pytest + pytest-qt tests (test data in tests/data/)
docs/                  # Sphinx documentation
```

Core vs GUI separation:
- `core/` handles XML parsing, validation, data reading, and business logic.
  It must not import PyQt.
- `gui/` defines PyQt widgets and imports from `core/` for XML operations.
- The bridge between them is `to_xml()` (widget -> lxml element) and
  `from_xml()` (lxml element -> widget).

Deeper, area-specific conventions live in scoped steering files that load only
when you work in the relevant directory:
- `pyqt-widget-patterns.md` (loads for `pymdwizard/gui/**`)
- `xml-csdgm-conventions.md` (loads for `pymdwizard/core/**`)
- `testing-conventions.md` (loads for `tests/**`)

## Key dependencies

| Library | Purpose |
|---------|---------|
| PyQt5 + PyQtWebEngine | GUI framework |
| lxml | All XML parsing, creation, XPath, validation |
| pandas / geopandas | Tabular data reading, attribute table display |
| GDAL / fiona / shapely / pyproj | Geospatial data handling |
| requests / beautifulsoup4 | Web services (USGS contacts, ITIS taxonomy) |
| python-docx | Review document generation |
| sciencebasepy | USGS ScienceBase integration |
| habanero | DOI/CrossRef lookups |

## Build and run

```bash
# Create/activate conda environment
conda env create -f environment.yml
conda activate pymdwizard

# Run the application
python pymdwizard/MetadataWizard.py [xml_file] [data_file]
#   xml_file  = FGDC/BDP XML file to load
#   data_file = CSV/SHP file for auto-populating spatial/entity sections

# Run tests
pytest tests/
```

## Coding conventions (project-wide)

- PEP8; Black formatter recommended. Numpy-style docstrings.
- Every Python file opens with a shebang, `# -*- coding: utf8 -*-`, and a
  docstring block with the USGS/license header plus PURPOSE and NOTES sections.
- Imports are grouped: standard library, then non-standard, then custom, with
  the non-standard and custom groups wrapped in `try/except ImportError as err:
  raise ImportError(err, __file__)`.
- Naming: module files `snake_case`; GUI widget modules `PascalCase` matching
  the FGDC element (e.g. `ContactInfo.py`); classes `PascalCase`;
  functions/methods `snake_case`.
- UI widget object names that map to FGDC XML tags are prefixed `fgdc_`
  (e.g. `fgdc_cntper` -> `<cntper>`).
- Do NOT hand-edit `ui_files/UI_*.py`; regenerate from the `.ui` file via
  `pyuic5 file.ui -o UI_file.py`.
- QSettings are stored under org `USGS_2.2.0`, app `pymdwizard_2.2.0`.

## Platform considerations

- Windows is the priority (installer distribution). Requires special PATH setup
  for GDAL (see `MetadataWizard.py::set_clean_path()`) and PEM certificate
  handling for DOI organizational access.
- Code should work on macOS/Linux, but Windows is the priority.

## Release / update mechanics

- Active development and release branch: `main-v2.2`. The in-app update feature
  pulls updates from `main-v2.2`.
- Legacy branch: `master` (older installations). DO NOT merge `main-v2.2` into
  `master` — users on old installations will break.

## Git remotes

- Primary (GitLab, source of truth): https://code.usgs.gov/usgs/fort-pymdwizard.git
- Mirror (GitHub, read-only): https://github.com/DOI-USGS/fort-pymdwizard

## Contact & resources

- User docs: https://doi-usgs.github.io/fort-pymdwizard
- Build Sphinx docs: `sphinx-build -b html docs docs/html_output`
- Issues: https://github.com/DOI-USGS/fort-pymdwizard/issues
- Contact: ask-sdm@usgs.gov
- DOI: https://doi.org/10.5066/F7V9870D
