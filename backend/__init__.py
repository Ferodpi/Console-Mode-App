# Built-in Python libraries:
import sys

# Shared errors (devices that disappeared after the app started, Big Picture checks that failed):
from .errors import BigPictureCheckError, DeviceUnavailableError

# Pick the module for this platform:
if sys.platform == 'win32':
    from .windows_backend import (
        get_displays, get_display_label, get_display_name, get_audio_devices,
        set_display, set_speaker, launch_steam, close_bigPicture, check_dependencies,
        get_primary_display, get_default_speaker, get_big_picture_display, move_big_picture
    )
elif sys.platform == 'linux':
    from .linux import (
        get_displays, get_display_label, get_display_name, get_audio_devices,
        set_display, set_speaker, launch_steam, close_bigPicture, check_dependencies,
        get_primary_display, get_default_speaker, get_big_picture_display, move_big_picture
    )
else:
    raise NotImplementedError(
        f"Console Mode doesn't support this operating system yet ({sys.platform}).\n\n"
        'It works on Windows and on Linux with KDE Plasma (Wayland).'
    )
