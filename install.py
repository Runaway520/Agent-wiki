"""Install the local toolkit in a project venv and verify it. Never starts services."""
import os
import subprocess
import sys
import venv
from pathlib import Path


def main():
    if sys.version_info < (3, 10):
        sys.exit("Use Python 3.10+")
    os.chdir(Path(__file__).resolve().parent)
    root = Path(".venv")
    if root.is_symlink():
        sys.exit("Refusing a symlinked environment")
    python = root / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not root.exists():
        venv.create(root, with_pip=True)
    if not (root / "pyvenv.cfg").is_file() or not python.is_file():
        sys.exit("Existing .venv is incomplete. Use a clean checkout.")
    for args in (["-m", "pip", "install", "--disable-pip-version-check", "--no-cache-dir", "-r", "requirements-server.txt"],
                 ["-m", "pip", "check"], ["-m", "unittest", "-v"], ["try_wiki.py"]):
        subprocess.run([str(python), *args], check=True)


if __name__ == "__main__":
    main()
