# 0012. Revert to the setup before the first Apply, memory only

2026-12-11 · Accepted · Recorded retroactively on 2026-12-14.

**Context:** Revert depended on checkboxes, not on what Apply actually changed.

**Options:** One step back or back to the start; saved to a file or kept in memory.

**Decision:** Save the real setup before the first Apply, restore it on Revert, forget it when the app closes.

**Why:** Revert means "back to my regular setup". After a restart the user can simply pick and Apply.

**Trade-offs:** Revert can't undo an Apply from an earlier session.

