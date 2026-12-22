#!/usr/bin/env python3
"""เซิร์ฟเวอร์ ATD5 UNO Q: เสิร์ฟเว็บที่ build แล้ว + API ของบอร์ด (ใช้ไลบรารีมาตรฐานของ Python เท่านั้น)

ค่าเริ่มต้นฟังเฉพาะ 127.0.0.1 เพราะ API สั่ง WiFi/บลูทูธได้ ถ้าเปิดให้เครื่องอื่นใช้ต้องใส่ --lan เอง
"""
import argparse
import json
import mimetypes
import os
import select
import signal
import socket
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import detect  # noqa: E402
import mcu  # noqa: E402
import system  # noqa: E402
import usbinfo  # noqa: E402
import wireless  # noqa: E402
from camera import Camera  # noqa: E402

camera = Camera()
CFG = {"web": "", "lan": False, "port": 7777}


# ตรวจจับวัตถุอย่างน้อยทุกกี่วินาที (นับจากต้นรอบก่อน)
DETECT_INTERVAL = 0.8


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "atd5"

    def log_message(self, fmt, *args):
        sys.stderr.write("%s %s\n" % (self.address_string(), fmt % args))

    # ---------- ตัวช่วย ----------
    def _host_ok(self):
        if CFG["lan"]:
            return True
        host = (self.headers.get("Host") or "").rsplit(":", 1)[0].strip("[]").lower()
        return host in ("localhost", "127.0.0.1", "::1")  # กัน DNS rebinding

    def _origin_ok(self):
        origin = self.headers.get("Origin")
        if not origin:
            return True
        return urlparse(origin).netloc == self.headers.get("Host")

    def _json(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n > 65536:
            return {}
        try:
            return json.loads(self.rfile.read(n) or b"{}")
        except ValueError:
            return {}

    # ---------- GET ----------
    def do_GET(self):
        if not self._host_ok():
            return self._json({"error": "forbidden"}, 403)
        path = urlparse(self.path).path
        if path == "/api/usb":
            return self._json({"devices": usbinfo.list_devices()})
        if path == "/api/usb/stream":
            return self._usb_stream()
        if path == "/api/wifi/status":
            return self._json(wireless.wifi_status())
        if path == "/api/wifi/scan":
            return self._json(wireless.wifi_scan())
        if path == "/api/bt/devices":
            return self._json(wireless.bt_devices())
        if path == "/api/camera/status":
            return self._json({"error": camera.error, "running": camera.proc is not None,
                               "detect": detect.available(), "detect_error": detect.error})
        if path == "/api/camera/detect":
            return self._detect_stream()
        if path == "/api/system/stats":
            return self._json(system.stats())
        if path == "/api/system/autostart":
            return self._json({"on": system.autostart_get()})
        if path == "/api/mcu/status":
            return self._json(dict(mcu.flash_state))
        if path == "/api/mcu/io":
            return self._mcu(lambda: {"ok": True, "values": mcu.io_read()})
        if path == "/api/mcu/analog":
            return self._mcu(lambda: {"ok": True, "values": mcu.an_read()})
        if path == "/api/camera/stream":
            return self._camera_stream()
        if path.startswith("/api/"):
            return self._json({"error": "not found"}, 404)
        return self._static(path)

    # ---------- POST ----------
    def do_POST(self):
        if not self._host_ok() or not self._origin_ok():
            return self._json({"error": "forbidden"}, 403)
        path = urlparse(self.path).path
        b = self._body()
        routes = {
            "/api/wifi/connect": lambda: wireless.wifi_connect(str(b.get("ssid", "")), str(b.get("password", ""))),
            "/api/wifi/disconnect": wireless.wifi_disconnect,
            "/api/wifi/forget": lambda: wireless.wifi_forget(str(b.get("ssid", ""))),
            "/api/bt/scan": wireless.bt_scan,
            "/api/bt/power": lambda: wireless.bt_power(bool(b.get("on"))),
            "/api/bt/connect": lambda: wireless.bt_connect(str(b.get("mac", ""))),
            "/api/bt/disconnect": lambda: wireless.bt_disconnect(str(b.get("mac", ""))),
            "/api/system/autostart": lambda: {"on": system.autostart_set(bool(b.get("on")))},
            "/api/system/exit-kiosk": system.exit_kiosk,
            "/api/mcu/flash": lambda: mcu.flash(),
            "/api/mcu/io/mode": lambda: self._mcu_result(lambda: mcu.io_mode(b.get("pin"), b.get("mode"))),
            "/api/mcu/io/write": lambda: self._mcu_result(lambda: mcu.io_write(b.get("pin"), b.get("value"))),
            "/api/mcu/i2c/scan": lambda: self._mcu_result(
                lambda: {"found": mcu.i2c_scan(b.get("channel"))}),
        }
        fn = routes.get(path)
        if not fn:
            return self._json({"error": "not found"}, 404)
        self._json(fn())

    # ---------- MCU ----------
    def _mcu_result(self, fn):
        """รันคำสั่ง MCU แล้วห่อผลเป็น {ok, ...} พร้อมข้อความผิดพลาดภาษาไทย"""
        try:
            r = fn()
            return {"ok": True, **r} if isinstance(r, dict) else {"ok": bool(r)}
        except (mcu.McuError, TypeError, ValueError) as e:
            return {"ok": False, "error": str(e) if isinstance(e, mcu.McuError) else "พารามิเตอร์ไม่ถูกต้อง"}

    def _mcu(self, fn):
        return self._json(self._mcu_result(fn))

    # ---------- สตรีม ----------
    def _detect_stream(self):
        """SSE: ส่งผลตรวจจับวัตถุจากภาพล่าสุดของกล้อง (ตรวจเฟรมที่ใหม่ที่สุดเท่านั้น เฟรมเก่าทิ้ง)"""
        if not detect.available():
            return self._json({"error": detect.error}, 503)
        if not camera.acquire():
            camera.release()
            return self._json({"error": camera.error}, 503)
        try:
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "close")
            self.end_headers()
            seq = -1
            while True:
                t_loop = time.time()
                seq, frame = camera.next_frame(seq)
                if camera.proc is None:  # กล้องหยุดแล้ว
                    frame = None
                if frame is None:
                    msg = {"error": camera.error or "กล้องไม่ส่งภาพ"}
                else:
                    t0 = time.time()
                    msg = {"boxes": detect.detect(frame), "ms": int((time.time() - t0) * 1000)}
                self.wfile.write(b"data: " + json.dumps(msg, ensure_ascii=False).encode() + b"\n\n")
                self.wfile.flush()
                if frame is None:
                    break
                # ตรวจไม่ทุกเฟรม: เว้นให้ครบ DETECT_INTERVAL ต่อรอบ เฟรมที่มาระหว่างรอทิ้งไป
                # (โมเดลช้า ~0.4 วินาทีต่อภาพ ถ้าตรวจต่อเนื่องจะกิน CPU ไป 1 คอร์เต็ม)
                # รอเป็นช่วงสั้นๆ และเช็กว่าหน้าเว็บยังเชื่อมอยู่ จะได้ปล่อยกล้องเร็วเมื่อออกจากหน้า
                while time.time() - t_loop < DETECT_INTERVAL:
                    if self._client_gone():
                        return
                    time.sleep(0.1)
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass
        except Exception as e:  # โมเดลโหลดไม่ได้ ฯลฯ ให้ฝั่งเว็บเห็นข้อความ
            try:
                self.wfile.write(b"data: " + json.dumps({"error": f"ตรวจจับไม่ได้: {e}"}, ensure_ascii=False).encode() + b"\n\n")
            except OSError:
                pass
        finally:
            camera.release()
            self.close_connection = True

    def _client_gone(self):
        """ฝั่งเว็บปิดการเชื่อมต่อแล้วหรือยัง (อ่านได้แต่ได้ 0 ไบต์ = ปิดแล้ว) ใช้กับสตรีมที่ไม่ได้เขียนถี่ๆ"""
        try:
            r, _, _ = select.select([self.connection], [], [], 0)
            return bool(r) and self.connection.recv(1, socket.MSG_PEEK) == b""
        except OSError:
            return True

    def _usb_stream(self):
        """Server-Sent Events: ส่งรายการใหม่เมื่อมีอุปกรณ์เสียบหรือถอด"""
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()
        last, beat = None, 0
        try:
            while True:
                cur = usbinfo.list_devices()
                if cur != last:
                    self.wfile.write(b"data: " + json.dumps({"devices": cur}, ensure_ascii=False).encode() + b"\n\n")
                    self.wfile.flush()
                    last = cur
                elif time.time() - beat > 15:
                    self.wfile.write(b": ping\n\n")
                    self.wfile.flush()
                    beat = time.time()
                time.sleep(1)
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass
        self.close_connection = True

    def _camera_stream(self):
        if not camera.acquire():
            camera.release()
            return self._json({"error": camera.error}, 503)
        try:
            seq, frame = camera.next_frame(-1, timeout=8)
            if frame is None:
                return self._json({"error": camera.error or "กล้องไม่ส่งภาพ"}, 503)
            self.send_response(200)
            self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "close")
            self.end_headers()
            while frame is not None:
                self.wfile.write(b"--frame\r\nContent-Type: image/jpeg\r\nContent-Length: %d\r\n\r\n" % len(frame))
                self.wfile.write(frame + b"\r\n")
                seq, frame = camera.next_frame(seq)
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass
        finally:
            camera.release()
            self.close_connection = True

    # ---------- ไฟล์เว็บ ----------
    def _static(self, path):
        root = os.path.realpath(CFG["web"])
        rel = os.path.normpath(path.lstrip("/"))
        full = os.path.realpath(os.path.join(root, rel))
        if not (full == root or full.startswith(root + os.sep)):
            return self._json({"error": "forbidden"}, 403)
        status = 200
        if os.path.isdir(full):
            full = os.path.join(full, "index.html")
        if not os.path.isfile(full):
            # หน้าที่ไม่มีไฟล์จริง ให้ SvelteKit จัดการเส้นทางเอง (ไฟล์ที่มีนามสกุลคือ 404 จริง)
            if os.path.splitext(rel)[1]:
                return self._json({"error": "not found"}, 404)
            full, status = os.path.join(root, "200.html"), 200
            if not os.path.isfile(full):
                return self._json({"error": "ยังไม่ได้ build เว็บ"}, 404)
        ctype = mimetypes.guess_type(full)[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/javascript", "application/json"):
            ctype += "; charset=utf-8"
        with open(full, "rb") as f:
            data = f.read()
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        # ไฟล์ใน _app/immutable ชื่อมีแฮช เก็บแคชได้ ที่เหลือต้องเช็กใหม่ทุกครั้ง
        self.send_header("Cache-Control", "public, max-age=31536000, immutable" if "/_app/immutable/" in path else "no-cache")
        self.end_headers()
        self.wfile.write(data)


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=int(os.environ.get("PORT", 7777)))
    ap.add_argument("--web", default=os.path.join(here, "..", "web"))
    ap.add_argument("--lan", action="store_true", help="ฟังทุกเครือข่าย (ไม่ปลอดภัย: ใครใน LAN ก็สั่งบอร์ดได้)")
    a = ap.parse_args()
    CFG.update(web=a.web, lan=a.lan, port=a.port)
    ThreadingHTTPServer.daemon_threads = True
    srv = ThreadingHTTPServer(("0.0.0.0" if a.lan else "127.0.0.1", a.port), Handler)
    print(f"ATD5 server: http://{'0.0.0.0' if a.lan else '127.0.0.1'}:{a.port}  web={os.path.realpath(a.web)}", flush=True)
    # โหลด OpenCV ล่วงหน้าเบื้องหลัง: import ครั้งแรกบนบอร์ดนี้ใช้ ~5.5 วินาที ถ้ารอให้ผู้ใช้เปิดหน้ากล้องก่อน
    # จะรอนาน (วัดบนบอร์ดจริง: เปิดกล้องครั้งแรกหลังเซิร์ฟเวอร์เริ่ม 6.1 วินาที เทียบกับ 0.7 วินาทีเมื่อโหลดแล้ว)
    # หน่วง 20 วินาทีให้ช่วงบูตไม่ติดขัด ถ้ามีคนเปิดกล้องก่อนก็ใช้ล็อกเดียวกัน รอแค่ส่วนที่เหลือ
    # แลกกับ RAM ที่กินค้างราว 100-150 MB (ตั้ง ATD5_PRELOAD=0 เพื่อปิด)
    if os.environ.get("ATD5_PRELOAD", "1") != "0":
        preload = threading.Timer(20, detect.available)
        preload.daemon = True  # ไม่ให้ค้างตอนสั่งหยุดเซิร์ฟเวอร์
        preload.start()
    # stop.sh ส่ง SIGTERM: แปลงเป็นการออกปกติ เพื่อให้ปิด gst-launch ของกล้องก่อน
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    try:
        srv.serve_forever()
    except (KeyboardInterrupt, SystemExit):
        pass
    finally:
        camera.shutdown()


if __name__ == "__main__":
    main()
