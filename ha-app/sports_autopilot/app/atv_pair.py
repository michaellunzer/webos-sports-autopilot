#!/usr/bin/env -S uv run --python 3.12 --script
# /// script
# dependencies = ["pyatv", "srptools<2"]  # pyatv 0.18 breaks with srptools 2
# ///
"""Pair this computer with an Apple TV. The code shown on the TV is read from PIN_FILE.

usage: atv_pair.py ADDRESS PIN_FILE [companion|airplay]
"""
import asyncio, json, pathlib, sys
import pyatv
from pyatv.const import Protocol

STORE = pathlib.Path.home() / ".config/sports-autopilot/appletv.json"

async def main():
    address, pin_file = sys.argv[1], pathlib.Path(sys.argv[2])
    proto = {"companion": Protocol.Companion, "airplay": Protocol.AirPlay}[sys.argv[3] if len(sys.argv) > 3 else "companion"]
    loop = asyncio.get_running_loop()
    found = await pyatv.scan(loop, hosts=[address])
    if not found:
        sys.exit("Apple TV not found")
    pairing = await pyatv.pair(found[0], proto, loop, name="Sports Autopilot")
    await pairing.begin()
    print("waiting for code", flush=True)
    try:
        for _ in range(180):
            if pin_file.exists():
                break
            await asyncio.sleep(1)
        else:
            sys.exit("no code within 3 minutes")
        pairing.pin(int(pin_file.read_text().strip()))
        await pairing.finish()
        if not pairing.has_paired:
            sys.exit("pairing failed")
        STORE.parent.mkdir(parents=True, exist_ok=True)
        STORE.touch(mode=0o600)
        data = json.loads(STORE.read_text() or "{}")
        data.setdefault(address, {})[proto.name] = pairing.service.credentials
        STORE.write_text(json.dumps(data))
        print("paired", proto.name, flush=True)
    finally:
        await pairing.close()

asyncio.run(main())
