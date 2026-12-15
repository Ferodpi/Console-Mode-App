# 0019. customtkinter 6.0.0 with a rounding patch

2026-12-13 · Accepted · Recorded retroactively on 2026-12-14.

**Context:** 5.2.2 forced its own icon onto every popup on Windows; 6.0.0 fixes it but breaks layout at 125%/150%.

**Options:** Stay on 5.2.2, use 6.0.0 as is, or 6.0.0 with a small patch.

**Decision:** 6.0.0 with a rounding patch, tested on its own branch first.

**Why:** Removes the forced icon and moves the project to a much newer version (6.0.0 is from June 2026, 5.2.2 from January 2024) for long-term compatibility.

**Trade-offs:** The patch uses a private API and must be rechecked before upgrading.

