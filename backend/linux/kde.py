# Built-in Python libraries:
import atexit
import json
import os
import subprocess
import threading

# Local modules:
from ..errors import BigPictureCheckError, DeviceUnavailableError
from .common import Monitor, load_display_models
from .common import launch_steam as _launch_steam
from .common import close_bigPicture as _close_bigPicture

# Big Picture mover (KWin script, only loaded while BP opens):
BIG_PICTURE_SCRIPT_NAME = 'console-mode-big-picture'
BIG_PICTURE_SCRIPT_SECONDS = 180
BIG_PICTURE_SCRIPT = '''
var moves = 0;
var stopped = false; // Set 5 s after the first move, so a manual drag afterwards isn't undone
function isBigPicture(win) {
    // Title must say Big Picture AND the window must belong to Steam (so a browser tab called "Big Picture" is ignored):
    return String(win.caption).indexOf("Big Picture") !== -1 && String(win.resourceClass).toLowerCase().indexOf("steam") !== -1;
}
function moveToPrimary(win) {
    if (!win || !isBigPicture(win)) return;
    var primary = workspace.screenOrder[0];
    if (stopped || !primary || !win.output || moves >= 5) return;
    if (win.output.name !== primary.name) {
        if (moves === 0) {
            // First move: keep watching 5 more seconds (Steam can put it back while it settles), then stop:
            var stopTimer = new QTimer();
            stopTimer.singleShot = true;
            stopTimer.timeout.connect(function () { stopped = true; });
            stopTimer.start(5000);
        }
        moves++;
        workspace.sendClientToScreen(win, primary);
    }
}
function watch(win) {
    moveToPrimary(win);
    win.captionChanged.connect(function () { moveToPrimary(win); });
    win.outputChanged.connect(function () { moveToPrimary(win); });
}
workspace.windowList().forEach(watch);
workspace.windowAdded.connect(watch);
'''
mover_timer = None

# Command line tools KDE needs on top of the common ones (shown in the startup popup if missing):
REQUIRED_TOOLS = {
    'kscreen-doctor': 'switches the primary display. It comes with KDE Plasma\'s screen settings: install the "kscreen" package (and "libkscreen" if your distro splits it).',
}

# Monitor functions:
def _read_outputs():
    """Returns KDE's list of outputs (screens) as reported by kscreen-doctor"""
    result = subprocess.run(
        ['kscreen-doctor', '--json', '--outputs'],
        capture_output = True,
        text = True,
        check = True
    )
    decoder = json.JSONDecoder()
    data = decoder.raw_decode(result.stdout.lstrip())[0] # Only the data is needed, not where it ended
    return data['outputs']

def get_displays():
    """Detects displays on KDE Wayland"""

    # Get display info:
    outputs = _read_outputs()

    # Get friendly monitor names:
    load_display_models()

    # Create monitor objects:
    monitors = []
    for output in outputs:
        if not output.get('connected', True) or not output.get('enabled', True):
            continue # Screens turned off in KDE's display settings (or unplugged) can't be used, so they aren't listed
        monitors.append(Monitor(
            name = output['name'],
            width = output['size']['width'],
            height = output['size']['height'],
            is_primary = output['priority'] == 1
        ))
    return monitors

def get_primary_display():
    """Returns the name of the current primary display (e.g. 'DP-1'), or None if there isn't one"""
    for output in _read_outputs():
        if output.get('priority') == 1:
            return output['name']
    return None

# Apply changes:
def set_display(display_name):
    """Sets the primary display on KDE Wayland"""
    # Make sure the screen is still connected and turned on:
    available = [
        output['name'] for output in _read_outputs()
        if output.get('connected', True) and output.get('enabled', True)
    ]
    if display_name not in available:
        raise DeviceUnavailableError(display_name)

    subprocess.run(
        ['kscreen-doctor', f'output.{display_name}.priority.1'],
        capture_output = True, # Keeps the error text so the popup can show it
        text = True,
        check = True
    )

# Big Picture mover:
def _kwin_call(path, interface, method, *args):
    """Calls a method of KWin's D-Bus API and returns its output"""
    result = subprocess.run(
        ['busctl', '--user', 'call', 'org.kde.KWin', path, interface, method, *args],
        capture_output = True,
        text = True,
        check = True
    )
    return result.stdout.strip()

def _run_kwin_script(name, file_name, source):
    """Saves `source` as a KWin script in ~/.cache/console_mode/, then loads and runs it under `name`"""

    # Save the script in a file that KWin can read:
    cache_home = os.environ.get('XDG_CACHE_HOME') or os.path.expanduser('~/.cache')
    script_dir = os.path.join(cache_home, 'console_mode')
    os.makedirs(script_dir, exist_ok = True)
    script_path = os.path.join(script_dir, file_name)
    with open(script_path, 'w', encoding = 'utf-8') as f:
        f.write(source)

    # Load and run it:
    output = _kwin_call(
        '/Scripting', 'org.kde.kwin.Scripting',
        'loadScript', 'ss', script_path, name
    )
    script_id = int(output.split()[-1])
    if script_id < 0:
        raise RuntimeError(f'KWin refused to load the {name} script')
    _kwin_call(f'/Scripting/Script{script_id}', 'org.kde.kwin.Script', 'run')

def _unload_kwin_script(name):
    """Unloads a KWin script by name (does nothing if it isn't loaded)"""
    try:
        _kwin_call('/Scripting', 'org.kde.kwin.Scripting', 'unloadScript', 's', name)
    except (subprocess.CalledProcessError, FileNotFoundError):
        pass

def arm_big_picture_mover():
    """Loads a KWin script that sends the Big Picture window to the primary display"""
    # Remove any previous copy, then load and run the new one:
    disarm_big_picture_mover()
    _run_kwin_script(BIG_PICTURE_SCRIPT_NAME, 'big_picture_mover.js', BIG_PICTURE_SCRIPT)

def disarm_big_picture_mover():
    """Unloads the Big Picture KWin script if it is loaded"""
    _unload_kwin_script(BIG_PICTURE_SCRIPT_NAME)

def launch_steam():
    """Launches Steam on Big Picture mode and moves it to the primary display"""
    global mover_timer

    # Arm the mover before Steam starts, so it is listening when the window appears:
    try:
        arm_big_picture_mover()
    except (subprocess.CalledProcessError, FileNotFoundError,
            RuntimeError, ValueError, IndexError) as error:
        print(f'Big Picture mover not armed: {error}')
    else:
        # Unload it later so it does not stay active:
        if mover_timer:
            mover_timer.cancel()
        mover_timer = threading.Timer(BIG_PICTURE_SCRIPT_SECONDS, disarm_big_picture_mover)
        mover_timer.daemon = True
        mover_timer.start()

        # Also unload it if the app is closed before the timer ends:
        atexit.unregister(disarm_big_picture_mover)
        atexit.register(disarm_big_picture_mover)

    _launch_steam()

def close_bigPicture():
    """Closes Big Picture and unloads the mover"""
    if mover_timer:
        mover_timer.cancel()
    disarm_big_picture_mover()
    _close_bigPicture()

# Big Picture that was already open before Apply:
RETURN_SCRIPT_NAME = 'console-mode-big-picture-return'
RETURN_SCRIPT = '''
var target = %s;
var screens = workspace.screens;
for (var i = 0; i < screens.length; i++) {
    if (screens[i].name !== target) continue;
    workspace.windowList().forEach(function (win) {
        if (String(win.caption).indexOf("Big Picture") !== -1 && String(win.resourceClass).toLowerCase().indexOf("steam") !== -1) {
            workspace.sendClientToScreen(win, screens[i]);
        }
    });
}
'''

def _busctl_json(*args):
    """Calls a KWin D-Bus method and returns its answer parsed from busctl's JSON output"""
    result = subprocess.run(
        ['busctl', '--user', '--json=short', 'call', 'org.kde.KWin', *args],
        capture_output = True,
        text = True,
        check = True
    )
    return json.loads(result.stdout)['data']

def _variant(value):
    """busctl wraps a{sv} values as {"type": ..., "data": ...}; returns the plain value"""
    return value.get('data') if isinstance(value, dict) else value

def _output_at(x, y):
    """Returns the name of the screen that contains the point (x, y), in KDE's desktop coordinates"""
    for output in _read_outputs():
        if not output.get('enabled', True):
            continue
        scale = output.get('scale') or 1
        width = output['size']['width'] / scale
        height = output['size']['height'] / scale
        if output.get('rotation') in (2, 8): # Rotated 90 or 270 degrees
            width, height = height, width
        left, top = output['pos']['x'], output['pos']['y']
        if left <= x < left + width and top <= y < top + height:
            return output['name']
    return None

def _is_steam_window(info):
    """True if KWin's window info says the window belongs to Steam (its app ID / class contains 'steam')"""
    owner = ' '.join(str(_variant(info.get(key, ''))) for key in ('resourceClass', 'resourceName', 'desktopFile'))
    return 'steam' in owner.lower()

def get_big_picture_display():
    """Returns the screen Big Picture is on right now (e.g. 'HDMI-A-1'), or None if it isn't open.
    Raises BigPictureCheckError if it can't tell (e.g. busctl missing, or the window's screen can't be found).
    Uses KWin's window search (the one KRunner uses) to find the window, then its position to find the screen"""
    try:
        matches = _busctl_json('/WindowsRunner', 'org.kde.krunner1', 'Match', 's', 'Big Picture')[0]
        for match in matches:
            match_id, caption = match[0], match[1]
            if 'Big Picture' not in caption or '_' not in match_id:
                continue
            uuid = match_id.split('_', 1)[1] # IDs look like "0_{window-uuid}"
            info = _busctl_json('/KWin', 'org.kde.KWin', 'getWindowInfo', 's', uuid)[0]
            if not _is_steam_window(info):
                continue # Same title, but not Steam (e.g. a browser tab)
            x = float(_variant(info['x'])) + float(_variant(info['width'])) / 2 # Center of the window
            y = float(_variant(info['y'])) + float(_variant(info['height'])) / 2
            screen = _output_at(x, y)
            if screen is None:
                raise BigPictureCheckError('Big Picture is open, but its screen could not be found')
            return screen
    except (subprocess.CalledProcessError, FileNotFoundError, KeyError,
            IndexError, TypeError, ValueError, json.JSONDecodeError) as error:
        raise BigPictureCheckError(f'Could not check for Big Picture: {error}') from error
    return None

def move_big_picture(display_name, wait_for_primary=False):
    """Sends the Big Picture window to `display_name` (used by Revert when Big Picture was already open before Apply)
    `wait_for_primary` is only used on Windows; KDE ignores it"""

    # Stop the Apply mover first, otherwise it would send Big Picture straight back to the primary display:
    if mover_timer:
        mover_timer.cancel()
    disarm_big_picture_mover()

    _unload_kwin_script(RETURN_SCRIPT_NAME)
    _run_kwin_script(RETURN_SCRIPT_NAME, 'big_picture_return.js', RETURN_SCRIPT % json.dumps(display_name))
    _unload_kwin_script(RETURN_SCRIPT_NAME) # It already did its job when it ran
