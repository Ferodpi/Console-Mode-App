# 0015. Settings in the user's config folder, saved on Apply

2026-12-12 · Accepted · Recorded retroactively on 2026-12-14.

**Context:** An exe in Program Files can't write settings next to itself.

**Options:** Keep them beside the exe with an error popup, or move them to %APPDATA% / ~/.config.

**Decision:** Move them, migrate the old file once, show a popup if saving fails, and save only on Apply.

**Why:** Settings should work wherever the exe is placed. Saving on Apply captures every choice, even if "remember" was toggled first.

**Trade-offs:** Settings are harder to find by hand.

