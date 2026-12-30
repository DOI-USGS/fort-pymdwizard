# Status: Metadata Wizard UI modernization

Read this file first when resuming. It records decisions made while planning, the phase order, open questions and the next step. The requirements are in `requirements.md` in this folder.

Last updated: 2026-12-30.

## Handoff for the next session (latest, 2026-12-30)
- **Done (all local, on `feature/ui-cards-identification`, nothing pushed):** Distribution URL list as a link-style list with a per-row "×" (`RepeatingElement(link_style=True)`, `9055291`); growing text boxes sized from the document, with a visible scroll bar handle in text boxes (`4af1af4`); the chosen option row title stays bold after a record loads (`chosen` property, `bf6e254`); one spacing for cards, fields and the contact form (`1dac710`); the Metadata Reference redesign from the approved mockup (`8ae6b8e`, mockup in `ui-prototype\metadata_reference_mockup.py`).
- **Spacing rules for every redesigned page:** the values are in `pymdwizard/gui/styles/spacing.py` (4 px grid: label to field 4, label to help 2, help to field 6, between fields 16, grid rows 14 and columns 16, card padding 20/18/20, title to help 4, title to content 12, page margins and card gap 16). Call `spacing.tidy_card(card)` on each card of a redesigned page after it is built; it groups each label (or label row with "*"), its help line and its field, spaces the inside of `help_` field containers, keeps option rows touching and radio lists 8 px apart. Do not set spacing by hand in the `.ui` file. Keep `help_<element>` containers around fields, so the right-click help still works.
- **Decisions:** removal in a repeating list is a per-row "×" (no "Remove last"); the add action is a link under the rows. Pages that are not redesigned get only the new card frame.
- **Next:** Identification, then Data Quality, Spatial, Entity and Attribute, one page per session, each with a mockup first. Open: the Distributor card's "Fill in USGS ScienceBase details" link sits on its own line (could move next to its help line); scroll bars outside text boxes (pages, sidebar, tables) may have the same invisible white handle.
- **Gotchas:** take screenshots with `apply_theme` applied (`take_screenshots.py` predates the theme); import `MetadataRoot` before creating the `QApplication` (QtWebEngine); `MetadataRoot.from_xml(record_root)` does not fill the pages in a script, so load a section with its own `from_xml`. A short page needs its scroll area's vertical policy `Expanding`, or the page header takes the spare height.
- **Not run:** the full suite (pipeline) and the 150% scaling check.

## Handoff for the earlier session (end of 2026-12-29)
- **Done since the note below (all local, on `feature/ui-cards-identification`):** page headers on five pages (title, muted intro, teal "* Required"; `899633c`), the same header layout on every page (`page_header.tidy_page`, `1f48810`), Organization / Person as a segmented toggle in the shared contact form (`1ad378f`), wider drop-down button with a Lucide chevron drawn to PNG by `styles.colored_icon` because the SVG image plugin does not always load (`cc4d83f`; this fixes the "known flaw" below), and quiet clickable option rows for "How can others get the data?" (`option_rows.make_option_rows`, `ced6a06`).
- **Decisions:** option cards (mockup 2) and the tucked-away "Other ways to share the data" link (mockup 3) are rejected; do not propose them again. Use quiet option rows (no box, thin line between rows, hover tint, bold chosen title, whole row clickable) for choices with a description, and the segmented toggle (`segment` property, first / last) for every Yes / No pair, in each page's redesign. Short commit messages are preferred.
- **Next:** redesign the remaining pages one per session to keep sessions short: Metadata Reference, Identification, Data Quality, Spatial, then Entity and Attribute. Each page: labels above fields, Yes / No toggles, option rows where choices have descriptions, then the audit script, the page's tests and the XML snapshots. `RepeatingElement` still has its old row (an empty label slot beside the field, description beside the buttons); fix it with the first page that needs it. The per-row "×" in place of "Remove last" is still undecided.
- **Gotcha:** moving radio buttons into new parents breaks their exclusivity unless they are in a `QButtonGroup` (`make_option_rows` adds one). The XML snapshot tests catch it.
- **Not run:** the full suite (pipeline), the 150% scaling check. Nothing is pushed: `feature/ui-cards-jump-bar` has 3 commits and `feature/ui-cards-identification` 17 more.

## Handoff for the earlier session (2026-12-30 note)
- **Direction changed 2026-12-29 (user's decision):** the pages get a full redesign, not only cards that fit the window. The pattern: a bold label above each field, one muted help-text style, a teal asterisk after the label of a required field, fields and drop-downs about 30 px high, questions as bold radio choices with their own fields indented below them, actions in a card as link buttons. Mockup approved first: `ui-prototype\distribution_mockup.py` (images in `ui-prototype\mockups\`, outside the repo). Wording changes in the mockup's tone are approved. Keep the familiar card order where users know it.
- **Done (commit `17d8883`, local):** Distribution and the shared contact form (`ContactInfo`, on four pages), and the app-wide field, drop-down and card styles in `light.qss`. Distribution order: "Will this dataset be shared?" across the top; Distributor on the left; "How can others get the data?" and "Liability and fees" on the right.
- **Next:** the same redesign on every other page, one page per commit: Metadata Reference first (it already has the new contact form), then Identification, Data Quality, Spatial, Entity and Attribute. `RepeatingElement` needs it too: its rows keep an empty label slot beside the field (the URL field on Distribution is indented about 24 px too far), and its description sits beside the buttons.
- **Known flaws:** the drop-down arrow is narrow, with a dark mark by it, because a drop-down styled with a border is drawn from the stylesheet. Fix with a chevron icon for `QComboBox::drop-down` and `::down-arrow` (Lucide `chevron-down`, in the prototype's `icons` folder; task 8.1).
- **Not run:** the full suite (pipeline). The 150% scaling check. Nothing is pushed: `feature/ui-cards-jump-bar` has 3 commits and `feature/ui-cards-identification` 11 more.
- **Shell:** `conda deactivate` is no longer needed before running Python.

## Handoff for the earlier session (2026-12-29)
- **Update, later on 2026-12-29:** `feature/ui-cards-identification` (local, from `feature/ui-cards-jump-bar`, nothing pushed) has 6.3 for Identification in three commits: the two-column threshold and the jump bar height (changes to 6.1 and 6.2), the wrapping button row in `RepeatingElement` (used by every repeating section, so look at the other pages), and the page as cards. Tests for the changed modules pass locally; the full suite was not run locally (pipeline). Later the same day Metadata Reference, Data Quality, Spatial and Distribution were converted the same way (design.md 3.4, `Card page recipe`; the audit script `audit_page.py` is next to `take_screenshots.py`, outside the repo). Every section page now fits the 949 px a 1300 px window gives it: Identification 878, Data Quality 877, Spatial 911, Distribution 881, Metadata Reference 676. Still to do for phase 6: Entity and Attribute (theme only), the check at 150% scaling, before and after screenshots, a look at the other pages that use `RepeatingElement`, and the merge request. Two columns need a card minimum of about 450 px; Citation, Keywords, Point of Contact (the shared contact form row is 562 px), Source Inputs, Process Step and the Distribution access card are wider, so they stay in one column on most windows.
- **Measuring:** do not measure widths with `QT_QPA_PLATFORM=offscreen`; there are no fonts and text comes out about three times too wide. Screenshots also need it unset. A shell that ran a command with it set keeps it for later commands, so run `Remove-Item Env:QT_QPA_PLATFORM` first.

- **Merged:** phase 4 (!89, `d24d1e5`) and phase 5 (!90, merge `774767e` on `feature/ui-modernization`; the `feature/ui-sidebar` source branch was deleted on GitLab).
- **Local branches:** `feature/ui-sidebar` at `0300112` is merged; delete it only after the user confirms the merge is complete. `feature/ui-cards-jump-bar` is rebased onto `774767e` with three unpushed commits: `b803254` (6.1, card container and card look), `127bf29` (6.2, jump bar), `8db40e3` (test fixes). A stash on that branch holds an old `exec_` fix that is already in `774767e`; drop it once the merge is confirmed.
- **Not yet re-run after the rebase:** `tests/test_card_columns.py`, `tests/test_jump_bar.py`, `tests/test_metadataroot.py`.
- **Next:** 6.3, Identification first, on a branch from `feature/ui-cards-jump-bar` until 6.1 and 6.2 are merged. Sideways scroll to fix in the 6.3 merge requests at 1300x700: Identification 274 px (`fgdc_citeinfo` has a 1000 px minimum width in `citeinfo.ui`), Distribution 353 px, Data Quality 82 px.
- **Reminders:** approve each commit message before committing; approve each push and merge request; the runner must be running for a pipeline; the full suite runs in the pipeline, not locally.

## Where things stand (2026-12-28)

- **Where things stand (2026-12-28, end of day).** Phase 5 is complete in merge request !90 (`feature/ui-sidebar`, three commits pushed). Its first pipeline (887486) was canceled after it hung at `test_right_click_on_the_sidebar_does_not_open_the_whole_record_menu`: that test let a real `QMenu.exec_` run in CI, which blocks in a headless run. The fix (patch `QMenu.exec_` in that test) is **uncommitted, on `feature/ui-cards-jump-bar`**, and belongs on `feature/ui-sidebar` before !90 can pass. Phase 6 is on `feature/ui-cards-jump-bar`, two commits on top of !90: 6.1 (`CardColumns`, the card look) and 6.2 (`JumpBar`). Uncommitted there: the fix above, a property-based test for the Spatial instruction wrap (`test_mainwindow.py`), and a wrap test that sizes its buttons from their own widths (`test_jump_bar.py`). Those last two were checked only in part before the day ended; the last run was interrupted. Sideways scroll at 1300x700 that still needs fixing in 6.3: Identification 274 px, Distribution 353 px, Data Quality 82 px.
  Next: (1) commit the `exec_` fix to `feature/ui-sidebar` and push to !90; (2) finish checking the three uncommitted test changes on phase 6 and commit them with phase 6 work; (3) 6.3, Identification first, on a branch from `feature/ui-cards-jump-bar` once !90 is merged.

- **Phase 4 (`.ui` cleanup) is merged** into `feature/ui-modernization` (merge `d24d1e5`, merge request !89, pipeline 887425: 328 tests, 317 passed, 11 skipped, 0 failed). Tasks 4a.1 to 4a.5 and 4b.1 to 4b.3 are done; 4c was merged into phase 6. All 69 `UI_*.py` files match their `.ui` files, checked by `regenerate_ui_files.py --check` and by a test. The four unused `.ui` files are deleted, `Taxonomy.ui` is now `TaxonomyForm.ui` (no more case-only duplicate), no `.ui` file pins a font family, italic and bold labels use a `class` property, and the Ctrl+A shortcuts are fixed in `MainWindow.ui`. Details are in `tasks.md`.


- **Phase 3 (styling infrastructure) is merged** into `feature/ui-modernization` (merge `ec1e41a`, merge request !88, pipeline 887332: 302 tests, 291 passed, 11 skipped, 0 failed). Its commits, from `feature/ui-styles-package`: 3a to 3d are committed (`e60607e`, `c2ac8d7`, `0563f53`, `e479cd2`). The pipeline for `e479cd2` failed on 2026-12-15 (job 2437317): 36 tests raised `TypeError: 'str' object is not callable`. The cause was a missing `+` in `DefaultWidget` in `repeating_element.py`, introduced in 3d. It is fixed in `80d65b6`, which is pushed. The pipeline for `80d65b6` passed twice: the branch push (pipeline 887325) and the merge request (pipeline 887332, merge request !88, job 2462527). The merge request run: 302 tests, 291 passed, 11 skipped, 0 failed, 0 errors; tests took 197 s, the job 230 s. That is 63 more passing tests than the phase 0 baseline (228). The four modules that failed (`test_citeinfo`, `test_metadataroot`, `test_mainwindow`, `test_spatialtab`) pass locally: 59 passed.
- **Still open from phase 3:** the first Mac screenshots (3a.8) and the Mac rendering check (1.2). They are not needed for the phase 4 merge request.

- **Spec:** `requirements.md`, `design.md` and `tasks.md` approved, and updated 2026-12-11 with the decisions from the phase 1 prototype (two columns on wide windows, jump bar visibility, plain toolbar buttons, page title, sidebar header, Problems panel closed until Validate, GitLab-only CI).
- **Phase 0:** tasks 0.1 to 0.7 done. 0.8 (GitLab pipeline) is done: job 2430919 (pipeline 879199, commit `99f9ff7`) on `feature/ui-preparation` succeeded on 2026-12-11: 239 tests, 228 passed, 11 skipped, 0 failures, 0 errors. That is 4 more passing tests than the 2026-11-25 baseline (224 passed, 11 skipped), from the phase 0 tests. The tests took 4 min 46 s; the whole job took 15 min 11 s because it built the environment (later runs reuse it). **Phase 0 is merged** into `feature/ui-modernization` as a squash merge on GitLab: merge commit `632c5e6`, squashed commit `5696dce` ("UI modernization phase 0: GitLab CI pipeline, XML snapshot test, shortcut fix"). The squash includes the later commits `c4cda8d` (workflow removal), `e50fd60` (spec update) and `e9a0db1`; the file contents of `feature/ui-modernization` and `feature/ui-preparation` are identical (checked 2026-12-14 with `git diff`). Because it was a squash merge, the original `feature/ui-preparation` commits are not in the history of `feature/ui-modernization`, so `git merge-base --is-ancestor` reports "not merged". Compare contents with `git diff` instead.
- **CI runner:** a project runner (shell executor, Windows, PowerShell 7 `pwsh`) is registered on the development machine. It runs only while `gitlab-runner.exe run` is running in a PowerShell window in `C:\Users\tnorkin\GitLab-Runner`; otherwise pipelines wait as "pending". The CI/CD variable `CONDA_ROOT` points to the Miniforge folder.
- **Baseline (2026-11-25):** full test suite before phase 0 changes: 224 passed, 11 skipped, 0 failed (3m38s). The full suite has been run only by the GitLab pipeline since then: phase 0 (239 tests, 228 passed, 11 skipped) and phase 2 (commit `564c5f7`, passed; the counts were not recorded). It has not been run locally since the phase 0 commits (skipped by choice). pyuic regeneration check: 36 of 69 `UI_*.py` files identical after normalization, 33 differ. Details are in `design.md` section 3.7.
- **`to_xml()` timing (2026-11-25):** about 2 ms (GenericFGDCTemplate), 9 to 15 ms (Onshore Wind Turbines) and 9 to 11 ms (Polar Bears), five runs each. Fast enough for the debounced unsaved-changes check in `design.md` 3.5, so the focus-change fallback isn't needed.
- **Environment comparison (2026-12-11, task 0.5):** compared `environment.yml` with the environment at `..\pymdwizard` (the interpreter used for development; I did not check it against the environment inside a built installer). Every pinned package matches (Python 3.13.11, PyQt 5.15.11, PyQtWebEngine 5.15.11, GDAL 3.10.3, numpy 2.4.0, pandas 2.3.3, OpenBLAS build of `libblas`) except `habanero`: the file pins 2.4.0, the local environment has 2.3.0. Version 2.4.0 exists on conda-forge, so CI will install it. `pip` packages (`GitPython`, `python-docx`, `laspy`, `pip-system-certs`) are installed through conda-forge locally rather than through pip; that makes no difference to the tests. `matplotlib` is in `environment.yml`, and no code imports it. Impact: a CI-only failure in `doi_utils.py` (the only `habanero` user) is possible, because CI runs a newer `habanero` than the local tests do.
- **Baseline screenshots (2026-12-11, task 0.6):** taken on Windows from the `feature/ui-preparation` code with the Polar Bears record loaded. They are in `C:\Users\tnorkin\MetadataWizard_2.2.0_development\screenshots-20261211\before_USGS_ASC_PolarBears_FGDC\`, outside the repo: per section, the main window at 1300×700 (`<n>_<section>.png`) and the whole scrolling page (`<n>_<section>_full.png`). The script `take_screenshots.py` in the parent folder produces them, so the "after" images for each merge request can be taken the same way: run it from the repo root with `..\pymdwizard\python.exe <folder>\take_screenshots.py [record.xml] [out_dir]`. Limits: one record only (Polar Bears, so its Taxonomy and Entity and Attribute content show), 100% scaling and the user's own Settings (font) were used, and `4_entity_attribute_full.png` is 14707 px wide because the attribute columns scroll sideways, so use `4_entity_attribute.png` instead. No macOS or 150% scaling images yet (phase 1 needs those).
- **Phase 1 prototype (2026-12-11, tasks 1.1 and 1.3):** `C:\Users\tnorkin\MetadataWizard_2.2.0_development\ui-prototype\ui_prototype.py`, outside the repo. It uses PyQt5 only (QtCore, QtGui, QtWidgets, QtSvg), the Lucide icons in `icons\` (ISC, license included), and no `QSettings`. Run `..\pymdwizard\python.exe ..\ui-prototype\ui_prototype.py`; options: `--scale 1.5`, `--screenshots DIR`, `--contrast`, `--font-pt`, `--panel` (start with the Problems panel open; it is closed until Validate otherwise), `--size WxH`, `--platform-scale` (added 2026-12-14: on macOS, scales every point size by 96/72 as `platform_font_pt()` in `wiz_widget.py` does; without it the text is about 25% smaller on a Mac than on Windows, so use it for the Mac check in task 1.2). To try it on a Mac, copy the whole `ui-prototype` folder and run it with the installed Wizard's Python. Screenshots at 100% and 150% are in `shots_100` and `shots_150`. The new look is a dark slate sidebar, a light page, white cards and a teal accent (`#0A6C80`), with a blue focus ring. The 32 text and control-edge contrast pairs in the script all pass (4.5:1 text, 3:1 control edges), and the token values are the dict `T` at the top of the script.
  - **Findings so far:** (1) the jump bar needs to wrap onto more rows, or the window gets wider than 1300 px; the prototype uses a flow layout. (2) At 1300×700 the Problems panel, toolbar, page title and a two-row jump bar leave about 330 px for content, so the panel should open on validation and not by default, and the page title and jump bar should stay compact. (3) The sidebar needs about 280 px for "Entity and Attribute" in bold with a badge. (4) West-side tabs (Entity and Attribute) clip their labels when vertical space is short. (5) Combo box arrows with a styled border need an image file (`QComboBox::down-arrow`), so the real work needs a committed arrow icon or a generated one. (6) The card is a plain `QGroupBox` with a stylesheet, as the design says, and works.
  - **Still to do (deferred 2026-12-14):** run it on a Mac under Fusion (task 1.2) and show it to a few regular users (1.4). Fusion for macOS is a provisional go (1.5), and the prototype is kept for the later Mac check.
- **Mockup:** a concept image of the target layout (sidebar, toolbar, cards, jump bar, inline error, Problems panel, status bar, with a numbered legend) was made 2026-11-25 for sharing with colleagues. It isn't in the repo; the user keeps a copy.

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
