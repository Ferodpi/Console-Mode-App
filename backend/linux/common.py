# Built-in Python libraries:
import json
import os
import shutil
import subprocess
from collections import namedtuple

# Local modules:
from ..errors import DeviceUnavailableError

# Screen info (same fields as screeninfo's monitors on Windows):
Monitor = namedtuple('Monitor', ['name', 'width', 'height', 'is_primary'])

# Command line tools the app can't work without, and how to get them (shown in the startup popup):
REQUIRED_TOOLS = {
    'pactl': 'switches the audio output. Install the "pulseaudio-utils" package (Ubuntu, Debian, Fedora, openSUSE) or "libpulse" (Arch). It works with PipeWire too.',
}

def find_missing_tools(tools):
    """Returns 'tool: hint' lines for every tool in `tools` (a dict) that isn't installed"""
    return [f'{tool}: {hint}' for tool, hint in tools.items() if shutil.which(tool) is None]

# Store friendly monitor names:
display_models = {}

def load_display_models():
    """Maps connectors to friendly monitor names"""
    global display_models
    display_models = {}
    # Get friendly monitor names (ddcutil not required):
    try:
        result = subprocess.run(
            ['ddcutil', 'detect', '--brief'],
            capture_output = True,
            text = True,
            check = True
        )
    except (FileNotFoundError, subprocess.CalledProcessError):
        return
    monitor_info = result.stdout

    # Map connectors to monitor models:
    for block in monitor_info.strip().split('\n\n'):
        connector = None
        model = None

        for line in block.splitlines():
            if 'DRM connector:' in line:
                connector = line.split('card', 1)[-1].split('-', 1)[1].strip()
            elif 'Monitor:' in line:
                model = line.split(':', 1)[1].strip().split(':')[1]

        if connector and model:
            display_models[connector] = model

def get_display_name(monitor, index):
    """Returns a friendly monitor name or a fallback"""
    return display_models.get(monitor.name, f'Display {index}')

def get_display_label(monitor, index):
    """Returns the label that identifies a monitor in the UI"""
    return monitor.name

# Speaker functions:
def _pactl(*args):
    """Runs pactl in English (its text output is translated otherwise) and returns what it printed"""
    result = subprocess.run(
        ['pactl', *args],
        capture_output = True, # Keeps the error text so the popup can show it
        text = True,
        check = True,
        env = {**os.environ, 'LC_ALL': 'C'}
    )
    return result.stdout

def list_audio_devices(kind):
    """Returns the audio devices of `kind` ('sinks' = outputs, 'sources' = inputs) that can be used right now,
    as a list of (ID, friendly name). Hides outputs whose port is unavailable (e.g. an HDMI TV that is off)"""
    try:
        devices = json.loads(_pactl('--format=json', 'list', kind))
    except (subprocess.CalledProcessError, json.JSONDecodeError):
        devices = None # Older pactl without JSON output: fall back to the text version below

    available = []
    if devices is not None:
        for device in devices:
            name = device.get('name', '')
            if kind == 'sources' and device.get('properties', {}).get('device.class') == 'monitor':
                continue # Skip the "monitor" inputs that only record what an output plays
            # A device with ports is only usable if its active port isn't unplugged:
            ports = {port.get('name'): port for port in device.get('ports', [])}
            active = ports.get(device.get('active_port'))
            if active and active.get('availability') == 'not available':
                continue
            available.append((name, device.get('description') or name))
        return available

    # Text version (no availability info, so every device is shown):
    for block in _pactl('list', kind).split('\n\n'):
        name = description = None
        for line in block.splitlines():
            line = line.strip()
            if line.startswith('Name:'):
                name = line.split(':', 1)[1].strip()
            elif line.startswith('Description:'):
                description = line.split(':', 1)[1].strip()
        if name and not (kind == 'sources' and name.endswith('.monitor')):
            available.append((name, description or name))
    return available

def get_audio_devices():
    """Returns available audio outputs and the current default"""
    speaker_options = []
    speaker_map = {}

    for sink_name, friendly_name in list_audio_devices('sinks'):
        # Avoid duplicate names in the UI:
        original_name = friendly_name
        counter = 1
        while friendly_name in speaker_map:
            friendly_name = f'{original_name} ({counter})'
            counter += 1

        speaker_options.append(friendly_name)
        speaker_map[friendly_name] = sink_name

    current_speaker_raw = get_default_speaker()

    current_speaker = next(
        (name for name, sink in speaker_map.items()
         if sink == current_speaker_raw),
         'Unknown'
    )

    return speaker_options, speaker_map, current_speaker

def get_default_speaker():
    """Returns the ID of the current default audio output"""
    return _pactl('get-default-sink').strip()

# Apply changes:
def set_speaker(speaker):
    """Sets the default audio output"""
    # Make sure the speaker is still there (unplugged Bluetooth/USB devices disappear from this list):
    if speaker not in [name for name, _ in list_audio_devices('sinks')]:
        raise DeviceUnavailableError(speaker)

    _pactl('set-default-sink', speaker)

def launch_steam():
    """Launches Steam on Big Picture mode"""
    subprocess.Popen(
        ['steam', 'steam://open/bigpicture'],
        stdout = subprocess.DEVNULL,
        stderr = subprocess.DEVNULL,
        start_new_session = True,
    )

def close_bigPicture():
    """Closes Big Picture"""
    # Skip if Steam isn't running, as to not open it by pressing 'Revert':
    if subprocess.run(['pgrep', '-x', 'steam'], capture_output = True).returncode != 0:
        return
    subprocess.Popen(
        ['steam', 'steam://close/bigpicture'],
        stdout = subprocess.DEVNULL,
        stderr = subprocess.DEVNULL,
        start_new_session = True
    )