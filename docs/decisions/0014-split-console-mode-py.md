# 0014. Split console_mode.py into modules

2026-12-12 · Accepted · Recorded retroactively on 2026-12-14.

**Context:** The main file had passed 500 lines.

**Options:** Keep one file, or split by responsibility.

**Decision:** Split into an entry file, settings, actions, paths and a ui/ package, with no visible change.

**Why:** Keep each module focused on one job, so the code is easier to read and change.

