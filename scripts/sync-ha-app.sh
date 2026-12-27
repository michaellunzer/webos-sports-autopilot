#!/bin/sh
# Copy the autopilot scripts into the Home Assistant app folder before installing it.
set -e
root=$(cd "$(dirname "$0")/.." && pwd)
app="$root/ha-app/sports_autopilot/app"
[ -f "$root/tools/mac/watch.py" ] || { echo "tools/mac/watch.py not found" >&2; exit 1; }
rm -rf "$app"
mkdir -p "$app/logos"
cp "$root"/tools/mac/*.py "$app/"
cp "$root"/tools/mac/logos/*.npz "$app/logos/"
echo "copied to $app"
