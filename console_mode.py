# Third party Libraries (pip installs):
import customtkinter as ctk # Creates GUI

# Local modules:
# The backend refuses to load on systems it doesn't support yet (e.g. GNOME, or KDE on X11).
# Instead of crashing, keep the reason and show it in a popup further down:
try:
    import backend
    BACKEND_ERROR = None
except NotImplementedError as error:
    backend = None
    BACKEND_ERROR = str(error)
except Exception as error: # Anything else that breaks while loading (e.g. a missing pip package) also gets a popup instead of a silent crash
    backend = None
    BACKEND_ERROR = (
        "Console Mode couldn't load the part that talks to your system.\n\n"
        f'Details: {type(error).__name__}: {error}'
    )
    if isinstance(error, ImportError):
        BACKEND_ERROR += '\n\nIf you are running from source, install the requirements with:\n\npip install -r requirements.txt'

from settings import load_settings
from ui.popups import exit_with_error

# System skin:
ctk.set_appearance_mode('dark')
ctk.set_default_color_theme('blue')

# Stop here with a popup if this system isn't supported yet:
if BACKEND_ERROR:
    exit_with_error(BACKEND_ERROR)

# Stop here with a popup if a required tool is missing:
missing_tools = backend.check_dependencies()
if missing_tools:
    exit_with_error(
        'Console Mode needs these tools, but they aren\'t installed:\n\n'
        + '\n\n'.join(f'• {line}' for line in missing_tools)
        + '\n\nInstall them, then open Console Mode again.',
        title='Missing tools'
    )

# Create hardware lists:
from actions import scan_devices # Imported only now, because it needs the backend that was checked above
try:
    monitor_options, display_map, current_display, speaker_options, speaker_map, current_speaker = scan_devices()
except RuntimeError as error:
    exit_with_error(str(error))

# Main window (imported only now, because it needs the backend that was checked above):
from ui.main_window import MainWindow
app = MainWindow(monitor_options, display_map, current_display, speaker_options, speaker_map, current_speaker)

# Load saved settings:
app.load_saved_choices(load_settings())
app.fit_to_content()

# Start:
if __name__ == '__main__':
    app.mainloop()
