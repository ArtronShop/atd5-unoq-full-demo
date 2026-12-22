# บอร์ด: ข้อเท็จจริงและกับดัก

ตรวจบอร์ดเครื่องปัจจุบันเมื่อ 20 ธ.ค. 2026 ข้อที่มาจากบอร์ดเก่า (kernel 7.0.0) ระบุไว้ว่า **(บอร์ดเก่า)** ให้ตรวจซ้ำก่อนเชื่อ

## เครื่องและการเชื่อมต่อ

| รายการ | ค่า |
|---|---|
| บอร์ด | Arduino UNO Q (QRB2210) RAM 4 GB, ADB serial `2697717438`, hostname `arduino-uno-q` |
| ระบบ | Debian 13, kernel `7.2.11-arduino1+`, XFCE บน X11, PipeWire, ผู้ใช้ `arduino` |
| ที่ว่าง | `/` เหลือ 2.0 GB, `/home/arduino` เหลือ 16 GB ให้ลงของใหญ่ใน home |
| ต่อจาก PC | `adb shell` (ใช้ได้เมื่อ USB-C เป็นโหมด device), SSH พอร์ต 22 เปิดอยู่, หรือ serial console 115200 ผ่าน USB-UART |
| IP ล่าสุด | 192.168.1.205 (DHCP เปลี่ยนได้) |

- เมื่อ USB-C เป็นโหมด host จะใช้ ADB ไม่ได้ ให้ใช้ SSH
- ใน Git Bash ให้ตั้ง `MSYS_NO_PATHCONV=1` ก่อนใช้ `adb push/pull` ไม่งั้นพาธ `/home/...` จะถูกแปลงเป็นพาธ Windows
- คำสั่งเสียงผ่าน adb ต้องตั้ง `XDG_RUNTIME_DIR=/run/user/1000` และคำสั่งจอต้องตั้ง `DISPLAY=:0 XAUTHORITY=/home/arduino/.Xauthority`

## ต้องแก้ก่อน: บอร์ดนี้ไม่มีการ์ดเสียง

อาการ: `/proc/asound/cards` ขึ้น `no soundcards` และ PipeWire มีแค่ `Dummy Output` เกิดทั้ง 4 บูตล่าสุดที่ตรวจ

สาเหตุที่เห็นใน log: ไดรเวอร์ `qcom_q6v5_pas` อยู่ใน initrd และเริ่ม ADSP (โปรเซสเซอร์เสียง) ก่อน mount ดิสก์ แต่ `adsp.mbn` อยู่บนดิสก์ จึงขึ้น `Direct firmware load for qcom/qcm2290/adsp.mbn failed with error -2` แล้ว ADSP ค้างที่ `offline` การ์ดเสียงต้องใช้ ADSP จึงไม่ถูกสร้าง ไฟล์เฟิร์มแวร์มีอยู่จริงที่ `/lib/firmware/qcom/qcm2290/adsp.mbn`

ทดสอบสมมติฐาน (มีผลถึงแค่รีบูต **ยังไม่เคยลอง**) ให้ผู้ใช้รัน:

```bash
echo start | sudo tee /sys/class/remoteproc/remoteproc1/state
```

ตรวจก่อนว่า `remoteproc1` คือ adsp จริง (`cat /sys/class/remoteproc/*/name`) แล้วดูผลด้วย `cat /proc/asound/cards` ถ้าการ์ดขึ้น ค่อยทำให้ถาวร ทางเลือกคือใส่เฟิร์มแวร์ใน initrd ผ่าน initramfs hook หรือ systemd service ที่สั่ง start หลังบูต

หลังมีการ์ดแล้วให้ตรวจไมค์ใหม่ บอร์ดนี้มี `alsa-ucm-conf 1.2.16.1` ใหม่กว่าบอร์ดเก่า สำเนา UCM ใน `~/.local/share/ucm2-imola` ที่สร้างไว้อาจไม่เข้ากัน

## ซอฟต์แวร์บนบอร์ด

- มี: Python 3.13.5, `python3-gi`, `nmcli`, `bluetoothctl`, `v4l2-ctl`, `cam` (libcamera-tools), Chromium, Docker, git, `arduino-cli` 1.6.0 (core `arduino:zephyr` 1.1.0), `arduino-app-cli` 0.15.0
- ไม่มี: Node, pip/ensurepip, numpy, OpenCV, aiohttp, websockets, `gst-launch-1.0`, GStreamer typelib สำหรับ Python (`gi` หา `Gst` ไม่เจอ)
- มีปลั๊กอิน `gstreamer1.0-libcamera` แล้ว ถ้าจะรับภาพด้วย GStreamer จาก Python ต้องลง `gir1.2-gstreamer-1.0` และ `gir1.2-gst-plugins-base-1.0` เพิ่ม ส่วน venv ต้องลง `python3-venv`
- ทุกแพ็กเกจที่ลงด้วย apt ต้องจดไว้ใส่ตัวติดตั้ง

## จอและทัช

- แผง WKS50095 (ILI9881D) 720x1280 หมุนด้วย X เป็น **1280x720** ชื่อ output `DSI-1` ทัช GT911 ที่ I2C 0x5d
- ไดรเวอร์จอ กล้อง และเสียงมาจาก https://github.com/ArtronShop/ATD5-UnoQ-driver ติดตั้งบนบอร์ดนี้แล้ว (rotation 270, 4 lane, IMX219) ค่าอยู่ใน `/etc/atd5-unoq.conf`
- แบ็กไลต์เป็น GPIO เปิด/ปิดเท่านั้น ปรับความสว่างจริงไม่ได้
- ภาพเป็นเส้นหรือกะพริบ (บอร์ดเก่า) เคยเกิดจากไฟ/กราวด์ไม่นิ่งเพราะที่ชาร์จโน้ตบุ๊ก ไม่ใช่ไดรเวอร์
- GPU Adreno 702 ใช้กับ Chromium ได้จริง (บอร์ดเก่า) แต่เลี่ยง `filter: blur` และ `backdrop-filter` ใช้ gradient + `transform` แทน

## Kiosk

- บอร์ดนี้มี `~/.config/autostart/kiosk.desktop` เปิด Chromium ที่ `http://localhost:7000` แล้ว แต่ยังไม่มี `--touch-events=enabled` (ถ้าไม่มี ทัชทำตัวเหมือนเมาส์) ฉบับที่ถูกอยู่ใน `board-setup/`
- ตอนตรวจ จอค้างที่หน้า login (lightdm greeter) คาดว่าเพราะ light-locker ล็อกจอ บอร์ดเก่าแก้ด้วย `board-setup/light-locker.desktop` วางใน `~/.config/autostart/`
- `board-setup/idle-blank.py` + `idle-blank.desktop`: หรี่จอที่ 60 วินาที ดับที่ 120 วินาที แตะแล้วติดทันที ใช้งานได้บนบอร์ดเก่า ยังไม่ได้ลงบอร์ดนี้
- ถ้า Chromium ไม่ยอมเปิดหลังเปลี่ยน hostname ให้ดูไฟล์ล็อกค้าง `~/.config/chromium/Singleton*`
- ห้ามเปิด `pavucontrol` ค้าง ทำให้เสียงใน Chromium กระตุก (บอร์ดเก่า)

## กล้อง

- IMX219 ที่ CAM0 (CSI) libcamera มองเห็น ภาพกลับหัว 180 องศา ให้พลิกในโปรแกรม เพราะให้เซนเซอร์พลิกเองแล้ว libcamera ใน App Lab เปิดกล้องไม่ได้
- **ใช้กล้องได้ทีละโปรแกรม** ตอนตรวจ แอป `copy-of-face-detector-on-camera` รันอยู่ ใช้ทั้งกล้องและพอร์ต 7000 ต้องถามผู้ใช้ก่อนหยุด
- ไม่มีไฟล์จูนสีของ IMX219 ภาพดิบจึงจางและเพี้ยน โค้ดแก้สีที่ผู้ใช้จูนแล้วอยู่ใน `reference/camera-face-detector-main.py` (ลบฐานสีดำ, สมดุลสีขาว, gamma 0.6, saturation 1.3, 800x480 25 fps) โค้ดนี้ใช้ API ของคอนเทนเนอร์ App Lab ตรงส่วนรับภาพ แต่ `fix_frame()` ยกไปใช้ได้ถ้ามี numpy + OpenCV
- ต้องบังคับฟอร์แมต NV12 ไม่งั้น libcamera อาจให้ภาพขาวดำ (R8) (เฉพาะกรณีของ App Lab) **ตรวจบน GStreamer เมื่อ 20 ธ.ค. 2026: libcamera 0.4.0 บนบอร์ดนี้ negotiate NV12 ไม่ได้ (`not-negotiated`) ใช้ `video/x-raw,format=BGR,width=800,height=480` ได้ที่ ~120 fps เพราะ libcamera ไม่ฟัง framerate ใน caps ต้องลดเฟรมด้วย `videorate drop-only=true` 640x480 ใช้ไม่ได้**
- **ภาพโดน crop (วัดบนบอร์ดจริง 20 ธ.ค. 2026):** libcamera ตัวนี้ไม่ย่อภาพ แต่ตัดส่วนกลางของโหมดเซนเซอร์ให้เท่าขนาดที่ขอ ขอ 800x480 หรือ 800x600 จึงได้แค่ส่วนกลางเล็กๆ เหมือนซูม ขอ 1280x960 (4:3) ได้มุมมองเต็มและเสถียร (~36 fps ที่ไม่จำกัด) ขอ 1640x1232 และ 1920x1080 ไม่ได้ภาพเลย 640x480 ก็ไม่ได้ จึงรับ 1280x960 แล้วย่อเป็น 640x480 เองใน `server/camera.py`
- แอปเราใช้ GStreamer ส่งภาพดิบ BGR 1280x960 25 fps ย่อเป็น 640x480 (4:3) แล้วแก้สีด้วย `server/colorfix.py` (ยกจาก `fix_frame()` เดิม ต้องมี `python3-opencv`) ได้ ~26 fps ตรวจจับวัตถุ MobileNet-SSD ~320-370 ms ต่อภาพ (วัดบนบอร์ดจริง)
- หน่วยความจำ CMA มี 32 MB (บอร์ดเก่า) 1080p แบบ 4 ไบต์ต่อพิกเซลจองไม่ได้
- โมเดลตรวจใบหน้าใช้เวลาราว 110 ms ต่อเฟรม (จากคอมเมนต์ในโค้ดผู้ใช้) ส่งเฟรมเร็วกว่านั้นภาพจะหน่วง ให้แยกภาพสดออกจากการตรวจจับและทิ้งเฟรมเก่า
- ตัวรันโมเดลของ App Lab คือ image `ei-models-runner:0.14.1` (รับภาพพอร์ต 5050 ภายใน, เว็บ 4912) เป็นทางเลือกหนึ่งของการตรวจจับ
- หมายเลข `/dev/i2c-N` และ `/dev/videoN` สลับกันได้ระหว่างบูต ห้ามฝังเลขตายตัว

## MCU (STM32U585)

- Linux คุยกับ MCU ผ่าน `arduino-router` (MsgPack-RPC) ที่ `/var/run/arduino-router.sock`
- **ผู้ใช้ `arduino` ไม่อยู่ในกลุ่ม `arduino-router`** (เดิม) โปรแกรมที่รันนอก App Lab จึงเปิด socket ไม่ได้ ต้องให้ผู้ใช้รันครั้งเดียวแล้วรีบูต (20 ธ.ค. 2026 เพิ่มกลุ่มแล้ว แต่เซสชัน adb ที่เปิดมาก่อนยังไม่ได้สิทธิ์ ทดสอบด้วย `sg arduino-router -c ...` ได้):

  ```bash
  sudo usermod -aG arduino-router arduino
  ```

- พอร์ต 7500 เป็น monitor ของ MCU ไม่ใช่ RPC
- รูปแบบสเก็ตช์ (จากตัวอย่าง Blink LED with UI): `#include <Arduino_RouterBridge.h>`, `Bridge.begin()`, `Bridge.provide("ชื่อ", ฟังก์ชัน)` ฝั่ง App Lab เรียกด้วย `Bridge.call("ชื่อ", ค่า)` FQBN คือ `arduino:zephyr:unoq` LED_BUILTIN ติดเมื่อเป็น LOW
- ไลบรารีบนบอร์ด: Arduino_RouterBridge 0.4.4, Arduino_RPClite 0.4.0, MsgPack 0.4.2
- แฟลชสเก็ตช์ลง STM32 จากบนบอร์ดเองได้ (ทดสอบแล้ว 20 ธ.ค. 2026): `arduino-cli compile --profile default` แล้วรัน `/opt/openocd/bin/openocd` ด้วย `openocd_gpiod.cfg` + `flash_sketch.cfg` (ขา SWD ผ่าน gpiochip1) ไม่ต้องใช้ remoteocd/SSH/รหัสผ่าน อย่ารันสองงานพร้อมกัน ขา SWD จะชนกัน
- เซิร์ฟเวอร์เรา (`server/mcu.py`) แฟลช `mcu/atd5_io` ให้อัตโนมัติเมื่อคุยกับ MCU ไม่ได้ ทดสอบแล้ว: อ่าน IO / Analog / สแกน I2C ผ่าน router ได้

## USB

- USB-C ของ UNO Q สลับเป็น host ด้วย `board-setup/install-usb-host-mode.sh` บอร์ดนี้มี `unoq-usb-host-mode.service` เปิดใช้อยู่ และตอนตรวจ role เป็น `device` สคริปต์จะสลับเป็น host เมื่อจัมเปอร์ VOL_DOWN (GPIO36) ลง GND
- เมื่อเป็น host สคริปต์จะหยุดและ disable `adbd` กลับโหมดเดิมด้วย `sudo unoq-usb-host-mode --device`
- อ่านรายการ USB จาก `/sys/bus/usb/devices` ได้โดยไม่ต้องใช้ root

## สถานะสคริปต์ใน board-setup

| ไฟล์ | ที่มา | ทดสอบแล้ว |
|---|---|---|
| `reference/microphone.sh` | ของโปรเจกต์เดิม กู้ได้ครบ | ผ่านบนบอร์ดเก่า **เลิกใช้และย้ายมาไว้ใน `reference/` แล้ว** (23 ธ.ค. 2026) เพราะเขียนไฟล์ชุดเดียวกับ `audio-fix/install.sh` ของ ATD5-UnoQ-driver (ucm2-imola, imola-mic.conf, 52-imola-mic-format.conf) ถ้ารันทั้งสองตัวจะชนกัน เรื่องเสียงทั้งหมดเป็นหน้าที่ของไดรเวอร์ |
| `idle-blank.py` | กู้จากประวัติแชต ฉบับสุดท้าย | ผ่านบนบอร์ดเก่า |
| `install-usb-host-mode.sh` | เขียนเดือน พ.ย. | service ทำงานบนบอร์ดนี้ ยังไม่ได้ยืนยันผลของจัมเปอร์ |
| `kiosk.desktop`, `idle-blank.desktop`, `light-locker.desktop` | เขียนใหม่ตามค่าที่ใช้บนบอร์ดเก่า | ไฟล์ชุดนี้ยังไม่ได้ลงบอร์ด |

## เอกสารเสียงใน docs/

`uno-q-microphone.md` และ `uno-q-audio-quiet-fix.md` เขียนจากบอร์ดเก่า พาธ `/home/arduino/mic-test.sh`, `mic-probe.sh`, `mic-diag.sh`, `spec.py` ในเอกสารหายไปพร้อมบอร์ดเก่า เหตุผลและค่าที่วัดยังใช้อ้างอิงได้
