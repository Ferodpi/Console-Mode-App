# Console Mode App

![Console Mode Screenshot](Screenshots/Screenshot_1.png)

A lightweight utility for Windows and Linux (KDE Plasma) that instantly switches your primary monitor, changes the default audio device, and optionally launches Steam Big Picture. Designed to make the transition from a desktop setup to couch gaming effortless.

## Supported systems

| System | Status |
|---|---|
| Windows 10 / 11 | Supported |
| Linux: KDE Plasma 6.3 or newer (Wayland) | Supported |

Support for more desktops and sessions is listed in the [Roadmap](#roadmap).

## Requirements

### Windows

No extra downloads needed: the display and audio are switched through Windows' own APIs.

Notes:
- The audio switch sets the new device as default for every role, including communications (e.g. Discord and calls), not only media.
- Friendly monitor names come from Windows (WMI). Screens without one show as "Display 1", "Display 2"...
- Only screens that are turned on and audio outputs that are active are listed.
- With the Steam Big Picture option on and Big Picture already open, 'Apply' finds Steam's window and moves it to the new screen, and 'Revert' moves it back.

#### If running from source:
- Python 3.13 (or newer)

```
pip install -r requirements.txt
python console_mode.py
```

To check which displays the app detects, without opening the interface:

```
python -m backend
```

### Linux (KDE Plasma 6.3 or newer, Wayland)

The app relies on KWin features that are only available in recent Plasma 6 releases. Plasma 5 and older Plasma 6 versions are not supported. On a desktop or session that is not supported yet (e.g. KDE on X11, or GNOME), the app shows a popup at startup saying what it detected and what is supported, then closes. The same happens on an operating system other than Windows or Linux.

It uses these system tools. If a required one is missing, the app shows a popup at startup that names it and the package to install, then closes. You can also check which ones you are missing with:

```
command -v kscreen-doctor pactl steam busctl pgrep ddcutil
```

Every command that is not installed prints nothing.

| Tool | Used for | Required |
|---|---|---|
| `kscreen-doctor` | Listing monitors and setting the primary display (comes with KDE Plasma) | Yes |
| `pactl` | Listing audio devices and setting the default one (PulseAudio / PipeWire) | Yes |
| `steam` | Opening and closing Big Picture. Steam must be installed natively, so the `steam` command is available (the Flatpak version has not been tested). If it is missing, 'Apply' still switches the display and audio and shows a warning | Only for the Steam option |
| `pgrep` | Checking whether Steam is running, so 'Revert' never starts it (part of procps) | Only for the Steam option |
| `busctl` | Finding and moving the Big Picture window: to the primary display on 'Apply', and back on 'Revert' (part of systemd). Without it Big Picture still opens, but may appear on another monitor, and 'Revert' leaves it alone | No |
| `ddcutil` | Friendly monitor names. Without it the app falls back to "Display 1", "Display 2"... | No |

Notes:
- On KDE, Steam does not always open Big Picture on the primary display, so the app loads a temporary KWin script through D-Bus that moves the Big Picture window there. The script is unloaded after 3 minutes, on 'Revert', or when the app is closed, whichever comes first. While it is loaded, a Big Picture window that ends up on another monitor is sent back to the primary one. With the Steam Big Picture option on, if Big Picture was already open before 'Apply', the app finds it through KWin's window search (only windows that belong to Steam count, so a browser tab called "Big Picture" is ignored), moves it to the new screen and remembers where it was, and 'Revert' runs a second one-shot script that sends it back there. Nothing is installed: the only files left behind are the scripts themselves, in `~/.cache/console_mode/`.
- Screens that are turned off in KDE's display settings, and audio outputs whose port is unplugged (e.g. an HDMI TV that is off), are not listed.
- `ddcutil` needs the `i2c-dev` kernel module loaded and permission to access `/dev/i2c-*`. On many distributions this is already set up, on others it needs a udev rules package or adding your user to the `i2c` group.

#### Running from source:
- Python 3.13 (or newer)
- tkinter (usually a separate system package, e.g. `python3-tk`)

```
pip install -r requirements.txt
python console_mode.py
```

To check which displays the app detects, without opening the interface:

```
python -m backend
```

## Usage
- Launch the app and select your target gaming display and audio output. Each selector starts on 'Keep current', so 'Apply' only switches what you pick.
- Toggle whether to remember your choices and whether 'Apply' opens Steam Big Picture (or moves it, if it's already open). With 'Remember choices' on, 'Apply' saves your selection to `settings.json` in your settings folder (`%APPDATA%\Console Mode App` on Windows, `~/.config/Console Mode App` on Linux), so it works wherever the app is. Turning it off deletes that file right away. A `settings.json` left next to the app by an older version is moved there automatically. To remove the app completely, delete that folder too.
- Click 'Apply' to switch hardware, then 'Revert' to go back to the setup you had before your first 'Apply'. With the Steam Big Picture option on, 'Apply' opens Big Picture on the new screen, or moves it there if it's already open, and 'Revert' closes it or moves it back. With the option off, Big Picture is left alone. If the display can't be switched, Big Picture is neither opened nor moved. 'Revert' is greyed out when there is nothing to undo, and it forgets everything when you close the app: after reopening it, pick your usual setup and click 'Apply' instead.
- If a display or audio device can't be switched (for example it was unplugged or renamed after the app opened), a popup tells you which one failed and why. Click 'Refresh devices' (top right) to update the device lists after plugging in or unplugging a screen or speaker; a short notice under the button shows how many devices were added and removed. A selected device that is no longer connected goes back to 'Keep current'.

## Features

- Automatically detects connected monitors.
- Automatically detects playback devices.
- Switches the primary display.
- Changes the default audio device.
- No third-party tools on Windows: everything goes through Windows' own APIs.
- Saves user preferences.
- 'Refresh devices' button to rescan screens and speakers without restarting the app.
- Optionally launches Steam Big Picture on the selected display, and moves an already open Big Picture there.
- Restores the display and audio configuration from before the first 'Apply' with a single click, even after several 'Apply' in a row.
- 'Revert' also takes care of Big Picture: if 'Apply' opened it, 'Revert' closes it (only Big Picture, not Steam); if 'Apply' moved it, 'Revert' moves it back. If the app can't tell whether Big Picture was already open, 'Revert' leaves it alone.
- Clear popups instead of crashes: unsupported systems, missing tools and devices that can no longer be reached are all explained in plain language.

## Roadmap

Planned work, roughly in this order. The goal is to support the desktops and sessions used by popular gaming distributions, like Ubuntu, CachyOS, Linux Mint, Fedora, openSUSE, Pop!_OS, Bazzite and Nobara, among others.

1. **X11 and Cinnamon support**: Cinnamon is the desktop of Linux Mint and still runs on X11 by default.
2. **GNOME support**: the default desktop of Ubuntu and Fedora Workstation.
3. **Microphone support**: switch the default input device alongside the output.
4. **Saved profiles**: create, save and switch between named profiles that combine a display, an audio output and a microphone (e.g. Profile 1: Monitor 2, Audio output 1, Mic 2).
5. **Gamepad support**: navigate and use the app with a controller, so the whole switch can be done from the couch.

## How it was built

I wrote the first version of Console Mode App by hand, as a way to deepen my knowledge of Python. Later versions were built with the help of AI (Claude), and I reviewed and tested every change myself before it went in.

## License

Copyright (C) 2026 Ferodpi

Console Mode App is free software, released under the GNU General Public License, version 3 only (GPL-3.0-only). See [LICENSE](LICENSE) for the full text.
