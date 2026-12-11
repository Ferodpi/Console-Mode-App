# Built-in Python libraries:
import os

# Functions that work the same on every desktop:
from .common import (
    Monitor,
    get_display_label,
    get_display_name,
    get_audio_devices,
    set_speaker,
    launch_steam,
    close_bigPicture,
    find_missing_tools,
    get_default_speaker
)
from .common import REQUIRED_TOOLS as COMMON_TOOLS

# Detect the desktop and session once, then pick the matching module:
desktop = os.environ.get('XDG_CURRENT_DESKTOP', '').lower()
session = os.environ.get('XDG_SESSION_TYPE', '').lower()

# Shown in the error popup so users know what was detected and what does work:
SUPPORTED = 'Console Mode currently works on KDE Plasma (Wayland session) only.'

def unsupported(name):
    """Builds a friendly error for a desktop/session combination that isn't supported yet"""
    return NotImplementedError(
        f"Console Mode doesn't support {name} yet.\n\n"
        f"{SUPPORTED}\n\n"
        f"Detected desktop: {desktop or 'unknown'}\n"
        f"Detected session: {session or 'unknown'}"
    )

if 'kde' in desktop and session == 'wayland':
    from .kde import get_displays, set_display, launch_steam, close_bigPicture, get_primary_display
    from .kde import get_big_picture_display, move_big_picture
    from .kde import REQUIRED_TOOLS as DESKTOP_TOOLS
elif 'kde' in desktop and session == 'x11':
    #from .kde import get_displays, set_display
    raise unsupported('KDE Plasma on X11')
elif 'gnome' in desktop and session == 'wayland':
    #from .gnome import get_displays, set_display
    raise unsupported('GNOME on Wayland')
elif 'gnome' in desktop and session == 'x11':
    #from .gnome import get_displays, set_display
    raise unsupported('GNOME on X11')
else:
    raise unsupported('this desktop or session')

def check_dependencies():
    """Returns a 'tool: how to install it' line for every required tool that is missing (empty list = all good)"""
    return find_missing_tools({**COMMON_TOOLS, **DESKTOP_TOOLS})
