#!/usr/bin/env python3
"""Температура CPU, нагрузка и температура видеокарты NVIDIA."""
import glob, json, subprocess

out = {"cput": "--", "gpu": 0, "gput": "--"}

for d in glob.glob("/sys/class/hwmon/hwmon*"):
    try:
        if open(d + "/name").read().strip() in ("k10temp", "zenpower", "coretemp"):
            out["cput"] = int(open(d + "/temp1_input").read()) // 1000
            break
    except (OSError, ValueError):
        pass

try:
    raw = subprocess.run(
        ["nvidia-smi", "--query-gpu=utilization.gpu,temperature.gpu",
         "--format=csv,noheader,nounits"],
        capture_output=True, text=True, timeout=3).stdout.splitlines()[0]
    out["gpu"], out["gput"] = (int(x) for x in raw.split(","))
except (OSError, ValueError, IndexError, subprocess.TimeoutExpired):
    pass

print(json.dumps(out))
