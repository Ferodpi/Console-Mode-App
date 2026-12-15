# 0004. NirSoft tools on Windows, as a stopgap

2026-06-03, changed 2026-06-08 · Superseded by 0020 · Recorded retroactively on 2026-12-14.

**Context:** The first Windows version needed to switch the primary screen and default speaker.

**Options:** NirCmd, then MultiMonitorTool + SoundVolumeView.

**Decision:** Use NirSoft command-line tools next to the exe; replace NirCmd with MultiMonitorTool.

**Why:** Simplest working option for a personal tool, always meant to be temporary. NirCmd rearranged screens instead of changing the primary one on Windows 11; MultiMonitorTool worked on 10 and 11.

**Trade-offs:** Users had to download extra tools.

