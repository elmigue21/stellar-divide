"""Paints the interface art and ground textures. Run from the repo root: python tools/ui_art.py
Style: high fantasy with sci-fi accents. Midnight panels, aged gold trim, cyan energy."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

rng = np.random.default_rng(7)
GOLD_LIGHT, GOLD, GOLD_DARK = np.array([255, 233, 176.]), np.array([201, 160, 88.]), np.array([92, 62, 30.])
CYAN = np.array([96, 220, 255.])
NIGHT, SLATE = np.array([10, 15, 30.]), np.array([30, 41, 68.])


def lerp(a, b, t):
    return a + (b - a) * t


def smooth(lo, hi, x):
    t = np.clip((x - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def noise(h, w, power, seed, low=1.0):
    """Tileable cloudy noise from 0 to 1. A higher power is smoother."""
    r = np.random.default_rng(seed)
    fy, fx = np.fft.fftfreq(h) * h, np.fft.rfftfreq(w) * w
    f = np.sqrt(fy[:, None] ** 2 + fx[None] ** 2)
    f[0, 0] = 1
    spec = np.fft.rfft2(r.standard_normal((h, w))) / np.maximum(f, low) ** power
    spec[0, 0] = 0
    n = np.fft.irfft2(spec, (h, w))
    n = (n - n.mean()) / n.std()
    return 0.5 + 0.5 * np.tanh(n * 0.7)


def save(path, rgb, alpha=None):
    a = np.clip(rgb, 0, 255).astype(np.uint8)
    if alpha is not None:
        a = np.dstack([a, np.clip(alpha * 255, 0, 255).astype(np.uint8)])
    Image.fromarray(a).save(path)


def cut_box(size, inset, cut, ss):
    """Distance inside a square with cut corners, in final pixels: positive inside."""
    n = size * ss
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / ss
    dx, dy = size / 2 - inset - np.abs(x - size / 2), size / 2 - inset - np.abs(y - size / 2)
    return np.minimum(np.minimum(dx, dy), (dx + dy - cut) / math.sqrt(2)), x, y


def metal(d, x, y, start, width):
    """A rounded gold band whose outer edge is `start` inside the shape. Returns colour and cover."""
    t = np.clip((d - start) / width, 0, 1)
    gy, gx = np.gradient(d)
    norm = np.maximum(np.hypot(gx, gy), 1e-6)
    slope = np.cos(t * math.pi)
    light = np.clip(0.5 - 0.5 * slope * (-gx - gy) / norm / 1.2 * -1, 0, 1)
    c = np.where((light > .5)[..., None], lerp(GOLD, GOLD_LIGHT, (light * 2 - 1)[..., None]), lerp(GOLD_DARK, GOLD, (light * 2)[..., None]))
    return c, smooth(start - .4, start + .4, d) * (1 - smooth(start + width - .4, start + width + .4, d))


def shrink(rgb, a, size, ss):
    pre = (rgb * a[..., None]).reshape(size, ss, size, ss, 3).mean((1, 3))
    al = a.reshape(size, ss, size, ss).mean((1, 3))
    return pre / np.maximum(al, 1e-4)[..., None], al


def frame(path, size, cut, trim, fill_top, fill_bottom, opacity, line, gems=False, dull=0.0, glow=0.0):
    ss = 4
    d, x, y = cut_box(size, 2, cut, ss)
    fill = lerp(np.array(fill_top, float), np.array(fill_bottom, float), (y / size)[..., None])
    fill = fill + (noise(size * ss, size * ss, 1.0, 3)[..., None] - .5) * 7
    edge = np.exp(-np.maximum(d - trim, 0) / (size * .09))
    fill = lerp(fill, CYAN, (edge * glow)[..., None]) * (1 - .35 * (np.exp(-np.maximum(d - trim, 0) / 3))[..., None] * (1 - glow))
    a = smooth(-.5, .5, d) * opacity
    rgb = fill
    ring = np.exp(-((d - trim - 3.2) / .7) ** 2) * line
    rgb = lerp(rgb, CYAN, np.clip(ring + .35 * np.exp(-((d - trim - 3.2) / 2.4) ** 2) * line, 0, 1)[..., None])
    band, cover = metal(d, x, y, .8, trim)
    if dull:
        band = lerp(band, np.full(3, 70.), dull)
    rgb, a = lerp(rgb, band, cover[..., None]), np.maximum(a, cover)
    a = np.maximum(a, smooth(-.6, .2, d) * (d < 1.2))
    if gems:
        for cx, cy in [(cut / 2 + 6, cut / 2 + 6), (size - cut / 2 - 6, cut / 2 + 6), (cut / 2 + 6, size - cut / 2 - 6), (size - cut / 2 - 6, size - cut / 2 - 6)]:
            g = 7.5 - (np.abs(x - cx) + np.abs(y - cy)) * .9
            band, cover = metal(g, x, y, 0, 2.6)
            rgb, a = lerp(rgb, band, cover[..., None]), np.maximum(a, cover)
            core = smooth(2.4, 3.2, g)
            shine = np.exp(-((x - cx + 1) ** 2 + (y - cy + 1.2) ** 2) / 5)
            rgb = lerp(rgb, lerp(np.array([20, 110, 170.]), np.array([225, 252, 255.]), shine[..., None]), core[..., None])
            a = np.maximum(a, core)
    save(path, *shrink(rgb, a, size, ss))


def panels():
    frame('assets/ui/panel.png', 128, 22, 4, (24, 32, 56), (9, 13, 27), .95, .55, gems=True)
    frame('assets/ui/inset.png', 64, 8, 1.6, (6, 9, 19), (12, 17, 33), .92, .0, dull=.45)
    frame('assets/ui/button.png', 64, 11, 2.2, (47, 62, 98), (20, 28, 52), 1, .18)
    frame('assets/ui/button_hover.png', 64, 11, 2.4, (62, 92, 138), (26, 46, 80), 1, .9, glow=.35)
    frame('assets/ui/button_pressed.png', 64, 11, 2.2, (14, 26, 48), (30, 62, 98), 1, 1, glow=.5)
    frame('assets/ui/button_disabled.png', 64, 11, 1.8, (27, 31, 42), (16, 19, 28), .92, 0, dull=.72)


# --- Emblems and icons: white shapes, then given gold relief ---

S = 512


def canvas():
    im = Image.new('L', (S, S), 0)
    return im, ImageDraw.Draw(im)


def curve(*pts, n=40):
    """A smooth closed outline through points (0 to 1)."""
    p = np.array(pts, float) * S
    out = []
    for i in range(len(p)):
        a, b, c, d = p[i - 1], p[i], p[(i + 1) % len(p)], p[(i + 2) % len(p)]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3)))
    return out


def poly(*pts):
    return [(x * S, y * S) for x, y in pts]


def line(dr, pts, w, fill=255):
    q = poly(*pts)
    dr.line(q, fill=fill, width=int(w * S), joint='curve')
    for x, y in q:
        r = w * S / 2
        dr.ellipse((x - r, y - r, x + r, y + r), fill=fill)


def dot(dr, x, y, r, fill=255):
    dr.ellipse(((x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S), fill=fill)


def relief(im, path, size, core=None):
    """Turns a mask into a rounded gold piece, with an optional glowing cyan part."""
    m = np.asarray(im, float) / 255
    h = np.asarray(im.filter(ImageFilter.GaussianBlur(9)), float) / 255 * .7 + np.asarray(im.filter(ImageFilter.GaussianBlur(3)), float) / 255 * .3
    gy, gx = np.gradient(h * 26)
    n = 1 / np.sqrt(gx ** 2 + gy ** 2 + 1)
    light = np.clip((.55 * -gx * n * -1 + .75 * gy * n + .62 * n), 0, 1)
    yy = np.linspace(1.1, .78, S)[:, None]
    light = np.clip(light * yy, 0, 1)[..., None]
    rgb = np.where(light > .5, lerp(GOLD, GOLD_LIGHT, light * 2 - 1), lerp(GOLD_DARK * .8, GOLD, light * 2))
    shade = np.asarray(im.filter(ImageFilter.GaussianBlur(12)), float) / 255
    a = np.maximum(m, shade * .75)
    rgb = lerp(np.array([4, 7, 16.]), rgb, m[..., None])
    if core is not None:
        c = np.asarray(core, float) / 255
        halo = np.asarray(core.filter(ImageFilter.GaussianBlur(16)), float) / 255
        rgb = lerp(rgb, CYAN, np.clip(halo * .9, 0, 1)[..., None])
        rgb = lerp(rgb, np.array([225, 251, 255.]), c[..., None])
        a = np.maximum(a, np.maximum(c, halo * .8))
    pre = Image.fromarray(np.dstack([np.clip(rgb * a[..., None], 0, 255), a * 255]).astype(np.uint8)).resize((size, size), Image.LANCZOS)
    q = np.asarray(pre, float)
    al = q[..., 3:] / 255
    save(path, q[..., :3] / np.maximum(al, .004), al[..., 0])


def cursors():
    def cursor(name, draw, tint=None):
        im, d = canvas(); co, c = canvas()
        draw(d, c)
        path = 'assets/ui/cursor_%s.png' % name
        relief(im, path, 44, co)
        if tint:
            a = np.asarray(Image.open(path), float)
            lum = a[..., :3].mean(2, keepdims=True) / 255
            a[..., :3] = np.clip(np.array(tint) * lum * 1.7, 0, 255)
            Image.fromarray(a.astype(np.uint8)).save(path)
    arrow = lambda d, c: (d.polygon(poly((.04, .03), (.8, .5), (.49, .56), (.66, .9), (.5, .97), (.35, .64), (.12, .86)), fill=255), c.polygon(poly((.17, .2), (.52, .45), (.34, .48), (.2, .6)), fill=255))
    cursor('arrow', arrow)
    def aim(d, c):
        d.ellipse((.18 * S, .18 * S, .82 * S, .82 * S), outline=255, width=40)
        for a, b in [((.5, .02), (.5, .32)), ((.5, .68), (.5, .98)), ((.02, .5), (.32, .5)), ((.68, .5), (.98, .5))]:
            line(d, [a, b], .075)
        dot(d, .5, .5, .06)
    cursor('attack', aim, (255, 84, 64))
    cursor('target', aim, (110, 235, 140))
    def pick(d, c):
        line(d, [(.2, .92), (.66, .3)], .09)
        d.polygon(curve((.3, .16), (.6, .12), (.86, .32), (.92, .66), (.76, .44), (.54, .28)), fill=255)
        dot(c, .67, .29, .05)
    cursor('gather', pick)


def crests():
    # Humans: a winged shield around a star reactor.
    im, d = canvas(); co, c = canvas()
    d.polygon(curve((.5, .1), (.74, .17), (.75, .5), (.5, .9), (.25, .5), (.26, .17)), fill=255)
    d.polygon(curve((.5, .2), (.66, .24), (.66, .49), (.5, .76), (.34, .49), (.34, .24)), fill=70)
    for s in (-1, 1):
        for k in range(3):
            y = .22 + k * .13
            d.polygon([(S * (.5 + s * a), S * b) for a, b in [(.28, y), (.47 - k * .05, y - .1), (.41 - k * .05, y + .07), (.27, y + .1)]], fill=255)
    star = [(.5 + math.cos(i * math.pi / 4 - math.pi / 2) * (.15 if i % 2 == 0 else .045), .44 + math.sin(i * math.pi / 4 - math.pi / 2) * (.2 if i % 2 == 0 else .05)) for i in range(8)]
    c.polygon(poly(*star), fill=255)
    relief(im, 'assets/ui/crest_human.png', 160, co)
    # Elves: a tree within a ring of leaves.
    im, d = canvas(); co, c = canvas()
    d.ellipse((.1 * S, .1 * S, .9 * S, .9 * S), outline=255, width=20)
    for i in range(16):
        a = i * math.tau / 16
        x, y = .5 + math.cos(a) * .4, .5 + math.sin(a) * .4
        t = a + 1.0
        d.polygon(curve((x, y), (x + math.cos(t + .4) * .06, y + math.sin(t + .4) * .06), (x + math.cos(t) * .13, y + math.sin(t) * .13), (x + math.cos(t - .4) * .06, y + math.sin(t - .4) * .06), n=12), fill=255)
    d.polygon(curve((.46, .4), (.54, .4), (.55, .62), (.68, .77), (.52, .72), (.5, .8), (.48, .72), (.32, .77), (.45, .62)), fill=255)
    for s in (-1, 1):
        line(d, [(.5, .55), (.5 + s * .1, .43), (.5 + s * .2, .4)], .03)
        line(d, [(.5, .46), (.5 + s * .08, .33), (.5 + s * .15, .26)], .026)
        for x, y, r in [(.21, .39, .05), (.16, .25, .055), (.09, .33, .04)]:
            dot(c, .5 + s * x, y, r)
    dot(c, .5, .27, .065)
    relief(im, 'assets/ui/crest_elf.png', 160, co)
    # Dwarves: a hammer over an anvil-shaped hexagon.
    im, d = canvas(); co, c = canvas()
    hexa = lambda r: poly(*[(.5 + math.cos(math.pi / 6 + i * math.pi / 3) * r, .5 + math.sin(math.pi / 6 + i * math.pi / 3) * r) for i in range(6)])
    d.polygon(hexa(.44), fill=255); d.polygon(hexa(.36), fill=60)
    d.rounded_rectangle((.24 * S, .23 * S, .76 * S, .45 * S), 26, fill=255)
    d.polygon(poly((.45, .43), (.55, .43), (.57, .82), (.43, .82)), fill=255)
    for x in (.3, .7):
        c.rounded_rectangle(((x - .022) * S, .275 * S, (x + .022) * S, .405 * S), 6, fill=255)
    c.polygon(poly((.5, .27), (.555, .34), (.5, .41), (.445, .34)), fill=255)
    for y in (.55, .64, .73):
        c.rectangle((.47 * S, y * S, .53 * S, (y + .025) * S), fill=255)
    relief(im, 'assets/ui/crest_dwarf.png', 160, co)
    # Orcs: a horned, tusked war mask.
    im, d = canvas(); co, c = canvas()
    d.polygon(curve((.5, .2), (.7, .27), (.74, .5), (.65, .68), (.5, .74), (.35, .68), (.26, .5), (.3, .27)), fill=255)
    for s in (-1, 1):
        f = lambda *p: [(.5 + s * x, y) for x, y in p]
        d.polygon(curve(*f((.17, .27), (.33, .24), (.43, .06), (.44, .3), (.25, .43))), fill=255)
        d.polygon(curve(*f((.07, .66), (.17, .62), (.24, .4 + .1), (.2, .8), (.11, .86))), fill=255)
        d.polygon(curve(*f((.045, .47), (.12, .39), (.2, .36), (.18, .48), (.09, .51))), fill=0)
        c.polygon(curve(*f((.07, .465), (.12, .415), (.18, .39), (.16, .465), (.1, .485))), fill=255)
    for i in range(5):
        x = .38 + i * .06
        d.rectangle((x * S - 3, .63 * S, x * S + 3, .73 * S), fill=0)
    relief(im, 'assets/ui/crest_orc.png', 160, co)


def icons(only=None):
    def icon(name, draw):
        if only and name not in only:
            return
        im, d = canvas(); co, c = canvas()
        draw(d, c)
        relief(im, 'assets/ui/icon_%s.png' % name, 72, co)

    def sword(d, c, x=.5, tilt=0.0):
        r = lambda px, py: (.5 + (px - .5) * math.cos(tilt) - (py - .5) * math.sin(tilt), .5 + (px - .5) * math.sin(tilt) + (py - .5) * math.cos(tilt))
        d.polygon(poly(*[r(*p) for p in [(.5, .04), (.57, .14), (.56, .64), (.44, .64), (.43, .14)]]), fill=255)
        line(d, [r(.32, .66), r(.68, .66)], .06); line(d, [r(.5, .68), r(.5, .88)], .055)
        q = r(.5, .92); dot(d, q[0], q[1], .05)
        line(c, [r(.5, .16), r(.5, .56)], .022)

    def tower(d, c):
        d.polygon(poly((.3, .9), (.36, .5), (.64, .5), (.7, .9)), fill=255)
        d.rounded_rectangle((.26 * S, .34 * S, .7 * S, .53 * S), 20, fill=255)

    icon('melee', lambda d, c: (sword(d, c, tilt=.7), sword(d, c, tilt=-.7)))
    icon('attack', lambda d, c: sword(d, c, tilt=.78))

    def ranged(d, c):
        d.polygon(poly((.08, .46), (.6, .4), (.6, .34), (.76, .34), (.76, .39), (.95, .39), (.95, .47), (.76, .49), (.7, .57), (.5, .57), (.44, .76), (.32, .76), (.36, .58), (.22, .6), (.12, .72), (.06, .7)), fill=255)
        line(c, [(.62, .45), (.88, .43)], .03); dot(c, .4, .5, .03)
    icon('ranged', ranged)

    def heavy(d, c):
        d.polygon(curve((.5, .08), (.82, .18), (.8, .55), (.5, .93), (.2, .55), (.18, .18)), fill=255)
        c.polygon(poly((.5, .24), (.62, .46), (.5, .72), (.38, .46)), fill=255)
    icon('heavy', heavy)

    def mech(d, c):
        d.rounded_rectangle((.3 * S, .16 * S, .7 * S, .54 * S), 40, fill=255)
        for s in (-1, 1):
            line(d, [(.5 + s * .13, .54), (.5 + s * .2, .72), (.5 + s * .15, .9)], .085)
            line(d, [(.5 + s * .28, .24), (.5 + s * .32, .56)], .1)
        c.rounded_rectangle((.38 * S, .27 * S, .62 * S, .35 * S), 14, fill=255)
    icon('mech', mech)

    def hull(d, c, high=.58):
        d.rounded_rectangle((.1 * S, high * S, .84 * S, .76 * S), 22, fill=255)
        for x in (.26, .68):
            dot(d, x, .78, .17); dot(d, x, .78, .105, 0); dot(c, x, .78, .06)

    def works(d, c):
        hull(d, c, .5)
        d.polygon(poly((.22, .5), (.32, .26), (.62, .26), (.7, .5)), fill=255)
        c.rounded_rectangle((.36 * S, .33 * S, .58 * S, .41 * S), 10, fill=255)
    icon('vehicle', works)

    def wall(d, c):
        for x in (.06, .36, .66):
            d.rectangle((x * S, .24 * S, (x + .17) * S, .5 * S), fill=255)
        d.rectangle((.06 * S, .4 * S, .94 * S, .82 * S), fill=255)
        for y, xs in ((.54, (.34, .66)), (.68, (.2, .5, .8))):
            line(d, [(.06, y), (.94, y)], .018, 0)
            for x in xs:
                line(d, [(x, y), (x, y + .14)], .018, 0)
        c.rectangle((.44 * S, .3 * S, .56 * S, .34 * S), fill=255)
    icon('wall', wall)

    def sweeper(d, c):
        hull(d, c)
        for end in ((.78, .12), (.92, .28), (.96, .46)):
            line(d, [(.36, .52), end], .085); dot(c, *end, .045)
        dot(d, .36, .5, .13)
    icon('vehicle_1', sweeper)

    def howitzer(d, c):
        hull(d, c)
        line(d, [(.3, .5), (.88, .16)], .17); dot(d, .32, .48, .16)
        line(c, [(.46, .41), (.74, .245)], .035)
    icon('vehicle_2', howitzer)

    def skyward(d, c):
        hull(d, c)
        for x in (.34, .52):
            line(d, [(x - .06, .56), (x + .1, .14)], .09)
        c.polygon(poly((.84, .06), (.96, .3), (.84, .24), (.72, .3)), fill=255)
    icon('vehicle_3', skyward)

    def gear(d, c):
        for i in range(8):
            a = i * math.tau / 8
            line(d, [(.5, .5), (.5 + math.cos(a) * .37, .5 + math.sin(a) * .37)], .13)
        dot(d, .5, .5, .3); dot(d, .5, .5, .15, 0); dot(c, .5, .5, .1)
    icon('upgrade', gear)

    def hall(d, c):
        d.polygon(poly((.12, .9), (.12, .52), (.24, .4), (.36, .52), (.36, .36), (.5, .08), (.64, .36), (.64, .52), (.76, .4), (.88, .52), (.88, .9)), fill=255)
        c.polygon(curve((.5, .6), (.57, .7), (.57, .9), (.43, .9), (.43, .7)), fill=255); dot(c, .5, .38, .035)
    icon('town_hall', hall)

    def crystal(d, c):
        c.polygon(poly((.5, .06), (.66, .28), (.6, .86), (.4, .86), (.34, .28)), fill=255)
        d.polygon(poly((.26, .36), (.36, .5), (.38, .88), (.2, .84), (.15, .52)), fill=255)
        d.polygon(poly((.74, .42), (.86, .58), (.8, .86), (.62, .88), (.65, .54)), fill=255)
        line(d, [(.12, .9), (.88, .9)], .06)
    icon('resource', crystal)

    def ore(d, c):
        c.polygon(poly((.5, .05), (.74, .32), (.62, .93), (.38, .93), (.26, .32)), fill=255)
        line(d, [(.5, .1), (.5, .9)], .018); line(d, [(.28, .33), (.5, .42), (.72, .33)], .018)
    icon('ore', ore)

    def swirl(d, c):
        for turn in range(3):
            a = turn * math.tau / 3
            arm = [(.5 + math.cos(a + t * 2.6) * (.1 + .32 * t), .5 + math.sin(a + t * 2.6) * (.1 + .32 * t)) for t in (0, .2, .4, .6, .8, 1)]
            line(d, arm, .085)
        dot(c, .5, .5, .13)
    icon('corepower', swirl)

    def drill(d, c):
        line(d, [(.14, .12), (.14, .9)], .07); line(d, [(.86, .12), (.86, .9)], .07); line(d, [(.1, .16), (.9, .16)], .08)
        d.polygon(poly((.34, .24), (.66, .24), (.5, .66)), fill=255)
        c.polygon(poly((.5, .56), (.62, .76), (.5, .95), (.38, .76)), fill=255)
    icon('core', drill)

    def crate(d, c):
        d.polygon(poly((.5, .08), (.88, .28), (.88, .72), (.5, .92), (.12, .72), (.12, .28)), fill=255)
        for to in ((.12, .28), (.88, .28), (.5, .92)):
            line(d, [(.5, .5), to], .045, 0)
        dot(c, .5, .27, .05)
    icon('supply', crate)

    def wings(d, c):
        d.polygon(curve((.5, .1), (.58, .4), (.96, .62), (.6, .62), (.56, .9), (.44, .9), (.4, .62), (.04, .62), (.42, .4)), fill=255)
        dot(c, .5, .42, .05)
    icon('air', wings)

    def hangar(d, c):
        d.polygon(curve((.06, .9), (.1, .4), (.5, .08), (.9, .4), (.94, .9)), fill=255)
        d.polygon(curve((.22, .9), (.26, .5), (.5, .32), (.74, .5), (.78, .9)), fill=0)
        c.polygon(poly((.5, .42), (.7, .74), (.54, .7), (.54, .86), (.46, .86), (.46, .7), (.3, .74)), fill=255)
    icon('hangar', hangar)

    def reactor(d, c):
        dot(d, .5, .5, .42); dot(d, .5, .5, .3, 0); dot(c, .5, .5, .2)
        for i in range(6):
            a = i * math.tau / 6
            line(d, [(.5 + math.cos(a) * .26, .5 + math.sin(a) * .26), (.5 + math.cos(a) * .46, .5 + math.sin(a) * .46)], .08)
    icon('reactor', reactor)

    def seed(d, c):
        d.polygon(curve((.5, .3), (.76, .55), (.7, .85), (.5, .94), (.3, .85), (.24, .55)), fill=255)
        c.polygon(curve((.5, .3), (.44, .14), (.2, .06), (.26, .26)), fill=255); c.polygon(curve((.5, .3), (.56, .14), (.8, .06), (.74, .26)), fill=255)
    icon('seed', seed)

    def spanner(d, c):
        line(d, [(.3, .72), (.7, .3)], .12)
        dot(d, .74, .26, .2); d.polygon(poly((.74, .26), (.98, .14), (.86, .02)), fill=0)
        dot(d, .26, .76, .17); dot(d, .26, .76, .07, 0)
        c.polygon(poly((.7, .6), (.75, .72), (.88, .77), (.75, .82), (.7, .95), (.65, .82), (.52, .77), (.65, .72)), fill=255)
    icon('repair', spanner)

    def beacon(d, c):
        d.polygon(poly((.42, .1), (.58, .1), (.68, .8), (.32, .8)), fill=255); line(d, [(.2, .88), (.8, .88)], .1)
        dot(c, .5, .36, .08)
    icon('beacon', beacon)

    def ground(d, c):
        tower(d, c); line(d, [(.6, .42), (.95, .36)], .09); dot(c, .42, .43, .045)
    icon('ground_tower', ground)

    def air(d, c):
        tower(d, c); line(d, [(.42, .38), (.6, .08)], .07); line(d, [(.58, .4), (.76, .1)], .07); dot(c, .48, .7, .045)
    icon('air_tower', air)

    def worker(d, c):
        line(d, [(.28, .88), (.68, .3)], .07)
        d.polygon(curve((.36, .16), (.62, .14), (.84, .34), (.88, .62), (.74, .42), (.56, .28)), fill=255)
        dot(c, .67, .3, .035)
    icon('worker', worker)

    def flag(d, c):
        line(d, [(.26, .08), (.26, .94)], .05)
        d.polygon(curve((.28, .12), (.5, .16), (.86, .12), (.74, .32), (.86, .54), (.5, .5), (.28, .55)), fill=255)
        dot(c, .52, .33, .065)
    icon('flag', flag)

    def sprout(d, c):
        line(d, [(.5, .92), (.49, .7), (.5, .46)], .05)
        d.polygon(curve((.49, .74), (.3, .56), (.1, .58), (.2, .74), (.38, .8)), fill=255)
        d.polygon(curve((.51, .66), (.7, .48), (.9, .5), (.8, .66), (.62, .72)), fill=255)
        c.polygon(curve((.5, .1), (.64, .28), (.6, .44), (.5, .48), (.4, .44), (.36, .28)), fill=255)
    icon('sprout', sprout)

    def drop(d, c):
        d.polygon(curve((.5, .3), (.66, .42), (.68, .7), (.5, .93), (.32, .7), (.34, .42)), fill=255)
        for x, h in [(.5, .05), (.36, .14), (.64, .14)]:
            line(c, [(x, h), (x, h + .16)], .03)
        c.rounded_rectangle((.42 * S, .5 * S, .58 * S, .56 * S), 8, fill=255)
    icon('drop', drop)

    def anchor(d, c):
        line(d, [(.5, .26), (.5, .86)], .07); line(d, [(.32, .38), (.68, .38)], .06)
        line(d, [(.14, .6), (.24, .78), (.5, .88), (.76, .78), (.86, .6)], .07); dot(d, .5, .18, .1); dot(d, .5, .18, .045, 0); dot(c, .5, .18, .035)
    icon('anchor', anchor)

    def detach(d, c):
        line(d, [(.5, .9), (.5, .3)], .08); d.polygon(poly((.5, .06), (.74, .36), (.26, .36)), fill=255)
        line(d, [(.2, .9), (.8, .9)], .07); line(c, [(.5, .44), (.5, .78)], .025)
    icon('detach', detach)

    def stop(d, c):
        o = [(.5 + math.cos(math.pi / 8 + i * math.pi / 4) * .42, .5 + math.sin(math.pi / 8 + i * math.pi / 4) * .42) for i in range(8)]
        d.polygon(poly(*o), fill=255)
        d.rounded_rectangle((.33 * S, .33 * S, .67 * S, .67 * S), 20, fill=0); c.rounded_rectangle((.38 * S, .38 * S, .62 * S, .62 * S), 14, fill=255)
    icon('stop', stop)
    icon('cancel', lambda d, c: (line(d, [(.2, .2), (.8, .8)], .13), line(d, [(.8, .2), (.2, .8)], .13)))

    def surrender(d, c):
        line(d, [(.24, .08), (.24, .94)], .05); d.polygon(curve((.26, .12), (.5, .2), (.86, .14), (.78, .34), (.86, .56), (.5, .54), (.26, .5)), fill=255)
        line(d, [(.4, .24), (.68, .46)], .05, 0); line(d, [(.68, .24), (.4, .46)], .05, 0)
    icon('surrender', surrender)

    def build(d, c):
        line(d, [(.24, .9), (.58, .42)], .1)
        d.polygon(poly((.36, .26), (.52, .08), (.9, .42), (.76, .6)), fill=255)
        d.polygon(poly((.3, .36), (.4, .24), (.5, .34), (.4, .46)), fill=255)
        c.polygon(poly((.56, .2), (.62, .14), (.82, .33), (.76, .4)), fill=255)
    icon('build', build)

    def back(d, c):
        d.polygon(poly((.06, .5), (.46, .14), (.46, .36), (.92, .36), (.92, .64), (.46, .64), (.46, .86)), fill=255)
        line(c, [(.3, .5), (.8, .5)], .05)
    icon('back', back)

    def move(d, c):
        for x in (.1, .4):
            d.polygon(poly((x, .14), (x + .2, .14), (x + .48, .5), (x + .2, .86), (x, .86), (x + .28, .5)), fill=255)
        line(c, [(.56, .26), (.76, .5), (.56, .74)], .03)
    icon('move', move)

    def defend(d, c):
        d.ellipse((.04 * S, .64 * S, .96 * S, .96 * S), outline=255, width=26)
        d.polygon(curve((.5, .05), (.76, .13), (.74, .47), (.5, .8), (.26, .47), (.24, .13)), fill=255)
        c.polygon(poly((.5, .18), (.6, .38), (.5, .6), (.4, .38)), fill=255)
    icon('defend', defend)

    def hold(d, c):
        line(d, [(.5, .1), (.5, .3)], .055); dot(d, .5, .08, .05); line(d, [(.28, .3), (.72, .3)], .065)
        d.polygon(poly((.42, .32), (.58, .32), (.57, .78), (.43, .78)), fill=255)
        d.polygon(poly((.1, .92), (.24, .76), (.76, .76), (.9, .92)), fill=255)
        line(c, [(.5, .4), (.5, .7)], .022)
    icon('hold', hold)

    def patrol(d, c):
        d.polygon(poly((.06, .3), (.32, .06), (.32, .22), (.92, .22), (.92, .38), (.32, .38), (.32, .54)), fill=255)
        d.polygon(poly((.94, .7), (.68, .46), (.68, .62), (.08, .62), (.08, .78), (.68, .78), (.68, .94)), fill=255)
        line(c, [(.36, .3), (.8, .3)], .025); line(c, [(.2, .7), (.64, .7)], .025)
    icon('patrol', patrol)

    def guard(d, c):
        dot(d, .3, .22, .13)
        d.polygon(curve((.3, .38), (.48, .46), (.5, .92), (.1, .92), (.12, .46)), fill=255)
        d.polygon(curve((.68, .3), (.94, .38), (.92, .66), (.68, .95), (.44, .66), (.42, .38)), fill=0)
        d.polygon(curve((.68, .35), (.9, .42), (.88, .65), (.68, .9), (.48, .65), (.46, .42)), fill=255)
        c.polygon(poly((.68, .48), (.76, .61), (.68, .77), (.6, .61)), fill=255)
    icon('guard', guard)


# --- The menu picture: a world split by a rift, over an old kingdom with new machines ---

def backdrop():
    W, H = 1920, 1080
    y, x = np.mgrid[0:H, 0:W].astype(float)
    v = y / H
    sky = lerp(np.array([7, 9, 26.]), np.array([52, 44, 92.]), smooth(0, .95, v)[..., None])
    n1, n2 = noise(H, W, 1.9, 11), noise(H, W, 1.7, 12)
    band = np.exp(-(((y - 330) + (x - 960) * .28) / 260) ** 2)
    sky += (smooth(.45, .95, n1) * band)[..., None] * np.array([95, 60, 150.]) + (smooth(.5, 1, n2) * band)[..., None] * np.array([20, 105, 140.])
    stars = np.zeros((H, W))
    for _ in range(1500):
        stars[rng.integers(0, 760), rng.integers(0, W)] = rng.random() ** 3 * 255 + 20
    st = Image.fromarray(np.clip(stars, 0, 255).astype(np.uint8))
    sky += (np.asarray(st, float) * .9 + np.asarray(st.filter(ImageFilter.GaussianBlur(1.4)), float) * 2.4)[..., None] * np.array([.86, .93, 1.])
    # The planet, its halves pushed apart.
    cx, cy, R = 1330, 400, 300
    ys = np.arange(H, dtype=float)
    jag = 26 * (np.interp(ys, np.arange(H), noise(H, 8, 1.35, 21)[:, 0]) - .5) * 4 + 12 * np.sin(ys / 37)
    mid = cx + jag + (ys - cy) * .22
    half = np.where(x < mid[:, None], -1, 1)
    gap = 22 + 14 * np.cos((ys - cy) / R * 1.4)
    px, py = (x - cx - half * gap[:, None]) / R, (y - cy) / R
    rr = px ** 2 + py ** 2
    z = np.sqrt(np.clip(1 - rr, 0, 1))
    land = noise(H, W, 1.75, 31)
    tex = lerp(np.array([32, 72, 118.]), np.array([96, 122, 96.]), smooth(.48, .6, land)[..., None])
    tex = lerp(tex, np.array([205, 190, 160.]), (smooth(.72, .92, land) * .7)[..., None])
    cloud = smooth(.55, .9, noise(H, W, 1.6, 32))
    tex = lerp(tex, np.array([220, 228, 245.]), (cloud * .65)[..., None])
    light = np.clip(-px * .62 - py * .5 + z * .6, 0, 1)
    ball = tex * (light ** 1.1 * 1.15 + .05)[..., None] + (np.exp(-z * 5) * light)[..., None] * np.array([80, 150, 220.])
    gapd = np.abs(x - mid[:, None])
    inside = np.abs(y - cy) < R * 1.02
    lit = np.exp(-gapd / 60) * inside
    ball += lit[..., None] * np.array([70, 170, 230.])
    disc = smooth(1.006, .994, rr) * (gapd > gap[:, None] * .25)
    halo = np.exp(-np.maximum(np.sqrt(rr) - 1, 0) * 9) * .5
    sky += halo[..., None] * np.array([50, 100, 175.])
    sky = lerp(sky, ball, disc[..., None])
    fade = np.clip(1.32 - np.abs(y - cy) / R, 0, 1)
    sky += (np.exp(-(gapd / 9) ** 2) * fade)[..., None] * np.array([210, 250, 255.]) + (np.exp(-gapd / 42) * fade * .8)[..., None] * np.array([40, 150, 215.])
    # Shards floating out of the rift.
    sh = Image.new('L', (W, H), 0); sd = ImageDraw.Draw(sh)
    for _ in range(60):
        yy = rng.integers(cy - R - 60, cy + R + 60); xx = mid[min(max(yy, 0), H - 1)] + rng.normal(0, 34); r = rng.random() ** 2 * 11 + 2
        sd.polygon([(xx + math.cos(a) * r * rng.uniform(.6, 1.2), yy + math.sin(a) * r * rng.uniform(.6, 1.2)) for a in np.linspace(0, 6.28, 8)[:-1]], fill=255)
    sm = np.asarray(sh.filter(ImageFilter.GaussianBlur(.8)), float)[..., None] / 255
    sky = lerp(sky, np.array([58, 80, 120.]) * (.7 + .6 * lit[..., None]), sm)
    # Mist-layered ridges.
    img = sky
    for k, (base, amp, col, seed) in enumerate([(770, 190, (66, 66, 116), 41), (850, 170, (42, 47, 88), 42), (935, 130, (22, 28, 56), 43)]):
        ridge = noise(8, W, 1.45, seed)[0]
        top = base - amp * (ridge - .35) - 60 * np.exp(-((np.arange(W) - (300 + 520 * k)) / 260) ** 2)
        m = smooth(-1.2, 1.2, y - top[None])
        rock = noise(H, W, 1.3, seed + 10)
        c = np.array(col, float) * (.75 + .5 * rock[..., None])
        c = lerp(c, np.array([104, 104, 156.]), (smooth(0, 190, y - top[None]) * (.62 - k * .17))[..., None])
        rim = np.exp(-np.abs(y - top[None]) / 3.5) * .45
        c = c + rim[..., None] * np.array([90, 140, 190.])
        img = lerp(img, c, m[..., None])
        if k == 1:
            img = castle(img, W, H, x, y)
    img *= (1 - .42 * smooth(.5, 1.25, np.hypot((x - W / 2) / W * 1.7, (y - H / 2) / H * 1.5)))[..., None]
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save('assets/ui/backdrop.jpg', quality=90)


def castle(img, W, H, x, y):
    ss = 2
    m = Image.new('L', (W * ss, H * ss), 0); d = ImageDraw.Draw(m)
    g = Image.new('L', (W * ss, H * ss), 0); gd = ImageDraw.Draw(g)
    bx, by = 420, 905
    P = lambda pts: [((bx + a) * ss, (by - b) * ss) for a, b in pts]
    for tx, w, h, roof in [(-150, 34, 150, 74), (-96, 44, 215, 100), (-30, 60, 330, 150), (44, 42, 250, 110), (104, 50, 185, 90), (160, 30, 120, 66), (8, 22, 385, 90)]:
        d.polygon(P([(tx - w * .56, -60), (tx - w * .42, h), (tx + w * .42, h), (tx + w * .56, -60)]), fill=255)
        d.polygon(P([(tx - w * .62, h), (tx - w * .56, h + 10), (tx - w * .2, h + roof * .5), (tx, h + roof), (tx + w * .2, h + roof * .5), (tx + w * .56, h + 10), (tx + w * .62, h)]), fill=255)
        for k in range(int(h // 48)):
            yy = h - 26 - k * 46
            gd.rounded_rectangle(((bx + tx - 2.4) * ss, (by - yy - 8) * ss, (bx + tx + 2.4) * ss, (by - yy + 5) * ss), 4, fill=255 if (k + tx) % 3 else 120)
    d.polygon(P([(-210, -60), (-200, 78), (200, 78), (215, -60)]), fill=255)
    # A ring of old machinery turning around the highest spire.
    for r, w in [(74, 5), (60, 2)]:
        d.ellipse(((bx + 8 - r) * ss, (by - 420 - r * .34) * ss, (bx + 8 + r) * ss, (by - 420 + r * .34) * ss), outline=255, width=w * ss)
    gd.ellipse(((bx + 8 - 60) * ss, (by - 420 - 60 * .34) * ss, (bx + 8 + 60) * ss, (by - 420 + 60 * .34) * ss), outline=255, width=2 * ss)
    gd.ellipse(((bx + 1) * ss, (by - 484) * ss, (bx + 15) * ss, (by - 470) * ss), fill=255)
    down = lambda i, b=0: np.asarray((i.filter(ImageFilter.GaussianBlur(b * ss)) if b else i).resize((W, H), Image.LANCZOS), float)[..., None] / 255
    a, soft = down(m), down(m, 5)
    gx = np.gradient(soft[..., 0], axis=1)[..., None]
    stone = lerp(np.array([36, 40, 78.]), np.array([84, 86, 134.]), smooth(500, 960, y)[..., None]) + np.clip(-gx, 0, 1) * 900 * np.array([.5, .8, 1.]) + np.clip(gx, 0, 1) * 200 * np.array([.6, .7, 1.])
    img = lerp(img, stone, a)
    beam = np.exp(-(np.abs(x - bx - 8) / 3.2)) * smooth(by - 478, 60, y) * (y < by - 474)
    img = img + beam[..., None] * np.array([90, 190, 235.]) * .8
    return img + down(g) * np.array([160, 235, 255.]) + down(g, 7) * np.array([60, 170, 230.]) * 1.5


# --- Ground ---

def normals(h, strength):
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * strength
    gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * strength
    n = np.dstack([-gx, gy, np.ones_like(h)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return n * 127.5 + 127.5


def ground():
    N = 1024
    big, mid, fine = noise(N, N, 1.6, 51, 3), noise(N, N, 1.0, 52, 14), noise(N, N, .55, 53, 60)
    blades = np.asarray(Image.fromarray((noise(N, N, .2, 54) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.1)), float)
    blades = np.clip((blades - blades.mean()) / blades.std() * .18 + .5, 0, 1)
    h = .35 * mid + .25 * fine + .4 * blades
    c = lerp(np.array([38, 58, 40.]), np.array([92, 112, 62.]), smooth(.2, .85, h)[..., None])
    c = lerp(c, np.array([54, 88, 84.]), (smooth(.55, .9, big) * .5)[..., None])
    flowers = np.zeros((N, N, 3)); fm = Image.new('L', (N, N), 0); fd = ImageDraw.Draw(fm)
    for _ in range(170):
        a, b, r = rng.integers(8, N - 8), rng.integers(8, N - 8), rng.uniform(1.4, 3)
        fd.ellipse((a - r, b - r, a + r, b + r), fill=255)
    f = np.asarray(fm.filter(ImageFilter.GaussianBlur(.8)), float)[..., None] / 255
    c = lerp(c, np.array([172, 168, 214.]), f * .8)
    save('assets/map/grass.png', c); save('assets/map/grass_normal.png', normals(h, 5))
    r1 = 1 - np.abs(noise(N, N, 1.35, 61, 3) * 2 - 1)
    cracks = smooth(.93, .995, r1)
    rk = .8 * noise(N, N, 1.55, 62, 3) + .2 * noise(N, N, 1.2, 63, 12) - cracks * .3
    c = lerp(np.array([54, 54, 68.]), np.array([146, 140, 142.]), smooth(.15, .85, rk)[..., None])
    c = lerp(c, np.array([104, 86, 66.]), (smooth(.55, .9, big) * .35)[..., None]) * (1 - cracks[..., None] * .5)
    save('assets/map/rock.png', c); save('assets/map/rock_normal.png', normals(rk, 9))
    dt = .5 * mid + .5 * fine
    c = lerp(np.array([66, 54, 46.]), np.array([134, 112, 88.]), dt[..., None])
    save('assets/map/dirt.png', c)


def clouds():
    save('assets/map/clouds.png', np.dstack([noise(512, 512, 2.0, s, 2) * 255 for s in (71, 72, 73)]))


def tuft():
    """Curved blades of grass with a few pale flowers, on a clear background."""
    n = 1024
    rgb = Image.new('RGB', (n, n), (70, 92, 52)); mask = Image.new('L', (n, n), 0)
    d, m = ImageDraw.Draw(rgb), ImageDraw.Draw(mask)
    r = np.random.default_rng(81)
    for k in range(64):
        x, lean, tall = r.uniform(.2, .8), r.normal(0, .16), r.uniform(.4, .95)
        tone = r.uniform(.7, 1.25)
        lean += (x - .5) * .6
        for t in np.linspace(0, 1, 60):
            px, py, w = (x + lean * t * t) * n, (1 - tall * t) * n, (1 - t) ** .7 * 13 + 1.5
            c = tuple(int(v * tone) for v in lerp(np.array([44, 62, 38.]), np.array([122, 146, 78.]), t))
            d.ellipse((px - w, py - w, px + w, py + w), fill=c); m.ellipse((px - w, py - w, px + w, py + w), fill=255)
    for k in range(4):
        px, py = r.uniform(.25, .75) * n, r.uniform(.15, .45) * n
        for a in range(5):
            qx, qy = px + math.cos(a * 1.257) * 17, py + math.sin(a * 1.257) * 17
            d.ellipse((qx - 13, qy - 13, qx + 13, qy + 13), fill=(178, 176, 232)); m.ellipse((qx - 13, qy - 13, qx + 13, qy + 13), fill=255)
    rgb, mask = rgb.resize((256, 256), Image.LANCZOS), mask.resize((256, 256), Image.LANCZOS)
    save('assets/map/tuft.png', np.asarray(rgb, float), np.asarray(mask, float) / 255)


def leaves():
    """A spray of overlapping pointed leaves with pale veins, on a clear background."""
    n = 1024
    rgb = Image.new('RGB', (n, n), (38, 58, 30)); mask = Image.new('L', (n, n), 0)
    d, m = ImageDraw.Draw(rgb), ImageDraw.Draw(mask)
    r = np.random.default_rng(82)
    many = 150
    for k in range(many):
        depth = k / many  # Later ones lie on top and catch more light.
        out = math.sqrt(r.uniform(0, 1)) * .40 * (1.05 - depth * .35)
        a = r.uniform(0, math.tau)
        px, py = (.5 + math.cos(a) * out) * n, (.5 + math.sin(a) * out) * n
        way = a + r.normal(0, .7)
        long, broad = r.uniform(.085, .13) * n, r.uniform(.022, .034) * n
        tone = (.5 + .75 * depth) * r.uniform(.85, 1.15)
        for t in np.linspace(0, 1, 46):
            w = broad * math.sin(math.pi * min(1, t ** .75)) + 1
            bow = math.sin(t * 2.2) * long * .12
            qx, qy = px + math.cos(way) * long * t - math.sin(way) * bow, py + math.sin(way) * long * t + math.cos(way) * bow
            c = tuple(int(min(255, v * tone)) for v in lerp(np.array([44, 74, 34.]), np.array([112, 146, 62.]), t))
            d.ellipse((qx - w, qy - w, qx + w, qy + w), fill=c); m.ellipse((qx - w, qy - w, qx + w, qy + w), fill=255)
        for t in np.linspace(.05, .9, 40):
            bow = math.sin(t * 2.2) * long * .12
            qx, qy = px + math.cos(way) * long * t - math.sin(way) * bow, py + math.sin(way) * long * t + math.cos(way) * bow
            d.ellipse((qx - 2, qy - 2, qx + 2, qy + 2), fill=tuple(int(min(255, v * tone)) for v in (138, 168, 92)))
    rgb, mask = rgb.resize((256, 256), Image.LANCZOS), mask.resize((256, 256), Image.LANCZOS)
    save('assets/map/leaves.png', np.asarray(rgb, float), np.asarray(mask, float) / 255)


if __name__ == '__main__':
    leaves(); clouds(); tuft(); panels(); cursors(); crests(); icons(); backdrop(); ground()
