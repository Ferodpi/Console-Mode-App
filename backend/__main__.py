# Prints what the backend sees (run with: python -m backend):
from . import get_audio_devices, get_displays, get_display_name

if __name__ == '__main__':
    print('Displays:')
    monitors = get_displays()
    for index, monitor in enumerate(monitors, start=1):
        marker = ' (current)' if monitor.is_primary else ''
        print(index, get_display_name(monitor, index), monitor.width, f'{monitor.height}{marker}')

    print('\nSpeakers:')
    speaker_options, speaker_map, current_speaker, _ = get_audio_devices()
    for index, name in enumerate(speaker_options, start=1):
        marker = ' (current)' if name == current_speaker else ''
        print(index, name, f'[{speaker_map[name]}]{marker}')
