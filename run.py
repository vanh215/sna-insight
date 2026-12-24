"""Install, build and start the dashboard from source with one command:

    python run.py            # then open http://127.0.0.1:8000

Needs Python 3.11 or newer and Node.js. Everything is installed inside this folder.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENV = ROOT / ".venv"
PYTHON = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def run(*command: str | Path, cwd: Path = ROOT) -> None:
    subprocess.run([str(part) for part in command], cwd=cwd, check=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000)
    port = parser.parse_args().port
    if not PYTHON.exists():
        venv.create(VENV, with_pip=True)
    run(PYTHON, "-m", "pip", "install", "-q", "-e", ".")
    npm = shutil.which("npm")
    if npm is None:
        sys.exit("Node.js (npm) is required to build the dashboard: https://nodejs.org")
    frontend = ROOT / "frontend"
    if not (frontend / "node_modules").is_dir():
        run(npm, "ci", cwd=frontend)
    run(npm, "run", "build", cwd=frontend)
    print(f"\nOpen http://127.0.0.1:{port} (Ctrl+C to stop)\n")
    run(PYTHON, "-m", "uvicorn", "snainsight.api.main:app", "--port", str(port))


if __name__ == "__main__":
    main()
