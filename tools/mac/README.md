# Running the autopilot from another computer

For YouTube TV on an **Apple TV** plugged into an LG webOS TV. The TV supplies screenshots
and mute, the Apple TV takes the remote-control presses. Nothing here is Mac-specific; it
needs a machine on the same network with `uv` that stays awake.

| File | What it does |
|---|---|
| `brain.py` | Reads one screenshot and decides: mute, unmute, left, right, menu, select |
| `watch.py` | The loop: `./watch.py TV_HOST APPLE_TV_HOST FRAME_DIR` |
| `atv_pair.py`, `atv.py` | Pair with the Apple TV, send keys by hand |
| `capture.py` | Save screenshots without acting |
| `replay.py`, `test_brain.py` | Check the decisions offline |
| `logos/` | FOX and CBS corner-logo templates, full screen and two-game multiview |

## Setting up a new machine

Pairing keys live in `~/.config/sports-autopilot/` and are **never committed**.

1. TV: `./capture.py TV_HOST /tmp/shots`, accept the prompt on the TV, stop it.
2. Apple TV: `./atv_pair.py APPLE_TV_HOST /tmp/pin`, then write the on-screen code to `/tmp/pin`.
3. Run `./watch.py`. Run only **one** copy at a time, or two will fight over the TV.

## Known limits

- Two-game multiview only; FOX and CBS only.
- A network promo showing its own logo can pass as the game.
- Full screen looks for another game only if it was opened from multiview.
- `watch.py` keeps every screenshot (about 200 KB every 2 s), so prune `FRAME_DIR` for long runs.
- `HDMI_APP` in `watch.py` assumes the Apple TV is on HDMI 2.
