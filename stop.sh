#!/bin/sh
# ปิดเซิร์ฟเวอร์ ATD5 ที่ run.sh เปิดไว้ (ปิดเฉพาะ pid ที่จดไว้ ไม่แตะโปรแกรมอื่น)
PORT="${PORT:-7777}"
PIDFILE="/tmp/atd5-server-$PORT.pid"
if [ -f "$PIDFILE" ] && kill -0 "$(cat "$PIDFILE")" 2>/dev/null; then
	kill "$(cat "$PIDFILE")" && echo "ปิดแล้ว (พอร์ต $PORT)"
else
	echo "ไม่พบเซิร์ฟเวอร์ที่เปิดไว้ (พอร์ต $PORT)"
fi
rm -f "$PIDFILE"
