#!/bin/bash
# Installer for UNO Q USB-C host mode (one file, run on the board as root).
#
# Installs:
#   /usr/local/sbin/unoq-usb-host-mode                 the script (Python 3)
#   /etc/systemd/system/unoq-usb-host-mode.service      runs the script once at every boot
#
# At boot: if VOL_DOWN on the JCTL header is jumpered to GND, adbd is stopped and disabled and
# the USB-C port is switched to host mode. Without the jumper the port stays in device mode
# (adbd is enabled again if an earlier boot disabled it).
#
# Usage:
#   sudo bash install-usb-host-mode.sh               install and enable (takes effect at next boot)
#   sudo bash install-usb-host-mode.sh --now         install, enable and run it right away
#   sudo bash install-usb-host-mode.sh --uninstall   back to device mode + adbd, remove everything
set -euo pipefail

SCRIPT=/usr/local/sbin/unoq-usb-host-mode
UNIT=/etc/systemd/system/unoq-usb-host-mode.service

[ "$(id -u)" = 0 ] || { echo "Run as root: sudo bash $0 $*"; exit 1; }
[ -e /sys/class/usb_role/4e00000.usb-role-switch/role ] || {
  echo "No USB role switch at /sys/class/usb_role/4e00000.usb-role-switch: is this an UNO Q?"; exit 1; }
command -v python3 >/dev/null || { echo "python3 is required"; exit 1; }

if [ "${1:-}" = "--uninstall" ]; then
  # Put the port back in device mode and re-enable adbd before the script is removed.
  [ -x "$SCRIPT" ] && "$SCRIPT" --device || true
  systemctl disable unoq-usb-host-mode.service 2>/dev/null || true
  rm -f "$SCRIPT" "$UNIT"
  systemctl daemon-reload
  echo "Removed. USB-C is in device mode and adbd is enabled."
  exit 0
fi

install -d /usr/local/sbin
cat > "$SCRIPT" <<'UNOQ_PY_EOF'
#!/usr/bin/python3
"""Put the UNO Q USB-C port into host mode at boot when VOL_DOWN (JCTL) is jumpered to GND.

Arduino's own images do this with an OS script; this board's image does not have one, and the
USB-C controller driver (anx7625) that would normally switch the role does not load here.

  unoq-usb-host-mode           jumper set   -> stop and disable adbd, switch the port to host
                               jumper unset -> device mode; re-enable and start adbd if needed
  unoq-usb-host-mode --host    switch to host without looking at the jumper
  unoq-usb-host-mode --device  switch back to device mode, enable and start adbd again

Run as root (the systemd service does that). Messages go to the journal:
  journalctl -u unoq-usb-host-mode
"""
import array
import fcntl
import glob
import os
import subprocess
import sys
import time

ROLE_FILE = "/sys/class/usb_role/4e00000.usb-role-switch/role"
KEY_VOLUMEDOWN = 114          # linux/input-event-codes.h
EVIOCGKEY_96 = 0x80604518     # _IOR('E', 0x18, 96 bytes): read which keys are held down now
WAIT_SECONDS = 15             # how long to wait for gpio-keys and the role switch to appear


def log(msg):
    print(msg, flush=True)


def wait_for(what, find):
    """Call find() until it returns something, for at most WAIT_SECONDS."""
    deadline = time.monotonic() + WAIT_SECONDS
    while True:
        found = find()
        if found:
            return found
        if time.monotonic() > deadline:
            log(f"gave up waiting for {what}")
            return None
        time.sleep(0.5)


def gpio_keys_event():
    """/dev/input/eventN of the gpio-keys device (VOL_UP / VOL_DOWN), or None."""
    for name_file in glob.glob("/sys/class/input/event*/device/name"):
        with open(name_file) as f:
            if f.read().strip() == "gpio-keys":
                return "/dev/input/" + name_file.split("/")[4]
    return None


def vol_down_held(event_dev):
    """True when the VOL_DOWN line is low (jumper to GND). gpio-keys owns the GPIO, so the
    line cannot be read with gpioget; the input device reports its state instead."""
    keys = array.array("B", [0] * 96)
    with open(event_dev, "rb") as f:
        fcntl.ioctl(f, EVIOCGKEY_96, keys)
    return bool(keys[KEY_VOLUMEDOWN // 8] & (1 << (KEY_VOLUMEDOWN % 8)))


def read_role():
    with open(ROLE_FILE) as f:
        return f.read().strip()


def write_role(role):
    with open(ROLE_FILE, "w") as f:
        f.write(role)
    log(f"USB role is now: {read_role()}")


def systemctl(*args):
    r = subprocess.run(["systemctl", *args], capture_output=True, text=True)
    if r.returncode != 0:
        log(f"systemctl {' '.join(args)} returned {r.returncode}: {r.stderr.strip()}")


def adbd_enabled():
    r = subprocess.run(["systemctl", "is-enabled", "adbd.service"], capture_output=True, text=True)
    return r.stdout.strip() == "enabled"


def to_host():
    # adbd waits on the device-side controller; take it down first so it does not get stuck
    # when that controller disappears. A manual stop does not trigger adbd's Restart=always.
    # During boot adbd may still be waiting for the network: the stop then cancels that start.
    systemctl("stop", "adbd.service")
    # Disable it too, so next boots do not start it at all (and nothing waits for it).
    if adbd_enabled():
        systemctl("disable", "adbd.service")
        log("adbd.service disabled")
    write_role("host")


def to_device():
    write_role("device")
    # adbd's start-up script needs the device-side controller, so start it after the switch.
    # --no-block: adbd waits for the network; do not hold up the boot for it.
    if not adbd_enabled():
        systemctl("enable", "adbd.service")
        log("adbd.service enabled")
    systemctl("start", "--no-block", "adbd.service")


def main():
    if os.geteuid() != 0:
        sys.exit("run as root")
    if not wait_for(ROLE_FILE, lambda: os.path.exists(ROLE_FILE)):
        sys.exit(1)
    log(f"USB role at start: {read_role()}")

    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    if arg == "--host":
        to_host()
    elif arg == "--device":
        to_device()
    elif arg == "":
        dev = wait_for("gpio-keys input device", gpio_keys_event)
        if dev is None:
            sys.exit(1)
        if vol_down_held(dev):
            log(f"VOL_DOWN is jumpered to GND ({dev}): switching to host mode")
            to_host()
        else:
            log("VOL_DOWN is not jumpered: device mode with ADB")
            # The jumper may have been removed after an earlier boot disabled adbd.
            if read_role() != "device" or not adbd_enabled():
                to_device()
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
UNOQ_PY_EOF
chmod 755 "$SCRIPT"

cat > "$UNIT" <<'UNOQ_UNIT_EOF'
[Unit]
Description=UNO Q: USB-C host mode when VOL_DOWN (JCTL) is jumpered to GND
# Not ordered after adbd.service on purpose: adbd waits for the network, which would delay host
# mode. The script stops and disables adbd itself. Waiting for udev lets the USB role switch and
# the gpio-keys input device appear; the script also waits up to 15 s for them.
After=systemd-udevd.service

[Service]
Type=oneshot
# No argument: follow the VOL_DOWN jumper. Use "--host" to always switch to host.
ExecStart=/usr/local/sbin/unoq-usb-host-mode
# Keep the unit "active" after the script ends, so `systemctl status` shows what it did.
RemainAfterExit=yes

[Install]
WantedBy=multi-user.target
UNOQ_UNIT_EOF
chmod 644 "$UNIT"

systemctl daemon-reload
systemctl enable unoq-usb-host-mode.service
echo "Installed $SCRIPT and $UNIT (enabled at boot)."

if [ "${1:-}" = "--now" ]; then
  systemctl restart unoq-usb-host-mode.service
  journalctl -u unoq-usb-host-mode -b --no-pager | tail -n 5
else
  echo "Reboot to apply, or run now: sudo systemctl start unoq-usb-host-mode"
fi
