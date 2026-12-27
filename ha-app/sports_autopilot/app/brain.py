"""What to do about commercials, from one screenshot at a time. No I/O here."""
import io, pathlib
import numpy as np
from PIL import Image

MATCH = 0.5          # logo frames score about 0.9, others about 0.05
AD_AFTER_S = 6       # logo must be missing this long to count as a commercial
ARMED_FOR_S = 360    # after this long with no logo, assume football is over
MIN_SWITCH_S = 8
HANDS_OFF_S = 60     # leave switching alone after the viewer moves the selection
CHECK_S = 9          # how long to look for another game after leaving full screen

_DIR = pathlib.Path(__file__).parent / "logos"
_FULL = [np.load(p) for p in sorted(_DIR.glob("logo_*.npz"))]
_TILE = [np.load(p) for p in sorted(_DIR.glob("tile_*.npz"))]
FULL_BOX = (1640, 20, 1910, 110)          # on a 1920x1080 screenshot
TILES = [(24, 280, 952, 803), (971, 280, 1897, 803)]  # two-game multiview
TILE_SIZE, TILE_BOX = (928, 523), (700, 8, 920, 56)

def _score(img, templates):
    a = np.asarray(img.convert("L"), float)
    gx, gy = np.zeros_like(a), np.zeros_like(a)
    gx[:, 1:] = a[:, 1:] - a[:, :-1]
    gy[1:] = a[1:] - a[:-1]
    best = 0.0
    for t in templates:
        m, mx, my = t["m"], t["mx"], t["my"]
        best = max(best, float(((gx[m] * mx + gy[m] * my) > 0.4 * (mx * mx + my * my)).mean()))
    return best

def look(jpeg):
    """-> ("multi", selected 0/1, [logo?, logo?]) or ("full", None, [logo?])"""
    im = Image.open(io.BytesIO(jpeg)).convert("RGB")
    g = np.asarray(im.convert("L"), float)
    if g[180:260].mean() < 8 and g[880:1020].mean() < 8:
        border = [g[300:780, x - 1:x + 2].mean() for x in (21, 968)]
        if (border[0] > 60) != (border[1] > 60):
            logos = [_score(im.crop(b).resize(TILE_SIZE).crop(TILE_BOX), _TILE) >= MATCH for b in TILES]
            return "multi", 0 if border[0] > 60 else 1, logos
    return "full", None, [_score(im.crop(FULL_BOX), _FULL) >= MATCH]

class Brain:
    """step() returns a list of actions: mute, unmute, left, right, menu, select.

    In YouTube TV, "select" on a multiview tile goes full screen and "menu"
    comes back, so a full-screen break can look for another game that is on.
    That is only tried when full screen was entered from multiview.
    """
    def __init__(self):
        self.muted = False               # muted by us
        self.last_game = None            # any logo, anywhere
        self.full_seen = None
        self.tile_seen = [None, None]
        self.multi_at = None             # last time multiview was on screen
        self.selected = None
        self.switched_at = -1e9
        self.hands_off_until = 0
        self.ad = False                  # what we are hearing is a commercial
        self.from_multi = False          # "menu" from full screen leads to multiview
        self.checking = None             # when we left full screen to look around
        self.checked = False             # already looked during this break

    def step(self, now, view, selected, logos):
        if any(logos):
            self.last_game = now
        armed = self.last_game is not None and now - self.last_game < ARMED_FOR_S
        actions, ad = [], self.ad
        if view == "multi":
            if self.multi_at is None or now - self.multi_at > 20:
                self.tile_seen = [None, None]
                self.selected = None
            self.multi_at = now
            self.from_multi, self.full_seen = True, None
            for i, on in enumerate(logos):
                if on:
                    self.tile_seen[i] = now
            if self.selected not in (None, selected) and now - self.switched_at > 5:
                self.hands_off_until = now + HANDS_OFF_S
            self.selected = selected
            other = 1 - selected
            if self.checking is not None and self.tile_seen[selected] is None:
                self.tile_seen[selected] = now - AD_AFTER_S  # we left it in a break
            seen = self.tile_seen[selected]
            ad = seen is not None and now - seen >= AD_AFTER_S and armed
            if (ad and logos[other] and (now >= self.hands_off_until or self.checking is not None)
                    and now - self.switched_at >= MIN_SWITCH_S):
                self.switched_at = now
                self.selected = other
                self.checking = None
                actions.append("right" if other == 1 else "left")
                ad = False
            elif now - self.switched_at < 4:  # the screen has not caught up yet
                ad = False
            elif self.checking is not None and (logos[selected] or now - self.checking >= CHECK_S):
                self.checking = None          # nothing else on, or ours is back
                actions.append("select")
                self.full_seen = now
        elif self.checking is not None:
            if now - self.checking >= CHECK_S:  # multiview never showed up
                self.checking, self.from_multi = None, False
        else:
            if logos[0]:
                self.full_seen, ad, self.checked = now, False, False
            else:
                ad = armed and (self.ad or (self.full_seen is not None
                                            and now - self.full_seen >= AD_AFTER_S))
                if ad and self.from_multi and not self.checked and now >= self.hands_off_until:
                    self.checking, self.checked = now, True
                    self.selected = None
                    self.tile_seen = [None, None]
                    self.multi_at = now
                    actions.append("menu")
        self.ad = ad
        if ad and not self.muted:
            self.muted = True
            actions.insert(0, "mute")
        elif not ad and self.muted:
            self.muted = False
            actions.append("unmute")
        return actions
