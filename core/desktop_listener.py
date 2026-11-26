"""Hold a desktop listener from port selection through server shutdown."""

import socket
import threading
import time

from uvicorn import Server


def reserve_listener(preferred: int = 0, host: str = "127.0.0.1") -> socket.socket:
    candidates = (*range(preferred, min(preferred + 10, 65536)), 0) if preferred else (0,)
    for port in candidates:
        listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            if (exclusive := getattr(socket, "SO_EXCLUSIVEADDRUSE", None)) is not None:
                listener.setsockopt(socket.SOL_SOCKET, exclusive, 1)
            listener.bind((host, port))
            return listener
        except OSError:
            listener.close()
            if port == 0:
                raise
    raise RuntimeError("Could not reserve a REALM desktop listener")


def wait_for_owned_server(server: Server, worker: threading.Thread, timeout: float = 30.0) -> None:
    deadline = time.monotonic() + timeout
    while not server.started:
        if not worker.is_alive() or time.monotonic() >= deadline:
            raise RuntimeError("The REALM desktop server did not start")
        time.sleep(0.1)
