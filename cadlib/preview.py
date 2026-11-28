"""Preview helper: send to ocp_viewer if it is running, otherwise do nothing.

Lets design scripts call ``show()`` unconditionally and still run quietly in
CI or when the viewer is not started.
"""

import os
import socket

HOST = os.environ.get("OCP_HOST", "127.0.0.1")
PORT = int(os.environ.get("OCP_PORT", "3939"))


def viewer_running() -> bool:
    try:
        with socket.create_connection((HOST, PORT), timeout=0.2):
            return True
    except OSError:
        return False


def show(*objs, **kwargs) -> None:
    if not viewer_running():
        return
    from ocp_viewer import show as _show

    _show(*objs, port=PORT, **kwargs)
