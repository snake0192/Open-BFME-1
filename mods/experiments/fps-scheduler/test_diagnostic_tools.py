import json
import struct
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from asset_diagnose import archive_entries, diagnose, w3d_animation_headers
from cadence_analyze import analyze
from correlate_capture import correlate


def big(path, name, data=b""):
    encoded = name.encode("ascii")+b"\0"
    end = 24+len(encoded)
    path.write_bytes(b"BIGF"+struct.pack("<I",end+len(data))+
                     struct.pack(">IIII",1,end,end,len(data))+encoded+data)


def session():
    records = [dict(ev="open",schema=1,qfreq=1000)]
    for i, t in enumerate((50,80,400,430),1):
        records.extend([dict(ev="update_span",begin=t-10,end=t-1,thread=7),
                        dict(ev="tick",seq=i,q=t,mode=2,f=i,cf=i,phase=1,
                             anim=i*33,advance=1,net=0)])
    return records


class DiagnosticTools(unittest.TestCase):
    def test_asset_metadata_and_malicious_names(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root/"lotrbfme.exe").touch()
            big(root/"ini.big","data/ini/aragorn.ini",
                b"Object Aragorn\n AnimationSpeedFactorRange = 1 1\nEnd\n")
            big(root/"escape.big","../host.ini",b"ignored")
            big(root/"absolute.big","C:/host.ini",b"ignored")
            big(root/"broken.big","data/ini/test.ini",b"short")
            path = root/"broken.big"
            path.write_bytes(path.read_bytes()[:-2])
            report = diagnose(root)
            self.assertEqual(report["definitionen"][0]["fields"][0]["name"],"AnimationSpeedFactorRange")
            self.assertEqual(len(report["warnungen"]),3)
            for name in ("escape.big","absolute.big","broken.big"):
                with (root/name).open("rb") as file, self.assertRaises(ValueError):
                    archive_entries(file)

    def test_farm_construction_models_are_reported_without_asset_data(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "lotrbfme.exe").touch()
            big(root / "ini.big", "data/ini/farm.ini",
                b"Object GondorFarm\n Draw = W3DModelDraw\n"
                b" ModelConditionState = UNDER_CONSTRUCTION\n"
                b"  Model = GBFarmBuild\n End\nEnd\n")
            big(root / "models.big", "art/w3d/GBFarmBuild.w3d", b"private asset")
            report = diagnose(root)
            self.assertEqual(report["g01_gehoeft_modelle"],
                             {"gondorfarm": {"gbfarmbuild": ["models.big:art/w3d/GBFarmBuild.w3d"]}})
            model = next(f for f in report["definitionen"][0]["fields"] if f["name"] == "Model")
            self.assertIn("UNDER_CONSTRUCTION", model["state"])
            self.assertNotIn("private asset", json.dumps(report))

    def test_w3d_header_is_bounded_by_member(self):
        with TemporaryDirectory() as folder:
            path = Path(folder)/"anim.big"
            header = struct.pack("<I16s16sIHH",0x10000,b"GUA_ATK",b"GUA_SKL",48,24,1)
            child = struct.pack("<II",0x281,len(header))+header
            data = struct.pack("<II",0x280,0x80000000|len(child))+child
            big(path,"GUA_ATK.w3d",data)
            with path.open("rb") as file:
                _,offset,length = archive_entries(file)[0]
                self.assertEqual(w3d_animation_headers(file,offset,length)[0]["fps"],24)
                with self.assertRaisesRegex(ValueError,"außerhalb"):
                    w3d_animation_headers(file,offset,length-1)

    def test_correlation_excludes_gaps_and_wrong_process(self):
        launcher = dict(DiagnoseEXE=dict(ExeSha256="a"*64),ProzessID=5,ProzessStartUtc="start")
        external = dict(GameExeSha256="a"*64, GamePid=5,GameStartUtc="start",
                        QpcBeforeCapture=0,QpcAfterCapture=500,QpcFrequency=1000)
        rows = [dict(ProcessID=pid,SwapChainAddress=chain, CPUStartQPC=str(q), DisplayedTime=value)
                for pid,chain,q,value in [
                    ("5","a",50,"33"),("5","a",80,"NA"),("5","a",240,"30"),
                    ("5","b",400,"NA"),("5","b",429,""),("4","a",55,"50")]]
        result = correlate(session(),rows,launcher,external)["swap_chains"]
        self.assertEqual(result["a"]["present_ereignisse"],2)
        self.assertEqual(result["a"]["angezeigt_laut_csv"],1)
        self.assertEqual(result["a"]["ausserhalb_gemeinsamer_fenster"],1)
        self.assertEqual(result["b"]["anzeige_unbekannt"],1)
        self.assertIsNone(result["b"]["presentmon_ms"]["gpu_busy_ms"])
        with self.assertRaisesRegex(ValueError,"stimmen nicht"):
            correlate(session(),rows,launcher,dict(external,GameStartUtc="different"))

    def test_stage_spans_and_camera_association(self):
        trace = session()
        trace[3:3] = [
            dict(ev="end_scene_span",seq=1,thread=7,stamp=9,begin=41,end=48,flip_arg=0,return_eax=0),
            dict(ev="display_draw_span",seq=1,thread=7,stamp=9,begin=40,end=49),
            dict(ev="cleanup_span",seq=1,thread=7,stamp=9,begin=45,end=48),
            dict(ev="camera_pose",seq=1,thread=7,q=40,stamp=9,identity=1,frustum_valid=0,
                 transform_bits=[0]*12,viewport_bits=[0]*4),
        ]
        result = analyze(map(json.dumps,trace))
        self.assertEqual(result["render_stages"]["cleanup_span"]["samples"],1)
        self.assertEqual(result["camera_pose"]["samples"],1)
        trace[5]["stamp"] = 10
        with self.assertRaisesRegex(ValueError,"cleanup outside"):
            analyze(map(json.dumps,trace))
