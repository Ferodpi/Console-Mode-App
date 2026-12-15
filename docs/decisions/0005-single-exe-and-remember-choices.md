# 0005. Single exe and opt-in "remember choices"

2026-06-04 (1.0.0) · Partly superseded by 0015 and 0023 · Recorded retroactively on 2026-12-14.

**Context:** First release, meant for personal use and a few friends.

**Options:** Not compared at the time; it began as a personal tool.

**Decision:** One PyInstaller exe with settings.json beside it, and an optional switch to remember devices.

**Why:** It was the simplest setup that worked. Remembering saves repeated picks for fixed setups; it stays optional so users can choose.

**Trade-offs:** Settings beside the exe fail in protected folders (fixed in 0015).

