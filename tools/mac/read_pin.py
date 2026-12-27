#!/usr/bin/env -S uv run --python 3.12 --script
# /// script
# dependencies = ["aiowebostv", "aiohttp", "pillow"]
# ///
"""Read the Apple TV's pairing code off the TV screen and write it to PIN_FILE.

usage: read_pin.py TV_HOST PIN_FILE      (needs the `tesseract` program)

The Apple TV drops a pairing that waits too long for a person to type the code.
"""
import asyncio, io, pathlib, re, ssl, subprocess, sys, time
import aiohttp
from aiowebostv import WebOsClient
from PIL import Image, ImageOps

KEY = pathlib.Path.home() / ".config/sports-autopilot/tv-key"
MIN_HEIGHT = 45  # the code's digits are far taller than a score bug's, on 1920x1080

def shapes(ink):
    """Bounding boxes [left, top, right, bottom] of the connected ink in a bytes-per-pixel image."""
    w, h = ink.size
    data = ink.tobytes()
    parent, boxes, above = [], [], []

    def root(i):
        while parent[i] != i:
            parent[i] = i = parent[parent[i]]
        return i

    for y in range(h):
        here = []
        for m in re.finditer(rb"\xff+", data[y * w:(y + 1) * w]):
            x0, x1 = m.span()
            label = len(parent)
            parent.append(label); boxes.append([x0, y, x1, y + 1])
            for a0, a1, other in above:
                if a0 <= x1 and x0 <= a1:  # touches a run on the row above
                    r, q = root(label), root(other)
                    if r != q:
                        parent[q] = r
                        b, c = boxes[r], boxes[q]
                        boxes[r] = [min(b[0], c[0]), min(b[1], c[1]), max(b[2], c[2]), max(b[3], c[3])]
            here.append((x0, x1, label))
        above = here
    return [boxes[i] for i in range(len(parent)) if parent[i] == i]

def rows_of_four(boxes):
    """Sets of four digit-shaped boxes of one height on one line."""
    tall = [b for b in boxes if MIN_HEIGHT <= b[3] - b[1] <= 260 and 6 <= b[2] - b[0] <= (b[3] - b[1]) * 1.1]
    rows = []
    for b in sorted(tall, key=lambda b: b[1]):
        h = b[3] - b[1]
        for row in rows:
            rh = row[0][3] - row[0][1]
            if abs(b[1] - row[0][1]) < rh * 0.15 and abs(h - rh) < rh * 0.15:
                row.append(b)
                break
        else:
            rows.append([b])
    return [sorted(row) for row in rows if len(row) == 4]

def ocr(img):
    png = io.BytesIO(); img.save(png, "PNG")
    out = subprocess.run(["tesseract", "stdin", "stdout", "--psm", "8",
                          "-c", "tessedit_char_whitelist=0123456789"],
                         input=png.getvalue(), capture_output=True, check=True).stdout.decode()
    return "".join(out.split())

def read_code(screen):
    """The four-digit code in the middle of the screen, or None."""
    screen = screen.convert("L").resize((1920, 1080))
    w, h = screen.size
    middle = screen.crop((w // 5, h // 5, w * 4 // 5, h * 4 // 5))
    for light in (True, False):  # light digits on dark, or dark on light
        for t in (170, 128, 90):
            ink = middle.point(lambda v: 255 if (v > t) == light else 0)
            for row in rows_of_four(shapes(ink)):
                # Set the four digits close together, black on white, and read them as one word.
                glyphs = [ImageOps.invert(ink.crop(tuple(b))) for b in row]
                line = Image.new("L", (sum(g.width for g in glyphs) + 120,
                                       max(g.height for g in glyphs) + 60), 255)
                x = 40
                for g in glyphs:
                    line.paste(g, (x, 30)); x += g.width + 14
                code = ocr(line.resize((line.width // 2, line.height // 2)))
                if len(code) == 4:
                    return code
    return None

async def main():
    host, pin_file = sys.argv[1], pathlib.Path(sys.argv[2])
    client = WebOsClient(host, client_key=KEY.read_text().strip())
    await client.connect()
    tls = ssl.create_default_context()  # the TV uses a self-signed certificate
    tls.check_hostname = False; tls.verify_mode = ssl.CERT_NONE
    last, end = None, time.time() + 90
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=8)) as web:
            await asyncio.sleep(3)  # let the Apple TV draw the code
            while time.time() < end and not pin_file.exists():
                shot = await client.request("tv/executeOneShot")
                async with web.get(shot["imageUri"], ssl=tls) as r:
                    r.raise_for_status()
                    code = read_code(Image.open(io.BytesIO(await r.read())))
                if code and code == last:  # two matching reads
                    pin_file.write_text(code)
                    print("read the code off the screen", flush=True)
                    return
                last = code
                await asyncio.sleep(1)
        print("no code seen on screen", flush=True)
    finally:
        await client.disconnect()

if __name__ == "__main__":
    asyncio.run(main())
