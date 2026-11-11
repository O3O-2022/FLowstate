"""Record FL Studio's window while FLowstate builds a song (for the README GIF).

Only FL's own window is captured (PrintWindow), so other apps on screen never
end up in the recording. Frames go to <out_dir>/frame_00001.png ...

Usage: uv run --with pillow python scripts/record_demo.py <out_dir> [genre] [mood] [seed]
"""

import ctypes
import sys
import threading
import time
from ctypes import wintypes
from pathlib import Path

from PIL import Image

from flowstate import server

out_dir = Path(sys.argv[1])
genre = sys.argv[2] if len(sys.argv) > 2 else "lofi"
mood = sys.argv[3] if len(sys.argv) > 3 else "sad"
seed = int(sys.argv[4]) if len(sys.argv) > 4 else 11
out_dir.mkdir(parents=True, exist_ok=True)

ctypes.windll.shcore.SetProcessDpiAwareness(2)  # real pixels, not scaled
u = ctypes.WinDLL("user32")
g = ctypes.WinDLL("gdi32")
u.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
u.FindWindowW.restype = wintypes.HWND
u.GetWindowDC.restype = wintypes.HDC
u.GetWindowDC.argtypes = [wintypes.HWND]
u.PrintWindow.argtypes = [wintypes.HWND, wintypes.HDC, wintypes.UINT]
u.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
g.CreateCompatibleDC.restype = wintypes.HDC
g.CreateCompatibleDC.argtypes = [wintypes.HDC]
g.CreateCompatibleBitmap.restype = wintypes.HBITMAP
g.CreateCompatibleBitmap.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int]
g.SelectObject.argtypes = [wintypes.HDC, wintypes.HGDIOBJ]
g.GetDIBits.argtypes = [wintypes.HDC, wintypes.HBITMAP, wintypes.UINT, wintypes.UINT,
                        ctypes.c_void_p, ctypes.c_void_p, wintypes.UINT]
g.DeleteObject.argtypes = [wintypes.HGDIOBJ]
g.DeleteDC.argtypes = [wintypes.HDC]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", wintypes.DWORD), ("biWidth", ctypes.c_long),
                ("biHeight", ctypes.c_long), ("biPlanes", wintypes.WORD),
                ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", ctypes.c_long),
                ("biYPelsPerMeter", ctypes.c_long), ("biClrUsed", wintypes.DWORD),
                ("biClrImportant", wintypes.DWORD)]


def grab(hwnd) -> Image.Image:
    r = wintypes.RECT()
    u.GetWindowRect(hwnd, ctypes.byref(r))
    w, h = r.right - r.left, r.bottom - r.top
    wdc = u.GetWindowDC(hwnd)
    mdc = g.CreateCompatibleDC(wdc)
    bmp = g.CreateCompatibleBitmap(wdc, w, h)
    g.SelectObject(mdc, bmp)
    u.PrintWindow(hwnd, mdc, 2)  # PW_RENDERFULLCONTENT
    bih = BITMAPINFOHEADER(ctypes.sizeof(BITMAPINFOHEADER), w, -h, 1, 32, 0, 0, 0, 0, 0, 0)
    buf = ctypes.create_string_buffer(w * h * 4)
    g.GetDIBits(mdc, bmp, 0, h, buf, ctypes.byref(bih), 0)
    g.DeleteObject(bmp)
    g.DeleteDC(mdc)
    u.ReleaseDC(hwnd, wdc)
    return Image.frombuffer("RGB", (w, h), buf, "raw", "BGRX", 0, 1)


stop = threading.Event()
frames = []


def recorder():
    while not stop.is_set():
        hwnd = u.FindWindowW("TFruityLoopsMainForm", None)
        if hwnd:
            frames.append(grab(hwnd))
        time.sleep(0.2)


t = threading.Thread(target=recorder, daemon=True)
t.start()
time.sleep(1.0)
# Demo only: discards whatever project is open. Run it on an empty FL.
result = server.fl_make_song(genre, mood=mood, seed=seed, instruments_mode="template",
                             discard_unsaved=True)
time.sleep(1.5)
stop.set()
t.join()
for i, im in enumerate(frames, 1):
    im.save(out_dir / f"frame_{i:05d}.png")
print(f"{len(frames)} frames -> {out_dir}")
print({k: result[k] for k in ("key", "bpm", "progression", "instruments", "written")})
