# Built-in Python libraries:
import ctypes
import os
import subprocess # Runs external calls (tasklist)
import time # Waits for the screen layout to settle before moving Big Picture
from functools import lru_cache

# Third party Libraries (pip installs):
from screeninfo import get_monitors
from pycaw.pycaw import AudioUtilities
from pycaw.constants import ERole

# Local modules:
from .errors import BigPictureCheckError, DeviceUnavailableError

# Startup check:
def check_dependencies():
    """Returns the missing tools (always empty on Windows: displays and audio use Windows' own APIs)"""
    return []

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

class MONITORINFOEX(ctypes.Structure):
    _fields_ = [
        ('cbSize', ctypes.c_uint32),
        ('rcMonitor', ctypes.c_long * 4), # left, top, right, bottom
        ('rcWork', ctypes.c_long * 4),
        ('dwFlags', ctypes.c_uint32),
        ('szDevice', ctypes.c_wchar * 32)
    ]

# Windows display API (CCD) structures, used to change the primary display:
class LUID(ctypes.Structure):
    _fields_ = [('LowPart', ctypes.c_uint32), ('HighPart', ctypes.c_int32)]

class DISPLAYCONFIG_PATH_SOURCE_INFO(ctypes.Structure):
    _fields_ = [
        ('adapterId', LUID),
        ('id', ctypes.c_uint32),
        ('modeInfoIdx', ctypes.c_uint32),
        ('statusFlags', ctypes.c_uint32)
    ]

class DISPLAYCONFIG_PATH_TARGET_INFO(ctypes.Structure):
    _fields_ = [
        ('adapterId', LUID),
        ('id', ctypes.c_uint32),
        ('modeInfoIdx', ctypes.c_uint32),
        ('outputTechnology', ctypes.c_uint32),
        ('rotation', ctypes.c_uint32),
        ('scaling', ctypes.c_uint32),
        ('refreshRate', ctypes.c_uint32 * 2), # Numerator, denominator
        ('scanLineOrdering', ctypes.c_uint32),
        ('targetAvailable', ctypes.c_int32),
        ('statusFlags', ctypes.c_uint32)
    ]

class DISPLAYCONFIG_PATH_INFO(ctypes.Structure):
    _fields_ = [
        ('sourceInfo', DISPLAYCONFIG_PATH_SOURCE_INFO),
        ('targetInfo', DISPLAYCONFIG_PATH_TARGET_INFO),
        ('flags', ctypes.c_uint32)
    ]

class DISPLAYCONFIG_SOURCE_MODE(ctypes.Structure):
    _fields_ = [
        ('width', ctypes.c_uint32),
        ('height', ctypes.c_uint32),
        ('pixelFormat', ctypes.c_uint32),
        ('x', ctypes.c_int32), # Position of the screen's top-left corner on the desktop
        ('y', ctypes.c_int32)
    ]

class DISPLAYCONFIG_MODE_UNION(ctypes.Union):
    _fields_ = [
        ('sourceMode', DISPLAYCONFIG_SOURCE_MODE),
        ('raw', ctypes.c_uint64 * 6) # Other mode types (target, desktop image) only need the space kept
    ]

class DISPLAYCONFIG_MODE_INFO(ctypes.Structure):
    _fields_ = [
        ('infoType', ctypes.c_uint32),
        ('id', ctypes.c_uint32),
        ('adapterId', LUID),
        ('mode', DISPLAYCONFIG_MODE_UNION)
    ]

class DISPLAYCONFIG_SOURCE_DEVICE_NAME(ctypes.Structure):
    _fields_ = [
        ('type', ctypes.c_uint32),
        ('size', ctypes.c_uint32),
        ('adapterId', LUID),
        ('id', ctypes.c_uint32),
        ('viewGdiDeviceName', ctypes.c_wchar * 32) # e.g. '\\\\.\\DISPLAY1', the same name screeninfo gives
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

def get_source_gdi_name(mode):
    """Returns the Windows name (e.g. '\\\\.\\DISPLAY1') of a CCD source mode"""
    DISPLAYCONFIG_DEVICE_INFO_GET_SOURCE_NAME = 1
    request = DISPLAYCONFIG_SOURCE_DEVICE_NAME()
    request.type = DISPLAYCONFIG_DEVICE_INFO_GET_SOURCE_NAME
    request.size = ctypes.sizeof(request)
    request.adapterId = mode.adapterId
    request.id = mode.id
    if ctypes.windll.user32.DisplayConfigGetDeviceInfo(ctypes.byref(request)) != 0:
        return ''
    return request.viewGdiDeviceName

# Speaker functions:
def get_audio_devices():
    """Returns the active playback devices, a name-to-ID map and the current default device"""
    enumerator = AudioUtilities.GetDeviceEnumerator()
    AUDIO_RENDER = 0
    AUDIO_ACTIVE = 1
    devices = enumerator.EnumAudioEndpoints(AUDIO_RENDER, AUDIO_ACTIVE)

    speaker_options = []
    speaker_map = {} # Dictionary to map UI names to Windows audio device IDs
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
    current_speaker_raw = get_default_speaker()
    # Reverse lookup the dictionary to get UI name:
    current_speaker = next((name for name, id in speaker_map.items() if id == current_speaker_raw), 'Unknown')
    return speaker_options, speaker_map, current_speaker

def get_default_speaker():
    """Returns the ID of the current default playback device"""
    enumerator = AudioUtilities.GetDeviceEnumerator()
    return enumerator.GetDefaultAudioEndpoint(0, 1).GetId() # Playback device, media role

# Button functions:
def set_display(display):
    """Sets the given monitor as the primary display"""
    # Make sure the monitor is still connected:
    if display not in [monitor.name for monitor in get_monitors()]:
        raise DeviceUnavailableError(display)

    # Read the current layout (screens that are on, and where each one sits):
    user32 = ctypes.windll.user32
    QDC_ONLY_ACTIVE_PATHS = 2
    path_count, mode_count = ctypes.c_uint32(), ctypes.c_uint32()
    error = user32.GetDisplayConfigBufferSizes(QDC_ONLY_ACTIVE_PATHS, ctypes.byref(path_count), ctypes.byref(mode_count))
    if error != 0:
        raise OSError(f'reading the screen layout failed (error {error})')
    paths = (DISPLAYCONFIG_PATH_INFO * path_count.value)()
    modes = (DISPLAYCONFIG_MODE_INFO * mode_count.value)()
    error = user32.QueryDisplayConfig(QDC_ONLY_ACTIVE_PATHS, ctypes.byref(path_count), paths, ctypes.byref(mode_count), modes, None)
    if error != 0:
        raise OSError(f'reading the screen layout failed (error {error})')

    # Find the target screen's position. The primary display is always the one at (0, 0):
    MODE_INFO_TYPE_SOURCE = 1
    screens = [mode for mode in modes[:mode_count.value] if mode.infoType == MODE_INFO_TYPE_SOURCE]
    target = next((mode for mode in screens if get_source_gdi_name(mode).lower() == display.lower()), None)
    if target is None:
        raise DeviceUnavailableError(display)
    shift_x, shift_y = target.mode.sourceMode.x, target.mode.sourceMode.y
    if shift_x == 0 and shift_y == 0:
        return # Already the primary display

    # Shift every screen by the same amount, so the target lands on (0, 0) and the layout stays the same:
    for mode in screens:
        mode.mode.sourceMode.x -= shift_x
        mode.mode.sourceMode.y -= shift_y

    SDC_USE_SUPPLIED_DISPLAY_CONFIG = 0x20
    SDC_APPLY = 0x80
    SDC_SAVE_TO_DATABASE = 0x200 # Keeps the change after a restart, like Windows' Settings
    SDC_ALLOW_CHANGES = 0x400
    error = user32.SetDisplayConfig(
        path_count, paths, mode_count, modes,
        SDC_APPLY | SDC_USE_SUPPLIED_DISPLAY_CONFIG | SDC_SAVE_TO_DATABASE | SDC_ALLOW_CHANGES
    )
    if error != 0:
        raise OSError(f'Windows refused the new screen layout (error {error})')

def set_speaker(speaker):
    """Sets the given audio device as the default playback device"""
    # Make sure the device is still plugged in and active:
    enumerator = AudioUtilities.GetDeviceEnumerator()
    devices = enumerator.EnumAudioEndpoints(0, 1) # Playback devices that are active
    if speaker not in [devices.Item(i).GetId() for i in range(devices.GetCount())]:
        raise DeviceUnavailableError(speaker)
    # Default for every role (games and media, system sounds, calls), like SoundVolumeView's 'all' did:
    AudioUtilities.SetDefaultDevice(speaker, roles=[ERole.eConsole, ERole.eMultimedia, ERole.eCommunications])

def launch_steam():
    """Opens Steam Big Picture (Steam starts if it isn't running)"""
    try:
        os.startfile('steam://open/bigpicture') # Opens the Steam link directly, so no console window flashes (cmd did in the .exe)
    except OSError as error:
        raise FileNotFoundError('steam') from error # Nothing handles steam:// links, so Steam isn't installed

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
    os.startfile('steam://close/bigpicture') # Same as above, no console window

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
