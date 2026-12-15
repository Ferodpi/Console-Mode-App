# 0013. Optional screen friendly names

2026-12-11 · Accepted · Recorded retroactively on 2026-12-14.

**Context:** A missing screen name or broken WMI could crash the app on Windows.

**Options:** Not compared; a fallback name was the clear fix.

**Decision:** Fall back to "Display N (WxH)" when no name is available.

**Why:** The app must not crash over a cosmetic detail.

