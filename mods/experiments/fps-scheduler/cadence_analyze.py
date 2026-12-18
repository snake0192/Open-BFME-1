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

def percentiles(ticks, freq):
    ticks.sort()
    return {
        label: ticks[(len(ticks)*p+99)//100-1]*1000/freq
        for label, p in (("p50", 50), ("p95", 95), ("p99", 99), ("max", 100))
    } if ticks else None


HEALTH_FIELDS = (
    "pre", "post", "inactive", "wrong_thread", "outside_update", "nested", "duplicate",
    "begin_clock", "unmatched_post", "missing_post", "stamp_changed", "end_clock",
    "paired", "stored", "emitted",
)


PRESENT_HEALTH_FIELDS = ("present_pre", "present_post", "present_rejected", "present_emitted")


def render_status(installed, health, samples):
    if samples:
        return "samples_received"
    if installed is not True:
        return "installation_unreported" if installed is None else "hooks_not_installed"
    if health is None or health["through_seq"] == 0:
        return "no_completed_diagnostic_batch"
    if not health["pre"] and not health["post"]:
        return "observers_not_reached"
    if not health["pre"] or not health["post"]:
        return "observer_missing"
    if not health["paired"]:
        return "no_valid_pair"
    if not health["stored"]:
        return "pairs_not_stored"
    return "stored_events_not_received"


def analyze(lines):
    freq = None
    segments, current = [], []
    reasons = {}
    prev = None
    first_qpc = None
    pending = None
    durations = []
    render_durations, flip_counts = [], {}
    last_update = None
    last_render_seq = last_device_end_seq = None
    end_results, end_matched = {}, 0
    native_capture = None
    parent = None
    last_present_seq = None
    present_durations, outer_remainders, hresults = [], [], {}
    stages = {"display_draw_span": [], "cleanup_span": []}
    stage_seq = {}
    stage_health = None
    camera_samples = camera_changes = 0
    camera_identity = None
    wait_durations = []
    wait_end = None
    owner = None
    payload = installed = health = None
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
            payload, installed = d.get("payload"), d.get("end_scene_hooks")
            if (payload is not None and not isinstance(payload, str) or
                    installed is not None and type(installed) is not bool):
                raise ValueError("invalid diagnostic identity")
            if not freq:
                raise ValueError("zero frequency")
            continue
        if d["ev"] == "end_scene_health" and freq is not None:
            through = uint(d["through_seq"], U32)
            if (pending is not None or through != (prev["seq"] if prev else 0) or
                    health is not None and through <= health["through_seq"]):
                raise ValueError("invalid End_Scene diagnostic checkpoint")
            health = {key: uint(d[key], U32) for key in HEALTH_FIELDS}
            if health["emitted"] != len(render_durations) % (U32 + 1):
                raise ValueError("End_Scene diagnostic count differs from raw events")
            if any(key in d for key in PRESENT_HEALTH_FIELDS):
                health.update({key: uint(d[key], U32) for key in PRESENT_HEALTH_FIELDS})
                if health["present_emitted"] != len(present_durations) % (U32 + 1):
                    raise ValueError("Present diagnostic count differs from raw events")
            health["through_seq"] = through
            continue
        if d["ev"] == "limiter_wait_span" and freq is not None:
            begin, end = (uint(d[k], 2**63-1) for k in ("begin", "end"))
            seq, thread, entry, exit_, limit = (
                uint(d[k], U32) for k in ("after_seq", "thread", "entry_elapsed_ms",
                                         "exit_elapsed_ms", "limit_ms"))
            if (wait_end is not None or pending is not None or not prev or
                    seq != prev["seq"] or thread != owner or
                    not prev["q"] <= begin <= end or not entry < limit <= exit_):
                raise ValueError("invalid native limiter wait or update association")
            wait_begin, wait_end = begin, end
            continue
        if d["ev"] == "update_span" and freq is not None:
            begin, end = (uint(d[k], 2**63-1) for k in ("begin", "end"))
            thread = uint(d["thread"], U32)
            if (pending is not None or not thread or begin > end or
                    (prev is not None and owner is None) or
                    (owner is not None and thread != owner) or
                    (prev is not None and begin < prev["q"])):
                raise ValueError("invalid update span or thread change")
            if wait_end is not None:
                if wait_end > begin:
                    raise ValueError("native limiter wait overlaps next engine update")
                wait_durations.append(wait_end - wait_begin)
                wait_end = None
            owner, pending = thread, (begin, end)
            continue
        if d["ev"] == "end_scene_span" and freq is not None:
            begin, end = (uint(d[k], 2**63-1) for k in ("begin", "end"))
            seq, thread, stamp, flip, eax = (
                uint(d[k], U32) for k in ("seq", "thread", "stamp", "flip_arg", "return_eax"))
            if (pending is not None or not prev or not last_update or seq != prev["seq"] or
                    seq == last_render_seq or thread != owner or
                    not last_update[0] <= begin <= end <= last_update[1]):
                raise ValueError("invalid End_Scene span or update association")
            last_render_seq = seq
            parent = (begin, end, stamp, bool(flip & 0xff))
            render_durations.append(end - begin)
            # End_Scene tests the low byte of its bool argument.
            kind = "flip_requested" if flip & 0xff else "no_flip_requested"
            flip_counts[kind] = flip_counts.get(kind, 0) + 1
            continue
        if d["ev"] == "device_end_scene" and freq is not None:
            seq, thread, stamp, hr = (
                uint(d[k], U32) for k in ("seq", "thread", "stamp", "hresult"))
            matched = uint(d["matched_present"], 1)
            if (pending is not None or not prev or seq != prev["seq"] or
                    seq != last_render_seq or seq == last_device_end_seq or
                    thread != owner or stamp != parent[2] or (matched and not parent[3])):
                raise ValueError("device EndScene result outside its End_Scene parent")
            last_device_end_seq = seq
            key = f"0x{hr:08x}"
            end_results[key] = end_results.get(key, 0) + 1
            end_matched += matched
            continue
        if d["ev"] == "native_replay_capture" and freq is not None:
            seq, thread, stamp = (uint(d[k], U32) for k in ("seq", "thread", "stamp"))
            result = uint(d["result"], 3)
            if (native_capture is not None or not result or pending is not None or
                    not prev or seq != prev["seq"] or seq != last_device_end_seq or
                    thread != owner or stamp != parent[2] or not parent[3]):
                raise ValueError("invalid native replay capture association")
            native_capture = dict(seq=seq, thread=thread, stamp=stamp,
                status={1:"rejected",2:"copied_and_released",3:"retirement_failed"}[result])
            continue
        if d["ev"] == "present_span" and freq is not None:
            begin, end = (uint(d[k], 2**63-1) for k in ("begin", "end"))
            seq, thread, stamp, hr = (uint(d[k], U32) for k in ("seq", "thread", "stamp", "hresult"))
            if (pending is not None or not prev or seq != prev["seq"] or
                    seq != last_render_seq or seq == last_present_seq or thread != owner or
                    stamp != parent[2] or not parent[3] or not parent[0] <= begin <= end <= parent[1]):
                raise ValueError("Present span outside its End_Scene parent")
            last_present_seq = seq
            present_durations.append(end - begin)
            outer_remainders.append(parent[1] - parent[0] - (end - begin))
            key = f"0x{hr:08x}"
            hresults[key] = hresults.get(key, 0) + 1
            continue
        if d["ev"] == "render_stage_health" and freq is not None:
            through = uint(d["through_seq"], U32)
            if (pending is not None or not prev or through != prev["seq"] or
                    stage_health and through <= stage_health["through_seq"]):
                raise ValueError("invalid render stage checkpoint")
            keys = ("draw_pre", "draw_post", "draw_rejected", "draw_emitted",
                    "cleanup_pre", "cleanup_post", "cleanup_rejected", "cleanup_emitted",
                    "camera_rejected", "camera_emitted", "reset_requests")
            stage_health = {key: uint(d[key], U32) for key in keys}
            for key, observed in (("draw_emitted", len(stages["display_draw_span"])),
                                  ("cleanup_emitted", len(stages["cleanup_span"])),
                                  ("camera_emitted", camera_samples)):
                if stage_health[key] != observed % (U32 + 1):
                    raise ValueError("render stage count differs from raw events")
            stage_health["through_seq"] = through
            continue
        if d["ev"] in (*stages, "camera_pose") and freq is not None:
            kind = d["ev"]
            seq, thread, stamp = (uint(d[k], U32) for k in ("seq", "thread", "stamp"))
            if (pending is not None or not prev or not last_update or seq != prev["seq"] or
                    thread != owner or stage_seq.get(kind) == seq):
                raise ValueError("invalid render stage association")
            stage_seq[kind] = seq
            if kind == "camera_pose":
                instant = uint(d["q"], 2**63-1)
                identity = uint(d["identity"], U32)
                if (not last_update[0] <= instant <= last_update[1] or not identity or
                        len(d["transform_bits"]) != 12 or len(d["viewport_bits"]) != 4):
                    raise ValueError("invalid camera sample")
                for word in d["transform_bits"] + d["viewport_bits"]:
                    uint(word, U32)
                uint(d["frustum_valid"], 255)
                camera_samples += 1
                camera_changes += camera_identity is not None and camera_identity != identity
                camera_identity = identity
            else:
                begin, end = (uint(d[k], 2**63-1) for k in ("begin", "end"))
                if not last_update[0] <= begin <= end <= last_update[1]:
                    raise ValueError("render stage outside update")
                if kind == "cleanup_span" and (
                        seq != last_render_seq or stamp != parent[2] or
                        not parent[0] <= begin <= end <= parent[1]):
                    raise ValueError("cleanup outside End_Scene")
                stages[kind].append(end-begin)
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
            last_update, pending = pending, None
        elif owner is not None or durations:
            raise ValueError("missing span before tick")
        if prev is None:
            if x["seq"] != 1:
                raise ValueError("missing initial samples")
            first_qpc = x["q"]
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
    if pending is not None or wait_end is not None:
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
    observed_seconds = sum(s["seconds"] for s in results)
    base_rate = (sum(s["last_seq"]-s["first_seq"] for s in results) / observed_seconds
                 if observed_seconds else None)
    return dict(segments=results, splits=reasons, samples=prev["seq"] if prev else 0,
        update_duration_ms=percentiles(durations, freq), update_span_samples=len(durations),
        update_thread=owner,
        render_stages={key: dict(samples=len(values), durations_ms=percentiles(values, freq))
                       for key, values in stages.items()},
        render_stage_health=stage_health,
        camera_pose=dict(samples=camera_samples, identity_changes=camera_changes),
        limiter_wait_span=dict(samples=len(wait_durations), durations_ms=percentiles(wait_durations, freq)),
        qpc=dict(frequency=freq, first=str(first_qpc) if prev else None,
                 last=str(prev["q"]) if prev else None),
        native_replay_capture=native_capture,
        device_end_scene=dict(hresults=end_results, matched_present=end_matched),
        present_span=dict(samples=len(present_durations), durations_ms=percentiles(present_durations, freq),
                          end_scene_without_present_ms=percentiles(outer_remainders, freq),
                          hresults=hresults),
        render_diagnostic=dict(payload=payload, hooks_installed=installed, health=health,
                               status=render_status(installed, health, len(render_durations))),
        end_scene_span=dict(samples=len(render_durations), durations_ms=percentiles(render_durations, freq),
                            flip_requests=flip_counts),
        observed_base_update_hz=base_rate, eligible_seconds=observed_seconds,
        caveat="Eligible counters do not prove active gameplay; inspect scenario and pauses. Updates are not FPS. 60 deadlines are theoretical, not achieved frames. Partial final batch may be lost.")

def performance_report(cadence, paired_frames=()):
    budget = assess(paired_frames)
    return {
        "measured": {
            "engine_update_ms": cadence["update_duration_ms"],
            "engine_update_samples": cadence["update_span_samples"],
            "overlapping_render_scopes": cadence["render_stages"],
            "native_limiter_wait": cadence["limiter_wait_span"],
            "end_scene_call": cadence["end_scene_span"],
            "present_call_nested_in_end_scene": cadence["present_span"],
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
            "End_Scene umfasst Present und Cleanup im selben Aufruf. "
            "Ein Flip-Argument bestätigt keine Bildausgabe. Für 60, 90 oder 120 FPS "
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
