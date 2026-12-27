#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["aiowebostv", "aiohttp"]
# ///
"""Save what is on an LG webOS TV's screen every few seconds, from another computer.

usage: capture.py TV_HOST OUT_DIR [--interval 3] [--minutes 60]
The first run shows an Allow prompt on the TV; the key is saved for later runs.
"""
import argparse, asyncio, pathlib, ssl, time
import aiohttp
from aiowebostv import WebOsClient

KEY = pathlib.Path.home() / ".config/sports-autopilot/tv-key"

async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("host"); ap.add_argument("out", type=pathlib.Path)
    ap.add_argument("--interval", type=float, default=3)
    ap.add_argument("--minutes", type=float, default=60)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    key = KEY.read_text().strip() if KEY.exists() else None
    client = WebOsClient(a.host, client_key=key)
    await client.connect()
    KEY.parent.mkdir(parents=True, exist_ok=True)
    KEY.touch(mode=0o600); KEY.write_text(client.client_key)
    print("connected", flush=True)
    insecure = ssl.create_default_context()  # the TV uses a self-signed certificate
    insecure.check_hostname = False; insecure.verify_mode = ssl.CERT_NONE
    end = time.time() + a.minutes * 60
    async with aiohttp.ClientSession() as web:
        while time.time() < end:
            start = time.time()
            try:
                shot = await client.request("tv/executeOneShot")
                async with web.get(shot["imageUri"], ssl=insecure) as r:
                    r.raise_for_status()
                    (a.out / time.strftime("%H%M%S.jpg")).write_bytes(await r.read())
            except Exception as e:
                print(time.strftime("%H:%M:%S"), "capture failed:", e, flush=True)
                if not client.is_connected():
                    await client.connect()
            await asyncio.sleep(max(0, a.interval - (time.time() - start)))
    await client.disconnect()

asyncio.run(main())
