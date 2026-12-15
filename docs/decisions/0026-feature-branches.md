# 0026. Risky work on its own branch

2026-12-13 to 2026-12-14 · Accepted · Recorded retroactively on 2026-12-14.

**Context:** Some changes could break the app while other work was still untested.

**Options:** Everything on development, or a branch per change.

**Decision:** Test branches per risky change, merged after my tests pass.

**Why:** Keeps development stable and stops untested work from piling up.

