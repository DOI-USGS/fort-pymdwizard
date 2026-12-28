# Tasks: Metadata Wizard UI modernization

Requirements: `requirements.md`. Design: `design.md`. Status and decisions: `status.md`.

## Conventions for every task

- Each numbered phase is one or more merge requests into `feature/ui-modernization`. Branch each from `feature/ui-modernization` with a name such as `feature/ui-<topic>`.
- **The full suite runs in the GitLab pipeline, not locally** (changed 2026-12-14). While developing, run only the tests for the module you changed (for example `pytest tests/test_utils.py -k settings`). Before merging into `feature/ui-modernization`: start the runner (`gitlab-runner.exe run` in `C:\Users\tnorkin\GitLab-Runner`), push the branch, and wait until the `pytest-windows` job shows green. It must show 0 failed and no fewer passed tests than the previous run (228 passed and 11 skipped was the baseline from the first pipeline on 2026-12-11; the count rises as tests are added). The pipeline skips tests marked `network`; the full run that includes them is done once, locally, before the release (task 10.5). Then merge either through a GitLab merge request, or with `git merge --ff-only` and a push, as was done for phase 2.
- **Batching (decided 2026-12-15, to cut pipeline runs).** Each push starts a pipeline, so commit locally and push once per merge request, not once per commit. Merge requests after phase 3: A = phases 4a and 4b together; B = phase 5 (sidebar); C = phase 6, still one merge request per section (the per-section screenshots are the review check, so sections are not combined). Phases 7, 8 and 9 are planned when phase 6 is done. The one-pipeline-per-push rule is already in `.gitlab-ci.yml` (`workflow: rules:`), but it only applies once a merge request is open: the first push of a branch runs a branch pipeline, and opening the merge request afterwards runs a second one (seen on phase 3: pipelines 887325 and 887332 for the same commit). To avoid the duplicate, create the merge request (for example as a draft) before the first push, or push with `-o merge_request.create`. The full suite still runs in the pipeline only; running it locally before a push is optional and does not replace the pipeline run.
- Also before a merge request: add tests for new behavior in the existing `tests/test_<module>.py` for that module, update `CHANGES.txt`, and add before and after screenshots to the description for visual changes (Windows, plus macOS where noted).
- The XML a record produces must not change. The invariance test from phase 0 runs in every merge request.
- Commit messages are shown to the user for approval before committing. Stage files by name.
- Requirement numbers in brackets show what each task satisfies.

## Phase 0: Preparation

- [x] 0.1 Save the baseline: record the 224 passed / 11 skipped result and the 36-of-69 pyuic comparison in `status.md` (done 2026-11-25).
- [x] 0.2 Add a test that loads each full FGDC record in `tests/data/` (three records; the `projections/*.shp.xml` files are not full records) and compares `to_xml()` output with a stored snapshot in `tests/data/to_xml_snapshots/`. It is the guard for the "XML must not change" rule. `test_to_xml_matches_snapshot` in `tests/test_metadataroot.py`; set `UPDATE_XML_SNAPSHOTS=1` to accept an intended change. [R6.4 intent, design principle 1]
- [x] 0.3 Measure `to_xml()` time on the sample records, and record it in `status.md`. It decides how unsaved-changes tracking works in phase 7. [R10.1]
- [x] 0.4 ~~GitHub Actions workflow~~ Dropped 2026-12-11: it duplicates the GitLab pipeline (0.8), and its results can't be seen from the USGS network because GitHub is blocked there. Delete `.github/workflows/tests.yml` (requirement 12.6). Do not touch `build-macos-installer.yml`, which lives on the `macos-build` branch. [R12, R2.4]
- [x] 0.5 Compare the package versions in `environment.yml` with the installer environment, and note any mismatch in `status.md`. [R2] (Done 2026-12-11: one mismatch, `habanero`; see `status.md`.)
- [x] 0.6 Take baseline screenshots of each section with `widget.grab()` at 1300×700, and store them outside the repo (a screenshots folder the user chooses). (Done 2026-12-11; see `status.md`.)
- [x] 0.7 Fix the shortcut conflict: in `PyMdWizardMainForm.build_ui`, set Save as to Ctrl+Shift+S and remove the About shortcut after `setupUi`. Add a test that no two actions share a shortcut. (The `.ui` file is changed in phase 4.)
- [x] 0.8 Add `.gitlab-ci.yml` that runs the test suite on the Windows project runner (pass or fail from the JUnit report, not the exit code). (Done 2026-12-11. The first run failed because pip couldn't reach pypi.org; `environment.yml` was changed to install everything from conda-forge. The second run, job 2430919 on `feature/ui-preparation`, succeeded: the environment built from conda-forge and the JUnit check passed. Result: 239 tests, 228 passed, 11 skipped, 0 failures, 0 errors; tests took 4 min 46 s, and the whole job 15 min 11 s including the first environment build.) Turning on "Pipelines must succeed" for merge requests is optional, and only makes sense while the runner is kept running. [R12]

## Phase 1: Prototype (throwaway, not merged)

- [x] 1.1 Build a standalone script with real widgets and dummy data: sidebar, card page, jump bar, toolbar, Problems panel, status bar, in the proposed colors. (Done 2026-12-11. Kept outside the repo, in `..\ui-prototype\` next to the screenshots, instead of on `feature/ui-prototype`: it only needs PyQt5, so the folder can be copied to a Mac. See `status.md`.)
- [ ] 1.2 Check rendering on Windows and on a Mac under Fusion, at 100% and 150% scaling. (Windows at 100% and 150% done 2026-12-11. **Deferred 2026-12-14:** the Mac check is postponed; development goes ahead and the Mac look is reviewed later, with the prototype's `--platform-scale` option and the screenshots from the first visual merge request.)
- [x] 1.3 Check that the colors meet the contrast targets, and settle the token values. (Done 2026-12-11: all 32 pairs in `ui_prototype.py` pass. The token values are in `status.md`.)
- [ ] 1.4 Show the prototype to a few regular users and record their feedback in `status.md`. (Deferred 2026-12-14, along with 1.2.)
- [x] 1.5 Decide go or no-go on Fusion for macOS. **Provisional go, 2026-12-14:** proceed with Fusion on every platform without the Mac check, and change course later if the Mac look is poor. Keep the prototype (outside the repo) for that later check instead of deleting it.

## Phase 2: Settings migration [R3]

- [x] 2.1 Add `get_settings()` and `migrate_settings()` to `core/utils.py`, using `QSettings("USGS", "pymdwizard")`. Migration order: 2.2.1, 2.2.0, 2.1.1, 2.1.0, 2.0.8, from the first non-empty store, once, without overwriting existing keys, leaving the old store untouched. (Done 2026-12-14. Both open their store through `_open_settings()`, which passes `QSettings.defaultFormat()`, because `QSettings(org, app)` ignores `setDefaultFormat()` and tests could not redirect it.)
- [x] 2.2 Replace the five `QSettings("USGS_" + __version__, ...)` constructions (`core/utils.py`, `MainWindow.py`, `settings.py`, `detailed.py`, `spatial_tab.py`) with `get_settings()`. Call `migrate_settings()` once in `launch_main` before the main window is built. (Done 2026-12-14.)
- [x] 2.3 Update tests that construct `QSettings("USGS_2.2.0", "pymdwizard_2.2.0")` directly (`test_mainwindow.py`). (Done 2026-12-14; `test_settings` uses the new `isolated_settings` fixture in `conftest.py`, so it no longer touches the real settings.)
- [x] 2.4 Tests: values copied; runs once; existing values not overwritten; old store unchanged; a one-item `recentFileList` stays a list. Manual check: install state from 2.2.1, start the branch, confirm recent files, template and font carry over. (Done 2026-12-14: 9 tests in `tests/test_utils.py`, which pass. Manual check on Windows: the first start copied the 2.2.1 values, the 2.2.1 store was left unchanged, and the font size, template, maximum rows and recent files persisted across a restart. The full suite was not run.)

## Phase 3: Styling infrastructure

### 3a Styles package [R1.1 to R1.4, R11.1, R11.2]
Changed 2026-12-14 after reviewing the approach against Qt's guidance and testing it: the colors come from a `QPalette` (not only the stylesheet); the application stylesheet is set once at startup and is never changed while the program runs (Qt warns this can leave parts of the old sheet behind), so nothing in it depends on a user setting; a font change goes through `apply_font(app)` (`QApplication.setFont`). The stylesheet in this phase holds only the tooltip and text-field rules, because Fusion draws a text field's resting border at about 2.2:1 against white, below the 3:1 target. Cards, group boxes and buttons are styled in phase 6.

- [x] 3a.1 Create `pymdwizard/gui/styles/` with `tokens.py`, `light.qss` (template), and `apply_theme(app)`. Sets the Fusion style, the palette from the tokens, the font (`apply_font`, with `platform_font_pt`) and the stylesheet. Combo boxes keep Fusion's border until the chevron icon exists (phase 6 or 8). (Done 2026-12-14.)
- [x] 3a.2 ~~Transitional `font-family` and `font-size` rules in the stylesheet.~~ Dropped: `NORMAL_STYLE` already applies the user's font inside every `WizardWidget`, and font rules in the application stylesheet would have to be changed at runtime, which Qt advises against.
- [x] 3a.3 Handle a missing or unreadable stylesheet: log a warning, keep Fusion and the palette, do not crash. (Done 2026-12-14; two tests.)
- [x] 3a.4 Call `apply_theme` from `launch_main`, after `migrate_settings()`. Add `themed_app` and `app_look_restored` fixtures to `conftest.py` for tests that need the theme (they restore the style, palette, font and stylesheet of the shared test application). (Done 2026-12-14.)
- [x] 3a.5 Focus indicator for text fields: a 2 px focus-colored border with 1 px less padding, so the field keeps its size (28 px at Arial 9 pt, against 27 px native and 30 px plain Fusion). `QGroupBox:hover` and the focus rules for other controls move to 3b and phase 6, where `NORMAL_STYLE` is removed.
- [x] 3a.6 The Settings dialog calls `apply_font(app)` and keeps `metadata_root.set_stylesheet(recursive=True)`. Replacing the latter would stop a font change reaching the existing widgets; it is removed in 3b.
- [x] 3a.7 Tests: `tests/test_styles.py` (tokens are valid colors, every contrast pair meets 4.5:1 or 3:1, no unfilled placeholder, a missing or unreadable stylesheet does not stop the theme, the palette and font are applied, a focused text field keeps its height) and `tests/test_settings.py` (2: saving applies the font; a rejected save changes nothing). **The first version failed the GitLab pipeline** (pipeline 880694, job 2436643: access violation, `-1073741819`, at 54% of the run, in `apply_theme` called by my `themed_app` fixture). Cause: the fixture applied the theme to the shared test application, which by then held about 2,600 widgets left by earlier tests (8 main windows, 2,272 frames, 182 menus). `QApplication.setStyle` and `setStyleSheet` re-polish every widget that exists, which took minutes and then crashed. The app is not affected: it applies the theme once at startup, before any widget exists. Fix: every test that changes the application's look now runs in a fresh process (`_run_in_fresh_app` in `tests/test_styles.py`), and the `themed_app` and `app_look_restored` fixtures are deleted from `conftest.py`. The style tests take 32 s; the full suite takes 305 s and passes locally (275 tests, 0 failed, 11 skipped).
- [x] 3a.8 Before and after screenshots on Windows (all six sections, 1300×700, Polar Bears record, default settings). Layout unchanged on every page. Visible changes: Fusion scroll bars and radio buttons, darker rounded text-field borders, a lighter page background. The clipped "dd ScienceBase Inf" button and "Remo" button on Distribution are in the "before" images too. First Mac screenshots still to do.

### 3b Remove per-widget stylesheet swapping [R1.5, R1.6]
Changed 2026-12-14. The stylesheet font rules that 3a dropped are back, because removing `NORMAL_STYLE` would otherwise stop the Font Size setting reaching widgets whose font is pinned with `setFont` in the generated UI files (175 `setFont` calls, 155 of them setting a family, in 53 of 71 UI files). A stylesheet font rule beats `setFont`. So `light.qss` carries the `NORMAL_STYLE` rules with the font from the settings, and `apply_font()` sets the application stylesheet again after a font change, with the same rules and only the font values different. The font rules are deleted in phase 4b. Also: `set_stylesheet()` now clears the widget's own stylesheet (it does not do nothing), because a stylesheet set by a generated UI file would otherwise come back and win over the application stylesheet.

- [x] 3b.1 `WizardWidget.set_stylesheet()` clears the widget's own stylesheet and is kept for callers. The `enterEvent`/`leaveEvent` style swap and every `in_context` flag (also in `attributes.py`, `EA.py`, `mdattr.py`, which only the removed `leaveEvent` read) are deleted. The hover look is a `QGroupBox:hover` rule. (Done 2026-12-14.)
- [x] 3b.2 `jupyterstarter.py` no longer applies `NORMAL_STYLE`. `NORMAL_STYLE`, `FOCUS_STYLE`, `ERROR_STYLE`, `ERROR_FOCUS_STYLE` and `BUTTON_PADDING` (the macOS button workaround) are deleted. (Done 2026-12-14. The button padding now applies on macOS too, because Fusion draws the buttons; this needs the Mac check.)
- [x] 3b.3 Windows screenshots for every section compared pixel by pixel with the 3a set: Data Quality and Metadata Reference identical; Identification, Entity and Attribute and Distribution differ only in the scroll bar or status bar (a few hundred pixels); Spatial differs only inside the live map. The Settings dialog renders correctly. Mac screenshots still to do.
- [x] 3b.4 Tests: `tests/test_wiz_widget.py` (6: no enter or leave override, the style strings are gone, `set_stylesheet` clears, `platform_font_pt`) and more in `tests/test_styles.py` (the stylesheet carries the font, the font family cannot break out of its quotes, the font overrides a `setFont`, a font change reaches open and new widgets and back again, a bad size and no saved font). The full suite passes locally with 3a and 3b together (275 tests, 0 failed, 11 skipped, 305 s).

### 3c Validation through widget properties [R4]
- [x] 3c.1 `styles/validation.py` has `set_validation(widget, state)` (the property, then unpolish and polish; a tab widget also re-polishes its tab bar; an unknown state raises `ValueError`) and `get_validation(widget)`. The `validation` rules are in `light.qss` for text fields, combo boxes, group boxes, frames, tab widgets and labels, each with a 4 px accent bar on the left edge in addition to the tint, so state is not color only. A text field keeps its size in every state (a wider left edge replaces the same amount of padding), and a field with an error and the focus keeps the bar and shows the focus color on its other edges. (Done 2026-12-14.)
- [x] 3c.2 `highlight_error`, `highlight_attr`, `highlight_tab` and `clear_validation` in `MainWindow.py` use it. The opacity effect (`apply_opacity_effect`, which was never undone) is removed. (Done 2026-12-14.)
- [x] 3c.3 `spdom.py` (the North and South cue, and its message label) and `theme.py` (a keyword the USGS Thesaurus does not know) use it. `NS_ERROR_FIELD_STYLE` and `UNKNOWN_TERM_STYLE` are deleted. `theme.py` remembers the state a field had before it was flagged and restores it, so an FGDC error on the same field is not lost. (Done 2026-12-14.)
- [x] 3c.4 `tests/test_spdom.py` checks the property. New tests: `tests/test_styles.py` (set, clear, a bad state, re-polish, no `setStyleSheet` in the seven functions, every state has a rule, and in a fresh process the rendered pixels: accent bar and tint for each of 3 field types and 3 states, no change in field size, the focus border over an error, survival of the mouse entering and leaving a section, clearing, group box and frame), `tests/test_theme.py` (4), and 2 in `tests/test_mainwindow.py` (validation marks real widgets and clearing resets them; the clicked error is `active-error`). (Done 2026-12-14.)
- [x] 3c.5 Reviewed on a validated record (37 errors): the tint, the dark red border and the left bar are clear, field sizes are unchanged. Tokens unchanged. Known and left for phase 7: a validation error on a container such as the Distribution page tints the whole container, as before; the inline message beside the field (R8.1) is not there yet; a combo box in a state has the left bar, rounded corners and the tint, and keeps its drop-down arrow, with a small dark mark beside the arrow where Fusion's drop-down frame meets the box. Measured: any rule for `QComboBox::drop-down` (a plain background, or a border on one side) makes Qt drop the arrow completely, so the drop-down is left unstyled until a chevron icon file exists for `::down-arrow` (phase 8); not checked on a Mac. The tab bar of a tab widget with an error is tinted only, with no bar.

### 3d Remaining colors [R1.3]
- [x] 3d.1 Every color in `gui/*.py` (outside `styles/` and the generated `ui_files/`) is a token in `gui/styles/tokens.py`: the "+" and Overview tab colors (`tab_add`, `tab_overview`), the help and validation explanation gray (`note_muted`, kept at its old value `#6B6B6B`, not the `muted` token, so nothing on screen changes), the validation red in the help text (`error`), the drag picture's red text and shade (`drag_label`, `drag_shade`), the required-field asterisk (`required_marker`, kept at `#55AAFF`), the thesaurus link (`link`), and the Preview page background (`surface`). `test_styles.py::test_gui_code_has_no_hard_coded_colors` fails if a color literal comes back. (Done 2026-12-15.) The asterisk is 2.4:1 on white, below 3:1, so it is left out of the contrast test and reviewed with phases 4 and 6.
- [x] 3d.2 Remaining `setStyleSheet` calls in `gui/*.py` (none sets a color, so none is changed here): `content_loss_dialog.py` (transparent background), `keywords_repeater.py` (clears a label), `MetadataRoot.py` (the section-button sheet, resized for the font), `place_list.py` and `theme_list.py` (hide disabled tabs), `theme.py` (italic USGS hint). The `ui_files/UI_*.py` sheets, about 60 files with their own colors and fonts, are phases 4 and 6 (4b, and the per-section work in 6.3).

## Phase 4: `.ui` cleanup [R1.7, R13]

### 4a Regeneration script
- [x] 4a.1 Add a regeneration script that runs pyuic5 from `ui_files/`. Commit it on its own. (Done 2026-12-28: `pymdwizard/gui/ui_files/regenerate_ui_files.py`, tests in `tests/test_regenerate_ui_files.py`, 14 pass. It calls `PyQt5.uic.compileUi`, the compiler behind pyuic5, because `pyuic5.exe` is not installed in `..\pymdwizard`. `--check` lists files that differ from their `.ui`; `--all` and named files regenerate. Result of `--check`: 48 match, 21 differ, after ignoring three kinds of pyuic version noise: `setContentsMargins(0, 0, 0, 0)`, the `from PyQt5 import` line and the `__main__` block. Two `UI_` files, `UI_abcd.py` and `UI_codeset.py`, have no `.ui` file and are skipped.)
- [x] 4a.2 Bring every `UI_*.py` that has a `.ui` file back in step with it. (Done 2026-12-28: `regenerate_ui_files.py --check` reports 69 match, 0 differ, and `test_committed_ui_files_match_their_ui_files` keeps it that way. The committed Python was the truth in every case, since that is what users see, so the `.ui` file was changed to match it and the `UI_` file was regenerated only where the generated code now differs. Groups: **margins** (11 files: pyuic 5.6 wrote an unset margin as 0, current pyuic writes -1, so the `.ui` now sets the 0 explicitly; no `UI_` change); **text and size policy** (`Status`: "In work" as the FGDC domain has it; `citeinfo`; `Taxonomy`; `ThesaurusSearch`); **layout** (`useconst`, `taxoncl`: the `.ui` was rewritten to the committed layout, no `UI_` change); **regenerated** (`complete`, `MainWindow`, `distinfo`, `citeinfo`, `ThesaurusSearch`, `Preview`). Two departures from the plan: `Preview` did not need a fallback moved into `Preview.py`, because `QtWebKit` does not exist in PyQt5 5.15, so `Preview.ui` now names `QWebEngineView` and the dead try/except is gone; and the Ctrl+A shortcuts in `MainWindow` were not touched here (still open for `UI_MainWindow.py`, with the 0.7 override). One keyboard change: in `citeinfo` the "Import from DOI" button is now created first, so Tab starts there, in the same order as on screen.)
- [x] 4a.3 Decide on the four `.ui` files with no generated file (`Citation.ui`, `ThemeKeywords2.ui`, `date_widget.ui`, `keyword_repeater.ui`): delete them or generate them. (Done 2026-12-28: deleted. No code imports a `UI_` module for them or loads a `.ui` file, and their last design changes were in 2017. They stay in git history.)
- [ ] 4a.4 Each regeneration commit contains regeneration only. Phases 4a and 4b go into one merge request (see Batching above), so push once when both are committed and the changed modules pass locally, and wait for the pipeline before starting phase 5.
- [x] 4a.5 Remove the case-only duplicate `UI_Taxonomy.py` / `UI_taxonomy.py`. (Done 2026-12-28: `Taxonomy.ui` is now `TaxonomyForm.ui` and generates `UI_TaxonomyForm.py`; `Taxonomy.py` imports it. Both old index entries were dropped in the same commit as the import change. Tested in two scratch clones, one at the branch before the rename and one at `main-v2.2`: `git merge` of the renamed branch exits 0 with a clean status and the Taxonomy form builds. `test_no_tracked_files_differ_only_by_case` keeps it from coming back.)

### 4b Remove font pins
- [ ] 4b.1 Remove `Arial` and `MS Shell Dlg 2` fonts and per-widget font stylesheets from the `.ui` files, and regenerate. Express bold or italic as a `class` property styled by the theme.
- [ ] 4b.2 Delete the transitional `font-family` rules from `light.qss`.
- [ ] 4b.3 Test: change the font in Settings and check labels, inputs and group boxes in every section follow it.

### 4c Size constraints [R7.7]

Merged into the section merge requests of task 6.3 on 2026-12-14. A section's cards and its size limits are on the same page, and both need the same before and after screenshots, so each section is now one merge request instead of two. Nothing was dropped: every section still gets its fixed minimum and maximum sizes removed, and the page is checked at 1300×700 and at 150% scaling. Phase 4a (regenerating the UI files) must be merged first, because the size limits are set in the `.ui` files.

## Phase 5: Sidebar [R5, R6]

- [ ] 5.1 Add `gui/sidebar.py`: a list of six entries in index order, each with a Lucide icon, a header with the app name and the metadata standard, a badge area for status (painted by an item delegate), arrow-key navigation, and accessible names.
- [ ] 5.2 In `MetadataRoot.build_ui`, add the sidebar to the left of the stacked widget, connect `section_requested` to `switch_section`, and make `switch_section` update the selection. Hide the old button frame.
- [ ] 5.3 Make `use_section` show or hide the matching sidebar entry.
- [ ] 5.4 Add Ctrl+1 to Ctrl+6 shortcuts.
- [ ] 5.5 Move the xpath-to-page mapping from `goto_error` into one function, `section_index_for_xpath`.
- [ ] 5.6 Add `set_status(index, errors, warnings)` (not yet fed by validation).
- [ ] 5.7 Delete the old button frame and its six `QToolButton`s once nothing references them.
- [ ] 5.8 Tests: selection stays in step with `switch_section`; hiding a section hides its entry; shortcuts; accessible names.

## Phase 6: Cards and jump bar [R7]

- [ ] 6.1 Add card styling to `light.qss` (surface, header from `QGroupBox::title`, no nested borders) and check it on Identification. Add the card container that switches between one and two columns at 1060 px (requirement 7.8; page-order fill, tests for order and for cards surviving a resize).
- [ ] 6.2 Add `gui/jump_bar.py` with scrolling, current-card highlighting, wrapping buttons (a flow layout) and the visibility rule (more than three visible entries and content at least 1.5 times the visible height; requirement 7.3). Tests for the threshold in both directions, wrapping, scrolling and highlight, including with two columns.
- [ ] 6.3 Roll out one section per merge request, in this order. Each merge request also does the former 4c work for that section [R7.7]: remove fixed minimum and maximum sizes that block resizing (for example `fgdc_citeinfo.setMinimumSize(1000, 360)`, `WIDGET_WIDTH` and `EXPANDED_HEIGHT` resizing), then check the page at 1300×700 and at 150% scaling (`QT_SCALE_FACTOR=1.5`):
  - [ ] Identification (14 groups from `IDInfo.build_ui`)
  - [ ] Metadata Reference
  - [ ] Distribution (known clipping to fix here: the "Add ScienceBase Info" button, `button_use_sb` in `distinfo.ui`, has a 150 px minimum width and cuts its text; the "Remove last" URL button and the right-hand panel are also cut off at 1300 px. All of it is already present in the 3a "before" screenshots.)
  - [ ] Data Quality
  - [ ] Spatial
  - [ ] Entity and Attribute (theme only, no jump bar)
- [ ] 6.4 Confirm the Yes/No sections (Point of Contact, Process Contact and others) behave exactly as before, including `has_content()`.

## Phase 7: Validation experience [R8, R10, R4.5]

- [ ] 7.1 Survey which layout types the validated fields use, to confirm the inline-message placement rules (box, form, fallback to the top of the card).
- [ ] 7.2 Add `show_message` and `clear_message` and the message label style. Wire into `highlight_error` and `clear_validation`.
- [ ] 7.3 Replace the error dialog with a dockable Problems panel at the bottom. Keep `ErrorList.add_error`, `clear_errors` and `errors`, and make `clear_errors` empty `errors` too. Drop the summary message box.
- [ ] 7.4 Update `goto_error` to switch page, scroll, focus the field and mark it `active-error`.
- [ ] 7.5 Feed `set_status` on the sidebar from the validation results.
- [ ] 7.6 Add Validate menu entry and status bar toggle for the panel.
- [ ] 7.7 Add unsaved-changes tracking (design 3.5), the save-state label, last-saved time and the error and warning counts in the status bar.
- [ ] 7.8 Tests: `test_validation` still passes; panel rows; clicking a row navigates and sets `active-error`; counts update on validate and clear; unsaved state toggles after an edit and clears after save.

## Phase 8: Toolbar [R9]

- [ ] 8.1 Add Lucide SVG icons for New, Open, Save, Validate, Preview and Review Report under `pymdwizard/resources/icons/`, with the license file. The prototype's `icons\` folder has the full set used so far (also `tag`, `shield-check`, `map`, `table`, `share-2`, `info` for the sidebar, `check`, `circle-alert`, `triangle-alert` for status, `chevron-down` for combo boxes, `x`) and the license; the sidebar icons are needed in phase 5, so bring the files in with the first phase that uses them.
- [ ] 8.2 Add `styles/icons.py` (`load_icon`) that recolors from tokens and provides normal and disabled states.
- [ ] 8.3 Add the toolbar using the existing menu `QAction`s, with tooltips that show the shortcut. Style all buttons alike (requirement 9.5).
- [ ] 8.4 Tests: each toolbar action is the same object as the menu action; tooltip includes the shortcut; disabled Review Report when `python-docx` is missing; icons render at 1x and 2x.

## Phase 9: Accessibility check [R11]

- [ ] 9.1 Check every new control for an accessible name, a visible focus indicator and keyboard use (sidebar, jump bar, toolbar, Problems panel).
- [ ] 9.2 Run the contrast test and a manual pass with a screen reader on Windows (Narrator).

## Phase 10: Release [R14]

- [ ] 10.1 Set `__version__` to 2.3.0. Confirm phase 2 is already merged.
- [ ] 10.2 Write the `CHANGES.txt` entry for the user-visible changes.
- [ ] 10.3 Update `docs/usage/` text and screenshots to the new layout, then rebuild the HTML.
- [ ] 10.4 Note in the release notes that future installers must be built from a `main-v2.2` checkout.
- [ ] 10.5 Run the full test suite locally on Windows, including the network tests that the GitLab pipeline skips (`--no-network`), and confirm the pipeline passes. Check macOS by hand with screenshots (and the prototype), since no pipeline covers it. Then merge `feature/ui-modernization` into `main-v2.2` (not into `master`).
- [ ] 10.6 Test the update path: from a 2.2.1 installation, run Help → Check for Updates and confirm the app starts without any package install.

## Phase 11: Later enhancements [R15]

- [ ] 11.1 Completeness ring in the sidebar header.
- [ ] 11.2 Removable chips for originators and keywords.
- [ ] 11.3 Ctrl+K field search.
- [ ] 11.4 Light, dark and system theme with a persisted choice.
