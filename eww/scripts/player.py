#!/usr/bin/env python3
import hashlib, json, os, subprocess, urllib.request

SEP = "\x1f"
FIELDS = ["status", "title", "artist", "mpris:artUrl", "mpris:length", "position"]
CACHE = os.path.expanduser("~/.cache/eww-player")

def fmt(sec):
    return f"{sec // 60}:{sec % 60:02d}"

def cover(url):
    if not url.startswith("http"):
        return ""
    path = os.path.join(CACHE, hashlib.md5(url.encode()).hexdigest())
    if not os.path.exists(path):
        try:
            os.makedirs(CACHE, exist_ok=True)
            with urllib.request.urlopen(url, timeout=3) as r:
                data = r.read()
            with open(path + ".tmp", "wb") as f:
                f.write(data)
            os.replace(path + ".tmp", path)
        except OSError:
            return ""
    return path

out = {"title": ":(", "artist": "", "playing": False,
       "art": "", "progress": 0, "pos": "0:00", "left": "-0:00"}

try:
    template = SEP.join("{{%s}}" % f for f in FIELDS)
    raw = subprocess.run(
        ["playerctl", "-p", "spotify", "metadata", "--format", template],
        capture_output=True, text=True, timeout=3).stdout.rstrip("\n")
    parts = raw.split(SEP)
    if len(parts) == len(FIELDS):
        status, title, artist, url, length, position = parts
        total = int(float(length or 0)) // 1_000_000
        now = min(int(float(position or 0)) // 1_000_000, total)
        out.update(title=title, artist=artist, playing=status == "Playing",
                   art=cover(url), pos=fmt(now), left="-" + fmt(total - now),
                   progress=round(now * 100 / total, 2) if total else 0)
except (OSError, ValueError, subprocess.TimeoutExpired):
    pass

print(json.dumps(out, ensure_ascii=False))
