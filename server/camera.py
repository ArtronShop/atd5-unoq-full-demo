"""ภาพสดจากกล้อง CSI (IMX219) ด้วย GStreamer + libcamera ส่งเป็น MJPEG

ต้องมี gst-launch-1.0 (apt: gstreamer1.0-tools, gstreamer1.0-plugins-good, gstreamer1.0-libcamera)
กล้องใช้ได้ทีละโปรแกรม จึงเปิดเมื่อมีผู้ดู และปิดเมื่อไม่มีผู้ดู
"""
import shutil
import subprocess
import threading
import time

WIDTH, HEIGHT, FPS = 800, 480, 25
# gamma ของ GStreamer คือ out = in^(1/gamma): 1.67 เท่ากับ gamma 0.6 ในโค้ดเดิม
PIPELINE = (
    f"libcamerasrc ! video/x-raw,format=NV12,width={WIDTH},height={HEIGHT},framerate={FPS}/1 "
    "! videoflip method=rotate-180 ! videoconvert ! videobalance saturation=1.3 "
    "! gamma gamma=1.67 ! videoconvert ! jpegenc quality=80 ! fdsink fd=1"
)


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
                self.stop_at = time.time() + 3
                threading.Timer(3.5, self._maybe_stop).start()

    def next_frame(self, last_seq, timeout=5):
        with self.cond:
            self.cond.wait_for(lambda: self.seq != last_seq or self.proc is None, timeout)
            return self.seq, self.frame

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
        self.proc = subprocess.Popen(
            ["gst-launch-1.0", "-q"] + PIPELINE.split(),
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=0)
        threading.Thread(target=self._read, args=(self.proc,), daemon=True).start()

    def _stop(self):
        p, self.proc = self.proc, None
        if p:
            p.terminate()
            try:
                p.wait(3)
            except subprocess.TimeoutExpired:
                p.kill()
        self.cond.notify_all()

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
