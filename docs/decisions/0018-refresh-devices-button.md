# 0018. A "Refresh devices" button

2026-12-12 to 2026-12-13 · Accepted · Recorded retroactively on 2026-12-14.

**Context:** Device lists were only read at startup.

**Options:** Silent reset or popup for a missing pick; name or ID matching; icon only or labeled.

**Decision:** A labeled button that rescans, matches by ID, silently resets missing picks and briefly shows what changed.

**Why:** Avoids restarting the app; clear feedback without unnecessary popups.

