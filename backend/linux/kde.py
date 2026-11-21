# Built-in Python libraries:
import atexit
import json
import os
import subprocess
import threading

# Local modules:
from .common import Monitor, load_display_models
from .common import launch_steam as _launch_steam
from .common import close_bigPicture as _close_bigPicture

# Big Picture mover (KWin script, only loaded while BP opens):
BIG_PICTURE_SCRIPT_NAME = 'console-mode-big-picture'
BIG_PICTURE_SCRIPT_SECONDS = 180
BIG_PICTURE_SCRIPT = '''
function log(m) { print("BPDBG " + m); console.error("BPDBG " + m); }
function describe(w) {
    return "[" + w.resourceClass + "] '" + w.caption + "' en " + (w.output ? w.output.name : "NULL");
}
function tryMove(w) {
    if (String(w.caption).indexOf("Big Picture") === -1) return;
    var p = workspace.screenOrder[0];
    log("candidata " + describe(w) + " | primario " + p.name);
    if (w.output && w.output.name !== p.name) {
        log("moviendo a " + p.name);
        workspace.sendClientToScreen(w, p);
    }
}
function watch(w) {
    log("ventana " + describe(w));
    tryMove(w);
    w.captionChanged.connect(function () { log("caption cambio"); tryMove(w); });
    w.outputChanged.connect(function () { log("output cambio"); tryMove(w); });
}
log("cargado");
workspace.windowList().forEach(watch);
workspace.windowAdded.connect(watch);'''
mover_timer = None

def get_displays():
    """Detects displays on KDE Wayland"""

    # Get display info:
    result = subprocess.run(
        ['kscreen-doctor', '--json', '--outputs'],
        capture_output = True,
        text = True,
        check = True
    )
    decoder = json.JSONDecoder()
    data, end = decoder.raw_decode(result.stdout.lstrip())
    outputs = data['outputs']

    # Get friendly monitor names:
    load_display_models()

    # Create monitor objects:
    monitors = []
    for output in outputs:
        monitors.append(Monitor(
            name = output['name'],
            width = output['size']['width'],
            height = output['size']['height'],
            is_primary = output['priority'] == 1
        ))
    return monitors

# Apply changes:
def set_display(display_name):
    """Sets the primary display on KDE Wayland"""
    subprocess.run(
        ['kscreen-doctor', f'output.{display_name}.priority.1'],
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
 
def arm_big_picture_mover():
    """Loads a KWin script that sends the Big Picture window to the primary display"""
 
    # Save the script in a file that KWin can read:
    cache_home = os.environ.get('XDG_CACHE_HOME') or os.path.expanduser('~/.cache')
    script_dir = os.path.join(cache_home, 'console_mode')
    os.makedirs(script_dir, exist_ok = True)
    script_path = os.path.join(script_dir, 'big_picture_mover.js')
    with open(script_path, 'w', encoding = 'utf-8') as f:
        f.write(BIG_PICTURE_SCRIPT)
 
    # Remove any previous copy, then load and run the new one:
    disarm_big_picture_mover()
    output = _kwin_call(
        '/Scripting', 'org.kde.kwin.Scripting',
        'loadScript', 'ss', script_path, BIG_PICTURE_SCRIPT_NAME
    )
    script_id = int(output.split()[-1])
    if script_id < 0:
        raise RuntimeError('KWin refused to load the Big Picture script')
    _kwin_call(f'/Scripting/Script{script_id}', 'org.kde.kwin.Script', 'run')
 
def disarm_big_picture_mover():
    """Unloads the Big Picture KWin script if it is loaded"""
    try:
        _kwin_call(
            '/Scripting', 'org.kde.kwin.Scripting',
            'unloadScript', 's', BIG_PICTURE_SCRIPT_NAME
        )
    except (subprocess.CalledProcessError, FileNotFoundError):
        pass
 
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
    global mover_timer
 
    if mover_timer:
        mover_timer.cancel()
    disarm_big_picture_mover()
    _close_bigPicture()