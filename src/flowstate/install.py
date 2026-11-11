"""flowstate-setup: everything FLowstate needs, in one command.

1. Copies the bridge script into FL Studio's user Hardware folder and the
   piano roll script into "Piano roll scripts".
2. Points FL Studio's loopMIDI input/output at the bridge (port 10). FL keeps
   these settings in the registry and overwrites them on exit, so this step
   only runs while FL Studio is closed.
3. Installs the Claude skill (~/.claude/skills/flowstate).
4. With --register, adds the MCP server to Claude Code (~/.claude.json) and
   Claude Desktop (claude_desktop_config.json).
5. If FL Studio is running with the bridge, hot-reloads it.
"""

from __future__ import annotations

import argparse
import ctypes
import json
import os
import shutil
import subprocess
import sys
import winreg
from ctypes import wintypes
from pathlib import Path

from .client import _fl_script_dir

SCRIPT_FILES = ("device_FLowstate.py", "flmcp_bridge.py", "flmcp_protocol.py",
                "flmcp_core.py", "flmcp_p1.py")
FOLDER_NAME = "FLowstate"
CONTROLLER_NAME = "FLowstate"  # '# name=' in device_FLowstate.py
OLD_FOLDERS = ("FLStudioMCP",)
OLD_PIANOROLL_SCRIPTS = ("Claude MCP.pyscript", "Claude MCP probe.pyscript")
MIDI_PORT_NUMBER = 10
FL_DEVICES_KEY = r"Software\Image-Line\FL Studio {ver}\Devices"
REPO_ROOT = Path(__file__).resolve().parents[2]


def documents_dir() -> Path:
    """The real Documents folder (handles OneDrive and localized names)."""
    if sys.platform == "win32":
        # FOLDERID_Documents = {FDD39AD0-238F-46AF-ADB4-6C85480369C7}
        guid = (ctypes.c_byte * 16).from_buffer_copy(
            bytes.fromhex("D09AD3FD8F23AF46ADB46C85480369C7"))
        path_ptr = ctypes.c_wchar_p()
        shell32 = ctypes.windll.shell32
        shell32.SHGetKnownFolderPath.argtypes = [
            ctypes.c_void_p, wintypes.DWORD, wintypes.HANDLE,
            ctypes.POINTER(ctypes.c_wchar_p)]
        if shell32.SHGetKnownFolderPath(ctypes.byref(guid), 0, None,
                                        ctypes.byref(path_ptr)) == 0:
            result = Path(path_ptr.value)
            ctypes.windll.ole32.CoTaskMemFree(path_ptr)
            return result
    return Path.home() / "Documents"


def hardware_dir() -> Path:
    return documents_dir() / "Image-Line" / "FL Studio" / "Settings" / "Hardware"


def fl_running() -> bool:
    out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq FL64.exe", "/NH"],
                         capture_output=True, text=True).stdout
    return "FL64.exe" in out


def fl_registry_versions() -> list[str]:
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Image-Line") as k:
            names = [winreg.EnumKey(k, i) for i in range(winreg.QueryInfoKey(k)[0])]
    except OSError:
        return []
    return [n.removeprefix("FL Studio ") for n in names if n.startswith("FL Studio ")]


def midi_ports() -> tuple[list[str], list[str]]:
    import rtmidi
    strip = lambda n: n.rsplit(" ", 1)[0]  # rtmidi appends an index  # noqa: E731
    return ([strip(p) for p in rtmidi.MidiIn().get_ports()],
            [strip(p) for p in rtmidi.MidiOut().get_ports()])


def configure_midi(port_name: str) -> list[str]:
    """Write FL's MIDI settings for the loopMIDI port (FL must be closed)."""
    done = []
    for ver in fl_registry_versions():
        base = FL_DEVICES_KEY.format(ver=ver)
        for kind, values in (
                ("MIDI input", {"ScriptFolder": CONTROLLER_NAME, "Port": MIDI_PORT_NUMBER,
                                "Enabled": 1}),
                ("MIDI output", {"Port": MIDI_PORT_NUMBER})):
            path = rf"{base}\{kind}\{port_name}"
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, path) as k:
                for name, value in values.items():
                    # FL stores every device setting as a string; a DWORD
                    # here makes FL crash on startup.
                    winreg.SetValueEx(k, name, 0, winreg.REG_SZ, str(value))
        done.append(f"FL Studio {ver}")
    return done


def install_skill() -> Path | None:
    src = REPO_ROOT / "skills" / "flowstate"
    if not src.exists():
        return None
    dest = Path.home() / ".claude" / "skills" / "flowstate"
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(src, dest)
    return dest


def server_entry() -> dict:
    uv = shutil.which("uv") or "uv"
    return {"type": "stdio", "command": uv,
            "args": ["--directory", str(REPO_ROOT), "run", "flowstate"],
            "env": {"FLOWSTATE_HEADPHONES_ONLY": "1"}}


def register_clients() -> list[str]:
    done = []
    entry = server_entry()
    cc = Path.home() / ".claude.json"
    if cc.exists():
        data = json.loads(cc.read_text(encoding="utf-8"))
        data.setdefault("mcpServers", {})
        data["mcpServers"].pop("flstudio", None)
        data["mcpServers"]["flowstate"] = entry
        cc.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        done.append(f"Claude Code ({cc})")
    desktop = Path(os.environ.get("APPDATA", "")) / "Claude" / "claude_desktop_config.json"
    if desktop.parent.exists():
        data = json.loads(desktop.read_text(encoding="utf-8")) if desktop.exists() else {}
        data.setdefault("mcpServers", {})["flowstate"] = {
            k: v for k, v in entry.items() if k != "type"}
        desktop.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        done.append(f"Claude Desktop ({desktop})")
    return done


def reload_running_bridge() -> str | None:
    import time

    from .client import FLBridgeError, FLClient

    c = FLClient(timeout=2)
    try:
        before = c.call("ping")["bridge_version"]
        c.call("bridge.reload")
    except Exception:  # noqa: BLE001 - FL not running / old bridge / no port
        return None
    for _ in range(20):
        try:
            after = c.call("ping")["bridge_version"]
            return f"{before} -> {after}"
        except FLBridgeError:
            time.sleep(0.25)
    return "reload sent, no answer yet"


def main() -> None:
    ap = argparse.ArgumentParser(prog="flowstate-setup", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--register", action="store_true",
                    help="add FLowstate to Claude Code and Claude Desktop")
    ap.add_argument("--port", default="loopMIDI Port",
                    help="loopMIDI port name (default: 'loopMIDI Port')")
    args = ap.parse_args()

    def ok(msg):
        print(f"  [ok] {msg}")

    def todo(msg):
        print(f"  [!!] {msg}")

    print("FLowstate setup")
    hw = hardware_dir()
    if not hw.exists():
        sys.exit(f"FL Studio user folder not found: {hw}\n"
                 "Start FL Studio once, then run this again.")
    dest = hw / FOLDER_NAME
    dest.mkdir(exist_ok=True)
    src = _fl_script_dir()
    for name in SCRIPT_FILES:
        shutil.copy2(src / name, dest / name)
    for old in OLD_FOLDERS:
        shutil.rmtree(hw / old, ignore_errors=True)
    ok(f"bridge script -> {dest}")

    from .pianoroll import install_scripts, pianoroll_dir
    for old in OLD_PIANOROLL_SCRIPTS:
        (pianoroll_dir() / old).unlink(missing_ok=True)
    for f in install_scripts():
        ok(f"piano roll script -> {f}")

    ins, outs = midi_ports()
    if args.port not in ins or args.port not in outs:
        todo(f"MIDI port '{args.port}' not found. Install loopMIDI "
             "(https://www.tobias-erichsen.de/software/loopmidi.html), "
             "click + to create a port, keep loopMIDI running, and run this again.")
    elif fl_running():
        reloaded = reload_running_bridge()
        if reloaded:
            ok(f"FL Studio is running; bridge reloaded ({reloaded})")
        else:
            todo("FL Studio is running, so its MIDI settings cannot be changed now. "
                 "Close FL Studio and run this again (or set them by hand: "
                 f"Options > MIDI settings, input '{args.port}' -> controller "
                 f"'{CONTROLLER_NAME}', port {MIDI_PORT_NUMBER}; output '{args.port}' "
                 f"-> port {MIDI_PORT_NUMBER}).")
    else:
        versions = configure_midi(args.port)
        if versions:
            ok(f"MIDI settings written for {', '.join(versions)} "
               f"('{args.port}', port {MIDI_PORT_NUMBER})")
        else:
            todo("FL Studio settings not found in the registry; start FL once first.")

    skill = install_skill()
    if skill:
        ok(f"Claude skill -> {skill}")
    if args.register:
        for where in register_clients():
            ok(f"MCP server registered in {where}")
    else:
        print("  [..] run with --register to add FLowstate to Claude Code / Desktop")
    print("Done. Open FL Studio, then ask Claude: \"make me a sad lofi song\".")


if __name__ == "__main__":
    main()
