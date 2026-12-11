# Built-in Python libraries:
import sys

# Pick the module for this platform:
if sys.platform == 'win32':
    from .windows_backend import (
        get_displays, get_display_label, get_display_name, get_audio_devices,
        set_display, set_speaker, launch_steam, close_bigPicture
    )
elif sys.platform == 'linux':
    from .linux import (
        get_displays, get_display_label, get_display_name, get_audio_devices,
        set_display, set_speaker, launch_steam, close_bigPicture
    )
else:
    raise NotImplementedError(f'Unsupported platform: {sys.platform}')