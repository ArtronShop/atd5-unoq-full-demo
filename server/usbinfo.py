"""อ่านรายการอุปกรณ์ USB จาก /sys/bus/usb/devices (ไม่ต้องใช้ root)"""
import os

SYS = "/sys/bus/usb/devices"
USB_IDS = ["/usr/share/misc/usb.ids", "/var/lib/usbutils/usb.ids", "/usr/share/hwdata/usb.ids"]
_names = None


def _load_ids():
    """โหลดชื่อผู้ผลิต/รุ่นจาก usb.ids (ถ้ามี) ใช้เป็นชื่อสำรองเมื่ออุปกรณ์ไม่บอกชื่อเอง"""
    global _names
    if _names is not None:
        return _names
    _names = {}
    for path in USB_IDS:
        if not os.path.exists(path):
            continue
        vendor = None
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                if line.startswith("#") or not line.strip():
                    continue
                if line.startswith("\t\t"):
                    continue
                if line.startswith("\t"):
                    if vendor:
                        pid, _, name = line.strip().partition("  ")
                        _names[(vendor, pid)] = name
                elif line[0] in "0123456789abcdef":
                    vendor, _, name = line.strip().partition("  ")
                    _names[(vendor, None)] = name
                else:
                    vendor = None  # ถึงส่วนอื่นของไฟล์ (รายการ class)
        break
    return _names


def _read(dev, name):
    try:
        with open(os.path.join(SYS, dev, name), encoding="utf-8", errors="replace") as f:
            return f.read().strip()
    except OSError:
        return ""


CLASSES = {
    "01": "เสียง", "03": "เมาส์/คีย์บอร์ด", "07": "เครื่องพิมพ์", "08": "หน่วยความจำ",
    "09": "ฮับ", "0e": "กล้อง", "e0": "ไร้สาย/บลูทูธ", "ff": "เฉพาะผู้ผลิต",
}


def _kind(dev, dclass):
    """ถ้าคลาสของอุปกรณ์เป็น 00 ให้ดูคลาสของ interface แรก"""
    if dclass and dclass != "00":
        return CLASSES.get(dclass, "")
    try:
        for entry in sorted(os.listdir(SYS)):
            if entry.startswith(dev + ":"):
                return CLASSES.get(_read(entry, "bInterfaceClass"), "")
    except OSError:
        pass
    return ""


def list_devices():
    """คืนรายการอุปกรณ์ (ไม่รวม root hub) เรียงตามพอร์ต"""
    out = []
    try:
        entries = sorted(os.listdir(SYS))
    except OSError:
        return out
    names = _load_ids()
    for dev in entries:
        if ":" in dev or dev.startswith("usb"):
            continue
        vid, pid = _read(dev, "idVendor"), _read(dev, "idProduct")
        if not vid:
            continue
        product = _read(dev, "product") or names.get((vid, pid), "")
        vendor = _read(dev, "manufacturer") or names.get((vid, None), "")
        try:
            speed = float(_read(dev, "speed"))
        except ValueError:
            speed = 0
        out.append({
            "port": dev,
            "vid": vid,
            "pid": pid,
            "name": product or f"อุปกรณ์ {vid}:{pid}",
            "vendor": vendor,
            "speed": speed,
            "kind": _kind(dev, _read(dev, "bDeviceClass")),
        })
    return out
