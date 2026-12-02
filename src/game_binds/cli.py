import subprocess
import sys
from pathlib import Path

APP_PATH: Path = Path(__file__).resolve().with_name("app.py")


def main() -> int:
    """Launch the Game Binds Streamlit application."""
    cmd = [sys.executable, "-m", "streamlit", "run", str(APP_PATH), *sys.argv[1:]]
    return subprocess.run(cmd, check=False).returncode


if __name__ == "__main__":
    raise SystemExit(main())
