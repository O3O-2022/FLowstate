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

from .client import FROM_FL, TO_FL, _fl_script_dir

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


LOOPMIDI_PORTS_KEY = r"Software\Tobias Erichsen\loopMIDI\Ports"
LOOPMIDI_EXE = Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) \
    / "Tobias Erichsen" / "loopMIDI" / "loopMIDI.exe"
TWO_PORTS = tuple(dict.fromkeys((TO_FL, FROM_FL)))  # one port unless overridden
UNUSED_PORTS = ("FLowstate Out",)  # created by an earlier two-port attempt
LEGACY_PORT_NAME = "loopMIDI Port"


def loopmidi_installed() -> bool:
    try:
        winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Tobias Erichsen\loopMIDI").Close()
        return True
    except OSError:
        return LOOPMIDI_EXE.exists()


def ensure_loopmidi_ports() -> list[str]:
    """Add the FLowstate ports to loopMIDI's saved port list. Returns the
    names that were added (loopMIDI must restart to create them)."""
    added = []
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, LOOPMIDI_PORTS_KEY) as k:
        existing = {winreg.EnumValue(k, i)[0] for i in range(winreg.QueryInfoKey(k)[1])}
        for name in UNUSED_PORTS:
            if name in existing and name not in TWO_PORTS:
                winreg.DeleteValue(k, name)  # gone after loopMIDI's next start
        for name in TWO_PORTS:
            if name not in existing:
                winreg.SetValueEx(k, name, 0, winreg.REG_DWORD, 1)
                added.append(name)
    return added


def restart_loopmidi() -> bool:
    exe = LOOPMIDI_EXE
    out = subprocess.run(["powershell", "-NoProfile", "-Command",
                          "(Get-Process loopMIDI -ErrorAction SilentlyContinue).Path"],
                         capture_output=True, text=True).stdout.strip()
    if out:
        exe = Path(out.splitlines()[0])
        subprocess.run(["taskkill", "/IM", "loopMIDI.exe", "/F"], capture_output=True)
    if not exe.exists():
        return False
    subprocess.Popen([str(exe)])
    import time
    for _ in range(20):
        ins, outs = midi_ports()
        if all(p in ins and p in outs for p in TWO_PORTS):
            return True
        time.sleep(0.5)
    return False


VIRTUAL_PORT_NAME = "FLowstate"
VIRTUAL_PORT_NUMBER = 11
STARTUP_VBS = "FLowstate port.vbs"


def startup_dir() -> Path:
    return Path(os.environ.get("APPDATA", "")) / "Microsoft" / "Windows" / "Start Menu" \
        / "Programs" / "Startup"


def install_port_daemon() -> Path | None:
    """Opt-in: start flowstate-port at every login (so its MIDI port exists
    before FL Studio) and now. Returns the launcher."""
    from . import virtualport
    if not virtualport.available():
        return None
    from .client import DaemonTransport, start_daemon
    try:
        DaemonTransport().close()  # already running
    except OSError:
        start_daemon()
    uv = shutil.which("uv") or "uv"
    vbs = startup_dir() / STARTUP_VBS
    # python -m (not the flowstate-port .exe): works even while an MCP server
    # holds the venv's launchers open
    cmd = f'"{uv}" --directory "{REPO_ROOT}" run --no-sync pythonw -m flowstate.daemon --idle 0'
    vbs.write_text('CreateObject("WScript.Shell").Run "'
                   + cmd.replace('"', '""') + '", 0, False\n', encoding="utf-8")
    return vbs


def remove_autostart() -> bool:
    vbs = startup_dir() / STARTUP_VBS
    if vbs.exists():
        vbs.unlink()
        return True
    return False


def wait_for_daemon(seconds: float = 15.0) -> bool:
    import time

    from .client import DaemonTransport
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        try:
            DaemonTransport().close()
            return True
        except OSError:
            time.sleep(0.5)
    return False


def _set(path: str, values: dict) -> None:
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, path) as k:
        for name, value in values.items():
            # FL stores every device setting as a string; a DWORD here makes
            # FL crash on startup.
            winreg.SetValueEx(k, name, 0, winreg.REG_SZ, str(value))


def configure_midi() -> list[str]:
    """Point FL at the two FLowstate ports (FL must be closed): the bridge
    listens on TO_FL and answers on FROM_FL. A single-port setup from an
    older version is switched off so it cannot echo replies back into FL."""
    done = []
    for ver in fl_registry_versions():
        base = FL_DEVICES_KEY.format(ver=ver)
        # Type -3 marks a script controller; without it FL drops ScriptFolder.
        # FL sends the script's replies to the output with the same name as
        # its input, so that output gets the same port number.
        _set(rf"{base}\MIDI input\{TO_FL}",
             {"ScriptFolder": CONTROLLER_NAME, "Port": MIDI_PORT_NUMBER, "Enabled": 1,
              "Type": -3})
        _set(rf"{base}\MIDI output\{TO_FL}", {"Port": MIDI_PORT_NUMBER})
        # The flowstate-port virtual port: preferred, FL's replies reach only
        # FLowstate. The loopMIDI port above stays as the fallback.
        _set(rf"{base}\MIDI input\{VIRTUAL_PORT_NAME}",
             {"ScriptFolder": CONTROLLER_NAME, "Port": VIRTUAL_PORT_NUMBER, "Enabled": 1,
              "Type": -3})
        _set(rf"{base}\MIDI output\{VIRTUAL_PORT_NAME}", {"Port": VIRTUAL_PORT_NUMBER})
        for name in UNUSED_PORTS:
            for kind, values in (("MIDI input", {"ScriptFolder": "", "Enabled": 0,
                                                 "Port": -1}),
                                 ("MIDI output", {"Port": -1})):
                path = rf"{base}\{kind}\{name}"
                try:
                    winreg.OpenKey(winreg.HKEY_CURRENT_USER, path).Close()
                except OSError:
                    continue
                _set(path, values)
        for kind, values in (("MIDI input", {"ScriptFolder": "", "Enabled": 0,
                                             "Port": -1}),
                             ("MIDI output", {"Port": -1})):
            path = rf"{base}\{kind}\{LEGACY_PORT_NAME}"
            try:
                winreg.OpenKey(winreg.HKEY_CURRENT_USER, path).Close()
            except OSError:
                continue
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as k:
                try:
                    script = winreg.QueryValueEx(k, "ScriptFolder")[0]
                except OSError:
                    script = CONTROLLER_NAME
            if kind == "MIDI output" or script in ("", CONTROLLER_NAME,
                                                   "FL Studio MCP Bridge"):
                _set(path, values)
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
    ap.add_argument("--autostart", action="store_true",
                    help="EXPERIMENTAL: start flowstate-port (FLowstate's own MIDI port) "
                         "at every login. If flowstate-port stops while FL Studio is "
                         "open, FL crashes (Windows MIDI driver), so never end it then.")
    ap.add_argument("--no-autostart", action="store_true",
                    help="stop starting flowstate-port at login")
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
    have_ports = all(p in ins and p in outs for p in TWO_PORTS)
    if not loopmidi_installed():
        todo("loopMIDI is not installed. Install it "
             "(https://www.tobias-erichsen.de/software/loopmidi.html) and run this again.")
    elif fl_running():
        reloaded = reload_running_bridge() if have_ports else None
        if reloaded:
            ok(f"FL Studio is running; bridge reloaded ({reloaded})")
        else:
            todo("FL Studio is running, so the MIDI ports and FL's MIDI settings "
                 "cannot be set up now. Close FL Studio and run this again.")
    else:
        added = ensure_loopmidi_ports()
        if added or not have_ports:
            if restart_loopmidi():
                ok(f"loopMIDI fallback port ready: '{TO_FL}'")
            else:
                todo(f"Could not start loopMIDI with the port '{TO_FL}'. Open "
                     "loopMIDI, add it with +, and run this again.")
        else:
            ok(f"loopMIDI fallback port present: '{TO_FL}'")
        versions = configure_midi()
        if versions:
            ok(f"FL MIDI settings written for {', '.join(versions)}: "
               f"'{VIRTUAL_PORT_NAME}' (port {VIRTUAL_PORT_NUMBER}) and fallback "
               f"'{TO_FL}' (port {MIDI_PORT_NUMBER}) -> {CONTROLLER_NAME}")
        else:
            todo("FL Studio settings not found in the registry; start FL once first.")

    from . import virtualport
    if args.no_autostart and remove_autostart():
        ok("flowstate-port no longer starts at login")
    if args.autostart:
        if not virtualport.available():
            todo("teVirtualMIDI driver not found; FLowstate will use the loopMIDI port.")
        else:
            launcher = install_port_daemon()
            if wait_for_daemon():
                ok(f"flowstate-port running (MIDI port '{VIRTUAL_PORT_NAME}'); starts "
                   f"at login ({launcher}). Restart FL Studio once to use it.")
            else:
                todo("flowstate-port did not start; FLowstate will use the loopMIDI port.")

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
