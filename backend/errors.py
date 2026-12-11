class DeviceUnavailableError(Exception):
    """Raised when the display or speaker picked in the app can't be found anymore (unplugged, turned off, renamed...)"""
