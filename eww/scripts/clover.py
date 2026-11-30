#!/usr/bin/env python3
"""Рисует карточку с показателями системы и печатает путь к картинке."""
import glob, hashlib, os, shutil, subprocess, time

def cpu_times():
    v = [int(x) for x in open("/proc/stat").readline().split()[1:9]]
    return sum(v), v[3] + v[4]

t1, i1 = cpu_times(); time.sleep(0.5); t2, i2 = cpu_times()
cpu = round(100 * (1 - (i2 - i1) / max(t2 - t1, 1)))

cput = "--"
for d in glob.glob("/sys/class/hwmon/hwmon*"):
    try:
        if open(d + "/name").read().strip() in ("k10temp", "zenpower", "coretemp"):
            cput = int(open(d + "/temp1_input").read()) // 1000
            break
    except (OSError, ValueError):
        pass

gpu, gput = "--", "--"
try:
    raw = subprocess.run(
        ["nvidia-smi", "--query-gpu=utilization.gpu,temperature.gpu",
         "--format=csv,noheader,nounits"],
        capture_output=True, text=True, timeout=3).stdout.splitlines()[0]
    gpu, gput = (int(x) for x in raw.split(","))
except (OSError, ValueError, IndexError, subprocess.TimeoutExpired):
    pass

m = {l.split(":")[0]: int(l.split()[1]) for l in open("/proc/meminfo")}
used = m["MemTotal"] - m["MemAvailable"]
disk = shutil.disk_usage("/")

tiles = [  # название, процент, подпись
    ("CPU", cpu, f"{cput}°C"),
    ("GPU", gpu, f"{gput}°C"),
    ("RAM", round(100 * used / m["MemTotal"]), f"{used / 1048576:.1f} GB"),
    ("DISK", round(100 * disk.used / disk.total), f"{disk.used / 2**30:.0f} GB"),
]

def text(x, y, value, size, color, anchor="start", weight="bold"):
    return (f'<text x="{x}" y="{y}" font-family="Inter, sans-serif" font-size="{size}" '
            f'font-weight="{weight}" text-anchor="{anchor}" fill="{color}">{value}</text>')

def rect(x, y, w, h, r, fill, extra=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" {extra}/>'

svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="400" height="232" viewBox="0 0 400 232">',
       rect(0.5, 0.5, 399, 231, 24, "#0c0c0e", 'fill-opacity="0.92" stroke="#26262b"')]
for n, (name, value, sub) in enumerate(tiles):
    x, y = 14 + (n % 2) * 192, 14 + (n // 2) * 108
    width = max(0, min(value, 100)) * 1.52 if isinstance(value, int) else 0
    shown = value if isinstance(value, int) else "--"
    svg.append(rect(x, y, 180, 96, 16, "#17171a"))
    svg.append(text(x + 14, y + 25, name, 12, "#8e8e96"))
    svg.append(text(x + 166, y + 25, sub, 12, "#8e8e96", "end", "normal"))
    svg.append(text(x + 14, y + 64,
                    f'{shown}<tspan font-size="16" fill="#8e8e96" dx="2">%</tspan>',
                    32, "#f2f2f4"))
    svg.append(rect(x + 14, y + 76, 152, 6, 3, "#2c2c31"))
    if width:
        svg.append(rect(x + 14, y + 76, f"{max(width, 6):.1f}", 6, 3, "#d8d8de"))
data = "".join(svg) + "</svg>"

cache = os.path.expanduser("~/.cache/eww-clover")
os.makedirs(cache, exist_ok=True)
path = os.path.join(cache, hashlib.md5(data.encode()).hexdigest() + ".svg")
with open(path, "w", encoding="utf-8") as f:
    f.write(data)
old = sorted(glob.glob(cache + "/*.svg"), key=os.path.getmtime)[:-5]
for p in old:
    if p != path:
        os.remove(p)
print(path)
