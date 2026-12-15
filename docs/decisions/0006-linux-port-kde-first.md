# 0006. Port to Linux, KDE Wayland first

2026-08-27 to 2026-11-21 · Accepted · Recorded retroactively on 2026-12-14.

**Context:** My PC moved from Windows to openSUSE with KDE.

**Options:** Audio: pactl, wpctl, pacmd. Screen names: ddcutil, EDID from /sys, kscreen-doctor. (Alternatives reviewed December 2026.)

**Decision:** Split the code into a frontend and a per-platform backend; support KDE Wayland with kscreen-doctor, pactl and optional ddcutil.

**Why:** The app had to run on my own desktop. kscreen-doctor is KDE's native tool; pactl works across PipeWire, PulseAudio, KDE and GNOME; ddcutil gives real screen names and is optional.

**Trade-offs:** Only KDE Wayland works for now.

