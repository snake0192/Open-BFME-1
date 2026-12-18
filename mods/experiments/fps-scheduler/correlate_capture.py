"""Vergleicht native BFME- und PresentMon-Daten desselben Prozesses."""
import argparse
import csv
import hashlib
import json
import math
import re
from collections import defaultdict
from pathlib import Path

from cadence_analyze import analyze, percentiles
from presentmon_summary import METRICS


def distribution(values):
    values = sorted(values)
    return {name: values[(len(values)*p+99)//100-1]
            for name,p in (("p50",50),("p95",95),("p99",99),("max",100))} if values else None


def valid_display_time(value):
    try:
        milliseconds = float(value)
        return math.isfinite(milliseconds) and milliseconds >= 0
    except ValueError:
        return False


def correlate(records, rows, launcher, external):
    native = analyze(json.dumps(record) for record in records)
    digest = launcher["DiagnoseEXE"]["ExeSha256"].lower()
    if (not re.fullmatch(r"[a-f0-9]{64}", digest) or digest != external["GameExeSha256"].lower() or
            launcher["ProzessID"] != external["GamePid"] or
            not launcher["ProzessStartUtc"] or launcher["ProzessStartUtc"] != external["GameStartUtc"] or
            native["qpc"]["frequency"] != int(external["QpcFrequency"])):
        raise ValueError("PID, Prozessstart, EXE-Hash oder QPC-Frequenz stimmen nicht überein")
    frequency = native["qpc"]["frequency"]
    capture_start, capture_end = int(external["QpcBeforeCapture"]), int(external["QpcAfterCapture"])
    spans = defaultdict(list)
    segments = []
    for record in records:
        kind = record["ev"]
        if kind == "tick":
            stamp = int(record["q"])
            if segments and stamp-segments[-1][1] <= frequency//4:
                segments[-1][1] = stamp
            else:
                segments.append([stamp,stamp])
        elif kind.endswith("_span"):
            spans[kind].append((int(record["begin"]),int(record["end"])))
    chains = defaultdict(list)
    missing_qpc = 0
    for row in rows:
        if row.get("ProcessID") != str(external["GamePid"]):
            continue
        stamp = row.get("CPUStartQPC") or ""
        if not stamp.isascii() or not stamp.isdecimal():
            missing_qpc += 1
            continue
        stamp = int(stamp)
        if capture_start <= stamp <= capture_end:
            chains[row.get("SwapChainAddress") or "unbekannt"].append((stamp,row))
    results = {}
    for chain, points in chains.items():
        points.sort(key=lambda point: point[0])
        external_windows = []
        for stamp, _ in points:
            if external_windows and stamp-external_windows[-1][1] <= frequency//4:
                external_windows[-1][1] = stamp
            else:
                external_windows.append([stamp,stamp])
        windows = []
        left = right = 0
        while left<len(segments) and right<len(external_windows):
            a,b = segments[left]
            c,d = external_windows[right]
            if max(a,c)<min(b,d):
                windows.append((max(a,c),min(b,d)))
            if b<d:
                left += 1
            else:
                right += 1

        def within(intervals):
            index = 0
            for begin,end,data in sorted(intervals, key=lambda span: span[0]):
                while index<len(windows) and begin>windows[index][1]:
                    index += 1
                if index<len(windows) and windows[index][0]<=begin<=end<=windows[index][1]:
                    yield data

        valid = list(within((q,q,row) for q,row in points))
        metrics = {}
        for name, columns in {**METRICS,"gpu_latency_ms":("GPULatency","MsGPULatency")}.items():
            values = []
            for row in valid:
                value = next((row[column] for column in columns if row.get(column)), "")
                try:
                    value = float(value)
                except ValueError:
                    continue
                if math.isfinite(value) and value>=0:
                    values.append(value)
            metrics[name] = distribution(values)
        displayed = undisplayed = 0
        for row in valid:
            dropped = (row.get("Dropped") or "").lower()
            display = row.get("DisplayedTime") or ""
            if dropped in ("1","true") or display.upper()=="NA":
                undisplayed += 1
            elif dropped in ("0","false") or valid_display_time(display):
                displayed += 1
        results[chain] = {
            "qpc_fenster": [[str(a),str(b)] for a,b in windows],
            "present_ereignisse": len(valid),
            "angezeigt_laut_csv": displayed,
            "nicht_angezeigt_laut_csv": undisplayed,
            "anzeige_unbekannt": len(valid)-displayed-undisplayed,
            "ausserhalb_gemeinsamer_fenster": len(points)-len(valid),
            "presentmon_ms": metrics,
            "nativ_ms": {name: percentiles(list(within((a,b,b-a) for a,b in samples)),frequency)
                         for name,samples in spans.items()},
        }
    return {"pid":external["GamePid"], "qpc_frequenz":frequency, "swap_chains":results,
            "fehlender_qpc":missing_qpc,"verfuegbare_renderreserve_ms":None,
            "hinweise":["Fehlende oder nicht vergleichbare Werte sind unbekannt.",
                        "Zeitbereiche können sich verschachteln und werden nicht addiert.",
                        "Limiter-Wartezeit ist keine garantierte Renderreserve. CPU Busy ist keine reine CPU-Rechenzeit.",
                        "Native Messwerte werden je überlappendem Zeitfenster ausgewiesen, nicht pro Swap Chain zugeordnet."]}


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("jsonl","launcher_json","presentmon_csv","sidecar_json"):
        parser.add_argument(name,type=Path)
    args = parser.parse_args()
    launcher, sidecar = load_json(args.launcher_json), load_json(args.sidecar_json)
    content = args.jsonl.read_bytes()
    if (launcher["Rohdaten"] != args.jsonl.name or
            launcher["RohdatenSha256"].lower() != hashlib.sha256(content).hexdigest() or
            sidecar["Csv"] != args.presentmon_csv.name or
            sidecar["CsvSha256"].lower() != hashlib.sha256(args.presentmon_csv.read_bytes()).hexdigest()):
        parser.error("JSONL oder CSV gehört nicht zum Begleitbericht")
    with args.presentmon_csv.open(newline="",encoding="utf-8-sig") as file:
        print(json.dumps(correlate([json.loads(x) for x in content.decode("utf-8-sig").splitlines()],
                                  csv.DictReader(file),launcher,sidecar),indent=2))
