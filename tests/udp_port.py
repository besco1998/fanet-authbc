"""Wait until a receiver started as another process has opened its UDP port.

A fixed sleep before sending is a race: on a busy machine the receiver's interpreter can take longer
to start than the sleep, and every frame is sent before anyone listens. That is how
`test_without_the_option_no_file_and_the_same_record` received 0 of 3 frames on 2026-12-20, with the
test suite running in parallel. `bcast_rx.py` sets its socket options before it binds, so a bound
port is a receiver that is ready.
"""
from __future__ import annotations

import subprocess
import time
from pathlib import Path

PROC_UDP = Path("/proc/net/udp")


def is_bound(port: int) -> bool:
    """Whether some process holds the IPv4 UDP port, read from the kernel's table."""
    rows = PROC_UDP.read_text().splitlines()[1:]
    return any(int(row.split()[1].split(":")[1], 16) == port for row in rows)


def wait_until_bound(port: int, receiver: subprocess.Popen[bytes], timeout_s: float = 30.0) -> None:
    """Return once the port is bound; stop the test if the receiver exits or never opens it."""
    deadline = time.monotonic() + timeout_s
    while not is_bound(port):
        if receiver.poll() is not None:
            raise RuntimeError(f"the receiver exited with {receiver.returncode} before it listened")
        if time.monotonic() > deadline:
            raise TimeoutError(f"nothing listened on port {port} within {timeout_s} s")
        time.sleep(0.01)
