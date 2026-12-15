# 0016. Hide disabled devices, Big Picture follows safely

2026-12-12 · Accepted · Recorded retroactively on 2026-12-14.

**Context:** Disabled devices still appeared, and Big Picture opened even when the screen switch failed.

**Options:** Show or hide disabled devices; move Big Picture only if the app opened it, or always.

**Decision:** Hide disabled screens and audio; don't open Big Picture if the switch fails; move it with the screen and back on Revert, never closing one the user opened.

**Why:** Unusable devices are noise, and Big Picture should always end up on the active screen.

