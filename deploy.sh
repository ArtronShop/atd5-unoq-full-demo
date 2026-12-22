#!/bin/sh
# รันบน PC (Git Bash): build เว็บแล้วส่งขึ้นบอร์ดผ่าน adb  ใช้: ./deploy.sh
# ส่งเฉพาะผลลัพธ์ที่ build แล้ว + server + สคริปต์ ไม่ส่งซอร์สเว็บและ node_modules
set -e
cd "$(dirname "$0")"
export MSYS_NO_PATHCONV=1
DEST="${DEST:-/home/arduino/atd5-unoq-full-demo}"

(cd svelte && npm run build)

adb shell "mkdir -p $DEST/server $DEST/web"
adb shell "rm -rf $DEST/web && mkdir -p $DEST/web"
adb push svelte/build/. "$DEST/web/"
adb push server/. "$DEST/server/"
adb shell "mkdir -p $DEST/models"
adb push models/. "$DEST/models/"
adb shell "mkdir -p $DEST/mcu"
adb push mcu/. "$DEST/mcu/"
adb shell "mkdir -p $DEST/board-setup"
adb push board-setup/. "$DEST/board-setup/"
adb push run.sh stop.sh "$DEST/"
adb shell "chmod +x $DEST/run.sh $DEST/stop.sh $DEST/board-setup/*.sh"  # adb push ทำให้สิทธิ์ execute หาย
echo "ส่งขึ้นบอร์ดแล้วที่ $DEST"
