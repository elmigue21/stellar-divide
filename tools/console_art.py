"""Paints the bottom console of the HUD, one per race. Run from the repo root: python tools/console_art.py
Sizes here are in game pixels (1280 x 248), painted at twice that. Hud.gd uses the same openings."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import distance_transform_edt, gaussian_filter

W, H, Z = 1280, 248, 2
MAP, PORTRAIT, INFO, CARD = (22, 28, 222, 228), (258, 92, 388, 232), (400, 92, 904, 232), (934, 29, 1266, 227)
LOW = 72  # Where the middle starts.
rng = np.random.default_rng(5)
y, x = (np.mgrid[0:H * Z, 0:W * Z] + .5) / Z


def lerp(a, b, t):
    return a + (b - a) * t


def smooth(lo, hi, v):
    t = np.clip((v - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def noise(power, seed, stretch=(1, 1)):
    h, w = H * Z, W * Z
    r = np.random.default_rng(seed)
    f = np.sqrt((np.fft.fftfreq(h)[:, None] * h * stretch[0] * w / h) ** 2 + (np.fft.rfftfreq(w)[None] * w * stretch[1]) ** 2)
    n = np.fft.irfft2(np.fft.rfft2(r.standard_normal((h, w))) / np.maximum(f, 6) ** power, (h, w))
    return .5 + .5 * np.tanh((n - n.mean()) / n.std() * .7)


def mask(draw):
    s = Z * 2
    im = Image.new('L', (W * s, H * s), 0)
    draw(ImageDraw.Draw(im), s)
    return np.asarray(im.resize((W * Z, H * Z), Image.LANCZOS), float) / 255


def curve(pts, n=14):
    out = []
    for i in range(len(pts)):
        a, b, c, d = (np.array(pts[(i + k) % len(pts)], float) for k in (-1, 0, 1, 2))
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3)))
    return out


def light_on(height, strength):
    """How lit each point of a height field is by a lamp at the top left, about 0.5 when flat."""
    gy, gx = np.gradient(height * strength * Z)
    n = 1 / np.sqrt(gx ** 2 + gy ** 2 + 1)
    return np.clip(.5 * n + .42 * gx * n + .62 * gy * n, 0, 1.3)


def ramp(colors, t):
    colors = np.array(colors, float)
    t = np.clip(t, 0, 1) * (len(colors) - 1)
    i = np.minimum(t.astype(int), len(colors) - 2)
    return lerp(colors[i], colors[i + 1], (t - i)[..., None])


def outline(race):
    """The console's silhouette: raised at the map and at the commands."""
    if race == 'human':
        top = [(0, 12), (12, 4), (222, 4), (240, 20), (246, 52), (268, 72), (886, 72), (908, 52), (914, 20), (932, 4), (1268, 4), (1280, 12)]
    elif race == 'dwarf':
        top = [(0, 5), (60, 5), (66, 12), (180, 12), (186, 5), (238, 5), (246, 13), (246, 72), (908, 72), (908, 13), (916, 5), (980, 5), (986, 12), (1210, 12), (1216, 5), (1280, 5)]
    elif race == 'elf':
        f = lambda t: 5 + 3 * math.sin(t / 21.) + 1.5 * math.sin(t / 7.3)
        top = [(t, f(t)) for t in range(0, 216, 4)]
        top += [(216 + 64 * u, 5 + 67 * (u * u * (3 - 2 * u))) for u in np.linspace(0, 1, 20)]
        top += [(t, 72 + 2 * math.sin((t - 280) / 24.)) for t in range(284, 872, 4)]
        top += [(872 + 64 * u, 72 - 67 * (u * u * (3 - 2 * u))) for u in np.linspace(0, 1, 20)]
        top += [(t, f(t)) for t in range(940, 1281, 4)]
    else:
        top = [(0, 10), (34, 13), (70, 8), (120, 14), (170, 9), (214, 13), (236, 8), (250, 34), (247, 58), (264, 74), (340, 71), (420, 75), (520, 71), (640, 75), (760, 71), (840, 74), (890, 74), (907, 58), (904, 34), (918, 8), (960, 13), (1040, 9), (1110, 14), (1190, 8), (1240, 13), (1280, 10)]
    return top + [(1280, 260), (0, 260)]


# trim ramp, glow, and the metal or wood it is made of
RACES = {
    'human': dict(trim=[(58, 40, 22), (176, 132, 66), (255, 232, 172)], body=[(18, 26, 44), (52, 72, 108), (112, 138, 178)], glow=(96, 220, 255)),
    'elf': dict(trim=[(34, 40, 16), (112, 132, 52), (214, 224, 134)], body=[(28, 18, 12), (84, 56, 34), (150, 110, 68)], glow=(140, 255, 150)),
    'dwarf': dict(trim=[(46, 28, 16), (168, 98, 46), (255, 204, 132)], body=[(26, 26, 32), (78, 78, 88), (142, 140, 148)], glow=(255, 158, 60)),
    'orc': dict(trim=[(58, 46, 34), (168, 148, 112), (242, 228, 194)], body=[(18, 14, 14), (62, 46, 42), (118, 88, 74)], glow=(255, 74, 40)),
}


def build(race):
    look = RACES[race]
    glow = np.array(look['glow'], float)
    shape = mask(lambda d, s: d.polygon([(a * s, b * s) for a, b in outline(race)], fill=255))
    holes = [MAP, PORTRAIT, INFO, CARD]
    r = {'human': 7, 'elf': 14, 'dwarf': 3, 'orc': 5}[race]
    hole = mask(lambda d, s: [d.rounded_rectangle([v * s for v in (a - 3, b - 3, c + 3, e + 3)], r * s, fill=255) for a, b, c, e in holes])
    # Beyond the screen's edges the console goes on, so no trim there.
    pad = 40
    solid = np.pad(shape > .5, pad, mode='edge')
    inside = distance_transform_edt(solid)[pad:-pad, pad:-pad] / Z
    around = distance_transform_edt(hole < .5) / Z

    # The material, as a height field to light.
    fine = noise(.7, 3)
    if race == 'human':
        brushed = noise(.55, 11, (1, 14))
        h = brushed * .35 + noise(1.6, 12) * .8
        seams = np.minimum.reduce([np.abs(x - v) for v in (128, 246, 394, 908, 919, 1100)] + [np.abs(y - 240), np.abs(y - 82) + (x < 252) * 99 + (x > 900) * 99])
        h -= np.exp(-(seams / 1.1) ** 2) * 2.2
    elif race == 'elf':
        bend = noise(1.7, 21)
        rings = np.sin((y + bend * 60 + np.sin(x / 90) * 7) * .55)
        h = rings * .5 + noise(.9, 22, (1, 9)) * 2.4 + fine * .5
    elif race == 'dwarf':
        row = np.floor(y / 31)
        bx = (x + (row % 2) * 38) % 76
        joint = np.minimum(np.minimum(bx, 76 - bx), np.minimum(y % 31, 31 - y % 31))
        h = smooth(0, 3.4, joint) * 2.6 + noise(1.0, 31) * 1.9 + fine * .8
    else:
        h = noise(1.1, 41) * 2.6 + fine * .9
        for _ in range(46):
            cx, cy, a, ln = rng.uniform(0, W), rng.uniform(0, H), rng.normal(.5, .35), rng.uniform(12, 50)
            along, off = (x - cx) * math.cos(a) + (y - cy) * math.sin(a), (y - cy) * math.cos(a) - (x - cx) * math.sin(a)
            h -= np.exp(-(off / .8) ** 2) * smooth(ln, ln * .5, np.abs(along)) * 1.6
    lit = light_on(gaussian_filter(h, .8), .55)
    tone = noise(1.7, 7)
    rgb = ramp(look['body'], lit * .75 + tone * .22 - .08)
    rgb *= (.72 + .45 * smooth(H, 0, y))[..., None]
    if race == 'elf':
        moss = smooth(.56, .8, noise(1.3, 23)) * smooth(60, 0, inside)
        rgb = lerp(rgb, ramp([(20, 34, 16), (70, 104, 42), (130, 160, 70)], lit), (moss * .8)[..., None])
    # Shadow that the raised trim throws onto the body.
    rgb *= (1 - .55 * np.exp(-np.maximum(inside - 7, 0) / 5) - .5 * np.exp(-np.maximum(around - 5, 0) / 4))[..., None].clip(.2)

    def trim(dist, start, width, extra=0.0):
        nonlocal rgb
        t = np.clip((dist - start) / width, 0, 1)
        dome = np.sqrt(np.clip(1 - (2 * t - 1) ** 2, 0, 1)) * width * .55
        l = light_on(gaussian_filter(dome + extra, .7), 1.5)
        cover = smooth(start - .4, start + .4, dist) * smooth(start + width + .4, start + width - .4, dist)
        rgb = lerp(rgb, ramp(look['trim'], l * .95 + .02), cover[..., None])

    wob = {'human': 0, 'elf': (noise(1.5, 24) - .5) * 5, 'dwarf': 0, 'orc': (noise(1.0, 42) - .5) * 3}[race]
    trim(inside + wob * .5, 1.2, 6.2, fine * .5 if race in ('elf', 'orc') else 0)
    trim(around + wob * .4, .4, 5, fine * .4 if race in ('elf', 'orc') else 0)
    # A line of energy inside the outer trim.
    line = np.exp(-((inside + wob * .5 - 10.5) / .8) ** 2) + .4 * np.exp(-((inside + wob * .5 - 10.5) / 3) ** 2)
    if race in ('dwarf', 'orc'):
        line *= smooth(.45, .62, noise(1.2, 9))
    clear = smooth(6, 9, around)
    rgb = lerp(rgb, glow, np.clip(line * clear * .8, 0, 1)[..., None])

    extra_a = np.zeros_like(x)

    def add(m, colors, bulge=2.2, shine=0.0):
        """Lays a rounded, shaded piece on top."""
        nonlocal rgb, extra_a
        soft = gaussian_filter(m, 2.6 * Z / 2) * .6 + gaussian_filter(m, 1.0 * Z) * .4
        shadow = gaussian_filter(np.roll(m, (5, 3), (0, 1)), 4)
        rgb = rgb * (1 - .55 * shadow * (1 - m))[..., None]
        rgb = lerp(rgb, ramp(colors, light_on(soft * 5, bulge * .55) + shine), m[..., None])
        extra_a = np.maximum(extra_a, m)

    def orb(cx, cy, rad):
        nonlocal rgb, extra_a
        d = np.hypot(x - cx, y - cy)
        t = np.clip((rad + 4 - d) / 4, 0, 1)
        l = light_on(np.sqrt(np.clip(1 - (2 * t - 1) ** 2, 0, 1)) * 2.4, 1.5)
        ring = smooth(rad + 4.5, rad + 3.7, d)
        rgb = lerp(rgb, ramp(look['trim'], l), ring[..., None])
        core = smooth(rad + .4, rad - .4, d)
        ball = lerp(glow * .22, glow, np.clip(1.1 - np.hypot(x - cx + rad * .1, y - cy - rad * .3) / rad, 0, 1)[..., None])
        ball += (np.exp(-((x - cx + rad * .35) ** 2 + (y - cy + rad * .42) ** 2) / (rad * rad * .06)))[..., None] * 230
        rgb = lerp(rgb, np.minimum(ball, 255), core[..., None])
        halo = np.exp(-np.maximum(d - rad, 0) / 7) * .4 * (1 - ring)
        rgb += halo[..., None] * glow * (shape > .5)[..., None]
        extra_a = np.maximum(extra_a, ring)

    mirror = lambda pts: [(1160 - a, b) for a, b in pts]  # Swaps the two shoulders, about the middle strip.
    if race == 'human':
        for a, b in [(12, 16), (232, 238), (10, 238), (926, 238), (1271, 17), (1271, 238), (394, 86), (910, 238), (250, 238)]:
            add(mask(lambda d, s: d.ellipse(((a - 2.6) * s, (b - 2.6) * s, (a + 2.6) * s, (b + 2.6) * s), fill=255)), look['trim'], 3)
        vents = mask(lambda d, s: [d.rounded_rectangle((cx * s, 16 * s, (cx + 7) * s, 20 * s), 2 * s, fill=255) for cx in list(range(62, 182, 12)) + list(range(1040, 1160, 12))])
        rgb = lerp(rgb, glow, (vents * .85)[..., None]); rgb += (gaussian_filter(vents, 6) * .5)[..., None] * glow * .6
    elif race == 'elf':
        vine = lambda d, s: [d.line([(a * s, b * s) for a, b in [(t, (76 if 280 < t < 872 else 10) + 5 * math.sin(t / 13. + p)) for t in range(lo, hi, 2)]], fill=255, width=int(3 * s), joint='curve') for p in (0, 2.6) for lo, hi in ((0, 214), (290, 866), (942, 1280))]
        add(mask(vine), [(24, 40, 14), (78, 122, 44), (182, 214, 104)], 3)
        leaves = []
        for k in range(120):
            cx = rng.choice([rng.uniform(4, 212), rng.uniform(288, 866), rng.uniform(944, 1276), rng.uniform(222, 270), rng.uniform(884, 934)])
            u = np.clip((cx - 216) / 64, 0, 1) if cx < 500 else np.clip((936 - cx) / 64, 0, 1)
            leaves.append((cx, 7 + 66 * u * u * (3 - 2 * u) + rng.normal(2, 3), rng.uniform(0, 6.28), rng.uniform(5, 9)))
        for part in range(3):
            def paint(d, s, part=part):
                for cx, cy, a, ln in leaves[part::3]:
                    f = lambda u, v: ((cx + math.cos(a) * u * ln - math.sin(a) * v * ln) * s, (max(cy, 6) + math.sin(a) * u * ln + math.cos(a) * v * ln) * s)
                    d.polygon(curve([f(-.9, 0), f(-.1, -.42), f(1, 0), f(-.1, .42)]), fill=255)
            add(mask(paint), [[(18, 44, 22), (62, 120, 52), (166, 214, 110)], [(34, 48, 14), (112, 138, 42), (224, 226, 128)], [(12, 50, 40), (42, 128, 96), (140, 226, 176)]][part], 3)
        for cx, cy in [(60, 15), (170, 16), (470, 82), (700, 82), (1010, 15), (1190, 16)]:
            d = np.hypot(x - cx, y - cy)
            rgb = lerp(rgb, np.array([235, 255, 225.]), smooth(3.4, 2.4, d)[..., None]) + (np.exp(-d / 7) * .7)[..., None] * glow
    elif race == 'dwarf':
        plates = [(4, 8, 40, 26), (206, 8, 242, 26), (912, 8, 948, 26), (1240, 8, 1276, 26), (560, 74, 744, 89)]
        add(mask(lambda d, s: [d.rounded_rectangle([v * s for v in p], 3 * s, fill=255) for p in plates]), look['trim'], 2.6, -.12)
        add(mask(lambda d, s: [d.ellipse(((a - 2.3) * s, (b - 2.3) * s, (a + 2.3) * s, (b + 2.3) * s), fill=255) for p in plates for a in (p[0] + 6, p[2] - 6) for b in ((p[1] + p[3]) / 2,)]), look['trim'], 3, .15)
        def runes(d, s):
            r2 = np.random.default_rng(3)
            for cx in list(range(76, 176, 15)) + list(range(582, 726, 15)) + list(range(1000, 1204, 15)):
                cy = 81.5 if 500 < cx < 800 else 21
                pts = [(0, -5), (0, 5)] + [[(4, -3), (0, 0)], [(4, -5), (0, -1), (4, 3)], [(-3, -2), (3, 2)], [(4, 0), (0, 3)]][r2.integers(4)]
                d.line([((cx + a) * s, (cy + b) * s) for a, b in pts[:2]], fill=255, width=int(1.5 * s))
                d.line([((cx + a) * s, (cy + b) * s) for a, b in pts[2:]], fill=255, width=int(1.5 * s))
        m = mask(runes)
        rgb += (gaussian_filter(m, 5) * 1.0)[..., None] * glow
        rgb = lerp(rgb, np.array([255, 226, 160.]), m[..., None])
    else:
        def spikes(d, s):
            for cx, base, tall, lean in [(8, 14, 13, 3), (92, 14, 12, -3), (150, 14, 13, 4), (300, 78, 26, -8), (380, 78, 20, 6), (470, 78, 27, -5), (560, 78, 19, 6), (640, 78, 30, 0), (720, 78, 19, -6), (810, 78, 27, 5), (870, 78, 20, -4), (985, 14, 12, 4), (1075, 14, 13, -3), (1150, 14, 12, 3), (1272, 14, 13, -3)]:
                d.polygon(curve([((cx - 7) * s, (base + 3) * s), ((cx - 3 + lean * .4) * s, (base - tall * .5) * s), ((cx + lean) * s, (base - tall) * s), ((cx + 4 + lean * .4) * s, (base - tall * .45) * s), ((cx + 7) * s, (base + 3) * s)]), fill=255)
        add(mask(spikes), look['trim'], 3)
        add(mask(lambda d, s: [d.rounded_rectangle([v * s for v in p], 4 * s, fill=255) for p in [(284, 73, 316, 86), (454, 73, 486, 86), (624, 73, 656, 86), (794, 73, 826, 86)]]), [(12, 10, 12), (58, 52, 54), (150, 140, 138)], 2.6)
    # The race's crest and an orb where the shoulders meet the middle.
    orb(1280 - 368 + 2, 44, 15)
    orb(248, 44, 23)

    # The openings, dark, with a soft inner shadow. The command card has a socket for every button.
    depth = distance_transform_edt(hole > .5) / Z
    well = lerp(np.array([3, 5, 10.]), np.array([14, 19, 32.]), (smooth(0, 22, depth) * (.8 + .4 * noise(1.6, 8)))[..., None])
    sockets = mask(lambda d, s: [d.rounded_rectangle([v * s for v in (936 + i * 66, 31 + j * 66, 998 + i * 66, 93 + j * 66)], 6 * s, fill=255) for i in range(5) for j in range(3)])
    sd = distance_transform_edt(sockets > .5) / Z
    well = lerp(well, ramp([(v[0] * .5, v[1] * .5, v[2] * .5) for v in look['body']], light_on(smooth(0, 3, sd) * -2, 1) * .9), (sockets * smooth(4, 2, sd))[..., None])
    well = lerp(well, np.array([4, 6, 12.]), (sockets * smooth(2, 4, sd))[..., None])
    rgb = lerp(rgb, well, hole[..., None])

    alpha = np.maximum(shape, extra_a)
    out = Image.fromarray(np.dstack([np.clip(rgb, 0, 255), np.clip(alpha, 0, 1) * 255]).astype(np.uint8))
    crest = Image.open('assets/ui/crest_%s.png' % race).convert('RGBA').resize((76, 76), Image.LANCZOS)
    base = Image.new('RGBA', crest.size, (6, 9, 18, 0))
    disc = Image.new('L', (152, 152), 0); ImageDraw.Draw(disc).ellipse((8, 8, 144, 144), fill=235)
    base.putalpha(disc.resize((76, 76), Image.LANCZOS))
    base.alpha_composite(crest)
    out.alpha_composite(base, (248 * Z - 38, 44 * Z - 38))
    out.save('assets/ui/console_%s.png' % race)


if __name__ == '__main__':
    import sys
    for race in sys.argv[1:] or RACES:
        build(race)
