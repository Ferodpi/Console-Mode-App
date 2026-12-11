# Built-in Python libraries:
import shutil
import subprocess
from collections import namedtuple

# Local modules:
from ..errors import DeviceUnavailableError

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

def get_audio_devices():
    """Returns available audio outputs and the current default"""
    result = subprocess.run(
        ['pactl', 'list', 'short', 'sinks'],
        capture_output = True,
        text = True,
        check = True
    )

    speaker_options = []
    speaker_map = {}

    info = subprocess.run(
    ['pactl', 'list', 'sinks'],
    capture_output = True,
    text = True,
    check = True
    )

    for line in result.stdout.splitlines():
        fields = line.split('\t')
        if len(fields) < 2:
            continue

        sink_name = fields[1]

        # Find the friendly name for this sink:
        friendly_name = sink_name
        for block in info.stdout.split('Sink #')[1:]:
            if any(
                detail.strip() == f'Name: {sink_name}'
                for detail in block.splitlines()
            ):
                for detail in block.splitlines():
                    if detail.strip().startswith('Description:'):
                        friendly_name = detail.split(':', 1)[1].strip()
                        break
                break

        # Avoid duplicate names in the UI:
        original_name = friendly_name
        counter = 1
        while friendly_name in speaker_map:
            friendly_name = f'{original_name} ({counter})'
            counter += 1

        speaker_options.append(friendly_name)
        speaker_map[friendly_name] = sink_name

    default_result = subprocess.run(
        ['pactl', 'get-default-sink'],
        capture_output = True,
        text = True,
        check = True
    )

    current_speaker_raw = default_result.stdout.strip()

    current_speaker = next(
        (name for name, sink in speaker_map.items()
         if sink == current_speaker_raw),
         'Unknown'
    )

    return speaker_options, speaker_map, current_speaker, current_speaker_raw

def get_default_speaker():
    """Returns the ID of the current default audio output"""
    result = subprocess.run(
        ['pactl', 'get-default-sink'],
        capture_output = True,
        text = True,
        check = True
    )
    return result.stdout.strip()

# Apply changes:
def set_speaker(speaker):
    """Sets the default audio output"""
    # Make sure the speaker is still there (unplugged Bluetooth/USB devices disappear from this list):
    sinks = subprocess.run(
        ['pactl', 'list', 'short', 'sinks'],
        capture_output = True,
        text = True,
        check = True
    )
    available = [line.split('\t')[1] for line in sinks.stdout.splitlines() if len(line.split('\t')) > 1]
    if speaker not in available:
        raise DeviceUnavailableError(speaker)

    subprocess.run(
        ['pactl', 'set-default-sink', speaker],
        capture_output = True, # Keeps the error text so the popup can show it
        text = True,
        check = True
    )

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