# 0011. Specific error popups and a startup tool check

2026-12-11 · Accepted · Recorded retroactively on 2026-12-14.

**Context:** Failures were invisible to users.

**Options:** One generic popup, or specific messages plus a dependency check.

**Decision:** Themed popups that name the cause, and a startup check for missing tools.

**Why:** A generic message would mislead; users should see what the actual problem is.

