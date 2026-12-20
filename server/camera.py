"""ภาพสดจากกล้อง CSI (IMX219) ด้วย GStreamer + libcamera ส่งเป็น MJPEG

ต้องมี gst-launch-1.0 (apt: gstreamer1.0-tools, gstreamer1.0-plugins-good, gstreamer1.0-libcamera)
กล้องใช้ได้ทีละโปรแกรม จึงเปิดเมื่อมีผู้ดู และปิดเมื่อไม่มีผู้ดู
"""
import shutil
import subprocess
import threading
import time

# ขนาดที่รับจากกล้อง (SRC) กับขนาดภาพที่ส่งออก (WIDTH x HEIGHT) ต่างกันโดยตั้งใจ:
# libcamera (ISP ซอฟต์แวร์) ไม่ย่อภาพ แต่ "ตัดกลางภาพ" จากโหมดของเซนเซอร์ให้เท่าขนาดที่ขอ
# ขอ 800x480 หรือ 800x600 จึงได้แค่ส่วนกลางเล็กๆ (ภาพเหมือนซูมเข้า) วัดบนบอร์ดจริงแล้ว
# 1280x960 (4:3) ให้มุมมองเต็มของเซนเซอร์ แล้วเราย่อเป็น 640x480 เอง (640x480 ขอจากกล้องตรงๆ ไม่ได้)
SRC_W, SRC_H = 1280, 960
WIDTH, HEIGHT, FPS = 640, 480, 25
# ฟอร์แมต BGR: libcamera รุ่นบนบอร์ดนี้ (0.4.0, ISP ซอฟต์แวร์) ไม่รองรับ NV12 (not-negotiated) ที่ 640x480 ก็ใช้ไม่ได้
# libcamera ไม่สนใจ framerate ใน caps (ได้ ~120 fps) จึงลดเฟรมด้วย videorate
# gamma ของ GStreamer คือ out = in^(1/gamma): 1.67 เท่ากับ gamma 0.6 ในโค้ดเดิม
PIPELINE = (
    f"libcamerasrc ! video/x-raw,format=BGR,width={SRC_W},height={SRC_H} "
    f"! videorate drop-only=true ! video/x-raw,framerate={FPS}/1 "
    f"! videoscale ! video/x-raw,width={WIDTH},height={HEIGHT} "
    "! videoflip method=rotate-180 ! videoconvert ! videobalance saturation=1.3 "
    "! gamma gamma=1.67 ! videoconvert ! jpegenc quality=80 ! fdsink fd=1"
)


# โหมดแก้สีใน Python (เมื่อมี OpenCV): GStreamer ส่งภาพดิบ BGR ออกท่อ แล้ว colorfix.py แก้สี + เข้ารหัส JPEG
RAW_PIPELINE = (
    f"libcamerasrc ! video/x-raw,format=BGR,width={SRC_W},height={SRC_H} "
    f"! videorate drop-only=true ! video/x-raw,framerate={FPS}/1 ! fdsink fd=1"
)
FRAME_BYTES = SRC_W * SRC_H * 3


class Camera:
    def __init__(self):
        self.cond = threading.Condition()
        self.proc = None
        self.frame = None
        self.seq = 0
        self.viewers = 0
        self.error = ""
        self.stop_at = None

    # --- ผู้ดู ---
    def acquire(self):
        with self.cond:
            self.viewers += 1
            self.stop_at = None
            if self.proc is None:
                self._start()
        return not self.error

    def release(self):
        with self.cond:
            self.viewers -= 1
            if self.viewers <= 0:
                self.viewers = 0
                self.stop_at = time.time() + 1.5
                threading.Timer(2.0, self._maybe_stop).start()

    def next_frame(self, last_seq, timeout=5):
        with self.cond:
            self.cond.wait_for(
                lambda: (self.frame is not None and self.seq != last_seq) or self.proc is None, timeout)
            if self.proc is None:  # กล้องหยุดแล้ว ไม่ส่งเฟรมค้างซ้ำ
                return self.seq, None
            return self.seq, self.frame

    def shutdown(self):
        """ปิดกล้องทันที (ใช้ตอนเซิร์ฟเวอร์ถูกสั่งหยุด ไม่ให้ gst-launch ค้างถือกล้องไว้)"""
        with self.cond:
            self.viewers = 0
            self._stop()

    # --- ภายใน ---
    def _maybe_stop(self):
        with self.cond:
            if self.viewers == 0 and self.stop_at and time.time() >= self.stop_at:
                self._stop()

    def _start(self):
        self.error = ""
        self.frame = None
        if not shutil.which("gst-launch-1.0"):
            self.error = "ยังไม่ได้ติดตั้ง GStreamer (sudo apt install gstreamer1.0-tools gstreamer1.0-plugins-good gstreamer1.0-libcamera)"
            return
        import detect  # โหลดช้าบนบอร์ด จึงโหลดตอนเปิดกล้องครั้งแรก
        raw = detect.available()  # มี OpenCV + numpy: แก้สีในโปรแกรมได้
        self.proc = subprocess.Popen(
            ["gst-launch-1.0", "-q"] + (RAW_PIPELINE if raw else PIPELINE).split(),
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=0)
        threading.Thread(target=self._read_raw if raw else self._read, args=(self.proc,), daemon=True).start()

    def _stop(self):
        p, self.proc = self.proc, None
        if p:
            p.terminate()
            try:
                p.wait(3)
            except subprocess.TimeoutExpired:
                p.kill()
        self.cond.notify_all()

    def _publish(self, jpeg):
        with self.cond:
            self.frame = jpeg
            self.seq += 1
            self.cond.notify_all()

    def _finish(self, proc):
        err = (proc.stderr.read() or b"").decode("utf-8", "replace").strip()
        with self.cond:
            if self.proc is proc:  # จบเอง ไม่ใช่เราสั่งหยุด
                self.proc = None
                self.error = (err.splitlines()[-1] if err else "กล้องหยุดทำงาน")
                self.cond.notify_all()

    def _read_raw(self, proc):
        """อ่านภาพดิบ BGR ทีละเฟรม (ขนาดคงที่) -> แก้สี -> JPEG"""
        import cv2
        from colorfix import ColorFix
        import numpy as np
        fix = ColorFix()
        buf = bytearray(FRAME_BYTES)  # ใช้บัฟเฟอร์เดิมซ้ำ ไม่สร้างก้อน 3.5 MB ใหม่ทุกเฟรม
        view = memoryview(buf)
        while True:
            got = 0
            while got < FRAME_BYTES:
                n = proc.stdout.readinto(view[got:])
                if not n:
                    break
                got += n
            if got < FRAME_BYTES:
                break
            src = np.frombuffer(buf, np.uint8).reshape(SRC_H, SRC_W, 3)
            small = cv2.resize(src, (WIDTH, HEIGHT), interpolation=cv2.INTER_AREA)
            ok, jpg = cv2.imencode(".jpg", fix(small), [cv2.IMWRITE_JPEG_QUALITY, 80])
            if ok:
                self._publish(jpg.tobytes())
        self._finish(proc)

    def _read(self, proc):
        buf = b""
        while True:
            chunk = proc.stdout.read(65536)
            if not chunk:
                break
            buf += chunk
            while True:
                a = buf.find(b"\xff\xd8")
                if a < 0:
                    buf = b""
                    break
                b = buf.find(b"\xff\xd9", a + 2)
                if b < 0:
                    buf = buf[a:]
                    break
                with self.cond:
                    self.frame = buf[a:b + 2]
                    self.seq += 1
                    self.cond.notify_all()
                buf = buf[b + 2:]
        err = (proc.stderr.read() or b"").decode("utf-8", "replace").strip()
        with self.cond:
            if self.proc is proc:  # จบเอง ไม่ใช่เราสั่งหยุด
                self.proc = None
                self.error = (err.splitlines()[-1] if err else "กล้องหยุดทำงาน")
                self.cond.notify_all()
