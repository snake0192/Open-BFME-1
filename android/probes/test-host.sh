#!/usr/bin/env bash
set -euo pipefail
export WINEPREFIX="$(mktemp -d)" WINEARCH=win32 WINEDEBUG=-all WINEDLLOVERRIDES='mscoree,mshtml='
export LIBGL_ALWAYS_SOFTWARE=1
pulseaudio --start --exit-idle-time=-1
pactl load-module module-null-sink sink_name=bfmetest
pactl set-default-sink bfmetest
export PULSE_SINK=bfmetest
wineboot -i
wine cmd /c ver
parec --latency-msec=10 --device=bfmetest.monitor --raw --format=s16le --channels=1 --rate=8000 > monitor.raw &
recorder=$!
sleep 3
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
kill "$recorder"
wait "$recorder" || true
cat probe.log
grep 'audioDone=1' probe.log
grep 'click=1' probe.log
python3 - <<'PY'
from PIL import Image
import array
samples = array.array('h',open('monitor.raw','rb').read())
peak = max(map(abs,samples))
print("PCM peak",peak)
assert peak > 1000
for file, expected in [('blue.png',(36,96,219)),('green.png',(32,189,96))]:
    pixel = Image.open(file).convert('RGB').getpixel((240,180))
    print(file, pixel)
    assert pixel == expected
PY
