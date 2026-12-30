# Status: Metadata Wizard UI modernization

Read this file first when resuming. It records decisions made while planning, the phase order, open questions and the next step. The requirements are in `requirements.md` in this folder.

Last updated: 2026-12-30.

## Handoff for the next session (latest, end of 2026-12-30)
- **State:** `feature/ui-cards-identification` is pushed to GitLab (tracking `origin`; it carries the 3 jump-bar commits under it). No merge request yet; open one (draft) when Identification is done. Last commits: `3370129` status archive, `b73433a` tab style, `f2120fd` full-width cards, `d58b31d` Data Quality redesign. The branch pipeline runs once the runner is started.
- **First task, one bounded try:** fix the Process Step card staying tall after the contact form's Yes then No. Facts: resizing the window fixes it, and it happens only when Source Inputs is set to "No Sources were used". Likely cause: the column heights in `CardColumns` recalculate only when something forces the whole container to lay out again. With sources described, the Source Inputs tab widget's `fit_tab_page` sets minimum heights, the full-width row changes, and the whole container recalculates as a side effect. With no sources, nothing does. Check first: does the source tab widget's fit run when the contact form closes? Then fix by making the Data Quality card container lay out again after the form closes, as a resize does (in `proccont.contact_used_change`, which already calls `refresh_layouts`; or a `CardColumns` method to re-apply its layout). Turn the two xfail tests in `test_dataquality.py` back into normal tests if it works. If it doesn't work in that try, stop and offer the fallback: show the contact form below the step tabs instead of inside the tab page. The user rejected making Source Inputs switch between half and full width (it does not touch this bug, and the card would jump away from the pointer).
- **Then:** the Identification mockup (see Next below), and the inside of one source (see Still to do).
- **Earlier on 2026-12-30:** Distribution URL list as a link-style list with a per-row "×" (`RepeatingElement(link_style=True)`, `9055291`); growing text boxes sized from the document, with a visible scroll bar handle in text boxes (`4af1af4`); the chosen option row title stays bold after a record loads (`chosen` property, `bf6e254`); one spacing for cards, fields and the contact form (`1dac710`); the Metadata Reference redesign from the approved mockup (`8ae6b8e`, mockup in `ui-prototype\metadata_reference_mockup.py`).
- **Data Quality redesign (committed, `b73433a`, `f2120fd`, `d58b31d`):** mockup approved first (`ui-prototype\data_quality_mockup.py`, images in `ui-prototype\mockups\data_quality_*.png`); the page's own wording is kept. (1) `RepeatingElement(tab_style=True)`: no add or remove buttons, a green "+" tab after the last tab adds one, the chosen tab has a "×" (shown only with more than one tab); used by Process Step and Source Inputs, other tab users are unchanged. (2) `CardColumns(full_width=[...])`: cards that span the page under the columns, must be the last cards; Source Inputs uses it. (3) The page: the report cards and Positional Accuracy as cards with a muted help line, the step form (bold labels, date field 180 px with a "*" label row, the two source lists as link-style lists on one grid so they line up, the contact question as a Yes / No toggle under a divider and a "Process Step Contact" subheading), and Source Inputs as two option rows. The `.ui` files and `UI_` files were changed and regenerated; the `proccont` group box is now a plain widget named `fgdc_ptcontac`.
- **Known bug, Process Step contact:** the form sits in a tab page, and `QTabWidget` does not pass a page's size change up. Fixed so far: the fixed minimum heights in `procstep.ui` (270), `ProcessStep.ui` (175) and `sourceinput.ui` (100) are 0, and `RepeatingElement.fit_tab_page` gives the chosen page and the tab widget a minimum height from the page's layout minimum (its height for width lags). Result: the card grows on "Yes" in the app, but stays tall after "No" until the window is resized. The user accepted it for the commit; the first task above is one more try. The two tests in `test_dataquality.py` are non-strict xfail (grow is flaky in a long run). If it is still a problem, the simpler fix is to show the contact form below the tabs instead of inside the tab page.
- **Changed after review (2026-12-30):** option row titles are always bold (all pages, including Distribution); the "+" tab is a `tabplus` label in the tab, 14 pt, normal weight, green, so it looks like the "×" (the user rejected bold); the tab "×" has a 10 px gap from the title (`TAB_X_GAP`, approved); "The source inputs are described below" with the examples on a muted line under it.
- **Still to do on Data Quality:** the inside of one source (`srcinfo.ui`: abbreviation, scale, type of resource, time period, currentness reference, contribution, and the citation) is still the old layout. Plan: lay out the source's own fields as the mockup pattern (labels above fields, abbreviation and scale on a row), and redesign the citation (`Citeinfo`, shared with Identification's Citation card) once, in the Identification session, so both improve together.
- **Spacing rules for every redesigned page:** the values are in `pymdwizard/gui/styles/spacing.py` (4 px grid: label to field 4, label to help 2, help to field 6, between fields 16, grid rows 14 and columns 16, card padding 20/18/20, title to help 4, title to content 12, page margins and card gap 16). Call `spacing.tidy_card(card)` on each card of a redesigned page after it is built; it groups each label (or label row with "*"), its help line and its field, spaces the inside of `help_` field containers, keeps option rows touching and radio lists 8 px apart. Do not set spacing by hand in the `.ui` file. Keep `help_<element>` containers around fields, so the right-click help still works.
- **Decisions:** removal in a repeating list is a per-row "×" (no "Remove last"); the add action is a link under the rows. Pages that are not redesigned get only the new card frame.
- **Next:** Identification (mock only the card types that differ: Citation, Keywords, Time Period, Taxonomy; the text-box sections follow the Data Quality pattern), then Spatial, then Entity and Attribute, one page per session, each with a mockup first. Open: the Distributor card's "Fill in USGS ScienceBase details" link sits on its own line (could move next to its help line); scroll bars outside text boxes (pages, sidebar, tables) may have the same invisible white handle.
- **Gotchas:** take screenshots with `apply_theme` applied (`take_screenshots.py` predates the theme); import `MetadataRoot` before creating the `QApplication` (QtWebEngine); `MetadataRoot.from_xml(record_root)` does not fill the pages in a script, so load a section with its own `from_xml`. A short page needs its scroll area's vertical policy `Expanding`, or the page header takes the spare height.
- **More gotchas (Data Quality):** `light.qss` has a `.QFrame` rule that draws a border on every plain `QFrame`, so use a `QWidget` for a holder; the `.ui` files use CRLF line endings, so edit them with a script that keeps them, then run `regenerate_ui_files.py <names>` and `--check`; set a card's outer and inner layout margins to 0 in its `.ui` file, or its title and content do not line up with the other cards; `GrowingTextEdit` sets its own height (45 to 300 px), so the `.ui` min and max heights do nothing; the shell sometimes prints a `conda` error and skips the command, so run it again.
- **Not run:** the full suite (pipeline) and the 150% scaling check. Run locally for this work: `test_dataquality`, `test_repeating_element`, `test_card_columns`, `test_contactinfo_gui`, `test_metadataroot` (XML snapshots), `test_regenerate_ui_files`, `test_styles`, `test_wiz_widget`, `test_distinfo`, `test_idinfo`, `test_metainfo` (all pass).

## Notes that still apply from earlier sessions
- **Archive:** the earlier handoffs, the phase 0 to 5 results and the 2026-12-28 state log are in `status-archive.md` in this folder. Read it only when you need that history.
- **Measuring:** do not measure widths with `QT_QPA_PLATFORM=offscreen` (no fonts, text about three times too wide). Screenshots also need it unset. Run `Remove-Item Env:QT_QPA_PLATFORM` first.
- **Radio buttons:** moving them into new parents breaks their exclusivity unless they are in a `QButtonGroup` (`make_option_rows` adds one). The XML snapshot tests catch it.
- **Rejected designs:** option cards and the tucked-away "Other ways to share the data" link. Do not propose them again. Use quiet option rows and the segmented toggle.
- **CI:** the full suite runs in the GitLab pipeline, not locally. The runner runs only while `gitlab-runner.exe run` is open in `C:\Users\tnorkin\GitLab-Runner`. Approve each commit message, push and merge request.
- **Branches:** `feature/ui-cards-identification` is pushed (2026-12-30) and holds the 3 commits of `feature/ui-cards-jump-bar` under it; `feature/ui-cards-jump-bar` itself is not pushed.
- **Saving credits (user's choice, 2026-12-30):** mock up only what differs, approve a mockup before building, run only the changed area's tests locally, and give a stubborn bug one bounded try before offering a simpler design.

### Branches and commits

| Branch | Local commits | On GitLab |
|---|---|---|
| `feature/ui-modernization` (from `main-v2.2` at `a7c09c9`) | `767edc4` track Kiro specs; `e8fcea3` requirements and status; `64af73c` design, tasks, requirement corrections | pushed 2026-11-25, mirrored to GitHub |
| `feature/ui-preparation` (phase 0, from `64af73c`) | `e250b82` Ctrl+A shortcut fix; `207ca42` XML snapshot test; `feb12d6` phase 0 progress; `33e9417` GitHub Actions workflow; `a519f2f` status; the steering files; the GitLab pipeline commits; `c4cda8d` workflow removal; `e50fd60` spec update; `e9a0db1` pipeline result | pushed, and squash-merged into `feature/ui-modernization` as `632c5e6`. The branch is no longer needed. |
| `feature/ui-settings-migration` (phase 2, from `632c5e6`) | `564c5f7` Keep QSettings under a name that does not include the version (code, tests, `CHANGES.txt` and the spec updates in one commit) | pushed, pipeline passed, then fast-forwarded into `feature/ui-modernization` on 2026-12-14 (same commit, no merge request). The branch was deleted locally and on GitLab. |
| `feature/ui-styles-package` (phase 3, from `564c5f7`) | `e60607e` Fusion style and palette; `c2ac8d7` section styling; `0563f53` validation property; `e479cd2` remaining colors; `80d65b6` fix missing `+` in `repeating_element.py` | pushed 2026-12-15; merge request !88 merged 2026-12-28 (merge `ec1e41a`); the branch can be deleted |
| `feature/ui-pyuic-regeneration` (phase 4, from `ec1e41a`) | about 30 local commits: the regeneration script and its tests, `.ui` and `UI_` files made to match, four unused `.ui` files deleted, `TaxonomyForm` rename, font pins and font stylesheets removed, Ctrl+A shortcuts fixed, spec updates | local only, not pushed (one push planned for all of phase 4) |

Phase 0 was merged through a GitLab merge request (squash). Phase 2 was merged by pushing the branch, waiting for the pipeline, and running `git merge --ff-only` locally. The fast-forward keeps the commit hash, so `git branch -d` works afterwards, which a squash merge does not allow. Either route can be used for later phases; each starts from a branch off `feature/ui-modernization`.

The GitLab mirror does copy feature branches to GitHub (seen 2026-11-25 for `feature/ui-modernization`).

### Files that exist only on this machine
- The phase 1 prototype, its two zips (`ui-prototype.zip`, `ui-prototype-windows.zip`) and the baseline screenshots live in `C:\Users\tnorkin\MetadataWizard_2.2.0_development\` (folders `ui-prototype` and `screenshots-20261211`), outside the repo.
- The steering files in `.kiro/steering/` are tracked as of 2026-11-25. The absolute interpreter path was removed from `python-env.md` before committing; the relative path `../pymdwizard/python.exe` remains.

## Decisions

### Branches and release
- `feature/ui-modernization` is a long-lived integration branch. Each phase gets its own branch (for example `feature/ui-theme-loader`), branched from it, with a merge request back into it. Users get the whole redesign at once when it merges into `main-v2.2`.
- Development happens on GitLab (code.usgs.gov). GitLab mirrors to GitHub automatically.
- Users receive updates from GitHub through Help → Check for Updates (`check_for_updates` and `update_from_github` in `pymdwizard/gui/MainWindow.py`, around line 2190). The updater merges `origin/<locally checked-out branch>`. Installed copies follow `main-v2.2`, so nothing reaches users until it merges there.
- The release is **v2.3.0**, shipped on `main-v2.2`. The branch keeps its name, because it identifies the installer environment generation rather than the app version. Renaming it would mean switching branches inside users' installations.
  - Optional later: when a new installer is built for another reason, check out a version-neutral branch such as `stable`.

### Environment and installer
- **No new Python packages.** Users only get `git merge`, with no package install step, so a missing import would stop the Wizard from starting. Every phase must run on the current `environment.yml` (PyQt5 5.15.11, Python 3.13). This avoids building a new installer.
- **Icons are committed SVGs, not QtAwesome.** They're rendered with QtSvg, which the installer environment already has (`QtSvg.pyd`, `qsvg.dll`). They're recolored at load time from theme tokens. Candidate icon sets: Lucide (ISC), Tabler (MIT), Material Symbols (Apache 2.0). Commit the license file with the icons.
- Future installers must be built from a `main-v2.2` checkout. The installer copies the local `.git` folder (`installer_compile_v2.2.1_user_install.iss`, line 49), so users follow whatever branch was checked out at build time. `release/v2.2.2` doesn't exist on GitHub, and the update check fails for a branch missing from GitHub.

### CI
- **GitLab CI on a Windows project runner** (decided 2026-12-11). GitLab has no group or instance runners (checked 2026-11-20), so the user registered a project runner on the development machine. The job is `pytest-windows` in `.gitlab-ci.yml`. Pass or fail is read from pytest's JUnit report, not the exit code, because Qt WebEngine can crash while Python shuts down after a passing run (seen locally: exit code `-1073741819`).
- **The GitHub Actions workflow was dropped (2026-12-11).** It duplicated the GitLab pipeline, was never run, and GitHub is blocked from the USGS network, so its results could not be seen. Delete `.github/workflows/tests.yml` (task 0.4, requirement 12.6). Linux and macOS are not covered by any pipeline and are checked by hand.
- **pypi.org is not reachable from the runner machine** (2026-12-11; GitHub is blocked there too). The first pipeline run failed in the `pip:` step of `conda env create`. All `pip:` packages in `environment.yml` were moved to the conda section, so the environment is built from conda-forge alone. The macOS installer's `packaging/macos/environment-pinned.yml` (on the `macos-build` branch) still has a `pip:` section and a different set of pins, and was not changed.
- Running the runner costs effort, so the user chose to keep CI small: no Windows service, no dedicated account. The runner is started by hand when a pipeline is wanted.

### Layout
- **Sidebar** entries map one to one to the current section tabs. There is **no "classic layout"** setting.
- Optional sections appear in the sidebar. The Advanced → Optional Sections menu entries stay.
- **Each section stays one scrolling page of cards.** A **jump bar** at the top scrolls to a card and doesn't hide or move content. This was option (b).
- **No "Overview" page.** The mockup's pill row and Overview page were new navigation levels, and they're dropped.
- **Decided 2026-12-11 after comparing the concept image with the prototype:** carry over (1) nothing for the Validate button: a solid primary button and a tinted one were both tried and rejected, and all toolbar buttons are styled alike (requirement 9.5), (2) two columns of cards on wide windows, one column at 1300×700 (requirement 7.8), and (3) sidebar entries for the optional sections, which the spec already has (requirement 5.7). Left for phase 11: the completeness ring, chips, the Ctrl+K search box and the "Not started" sidebar state. Not carried over: Taxonomy and Cross reference toggles in the sidebar (they are part of Identification, not optional sections), card drop shadows (not possible in Qt stylesheets without slow effects) and toggle switches and a segmented control (need custom-painted widgets). The dark sidebar stays, and a light one is a token change.
- **Identification stays one page for now** (decided 2026-11-25), with cards and a jump bar. The split into two pages is deferred, and the draft grouping is kept under "Deferred" below.

### Spec files
- Only `.kiro/specs/` and `.kiro/steering/` are committed. `.kiro/settings/` (which may hold MCP credentials) and `.kiro/hooks/` stay ignored.

## Phase order

Each item is a separate merge request into `feature/ui-modernization`. Infrastructure comes before visual changes. Every merge request keeps the existing tests passing and adds tests for new behavior.

0. **Preparation**
   - Record a baseline: run the full test suite on the branch and note tests that already fail.
   - Add the GitLab pipeline (Requirement 12; the GitHub workflow was dropped).
   - Take baseline screenshots of each section with `widget.grab()`.
   - Diff a fresh pyuic5 regeneration of every `UI_*.py` against the committed files, to find hand edits. This step only reads files. The committed files were generated by pyuic 5.6.
1. **Prototype (throwaway, not merged).** A standalone script on `feature/ui-prototype` that builds the mockup with real widgets and dummy data. Use it to check rendering on Windows and macOS, settle colors and spacing, and show regular users.
2. **Settings migration (Requirement 3).** Move `QSettings` off `"USGS_" + __version__` before the version changes to 2.3.0. Otherwise every user's preferences reset on update.
3. **Styling infrastructure**
   - 3a: a `pymdwizard/gui/styles/` package (`tokens.py`, `light.qss`, `apply_theme`) and the Fusion style. Don't name it `theme`, because `pymdwizard/gui/theme.py` is already the keyword widget.
   - 3b: replace the `NORMAL_STYLE`/`FOCUS_STYLE` swap in `wiz_widget.py` with `:hover`/`:focus` rules, and apply the font through `QApplication.setFont()`.
   - 3c: validation highlighting through a `validation` dynamic property instead of `setStyleSheet` (`highlight_error`, `highlight_attr` and `highlight_tab` in `MainWindow.py`, plus `spdom.py`).
   - 3d: move the remaining hard-coded colors into tokens.
4. **`.ui` file cleanup**
   - 4a: a regeneration script, committed with regeneration only.
   - 4b: remove the Arial and MS Shell Dlg 2 font pins.
   - 4c: relax min/max sizes. Moved into the phase 6 section merge requests on 2026-12-14, one merge request per section instead of two.
5. **Sidebar navigation** (Requirement 5). Identification is one entry (Requirement 6).
6. **Cards, jump bar and size limits (the former 4c),** one section per merge request. Order: Identification, Metadata Reference, Distribution, Data Quality, Spatial, Entity and Attribute.
7. **Validation experience:** inline messages, Problems panel, status bar (Requirements 8 and 10).
8. **Toolbar** with SVG icons (Requirement 9).
9. **Release:** set `__version__` to 2.3.0, update `CHANGES.txt` and `docs/usage/`, then merge into `main-v2.2` (Requirement 14).
10. **Later:** completeness ring, chips, Ctrl+K, dark mode (Requirement 15).

Process for each merge request: branch from `feature/ui-modernization`, add tests, run the tests for the module you changed locally, push and wait for the pipeline's `pytest-windows` job to pass (the full suite runs there, not locally; decided 2026-12-14), take before and after screenshots (Windows, plus macOS for visual changes), update `CHANGES.txt`, and include screenshots in the merge request description.

## Deferred

**Identification split.** Decided 2026-11-25 to keep Identification as one page and revisit later. The draft grouping, if the split is taken up:
- "Description": Citation, Abstract, Purpose, Supplemental Information, Keywords, Status, Time Period of Content, Taxonomy.
- "Access and Contact": Point of Contact, Access Constraints, Use Constraints, Data Set Credit, Native Data Set Environment, Cross Reference.

The 14 widget groups are listed in `pymdwizard/gui/IDInfo.py`. The split only changes where widgets are displayed. The XML output must not change.

## Open questions

None. All decisions listed in `design.md` section 7 are settled.

Resolved (2026-11-25):
- Settings names: `QSettings("USGS", "pymdwizard")`.
- The settings migration checks versions 2.2.1, 2.2.0, 2.1.1, 2.1.0 and 2.0.8, taken from the release tags.
- Icon set: Lucide.
- `apply_opacity_effect` is removed from `highlight_error`. The look of the new highlighting is reviewed after it is built.
- Inline messages for fields with no room below them appear at the top of the card.
- Ctrl+A conflict: Save as becomes Ctrl+Shift+S and About loses its shortcut, fixed in an early merge request.

## Next steps

1. **Decided 2026-12-14:** go ahead with Fusion on all platforms without the Mac check, and change course later if the Mac look is poor. The Mac check (1.2) and the user review (1.4) are deferred, not dropped. The prototype stays outside the repo for them (run it with `--platform-scale` on a Mac).
2. **Phase 2 (settings migration) is done and merged** (2026-12-14, tasks 2.1 to 2.4, `CHANGES.txt` entry added, pipeline passed). Lesson from the work: a test that sets only `QSettings.setDefaultFormat()` still writes to the real registry, so use the `isolated_settings` fixture for any test that reads or writes settings.
3. **Phase 3a (the `styles/` package)** is built on `feature/ui-styles-package` (2026-12-14), with tests passing locally and before and after screenshots in `C:\Users\tnorkin\MetadataWizard_2.2.0_development\screenshots-20261214\` (`before_3a`, `after_3a`). The first pipeline run on it (880694) failed because of the way my `themed_app` test fixture applied the theme to a test application full of leftover widgets; see `tasks.md` 3a.7. The tests were changed to run in a fresh process and pass locally. 3b (remove the per-widget stylesheet swapping) is built on the same branch (2026-12-14), since the user chose to develop all of phase 3 on `feature/ui-styles-package` and merge it once; keep the commits separate and merge with a merge commit or a fast-forward, not a squash. 3c and 3d are done (see "Where things stand"). Still to do: the first Mac screenshots and the merge into `feature/ui-modernization`. Notes from the work: (a) a shell with `QT_QPA_PLATFORM=offscreen` left set gives screenshots with no text and a 2307 px wide window, so clear it before taking screenshots; (b) `take_screenshots.py` now uses throwaway settings and takes `MDWIZ_THEME=1` to apply the theme.

## Working notes for this machine

- Start each phase from the integration branch: `git switch feature/ui-modernization`, fetch and fast-forward from `origin`, then `git switch -c feature/ui-<topic>`.
- Interpreter: `..\pymdwizard\python.exe`. Run `conda deactivate` once per terminal first (see the `python-env` steering file).
- Tests: `$env:QT_QPA_PLATFORM = "offscreen"; ..\pymdwizard\python.exe -m pytest tests -q`. Judge the run by pytest's summary line; the exit code can be a WebEngine shutdown crash even when every test passed.
- Commit messages: Windows PowerShell's `Set-Content -Encoding utf8` writes a byte-order mark, which ends up at the start of the commit subject. Write message files without one, for example `[System.IO.File]::WriteAllText($path, $text, (New-Object System.Text.UTF8Encoding($false)))`, then `git commit -F $path`.
- On resuming, `git status` should show nothing modified once the spec edits are committed.
- Start the CI runner when a pipeline is wanted: `cd C:\Users\tnorkin\GitLab-Runner; .\gitlab-runner.exe run`. The terminal in this session has a conda environment active; the interpreter is still called by its path.
