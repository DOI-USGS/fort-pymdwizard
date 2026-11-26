# Status: Metadata Wizard UI modernization

Read this file first when resuming. It records decisions made while planning, the phase order, open questions and the next step. The requirements are in `requirements.md` in this folder.

Last updated: 2026-11-25.

## Where things stand (end of 2026-11-25)

- **Spec:** `requirements.md`, `design.md` and `tasks.md` approved. All design decisions are settled (see "Open questions" below).
- **Phase 0:** tasks 0.1, 0.2, 0.3 and 0.7 done and committed. 0.4 (CI workflow) is written and committed but has never run. 0.5 and 0.6 not started. See `tasks.md`.
- **Blocked on:** a GitLab runner (see "CI" below). The phase 0 branch is pushed but not merged; no merge request yet.
- **Baseline (2026-11-25):** full test suite before phase 0 changes: 224 passed, 11 skipped, 0 failed (3m38s). The full suite has **not** been run since the phase 0 commits (skipped by choice); only the new tests were run, and they pass. pyuic regeneration check: 36 of 69 `UI_*.py` files identical after normalization, 33 differ. Details are in `design.md` section 3.7.
- **`to_xml()` timing (2026-11-25):** about 2 ms (GenericFGDCTemplate), 9 to 15 ms (Onshore Wind Turbines) and 9 to 11 ms (Polar Bears), five runs each. Fast enough for the debounced unsaved-changes check in `design.md` 3.5, so the focus-change fallback isn't needed.
- **Mockup:** a concept image of the target layout (sidebar, toolbar, cards, jump bar, inline error, Problems panel, status bar, with a numbered legend) was made 2026-11-25 for sharing with colleagues. It isn't in the repo; the user keeps a copy.

### Branches and commits

| Branch | Local commits | On GitLab |
|---|---|---|
| `feature/ui-modernization` (from `main-v2.2` at `a7c09c9`) | `767edc4` track Kiro specs; `e8fcea3` requirements and status; `64af73c` design, tasks, requirement corrections | pushed 2026-11-25, mirrored to GitHub |
| `feature/ui-preparation` (phase 0, from `64af73c`) | `e250b82` Ctrl+A shortcut fix; `207ca42` XML snapshot test; `feb12d6` phase 0 progress; `33e9417` GitHub Actions workflow; `a519f2f` status; then the steering files and this update | pushed 2026-11-25. No merge request yet. |

Planned merge request: `feature/ui-preparation` → `feature/ui-modernization`, title "UI modernization phase 0: CI workflow, XML snapshot test, shortcut fix". The description drafted on 2026-11-25 lists the phase 0 commits and says the full suite wasn't run locally. Open it once the GitLab runner question is settled.

The GitLab mirror does copy feature branches to GitHub (seen 2026-11-25 for `feature/ui-modernization`). So the GitHub workflow runs on `feature/ui-preparation` once mirrored. Check its first result on the GitHub Actions page; the Linux setup may need adjusting.

### Files that exist only on this machine
- `.kiro/specs/gnis-place-keywords/` is untracked. It's a separate piece of work, not part of this spec.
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
- GitHub Actions on the mirror. GitLab has no group or instance runners (checked 2026-11-20).
- Run pytest on Windows and Linux hosted runners, building the environment from `environment.yml`, with `QT_QPA_PLATFORM=offscreen`. Cache the environment keyed on `environment.yml`.
- Keep it separate from the existing `build-macos-installer.yml` workflow, which already runs successfully on GitHub. That workflow exists only on the `macos-build` branch.
- **Gap found 2026-11-25:** merges happen in GitLab, but the tests run on GitHub, so GitLab can't show or require the result. The mirror does include feature branches (seen 2026-11-25), so the tests can run on a branch before it is merged, but someone has to check the result by hand.
- **Decision 2026-11-25:** the user will set up a **GitLab project runner**, so GitLab CI can run the tests and gate merges itself. Not done yet. When it exists, add a `.gitlab-ci.yml` (task 0.8 in `tasks.md`) and decide whether to keep the GitHub workflow as a second, Linux check.
- Other options considered: a manual gate (check the GitHub run before merging), or the GitHub workflow posting its result to the GitLab commit through the API (needs a GitLab token stored as a GitHub secret in the DOI-USGS organization).
- The workflow decides pass or fail from pytest's JUnit report, not from the exit code. Qt WebEngine can crash while Python shuts down after a passing run (seen locally: exit code `-1073741819`).

### Layout
- **Sidebar** entries map one to one to the current section tabs. There is **no "classic layout"** setting.
- Optional sections appear in the sidebar. The Advanced → Optional Sections menu entries stay.
- **Each section stays one scrolling page of cards.** A **jump bar** at the top scrolls to a card and doesn't hide or move content. This was option (b).
- **No "Overview" page.** The mockup's pill row and Overview page were new navigation levels, and they're dropped.
- **Identification stays one page for now** (decided 2026-11-25), with cards and a jump bar. The split into two pages is deferred, and the draft grouping is kept under "Deferred" below.

### Spec files
- Only `.kiro/specs/` and `.kiro/steering/` are committed. `.kiro/settings/` (which may hold MCP credentials) and `.kiro/hooks/` stay ignored.

## Phase order

Each item is a separate merge request into `feature/ui-modernization`. Infrastructure comes before visual changes. Every merge request keeps the existing tests passing and adds tests for new behavior.

0. **Preparation**
   - Record a baseline: run the full test suite on the branch and note tests that already fail.
   - Add the GitHub Actions workflow (Requirement 12).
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
   - 4c: relax min/max sizes, one section per merge request.
5. **Sidebar navigation** (Requirement 5). Identification is one entry (Requirement 6).
6. **Cards and jump bar,** one section per merge request. Order: Identification, Metadata Reference, Distribution, Data Quality, Spatial, Entity and Attribute.
7. **Validation experience:** inline messages, Problems panel, status bar (Requirements 8 and 10).
8. **Toolbar** with SVG icons (Requirement 9).
9. **Release:** set `__version__` to 2.3.0, update `CHANGES.txt` and `docs/usage/`, then merge into `main-v2.2` (Requirement 14).
10. **Later:** completeness ring, chips, Ctrl+K, dark mode (Requirement 15).

Process for each merge request: branch from `feature/ui-modernization`, add tests, run the full suite, take before and after screenshots (Windows, plus macOS for visual changes), update `CHANGES.txt`, and include screenshots in the merge request description.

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

1. Look at the first GitHub Actions run on `feature/ui-preparation`, and fix the workflow's Linux setup if needed.
2. Set up the GitLab project runner, then add `.gitlab-ci.yml` (task 0.8).
3. Run the full suite on `feature/ui-preparation`, locally or in CI, then open the phase 0 merge request.
4. Finish phase 0: 0.5 (compare `environment.yml` with the installer environment) and 0.6 (baseline screenshots, stored outside the repo). Then phase 1, the prototype.

## Working notes for this machine

- Check out the phase 0 branch: `git switch feature/ui-preparation`.
- Interpreter: `..\pymdwizard\python.exe`. Run `conda deactivate` once per terminal first (see the `python-env` steering file).
- Tests: `$env:QT_QPA_PLATFORM = "offscreen"; ..\pymdwizard\python.exe -m pytest tests -q`. Judge the run by pytest's summary line; the exit code can be a WebEngine shutdown crash even when every test passed.
- Commit messages: Windows PowerShell's `Set-Content -Encoding utf8` writes a byte-order mark, which ends up at the start of the commit subject. Write message files without one, for example `[System.IO.File]::WriteAllText($path, $text, (New-Object System.Text.UTF8Encoding($false)))`, then `git commit -F $path`.
- On resuming, `git status` should show nothing modified, and only `.kiro/specs/gnis-place-keywords/` as untracked.
