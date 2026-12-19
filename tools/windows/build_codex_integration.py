"""Build the Codex baseline and separately selectable native integrations."""
from pathlib import Path
import hashlib
import shutil
import subprocess
import sys

from create_unified_delta import build_package_deltas

BASE = Path("inputs/baselines/bfme1/workshop-vanilla-1.03/files")
BUILT = Path("build/codex-native")
PACKAGE = Path("build/codex-integration")
STOCK = ("020-gameresult", "031-earlysend", "033-retrytime", "048-advancedgfx",
         "039-replayctl", "042-tracksfix", "043-replaycam", "040-horplus",
         "059-cadence-probe")
GFX = "065-modern-gfx"
DISPLAY = "066-modern-display"
VARIANTS = {"Standard": (), "Grafik": (GFX,), "Anzeige": (DISPLAY,),
            "Kombiniert": (GFX, DISPLAY)}
SOURCES = (Path("mods/dist"), Path("build/fps-control"), Path("build/combined-gates"))


def main():
    for name, additions in VARIANTS.items():
        target = BUILT / name
        (target / "apt").mkdir(parents=True, exist_ok=True)
        executable = target / "lotrbfme.exe"
        if "--package-only" not in sys.argv:
            arguments = [item for feature in STOCK + additions for item in ("--only", feature)]
            subprocess.run([sys.executable, "tools/modbuild.py", *arguments, "-o", str(executable)], check=True)
        shutil.copyfile("mods/dist/apt/options.big", target / "apt/options.big")
        migrations = (*SOURCES, BUILT / "Standard")
        manifest = build_package_deltas(BASE, target, PACKAGE / name, migrations)
        for file in ("lotrbfme.exe", "apt/options.big"):
            print(f"{name} {file}: {manifest[file]['target']}", flush=True)

    for name in ("ModernLauncher.ps1", "ModernLauncher.Core.ps1", "Play-Modern010.vbs",
                 "Launcher-010.md", "Start-ModernAssetDiagnosis.ps1", "Capture-ModernPresent.ps1"):
        shutil.copyfile(Path("tools/windows") / name, PACKAGE / name)
    for name in ("cadence_analyze.py", "frame_budget.py", "presentmon_summary.py",
                 "correlate_capture.py", "asset_diagnose.py"):
        shutil.copyfile(Path("mods/experiments/fps-scheduler") / name, PACKAGE / name)
    (PACKAGE / "SOURCE-COMMIT.txt").write_bytes(
        subprocess.check_output(["git", "rev-parse", "HEAD"]))
    (PACKAGE / "SHA256SUMS.txt").write_text("".join(
        f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.relative_to(PACKAGE).as_posix()}\n"
        for path in sorted(PACKAGE.rglob("*")) if path.is_file() and path.name != "SHA256SUMS.txt"
    ), encoding="ascii")


if __name__ == "__main__":
    main()
