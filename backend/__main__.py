from . import get_displays, get_display_name

if __name__ == '__main__':
    monitors = get_displays()
    for index, monitor in enumerate(monitors, start=1):
        print(index, get_display_name(monitor, index), monitor.width, monitor.height)