# Built-in Python libraries:
import ctypes
import os
import subprocess # Runs external calls (.exe)
import sys
import time # Waits for the screen layout to settle before moving Big Picture
from functools import lru_cache

# Third party Libraries (pip installs):
from screeninfo import get_monitors
from pycaw.pycaw import AudioUtilities

# Local modules:
from .errors import BigPictureCheckError, DeviceUnavailableError

# Set path to dependencies:
if getattr(sys,'frozen', False):
    # Runs only if compiled as an .exe file
    BASE_DIR = os.path.dirname(sys.executable)
else:
    # Runs only as .py code
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Dependencies path:
MULTIMONITOR_PATH = os.path.join(BASE_DIR, 'MultiMonitorTool.exe')
SOUNDVOLUMEVIEW_PATH = os.path.join(BASE_DIR, 'SoundVolumeView.exe')

def check_dependencies():
    """Returns a 'tool: how to get it' line for every NirSoft tool missing next to the app (empty list = all good)"""
    missing = []
    for path, job in ((MULTIMONITOR_PATH, 'switches the primary display'), (SOUNDVOLUMEVIEW_PATH, 'switches the audio output')):
        if not os.path.exists(path):
            name = os.path.basename(path)
            missing.append(f'{name}: {job}. Download it for free from nirsoft.net and put {name} in {BASE_DIR}')
    return missing

# Windows API structures:
class DISPLAY_DEVICE(ctypes.Structure):
    _fields_ = [
        ('cb', ctypes.c_uint32),
        ('DeviceName', ctypes.c_wchar*32),
        ('DeviceString', ctypes.c_wchar*128),
        ('StateFlags', ctypes.c_uint32),
        ('DeviceID', ctypes.c_wchar*128),
        ('DeviceKey', ctypes.c_wchar*128)
    ]

# Monitor functions:
@lru_cache(maxsize=1)
def _get_wmi_names():
    """Returns a dictionary of monitor friendly names from WMI, keyed by hardware ID.
    WMI is only contacted here, and any problem with it just means no friendly names (the app falls back to 'Display N')"""
    wmi_names = {}
    try:
        import wmi # Imported here so a missing or broken WMI never stops the app from opening
        monitors = wmi.WMI(namespace='root\\WMI').WmiMonitorID() # Windows monitor hardware database
    except Exception as error:
        print(f'Could not read monitor names from WMI: {error}')
        return wmi_names

    for w in monitors:
        try:
            # Some screens (many laptop panels, some TVs, virtual displays) have no name, or an empty one:
            clean_name = ''.join(chr(c) for c in (w.UserFriendlyName or []) if c != 0).strip()
            pnp_id = w.InstanceName.split('\\')[1] # Extracts the unique hardware ID
        except (AttributeError, IndexError, TypeError, ValueError):
            continue
        if clean_name:
            wmi_names[pnp_id] = clean_name
    return wmi_names

def get_displays():
    """Returns the list of connected monitors"""
    _get_wmi_names.cache_clear() # Reads the friendly names again on every scan, so screens plugged in after startup get theirs too
    return get_monitors()

def get_display_label(monitor, index):
    """Returns the label that identifies a monitor in the UI"""
    return f'Display {index}'

def get_display_device(monitor):
    """Returns the Windows display device info (DISPLAY_DEVICE) of a monitor"""
    device = DISPLAY_DEVICE()
    device.cb = ctypes.sizeof(device)
    ctypes.windll.user32.EnumDisplayDevicesW(
        monitor.name,
        0,
        ctypes.byref(device),
        0
    )
    return device

def get_display_name(monitor, index):
    """Returns the friendly name of a monitor, with 'Display N' as fallback"""
    device = get_display_device(monitor)
    wmi_names = _get_wmi_names()
    try:
        pnp_id = device.DeviceID.split('\\')[1]
        return wmi_names.get(pnp_id, f'Display {index}')
    except IndexError:
        return f'Display {index}'
    
def get_primary_display():
    """Returns the name of the current primary display (e.g. '\\\\.\\DISPLAY1'), or None if there isn't one"""
    for monitor in get_monitors():
        if monitor.is_primary:
            return monitor.name
    return None

# Speaker functions:
def get_audio_devices():
    """Returns the active playback devices, a name-to-ID map and the current default device"""
    enumerator = AudioUtilities.GetDeviceEnumerator()
    AUDIO_RENDER = 0
    AUDIO_ACTIVE = 1
    devices = enumerator.EnumAudioEndpoints(AUDIO_RENDER, AUDIO_ACTIVE)

    speaker_options = []
    speaker_map = {} # Dictionary to map UI names to SoundVolumeView Hardware IDs
    for i in range(devices.GetCount()):
        device = devices.Item(i)
        friendly_name = AudioUtilities.CreateDevice(device).FriendlyName
        device_id = device.GetId()

        # Failsafe in case of duplicate speaker names:
        original_name = friendly_name
        counter = 1
        while friendly_name in speaker_map:
            friendly_name = f'{original_name} ({counter})'
            counter += 1

        speaker_options.append(friendly_name)
        speaker_map[friendly_name] = device_id

    # Check for primary:
    default_speaker = enumerator.GetDefaultAudioEndpoint(AUDIO_RENDER, AUDIO_ACTIVE)
    current_speaker_raw = default_speaker.GetId()
    # Reverse lookup the disctionary to get UI name:
    current_speaker = next(name for name, id in speaker_map.items() if id == current_speaker_raw)
    return speaker_options, speaker_map, current_speaker, current_speaker_raw

def get_default_speaker():
    """Returns the ID of the current default playback device"""
    enumerator = AudioUtilities.GetDeviceEnumerator()
    return enumerator.GetDefaultAudioEndpoint(0, 1).GetId() # Playback device, console role

# Button functions:
def set_display(display):
    """Sets the given monitor as the primary display"""
    # Make sure the monitor is still connected:
    if display not in [monitor.name for monitor in get_monitors()]:
        raise DeviceUnavailableError(display)
    if not os.path.exists(MULTIMONITOR_PATH):
        raise FileNotFoundError(MULTIMONITOR_PATH)
    subprocess.run([MULTIMONITOR_PATH, '/SetPrimary', display], check=True)

def set_speaker(speaker):
    """Sets the given audio device as the default playback device"""
    # Make sure the device is still plugged in and active:
    enumerator = AudioUtilities.GetDeviceEnumerator()
    devices = enumerator.EnumAudioEndpoints(0, 1) # Playback devices that are active
    if speaker not in [devices.Item(i).GetId() for i in range(devices.GetCount())]:
        raise DeviceUnavailableError(speaker)
    if not os.path.exists(SOUNDVOLUMEVIEW_PATH):
        raise FileNotFoundError(SOUNDVOLUMEVIEW_PATH)
    subprocess.run([SOUNDVOLUMEVIEW_PATH, '/SetDefault', speaker, 'all'], check=True)

def launch_steam():
    """Opens Steam Big Picture (Steam starts if it isn't running)"""
    subprocess.run(['cmd', '/c', 'start', 'steam://open/bigpicture'])

def close_bigPicture():
    """Closes Steam Big Picture, only if Steam is already running"""
    # Skip if Steam isn't running, as to not open it by pressing 'Revert':
    result = subprocess.run(
        ['tasklist', '/FI', 'IMAGENAME eq steam.exe', '/NH'],
        capture_output = True,
        text = True,
        creationflags = subprocess.CREATE_NO_WINDOW
    )
    if 'steam.exe' not in result.stdout.lower():
        return
    subprocess.run(['cmd', '/c', 'start', 'steam://close/bigpicture'])

# Big Picture window (found, checked and moved with the Windows API):
def _window_owner_name(hwnd):
    """Returns the file name of the program that owns window `hwnd` (e.g. 'steamwebhelper.exe'), or '' if unknown"""
    process_id = ctypes.c_uint32()
    ctypes.windll.user32.GetWindowThreadProcessId(ctypes.c_void_p(hwnd), ctypes.byref(process_id))
    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    kernel32 = ctypes.windll.kernel32
    kernel32.OpenProcess.restype = ctypes.c_void_p
    process = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, process_id.value)
    if not process:
        return ''
    try:
        path = ctypes.create_unicode_buffer(1024)
        size = ctypes.c_uint32(len(path))
        if not kernel32.QueryFullProcessImageNameW(ctypes.c_void_p(process), 0, path, ctypes.byref(size)):
            return ''
        return os.path.basename(path.value)
    finally:
        kernel32.CloseHandle(ctypes.c_void_p(process))

def _find_big_picture_window():
    """Returns the handle of the visible Steam Big Picture window, or None"""
    user32 = ctypes.windll.user32
    found = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def check(hwnd, _):
        handle = ctypes.c_void_p(hwnd) # Keeps 64-bit handles intact
        if user32.IsWindowVisible(handle):
            length = user32.GetWindowTextLengthW(handle)
            title = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(handle, title, length + 1)
            # Title must say Big Picture AND the window must belong to Steam (so a browser tab called "Big Picture" is ignored):
            if 'Big Picture' in title.value and 'steam' in _window_owner_name(hwnd).lower():
                found.append(hwnd)
                return False # Stop searching
        return True

    user32.EnumWindows(check, 0)
    return found[0] if found else None

class MONITORINFOEX(ctypes.Structure):
    _fields_ = [
        ('cbSize', ctypes.c_uint32),
        ('rcMonitor', ctypes.c_long * 4), # left, top, right, bottom
        ('rcWork', ctypes.c_long * 4),
        ('dwFlags', ctypes.c_uint32),
        ('szDevice', ctypes.c_wchar * 32)
    ]

def get_big_picture_display():
    """Returns the monitor Big Picture is on right now (e.g. '\\\\.\\DISPLAY2'), or None if it isn't open.
    Raises BigPictureCheckError if it can't tell"""
    try:
        hwnd = _find_big_picture_window()
        if not hwnd:
            return None
        MONITOR_DEFAULTTONEAREST = 2
        user32 = ctypes.windll.user32
        user32.MonitorFromWindow.restype = ctypes.c_void_p # Keeps 64-bit handles intact
        monitor = user32.MonitorFromWindow(ctypes.c_void_p(hwnd), MONITOR_DEFAULTTONEAREST)
        info = MONITORINFOEX()
        info.cbSize = ctypes.sizeof(info)
        if not user32.GetMonitorInfoW(ctypes.c_void_p(monitor), ctypes.byref(info)):
            raise BigPictureCheckError('Big Picture is open, but its monitor could not be found')
        return info.szDevice
    except OSError as error:
        raise BigPictureCheckError(f'Could not check for Big Picture: {error}') from error

def move_big_picture(display_name, wait_for_primary=False):
    """Moves the Big Picture window to `display_name` and makes it fill that monitor.
    With `wait_for_primary` (Apply, right after a display switch), it first waits for the target to become primary"""
    hwnd = _find_big_picture_window()
    if not hwnd:
        raise RuntimeError('the Big Picture window was not found')

    # Wait (up to 2 s) until Windows reports the target as the primary screen, so the layout has settled after a display switch:
    for _ in range(20):
        target = next((m for m in get_monitors() if m.name == display_name), None)
        if not wait_for_primary or target is None or target.is_primary:
            break
        time.sleep(0.1)
    if target is None:
        raise DeviceUnavailableError(display_name)

    user32 = ctypes.windll.user32
    handle = ctypes.c_void_p(hwnd)
    SW_RESTORE, SW_MAXIMIZE = 9, 3
    SWP_NOZORDER, SWP_NOACTIVATE = 0x0004, 0x0010
    # Move it, then check again after half a second (Windows or Steam can put it back while the layout settles):
    for attempt in range(2):
        target = next((m for m in get_monitors() if m.name == display_name), target) # Fresh position, in case the layout shifted
        was_maximized = user32.IsZoomed(handle)
        if was_maximized:
            user32.ShowWindow(handle, SW_RESTORE) # A maximized window can't be moved cleanly
        user32.SetWindowPos(handle, None, target.x, target.y, target.width, target.height, SWP_NOZORDER | SWP_NOACTIVATE)
        if was_maximized:
            user32.ShowWindow(handle, SW_MAXIMIZE) # Maximize again, now on the new monitor
        if attempt == 0:
            time.sleep(0.5)
            if get_big_picture_display() == display_name:
                break # It stayed there, no second move needed
