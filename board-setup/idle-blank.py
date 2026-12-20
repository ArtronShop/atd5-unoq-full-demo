#!/usr/bin/env python3
"""Phone-like screen blanking for the UNO Q panel: dim after --dim seconds without input,
switch the display off after --off seconds, restore on the first touch/key/mouse event.

The panel backlight is a plain GPIO (no PWM), so "dim" lowers the picture brightness (gamma ramp)
instead of the backlight. Off uses DPMS, which makes the panel driver switch the panel off.
There is no screen lock: nothing here asks for a password.

Speed: everything talks to X through ctypes in this one process (no xrandr/xset child processes),
and the idle time is polled every 20 ms while dimmed or off, so a touch is noticed almost at once.
"""
import argparse
import ctypes
import subprocess
import time

POLL_ACTIVE = 0.25   # s between idle checks while the screen is on (only the 60 s/120 s marks matter)
POLL_BLANKED = 0.02  # s between idle checks while dimmed or off (wake latency)
DPMS_ON, DPMS_OFF = 0, 3


class XSSInfo(ctypes.Structure):
    _fields_ = [("window", ctypes.c_ulong), ("state", ctypes.c_int), ("kind", ctypes.c_int),
                ("til_or_since", ctypes.c_ulong), ("idle", ctypes.c_ulong),
                ("event_mask", ctypes.c_ulong)]


class XRRScreenResources(ctypes.Structure):  # only the leading fields we need
    _fields_ = [("timestamp", ctypes.c_ulong), ("config_timestamp", ctypes.c_ulong),
                ("ncrtc", ctypes.c_int), ("crtcs", ctypes.POINTER(ctypes.c_ulong))]


class XRRCrtcGamma(ctypes.Structure):
    _fields_ = [("size", ctypes.c_int), ("red", ctypes.POINTER(ctypes.c_ushort)),
                ("green", ctypes.POINTER(ctypes.c_ushort)), ("blue", ctypes.POINTER(ctypes.c_ushort))]


class X:
    def __init__(self):
        self.x11 = ctypes.CDLL("libX11.so.6")
        self.xss = ctypes.CDLL("libXss.so.1")
        self.xrr = ctypes.CDLL("libXrandr.so.2")
        self.xext = ctypes.CDLL("libXext.so.6")
        x11, xss, xrr, xext = self.x11, self.xss, self.xrr, self.xext
        x11.XOpenDisplay.restype = ctypes.c_void_p
        x11.XOpenDisplay.argtypes = [ctypes.c_char_p]
        x11.XDefaultRootWindow.restype = ctypes.c_ulong
        x11.XDefaultRootWindow.argtypes = [ctypes.c_void_p]
        x11.XFlush.argtypes = [ctypes.c_void_p]
        xss.XScreenSaverAllocInfo.restype = ctypes.POINTER(XSSInfo)
        xss.XScreenSaverQueryInfo.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.POINTER(XSSInfo)]
        xrr.XRRGetScreenResourcesCurrent.restype = ctypes.POINTER(XRRScreenResources)
        xrr.XRRGetScreenResourcesCurrent.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
        xrr.XRRGetCrtcGammaSize.restype = ctypes.c_int
        xrr.XRRGetCrtcGammaSize.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
        xrr.XRRAllocGamma.restype = ctypes.POINTER(XRRCrtcGamma)
        xrr.XRRAllocGamma.argtypes = [ctypes.c_int]
        xrr.XRRSetCrtcGamma.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.POINTER(XRRCrtcGamma)]
        xext.DPMSForceLevel.argtypes = [ctypes.c_void_p, ctypes.c_ushort]

        self.dpy = x11.XOpenDisplay(None)
        if not self.dpy:
            raise SystemExit("cannot open the X display (DISPLAY/XAUTHORITY?)")
        self.root = x11.XDefaultRootWindow(self.dpy)
        self.info = xss.XScreenSaverAllocInfo()
        res = xrr.XRRGetScreenResourcesCurrent(self.dpy, self.root)
        self.crtcs = [res.contents.crtcs[i] for i in range(res.contents.ncrtc)]
        self.gamma = {}
        for crtc in self.crtcs:
            size = xrr.XRRGetCrtcGammaSize(self.dpy, crtc)
            if size > 0:
                self.gamma[crtc] = (size, xrr.XRRAllocGamma(size))

    def idle_seconds(self):
        self.xss.XScreenSaverQueryInfo(self.dpy, self.root, self.info)
        return self.info.contents.idle / 1000.0

    def set_brightness(self, level):
        """Linear gamma ramp scaled by level, the same ramp `xrandr --brightness` writes."""
        for crtc, (size, ramp) in self.gamma.items():
            for i in range(size):
                v = int(i * 65535 / (size - 1) * level)
                ramp.contents.red[i] = ramp.contents.green[i] = ramp.contents.blue[i] = v
            self.xrr.XRRSetCrtcGamma(self.dpy, crtc, ramp)
        self.x11.XFlush(self.dpy)

    def dpms(self, level):
        self.xext.DPMSForceLevel(self.dpy, level)
        self.x11.XFlush(self.dpy)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dim", type=float, default=60, help="seconds idle before dimming")
    ap.add_argument("--off", type=float, default=120, help="seconds idle before the display goes off")
    ap.add_argument("--level", type=float, default=0.3, help="brightness while dimmed (0.1-1.0)")
    args = ap.parse_args()

    x = X()
    if not x.gamma:
        raise SystemExit("no CRTC with a gamma ramp; dimming is not possible")
    # X's own screensaver and DPMS timers are off; this script decides when to blank.
    subprocess.run(["xset", "s", "off", "s", "noblank", "dpms", "0", "0", "0", "+dpms"])

    # Start from a known state even if an earlier instance left the screen dimmed.
    x.dpms(DPMS_ON)
    x.set_brightness(1.0)
    state = "on"
    while True:
        idle = x.idle_seconds()
        if idle >= args.off:
            want = "off"
        elif idle >= args.dim:
            want = "dim"
        else:
            want = "on"
        if want != state:
            if want == "on":
                x.dpms(DPMS_ON)
                x.set_brightness(1.0)
            elif want == "dim":
                x.set_brightness(args.level)
            else:
                x.dpms(DPMS_OFF)
            state = want
        time.sleep(POLL_ACTIVE if state == "on" else POLL_BLANKED)


if __name__ == "__main__":
    main()
