#!/usr/bin/env -S uv run --script
# /// script
# dependencies = ["pillow", "numpy"]
# ///
from brain import Brain

def run(brain, start, seconds, view, sel, logos):
    done = []
    for t in range(start, start + seconds, 2):
        for a in brain.step(t, view, sel, logos):
            done.append(a)
            sel = {"left": 0, "right": 1}.get(a, sel)  # the Apple TV does as told
    return done

# multiview: selected game breaks, other is on -> move there, no mute
b = Brain()
assert run(b, 0, 20, "multi", 0, [True, True]) == []
assert run(b, 20, 12, "multi", 0, [False, True]) == ["right"]
assert run(b, 32, 20, "multi", 1, [False, True]) == []
# both break -> mute; the other comes back first -> move and unmute
assert run(b, 52, 20, "multi", 1, [False, False]) == ["mute"]
assert run(b, 72, 6, "multi", 1, [True, False]) == ["left", "unmute"]
# viewer moves onto a commercial: mute it, but leave the selection alone
b = Brain()
run(b, 0, 20, "multi", 0, [True, True])
run(b, 20, 10, "multi", 0, [True, False])
assert run(b, 30, 20, "multi", 1, [True, False]) == ["mute"]
# full screen: mute the break, unmute when the game is back
b = Brain()
run(b, 0, 20, "full", None, [True])
assert run(b, 20, 20, "full", None, [False]) == ["mute"]
assert run(b, 40, 4, "full", None, [True]) == ["unmute"]
# never saw football: never touch the sound
assert run(Brain(), 0, 60, "full", None, [False]) == []
# full screen entered from multiview: look for another game, and take it
def watch_full():
    b = Brain()
    run(b, 0, 20, "multi", 0, [True, True])
    run(b, 20, 20, "full", None, [True])
    assert run(b, 40, 8, "full", None, [False]) == ["mute", "menu"]
    return b
b = watch_full()
assert run(b, 48, 6, "multi", 0, [False, True]) == ["right", "unmute"]
# nothing else on: go back to full screen and stay muted until the game returns
b = watch_full()
assert run(b, 48, 12, "multi", 0, [False, False]) == ["select"]
assert run(b, 60, 40, "full", None, [False]) == []
assert run(b, 100, 4, "full", None, [True]) == ["unmute"]
# multiview does not appear: press nothing more
b = watch_full()
assert run(b, 48, 30, "full", None, [False]) == []
print("ok")
