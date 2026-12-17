"""Analyze schema 1 cadence logs; no claim that updates equal Presents."""
import argparse
import json
from pathlib import Path
from statistics import median

from frame_budget import assess

U32 = 2**32-1
FIELDS = ("seq", "mode", "f", "cf", "phase", "anim", "advance", "net")

def uint(v, limit):
    if isinstance(v, str) and v.isascii() and v.isdecimal():
        v = int(v)
    if type(v) is not int or not 0 <= v <= limit:
        raise ValueError("invalid unsigned integer")
    return v

def analyze(lines):
    freq = None
    segments, current = [], []
    reasons = {}
    prev = None
    pending = None
    durations = []
    owner = None
    def split(reason):
        nonlocal current
        if current:
            segments.append(current)
        current = []
        reasons[reason] = reasons.get(reason, 0) + 1
    for line in lines:
        d = json.loads(line)
        if d["ev"] == "open":
            if freq is not None or d["schema"] != 1:
                raise ValueError("multiple sessions or unsupported schema")
            freq = uint(d["qfreq"], 2**63-1)
            if not freq:
                raise ValueError("zero frequency")
            continue
        if d["ev"] == "update_span" and freq is not None:
            begin, end = (uint(d[k], 2**63-1) for k in ("begin", "end"))
            thread = uint(d["thread"], U32)
            if (pending is not None or not thread or begin > end or
                    (prev is not None and owner is None) or
                    (owner is not None and thread != owner) or
                    (prev is not None and begin < prev["q"])):
                raise ValueError("invalid update span or thread change")
            owner, pending = thread, (begin, end)
            continue
        if freq is None or d["ev"] != "tick":
            raise ValueError("unexpected record")
        x = {k: uint(d[k], U32) for k in FIELDS}
        x["q"] = uint(d["q"], 2**63-1)
        if pending is not None:
            begin, end = pending
            if end > x["q"]:
                raise ValueError("span ends after paired tick")
            durations.append(end - begin)
            pending = None
        elif owner is not None or durations:
            raise ValueError("missing span before tick")
        if prev is None and x["seq"] != 1:
            raise ValueError("missing initial samples")
        if prev and (x["seq"] != prev["seq"]+1 or x["q"] < prev["q"]):
            raise ValueError("sample gap, reset or backwards clock")
        eligible = x["mode"] in (0, 2) and x["net"] == 0 and x["advance"] == 1 and U32 not in (x["f"], x["cf"], x["anim"])
        if not eligible:
            split("noneligible")
        else:
            if current:
                a = current[-1]
                if x["mode"] != a["mode"] or x["q"]-a["q"] > freq//4 or any(x[k]<a[k] for k in ("f","cf","anim")):
                    split("transition, stall or reset")
            current.append(x)
        prev = x
    if pending is not None:
        raise ValueError("unpaired final span")
    if current:
        segments.append(current)
    if freq is None:
        raise ValueError("missing header")
    results = []
    for s in segments:
        a,b = s[0],s[-1]
        seconds = (b["q"]-a["q"])/freq
        if seconds < 10 or b["f"] == a["f"] or b["cf"] == a["cf"]:
            continue
        # Exact observed deltas, no assumption of nominal 30 or 38 Hz.
        rates = {k:(b[k]-a[k])/seconds for k in ("f","cf","anim")}
        # Analytical target counts, not a replay of actual scheduler polling.
        results.append(dict(mode=a["mode"], first_seq=a["seq"], last_seq=b["seq"],
            seconds=seconds, update_hz=(len(s)-1)/seconds,
            logic_hz=rates["f"], client_hz=rates["cf"], animation_ms_per_s=rates["anim"],
            hypothetical_60_draw_deadlines=int(seconds*60),
            median_update_interval_ms=median((y["q"]-x["q"])*1000/freq for x,y in zip(s,s[1:]))))
    durations.sort()
    percentiles = {
        label: durations[(len(durations)*p+99)//100-1]*1000/freq
        for label, p in (("p50", 50), ("p95", 95), ("p99", 99), ("max", 100))
    } if durations else None
    observed_seconds = sum(s["seconds"] for s in results)
    base_rate = (sum(s["last_seq"]-s["first_seq"] for s in results) / observed_seconds
                 if observed_seconds else None)
    return dict(segments=results, splits=reasons, samples=prev["seq"] if prev else 0,
        update_duration_ms=percentiles, update_span_samples=len(durations),
        observed_base_update_hz=base_rate, eligible_seconds=observed_seconds,
        caveat="Eligible counters do not prove active gameplay; inspect scenario and pauses. Updates are not FPS. 60 deadlines are theoretical, not achieved frames. Partial final batch may be lost.")

def performance_report(cadence, paired_frames=()):
    budget = assess(paired_frames)
    return {
        "measured": {
            "engine_update_ms": cadence["update_duration_ms"],
            "engine_update_samples": cadence["update_span_samples"],
            "paired_frame_durations_ms": budget["durations"],
        },
        "derived": {
            "observed_update_hz": cadence["observed_base_update_hz"],
            "eligible_seconds": cadence["eligible_seconds"],
            "target_fit": budget["targets"],
        },
        "missing": [
            key for key in ("frame_service_ms", "cpu_submit_ms", "present_ms",
                            "limiter_wait_ms", "gpu_ms", "cleanup_ms", "snapshot_ms")
            if key not in budget["durations"]
        ],
        "bottleneck": None,
        "interpretation": (
            "Update-Spans enthalten mehrere Engine-Phasen. Für 60, 90 oder 120 FPS "
            "sind separat erfasste, gepaarte Daten des vollständigen Frame-Pfads "
            "erforderlich. p95 und Maximum mit dem Zielintervall vergleichen. "
            "Present-Wartezeit allein unterscheidet GPU, VSync und Treiber nicht."
        ),
    }


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("log",type=Path)
    p.add_argument("--paired-frames", type=Path, help="separate JSON frame measurements")
    a=p.parse_args()
    with a.log.open(encoding="utf-8-sig") as f:
        result = analyze(f)
    if a.paired_frames:
        with a.paired_frames.open(encoding="utf-8-sig") as file:
            result["performance"] = performance_report(result, json.load(file))
    else:
        result["performance"] = performance_report(result)
    print(json.dumps(result, indent=2))
if __name__=="__main__":
    main()
