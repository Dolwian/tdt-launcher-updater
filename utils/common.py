from utils.config import SERVER
def has_internet_connection():
    import socket
    try:
        socket.create_connection((SERVER, 443), timeout=2)
        return True
    except OSError:
        return False