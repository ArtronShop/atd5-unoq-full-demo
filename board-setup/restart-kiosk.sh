#!/bin/sh
# ปิด Chromium โหมด kiosk แล้วเปิดใหม่ตามบรรทัด Exec ของ ~/.config/autostart/kiosk.desktop
# ใช้ได้ทั้งจาก SSH, adb หรือเทอร์มินัลบนบอร์ด (ต้องมีหน้าจอ X ทำงานอยู่)
#
# สำคัญ: ต้องส่งตัวแปรสภาพแวดล้อมของ session จอภาพให้ Chromium (XDG_RUNTIME_DIR, DBUS_SESSION_BUS_ADDRESS)
# ถ้าไม่มี Chromium จะต่อ PipeWire ไม่ได้ แล้วหันไปเปิดการ์ดเสียงตรงๆ (ALSA) ผลคือเล่นเสียงและเปิดไมค์ไม่ได้
# (ตรวจพบบนบอร์ดจริง 22 ธ.ค. 2026: เปิด Chromium จาก adb shell เปล่าๆ ได้ NotReadableError ที่ getUserMedia)
set -eu

DESKTOP="$HOME/.config/autostart/kiosk.desktop"
[ -f "$DESKTOP" ] || { echo "ไม่พบ $DESKTOP (ยังไม่ได้ติดตั้ง kiosk)" >&2; exit 1; }
EXEC_LINE="$(grep -m1 '^Exec=' "$DESKTOP" | cut -d= -f2-)"

# ยืมตัวแปรจากโปรเซสของ session XFCE ที่ล็อกอินอยู่ (ถ้าไม่เจอ ใช้ค่ามาตรฐานของ systemd)
SESSION_PID="$(pgrep -u "$(id -u)" -x xfce4-session | head -1 || true)"
env_of() { [ -n "$SESSION_PID" ] && tr '\0' '\n' < "/proc/$SESSION_PID/environ" | sed -n "s/^$1=//p" | head -1 || true; }
RUNTIME="$(env_of XDG_RUNTIME_DIR)";  RUNTIME="${RUNTIME:-/run/user/$(id -u)}"
BUS="$(env_of DBUS_SESSION_BUS_ADDRESS)"; BUS="${BUS:-unix:path=$RUNTIME/bus}"
DISP="$(env_of DISPLAY)";             DISP="${DISP:-:0}"
XAUTH="$(env_of XAUTHORITY)";         XAUTH="${XAUTH:-$HOME/.Xauthority}"

# pattern ขึ้นต้นด้วย ^ เพื่อไม่ไปตรงกับ shell ที่เรียกสคริปต์นี้
pkill -u "$(id -u)" -f '^/usr/lib/chromium/chromium .*--kiosk' 2>/dev/null || true
sleep 2
DISPLAY="$DISP" XAUTHORITY="$XAUTH" XDG_RUNTIME_DIR="$RUNTIME" DBUS_SESSION_BUS_ADDRESS="$BUS" \
	setsid nohup sh -c "$EXEC_LINE" >/dev/null 2>&1 </dev/null &
echo "สั่งเปิด kiosk ใหม่แล้ว"
