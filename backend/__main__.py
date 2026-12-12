# Prints what the backend sees (run with: python -m backend):
from . import get_audio_devices, get_displays, get_display_name

if __name__ == '__main__':
    print('Displays:')
    monitors = get_displays()
    for index, monitor in enumerate(monitors, start=1):
        print(index, get_display_name(monitor, index), monitor.width, monitor.height)

    print('\nSpeakers:')
    speaker_options, speaker_map, current_speaker, _ = get_audio_devices()
    for index, name in enumerate(speaker_options, start=1):
        marker = ' (current)' if name == current_speaker else ''
        print(index, name + marker, f'[{speaker_map[name]}]')
