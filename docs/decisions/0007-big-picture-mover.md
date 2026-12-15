# 0007. Move Big Picture to the chosen screen

2026-11-21 · Accepted · Recorded retroactively on 2026-12-14.

**Context:** On KDE, where Big Picture opened was unpredictable, so switching the primary screen alone wasn't reliable. On Windows it followed the primary screen.

**Options:** Rely on the primary screen switch, or move Big Picture after it opens.

**Decision:** Move it after Apply on KDE, listening for up to 3 minutes. Windows later got the same mover so both versions behave alike.

**Why:** Reliability for the user, and consistent behavior across platforms. The 3-minute window covers Steam updating before it opens.

**Trade-offs:** A short-lived background script after each Apply.

