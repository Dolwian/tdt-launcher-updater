import platform

UNKNOWN = 0
WINDOWS = 1
LINUX = 2
MACOS = 3
VERSION = platform.system()

def get_os_code():
    system = platform.system().lower()
    if system == "windows":
        return WINDOWS
    if system == "linux":
        return LINUX
    if system == "darwin":
        return MACOS
    return UNKNOWN
