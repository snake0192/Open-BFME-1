import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from cadence_analyze import analyze

def fixture(n=601):
    yield json.dumps(dict(ev="open",schema=1,qfreq="3000000"))
    for i in range(n):
        yield json.dumps(dict(ev="tick",q=str(i*100000),seq=i+1,mode=2,f=i//6,cf=i,phase=i%6,anim=i*33,advance=1,net=0))

class Tests(unittest.TestCase):
    def test_rates(self):
        r=analyze(fixture())["segments"][0]
        self.assertAlmostEqual(r["logic_hz"],5)
        self.assertAlmostEqual(r["client_hz"],30)
        self.assertAlmostEqual(r["animation_ms_per_s"],990)
        self.assertEqual(r["hypothetical_60_draw_deadlines"],1200)
    def test_interleaved_producer_records_at_38_hz(self):
        lines = [json.dumps(dict(ev="open",schema=1,qfreq="3800000"))]
        for i in range(457):
            end = 80000+i*100000
            duration = (i%100+1)*380
            lines.append(json.dumps(dict(ev="update_span",begin=str(end-duration),
                                         end=str(end),thread=428)))
            lines.append(json.dumps(dict(ev="tick",q=str(end+12),seq=i+1,
                                         mode=2,f=i//6,cf=i,phase=i%6,
                                         anim=i*33,advance=1,net=0)))
        result = analyze(lines)
        self.assertAlmostEqual(result["observed_base_update_hz"],38)
        self.assertEqual(result["update_span_samples"],457)
        self.assertEqual(result["update_duration_ms"],
                         dict(p50=4.6,p95=9.5,p99=9.9,max=10))
        with self.assertRaisesRegex(ValueError,"unpaired"):
            analyze(lines[:-1])
        changed = dict(json.loads(lines[3]),thread=5)
        with self.assertRaisesRegex(ValueError,"thread"):
            analyze(lines[:3]+[json.dumps(changed)]+lines[4:])

    def test_cli_separates_update_and_frame_evidence(self):
        with TemporaryDirectory() as folder:
            log = Path(folder) / "cadence.jsonl"
            log.write_text("\n".join(fixture()), encoding="utf-8")
            cmd = [sys.executable, str(Path(__file__).with_name("cadence_analyze.py")), str(log)]
            base = json.loads(subprocess.check_output(cmd))["performance"]
            self.assertEqual(base["derived"]["observed_update_hz"], 30)
            self.assertIsNone(base["derived"]["target_fit"]["60"]["p95_fits"])
            self.assertIn("frame_service_ms", base["missing"])
            frames = Path(folder) / "frames.json"
            frames.write_text(json.dumps([dict(frame_service_ms=12, cpu_submit_ms=5,
                                              present_ms=6, limiter_wait_ms=0)]), encoding="utf-8")
            paired = json.loads(subprocess.check_output(cmd+["--paired-frames", str(frames)]))
            report = paired["performance"]
            self.assertTrue(report["derived"]["target_fit"]["60"]["p95_fits"])
            self.assertFalse(report["derived"]["target_fit"]["90"]["p95_fits"])
            self.assertIn("gpu_ms", report["missing"])
            self.assertIsNone(report["bottleneck"])

    def test_end_scene_span_belongs_to_single_update_and_owner(self):
        lines = list(fixture(1))
        tick = dict(json.loads(lines[1]), q=700)
        update = dict(ev="update_span", begin="100", end="600", thread=91)
        render = dict(ev="end_scene_span", begin="200", end="500", thread=91,
                      seq=1, stamp=0xffffffff, flip_arg=1, return_eax=0x34080)
        records = [lines[0], json.dumps(update), json.dumps(tick)]
        report = analyze(records+[json.dumps(render)])
        self.assertEqual(report["update_thread"], 91)
        self.assertEqual(report["end_scene_span"], {
            "samples": 1, "durations_ms": dict(p50=.1, p95=.1, p99=.1, max=.1),
            "flip_requests": {"flip_requested": 1},
        })
        no_flip = analyze(records+[json.dumps(dict(render, flip_arg=0x100))])
        self.assertEqual(no_flip["end_scene_span"]["flip_requests"], {"no_flip_requested": 1})
        for wrong in (dict(thread=92), dict(seq=2), dict(end="601"),
                      dict(begin="99"), dict(return_eax=-1)):
            with self.subTest(wrong=wrong), self.assertRaises(ValueError):
                analyze(records+[json.dumps(dict(render, **wrong))])
        with self.assertRaisesRegex(ValueError, "association"):
            analyze(records+[json.dumps(render)]*2)

    def test_diagnostic_pipeline_reports_stages_when_samples_are_missing(self):
        from cadence_analyze import HEALTH_FIELDS
        opening = dict(ev="open", schema=1, qfreq=1000000, payload="0.17.1-dev",
                       end_scene_hooks=True)
        counters = dict.fromkeys(HEALTH_FIELDS, 0)
        checkpoint = dict(counters, ev="end_scene_health", through_seq=1)
        records = [opening, dict(ev="update_span", begin="100", end="600", thread=91),
                   dict(ev="tick", q="700", seq=1, mode=2, f=0, cf=1, phase=1,
                        anim=33, advance=1, net=0)]
        cases = [
            ({}, "observers_not_reached"),
            (dict(pre=1), "observer_missing"),
            (dict(pre=1, post=1, outside_update=2), "no_valid_pair"),
            (dict(pre=1, post=1, paired=1, end_clock=1), "pairs_not_stored"),
            (dict(pre=1, post=1, paired=1, stored=1), "stored_events_not_received"),
        ]
        for counts, status in cases:
            with self.subTest(status=status):
                report = analyze(map(json.dumps, records+[dict(checkpoint, **counts)]))
                self.assertEqual(report["render_diagnostic"]["status"], status)
                self.assertEqual(report["end_scene_span"]["samples"], 0)
        event = dict(ev="end_scene_span", seq=1, thread=91, begin=200, end=500,
                     stamp=17, flip_arg=1, return_eax=0x34080)
        final = dict(checkpoint, pre=1, post=1, paired=1, stored=1, emitted=1)
        with TemporaryDirectory() as folder:
            log = Path(folder) / "trace.jsonl"
            log.write_text("\n".join(map(json.dumps, records+[event, final])), encoding="utf-8")
            cmd = [sys.executable, str(Path(__file__).with_name("cadence_analyze.py")), str(log)]
            report = json.loads(subprocess.check_output(cmd))
            self.assertEqual(report["render_diagnostic"]["status"], "samples_received")
            self.assertEqual(report["render_diagnostic"]["payload"], "0.17.1-dev")
            self.assertEqual(report["render_diagnostic"]["health"]["emitted"], 1)
            self.assertEqual(report["qpc"], {"frequency":1000000,"first":"700","last":"700"})
            self.assertEqual(report["performance"]["measured"]["end_scene_call"]["samples"], 1)
        present = dict(ev="present_span", seq=1, thread=91, stamp=17,
                       begin=300, end=400, hresult=0x88760868)
        both = analyze(map(json.dumps, records+[event, present]))
        self.assertEqual(both["present_span"]["durations_ms"]["p50"], .1)
        self.assertEqual(both["present_span"]["end_scene_without_present_ms"]["p50"], .2)
        for invalid in (dict(stamp=18), dict(end=501), dict(thread=90)):
            with self.assertRaisesRegex(ValueError, "outside its End_Scene parent"):
                analyze(map(json.dumps, records+[event, dict(present, **invalid)]))
        with self.assertRaisesRegex(ValueError, "count differs"):
            analyze(map(json.dumps, records+[final]))

    def test_presentmon_keeps_processes_and_swap_chains_separate(self):
        from presentmon_summary import summarize
        rows = [
            dict(ProcessID="21", SwapChainAddress="a", CPUBusy="2", GPUBusy="NA", CPUStartQPC="901"),
            dict(ProcessID="21", SwapChainAddress="a", CPUBusy="4", MsInPresentAPI="1", CPUStartQPC="930"),
            dict(ProcessID="21", SwapChainAddress="b", GPUBusy="5", DisplayedTime="16"),
            dict(ProcessID="22", SwapChainAddress="a", GPUBusy="100"),
        ]
        chains = summarize(rows,21)["swap_chains"]
        self.assertEqual(chains["a"]["cpu_busy_ms"], {"samples":2,"p95":4})
        self.assertIsNone(chains["a"]["gpu_busy_ms"])
        self.assertEqual(chains["a"]["cpu_start_qpc"], {"first":"901","last":"930"})
        self.assertEqual(chains["b"]["displayed_time_ms"], {"samples":1,"p95":16})

    def test_native_wait_is_bounded_by_consecutive_updates(self):
        ticks = [dict(ev="tick", q=100*i+70, seq=i+1, mode=2, f=i, cf=i,
                      phase=i, anim=33*i, advance=1, net=0) for i in range(2)]
        spans = [dict(ev="update_span", begin=100*i, end=100*i+60, thread=91) for i in range(2)]
        wait = dict(ev="limiter_wait_span", after_seq=1, thread=91, begin=75, end=99,
                    entry_elapsed_ms=16, exit_elapsed_ms=34, limit_ms=33)
        start = [dict(ev="open", schema=1, qfreq=1000000), spans[0], ticks[0]]
        finish = [spans[1], ticks[1]]
        result = analyze(map(json.dumps, start+[wait]+finish))
        self.assertEqual(result["limiter_wait_span"]["samples"], 1)
        self.assertEqual(result["limiter_wait_span"]["durations_ms"]["p95"], .024)
        for bad in [dict(end=101), dict(after_seq=2), dict(exit_elapsed_ms=32), dict(thread=90)]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                analyze(map(json.dumps, start+[dict(wait, **bad)]+finish))

    def test_short(self):
        self.assertEqual(analyze(fixture(100))["segments"],[])
    def test_duplicate(self):
        x=list(fixture())
        with self.assertRaises(ValueError): analyze(x+x)
    def test_gap(self):
        x=list(fixture());del x[20]
        with self.assertRaises(ValueError): analyze(x)
    def test_reset(self):
        x=list(fixture());d=json.loads(x[301]);d["f"]=0;x[301]=json.dumps(d)
        self.assertIn("transition, stall or reset",analyze(x)["splits"])
    def test_network(self):
        x=list(fixture());x[1:]=[json.dumps(dict(json.loads(v),net=1)) for v in x[1:]]
        self.assertEqual(analyze(x)["segments"],[])
    def test_clock(self):
        x=list(fixture());d=json.loads(x[20]);d["q"]="0";x[20]=json.dumps(d)
        with self.assertRaises(ValueError): analyze(x)
if __name__=="__main__": unittest.main()
