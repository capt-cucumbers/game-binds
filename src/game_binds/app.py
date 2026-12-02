import html
import os
from pathlib import Path
from typing import Any

import streamlit as st
import yaml

DATA_DIR = Path(os.environ.get("GAME_BINDS_DATA_DIR") or Path(__file__).resolve().parents[2] / "data")


def _as_str(value: Any, default: str = "") -> str:
    """Coerce YAML scalar values cleanly to str."""
    if value is None:
        return default
    return str(value)


@st.cache_data
def _load_games_cached(mtimes: tuple[tuple[str, float], ...]) -> dict[str, dict[str, Any]]:
    """
    Load all data/*.yaml into {game name: parsed yaml}.
    Args:
        mtimes: (filename, mtime) pairs used so Streamlit invalidates cache on file changes.
    Returns:
        Mapping of game display name to parsed YAML dict.
    """
    games: dict[str, dict[str, Any]] = {}
    for filename, _ in mtimes:
        path = DATA_DIR / filename
        try:
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
        except yaml.YAMLError as e:
            st.warning(f"Skipping {filename}: invalid YAML ({e}).")
            continue

        if not isinstance(data, dict) or "game" not in data:
            st.warning(f"Skipping {filename}: missing top-level 'game' key.")
            continue

        name = _as_str(data.get("game")).strip()
        if not name:
            st.warning(f"Skipping {filename}: empty 'game' name.")
            continue
        if name in games:
            st.warning(f"Duplicate game name '{name}' in {filename}; overwriting earlier entry.")
        games[name] = data
    return games


def load_games() -> dict[str, dict[str, Any]]:
    """Discover data/*.yaml on disk and load them (cache auto-invalidates on file changes)."""
    if not DATA_DIR.is_dir():
        return {}
    paths = sorted(DATA_DIR.glob("*.yaml"))
    mtimes = tuple((p.name, p.stat().st_mtime) for p in paths)
    raw_games = _load_games_cached(mtimes)

    priority = ["General FPS", "General TPS"]
    ordered_keys = [p for p in priority if p in raw_games] + sorted([k for k in raw_games if k not in priority])
    return {k: raw_games[k] for k in ordered_keys}


def _by_action(entries: list[Any] | Any) -> dict[str, dict[str, Any]]:
    """Index a section's bindings by action name."""
    if not isinstance(entries, list):
        return {}
    result: dict[str, dict[str, Any]] = {}
    for b in entries:
        if isinstance(b, dict) and "action" in b and b["action"] is not None:
            action_key = _as_str(b["action"])
            result[action_key] = dict(b)
    return result


def _merge_mod(base: dict[str, Any], mod: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    """
    Overlay a mod profile's delta bindings onto the default profile's sections.
    Mod entries are matched to the default profile by section + action name; matched
    bindings are updated in place (inheriting the base `default`), and any new
    actions/sections are appended.
    """
    merged: dict[str, list[dict[str, Any]]] = {}
    for sec_name, entries in base.items():
        by_action = _by_action(entries)
        mod_entries = mod.get(sec_name)
        if isinstance(mod_entries, list):
            for mod_entry in mod_entries:
                if not isinstance(mod_entry, dict) or "action" not in mod_entry or mod_entry["action"] is None:
                    continue
                action = _as_str(mod_entry["action"])
                overrides = {k: v for k, v in mod_entry.items() if k != "action"}
                if action in by_action:
                    by_action[action] = {**by_action[action], **overrides}
                else:
                    by_action[action] = dict(mod_entry)
        merged[str(sec_name)] = list(by_action.values())
    for sec_name, entries in mod.items():
        sec_key = str(sec_name)
        if sec_key not in merged and isinstance(entries, list):
            merged[sec_key] = [dict(e) for e in entries if isinstance(e, dict)]
    return merged


def get_devices(game: dict[str, Any]) -> list[dict[str, Any]]:
    """Return the list of device entries from a game dict."""
    raw_devices = game.get("devices")
    if isinstance(raw_devices, list):
        devices = [d for d in raw_devices if isinstance(d, dict)]
        if devices:
            return devices
    return [game]


def get_configs(device: dict[str, Any]) -> list[dict[str, Any]]:
    """Return the device's profiles: custom configs if present, or Default profile if none."""
    sections = device.get("sections") if isinstance(device.get("sections"), dict) else {}
    notes = device.get("notes") if isinstance(device.get("notes"), list) else []
    raw_configs = device.get("configs")
    configs: list[dict[str, Any]] = []

    if isinstance(raw_configs, list):
        for i, mod in enumerate(raw_configs, 1):
            if not isinstance(mod, dict):
                continue
            mod_sections = mod.get("sections")
            merged_sections = (
                _merge_mod(sections, mod_sections) if isinstance(mod_sections, dict) else _merge_mod(sections, {})
            )
            mod_notes = mod.get("notes")
            configs.append(
                {
                    "name": _as_str(mod.get("name"), f"Mod {i}") or f"Mod {i}",
                    "sections": merged_sections,
                    "notes": list(mod_notes) if isinstance(mod_notes, list) else list(notes),
                }
            )

    if not configs:
        configs = [{"name": "Default", "sections": _merge_mod(sections, {}), "notes": list(notes)}]

    return configs


def flatten(game: dict[str, Any]) -> list[dict[str, str]]:
    """Flatten a game's sections/bindings into table rows."""
    rows: list[dict[str, str]] = []
    sections = game.get("sections", {})
    if not isinstance(sections, dict):
        return rows
    for sec_name, bindings in sections.items():
        section = _as_str(sec_name).replace("_", " ").title()
        if not isinstance(bindings, list):
            continue
        for b in bindings:
            if not isinstance(b, dict) or "action" not in b or b["action"] is None:
                continue
            rows.append(
                {
                    "Section": section,
                    "Action": _as_str(b["action"]),
                    "Default": _as_str(b.get("default")),
                    "Remap": _as_str(b.get("remap")),
                    "Notes": _as_str(b.get("notes")),
                }
            )
    return rows


def render_table(rows: list[dict[str, Any]]) -> str:
    """Render bindings as an HTML table with section sub-header rows."""
    esc = html.escape
    parts = [
        '<table class="gb-table"><thead>',
        "<tr><th>Action</th><th>Default</th><th>Remap</th><th>Notes</th></tr>",
        "</thead><tbody>",
    ]
    current: str | None = None
    for r in rows:
        section = _as_str(r.get("Section"))
        if section != current:
            current = section
            parts.append(f'<tr class="gb-section"><td colspan="4">{esc(current)}</td></tr>')
        remap_val = _as_str(r.get("Remap"))
        remap = f'<span class="gb-remap">{esc(remap_val)}</span>' if remap_val else '<span class="gb-none">—</span>'
        cls = ' class="gb-changed"' if remap_val else ""
        parts.append(
            f"<tr{cls}>"
            f"<td>{esc(_as_str(r.get('Action')))}</td>"
            f"<td>{esc(_as_str(r.get('Default')))}</td>"
            f"<td>{remap}</td>"
            f"<td>{esc(_as_str(r.get('Notes')))}</td>"
            "</tr>"
        )
    parts.append("</tbody></table>")
    return "".join(parts)


def main() -> None:
    """Render the Streamlit keybinding reference web application."""
    st.set_page_config(page_title="Game Binds", page_icon="🎮", layout="wide")

    st.markdown(
        """<style>
        section[data-testid="stSidebar"] { width: 260px !important; }
        [data-testid="stAppDeployButton"] { display: none; }
        .gb-table { border-collapse: collapse; width: 100%; margin-bottom: 1.5rem; }
        .gb-table th, .gb-table td { text-align: left; padding: .35rem .6rem;
            border-bottom: 1px solid rgba(128,128,128,.25); vertical-align: top; }
        .gb-table th { border-bottom: 2px solid rgba(128,128,128,.45); }
        .gb-table .gb-section td { background: rgba(128,128,128,.18);
            font-weight: 700; border-bottom: 1px solid rgba(128,128,128,.35); }
        .gb-table tr.gb-changed { font-weight: 700; background: rgba(255, 152, 0, 0.08); }
        .gb-table tr.gb-changed td:first-child { box-shadow: inset 3px 0 0 #ff9800; }
        .gb-table .gb-remap { color: #ff9800; font-weight: 700; }
        .gb-none { color: rgba(128,128,128,.6); }
        </style>""",
        unsafe_allow_html=True,
    )

    games = load_games()
    if not games:
        st.warning("No YAML files in data/ yet.")
        st.stop()

    with st.sidebar:
        selected = st.selectbox("Game", list(games))
        devices = get_devices(games[selected])
        device_labels = [_as_str(d.get("name"), f"Device {i}") or f"Device {i}" for i, d in enumerate(devices, 1)]
        selected_device = st.selectbox("Device", device_labels)
        device = next(
            (d for d, label in zip(devices, device_labels, strict=True) if label == selected_device),
            devices[0],
        )
        configs = get_configs(device)
        cfg_name = st.selectbox("Config", [c["name"] for c in configs])
        cfg = next(c for c in configs if c["name"] == cfg_name)
        section_names = [_as_str(s).replace("_", " ").title() for s in cfg["sections"]]
        section_filter = st.multiselect("Sections", section_names)
        search = st.text_input("Search", placeholder="e.g. Chainsaw, Melee, M4, Combat").strip()

    rows = flatten(cfg)

    if search:
        q = search.lower()
        rows = [
            r
            for r in rows
            if any(q in _as_str(r.get(field)).lower() for field in ("Section", "Action", "Default", "Remap", "Notes"))
        ]
    if section_filter:
        rows = [r for r in rows if r["Section"] in section_filter]

    st.title(selected, anchor=False)
    updated = _as_str(games[selected].get("updated"))
    caption_parts = [cfg["name"]]
    if updated:
        caption_parts.append(f"Updated {updated}")
    st.caption(" · ".join(caption_parts))

    if rows:
        st.markdown(render_table(rows), unsafe_allow_html=True)
    else:
        st.info("No bindings match the current filters.")

    notes = cfg.get("notes", [])
    if notes:
        st.subheader("Notes", anchor=False)
        for note in notes:
            safe_note = html.escape(_as_str(note), quote=False)
            if safe_note:
                st.markdown(f"- {safe_note}")


if __name__ == "__main__":
    main()
