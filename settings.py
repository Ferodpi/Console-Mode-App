# Built-in Python libraries:
import json
import os
import shutil

# Local modules:
from paths import BASE_DIR, CONFIG_DIR

# Set path to save settings:
SAVE_PATH = os.path.join(CONFIG_DIR, 'settings.json')
OLD_SAVE_PATH = os.path.join(BASE_DIR, 'settings.json') # Where older versions kept it (next to the app)

# Settings functions:
def move_old_settings():
    """Moves a settings.json left next to the app by an older version into the settings folder (only once)"""
    if os.path.exists(SAVE_PATH) or not os.path.exists(OLD_SAVE_PATH):
        return
    try:
        os.makedirs(CONFIG_DIR, exist_ok=True)
        shutil.move(OLD_SAVE_PATH, SAVE_PATH)
    except OSError:
        pass # Can't move it (e.g. read-only folder): load_settings() still reads it from the old place

def load_settings():
    """Returns the saved settings as a dictionary (empty if there are none)"""
    move_old_settings()
    path = SAVE_PATH if os.path.exists(SAVE_PATH) else OLD_SAVE_PATH
    if not os.path.exists(path):
        return {}
    try:
        with open(path, 'r', encoding='utf-8') as f:
            saved = json.load(f)
        if not isinstance(saved, dict):
            raise ValueError('settings.json is not a dictionary')
        return saved

    # Delete config file if app fails to read it:
    except Exception:
        try:
            os.remove(path)
        except OSError:
            pass # Can't delete it either: just start with no saved settings
        return {}

def save_settings(settings):
    """Saves the settings dictionary to settings.json (raises OSError if it can't be written)"""
    os.makedirs(CONFIG_DIR, exist_ok=True)
    with open(SAVE_PATH, 'w', encoding='utf-8') as f:
        json.dump(settings, f, indent=4)

def delete_settings():
    """Deletes settings.json, including a copy an older version left next to the app (raises OSError if it can't)"""
    for path in (SAVE_PATH, OLD_SAVE_PATH):
        if os.path.exists(path):
            os.remove(path)
