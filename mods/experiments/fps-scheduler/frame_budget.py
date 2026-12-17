"""Assess measured frame capacity without inferring GPU time from Present."""
import argparse
import json
import math
from pathlib import Path


def assess(samples):
    """Samples are paired milliseconds from the same unthrottled test frames.

    frame_service_ms is measured wall time for the prospective complete
    frame workload, excluding a separately measured limiter wait. It must
    include Present and cleanup. Optional GPU time must come from GPU timing.
    """
    required = ("frame_service_ms", "cpu_submit_ms", "present_ms", "limiter_wait_ms")
    optional = ("gpu_ms", "cleanup_ms", "snapshot_ms")
    values = {key: [] for key in required+optional}
    for sample in samples:
        for key in values:
            if key not in sample and key in optional:
                continue
            value = sample[key]
            if type(value) not in (int,float) or not math.isfinite(value) or value<0:
                raise ValueError(f"invalid duration: {key}")
            values[key].append(value)
    summary = {}
    for key, times in values.items():
        times.sort()
        if times:
            summary[key] = {"samples": len(times), "p95": times[(95*len(times)+99)//100-1],
                            "max": times[-1]}
    service = summary.get("frame_service_ms")
    targets = {}
    for hz in (60,90,120):
        interval=1000/hz
        targets[hz] = {"interval_ms":interval,
                       "p95_fits": service["p95"]<interval if service else None,
                       "all_samples_fit": service["max"]<interval if service else None}
    return {"durations":summary,"targets":targets,
            "gpu_timing_available":bool(values["gpu_ms"]),
            "notes":"Present duration can include VSync, driver queue or GPU waits. "
                    "These measurements alone do not identify their cause or authorize extra rendering."}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paired_frames",type=Path)
    with parser.parse_args().paired_frames.open(encoding="utf-8-sig") as file:
        print(json.dumps(assess(json.load(file)),indent=2))
