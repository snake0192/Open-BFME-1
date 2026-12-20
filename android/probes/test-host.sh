#!/usr/bin/env bash
set -euo pipefail
export WINEPREFIX="$(mktemp -d)" WINEARCH=win32 WINEDEBUG=-all WINEDLLOVERRIDES='mscoree,mshtml='
export LIBGL_ALWAYS_SOFTWARE=1
wineboot -i
wine cmd /c ver
wine android/app/src/main/assets/smoke.exe >probe.log &
pid=$!
for i in {1..120}; do
    if grep -q 'Present OK' probe.log; then break; fi
    sleep .25
done
grep 'Present OK' probe.log
import -window root blue.png
xdotool mousemove 250 190 click 1
sleep 1
import -window root green.png
wait "$pid"
cat probe.log
grep 'click=1' probe.log
python3 - <<'PY'
from PIL import Image
for file, expected in [('blue.png',(36,96,219)),('green.png',(32,189,96))]:
    pixel = Image.open(file).convert('RGB').getpixel((240,180))
    print(file, pixel)
    assert pixel == expected
PY
