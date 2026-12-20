#!/bin/sh
# เปิดเซิร์ฟเวอร์ ATD5 บนบอร์ดในพื้นหลัง  ใช้: ./run.sh   (เปลี่ยนพอร์ต: PORT=7001 ./run.sh)
cd "$(dirname "$0")" || exit 1
PORT="${PORT:-7000}"
PIDFILE="/tmp/atd5-server-$PORT.pid"

if [ -f "$PIDFILE" ] && kill -0 "$(cat "$PIDFILE")" 2>/dev/null; then
	echo "เปิดอยู่แล้ว (pid $(cat "$PIDFILE")) พอร์ต $PORT"
	exit 0
fi
if ss -ltn 2>/dev/null | grep -q ":$PORT "; then
	echo "พอร์ต $PORT ถูกโปรแกรมอื่นใช้อยู่ ไม่เปิดซ้ำ" >&2
	exit 1
fi

# XDG_RUNTIME_DIR ให้ bluetoothctl/wpctl คุยกับ session ของผู้ใช้ได้เมื่อเริ่มจาก adb/ssh
export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
nohup python3 server/app.py --port "$PORT" --web web >"/tmp/atd5-server-$PORT.log" 2>&1 &
echo $! >"$PIDFILE"
sleep 1
if kill -0 "$(cat "$PIDFILE")" 2>/dev/null; then
	echo "เปิดแล้ว http://localhost:$PORT (pid $(cat "$PIDFILE"), log /tmp/atd5-server-$PORT.log)"
else
	echo "เปิดไม่สำเร็จ ดู /tmp/atd5-server-$PORT.log" >&2
	exit 1
fi
