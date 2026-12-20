"""คุยกับ STM32U585 ผ่าน arduino-router (MsgPack-RPC บน unix socket)

ไม่มี pip บนบอร์ด จึงเขียน MsgPack ส่วนที่ต้องใช้เอง  รูปแบบข้อความ:
  ส่ง  [0, msgid, "ชื่อเมธอด", [พารามิเตอร์...]]      รับ  [1, msgid, error, result]
เมธอดที่เรียกได้ถูกประกาศไว้ใน mcu/atd5_io/atd5_io.ino
"""
import socket
import struct
import threading

SOCK = "/var/run/arduino-router.sock"
_lock = threading.Lock()
_msgid = 0


def pack(o):
    if o is None:
        return b"\xc0"
    if o is True:
        return b"\xc3"
    if o is False:
        return b"\xc2"
    if isinstance(o, int):
        if 0 <= o < 128:
            return bytes([o])
        if -32 <= o < 0:
            return struct.pack("b", o)
        if o >= 0:
            return b"\xce" + struct.pack(">I", o) if o < 2**32 else b"\xcf" + struct.pack(">Q", o)
        return b"\xd3" + struct.pack(">q", o)
    if isinstance(o, float):
        return b"\xcb" + struct.pack(">d", o)
    if isinstance(o, str):
        b = o.encode()
        n = len(b)
        if n < 32:
            return bytes([0xA0 | n]) + b
        return (b"\xd9" + bytes([n]) if n < 256 else b"\xda" + struct.pack(">H", n)) + b
    if isinstance(o, (list, tuple)):
        n = len(o)
        head = bytes([0x90 | n]) if n < 16 else b"\xdc" + struct.pack(">H", n)
        return head + b"".join(pack(x) for x in o)
    raise TypeError(type(o))


def unpack(buf, i=0):
    """คืน (ค่า, ตำแหน่งถัดไป)  ถ้าข้อมูลยังมาไม่ครบจะยก IndexError/struct.error"""
    t = buf[i]
    i += 1
    if t < 0x80:
        return t, i
    if t >= 0xE0:
        return t - 256, i
    if 0xA0 <= t <= 0xBF:
        n = t & 0x1F
        if i + n > len(buf):
            raise IndexError
        return buf[i:i + n].decode("utf-8", "replace"), i + n
    if 0x90 <= t <= 0x9F:
        return _arr(buf, i, t & 0x0F)
    if 0x80 <= t <= 0x8F:
        return _map(buf, i, t & 0x0F)
    fixed = {0xCC: ">B", 0xCD: ">H", 0xCE: ">I", 0xCF: ">Q", 0xD0: ">b", 0xD1: ">h",
             0xD2: ">i", 0xD3: ">q", 0xCA: ">f", 0xCB: ">d"}
    if t in fixed:
        v = struct.unpack_from(fixed[t], buf, i)[0]
        return v, i + struct.calcsize(fixed[t])
    if t == 0xC0:
        return None, i
    if t == 0xC2:
        return False, i
    if t == 0xC3:
        return True, i
    if t in (0xD9, 0xC4):
        n = buf[i]
        i += 1
    elif t in (0xDA, 0xC5):
        n = struct.unpack_from(">H", buf, i)[0]
        i += 2
    elif t in (0xDB, 0xC6):
        n = struct.unpack_from(">I", buf, i)[0]
        i += 4
    elif t == 0xDC:
        return _arr(buf, i + 2, struct.unpack_from(">H", buf, i)[0])
    elif t == 0xDE:
        return _map(buf, i + 2, struct.unpack_from(">H", buf, i)[0])
    else:
        raise ValueError(f"msgpack type 0x{t:02x} ไม่รองรับ")
    if i + n > len(buf):
        raise IndexError
    raw = buf[i:i + n]
    return (raw.decode("utf-8", "replace") if t in (0xD9, 0xDA, 0xDB) else bytes(raw)), i + n


def _arr(buf, i, n):
    out = []
    for _ in range(n):
        v, i = unpack(buf, i)
        out.append(v)
    return out, i


def _map(buf, i, n):
    out = {}
    for _ in range(n):
        k, i = unpack(buf, i)
        v, i = unpack(buf, i)
        out[k] = v
    return out, i


class McuError(Exception):
    """ข้อความภาษาไทยที่แสดงบนหน้าเว็บได้เลย"""


def call(method, *params, timeout=4.0):
    global _msgid
    with _lock:
        _msgid = (_msgid + 1) & 0x7FFFFFFF
        mid = _msgid
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.settimeout(timeout)
        try:
            s.connect(SOCK)
            s.sendall(pack([0, mid, method, list(params)]))
            buf = b""
            while True:
                try:
                    msg, _ = unpack(buf)
                    if isinstance(msg, list) and len(msg) == 4 and msg[0] == 1 and msg[1] == mid:
                        break
                    buf = b""  # ข้อความอื่นที่ไม่ใช่คำตอบของเรา
                except (IndexError, struct.error):
                    pass
                chunk = s.recv(4096)
                if not chunk:
                    raise McuError("router ปิดการเชื่อมต่อ")
                buf += chunk
        except PermissionError:
            raise McuError("ผู้ใช้ arduino ยังไม่อยู่ในกลุ่ม arduino-router (sudo usermod -aG arduino-router arduino แล้วรีบูต)")
        except FileNotFoundError:
            raise McuError("ไม่พบ arduino-router (บริการนี้ยังไม่ทำงาน)")
        except socket.timeout:
            raise McuError("MCU ไม่ตอบ (ยังไม่ได้แฟลชสเก็ตช์ atd5_io ลง STM32?)")
        except OSError as e:
            raise McuError(f"คุยกับ router ไม่ได้: {e}")
        finally:
            s.close()
    err, result = msg[2], msg[3]
    if err:
        text = err[1] if isinstance(err, list) and len(err) > 1 else str(err)
        raise McuError(f"MCU ตอบผิดพลาด: {text} (ยังไม่ได้แฟลชสเก็ตช์ atd5_io ลง STM32?)")
    return result


def io_mode(pin, mode):
    return call("io_mode", int(pin), int(mode))


def io_write(pin, value):
    return call("io_write", int(pin), 1 if value else 0)


def io_read():
    return [c == "1" for c in call("io_read")]


def an_read():
    return [int(v) for v in str(call("an_read")).split(",") if v != ""]


def i2c_scan(ch):
    r = str(call("i2c_scan", int(ch), timeout=10.0))
    if r == "-1":
        raise McuError("ช่อง I2C ไม่ถูกต้อง")
    return [int(v) for v in r.split(",") if v != ""]
