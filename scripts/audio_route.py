"""Show which playback devices FL Studio has audio sessions on (no sound).

Usage: uv run --with pycaw python scripts/audio_route.py
"""

import warnings

warnings.filterwarnings("ignore")

import psutil  # noqa: E402
from comtypes import CLSCTX_ALL  # noqa: E402
from pycaw.pycaw import (AudioUtilities, IAudioSessionControl2,  # noqa: E402
                         IAudioSessionManager2)

for dev in AudioUtilities.GetAllDevices():
    if dev.state.value != 1:  # active only
        continue
    try:
        mgr = dev._dev.Activate(IAudioSessionManager2._iid_, CLSCTX_ALL, None)
        mgr = mgr.QueryInterface(IAudioSessionManager2)
        en = mgr.GetSessionEnumerator()
        procs = []
        for i in range(en.GetCount()):
            ctl = en.GetSession(i).QueryInterface(IAudioSessionControl2)
            pid = ctl.GetProcessId()
            if pid:
                try:
                    procs.append(psutil.Process(pid).name())
                except psutil.Error:
                    procs.append(str(pid))
    except Exception as e:  # noqa: BLE001
        procs = [f"? {e}"]
    flag = "  <-- FL Studio" if "FL64.exe" in procs else ""
    print(f"{dev.FriendlyName}: {sorted(set(procs))}{flag}")
