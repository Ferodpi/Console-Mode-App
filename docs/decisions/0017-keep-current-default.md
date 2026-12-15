# 0017. Selectors default to "Keep current"

2026-12-12 · Accepted · Recorded retroactively on 2026-12-14.

**Context:** Apply could switch a device the user didn't mean to change.

**Options:** Default to the first device, or to an unchanged option.

**Decision:** Both selectors start on "Keep current", in grey italics.

**Why:** Prevents accidental changes, such as switching audio while only testing screens.

