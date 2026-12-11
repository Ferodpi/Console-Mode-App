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
    close_bigPicture
)

# Detect the desktop and session once, then pick the matching module:
desktop = os.environ.get('XDG_CURRENT_DESKTOP', '').lower()
session = os.environ.get('XDG_SESSION_TYPE', '').lower()

if 'kde' in desktop and session == 'wayland':
    from .kde import get_displays, set_display, launch_steam, close_bigPicture
elif 'kde' in desktop and session == 'x11':
    #from .kde import get_displays, set_display
    raise NotImplementedError('TBA')
elif 'gnome' in desktop and session == 'wayland':
    #from .gnome import get_displays, set_display
    raise NotImplementedError('TBA')
elif 'gnome' in desktop and session == 'x11':
    #from .gnome import get_displays, set_display
    raise NotImplementedError('TBA')
else:
    raise NotImplementedError(
        f'Unsuported desktop or session: {desktop}, {session}'
    )