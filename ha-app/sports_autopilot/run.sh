#!/bin/bash
# Runs the autopilot and restarts it if it stops (TV off, network blip).

export HOME=/data PYTHONUNBUFFERED=1   # pairing keys persist in /data/.config
CONF=/data/.config/sports-autopilot
IMPORT=/share/sports-autopilot
FRAMES=/tmp/frames
mkdir -p "$CONF" "$FRAMES"
chmod 700 "$CONF"

# Pairing keys copied from the computer that already paired.
for f in tv-key appletv.json; do
  if [ -f "$IMPORT/$f" ] && [ ! -f "$CONF/$f" ]; then
    install -m 600 "$IMPORT/$f" "$CONF/$f"
    echo "imported $f"
  fi
done

opt() { python -c 'import json,sys; print(json.load(open("/data/options.json"))[sys.argv[1]])' "$1"; }
TV=$(opt tv_host)
ATV=$(opt apple_tv_host)
DRY=()
[ "$(opt dry_run)" = "True" ] && DRY=(--dry-run)

if [ -z "$TV" ] || [ -z "$ATV" ]; then
  echo "Set tv_host and apple_tv_host in the app's Configuration tab."
  exit 1
fi
# The Apple TV's pairing code arrives on stdin (the hassio.addon_stdin action).
rm -f /tmp/pin
exec 3<&0
while read -r line <&3; do
  code=$(printf '%s' "$line" | tr -dc 0-9)
  [ -n "$code" ] && echo "$code" > /tmp/pin
done &

child=
# watch.py unmutes on SIGTERM, so pass it on and wait.
trap '[ -n "$child" ] && kill -TERM "$child" 2>/dev/null && wait "$child"; exit 0' TERM INT

# A frame is saved every few seconds; keep only the last 10 minutes.
while true; do find "$FRAMES" -type f -mmin +10 -delete; sleep 60; done &

while true; do
  if [ ! -f "$CONF/tv-key" ]; then
    echo "Pairing with the TV: choose Yes on the TV screen."
    python /app/capture.py "$TV" "$FRAMES" --minutes 0.05 &
  elif [ ! -f "$CONF/appletv.json" ]; then
    echo "Pairing with the Apple TV: send the code shown on the TV to this app."
    rm -f /tmp/pin
    python /app/atv_pair.py "$ATV" /tmp/pin &
  else
    python /app/watch.py "$TV" "$ATV" "$FRAMES" "${DRY[@]}" --minutes 1000000 &
  fi
  child=$!
  wait "$child"
  sleep 15 &   # in the background, so a stop isn't delayed
  child=$!
  wait "$child"
done
