# Game Binds

[![CI](https://github.com/capt-cucumbers/game-binds/actions/workflows/ci.yml/badge.svg)](https://github.com/capt-cucumbers/game-binds/actions/workflows/ci.yml)
[![Python 3.11-3.13](https://img.shields.io/badge/python-3.11--3.13-blue.svg)](https://www.python.org/)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![Platform: Windows | Linux](https://img.shields.io/badge/platform-Windows%20%7C%20Linux-0078D6.svg)](#requirements)

Streamlit web app for browsing, searching, and filtering PC game keybindings and mod remaps stored in YAML files.

## What It Does

- Filter bindings by section, action, or key across games from a clean Streamlit UI.
- Show stock default controls alongside mod-specific remap overrides defined in the same YAML file.
- Builds into a static client-side bundle via stlite/WASM for GitHub Pages hosting with no backend server.

---

## Requirements

**Windows & Linux.** Works on either OS with Python 3.11–3.13 (`setup.bat` / `run.bat` on Windows, `setup.sh` / `run.sh` on Linux).

- [Python](https://www.python.org/) 3.11–3.13 (in `PATH` or configured via `.python-path`)

## Installation

Run `setup.bat` (Windows) or `./setup.sh` (Linux) from the repository root to create `env/` and install dependencies:

```powershell
setup.bat
```

Use `--dev` to also install `pytest` and `ruff`.

## Data Format

No database or `.env` file is needed. Each game's keybinds live in `data/<game>.yaml`:

```yaml
game: Doom Eternal
updated: 2026-08-16

sections:
  combat:
    - action: Fire
      default: M1
    - action: Melee
      default: F

configs:
  - name: Alternate Melee Mod
    sections:
      combat:
        - action: Melee
          remap: M4
```

---

## Usage

Run commands through `run.bat` (Windows) or `./run.sh` (Linux):

```powershell
# Start the local Streamlit app (http://localhost:8501)
.\run.bat web
```

### Live Static Site

Deployed via GitHub Pages using stlite/WASM:
[https://capt-cucumbers.github.io/game-binds/](https://capt-cucumbers.github.io/game-binds/)

## CLI & Dev Checks

| Command | Description |
| :--- | :--- |
| `web` | Start the local Streamlit app at `http://localhost:8501`. |

```powershell
.\env\Scripts\python.exe -m pytest
.\env\Scripts\python.exe -m ruff check .
```
