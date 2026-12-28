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
