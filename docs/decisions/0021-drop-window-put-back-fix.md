# 0021. Don't move other windows back

2026-12-13 · Accepted · Recorded retroactively on 2026-12-14.

**Context:** After the primary screen changes, Windows itself sometimes moves open windows to the new primary screen when they are minimized and then restored or maximized.

**Options:** Add a fix that puts windows back, or leave it to the OS.

**Decision:** After considering a put-back fix for a while, I chose not to add it.

**Why:** Window placement is the operating system's own behavior, not the app's, and patching it would be too invasive.

**Trade-offs:** Open windows may still occasionally jump to the new primary screen.
