# atd5-unoq-full-demo: สิ่งที่กู้ได้จาก VS Code (20 ธ.ค. 2026)

ซอร์สโค้ดเดิมไม่มีเหลือใน PC ยกเว้น `board-setup/microphone.sh` ไฟล์นี้รวมหลักฐานที่เหลือเพื่อใช้เขียนใหม่

## ไฟล์ที่กู้ได้

| ไฟล์ | คืออะไร | มาจากไหน |
|---|---|---|
| `board-setup/microphone.sh` | สคริปต์ตั้งค่าไมค์ฉบับเต็ม | ข้อความที่เคยอ่านจากบอร์ดในแชตวันที่ 6 พ.ย. |
| `home-page-rendered.html` | หน้าแรกที่เรนเดอร์แล้ว พร้อม CSS (ไม่ใช่ซอร์ส Svelte) | แคชเบราว์เซอร์ใน VS Code วันที่ 4 พ.ย. 22:36 |
| `sveltekit-generated-app.js` | รายชื่อหน้าเว็บ ณ วันที่ 4 พ.ย. | แคชเดียวกัน |

## หน้าเว็บ

| เส้นทาง | ชื่อบนหน้าแรก | คำอธิบายบนหน้าแรก | สีไทล์ | หลักฐาน |
|---|---|---|---|---|
| `/draw` | ทดสอบทัชจอ | วาดรูป เปลี่ยนสี | #f472b6, #fde047 | แคช |
| `/camera` | ทดสอบกล้อง | ภาพสดและวัตถุที่เห็น | #22d3ee, #60a5fa | แคช |
| `/radio` | วิทยุออนไลน์ | ฟังวิทยุไทย | #e879f9, #a78bfa | แคช |
| `/recorder` | บันทึกเสียง | อัด พัก ฟังเสียง | #fb7185, #fdba74 | แคช |
| `/usb` | อุปกรณ์ USB | ดูอุปกรณ์ที่เสียบอยู่ | #34d399, #bef264 | แคช |
| `/wireless` | ไร้สาย | WiFi และบลูทูธ | #818cf8, #67e8f9 | แคช |
| `/about` | ไม่ทราบ | ไม่ทราบ | ไม่ทราบ | ชื่อไฟล์ (เพิ่มหลัง 4 พ.ย.) |
| `/io`, `/analog`, `/i2c` | ไม่ทราบ | ไม่ทราบ | ไม่ทราบ | อนุมานจากชื่อภาพหน้าจอ |

## รายชื่อไฟล์และจำนวนบรรทัดล่าสุดที่ VS Code จำไว้

มีเฉพาะไฟล์ที่เคยเปิดใน VS Code จึงอาจไม่ครบ ไม่มีเนื้อหาของไฟล์เหล่านี้

```
README.md 83   run.sh 63   stop.sh 28
board-setup/microphone.sh 72
mcu/atd5_io/atd5_io.ino 122
server/  main.py 31  web.py 57  realtime.py 181  config.py 22  shell.py 32
         camera.py 316  gst_camera.py 196  detector.py 121
         bluetooth.py 77  usb.py 130  run.sh 6  setup.sh 23
         static/index.html 46  vendor/NOTICE.md 21
svelte/  package.json 37  vite.config.ts 31  tsconfig.json 8  src/app.html 13  src/app.d.ts ?
svelte/src/lib/     nav.ts 68  labels.ts 120  socket.ts 44
                    components/ConfirmDialog.svelte 109  components/Loading.svelte 32
svelte/src/routes/  +layout.svelte 207  +page.svelte 155  layout.css 172
                    camera/+page.svelte 375  draw/+page.svelte 504
                    wireless/+page.svelte 626  about/+page.svelte 446
host-agent/  agent.py 337  install.sh 48  README.md 24     (พบเฉพาะในประวัติช่วงแรก)
python/      main.py 69  host_client.py 62                 (พบเฉพาะในประวัติช่วงแรก)
.cache/app-compose.yaml 129                                (App Lab สร้าง)
```
