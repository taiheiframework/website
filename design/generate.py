"""Draws the Taihei Framework crest: three interlocking circles and a teal dot inside an open,
brushed ensō.

The ensō is computed, not traced: a centreline that drifts slightly outwards, a width profile
(an oblique landing with dry streaks, a full belly, a long release) and a dry tail of bristle
bands that open up and run out one by one. Seeded noise keeps the edges alive and the output
reproducible.

    python3 design/generate.py assets/brand

writes taihei-framework-crest.svg, taihei-framework-crest-on-dark.svg and favicon.svg into the
given directory. design/render-icons.sh makes the raster icons from them.
"""
import math, random, sys, os

INK_LIGHT, DOT_LIGHT = "#251A06", "#08888C"
INK_DARK, DOT_DARK = "#F4E9D7", "#6FBEC1"
C = 100.0

def f(x):
    s = f"{x:.1f}"
    return s[:-2] if s.endswith(".0") else s


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


class Noise:
    """A sum of a few sines with seeded phases: smooth, deterministic, no wobble at low order."""

    def __init__(self, seed, terms):
        r = random.Random(seed)
        self.terms = [(a, k, r.uniform(0, 2 * math.pi)) for a, k in terms]

    def __call__(self, x):
        return sum(a * math.sin(k * x + p) for a, k, p in self.terms)


def enso(p):
    """Returns a list of polygons (lists of points) for one enso."""
    start = math.radians(p["start"])          # where the brush lands (SVG angle, clockwise)
    sweep = math.radians(p["sweep"])          # how far it travels
    r0, r_drift = p["r"], p["drift"]          # centreline radius and its drift towards the tail
    wmax = p["w"]
    split = p["split"]                        # where the body breaks into bristles
    edge = Noise(p["seed"], [(0.5, 37), (0.3, 83), (0.2, 151)])
    edge2 = Noise(p["seed"] + 1, [(0.5, 41), (0.3, 89), (0.2, 163)])
    belly = Noise(p["seed"] + 2, [(0.06, 2.3), (0.04, 3.7)])

    def centre(t):
        th = start + sweep * t
        r = r0 + r_drift * smooth((t - 0.55) / 0.45) + 1.2 * math.sin(math.pi * t) * p.get("bulge", 0)
        return th, r

    def width(t):
        # landing press: a heavier head, a full belly, then a long confident release
        rise = 1 + 0.14 * (1 - smooth(t / 0.08))
        fall = 1 - p["release"] * smooth((t - p["fall_from"]) / (1 - p["fall_from"]))
        return wmax * rise * fall * (1 + belly(t * 6))

    sharp = p.get("head") == "sharp"
    tip_len = p.get("tip_len", 0.02)

    def tip(t):
        # the brush tip lands first on the outer side and presses down within a few degrees
        if not sharp:
            return 1.0, 0.0
        frac = p.get("tip_min", 0.3) + (1 - p.get("tip_min", 0.3)) * smooth((t + tip_len) / (tip_len + p.get("press", 0.05)))
        return frac, (1 - frac) * p.get("tip_bias", 0.75)

    def pt(t, side, at=None):
        th, r = centre(t)
        frac, shift = tip(t)
        w = width(max(t, 0))
        rough = edge(t) if side > 0 else edge2(t)
        calm = 1 - smooth((t - (split - 0.12)) / 0.1)  # the bristles carry no edge noise
        rr = r + shift * w / 2 + side * (frac * w / 2 + rough * p["rough"] * calm * frac)
        if at is not None:
            rr = r + shift * w / 2 + at * frac * w / 2
        return (C + rr * math.cos(th), C + rr * math.sin(th))

    polys = []
    n = p["n"]
    ts = [split * i / n for i in range(n + 1)]
    if sharp:
        ts = [-tip_len + (0.06 + tip_len) * i / 24 for i in range(24)] + [t for t in ts if t >= 0.06]
        inner_ts = [t for t in ts if t >= p.get("inner_from", 0)]  # a diagonal cut, the outer corner first
        outer = [pt(t, 1) for t in ts]
        inner = [pt(t, -1) for t in reversed(inner_ts)]
        polys.append(outer + inner)
        # dry streaks where the landing brush splays: slits wound against the body, so they cut it
        for c, hw, t0, t1 in p.get("slits", []):
            m = 14
            sl = [t0 + (t1 - t0) * j / m for j in range(m + 1)]
            a = [pt(t, 0, at=c - hw * math.sin(math.pi * (t - t0) / (t1 - t0)) ** 0.7) for t in sl]
            b = [pt(t, 0, at=c + hw * math.sin(math.pi * (t - t0) / (t1 - t0)) ** 0.7) for t in reversed(sl)]
            polys.append(a + b)
    else:
        outer = [pt(t, 1) for t in ts]
        inner = [pt(t, -1) for t in reversed(ts)]
        # the landing: a blunt, slightly lopsided head
        th0, r00 = centre(0)
        w0 = width(0)
        head = []
        for k in range(1, 8):
            a = math.pi * k / 8
            lateral = math.cos(a) * w0 / 2
            back = math.sin(a) * w0 * 0.5 * (1 - 0.45 * math.cos(a))
            rr = r00 - lateral
            thb = th0 - back / r00
            head.append((C + rr * math.cos(thb), C + rr * math.sin(thb)))
        polys.append(outer + inner + head)

    # the dry tail: bristle bands that drift apart and run out one by one
    rnd = random.Random(p["seed"] + 7)
    nb = p["bristles"]
    cuts = [-1 + 2 * (k + rnd.uniform(-0.25, 0.25)) / nb for k in range(1, nb)]
    bounds = [-1] + cuts + [1]
    for i in range(nb):
        a0, b0 = bounds[i], bounds[i + 1]
        mid, half = (a0 + b0) / 2, (b0 - a0) / 2
        end = p["tail_end"] if i in p.get("long", []) else p["tail_end"] - p["tail_spread"] * rnd.uniform(0.2, 1)
        thin = [1.15, 0.8, 1.15, 1.15, 0.72, 1.15, 0.9, 1.15][(i + p["seed"]) % 8]
        t_from = split - 0.03
        m = max(8, int((end - t_from) * 90))
        ts_b = [t_from + (end - t_from) * j / m for j in range(m + 1)]
        span = p["tail_end"] - split

        def band(t, side, mid=mid, half=half, end=end, thin=thin):
            g = smooth((t - split) / span)
            h = half * (1.1 - (1.1 - thin) * g)
            # each bristle runs dry over the last stretch of its own length
            h *= (1 - smooth((t - (end - p["dry"])) / p["dry"])) ** 0.6
            c = mid * (1 + 0.12 * g)
            th, r = centre(t)
            rr = r + (c + side * h) * width(t) / 2
            return (C + rr * math.cos(th), C + rr * math.sin(th))

        polys.append([band(t, 1) for t in ts_b] + [band(t, -1) for t in reversed(ts_b)])
    return polys


def path_d(poly):
    # relative coordinates on a 0.1 grid keep each file a few KB
    q = [(round(x * 10), round(y * 10)) for x, y in poly]
    s = "M" + f(q[0][0] / 10) + " " + f(q[0][1] / 10) + "l"
    out = []
    for (x0, y0), (x1, y1) in zip(q, q[1:]):
        if (x1, y1) != (x0, y0):
            out.append(f((x1 - x0) / 10) + " " + f((y1 - y0) / 10))
    s += " ".join(out).replace(" -", "-")
    return s + "z"


CENTRES = [(100, 66), (129.445, 117), (70.555, 117)]


def svg(p, ink, dot, size=200, circles=True, style=""):
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200" width="{size}" height="{size}" role="img" aria-labelledby="title">',
        '<title id="title">Taihei Framework</title>',
    ]
    if style:
        parts.append(style)
    d = "".join(path_d(q) for q in enso(p))
    parts.append(f'<path {ink} d="{d}"/>')
    if circles:
        parts.append(f'<g fill="none" {ink.replace("fill", "stroke")} stroke-width="{p["inner_w"]}">')
        for x, y in CENTRES:
            parts.append(f'<circle cx="{x}" cy="{y}" r="38"/>')
        parts.append("</g>")
    parts.append(f'<circle cx="100" cy="100" r="{p.get("dot_r", 9)}" {dot}/>')
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


# The gap sits at the upper right; the brush lands there with an oblique, dry cut, travels
# clockwise and runs dry along the top.
CREST = dict(r=86.5, drift=1.5, rough=0.6, n=70, split=0.68, fall_from=0.4, release=0.35,
             bristles=6, tail_end=1.0, tail_spread=0.2, dry=0.14, inner_w=8,
             w=17, seed=11, long=[2, 4], start=-26, sweep=326,
             head="sharp", tip_len=0.014, press=0.03, tip_min=0.8, tip_bias=0.2, inner_from=0.012,
             slits=[(0.5, 0.06, -0.006, 0.05), (0.05, 0.05, 0.004, 0.035), (-0.45, 0.06, 0.012, 0.075)])

# At 16 and 32 px the circles and the dry streaks turn to mush: the favicon keeps a heavier,
# solid ensō and a larger dot.
FAVICON = dict(CREST, w=CREST["w"] * 1.45, r=86, rough=0.3, bristles=1, split=0.8, tail_spread=0,
               dry=0.25, n=40, long=[0], slits=[], dot_r=13)

FAVICON_STYLE = f"""<style>
.ink {{ fill: {INK_LIGHT}; }} .dot {{ fill: {DOT_LIGHT}; }}
@media (prefers-color-scheme: dark) {{ .ink {{ fill: {INK_DARK}; }} .dot {{ fill: {DOT_DARK}; }} }}
</style>"""

if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python3 design/generate.py <output directory>")
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    def write(name, text):
        with open(os.path.join(out, name), "w") as fh:
            fh.write(text)
    write("taihei-framework-crest.svg", svg(CREST, f'fill="{INK_LIGHT}"', f'fill="{DOT_LIGHT}"'))
    write("taihei-framework-crest-on-dark.svg", svg(CREST, f'fill="{INK_DARK}"', f'fill="{DOT_DARK}"'))
    write("favicon.svg", svg(FAVICON, 'class="ink"', 'class="dot"', 32, circles=False, style=FAVICON_STYLE))
