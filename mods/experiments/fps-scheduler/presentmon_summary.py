"""Summarize optional PresentMon columns for a single process, per swap chain."""
import argparse
import csv
import json
import math
from collections import defaultdict
from pathlib import Path

METRICS = {
    "cpu_busy_ms": ("CPUBusy", "MsCPUBusy"),
    "gpu_busy_ms": ("GPUBusy", "MsGPUBusy"),
    "displayed_time_ms": ("DisplayedTime", "MsBetweenDisplayChange"),
    "present_api_ms": ("MsInPresentAPI",),
}


def summarize(rows, pid):
    chains = defaultdict(lambda: {name: [] for name in METRICS})
    for row in rows:
        if row.get("ProcessID") != str(pid):
            continue
        metrics = chains[row.get("SwapChainAddress") or "unknown"]
        for name, columns in METRICS.items():
            raw = next((row[column] for column in columns if row.get(column)), "")
            try:
                value = float(raw)
            except ValueError:
                continue
            if math.isfinite(value) and value >= 0:
                metrics[name].append(value)
    result = {}
    for chain, metrics in chains.items():
        result[chain] = {}
        for name, values in metrics.items():
            values.sort()
            result[chain][name] = {
                "samples": len(values),
                "p95": values[(95*len(values)+99)//100-1],
            } if values else None
    return {"pid": pid, "swap_chains": result,
            "note": "Null or absent swap chain means unavailable. Present API time is not GPU time."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("pid", type=int)
    args = parser.parse_args()
    with args.csv.open(newline="", encoding="utf-8-sig") as file:
        print(json.dumps(summarize(csv.DictReader(file), args.pid), indent=2))
