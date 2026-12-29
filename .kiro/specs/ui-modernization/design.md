# Design: Metadata Wizard UI modernization

Requirements are in `requirements.md`. Status and phase order are in `status.md`. This document says how each requirement is met, based on how the code works today. File and line references were read on 2026-11-25 on `feature/ui-modernization` (from `main-v2.2` at `a7c09c9`).

## 1. How the code works today

These facts drive the design.

**Navigation.** `MetadataRoot` (`gui/MetadataRoot.py`) holds a frame of six checkable `QToolButton`s (`idinfo_button`, `dataquality_button`, `spatial_button`, `eainfo_button`, `distinfo_button`, `metainfo_button`) above a `QStackedWidget` (`fgdc_metadata`). It is not a `QTabWidget`. The button order and the stack index order are the same, 0 to 5. `switch_section(i)` is the only function that changes the page. It is called by the buttons (through `section_changed`) and by `PyMdWizardMainForm.goto_error`. Advanced → Include Sections has four checkable actions (Data Quality, Spatial, Entity and Attribute, Distribution). They call `MetadataRoot.use_section`, which hides the page widget but leaves its button visible.

**Page content.** Identification, Data Quality, Spatial, Distribution and Metadata Reference each have one `QScrollArea` and expose it as `.scroll_area`. Entity and Attribute (`EA.py`) is a `QTabWidget` with west-side tabs and no `.scroll_area`. Within a page, the cards are the existing `QGroupBox`es inside each child widget. A `QGroupBox` is often the FGDC element itself (`fgdc_keywords`, `fgdc_descript`), so its object name drives `to_xml`, `from_xml` and validation lookup. Identification builds 14 widget groups in `IDInfo.build_ui` with `insertWidget(0, ...)`. `IdInfo.children()` also returns `spatial_tab.spdom`, which lives on the Spatial page but belongs to `idinfo` in the XML.

**Styling.** Every `WizardWidget` calls `setStyleSheet` on itself with a copy of `NORMAL_STYLE` (`wiz_widget.py`) in `set_stylesheet()`, again in `setup_dragdrop`, and on every mouse enter (`FOCUS_STYLE`) and leave. The font family is applied by a text `replace("Arial", family)`. About 60 generated `UI_*.py` files also contain stylesheets and fonts of their own. Qt gives a widget's own stylesheet priority over the application stylesheet for properties that conflict, and the two merge for properties that don't. So a central stylesheet can be introduced gradually: unconverted widgets keep their look, converted ones follow the theme.

**Validation.** `MainWindow.validate()` runs the XSD, calls `clear_validation()`, maps each error xpath to a widget with `make_tree().xpath_march()`, and calls `highlight_error`, which sets an object-name-scoped stylesheet on the widget. Two special cases: `highlight_attr` (attribute frame `fgdc_attr`, 16 object names) and `highlight_tab` (parent `QTabWidget`'s tab bar, 7 object names). `goto_error` maps the xpath's first segment to a section index (`idinfo/spdom` → 2) and calls `scroll_area.ensureWidgetVisible`. Three different reds are used (`MainWindow.py`, `theme.py`, `spdom.py`). Hovering a highlighted `WizardWidget` replaces its stylesheet and removes the highlight. `ErrorList.clear_errors()` clears the list widget but not `self.errors`.

**Settings.** `QSettings("USGS_" + __version__, "pymdwizard_" + __version__)` is built in five places: `core/utils.py:900` (`get_setting`, a new object per call), `gui/MainWindow.py:191`, `gui/settings.py:132`, `gui/detailed.py:162`, `gui/spatial_tab.py:163`.

**Other facts.**
- There is no unsaved-changes flag. `check_for_changes` compares the form's XML with the file only when closing.
- Status bar: a plain `QStatusBar`, used only for `showMessage`.
- `actionSave_as` and `actionAbout` are both bound to Ctrl+A, which Qt treats as ambiguous. Neither works. This is existing behavior and is not part of this work unless you decide otherwise (open decision 6).
- The Preview and Help dialogs are modal.
- Tests that pin current styling: `tests/test_spdom.py` (exact `styleSheet()` strings on the north/south fields). `test_mainwindow.py::test_validation` asserts `len(widget.error_list.errors) == 1`.
- The 224 existing tests pass today (baseline, 2026-11-25). Many tests find widgets by `fgdc_*` object name or `widget.ui.<name>`, so renaming or reparenting widgets is off limits.

## 2. Design principles

1. **Widgets keep their identity.** No `fgdc_*` object name, `ui.*` attribute, `to_xml` or `from_xml` changes. Layout and style change only. The XML output for any input must stay byte-identical, and a test checks this on the committed sample records.
2. **One navigation entry point.** `MetadataRoot.switch_section(i)` stays. The sidebar, `goto_error` and keyboard shortcuts all call it, so nothing else has to learn about the new navigation.
3. **Gradual migration through the cascade.** Introduce the central stylesheet first, then remove the old per-widget sheets one source at a time. Every merge request leaves a working app.
4. **No new imports.** Only PyQt5 modules already in the installer: `QtCore`, `QtGui`, `QtWidgets`, `QtSvg`, `QtWebEngineWidgets`. A CI job built from `environment.yml` enforces this.

## 3. Components

### 3.1 Styles package (Requirements 1, 4, 11)

New package `pymdwizard/gui/styles/` (not `theme`, which is the keyword widget).

| File | Contents |
|---|---|
| `tokens.py` | Named colors, spacing, radii, as module constants or a frozen dataclass. One source of truth. Includes the validation colors that are now duplicated. |
| `light.qss` | A `string.Template` file with `$name` placeholders for tokens. |
| `__init__.py` | `apply_theme(app)`: sets the Fusion style, builds the stylesheet from tokens and the user's font settings, calls `app.setStyleSheet`, and sets the application font. Calling it again re-applies everything. |
| `validation.py` | `set_validation(widget, state)`: sets the `validation` property (`error`, `warning`, `active-error`, or `None`) and unpolishes and polishes the widget. Also used by the inline messages (3.5). |
| `icons.py` | `load_icon(name)`: reads an SVG from `resources/icons/`, recolors it from tokens, and returns a `QIcon` with normal and disabled pixmaps (3.7). |

**Failure handling (1.4).** `apply_theme` catches a missing or unreadable `light.qss`, logs a warning, and returns after setting Fusion only.

**Fonts (1.6, 1.7).** `apply_font(app)` reads `fontfamily` and `fontsize` through `get_font_settings()`, applies `platform_font_pt` for macOS, calls `QApplication.setFont`, and sets the application stylesheet again. `apply_theme(app)` (Fusion, palette, then `apply_font`) runs once at startup. The stylesheet carries the font too: `light.qss` has the `NORMAL_STYLE` rules for QGroupBox, QLabel, QLineEdit, QTextEdit, QPlainTextEdit, QComboBox, QRadioButton and QPushButton, with `$font_family`, `$font_pt` and `$font_pt_plus` (the size plus 3, for group box titles) filled in from the settings. A stylesheet font rule beats a `setFont` call baked into a generated UI file (53 of the 71 UI files pin fonts that way), so widgets with a pinned `Arial` still follow the user's setting until phase 4b removes the pins. After 4b the font rules are deleted. The rules keep the `font:` shorthand `NORMAL_STYLE` used, so labels and fields look as before (the shorthand also resets weight and style, which the old look relied on). Qt advises against changing an application stylesheet while the program runs, because parts of the old one can be left behind; that happens when rules are removed, and here the same rules are set again with only the font values different. `tests/test_styles.py` changes the font with widgets open, and back again, to check this.

**Settings dialog.** `Settings.save_settings` calls `apply_font(QApplication.instance())`. The recursive `metadata_root.set_stylesheet(recursive=True)` call was removed in 3b.

**Hover and focus (1.5).** A `QGroupBox:hover` rule replaces `enterEvent`/`leaveEvent` (the old swap raised the border opacity of every group box in the widget the mouse was in; the rule does it for the group box under the mouse). `WizardWidget.set_stylesheet()` stays as a method, so subclasses and tests that call it keep working. It clears the widget's own stylesheet instead of setting one, because a stylesheet set by a generated UI file would otherwise win over the application stylesheet. `NORMAL_STYLE`, `FOCUS_STYLE`, `ERROR_STYLE`, `ERROR_FOCUS_STYLE`, `BUTTON_PADDING` and every `in_context` flag are deleted, and `jupyterstarter.py` no longer applies `NORMAL_STYLE`. The `*:focus` rule for controls other than text fields is part of phase 6.

**macOS.** The macOS-only removal of `QPushButton` padding (`BUTTON_PADDING`) existed because native buttons turn flat when a box property is set. Fusion draws every button itself, so the workaround is gone and the padding applies on macOS too. This is not yet checked on a Mac (tasks 1.2 and 1.4 are deferred).

**Contrast (11.1).** `tests/test_styles.py` computes WCAG contrast for each text/background token pair and each border/background pair and fails below 4.5:1 or 3:1. Tokens are chosen to pass; the test keeps them passing.

**Focus indicator (11.2).** One `*:focus` rule gives every focusable control a visible outline.

**Initial token values.** The phase 1 prototype settled these starting values (dict `T` in `ui_prototype.py`; all 32 contrast pairs it defines pass). Light page: `bg #F3F5F7`, `surface #FFFFFF`, `border #D3DAE1`, `input_border #6F7F8E`, `text #17212B`, `muted #4B5A68`, `disabled #8795A1`. Accent: `accent #0A6C80`, `accent_hover #085A6B`, `accent_soft #E0F1F4`, `on_accent #FFFFFF`; focus ring `focus #0B5CD5`. States: `error #B42318` on `error_bg #FEF0EE` (`error_bg_active #FBDAD5`), `warning #8A4B00` on `warning_bg #FFF4DA`, `success #1B6B3C` on `success_bg #E6F4EA`. Dark sidebar: `sidebar #14222E`, `sidebar_hover #1B2D3C`, `sidebar_active_bg #223647`, `sidebar_text #D6E0E8`, `sidebar_accent #5CC8D7`, `sidebar_ok #7DDBA3`, `sidebar_warn #F2B84B`. They are expected to change in review, and changing them is a token edit.

### 3.2 Settings migration (Requirement 3)

A single helper in `core/utils.py`:

- `get_settings()` returns `QSettings("USGS", "pymdwizard")`. The org and app names have no version. The five existing constructions call it. `core/utils.py` already imports `QSettings`, so this adds no new dependency for `core/`.
- `migrate_settings()` runs once at startup, before the main window is built. If the new store has no `settings_migrated` key, it walks an ordered list of candidate old stores, newest first, and copies every key from the first one that is non-empty. It then writes `settings_migrated=True`. It never overwrites a key already present in the new store, and never touches the old store (3.5).
- Qt cannot list which organizations exist, so the candidate list is explicit, newest first: `2.2.1`, `2.2.0`, `2.1.1`, `2.1.0`, `2.0.8`. Each is tried as `QSettings("USGS_<v>", "pymdwizard_<v>")`. Git tags `v2.0.8`, `v2.1.0`, `v2.2.0` and `v2.2.1` all use this naming. 2.1.1 appears in `CHANGES.txt` but has no tag, so its naming is assumed and a missing store is simply skipped.
- Both the new and the old stores are opened by a small helper, `_open_settings(org, app)`, which passes `QSettings.defaultFormat()` and the user scope. `QSettings(org, app)` always uses the native format and ignores `QSettings.setDefaultFormat()`. The default format is the native one, so the application is unchanged; tests set it to the ini format so that no test writes to the registry.
- Tests that touch settings use the `isolated_settings` fixture (`tests/conftest.py`), which points the user and system ini paths at a temp folder. It is opt-in, not automatic, so other tests still use the real store. `test_mainwindow.py::test_settings` is updated to `get_settings()` and this fixture.
- Lists such as `recentFileList` are copied as lists. Test that a one-item list stays a list after the copy.

This ships in the first release that uses the fixed name, which must not be later than the `__version__` change (3.4).

### 3.3 Sidebar (Requirement 5)

New widget `gui/sidebar.py`, `Sidebar(QListWidget-like)`. A custom widget on a `QListWidget` or a small `QListView` gives arrow-key navigation, selection, and accessibility for free. Each row shows an icon-or-count badge and the section name.

- `MetadataRoot.build_ui` builds a horizontal layout: sidebar on the left, the existing `QStackedWidget` on the right. The old button frame (`ui.frame` and its six buttons) is hidden in the first sidebar change and deleted in a later cleanup commit, so the objects `idinfo_button` etc. exist until nothing references them.
- Entries are in index order 0 to 5: Identification, Data Quality, Spatial, Entity and Attribute, Distribution, Metadata Reference. The names match the current button text.
- Each entry has a Lucide icon (`tag`, `shield-check`, `map`, `table`, `share-2`, `info`). The list sits on a dark panel about 284 px wide, which is the width "Entity and Attribute" needs in bold next to a badge. Above the list, a header shows the app name and the metadata standard in use. The selected entry has a lighter background and an accent bar on its left edge, and the keyboard-focused entry has an outline. (All of this is shown by the phase 1 prototype.)
- The sidebar is drawn by an item delegate, so a badge (a count in a red or amber pill, or a check mark) is painted on the right of each row.
- When an optional section is hidden, its entry is hidden and its Ctrl+*n* shortcut does nothing. WHEN the section being shown is hidden, the Wizard goes to Identification.
- The sidebar emits `section_requested(int)`, connected to `MetadataRoot.switch_section`. `switch_section` updates the selected entry, so selection stays correct no matter who navigated.
- `use_section(which, value)` also calls `sidebar.set_entry_visible(index, value)`. This fixes the current behavior where a hidden section's button stays visible.
- Shortcuts: Ctrl+1 to Ctrl+6, defined as `QShortcut`s on the main window with `ApplicationShortcut` context. Ctrl+N is File → New and is not touched.
- Status per entry: `set_status(index, errors, warnings)`. A page with none shows a check icon; otherwise a count badge with an icon. Color is never the only signal (5.4).
- Accessible name: `"Identification, 1 error"`, set through `setAccessibleName` on each row's item data and updated by `set_status`.
- Page counts come from the Problems model (3.5). The xpath-to-page mapping that `goto_error` uses inline moves to one function, `section_index_for_xpath(xpath)`, used by both.

Identification stays one entry (Requirement 6). The sidebar takes its entries from a list, so a later split adds entries without changing the widget.

### 3.4 Cards and jump bar (Requirement 7)

**Card.** No new widget class. A card is the existing top-level `QGroupBox` of each child widget, styled by `light.qss`: surface background, a header drawn by `QGroupBox::title`, a thin border, and a rule that removes borders from group boxes nested inside another group box (`QGroupBox QGroupBox { border: none; }`). This avoids touching object names and layouts. Where a widget has an inner frame that draws its own border (`.QFrame` in `NORMAL_STYLE`), the rule moves into the theme and the border is dropped for nested frames.

**Page header.** Each page shows its section name as a large title above the page's existing intro line and the "* = Required" legend, which the pages have today. The title comes from the sidebar entry's name, so the two stay in step. (Added after the phase 1 prototype; the prototype shows it.)

**Jump bar.** New widget `gui/jump_bar.py`.
- `JumpBar(scroll_area, entries)` takes `(label, widget)` pairs. Each page class builds its list where it already builds its widgets (`IDInfo.build_ui` has the 14 groups). A button calls `scroll_area.ensureWidgetVisible(widget)` then `verticalScrollBar().setValue(widget.y() - margin)` so the card is at the top (7.4).
- Current-card highlight: on `verticalScrollBar().valueChanged`, pick the entry whose widget has the lowest top (mapped to the scroll area's content) that is still at or above the viewport top plus a margin. This holds in the two-column layout, where tops are not in list order. At the end of the scroll range the last entry is highlighted. Debounced with a 50 ms single-shot timer.
- Entries whose widget is hidden (`isVisible()` false, for example a hidden section) are skipped. A page shows a jump bar only when it has more than three visible entries and needs real scrolling (7.3): the bar is shown when the scroll bar's maximum is at least half of its page step (content at least 1.5 times the visible height), and hidden otherwise. The check runs when the scroll range changes (`rangeChanged`). Showing the bar shrinks the visible area and hiding it grows it, so the check cannot flip back and forth at the threshold.
- The buttons sit in a flow layout (a custom `QLayout` with `heightForWidth`), so they wrap onto more rows when the window is narrow. A plain `QHBoxLayout` forced the prototype's window to 1463 px wide.
- Entity and Attribute has no jump bar (7.6).
- Jump bar buttons are checkable `QToolButton`s with an accessible name (11.3) and keyboard focus.

**Sizes (7.7).** Several widgets set fixed minimum sizes (`fgdc_citeinfo.setMinimumSize(1000, 360)`, `WIDGET_WIDTH`, `resize()` with `EXPANDED_HEIGHT`). Each section's merge request in phase 6 relaxes those for its own page (this was a separate phase 4c until 2026-12-14), with a screenshot check at 1300×700 and at 150% scaling (`QT_SCALE_FACTOR=1.5`).

**Two columns on wide windows (7.8).** A small container widget holds the page's cards and moves them between two column layouts when its width crosses 1060 px (checked in `resizeEvent`, applied through a zero-delay timer). Cards are moved, not recreated, so values and widget identity are untouched. The phase 1 prototype (`ui_prototype.py`, class `CardColumns`) shows this working. The prototype puts each card in the shorter column. The real version fills the left column with the first half of the cards in page order, then the right column, so reading order and Tab order stay in page order. The jump bar's "current card" test uses the lowest card top at or above the viewport top, because with two columns the card tops are not in list order. Scrolling to a card works the same in both layouts.

**Yes/No sections (7.5).** Nothing changes in `PointOfContact`, `proccont`, `citeinfo` and similar. The radio still drives `show()`/`hide()` and `has_content()`.

**Card page recipe (added 2026-12-29, after Identification).** Every section page is converted the same way, in one pass, against this target. Measure with `screenshots-20261211\audit_page.py <section>` (outside the repo, real fonts, theme applied; never `QT_QPA_PLATFORM=offscreen`, which has no fonts and measures text about three times too wide).
1. **Target.** At 1300 px the page area is 949 px wide. A page needs no sideways scroll there, and no card has a minimum width above 450 px, so two cards fit side by side from 1060 px. (Identification's Citation card is 924 px and Keywords and Point of Contact are over 600, so two columns start only above about 1590 px there; closing that is optional.)
2. **Page structure.** The page's cards are the section widgets in page order, in a `CardColumns` inside the scroll area, with a `JumpBar` above the scroll area (`IDInfo.build_ui` is the model). The fixed `two_column`, `two_column_left` and `two_column_right` containers are removed from the `.ui` file. Each section's outermost group box is a card (`styles.cards.top_level_group_boxes`).
3. **Labels.** Instruction text and Yes/No question labels have `wordWrap` on. A label in a row with the Yes and No radio buttons is the usual cause of a 500 px minimum.
4. **Rows.** A row of side-by-side fields that is wider than 450 px must wrap or be split into rows. `RepeatingElement` already wraps its button row (`ButtonRowLayout`).
5. **Fixed sizes.** No fixed minimum or maximum width on a section widget or a button (for example 1000 px on `fgdc_citeinfo`, 310 px on Status, 150 px on `button_use_sb`). A fixed width on a single field, such as a date, is fine.
6. **Header.** The intro line above the page sits in a row with a fixed height, so a wrapped label shows only its first line. Leave it unwrapped (the audit lists it under LABELS; ignore it when it is under about 930 px), or shorten the text.
7. **Checks.** Run the audit before and after. Test: cards are in page order and marked as cards, the jump bar has one button per card, the old containers are gone, and `test_to_xml_matches_snapshot` still passes. Run only the changed modules' tests locally; the pipeline runs the full suite.
8. **Entity and Attribute** keeps its attribute columns side by side and scrolls sideways by design (theme only, no jump bar).

### 3.5 Validation, inline messages and Problems panel (Requirements 4, 8, 10)

**Property-based highlighting (Req. 4).**
`highlight_error`, `highlight_attr`, `highlight_tab` and `clear_validation` call `set_validation(widget, state)` instead of `setStyleSheet` (built in phase 3c). The rules are in `light.qss`, one group per widget type, with the tokens `error`, `error_bg`, `error_bg_active`, `warning` and `warning_bg`:

```
QWidget[validation="error"]        { background-color: $error_bg; }       /* containers */
QLineEdit[validation="error"], QTextEdit[...], QPlainTextEdit[...]
                                   { background: $error_bg; border: 1px solid $error;
                                     border-left: 4px solid $error; padding: 1px 3px 1px 0px; }
QLineEdit[validation="active-error"] ... { border: 2px solid $error; border-left: 4px solid $error;
                                           padding: 0px 2px 0px 0px; }
QLineEdit[validation="error"]:focus ...  { border: 2px solid $focus; border-left: 4px solid $error; ... }
QComboBox[validation="error"], QGroupBox[validation="error"]  { tint, border, 4 px left bar }
QFrame[validation="error"]         { border: 2px solid $error; }          /* fgdc_attr frame */
QTabWidget[validation="error"] QTabBar { background-color: $error_bg_active; qproperty-drawBase: 0; }
QLabel[validation="error"]         { color: $error; }                     /* the North/South note */
```

The type-selector forms match only the widget that carries the property, not its descendants, so unlike `QWidget#name` there is no accidental cascade. A text field keeps its size in every state: the wider left edge replaces the same amount of padding, which a test checks on rendered pixels. `set_validation` calls `style().unpolish(w); style().polish(w)` because Qt does not re-evaluate property selectors on its own, rejects a state it has no rule for (`ValueError`), and for a tab widget also re-polishes its tab bar. The same function handles the north/south cue in `spdom.py` (`NS_ERROR_FIELD_STYLE`, deleted) and the unknown-keyword highlight in `theme.py` (`UNKNOWN_TERM_STYLE`, deleted; the field's earlier state is remembered and restored, so an FGDC error on the same field is not lost). `tests/test_spdom.py` checks the `validation` property instead of stylesheet strings.

Because the theme sheet is no longer swapped on hover (3.1), the highlight survives hovering (tested). `apply_opacity_effect(line_edit, 0.95)` in `highlight_error`, which `clear_validation` never undid, is deleted, because the accent bar and message replace it. The look was reviewed on a validated record (open decision 4): the tokens were kept as they are.

**Combo boxes.** A combo box in a state is drawn by the stylesheet, and any rule for `QComboBox::drop-down` makes Qt drop the arrow completely (measured: 0 arrow pixels, against 24 for a plain combo box). So the drop-down is left unstyled. The arrow stays, with a small dark mark beside it where Fusion's drop-down frame meets the box. A clean look needs a chevron icon file for `::down-arrow` (phase 8).

**Accent bar (4.5).** For `error`, `warning` and `active-error`, the stylesheet adds a 4 px left edge in the state's color in addition to the tint, so state is not color-only. A tab widget's tab bar is tinted only.

**Inline messages (8.1).** `styles/validation.py` also provides `show_message(widget, text)` and `clear_message(widget)`. A small row (an icon, then a `QLabel` with object name `validation_message`, role-styled; the icon is an alert circle for errors and a triangle for warnings) is inserted directly after the widget in its parent layout:
- `QBoxLayout`: `insertWidget(index + 1, label)`.
- `QFormLayout`: inserted as a new row after the field's row.
- `QGridLayout` or no layout match: the label goes at the top of the nearest enclosing card (`QGroupBox`) instead of directly below the field.

Labels are created lazily, kept in a dict on the form for cleanup, and deleted by `clear_validation`. They are also set as the field's `accessibleDescription`. **Risk:** FGDC fields live in about 70 different generated layouts. Phase 7 starts with a survey of which layout types the validated fields use, and the fallback is a deliberate design choice, not a failure (open decision 5).

**Problems panel (8.2 to 8.5).**
- A `Problem` record: `severity`, `section` (page index and name), `message`, `xpath`, and a weak reference to the widget.
- `ErrorList` keeps its public names (`add_error`, `clear_errors`, `errors`) so `test_validation` and `goto_error` keep working. Its `clear_errors` also empties `self.errors`. It becomes the panel's content: a `QTreeWidget` grouped by section (the section name and its problem count form the group row), with Severity, Field and Message columns, so the section is shown by the group (8.4). Errors and warnings each have an icon as well as a word. The panel is closed until the first validation run, then opens about 130 px tall, and the user can drag it taller.
- `PyMdWizardMainForm.build_ui` replaces `error_list_dialog` with a `QDockWidget` at the bottom. The existing `QMessageBox` summary after validation is dropped in favor of the panel opening, since the panel states the count. Closing and reopening: Validate menu entry "Show Problems Panel" (checkable) and the status bar counts (8.5).
- Selecting a row calls `goto_error`, which now: switches the page through `switch_section`, scrolls with `ensureWidgetVisible`, focuses the widget, and sets `active-error` through `set_validation`. Restoring the previous active field uses `set_validation(prev, "error")`.
- Today the XSD validator produces only errors. Warnings appear in the model so the panel and sidebar can show them, and the thesaurus check (`feature/thesaurus-controlled-vocab-validation`) is the natural first source. No warning source is added in this work.

**Status bar (Requirement 10).** Three permanent widgets added with `addPermanentWidget`: a save-state label, a problems-count button (toggles the panel), and the last-saved time. `showMessage` calls keep working.

**Unsaved-changes tracking (10.1).** A `RecordState` object on the main window stores the serialized XML at load and at save (`xml_utils.node_to_string(metadata_root.to_xml())`). A debounced single-shot timer (800 ms) recomputes after key and mouse release events caught by one event filter on `metadata_root`, and compares with the stored snapshot. If `to_xml()` on a full record is too slow, the fallback is to compare on focus change only. Phase 0 measures `to_xml()` time on the sample records. The existing `check_for_changes` on exit stays as it is.

### 3.6 Toolbar (Requirement 9)

A `QToolBar` added in `PyMdWizardMainForm.build_ui`. Each button shows its icon with the action's text beside it. It uses the existing `QAction` objects (`actionNew`, `actionOpen`, `actionSave`, `actionRun_Validation`, `actionPreview`, `generate_review`), so the slots, shortcuts and enabled state (for example `generate_review` disabled when `python-docx` is missing) are shared with the menu automatically. Each action gets an icon via `load_icon` and a tooltip of the form `"Save (Ctrl+S)"` built from `action.shortcut()`. All toolbar buttons are styled the same (9.5). A solid primary button and a tinted one were tried for Validate in the phase 1 prototype and rejected: Validate is one of several routine actions and shouldn't stand out.

**Icons.** A committed set of SVGs under `pymdwizard/resources/icons/` (the folder exists), with the license file beside them. `load_icon` reads the SVG text, substitutes `currentColor` with a token color, renders with `QtSvg.QSvgRenderer` into a `QPixmap` at 1x and 2x, and registers `QIcon.Normal` and `QIcon.Disabled` pixmaps. Candidate set: Lucide (ISC), Tabler (MIT), Material Symbols (Apache 2.0). Proposal: Lucide, for consistent stroke style and the simplest license (open decision 3).

### 3.7 `.ui` cleanup and regeneration (Requirement 13)

Baseline findings (2026-11-25), 69 `UI_*.py` files checked by AST comparison with pyuic 5.15.11:
- 36 are identical after normalization.
- 33 differ. Most are version noise (pyuic 5.6 `setContentsMargins(0,0,0,0)` lines, the `__main__` block). These files regenerate safely.
- These differ in ways that matter and need a decision per file before regeneration: `UI_Preview.py` (hand-written `QWebView` → `QWebEngineView` fallback), `UI_taxoncl.py` (different class name and structure from its `.ui`), `UI_ThesaurusSearch.py`, `UI_useconst.py`, `UI_citeinfo.py` (a label text differs), `UI_Taxonomy.py`, `UI_spref.py`.
- Four `.ui` files have no `UI_` file and no references: `Citation.ui`, `ThemeKeywords2.ui`, `date_widget.ui`, `keyword_repeater.ui`.

Plan:
- Phase 4a adds a regeneration script (location to be chosen, for example next to the `.ui` files) that runs from `ui_files/` so icon paths stay relative. For each differing file, the hand edit is either moved into the `.ui` file or into the Python widget class (for example, the `QWebView` fallback goes into `Preview.py`), then regenerated. Regeneration commits contain only regeneration.
- `UI_Taxonomy.py` and `UI_taxonomy.py` were one file on Windows. They were replaced by `UI_TaxonomyForm.py`, generated from `TaxonomyForm.ui`, so no special procedure is needed any more (tasks.md 4a.5).
- Phase 4b removes `QFont("Arial")` pins and per-widget font stylesheets from `.ui` files, and replaces bold or italic with a `class` property styled by the theme.
- Size constraints are adjusted in each section's phase 6 merge request (formerly phase 4c).

### 3.8 Continuous integration (Requirement 12)

`.gitlab-ci.yml` defines one job, `pytest-windows`, for a GitLab project runner that uses the shell executor on a Windows machine.
- The runner is started by hand (`gitlab-runner.exe run`) on a machine that stays on. A pipeline waits as "pending" until the runner is running.
- Steps: build a conda environment from `environment.yml` into a folder named after a hash of that file (kept between runs, so only the first run, and a run after the file changes, is slow; a folder without a `.ci-complete` marker is rebuilt), then run `pytest tests --no-network -q` with `QT_QPA_PLATFORM=offscreen` through `conda run`. The Miniforge folder comes from the project CI/CD variable `CONDA_ROOT`, so no machine path is committed.
- Pass or fail is read from the JUnit report (`pytest-results.xml`), not from pytest's exit code, because Qt WebEngine can crash while Python shuts down after every test has passed.
- Tests marked `network` are skipped (`--no-network`). The full suite with network tests is run locally on Windows before the release merge (task 10.5).
- The environment is built from conda-forge alone: the `pip:` section was removed from `environment.yml`, because the runner's network can't reach pypi.org.
- There is no GitHub Actions test workflow. The GitHub mirror can't be reached from the USGS network, so its results could not be seen, and it would only repeat the GitLab pipeline. Linux and macOS are checked by hand.
- Because the build starts from `environment.yml`, a missing dependency or an import outside that file fails there (2.4). CI uses the conda environment, while the local development Python is the installer's. A mismatch between them would show up as a CI-only failure and is worth finding early.

## 4. Order and dependencies

The order in `status.md` stands, with these dependencies recorded:
- Phase 3b (remove the per-widget stylesheet and hover swap) needs phase 3a first. It does not need 4b, because the transitional font rules in the stylesheet (3.1) keep the family and size setting working for widgets that still pin `Arial`.
- Phase 3c (property-based validation) needs 3b first, or hovering still wipes highlights on widgets that keep their own sheet.
- Phase 7 (Problems panel, inline messages, status bar) needs the sidebar (phase 5) for page counts, and 3c for the property mechanism.
- Phase 6 (cards, jump bar) needs 3a and 3b so the card look comes from the theme.

## 5. Testing

- **Regression.** The existing 224 tests must pass at every merge request. `test_spdom.py` is updated in phase 3c.
- **XML invariance.** A test loads each record in `tests/data/`, writes `to_xml()` before the redesign branch and after, and compares serialization. Run in CI at every merge request.
- **Theme.** `test_styles.py`: `apply_theme` with a missing QSS logs a warning and doesn't raise (1.4); token contrast (11.1); after `apply_theme`, a widget's `font().family()` or stylesheet rule reflects the setting (1.6).
- **Validation.** `set_validation` sets the property and repolishes (a styled widget changes its reported palette or `styleSheet`-resolved color); `clear_validation` resets it; no `setStyleSheet` calls remain in `highlight_*` (4.4), checked with a grep-style test.
- **Settings.** In a temporary `QSettings` location: migration copies values, runs once, doesn't overwrite, leaves the old store alone (Requirement 3).
- **Sidebar.** Selection and `switch_section` stay in sync; hiding an optional section hides its entry; Ctrl+1..6; accessible names include counts.
- **Jump bar.** Builds only above three entries; scrolls; highlights the current card.
- **Accessibility.** Every new control has a non-empty accessible name.
- **Manual.** Windows and macOS screenshots before and after each visual merge request (see `status.md`), including 1300×700 and 150% scaling.

## 6. Risks

| Risk | Effect | Mitigation |
|---|---|---|
| Fusion changes the Mac look | Users on macOS see non-native controls | Decided 2026-12-14 to go ahead without the Mac prototype check (tasks 1.2 and 1.4 deferred). Check on a Mac early, with the prototype's `--platform-scale` option and the first visual merge request, and revisit the choice of Fusion if it looks poor |
| Remaining widget-level stylesheets in generated UI files override the theme | Part of a page looks old | Phase 3d audit script lists remaining `setStyleSheet` calls; fixed in `.ui` files |
| Inline message cannot be inserted below some fields | Message appears at card level, not beside the field | Fallback defined in 3.5; survey in phase 7 |
| Unsaved-changes check is slow on large records | UI stutter | Measure in phase 0, fall back to focus-change checks |
| A `UI_*.py` regeneration drops a hand edit | Runtime failure (for example the Preview) | Phase 4a resolves each differing file before regenerating; tests |
| Settings migration misses an old version | A user's preferences reset | Explicit candidate list from the release history; manual test with a 2.2.0 and 2.2.1 store |
| CI environment differs from the installer environment | Passes locally, fails in CI, or the reverse | Compare package versions in phase 0 |
| Settings keys are written as `str` instead of `list` | `recentFileList` breaks after migration | Test for a one-item list |

## 7. Open decisions

1. **Identification:** one page for now (decided). The split is deferred.
2. **Released versions that stored settings:** resolved from the release tags (see 3.2).
3. **Icon set:** Lucide (decided 2026-11-25).
4. **`apply_opacity_effect` in `highlight_error`:** removed (decided 2026-11-25). The new highlighting is new visual design, so its appearance is reviewed after it is built and adjusted then.
5. **Inline message fallback:** when a field has no insertable position, show the message at the top of its card (decided 2026-11-25).
6. **Duplicate Ctrl+A on Save as and About:** fix in an early merge request (decided 2026-11-25). Save as becomes Ctrl+Shift+S, the standard shortcut. About gets no shortcut, because Ctrl+A is "select all" in every text field and About is rarely used. The docs don't mention either shortcut. `UI_MainWindow.py` is one of the files that can't be regenerated blindly (3.7), so the early fix sets the two shortcuts in `PyMdWizardMainForm.build_ui` after `setupUi`. Phase 4 changes them in `MainWindow.ui` too and removes the override.
7. **Settings names:** `QSettings("USGS", "pymdwizard")` (decided 2026-11-25).
