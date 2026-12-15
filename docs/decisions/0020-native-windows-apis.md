# 0020. Replace NirSoft with native Windows APIs

2026-12-13 · Accepted · Recorded retroactively on 2026-12-14.

**Context:** Windows needed NirSoft tools downloaded beside the exe.

**Options:** ChangeDisplaySettingsEx or CCD SetDisplayConfig for screens; pycaw for audio.

**Decision:** CCD for the primary screen and pycaw for audio; NirSoft removed.

**Why:** The app should be fully standalone. CCD was chosen after researching both screen APIs: it applies the whole display layout in one call, which Microsoft documents as reducing screen flashes, and it works on Windows 10.

**Trade-offs:** More platform code to maintain.

