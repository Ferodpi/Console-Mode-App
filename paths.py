# Built-in Python libraries:
import os
import sys

# Set base path (next to the .exe when compiled, otherwise next to this file):
if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Set path to the icons folder (PyInstaller unpacks bundled files into sys._MEIPASS, otherwise it's next to this file/the .exe):
ASSETS_DIR = os.path.join(getattr(sys, '_MEIPASS', BASE_DIR), 'assets')
if not os.path.isdir(ASSETS_DIR):
    ASSETS_DIR = os.path.join(BASE_DIR, 'assets')
