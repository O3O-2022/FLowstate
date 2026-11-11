# name=FLowstate
#
# FL Studio MIDI controller script that exposes FL Studio to Claude (MCP).
# Requests arrive as SysEx on this script's MIDI input; responses go out
# through the MIDI output that has the same port number. All real work lives
# in the flmcp_* modules so they can be tested outside FL Studio and
# hot-reloaded (method "bridge.reload") without touching FL's UI.
# Keep this file small and stable: it is the one part that cannot reload.
# Messages appear in VIEW > Script output.

import sys
import traceback


def _log(msg):
    print("[FLowstate] " + msg)


_bridge = None


def _load(reload=False):
    global _bridge
    try:
        if reload:
            import importlib
            names = [n for n in sys.modules if n.startswith("flmcp_")]
            # core first (handler registry), bridge last (imports the rest)
            names.sort(key=lambda n: (n != "flmcp_core", n == "flmcp_bridge", n))
            for n in names:
                importlib.reload(sys.modules[n])
        import flmcp_bridge
        flmcp_bridge.set_logger(_log)
        old = _bridge
        _bridge = flmcp_bridge.Bridge(send=old.send if old is not None else None)
        return True
    except Exception:
        _log("load failed:\n" + traceback.format_exc())
        return False


_load()


def OnInit():
    if _bridge is not None:
        try:
            _bridge.start()
        except Exception:
            _log("start failed:\n" + traceback.format_exc())


def OnDeInit():
    if _bridge is not None:
        _bridge.stop()


def OnSysEx(event):
    if _bridge is None:
        return
    try:
        if _bridge.on_sysex(event.sysex):
            event.handled = True
    except Exception:
        _log("request failed:\n" + traceback.format_exc())
        event.handled = True
    if getattr(_bridge, "reload_requested", False):
        _bridge.reload_requested = False
        if _load(reload=True):
            _bridge.start()
