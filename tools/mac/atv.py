#!/usr/bin/env -S uv run --python 3.12 --script
# /// script
# dependencies = ["pyatv", "srptools<2"]
# ///
"""Send remote-control commands to a paired Apple TV (see atv_pair.py).

usage: atv.py ADDRESS STEP...
STEP: up down left right select menu home play_pause, sleep=SECONDS, apps, launch=BUNDLE_ID_OR_URL
"""
import asyncio, json, pathlib, sys
import pyatv
from pyatv.const import Protocol

STORE = pathlib.Path.home() / ".config/sports-autopilot/appletv.json"
KEYS = {"up", "down", "left", "right", "select", "menu", "home", "play_pause"}

async def main():
    address, steps = sys.argv[1], sys.argv[2:]
    loop = asyncio.get_running_loop()
    found = await pyatv.scan(loop, hosts=[address])
    if not found:
        sys.exit("Apple TV not found")
    for name, credentials in json.loads(STORE.read_text())[address].items():
        found[0].set_credentials(Protocol[name], credentials)
    atv = await pyatv.connect(found[0], loop)
    try:
        for step in steps:
            verb, _, arg = step.partition("=")
            if verb in KEYS:
                await getattr(atv.remote_control, verb)()
                await asyncio.sleep(0.4)
            elif verb == "sleep":
                await asyncio.sleep(float(arg))
            elif verb == "apps":
                for app in await atv.apps.app_list():
                    print(app.identifier, app.name)
            elif verb == "launch":
                await atv.apps.launch_app(arg)
            else:
                sys.exit(f"unknown step: {step}")
    finally:
        await asyncio.gather(*atv.close())

asyncio.run(main())
