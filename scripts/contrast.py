"""Contrast check for the review UI's colour pairs (WCAG formula; semi-transparent colours are blended onto what is beneath).
Run: python scripts/contrast.py   Exits 1 if any text pair is under 4.5:1."""
import sys


def rgba(h):
    if h.startswith("rgba"):
        r, g, b, a = [float(x) for x in h[5:-1].split(",")]
        return r, g, b, a
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 1.0


def over(fg, bg):
    r, g, b, a = rgba(fg)
    br, bg_, bb, _ = rgba(bg) if isinstance(bg, str) else bg
    return a * r + (1 - a) * br, a * g + (1 - a) * bg_, a * b + (1 - a) * bb, 1.0


def lum(c):
    f = lambda v: (v / 255 / 12.92) if v / 255 <= 0.03928 else (((v / 255) + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2])


def ratio(fg, bg):
    base = rgba(bg)
    f = fg if isinstance(fg, tuple) else over(fg, base)
    l1, l2 = sorted([lum(f), lum(base)], reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


def tint(bgtint, base):
    r = over(bgtint, base)
    return "#%02x%02x%02x" % tuple(round(x) for x in r[:3])


SCHEMES = {
    "light": dict(bg="#f5f5f7", surface="#ffffff", surface2="#fafafc", text="#1d1d1f", text2="#6e6e73", accent="#0062ce", accent_fill="#0071e3",
                  green="#1a7a33", orange="#9a5200", red="#c4001a",
                  green_bg="rgba(52,199,89,.14)", orange_bg="rgba(255,159,10,.16)", red_bg="rgba(255,59,48,.12)", blue_bg="rgba(0,113,227,.10)"),
    "dark": dict(bg="#000000", surface="#1c1c1e", surface2="#232326", text="#f5f5f7", text2="#a1a1a6", accent="#3f9eff", accent_fill="#0a6fd0",
                 green="#30d158", orange="#ff9f0a", red="#ff6961",
                 green_bg="rgba(52,199,89,.14)", orange_bg="rgba(255,159,10,.16)", red_bg="rgba(255,59,48,.12)", blue_bg="rgba(0,113,227,.10)"),
}
fail = False
for name, c in SCHEMES.items():
    pairs = [("text on bg", c["text"], c["bg"]), ("text on surface", c["text"], c["surface"]), ("secondary on bg", c["text2"], c["bg"]),
             ("secondary on surface", c["text2"], c["surface"]), ("secondary on surface-2", c["text2"], c["surface2"]),
             ("accent text on surface", c["accent"], c["surface"]), ("accent text on bg", c["accent"], c["bg"]),
             ("white on accent fill", "#ffffff", c["accent_fill"]), 
             ("accent text on blue chip", c["accent"], tint(c["blue_bg"], c["surface"]))]
    for k in ("green", "orange", "red"):
        pairs.append((f"{k} chip on surface", c[k], tint(c[f"{k}_bg"], c["surface"])))
    for k in ("orange", "red", "green"):
        pairs.append((f"evidence text (primary, 85% opacity) on {k} card", over("rgba(%d,%d,%d,.85)" % rgba(c["text"])[:3], tint(c[f"{k}_bg"], c["surface"])), tint(c[f"{k}_bg"], c["surface"])))
    for label, fg, bg in pairs:
        r = ratio(fg, bg)
        ok = r >= 4.5
        fail |= not ok
        print(f"{name:5} {'ok  ' if ok else 'FAIL'} {r:5.2f}  {label}")
sys.exit(1 if fail else 0)
