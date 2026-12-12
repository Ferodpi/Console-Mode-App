# Helpers used by Apply and Revert (the buttons themselves live in ui/main_window.py)

# Built-in Python libraries:
import os
import subprocess

# Local modules:
import backend

# Revert memory (kept only while the app is open; closing the app forgets it):
def read_current(get_function):
    """Asks the system what it is using right now; returns None if it can't tell"""
    try:
        return get_function()
    except Exception:
        return None

def remember_for_revert(revert_state, kind, before, after):
    """Saves the setup from before the FIRST Apply only, so several Applies in a row still revert to the original setup"""
    if kind in revert_state or before is None or before == after:
        return # Already saved, unknown, or nothing actually changed
    revert_state[kind] = before

def friendly_name(device_map, device_id):
    """Turns a device ID back into the name shown in the dropdown (or the ID itself if it isn't in the list)"""
    return next((name for name, value in device_map.items() if value == device_id), device_id)

# Error handling for Apply/Revert:
def switch_device(kind, friendly_name, set_function, device_id, problems):
    """Runs one switch (display or audio). Returns True if it worked, otherwise adds a plain-language reason to `problems`"""
    try:
        set_function(device_id)
        return True
    except backend.DeviceUnavailableError:
        problems.append(
            f'The {kind} "{friendly_name}" is no longer available. '
            'It may have been unplugged, turned off or renamed. Reopen Console Mode to refresh the list.'
        )
    except FileNotFoundError as error:
        missing = os.path.basename(error.filename or str(error))
        problems.append(f"The {kind} couldn't be switched because {missing} is missing. Reopen Console Mode to see how to install it.")
    except subprocess.CalledProcessError as error:
        details = (error.stderr or '').strip() if isinstance(error.stderr, str) else ''
        problems.append(f"The {kind} couldn't be switched (the system command failed{': ' + details if details else ''}).")
    except Exception as error: # Anything unexpected still gets a popup instead of a silent failure
        problems.append(f"The {kind} couldn't be switched: {error}")
    return False

def run_steam_step(step, message_if_missing, problems):
    """Runs a Steam action; a missing Steam only adds a warning, it never blocks the display/audio switch. Returns True if it ran"""
    try:
        step()
        return True
    except FileNotFoundError:
        problems.append(message_if_missing)
        return False

# Big Picture check for Apply/Revert:
def check_big_picture():
    """Asks where Big Picture is before Apply. Returns ('open', screen), ('closed', None) or ('unknown', None) if it can't tell"""
    try:
        screen = backend.get_big_picture_display()
    except Exception as error: # BigPictureCheckError, or anything unexpected: never guess
        print(f'Big Picture check failed: {error}')
        return 'unknown', None
    if screen:
        return 'open', screen
    return 'closed', None
