"""แก้สีภาพกล้อง IMX219 (ไม่มีไฟล์จูนสี ภาพดิบจึงจาง เทา และเพี้ยน)

ยกอัลกอริทึมมาจาก reference/camera-face-detector-main.py ที่ผู้ใช้จูนแล้ว:
  1. พลิกภาพ 180 องศา (กล้องติดกลับหัว)
  2. ลบ "ฐานสีดำ" ของเซนเซอร์  3. สมดุลสีขาว (gray-world ผสม neutral-patch)
  4. ดึงจุดขาวไปที่ ~235 แล้วใช้ gamma  5. เพิ่มความอิ่มของสี
สถิติคำนวณจากภาพย่อทุก `every` เฟรมและปรับทีละน้อยเพื่อไม่ให้ภาพกะพริบ
ต้องมี OpenCV + numpy (เรียกหลังตรวจด้วย detect.available())
"""
import cv2
import numpy as np


class ColorFix:
    def __init__(self, gamma=0.6, saturation=1.3, smooth=0.1, every=3):
        self.gamma, self.smooth, self.every = gamma, smooth, every
        self.values = np.arange(256, dtype=np.float32)
        luma = np.array([[0.114, 0.587, 0.299]], dtype=np.float32)  # B, G, R
        self.sat = (saturation * np.eye(3, dtype=np.float32)
                    + (1.0 - saturation) * np.ones((3, 1), dtype=np.float32) @ luma)
        self.saturation = saturation
        self.black = np.array([25.0, 15.0, 26.0], dtype=np.float32)  # ค่าเริ่มต้นที่วัดได้กับกล้องนี้ (B, G, R)
        self.gains = np.array([1.0, 1.095, 1.24], dtype=np.float32)
        self.mult = 3.5
        self.lut = None
        self.count = 0

    def _make_lut(self):
        scaled = np.clip((self.values[:, None] - self.black[None, :]).clip(min=0)
                         * (self.gains * self.mult)[None, :] / 255.0, 0, 1)
        return (255.0 * scaled ** self.gamma).astype(np.uint8).reshape(256, 1, 3)

    def _update(self, frame):
        s = frame[::8, ::8].reshape(-1, 3).astype(np.float32)
        black = np.clip(np.percentile(s, 0.5, axis=0), 0, 45)
        z = np.clip(s - black, 0, None)
        mean = z.mean(axis=0) + 1e-3
        gw = mean.mean() / mean
        y = z.mean(axis=1)
        lo, hi = np.percentile(y, [70, 97])
        ok = (y >= lo) & (y <= hi) & (z.max(axis=1) < 245)
        if ok.sum() > 200:
            m = z[ok].mean(axis=0) + 1e-3
            gains = np.sqrt(gw * (m.max() / m))
        else:
            gains = gw
        gains = np.clip(gains / gains[0], 0.6, 2.0)
        p995 = np.percentile((z * gains).mean(axis=1), 99.5)
        mult = float(np.clip(235.0 / max(p995, 1.0), 1.0, 4.0))
        k = self.smooth
        self.black = self.black + k * (black - self.black)
        self.gains = self.gains + k * (gains - self.gains)
        self.mult = self.mult + k * (mult - self.mult)

    def __call__(self, frame):
        frame = cv2.flip(frame, -1)
        if self.lut is None:
            for _ in range(40):  # เฟรมแรก: ปรับสถิติให้ลงตัวก่อน ไม่งั้นภาพช่วงแรกสว่างจ้า
                self._update(frame)
        if self.lut is None or self.count % self.every == 0:
            self._update(frame)
            self.lut = self._make_lut()
        self.count += 1
        frame = cv2.LUT(frame, self.lut)
        if self.saturation != 1.0:
            frame = cv2.transform(frame, self.sat)
        return frame
