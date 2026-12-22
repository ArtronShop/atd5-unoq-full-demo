#!/bin/sh
# เปิดแอป ATD5 เหมือนโปรแกรมทั่วไป (ทางลัดในเมนู/บนเดสก์ท็อปเรียกสคริปต์นี้)
#  1) ถ้าเซิร์ฟเวอร์ (พอร์ต 7777) ยังไม่ทำงาน ให้เปิดเซิร์ฟเวอร์ แล้วรอให้พร้อม
#  2) ถ้าหน้าจอ kiosk ยังไม่เปิด ให้เปิดเต็มจอ (ใช้ restart-kiosk.sh ซึ่งส่งตัวแปร session ให้ Chromium ครบ)
# กดซ้ำได้ ไม่เปิดซ้อน
set -eu

HERE="$(cd "$(dirname "$0")" && pwd)"
APP="$(dirname "$HERE")"
PORT="${PORT:-7777}"

up() { curl -s -o /dev/null --max-time 2 "http://localhost:$PORT/"; }

if ! up; then
	PORT="$PORT" setsid nohup "$APP/run.sh" >/dev/null 2>&1 </dev/null &
	i=0
	while ! up && [ "$i" -lt 30 ]; do sleep 1; i=$((i + 1)); done
fi

# kiosk เปิดอยู่แล้ว = ไม่ต้องทำอะไร (หน้าต่างเต็มจออยู่บนสุดอยู่แล้ว)
if pgrep -u "$(id -u)" -f '^/usr/lib/chromium/chromium .*--kiosk' >/dev/null 2>&1; then
	exit 0
fi
exec sh "$HERE/restart-kiosk.sh"
