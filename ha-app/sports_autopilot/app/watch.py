#!/usr/bin/env -S uv run --python 3.12 --script
# /// script
# dependencies = ["aiowebostv", "aiohttp", "pillow", "numpy", "pyatv", "srptools<2"]
# ///
"""Dodge commercials: watch an LG TV's screen, steer the Apple TV, mute the TV.

usage: watch.py TV_HOST APPLE_TV_HOST FRAME_DIR [--dry-run] [--minutes 180]

In two-game multiview it moves to the other game when the selected one breaks.
From full screen (entered from multiview) it goes back to look for another game.
Otherwise it mutes until the game is back. Knows the FOX and CBS corner logos.
It only unmutes what it muted, and unmutes when it exits.
"""
import argparse, asyncio, json, pathlib, signal, ssl, time
import aiohttp
import pyatv
from pyatv.const import Protocol
from aiowebostv import WebOsClient
from brain import Brain, look

CONF = pathlib.Path.home() / ".config/sports-autopilot"
HDMI_APP = "com.webos.app.hdmi2"

def say(*words):
    print(time.strftime("%H:%M:%S"), *words, flush=True)

async def apple_tv(address):
    loop = asyncio.get_running_loop()
    found = await pyatv.scan(loop, hosts=[address])
    for name, cred in json.loads((CONF / "appletv.json").read_text())[address].items():
        found[0].set_credentials(Protocol[name], cred)
    return await pyatv.connect(found[0], loop)

async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tv"); ap.add_argument("atv"); ap.add_argument("out", type=pathlib.Path)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--minutes", type=float, default=180)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    stop = asyncio.Event()
    for sig in (signal.SIGINT, signal.SIGTERM):
        asyncio.get_running_loop().add_signal_handler(sig, stop.set)
    client = WebOsClient(a.tv, client_key=(CONF / "tv-key").read_text().strip())
    await client.connect()
    remote = await apple_tv(a.atv)
    say("connected", "(dry run)" if a.dry_run else "")
    tls = ssl.create_default_context()  # the TV uses a self-signed certificate
    tls.check_hostname = False; tls.verify_mode = ssl.CERT_NONE
    brain, muted, last = Brain(), False, None
    end = time.time() + a.minutes * 60
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=8)) as web:
        try:
            while time.time() < end and not stop.is_set():
                start = time.time()
                try:
                    if not client.is_connected():
                        await client.connect()
                    shot = await client.request("tv/executeOneShot")
                    async with web.get(shot["imageUri"], ssl=tls) as r:
                        r.raise_for_status()
                        jpeg = await r.read()
                    (a.out / time.strftime("%H%M%S.jpg")).write_bytes(jpeg)
                    if client.tv_state.current_app_id == HDMI_APP:
                        view, selected, logos = look(jpeg)
                        actions = brain.step(time.time(), view, selected, logos)
                    else:  # not on the Apple TV: give the sound back
                        view, selected, logos, actions = "other input", None, [], ["unmute"] if muted else []
                        brain = Brain()
                    state = (view, selected, tuple(logos))
                    if state != last:
                        say("see", view, selected, [int(x) for x in logos]); last = state
                    for act in actions:
                        say("do", act)
                        if a.dry_run:
                            continue
                        if act in ("left", "right", "menu", "select"):
                            try:
                                await getattr(remote.remote_control, act)()
                            except Exception:
                                remote = await apple_tv(a.atv)
                                await getattr(remote.remote_control, act)()
                        elif act == "mute" and not client.tv_state.muted:
                            await client.set_mute(True); muted = True
                        elif act == "unmute" and muted:
                            await client.set_mute(False); muted = False
                except Exception as e:
                    say("error:", type(e).__name__, e)
                    await asyncio.sleep(2)
                await asyncio.sleep(max(0, 1.5 - (time.time() - start)))
        finally:
            if muted:
                await client.set_mute(False); say("unmuted on exit")
            await asyncio.gather(*remote.close())
            await client.disconnect()

asyncio.run(main())
