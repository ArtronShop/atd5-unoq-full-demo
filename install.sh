#!/bin/bash
# ตัวติดตั้ง ATD5 UNO Q demo  รันบนบอร์ดด้วยผู้ใช้ arduino (ไม่ต้องใส่ sudo นำหน้า):
#     ./install.sh
# ทำซ้ำได้ ขั้นที่เสร็จแล้วจะข้าม  ขั้นที่ต้องใช้สิทธิ์ผู้ดูแล (apt, กลุ่ม arduino-router) จะเรียก sudo เอง
# และถามรหัสผ่านของผู้ใช้ที่หน้าจอ  สคริปต์นี้ไม่เก็บและไม่ส่งรหัสผ่านที่ไหน
#
# ตัวเลือก:
#   --skip=a,b,c     ข้ามบางขั้น: apt group audio(ตรวจเสียง) app shortcut locker idle mcu
#   --with-usb-host  ติดตั้งโหมด USB host ของพอร์ต USB-C ด้วย (ปกติไม่ลง)
#   --restart-kiosk  สั่งเปิดหน้าจอ kiosk ใหม่ทันที (ปกติให้รีบูตเอง)
#   --uninstall      เอาออก: หยุดเซิร์ฟเวอร์ ลบรายการเริ่มอัตโนมัติ คืน kiosk เดิม (ไม่ลบแอปและไม่ถอนแพ็กเกจ)
#
# สิ่งที่สคริปต์นี้ไม่ทำ: ไม่เรียก arduino-linux-config carrier, ไม่แตะ ~/ArduinoApps,
# ไม่อัปเดต kernel, ไม่ยุ่งกับการตั้งค่าการ์ดเสียง (ตรวจอย่างเดียว การตั้งค่าเป็นของตัวติดตั้ง ATD5-UnoQ-driver)
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
DEST="${DEST:-$HOME/atd5-unoq-full-demo}"
PORT=7777
AUTOSTART="$HOME/.config/autostart"
SKIP=""
USB_HOST=0
RESTART_KIOSK=0
UNINSTALL=0
NEED_REBOOT=0

for a in "$@"; do
	case "$a" in
		--skip=*) SKIP="${a#--skip=}" ;;
		--with-usb-host) USB_HOST=1 ;;
		--restart-kiosk) RESTART_KIOSK=1 ;;
		--uninstall) UNINSTALL=1 ;;
		-h|--help) sed -n '2,16p' "$0"; exit 0 ;;
		*) echo "ไม่รู้จักตัวเลือก: $a (ดู --help)" >&2; exit 2 ;;
	esac
done

skipped() { case ",$SKIP," in *",$1,"*) return 0 ;; *) return 1 ;; esac; }
step() { printf '\n== %s\n' "$*"; }
info() { printf '   %s\n' "$*"; }

[ "$(id -u)" != 0 ] || { echo "อย่ารันด้วย root/sudo: ให้รัน ./install.sh ด้วยผู้ใช้ arduino (สคริปต์เรียก sudo เองเฉพาะขั้นที่จำเป็น)" >&2; exit 1; }
[ "$(uname -m)" = aarch64 ] || { echo "สคริปต์นี้สำหรับ Arduino UNO Q (aarch64) เครื่องนี้เป็น $(uname -m)" >&2; exit 1; }

restart_kiosk() {
	# ใช้สคริปต์ร่วม (ส่งตัวแปร session ให้ Chromium ครบ ไม่งั้นเสียงกับไมค์ใช้ไม่ได้)
	sh "$DEST/board-setup/restart-kiosk.sh" || info "เปิด kiosk ใหม่ไม่สำเร็จ ให้รีบูตแทน"
}

# ---------- ถอนการติดตั้ง ----------
if [ "$UNINSTALL" = 1 ]; then
	step "หยุดเซิร์ฟเวอร์"
	[ -x "$DEST/stop.sh" ] && PORT=$PORT "$DEST/stop.sh" || info "ไม่มีเซิร์ฟเวอร์ที่เปิดอยู่"
	step "ลบรายการเริ่มอัตโนมัติ"
	rm -f "$AUTOSTART/atd5-server.desktop" "$AUTOSTART/idle-blank.desktop"
	rm -f "$HOME/.local/share/applications/atd5-unoq.desktop" "$(xdg-user-dir DESKTOP 2>/dev/null || echo "$HOME/Desktop")/ATD5.desktop"
	if [ -f "$AUTOSTART/kiosk.desktop.atd5-backup" ]; then
		mv -f "$AUTOSTART/kiosk.desktop.atd5-backup" "$AUTOSTART/kiosk.desktop"
		info "คืน kiosk.desktop เดิมแล้ว"
	else
		rm -f "$AUTOSTART/kiosk.desktop"
		info "ลบ kiosk.desktop (ไม่มีฉบับเดิมให้คืน)"
	fi
	info "ไฟล์แอปยังอยู่ที่ $DEST (ลบเองได้ถ้าไม่ใช้แล้ว)"
	exit 0
fi

echo "ติดตั้ง ATD5 UNO Q demo (เวอร์ชัน $(cat "$HERE/VERSION" 2>/dev/null || echo ไม่ทราบ)) ไปที่ $DEST พอร์ต $PORT"

# ---------- 1) แพ็กเกจ apt ----------
if ! skipped apt; then
	step "แพ็กเกจที่ต้องใช้ (apt)"
	missing=()
	while read -r pkg; do
		[ -n "$pkg" ] && ! dpkg -s "$pkg" >/dev/null 2>&1 && missing+=("$pkg")
	done < <(grep -v '^#' "$HERE/board-setup/apt-packages.txt" | tr -s ' \t' '\n' | grep -v '^$')
	if [ "${#missing[@]}" -gt 0 ]; then
		info "ต้องลง: ${missing[*]}"
		sudo apt-get update
		sudo apt-get install -y "${missing[@]}"
	else
		info "ลงครบแล้ว"
	fi
fi

# ---------- 2) สิทธิ์คุยกับ MCU ----------
if ! skipped group; then
	step "สิทธิ์ใช้ arduino-router (คุยกับ STM32)"
	if getent group arduino-router | grep -qE '[:,]'"$USER"'(,|$)'; then
		info "ผู้ใช้ $USER อยู่ในกลุ่มแล้ว"
	else
		sudo usermod -aG arduino-router "$USER"
		NEED_REBOOT=1
		info "เพิ่มแล้ว (มีผลหลังรีบูต)"
	fi
fi

# ---------- 3) ไฟล์แอป ----------
if ! skipped app; then
	step "คัดลอกไฟล์แอปไปที่ $DEST"
	if [ -x "$DEST/stop.sh" ]; then PORT=$PORT "$DEST/stop.sh" >/dev/null || true; fi
	if [ "$HERE" != "$DEST" ]; then
		mkdir -p "$DEST"
		rm -rf "$DEST/web" "$DEST/server" "$DEST/board-setup"
		for f in web server models mcu board-setup run.sh stop.sh install.sh VERSION; do
			[ -e "$HERE/$f" ] && cp -a "$HERE/$f" "$DEST/"
		done
		find "$DEST/server" -name __pycache__ -type d -prune -exec rm -rf {} + 2>/dev/null || true
	else
		info "รันจากโฟลเดอร์ปลายทางอยู่แล้ว ไม่ต้องคัดลอก"
	fi
	chmod +x "$DEST/run.sh" "$DEST/stop.sh" "$DEST/install.sh"
fi

# ---------- 4) ตรวจการ์ดเสียง (ตรวจอย่างเดียว ไม่แก้อะไร) ----------
# การตั้งค่าเสียงทั้งหมด (DSP firmware, เสียงออก 16-bit, ไมค์) เป็นหน้าที่ของตัวติดตั้งไดรเวอร์
# ATD5-UnoQ-driver (audio-fix/) ที่ลูกค้าต้องรันอยู่แล้ว ตัวนี้ไม่เขียนไฟล์เสียงซ้ำเพื่อไม่ให้ชนกัน
if ! skipped audio; then
	step "ตรวจการ์ดเสียง (ตั้งค่าโดยตัวติดตั้งไดรเวอร์ ATD5-UnoQ-driver)"
	AUDIO_OK=1
	grep -q '^ *[0-9]' /proc/asound/cards 2>/dev/null || { info "ยังไม่พบการ์ดเสียง"; AUDIO_OK=0; }
	WPD="$HOME/.config/wireplumber/wireplumber.conf.d"
	[ -f "$WPD/51-imola-audio-format.conf" ] && [ -f "$WPD/52-imola-mic-format.conf" ] || { info "ยังไม่พบค่าตั้งเสียงออก/ไมค์ของไดรเวอร์"; AUDIO_OK=0; }
	if [ "$AUDIO_OK" = 1 ]; then
		info "พบการ์ดเสียงและค่าตั้งเสียงของไดรเวอร์แล้ว"
	else
		info "เสียงหรือไมค์อาจใช้ไม่ได้ ให้รันตัวติดตั้งไดรเวอร์ก่อน แล้วเลือกขั้นเสียงเป็น yes:"
		info "  cd ATD5-UnoQ-driver && sudo sh install.sh   (แล้วรีบูต)"
	fi
fi

# ---------- 5) เริ่มอัตโนมัติ + kiosk ----------
mkdir -p "$AUTOSTART"
step "เริ่มเซิร์ฟเวอร์อัตโนมัติเมื่อบูต"
cat > "$AUTOSTART/atd5-server.desktop" <<DESK
[Desktop Entry]
Type=Application
Name=ATD5 server
Exec=$DEST/run.sh
Terminal=false
X-GNOME-Autostart-enabled=true
DESK
info "$AUTOSTART/atd5-server.desktop"

step "หน้าจอ kiosk เปิดพอร์ต $PORT"
if [ -f "$AUTOSTART/kiosk.desktop" ] && ! grep -q "localhost:$PORT" "$AUTOSTART/kiosk.desktop" \
	&& [ ! -f "$AUTOSTART/kiosk.desktop.atd5-backup" ]; then
	cp -a "$AUTOSTART/kiosk.desktop" "$AUTOSTART/kiosk.desktop.atd5-backup"
	info "สำรองของเดิมไว้ที่ kiosk.desktop.atd5-backup (--uninstall จะคืนให้)"
fi
cp "$DEST/board-setup/kiosk.desktop" "$AUTOSTART/kiosk.desktop"
info "$AUTOSTART/kiosk.desktop"

# ---------- 5b) ทางลัดโปรแกรม (เมนูแอป + เดสก์ท็อป) ----------
if ! skipped shortcut; then
	step "ทางลัดโปรแกรม ATD5 (เมนูแอปและเดสก์ท็อป)"
	chmod +x "$DEST/board-setup/atd5-launch.sh" "$DEST/board-setup/restart-kiosk.sh"
	APPDIR="$HOME/.local/share/applications"
	mkdir -p "$APPDIR"
	sed "s|@DEST@|$DEST|g" "$DEST/board-setup/atd5.desktop" > "$APPDIR/atd5-unoq.desktop"
	chmod +x "$APPDIR/atd5-unoq.desktop"
	info "$APPDIR/atd5-unoq.desktop"
	command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database "$APPDIR" 2>/dev/null || true
	DESKTOP_DIR="$(xdg-user-dir DESKTOP 2>/dev/null || echo "$HOME/Desktop")"
	if [ -d "$DESKTOP_DIR" ]; then
		cp "$APPDIR/atd5-unoq.desktop" "$DESKTOP_DIR/ATD5.desktop"
		chmod +x "$DESKTOP_DIR/ATD5.desktop"  # XFCE เปิดทางลัดบนเดสก์ท็อปได้เมื่อไฟล์เป็น executable
		command -v gio >/dev/null 2>&1 && gio set "$DESKTOP_DIR/ATD5.desktop" metadata::trusted true 2>/dev/null || true
		info "$DESKTOP_DIR/ATD5.desktop"
	else
		info "ไม่มีโฟลเดอร์เดสก์ท็อป ข้ามไอคอนบนเดสก์ท็อป"
	fi
fi

if ! skipped locker; then
	step "ปิดตัวล็อกหน้าจอ (light-locker) ไม่ให้จอค้างที่หน้า login"
	cp "$DEST/board-setup/light-locker.desktop" "$AUTOSTART/light-locker.desktop"
	info "$AUTOSTART/light-locker.desktop"
fi

if ! skipped idle; then
	step "หรี่จอที่ 60 วินาที ดับที่ 120 วินาที แตะแล้วติดทันที"
	sed "s#/home/arduino/idle-blank.py#$DEST/board-setup/idle-blank.py#" \
		"$DEST/board-setup/idle-blank.desktop" > "$AUTOSTART/idle-blank.desktop"
	info "$AUTOSTART/idle-blank.desktop"
fi

# ---------- 6) เตรียมสเก็ตช์ STM32 ----------
if ! skipped mcu; then
	step "คอมไพล์สเก็ตช์ STM32 ล่วงหน้า (ราว 2 นาที; ไม่แฟลช เซิร์ฟเวอร์แฟลชให้เองเมื่อใช้หน้า IO ครั้งแรก)"
	bdir="$HOME/.cache/atd5/mcu_build"
	art="$bdir/atd5_io.ino.elf-zsk.bin"
	# เทียบ hash ของซอร์ส (ไม่ใช้เวลาแก้ไขไฟล์ เพราะเปลี่ยนทุกครั้งที่แตก/คัดลอกไฟล์)  ต้องตรงกับ server/mcu.py
	sha="$(cat "$DEST/mcu/atd5_io/atd5_io.ino" "$DEST/mcu/atd5_io/sketch.yaml" | sha256sum | cut -d' ' -f1)"
	if [ -f "$art" ] && [ "$(cat "$bdir/.src-sha" 2>/dev/null)" = "$sha" ]; then
		info "คอมไพล์ไว้แล้ว"
	elif command -v arduino-cli >/dev/null; then
		mkdir -p "$bdir"
		if arduino-cli compile --profile default --build-path "$bdir" "$DEST/mcu/atd5_io" >/dev/null; then
			echo "$sha" > "$bdir/.src-sha"
			info "เสร็จ"
		else
			info "คอมไพล์ไม่สำเร็จ (ต้องต่ออินเทอร์เน็ต) เซิร์ฟเวอร์จะลองใหม่เมื่อใช้งานครั้งแรก"
		fi
	else
		info "ไม่พบ arduino-cli ข้าม"
	fi
fi

# ---------- 7) โหมด USB host (ถ้าขอ) ----------
if [ "$USB_HOST" = 1 ]; then
	step "โหมด USB host ของพอร์ต USB-C"
	sudo bash "$DEST/board-setup/install-usb-host-mode.sh"
fi

# ---------- 8) เปิดใช้งาน ----------
step "เปิดเซิร์ฟเวอร์"
PORT=$PORT "$DEST/run.sh"
for _ in 1 2 3 4 5 6 7 8 9 10; do
	curl -s -o /dev/null "http://127.0.0.1:$PORT/" && { info "ตอบที่ http://localhost:$PORT แล้ว"; break; }
	sleep 1
done

if [ "$RESTART_KIOSK" = 1 ]; then restart_kiosk; fi

printf '\n== เสร็จแล้ว\n'
if [ "$NEED_REBOOT" = 1 ]; then
	info "ต้องรีบูต 1 ครั้งเพื่อให้สิทธิ์กลุ่ม arduino-router มีผล: sudo reboot"
elif [ "$RESTART_KIOSK" != 1 ]; then
	info "รีบูต (sudo reboot) เพื่อเริ่มโหมด kiosk หรือเปิดที่ http://localhost:$PORT"
fi
