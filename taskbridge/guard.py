"""Single local writer. The two files contain no user or task data."""

import fcntl
import os
from pathlib import Path

from .engine import Stop


class Guard:
    def __init__(self, root=None):
        root = root or Path.home() / "Library" / "Application Support" / "Taskbridge"
        root.mkdir(mode=0o700, parents=True, exist_ok=True)
        if root.is_symlink() or root.stat().st_uid != os.getuid() or root.stat().st_mode & 0o077:
            raise Stop("Writer needs a private state directory.")
        self.marker = root / "pending"
        self.file = os.fdopen(
            os.open(root / "writer.lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600), "r+"
        )
        try:
            fcntl.flock(self.file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            self.file.close()
            raise Stop("Another writer is running.") from None

    def check(self):
        if self.marker.exists():
            raise Stop("Writes paused. Verify in Google Tasks, stop writer and reconcile.")

    def start(self):
        with self.marker.open("xb") as f:
            os.fsync(f.fileno())

    def finish(self):
        self.marker.unlink()
