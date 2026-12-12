# Built-in Python libraries:
import os
import sys

# App folder name (used for the settings folder; change it here to rename it everywhere):
APP_FOLDER_NAME = 'Console Mode App'

# Set base path (next to the .exe when compiled, otherwise next to this file):
if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Set path to the icons folder (PyInstaller unpacks bundled files into sys._MEIPASS, otherwise it's next to this file/the .exe):
ASSETS_DIR = os.path.join(getattr(sys, '_MEIPASS', BASE_DIR), 'assets')
if not os.path.isdir(ASSETS_DIR):
    ASSETS_DIR = os.path.join(BASE_DIR, 'assets')

# Set path to the user's settings folder (always writable, no matter where the app itself is):
if sys.platform == 'win32':
    CONFIG_DIR = os.path.join(os.environ.get('APPDATA') or os.path.expanduser('~'), APP_FOLDER_NAME) # e.g. C:\Users\Name\AppData\Roaming\Console Mode App
else:
    CONFIG_DIR = os.path.join(os.environ.get('XDG_CONFIG_HOME') or os.path.expanduser('~/.config'), APP_FOLDER_NAME) # e.g. ~/.config/Console Mode App
