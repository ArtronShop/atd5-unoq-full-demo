"""ข้อมูลระบบสำหรับหน้า About: CPU, RAM, พื้นที่ดิสก์, ข้อมูลเครื่อง และสวิตช์เริ่มอัตโนมัติ"""
import glob
import os
import platform
import shutil
import socket
import time

_prev = None
HOME = os.path.expanduser("~")
AUTOSTART = os.path.join(HOME, ".config", "autostart", "atd5-server.desktop")
RUN_SH = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "run.sh"))


def _cpu_times():
    with open("/proc/stat") as f:
        out = []
        for line in f:
            if line.startswith("cpu"):
                p = line.split()
                v = list(map(int, p[1:9]))
                out.append((p[0], sum(v), v[3] + v[4]))  # รวมทั้งหมด, idle+iowait
        return out


def cpu_percent():
    """% การใช้ CPU รวมและรายคอร์ นับจากครั้งก่อนที่เรียก (ครั้งแรกคืน 0)"""
    global _prev
    cur = _cpu_times()
    res = [0.0] * len(cur)
    if _prev and len(_prev) == len(cur):
        for i, ((_, t, idle), (_, pt, pidle)) in enumerate(zip(cur, _prev)):
            dt = t - pt
            res[i] = round(100.0 * (1 - (idle - pidle) / dt), 1) if dt > 0 else 0.0
    _prev = cur
    return res[0], res[1:]


def _meminfo():
    d = {}
    with open("/proc/meminfo") as f:
        for line in f:
            k, v = line.split(":")
            d[k] = int(v.split()[0]) * 1024
    return d


def _disk(path):
    u = shutil.disk_usage(path)
    return {"path": path, "total": u.total, "used": u.used, "free": u.free}


def _temp():
    best = None
    for p in glob.glob("/sys/class/thermal/thermal_zone*/temp"):
        try:
            v = int(open(p).read()) / 1000
            best = v if best is None else max(best, v)
        except (OSError, ValueError):
            pass
    return round(best, 1) if best is not None else None


def _ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))  # ไม่ได้ส่งข้อมูลจริง ใช้ดูว่าออกทางไหน
        ip = s.getsockname()[0]
        s.close()
        return ip
    except OSError:
        return ""


def _os_name():
    try:
        with open("/etc/os-release") as f:
            for line in f:
                if line.startswith("PRETTY_NAME="):
                    return line.split("=", 1)[1].strip().strip('"')
    except OSError:
        pass
    return platform.system()


def stats():
    total, cores = cpu_percent()
    m = _meminfo()
    used = m["MemTotal"] - m.get("MemAvailable", m["MemFree"])
    with open("/proc/uptime") as f:
        up = float(f.read().split()[0])
    return {
        "cpu": total,
        "cores": cores,
        "mem": {"total": m["MemTotal"], "used": used},
        "disks": [_disk("/"), _disk(HOME)],
        "temp": _temp(),
        "uptime": int(up),
        "load": os.getloadavg(),
        "info": {"host": socket.gethostname(), "kernel": platform.release(), "os": _os_name(),
                 "arch": platform.machine(), "cpus": os.cpu_count(), "ip": _ip()},
    }


def autostart_get():
    return os.path.exists(AUTOSTART)


def autostart_set(on):
    if on:
        os.makedirs(os.path.dirname(AUTOSTART), exist_ok=True)
        with open(AUTOSTART, "w") as f:
            f.write("[Desktop Entry]\nType=Application\nName=ATD5 server\n"
                    f"Exec={RUN_SH}\nTerminal=false\nX-GNOME-Autostart-enabled=true\n")
    elif os.path.exists(AUTOSTART):
        os.remove(AUTOSTART)
    return autostart_get()


def exit_kiosk():
    """ปิด Chromium โหมด kiosk ของผู้ใช้นี้ เพื่อกลับไปหน้าเดสก์ท็อป
    (เซิร์ฟเวอร์ยังทำงานต่อ  เปิดกลับได้ด้วยการรีบูตหรือรัน chromium ใหม่)
    หน่วงครึ่งวินาทีเพื่อให้ตอบกลับหน้าเว็บทันก่อนที่เบราว์เซอร์จะถูกปิด
    รูปแบบ pattern ขึ้นต้นด้วย ^ เพื่อไม่ไปตรงกับ shell ที่เรียก"""
    import subprocess
    import threading

    def run():
        time.sleep(0.5)
        subprocess.run(["pkill", "-TERM", "-u", str(os.getuid()), "-f",
                        r"^/usr/lib/chromium/chromium .*--kiosk"], check=False)
    threading.Thread(target=run, daemon=True).start()
    return {"ok": True}
