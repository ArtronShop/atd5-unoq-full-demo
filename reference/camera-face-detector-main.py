# SPDX-FileCopyrightText: Copyright (C) Arduino s.r.l. and/or its affiliated companies
#
# SPDX-License-Identifier: MPL-2.0

from arduino.app_utils import App
from arduino.app_bricks.web_ui import WebUI
from arduino.app_bricks.video_objectdetection import VideoObjectDetection
from datetime import datetime, UTC

import cv2
import numpy as np
from arduino.app_peripherals.camera import CSICamera
from arduino.app_peripherals.camera import csi_camss_discovery

# 1) สี: บังคับ libcamera ให้ส่ง NV12 แทน R8 (สีเทา)
# ต้องมี "! identity" ปิดท้าย เพื่อไม่ให้ caps ของเรากับ caps ที่ brick ต่อตามมาติดกันตรงๆ
# (ติดกันแล้ว libcamera ถอยไปใช้ 3200x2400 R8 และเปิดกล้องไม่ได้)
_orig_source = csi_camss_discovery.gstreamer_source
csi_camss_discovery.gstreamer_source = lambda cam_id: (
    _orig_source(cam_id) + f" ! video/x-raw,format=NV12,width={W},height={H},framerate={FPS}/1 ! queue leaky=downstream max-size-buffers=1 max-size-bytes=0 max-size-time=0 ! videoconvert n-threads=4 ! video/x-raw,format=BGR ! identity"
)

# 2-3) แก้ภาพหลังรับเฟรม (libcamera ในแอปนี้ไม่ปรับสีให้ ภาพดิบจึงจาง เทา และอมม่วง)
#   1. ลบ "ฐานสีดำ" ของเซนเซอร์ (ช่องแดง/น้ำเงินราว 25 เขียวราว 15 จาก 255) ตัวนี้ทำให้ภาพจางและสีเพี้ยน
#   2. สมดุลสีขาว: ผสมผลของ gray-world (ค่าเฉลี่ยทั้งภาพ) กับ neutral-patch (พื้นที่สว่างที่ไม่มีสี เช่น เสื้อขาว)
#   3. เพิ่มความสว่างอัตโนมัติ (ดึงจุดขาวไปที่ ~235) แล้วใช้ gamma
#   4. เพิ่มความอิ่มของสี
# ค่าสถิติคำนวณจากภาพย่อทุก STATS_EVERY เฟรม และปรับทีละน้อยเพื่อไม่ให้ภาพกะพริบ
GAMMA = 0.6                  # ต่ำลง = สว่างขึ้น/จางลง, สูงขึ้น = เข้มขึ้น (0.5-0.7)
SATURATION = 1.3             # 1.0 = ไม่เพิ่ม
SMOOTH = 0.1                 # 0..1 ยิ่งมากยิ่งปรับเร็ว
STATS_EVERY = 3              # คำนวณสถิติทุกกี่เฟรม
_VALUES = np.arange(256, dtype=np.float32)
_LUMA_BGR = np.array([[0.114, 0.587, 0.299]], dtype=np.float32)
_SAT_MATRIX = (SATURATION * np.eye(3, dtype=np.float32)
               + (1.0 - SATURATION) * np.ones((3, 1), dtype=np.float32) @ _LUMA_BGR)
_black = np.array([25.0, 15.0, 26.0], dtype=np.float32)    # B, G, R (ค่าเริ่มต้นที่วัดได้กับกล้องนี้)
_gains = np.array([1.0, 1.095, 1.24], dtype=np.float32)
_mult = 3.5
_lut = None
_count = 0

def _make_lut():
    scaled = np.clip((_VALUES[:, None] - _black[None, :]).clip(min=0) * (_gains * _mult)[None, :] / 255.0, 0, 1)
    return (255.0 * scaled ** GAMMA).astype(np.uint8).reshape(256, 1, 3)

def _update_stats(frame):
    global _black, _gains, _mult
    s = frame[::8, ::8].reshape(-1, 3).astype(np.float32)               # B, G, R
    black = np.clip(np.percentile(s, 0.5, axis=0), 0, 45)
    z = np.clip(s - black, 0, None)
    mean = z.mean(axis=0) + 1e-3
    gw = mean.mean() / mean                                            # gray-world
    y = z.mean(axis=1)
    lo, hi = np.percentile(y, [70, 97])
    ok = (y >= lo) & (y <= hi) & (z.max(axis=1) < 245)
    if ok.sum() > 200:
        m = z[ok].mean(axis=0) + 1e-3
        gains = np.sqrt(gw * (m.max() / m))                            # ผสมสองวิธี
    else:
        gains = gw
    gains = np.clip(gains / gains[0], 0.6, 2.0)                        # เทียบกับช่องน้ำเงิน
    p995 = np.percentile((z * gains).mean(axis=1), 99.5)
    mult = float(np.clip(235.0 / max(p995, 1.0), 1.0, 4.0))
    _black = _black + SMOOTH * (black - _black)
    _gains = _gains + SMOOTH * (gains - _gains)
    _mult = _mult + SMOOTH * (mult - _mult)

def fix_frame(frame):
    global _lut, _count
    frame = cv2.flip(frame, -1)                                        # พลิก 180 องศา
    if _lut is None or _count % STATS_EVERY == 0:
        _update_stats(frame)
        _lut = _make_lut()
    _count += 1
    frame = cv2.LUT(frame, _lut)
    if SATURATION != 1.0:
        frame = cv2.transform(frame, _SAT_MATRIX)
    return frame

# W, H, FPS = 1280, 720, 30
# โมเดลตรวจจับหน้าใช้เวลา ~110 ms ต่อเฟรม (รับได้ราว 9-10 เฟรม/วินาที)
# ส่งภาพเร็วกว่านั้น เฟรมจะไปรอคิวใน runner และภาพหน่วง จึงตั้งไว้ที่ 10
W, H, FPS = 800, 480, 25

camera = CSICamera(resolution=(W, H), fps=FPS, adjustments=fix_frame)
# camera = CSICamera(resolution=(W, H), fps=FPS)

ui = WebUI()
# detection_stream = VideoObjectDetection(confidence=0.5, debounce_sec=0.0)
detection_stream = VideoObjectDetection(camera=camera, confidence=0.5, debounce_sec=0.0)

ui.on_message("override_th", lambda sid, threshold: detection_stream.override_threshold(threshold))

# Example usage: Register a callback for when a specific object is detected
def face_detected():
  pass  # Implement your logic here, e.g., send a notification

detection_stream.on_detect("face", face_detected)

# Example usage: Register a callback for when all objects are detected
def send_detections_to_ui(detections: dict):
  for key, values in detections.items():
    for value in values:
      entry = {
        "content": key,
        "confidence": value.get("confidence"),
        "timestamp": datetime.now(UTC).isoformat()
      }
      ui.send_message("detection", message=entry)

detection_stream.on_detect_all(send_detections_to_ui)

App.run()
