# Copyright Innovenso BV. All rights reserved: part of the Taihei brand, not licensed; see NOTICE.
"""Draws the Taihei Framework crest: three interlocking circles and a teal dot inside an open,
brushed ensō.

The ensō is computed, not traced: a centreline that drifts slightly outwards, a width profile
(a pooled, rounded landing that flows into the full width, then a steady release as the ink
runs out) and a dry tail of bristle bands that open up and run out one by one. Seeded noise
keeps the edges alive and the output reproducible.

    python3 design/generate.py assets/brand

writes taihei-framework-crest.svg, -on-dark.svg and -mono.svg, favicon.svg, favicon-16.svg,
apple-touch-icon.svg and avatar.svg into the given directory. design/render-icons.sh makes the
raster icons from them.
"""
import math, random, sys, os

INK_LIGHT, DOT_LIGHT = "#251A06", "#08888C"
INK_DARK, DOT_DARK = "#F4E9D7", "#6FBEC1"
CREAM = INK_DARK  # the paper of the square icons, the same colour as the ink on dark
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
    """Returns a list of polygons (lists of points) for one ensō."""
    start = math.radians(p["start"])          # where the brush lands (SVG angle, clockwise)
    sweep = math.radians(p["sweep"])          # how far it travels
    r0, r_drift = p["r"], p["drift"]          # centreline radius and its drift towards the tail
    wmax = p["w"]
    split = p["split"]                        # where the body breaks into bristles
    edge = Noise(p["seed"], [(0.5, 37), (0.3, 83), (0.2, 151)])
    edge2 = Noise(p["seed"] + 1, [(0.5, 41), (0.3, 89), (0.2, 163)])
    belly = Noise(p["seed"] + 2, [(0.02, 2.3), (0.012, 3.7)])

    def centre(t):
        th = start + sweep * t
        r = r0 + r_drift * smooth((t - 0.55) / 0.45) + 1.2 * math.sin(math.pi * t) * p.get("bulge", 0)
        return th, r

    def width(t):
        # the loaded brush carries its full width out of the landing, then thins steadily as
        # the ink runs out; the faint belly noise never turns that into a waist
        fall = 1 - p["release"] * max(t, 0) ** p["release_curve"]
        return wmax * fall * (1 + belly(t * 6))

    def pool(t):
        # where the loaded brush lands the ink pools: a bulb wider than the stroke after it,
        # swelling a little more to one side and flowing into the stroke without a waist
        return p["pool"] * math.exp(-(((t - p["pool_at"]) / p["pool_len"]) ** 2))

    def half(t, side):
        """The distance from the centreline to one edge of the body."""
        w = width(t)
        bulb = pool(t)
        lean = 1 + side * p["pool_lean"]
        # Most of the edge noise moves both edges together, so the stroke wanders without
        # pinching; a smaller part is each edge's own. Neither is on the smooth pool of ink at
        # the start, nor on the bristles at the end.
        own = edge(t) if side > 0 else edge2(t)
        common = side * edge(t + 0.5)
        calm = smooth((t - 0.03) / 0.12) * (1 - smooth((t - (split - 0.12)) / 0.1))
        return w / 2 * (1 + bulb * lean) + (0.35 * own + 0.5 * common) * p["rough"] * calm

    def pt(t, side):
        th, r = centre(t)
        rr = r + side * half(t, side)
        return (C + rr * math.cos(th), C + rr * math.sin(th))

    polys = []
    n = p["n"]
    # dense samples over the bulb, so its curve stays round
    ts = [0.1 * i / 30 for i in range(30)] + [split * i / n for i in range(n + 1) if split * i / n >= 0.1]
    outer = [pt(t, 1) for t in ts]
    inner = [pt(t, -1) for t in reversed(ts)]
    # the back of the bulb: a rounded end from the inner edge to the outer one, its radius
    # wandering a little so it reads as ink rather than a compass
    th0, r00 = centre(0)
    h_out, h_in = half(0, 1), half(0, -1)
    wobble = Noise(p["seed"] + 3, [(0.04, 2), (0.025, 5), (0.012, 9)])
    head = []
    for k in range(23, 0, -1):
        a = math.pi * k / 24                  # 0 is the outer edge, pi the inner one
        rc = h_out + (h_in - h_out) * (1 - math.cos(a)) / 2
        rc *= 1 + wobble(a) * math.sin(a)
        rr = r00 - math.cos(math.pi - a) * rc  # runs from the inner edge round to the outer
        back = math.sin(a) * rc * p["pool_round"]
        head.append((C + rr * math.cos(th0 - back / r00), C + rr * math.sin(th0 - back / r00)))
    polys.append(outer + inner + head)

    # the dry tail: bristle bands that drift apart and run out one by one
    rnd = random.Random(p["seed"] + 7)
    nb = p["bristles"]
    cuts = [-1 + 2 * (k + rnd.uniform(-0.25, 0.25)) / nb for k in range(1, nb)]
    bounds = [-1] + cuts + [1]
    for i in range(nb):
        a0, b0 = bounds[i], bounds[i + 1]
        mid, band_half = (a0 + b0) / 2, (b0 - a0) / 2
        end = p["tail_end"] if i in p.get("long", []) else p["tail_end"] - p["tail_spread"] * rnd.uniform(0.2, 1)
        thin = [1.15, 0.8, 1.15, 1.15, 0.72, 1.15, 0.9, 1.15][(i + p["seed"]) % 8]
        t_from = split - 0.03
        m = max(8, int((end - t_from) * 90))
        ts_b = [t_from + (end - t_from) * j / m for j in range(m + 1)]
        span = p["tail_end"] - split

        def band(t, side, mid=mid, band_half=band_half, end=end, thin=thin):
            g = smooth((t - split) / span)
            h = band_half * (1.1 - (1.1 - thin) * g)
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


# A square icon shows the crest at three quarters of its side, on cream: the 200-unit crest sits
# in a 266.67-unit view box with a cream square behind it.
SQUARE_VIEW = "-33.33 -33.33 266.67 266.67"


def svg(p, ink, dot, size=200, circles=True, style="", view="0 0 200 200", background=None):
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{view}" width="{size}" height="{size}" role="img" aria-labelledby="title">',
        '<title id="title">Taihei Framework</title>',
    ]
    if style:
        parts.append(style)
    if background:
        x, y, w, h = view.split()
        parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{background}"/>')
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


# The gap sits at the upper right; the loaded brush lands there in a pool of ink, travels
# clockwise and runs dry along the top.
CREST = dict(r=86.5, drift=1.5, rough=0.6, n=70, split=0.68, release=0.45, release_curve=1.3,
             bristles=6, tail_end=1.0, tail_spread=0.2, dry=0.14, inner_w=8,
             w=17, seed=11, long=[2, 4], start=-26, sweep=326,
             pool=0.5, pool_at=0.004, pool_len=0.035, pool_lean=-0.3, pool_round=1.25)

# At 16 and 32 px the circles and the dry streaks turn to mush: the favicon keeps a heavier,
# solid ensō and a larger dot.
FAVICON = dict(CREST, w=CREST["w"] * 1.45, r=86, rough=0.3, bristles=1, split=0.8, tail_spread=0,
               dry=0.25, n=40, long=[0], dot_r=13)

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
    light, dot_light = f'fill="{INK_LIGHT}"', f'fill="{DOT_LIGHT}"'
    write("taihei-framework-crest.svg", svg(CREST, light, dot_light))
    write("taihei-framework-crest-on-dark.svg", svg(CREST, f'fill="{INK_DARK}"', f'fill="{DOT_DARK}"'))
    write("taihei-framework-crest-mono.svg", svg(CREST, light, light))
    write("favicon.svg", svg(FAVICON, 'class="ink"', 'class="dot"', 32, circles=False, style=FAVICON_STYLE))
    # where a favicon cannot follow the colour scheme: the light colours, fixed
    write("favicon-16.svg", svg(FAVICON, light, dot_light, 16, circles=False))
    write("apple-touch-icon.svg", svg(CREST, light, dot_light, 180, view=SQUARE_VIEW, background=CREAM))
    write("avatar.svg", svg(CREST, light, dot_light, 512, view=SQUARE_VIEW, background=CREAM))
