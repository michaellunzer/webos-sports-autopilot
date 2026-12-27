#!/usr/bin/env -S uv run --script
# /// script
# dependencies = ["pillow", "numpy"]
# ///
"""Run the decisions over saved screenshots named HHMMSS.jpg.  usage: replay.py DIR [FROM TO]"""
import pathlib, sys
from brain import Brain, look

brain = Brain()
lo, hi = (sys.argv + ["000000", "999999"])[2:4] if len(sys.argv) > 2 else ("000000", "999999")
for f in sorted(pathlib.Path(sys.argv[1]).glob("*.jpg")):
    t = f.stem
    if lo <= t <= hi:
        view, sel, logos = look(f.read_bytes())
        acts = brain.step(int(t[:2]) * 3600 + int(t[2:4]) * 60 + int(t[4:]), view, sel, logos)
        if acts:
            print(t, view, sel, [int(x) for x in logos], *acts)
