import argparse
import logging
import sys
from getpass import getpass

from .engine import Stop, Tasks
from .google import Google, Session, enroll, forget, probe
from .server import approve, server


def main():
    logging.disable(logging.CRITICAL)
    parser = argparse.ArgumentParser(prog="python -m taskbridge")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("probe", help="Public metadata only")
    commands.add_parser("demo", help="Offline synthetic reader")
    for name in ("login", "forget", "serve", "check"):
        cmd = commands.add_parser(name)
        cmd.add_argument("--writer", action="store_true", help="Select separate writer grant")
        if name == "login":
            cmd.add_argument("client_file")
        if name == "serve":
            cmd.add_argument("--zone", default="America/Los_Angeles")
    a = parser.parse_args()
    if a.command == "demo":
        from .demo import demo

        return server(Tasks(demo)).run()
    if a.command == "probe":
        probe()
        print("Google discovery verified. No account connected by this probe.")
        return
    if sys.platform != "darwin":
        raise Stop("Live adapter requires macOS Keychain.")
    if a.command in ("login", "forget"):
        if not sys.stdin.isatty():
            raise Stop("Use a private interactive terminal.")
        if a.command == "login":
            email = getpass("Expected Google email (hidden): ").strip()
            if "@" not in email:
                raise Stop("Email required.")
            enroll(a.client_file, email, a.writer)
            print("Verified grant saved in Keychain.")
        elif input("Stop all clients and revoke Google access first. Type FORGET: ") == "FORGET":
            forget(a.writer)
            print("Local grant removed.")
        return
    google = Google(Session(a.writer))
    if a.command == "check":
        print("Verified account and read %d lists." % len(Tasks(google).lists()))
        return
    if a.writer:
        import fcntl
        import os
        import tempfile
        from pathlib import Path

        path = Path(tempfile.gettempdir()) / f"taskbridge-{os.getuid()}.lock"
        fd = os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    server(Tasks(google, approve if a.writer else None, a.zone)).run()


if __name__ == "__main__":
    try:
        main()
    except Stop as exc:
        sys.exit(str(exc))
    except Exception:
        sys.exit("Stopped safely. Check setup, connectivity, profile and writer lock.")
