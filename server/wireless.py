"""WiFi ผ่าน nmcli และบลูทูธผ่าน bluetoothctl (เรียกเป็นโปรเซสย่อย ไม่ต้องใช้ root)"""
import re
import subprocess

MAC_RE = re.compile(r"^[0-9A-F]{2}(:[0-9A-F]{2}){5}$", re.I)


def _run(cmd, timeout=30):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return p.returncode, (p.stdout or ""), (p.stderr or "").strip()
    except subprocess.TimeoutExpired:
        return 124, "", "timeout"
    except FileNotFoundError:
        return 127, "", f"ไม่พบคำสั่ง {cmd[0]}"


def _split(line):
    """แยกบรรทัดของ nmcli -t (ตัวคั่น ':' และ '\\:' คือเครื่องหมายในข้อความ)"""
    parts, cur, i = [], "", 0
    while i < len(line):
        c = line[i]
        if c == "\\" and i + 1 < len(line):
            cur += line[i + 1]
            i += 2
        elif c == ":":
            parts.append(cur)
            cur = ""
            i += 1
        else:
            cur += c
            i += 1
    parts.append(cur)
    return parts


# ---------- WiFi ----------

def wifi_scan(rescan=True):
    code, out, err = _run(
        ["nmcli", "-t", "-f", "IN-USE,SSID,SIGNAL,SECURITY", "dev", "wifi", "list",
         "--rescan", "yes" if rescan else "no"], timeout=25)
    if code != 0:
        return {"ok": False, "error": err or "สแกนไม่สำเร็จ"}
    saved = saved_profiles()
    best = {}
    for line in out.splitlines():
        f = _split(line)
        if len(f) < 4 or not f[1]:
            continue
        item = {"ssid": f[1], "signal": int(f[2] or 0), "secure": f[3] not in ("", "--"),
                "active": f[0] == "*", "saved": f[1] in saved}
        old = best.get(f[1])
        if not old or item["active"] or (not old["active"] and item["signal"] > old["signal"]):
            best[f[1]] = item
    nets = sorted(best.values(), key=lambda n: (not n["active"], -n["signal"]))
    return {"ok": True, "networks": nets}


def saved_profiles():
    code, out, _ = _run(["nmcli", "-t", "-f", "NAME,TYPE", "con", "show"])
    return {f[0] for f in map(_split, out.splitlines()) if len(f) > 1 and "wireless" in f[1]}


def wifi_status():
    code, out, _ = _run(["nmcli", "-t", "-f", "DEVICE,TYPE,STATE,CONNECTION", "dev"])
    for line in out.splitlines():
        f = _split(line)
        if len(f) >= 4 and f[1] == "wifi":
            ip = ""
            c2, o2, _ = _run(["nmcli", "-t", "-g", "IP4.ADDRESS", "dev", "show", f[0]])
            if c2 == 0:
                ip = o2.strip().splitlines()[0] if o2.strip() else ""
            return {"device": f[0], "state": f[2], "ssid": f[3] if f[2] == "connected" else "", "ip": ip}
    return {"device": "", "state": "unavailable", "ssid": "", "ip": ""}


def _thai_error(err):
    e = err.lower()
    if "secrets were required" in e or "802-11-wireless-security" in e or "password" in e:
        return "รหัสผ่านไม่ถูกต้อง"
    if "no network with ssid" in e:
        return "ไม่พบเครือข่ายนี้ ลองสแกนใหม่"
    if "timeout" in e or "timed out" in e:
        return "หมดเวลา เชื่อมต่อไม่สำเร็จ"
    return "เชื่อมต่อไม่สำเร็จ: " + (err.splitlines()[-1] if err else "ไม่ทราบสาเหตุ")


def wifi_connect(ssid, password):
    if not ssid or len(ssid) > 32:
        return {"ok": False, "error": "ชื่อเครือข่ายไม่ถูกต้อง"}
    existed = ssid in saved_profiles()
    if existed and not password:
        code, _, err = _run(["nmcli", "con", "up", "id", ssid], timeout=40)
    else:
        cmd = ["nmcli", "dev", "wifi", "connect", ssid]
        if password:
            cmd += ["password", password]
        code, _, err = _run(cmd, timeout=40)
        if code != 0 and not existed:
            _run(["nmcli", "con", "delete", "id", ssid])  # ลบโปรไฟล์ที่เพิ่งสร้างและใช้ไม่ได้
    if code != 0:
        return {"ok": False, "error": _thai_error(err)}
    return {"ok": True, "status": wifi_status()}


def wifi_disconnect():
    st = wifi_status()
    if not st["device"]:
        return {"ok": False, "error": "ไม่พบอุปกรณ์ WiFi"}
    code, _, err = _run(["nmcli", "dev", "disconnect", st["device"]])
    return {"ok": code == 0, "error": err}


def wifi_forget(ssid):
    code, _, err = _run(["nmcli", "con", "delete", "id", ssid])
    return {"ok": code == 0, "error": err}


# ---------- Bluetooth ----------

def bt_state():
    code, out, err = _run(["bluetoothctl", "show"], timeout=8)
    if code != 0 or "Controller" not in out:
        return {"ok": False, "error": err or "ไม่พบตัวควบคุมบลูทูธ"}
    return {"ok": True, "powered": "Powered: yes" in out}


def bt_devices():
    st = bt_state()
    if not st["ok"]:
        return st
    _, out, _ = _run(["bluetoothctl", "devices"], timeout=8)
    devs = []
    for line in out.splitlines():
        m = re.match(r"Device\s+(\S+)\s+(.*)", line)
        if not m or not MAC_RE.match(m.group(1)):
            continue
        mac, name = m.group(1), m.group(2)
        _, info, _ = _run(["bluetoothctl", "info", mac], timeout=6)
        devs.append({"mac": mac, "name": name,
                     "paired": "Paired: yes" in info, "connected": "Connected: yes" in info})
    devs.sort(key=lambda d: (not d["connected"], not d["paired"], d["name"]))
    return {"ok": True, "powered": st["powered"], "devices": devs}


def bt_power(on):
    code, _, err = _run(["bluetoothctl", "power", "on" if on else "off"], timeout=8)
    return {"ok": code == 0, "error": err}


def bt_scan(seconds=8):
    _run(["bluetoothctl", "power", "on"], timeout=8)
    _run(["bluetoothctl", "--timeout", str(seconds), "scan", "on"], timeout=seconds + 6)
    return bt_devices()


def bt_connect(mac):
    if not MAC_RE.match(mac or ""):
        return {"ok": False, "error": "ที่อยู่อุปกรณ์ไม่ถูกต้อง"}
    _, info, _ = _run(["bluetoothctl", "info", mac], timeout=6)
    if "Paired: yes" not in info:
        code, out, err = _run(["bluetoothctl", "pair", mac], timeout=40)
        if code != 0 and "AlreadyExists" not in out + err:
            return {"ok": False, "error": "จับคู่ไม่สำเร็จ (อุปกรณ์ต้องอยู่ในโหมดจับคู่)"}
    _run(["bluetoothctl", "trust", mac], timeout=8)
    code, out, err = _run(["bluetoothctl", "connect", mac], timeout=30)
    if "Connection successful" not in out:
        return {"ok": False, "error": "เชื่อมต่อไม่สำเร็จ"}
    return {"ok": True}


def bt_disconnect(mac):
    if not MAC_RE.match(mac or ""):
        return {"ok": False, "error": "ที่อยู่อุปกรณ์ไม่ถูกต้อง"}
    code, _, err = _run(["bluetoothctl", "disconnect", mac], timeout=15)
    return {"ok": code == 0, "error": err}
