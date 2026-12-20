"""ตรวจจับวัตถุทั่วไปด้วย MobileNet-SSD (Caffe) ผ่าน OpenCV DNN

ต้องมี python3-opencv (apt) ถ้าไม่มี หน้ากล้องยังดูภาพสดได้ แต่เปิดการตรวจจับไม่ได้
โมเดลเป็นของ chuanqi305/MobileNet-SSD (MIT) ฝึกด้วย PASCAL VOC 20 คลาส ขนาด 300x300
"""
import os
import threading

cv2 = None
np = None
_tried = False

MODELS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "models")
LABELS = ["background", "เครื่องบิน", "จักรยาน", "นก", "เรือ", "ขวด", "รถบัส", "รถยนต์", "แมว",
          "เก้าอี้", "วัว", "โต๊ะ", "สุนัข", "ม้า", "มอเตอร์ไซค์", "คน", "ต้นไม้", "แกะ", "โซฟา",
          "รถไฟ", "จอทีวี"]

_net = None
_lock = threading.Lock()


def available():
    """โหลด OpenCV ตอนเรียกครั้งแรก (import ช้าบนบอร์ด จึงไม่โหลดตอนเปิดเซิร์ฟเวอร์)"""
    global cv2, np, _tried
    if not _tried:
        _tried = True
        try:
            import cv2 as _cv2
            import numpy as _np
            cv2, np = _cv2, _np
        except ImportError:
            pass
    return cv2 is not None


def _load():
    global _net
    if _net is None:
        _net = cv2.dnn.readNetFromCaffe(os.path.join(MODELS, "MobileNetSSD_deploy.prototxt"),
                                        os.path.join(MODELS, "MobileNetSSD_deploy.caffemodel"))
    return _net


def detect(jpeg, min_conf=0.5):
    """รับ JPEG คืนรายการ {label, conf, x, y, w, h} (พิกัด 0..1 เทียบขนาดภาพ)"""
    img = cv2.imdecode(np.frombuffer(jpeg, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        return []
    blob = cv2.dnn.blobFromImage(cv2.resize(img, (300, 300)), 0.007843, (300, 300), 127.5)
    with _lock:  # โมเดลเดียวใช้ร่วมกัน ให้ทำทีละงาน
        net = _load()
        net.setInput(blob)
        out = net.forward()
    res = []
    for i in range(out.shape[2]):
        conf = float(out[0, 0, i, 2])
        cls = int(out[0, 0, i, 1])
        if conf < min_conf or not 0 < cls < len(LABELS):
            continue
        x1, y1, x2, y2 = (max(0.0, min(1.0, float(v))) for v in out[0, 0, i, 3:7])
        res.append({"label": LABELS[cls], "conf": round(conf, 2), "x": x1, "y": y1, "w": x2 - x1, "h": y2 - y1})
    return res
