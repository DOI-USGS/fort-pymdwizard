---
inclusion: always
---

# Workflow Hygiene

## Working tree hygiene

- Do not leave scratch, temporary, or verification-helper files in the repo
  (e.g. `_import_check_tmp.py`, ad-hoc `*.log` files, one-off `.bat` runners,
  throwaway scripts). Remove them as soon as they have served their purpose.
- Before declaring a task complete, run `git status` and confirm the working
  tree contains only the intended changes. Investigate and clean up any
  unexpected untracked files.
- When implementation is delegated to subagents, do not rely solely on their
  reports that temp files were removed; verify with `git status` yourself.

## Matching project conventions

- Before creating new files, check how existing files of the same kind are
  named, placed, and structured, and follow that convention rather than
  introducing a new scheme.

## Case-only duplicate: `UI_Taxonomy.py` / `UI_taxonomy.py`

- Git tracks both `pymdwizard/gui/ui_files/UI_Taxonomy.py` and
  `pymdwizard/gui/ui_files/UI_taxonomy.py`. They differ only by case, so on
  Windows (and default macOS) they are one file on disk. The code imports
  `UI_taxonomy`.
- Keep both entries. Do NOT `git rm` either name: the in-app updater runs
  `git merge`, and on a case-insensitive disk deleting one name deletes the
  shared file, so `UI_taxonomy` would be missing after the update and the
  app would fail to import it. (Tested in a scratch repo.)
- When a commit changes this file, keep both index entries identical.
  `git add` updates only one of them, so after staging run:

  ```powershell
  $blob = git ls-files -s -- pymdwizard/gui/ui_files/UI_taxonomy.py | ForEach-Object { ($_ -split '\s+')[1] }
  git update-index --cacheinfo "100644,$blob,pymdwizard/gui/ui_files/UI_Taxonomy.py"
  git ls-files -s -- pymdwizard/gui/ui_files/UI_Taxonomy.py pymdwizard/gui/ui_files/UI_taxonomy.py
  ```

  The last command must show the same blob hash for both names, and
  `git status` must not list `UI_Taxonomy.py` as modified afterwards.
- If the duplicate is ever removed, rename the module to a genuinely new
  name (drop both entries, add the new file, update the import in
  `Taxonomy.py`) instead of deleting one of the two names.
