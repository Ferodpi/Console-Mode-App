# 0023. Installer and portable zip instead of a single exe

2026-12-13 · Accepted · Recorded retroactively on 2026-12-14.

**Context:** The single-file exe jumped onto a 200%-scaled screen; a folder build did not.

**Options:** Fix it in code, ship a zipped folder, or a folder plus an installer.

**Decision:** Folder build packaged as an Inno Setup installer and a portable zip.

**Why:** The cleanest option for users: a normal installer, plus a portable download.

**Trade-offs:** Two packages to build per release.

