# Built-in Python libraries:
import json
import os

# Local modules:
from paths import BASE_DIR

# Set path to save settings:
SAVE_PATH = os.path.join(BASE_DIR, 'settings.json')

# Settings functions:
def load_settings():
    """Returns the saved settings as a dictionary (empty if there are none)"""
    if not os.path.exists(SAVE_PATH):
        return {}
    try:
        with open(SAVE_PATH, 'r', encoding='utf-8') as f:
            saved = json.load(f)
        if not isinstance(saved, dict):
            raise ValueError('settings.json is not a dictionary')
        return saved

    # Delete config file if app fails to read it:
    except Exception:
        if os.path.exists(SAVE_PATH):
            os.remove(SAVE_PATH)
        return {}

def save_settings(settings):
    """Saves the settings dictionary to settings.json"""
    with open(SAVE_PATH, 'w', encoding='utf-8') as f:
        json.dump(settings, f, indent=4)

def delete_settings():
    """Deletes settings.json if it exists"""
    if os.path.exists(SAVE_PATH):
        os.remove(SAVE_PATH)
