class DeviceUnavailableError(Exception):
    """Raised when the display or speaker picked in the app can't be found anymore (unplugged, turned off, renamed...)"""

class BigPictureCheckError(Exception):
    """Raised when the app can't tell whether Big Picture is open or where it is (missing tool, failed check...)"""
