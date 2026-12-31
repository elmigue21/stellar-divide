"""Humans: soldiers with faces, in fatigues and boots under strapped-on plates, and the older suits of riveted armour."""
from math import cos, pi, sin

import numpy as np
import torch

from .sculpt import (T, along, block, bump, cloth, cylinder, drape, ellipsoid, eye, hair, hexa, leather, length, metal, mix, noise, over, panels, sculpture, shine,
                     skin, smax, smin, spline, step, tubes, turned, weathered)

WHITE, GOLD, STEEL, FRAME, CYAN, TEAM = (hexa(c) for c in ("d6d3c9", "e0a02c", "7b838c", "2b3038", "4fe6ff", "f4f4f4"))


def frame_paint(c):
    metal(c, FRAME, 0.5, 0.8)


def slats(v, gap=0.02):
    """Louvres: 1 in the slots."""
    return step(0.35, 0.75, 0.5 + 0.5 * torch.sin(v * 6.2832 / gap))


def at(x, y, z, rx=0, ry=0, rz=0):
    """The frame of something placed there and rotated."""
    return lambda p: turned(p, (x, y, z), rx, ry, rz)


class Suit:
    """Adds armour blocks to a model, each with its own panel lines and wear."""

    uneven = False  # irregular panel lines

    def __init__(self, m):
        self.m = m
        self.count = 0
        self.light = CYAN

    def armour(self, node, colour, place, half, cut=0.02, taper=(0, 0), shear=0.0, tris=60, size=0.062, lamp=None, slots=None,
               stripes=None, fold=False, extra=None, slot_paint=None, density=1.0):
        self.count += 1
        seed, light = self.count * 1.37, self.light
        half_ = T(*half)

        def local(p):
            q = place(p)
            return q

        def seams(q):
            return panels(q * T(1, 1, 1) if not fold else torch.stack([q[:, 0], q[:, 1], q[:, 2].abs()], 1), half, size, seed, self.uneven)

        def shape(p):
            d = block(local(p), half, cut, taper, shear)
            return d if extra is None else smax(d, extra(local(p)), 0.004)

        def relief(p):
            q = local(p)
            seam, chance, rivet = seams(q)
            h = -0.004 * seam + 0.0022 * (chance > 0.6) + 0.0025 * rivet
            if slots:
                h = h * (1 - slots(q)) - 0.009 * slots(q)
            if lamp:
                h = h * (1 - lamp(q)) - 0.003 * lamp(q)
            return h

        def paint(c):
            q = local(c.p)
            seam, chance, rivet = seams(q)
            weathered(c, colour * (0.84 + 0.22 * chance)[:, None])
            if stripes:
                bar = step(-0.15, 0.15, torch.sin((q[:, 1] + q[:, 2] + q[:, 0]) * 150)) * stripes(q)
                over(c, stripes(q), weathered, GOLD if colour is not TEAM else TEAM * 0.95)
                over(c, bar, weathered, FRAME if colour is not TEAM else TEAM * 0.45)
            c.albedo = c.albedo * (1 - 0.72 * seam)[:, None]
            c.albedo = c.albedo * (1 + 0.25 * rivet)[:, None]
            if slots:
                over(c, slots(q), slot_paint or frame_paint)
            if lamp:
                over(c, lamp(q), shine, light)
        self.m.part(node, "Team" if colour is TEAM else "Main", shape, paint, tris, relief, 90, density)

    def frame(self, node, shape, tris, rib=None):
        self.m.part(node, "Main", shape, frame_paint, tris, rib)

    def joint(self, node, centre, radius, half, tris=70):
        def ring(p):
            return length(p[:, :2] - T(*centre[:2])) / radius

        def paint(c):
            r = ring(c.p)
            metal(c, STEEL, 0.7, 0.9)
            over(c, step(0.62, 0.55, r), frame_paint)
            over(c, step(0.28, 0.22, r), metal, GOLD, 0.8)
        self.m.part(node, "Main", lambda p: cylinder(p, centre, (0, 0, 1), radius, half, 0.008), paint, tris,
                    lambda p: -0.007 * step(0.62, 0.55, ring(p)) + 0.006 * step(0.28, 0.22, ring(p)))

    def nozzle(self, node, centre, axis, radius, tris=110):
        axis, base, light = T(*axis) / length(T(*axis)), T(*centre), self.light

        def parts(p):
            q = p - base
            a = q @ axis
            return a, length(q - a[:, None] * axis)

        def shape(p):
            a, r = parts(p)
            flare = radius + 0.45 * a
            shell = smax(r - flare, a.abs() - 0.04, 0.003)
            return smax(shell, -smax(r - flare + 0.009, 0.012 - a, 0.003), 0.002)

        def paint(c):
            a, r = parts(c.p)
            weathered(c, STEEL * 0.7)
            over(c, step(-0.007, -0.012, r - radius - 0.45 * a) * step(-0.01, 0.0, a), shine, light, 0.9)
        self.m.part(node, "Main", shape, paint, tris, lambda p: 0.002 * torch.sin(parts(p)[0] * 420))


PLATE, UNDER, GUN, BLUE = (hexa(c) for c in ("bcbfc2", "1d2026", "4c535d", "3aa0ff"))
FATIGUES, BOOTS, WEBBING = (hexa(c) for c in ("3d4654", "4a3527", "6b5c43"))
## Faces: skin, its redder parts, hair.
FAIR, TAN, OLIVE, BROWN, DARK = ((hexa(a), hexa(b)) for a, b in (("e0a985", "c4705a"), ("c98d64", "a85a44"), ("b57c55", "94503a"), ("8a5a3c", "6d3a2a"), ("5f3d2b", "48261d")))


class Power:
    """People in armour: a body in fatigues with muscles and folds, a real face, and plates strapped on top."""

    steel, wear = PLATE, FATIGUES  # each soldier's own paint and cloth, to be told apart by from above
    arms = thighs = 1.0  # how thick the limbs are; see figure()

    def __init__(self, m):
        self.m = m

    def plate(self, node, place, half, cut=0.03, taper=(0, 0), shear=0.0, colour=None, tris=70, bevel=0.005, inset=None, light=None,
              groove=0.013, density=1.0, carve=None):
        """One slab of armour with a fine groove round each face. inset is a darker sunken area, light a lamp in it.
        Gives its shape back, for inlays."""
        def shape(p):
            d = block(place(p), half, cut, taper, shear, bevel)
            return d if carve is None else smax(d, -carve(p), 0.004)

        def rim(q):
            x = (q[:, 0] - shear * q[:, 1]).abs() + taper[0] * q[:, 1] - half[0]
            top = torch.stack([x, q[:, 1].abs() - half[1], q[:, 2].abs() + taper[1] * q[:, 1] - half[2]], 1).topk(2, 1).values
            return bump(top[:, 0] - top[:, 1] - groove, 0.0016) if groove else torch.zeros(len(q))

        def relief(p):
            q = place(p)
            return -0.0022 * rim(q) - (0.004 * inset(q) if inset else 0) - (0.002 * light(q) if light else 0)

        def paint(c):
            q = place(c.p)
            weathered(c, self.steel if colour is None else colour, 0.55)
            c.albedo = c.albedo * (1 - 0.45 * rim(q))[:, None]
            if inset:
                over(c, inset(q), weathered, GUN * 0.75, 0.5)
            if light:
                over(c, light(q), shine, BLUE)
        self.m.part(node, "Main", shape, paint, tris, relief, 90, density)
        return shape

    def inlay(self, node, shape, region, tris=40, thick=0.005):
        """Team colour laid over part of a plate; region is negative where it goes."""
        self.m.part(node, "Team", lambda p: smax(shape(p) - thick, region(p), 0.003), lambda c: weathered(c, TEAM, 0.5), tris, density=0.9)

    def suit(self, node, paths, tris, k=0.03, rib=0.026):
        """The dark flexible suit between the plates."""
        f = tubes(paths, k)
        self.m.part(node, "Main", f, lambda c: (metal(c, UNDER, 0.3, 0.4), setattr(c, "albedo", c.albedo * (1 - 0.22 * slats(c.p[:, 1], rib))[:, None])), tris,
                    lambda p: -0.0015 * slats(p[:, 1], rib))

    def fatigues(self, node, paths, tris, k=0.03):
        """Cloth over a living body: it bunches at the joints and pulls tight over muscle."""
        f = tubes(paths, k)
        fold = lambda p: noise(p * T(1.0, 2.6, 1.0) + 0.05 * noise(p, 9, 2)[:, None], 15, 2) - 0.5
        self.m.part(node, "Main", f, lambda c: (cloth(c, self.wear, 0.35), setattr(c, "albedo", c.albedo * (1.0 + 0.55 * fold(c.p))[:, None])), tris, lambda p: 0.012 * fold(p))

    def head(self, man, node="Body", y=0.0, size=0.90):
        """A bare human head: brow, cheekbones, nose, lips, ears and jaw. man is (skin and blush, hair, beard)."""
        (tone, blush), hue, beard = man
        near = lambda p: (p - T(0.006, 1.284 + y, 0)) / size + T(0, 1.300, 0)
        out = lambda x, v, z: (0.006 + x * size, 1.284 + y + (v - 1.300) * size, z * size)
        jaw = tubes([[(0.000, 1.345, s * 0.064, 0.026), (0.050, 1.303, s * 0.044, 0.026), (0.080, 1.291, s * 0.010, 0.025)] for s in (1, -1)], 0.02)
        cheeks = tubes([[(0.030, 1.374, s * 0.070, 0.018), (0.076, 1.360, s * 0.042, 0.021)] for s in (1, -1)], 0.01)
        ridge = tubes([[(0.050, 1.424, s * 0.066, 0.014), (0.088, 1.424, s * 0.034, 0.016), (0.100, 1.417, 0, 0.014)] for s in (1, -1)], 0.01)
        nose = tubes([[(0.100, 1.408, 0, 0.010), (0.124, 1.366, 0, 0.0145)]] + [[(0.106, 1.360, s * 0.013, 0.010), (0.112, 1.360, 0, 0.011)] for s in (1, -1)], 0.007)
        lips = tubes([[(0.088, 1.329, -0.024, 0.005), (0.104, 1.333, 0, 0.008), (0.088, 1.329, 0.024, 0.005)], [(0.088, 1.325, -0.020, 0.006), (0.102, 1.321, 0, 0.009), (0.088, 1.325, 0.020, 0.006)]], 0.003)
        ears = tubes([[(-0.012, 1.402, s * 0.086, 0.012), (-0.020, 1.380, s * 0.092, 0.013), (-0.004, 1.356, s * 0.084, 0.009)] for s in (1, -1)], 0.006)
        sockets = lambda q: torch.minimum(ellipsoid(q, (0.106, 1.398, 0.034), (0.026, 0.016, 0.022)), ellipsoid(q, (0.106, 1.398, -0.034), (0.026, 0.016, 0.022)))

        def whole(q):
            d = smin(ellipsoid(q, (-0.004, 1.405, 0), (0.106, 0.112, 0.086)), jaw(q), 0.030)
            d = smin(smin(d, cheeks(q), 0.014), ridge(q), 0.010)
            d = smax(d, -sockets(q), 0.010)
            return smin(torch.minimum(smin(d, nose(q), 0.008), ears(q)), lips(q), 0.004)

        def paint(c):
            q = near(c.p)
            skin(c, tone, blush, 190)
            over(c, step(0.006, 0.001, lips(q)) * (q[:, 0] > 0.08), skin, blush * 0.92, tone * 0.7, 190)
            c.albedo = c.albedo * (1 - 0.35 * step(0.007, 0.0, sockets(q)) - 0.6 * bump(q[:, 1] - 1.3265, 0.0022) * (q[:, 2].abs() < 0.026) * (q[:, 0] > 0.08))[:, None].clamp(0, 1)
            low = step(1.350, 1.325, q[:, 1] + 0.25 * (0.07 - q[:, 0]).clamp(min=0)) * (q[:, 0] > -0.01) * (1 - step(0.010, 0.003, lips(q)))
            c.albedo = mix(c.albedo, (hue * 0.8).expand(len(c.p), 3), low * (0.75 if beard else 0.22) * (0.6 + 0.4 * noise(q, 210, 2)))
        self.m.part(node, "Main", lambda p: whole(near(p)) * size, paint, 430, None, 150, 2.0)
        for s in (1, -1):
            eye(self.m, out(0.0825, 1.397, s * 0.034), 0.0150 * size, (1, -0.05, s * 0.10), hexa("5a4632"), lambda c: skin(c, tone * 0.85, blush, 190), s, scowl=0.18, above=0.30, below=0.38, white="efe6da", node=node, tris=0.6)
        brows = tubes([[(0.104, 1.421, s * 0.014, 0.0055), (0.098, 1.430, s * 0.036, 0.0070), (0.074, 1.424, s * 0.062, 0.0035)] for s in (1, -1)])
        self.m.part(node, "Main", lambda p: brows(near(p)) * size, lambda c: hair(c, hue * 0.8, near(c.p)), 50, density=1.3)
        if beard:
            bush = tubes([spline([(0.010, 1.350, s * 0.078, 0.014), (0.050, 1.300, s * 0.060, 0.024), (0.092, 1.276, s * 0.020, 0.028), (0.096, 1.272, 0, 0.028)], 3) for s in (1, -1)]
                         + [[(0.112, 1.344, s * 0.006, 0.009), (0.102, 1.335, s * 0.030, 0.008), (0.088, 1.310, s * 0.040, 0.009)] for s in (1, -1)], 0.012)
            self.m.part(node, "Main", lambda p: bush(near(p)) * size, lambda c: hair(c, hue, near(c.p) * T(1, 0.3, 1)), 150, lambda p: 0.006 * noise(near(p) * T(1, 0.3, 1), 80), density=1.2)
        self.m.part(node, "Main", tubes([[(-0.030, 1.150 + y, 0, 0.070), out(-0.012, 1.330, 0) + (0.060 * size,)]], 0.01), lambda c: skin(c, tone * 0.92, blush, 190), 60)

    def locks(self, hue, node="Body", y=0.0, size=0.90):
        """Short hair, longer and swept back on top."""
        near = lambda p: (p - T(0.006, 1.284 + y, 0)) / size + T(0, 1.300, 0)
        # Above the forehead, and behind the ears down to the nape
        line = lambda q: torch.minimum(1.456 + 0.5 * q[:, 2].abs() - q[:, 1], torch.maximum(q[:, 0] + 0.6 * (1.40 - q[:, 1]).clamp(min=0) - 0.004, 1.345 - q[:, 1]))
        cap = lambda q: smax(ellipsoid(q, (-0.012, 1.410, 0), (0.112, 0.118, 0.092)), line(q), 0.008)
        top = tubes([spline([(0.082 - 0.014 * abs(k), 1.470 - 0.006 * abs(k), 0.019 * k, 0.008), (0.034, 1.516 - 0.0045 * k * k, 0.021 * k, 0.015), (-0.050, 1.512 - 0.0045 * k * k, 0.022 * k, 0.015), (-0.108, 1.452, 0.020 * k, 0.007)], 3) for k in (-3, -2, -1, 0, 1, 2, 3)], 0.010)
        strand = lambda q: q * T(0.25, 1, 1)
        self.m.part(node, "Main", lambda p: smin(cap(near(p)), top(near(p)), 0.01) * size, lambda c: hair(c, hue, strand(near(c.p))), 280, lambda p: 0.006 * noise(strand(near(p)), 95), 130, 1.2)

    def helmet(self, node="Body", y=0.0, size=0.90, visor=BLUE, man=None):
        """A faceted steel helmet. With a man in it, it is open over his face and the visor is pushed up on the brow."""
        near = lambda p: (p - T(0.006, 1.284 + y, 0)) / size + T(0, 1.300, 0)
        if man:
            self.head(man, node, y, size)

        def dome(q):
            crown = smax(ellipsoid(q, (-0.012, 1.408, 0), (0.130, 0.128, 0.108)), block(q - T(-0.010, 1.418, 0), (0.118, 0.108, 0.096), 0.052, (0.10, 0.12), bevel=0.006), 0.006)
            brow = block(turned(q, (0.060, 1.456, 0), rz=-12), (0.064, 0.017, 0.082), 0.024, bevel=0.004)
            cheek = block(turned(q, (0.030, 1.362, 0), rz=0), (0.076, 0.052, 0.088 if man else 0.078), 0.034, (-0.12, -0.35), bevel=0.004)
            d = torch.minimum(torch.minimum(smax(crown, 1.335 - q[:, 1], 0.006), brow), cheek)
            if man:
                return smax(d, -block(q - T(0.110, 1.335, 0), (0.100, 0.104, 0.071), 0.030, bevel=0.004), 0.005)
            chin = block(turned(q, (0.078, 1.345, 0), rz=12), (0.040, 0.044, 0.040), 0.018, (0, -0.35), bevel=0.004)
            return smin(d, chin, 0.004)
        slot = lambda q: block(turned(q, (0.108, 1.412, 0)), (0.052, 0.0185, 0.098), 0.010, (0, 0.5), bevel=0.003)
        grill = lambda q: slats(q[:, 1], 0.015) * step(0.030, 0.026, q[:, 2].abs()) * step(0.028, 0.024, (q[:, 1] - 1.346).abs()) * (q[:, 0] > 0.085)

        def painted(c):
            q = near(c.p)
            weathered(c, self.steel, 0.5)
            if not man:
                over(c, step(1.392, 1.388, q[:, 1]) * step(0.046, 0.043, q[:, 2].abs()) * (q[:, 0] > 0.05), weathered, GUN, 0.5)
                over(c, grill(q), metal, UNDER, 0.2, 0.2)
                over(c, step(0.007, 0.003, slot(q)), metal, UNDER, 0.2, 0.2)
        self.m.part(node, "Main", lambda p: (dome(near(p)) if man else smax(dome(near(p)), -slot(near(p)), 0.003)) * size, painted, 300, None if man else lambda p: -0.003 * grill(near(p)), 140, 1.6)
        if man:
            glass = lambda q: block(turned(q, (0.106, 1.484, 0), rz=28), (0.012, 0.020, 0.066), 0.012, (0, 0.3), bevel=0.003)
            self.m.part(node, "Main", lambda p: glass(near(p)) * size, lambda c: shine(c, visor, 0.55), 44, density=1.2)
            straps = tubes([[(0.020, 1.345, s * 0.088, 0.007), (0.062, 1.286, s * 0.046, 0.007), (0.078, 1.264, 0, 0.007)] for s in (1, -1)])
            self.m.part(node, "Main", lambda p: straps(near(p)) * size, lambda c: leather(c, BOOTS * 0.7), 50)
        else:
            self.m.part(node, "Main", lambda p: ellipsoid(near(p), (-0.004, 1.412, 0), (0.096, 0.050, 0.083)) * size,
                        lambda c: (shine(c, visor), over(c, step(1.418, 1.424, near(c.p)[:, 1]) * 0.75, shine, visor * 0.35 + 0.62)), 80, density=1.4)
        ridge = lambda q: torch.maximum(q[:, 2].abs() - 0.030 - 0.10 * (0.05 - q[:, 0]).clamp(min=0), torch.maximum(1.466 - q[:, 1], q[:, 0] - (0.070 if man else 0.085)))
        self.inlay(node, lambda p: dome(near(p)) * size, lambda p: ridge(near(p)) * size, 90)
        for s in (1, -1):
            self.plate(node, lambda p, s=s: turned(near(p), (-0.022, 1.398, s * (0.100 if man else 0.088)), rx=s * 4) * size, (0.036, 0.030, 0.012), 0.014, colour=GUN, tris=44, groove=0.006)

    def scarf(self, y=0.0):
        """A cloth in the team's colour wound round the neck."""
        ring = [(0.010 + 0.098 * cos(a), 1.232 + y + 0.014 * sin(a * 2) - 0.022 * cos(a), 0.100 * sin(a), 0.030) for a in [2 * pi * k / 12 for k in range(13)]]
        wrap = tubes([ring], 0.01)
        self.m.part("Body", "Team", wrap, lambda c: cloth(c, TEAM, 0.4), 130, lambda p: 0.008 * (noise(p * T(1, 3, 1), 22, 2) - 0.5))

    def torso(self):
        self.fatigues("Body", [[(-0.010, 1.170, s * 0.150, 0.095), (0.000, 1.060, s * 0.070, 0.125), (0.000, 0.940, s * 0.052, 0.104), (-0.005, 0.800, s * 0.078, 0.112)] for s in (1, -1)]
                      + [[(-0.030, 1.190, 0.190, 0.080), (-0.020, 1.225, 0.080, 0.070), (-0.020, 1.225, -0.080, 0.070), (-0.030, 1.190, -0.190, 0.080)]], 260, 0.04)
        for s in (1, -1):
            # Breastplate halves meeting at a dark sternum, trapezius plates, flank plates
            place = at(0.072, 1.108, s * 0.108, ry=-s * 20, rz=-10)
            half = self.plate("Body", place, (0.082, 0.112, 0.112), 0.052, (-0.10, -0.24), tris=130,
                              light=lambda q, s=s: step(0.0, -0.002, (q[:, 1] + 0.028).abs() - 0.015 + 0.4 * (q[:, 2] - s * 0.016).abs()) * (q[:, 0] > 0.04))
            self.inlay("Body", half, at_region(place, (0.06, 0.055, s * 0.004), (0.06, 0.016, 0.052)), 44)
            self.plate("Body", at(-0.020, 1.232, s * 0.108, rx=s * 24), (0.100, 0.026, 0.074), 0.024, tris=56)
            strap = tubes([spline([(0.110, 1.200, s * 0.135, 0.016), (0.020, 1.262, s * 0.140, 0.016), (-0.120, 1.200, s * 0.125, 0.016)], 3)])
            self.m.part("Body", "Main", strap, lambda c: cloth(c, WEBBING, 0.5), 44)
        self.plate("Body", at(0.140, 1.100, 0, rz=-8), (0.022, 0.100, 0.030), 0.014, colour=GUN, tris=50, groove=0.007)
        # A webbing vest with three pouches over the belly
        for z in (-0.072, 0.0, 0.072):
            pouch = lambda p, z=z: turned(p, (0.118 - 1.2 * z * z, 0.955, z), ry=-z * 260)
            self.m.part("Body", "Main", lambda p, f=pouch: block(f(p), (0.030, 0.046, 0.031), 0.012, bevel=0.006), lambda c, f=pouch: (cloth(c, WEBBING, 0.5), over(c, step(0.004, 0.002, (f(c.p)[:, 1] - 0.016).abs()), cloth, WEBBING * 0.5)), 40)
        # Back plate and a slim power pack
        self.plate("Body", at(-0.120, 1.100, 0, rz=4), (0.055, 0.130, 0.160), 0.045, (0, -0.25), tris=80)
        pack = at(-0.185, 1.110, 0)
        case = self.plate("Body", pack, (0.050, 0.100, 0.088), 0.030, colour=GUN, tris=60,
                          light=lambda q: step(0.006, 0.004, (q[:, 2].abs() - 0.056).abs()) * step(0.060, 0.055, q[:, 1].abs()) * (q[:, 0] < -0.02))
        self.inlay("Body", case, at_region(pack, (-0.02, 0.06, 0), (0.06, 0.06, 0.034)), 44)
        # Belt, buckle, pouches, and plates over the hips
        belt = lambda p: smax(length(p[:, [0, 2]] / T(0.134, 0.172)) - 1, ((p[:, 1] - 0.850).abs() - 0.027) * 8, 0.06) * 0.12
        self.m.part("Body", "Main", belt, lambda c: leather(c, BOOTS), 80)
        self.plate("Body", at(0.132, 0.850, 0), (0.018, 0.032, 0.040), 0.014, colour=PLATE * 0.8, tris=40, groove=0.008)
        for s in (1, -1):
            self.plate("Body", at(0.092, 0.834, s * 0.128, ry=-s * 45), (0.024, 0.036, 0.030), 0.012, colour=UNDER * 1.9, tris=36, groove=0.007)
            pocket = at(-0.040, 0.795, s * 0.186, rx=-s * 10)
            self.m.part("Body", "Main", lambda p, f=pocket: block(f(p), (0.060, 0.060, 0.026), 0.014, bevel=0.008), lambda c: leather(c, BOOTS * 1.1), 44)

    def figure(self, shoulders=1.0, waist=1.0, hips=1.0, belly=1.0, legs=1.0, forward=0.0):
        """Gives the finished soldier a body of his own: how broad at the shoulders, waist and hips, how far the belly
        sticks out, how long the legs are, and how far forward the arms are held. Weapons only move, they never bend.
        Call it last; `arms` and `thighs` set how thick the limbs are and come first."""
        m, reach, front = self.m, 0.22, 0.16
        rise = 0.80 * (legs - 1)
        heights = (0.80, 0.93, 1.15, 1.24, 1.30)

        def between(y, values):
            out = torch.full_like(y, float(values[0]))
            for a, b, u, v in zip(heights, heights[1:], values, values[1:]):
                out = out + (v - u) * step(a, b, y)
            return out
        # How much wider it is at each height, from the hips to the neck; the head keeps its size
        wide = lambda y: between(y, (hips, waist, shoulders, 1 + 0.5 * (shoulders - 1), 1.0))
        deep = lambda y: between(y, (1 + 0.6 * (belly - 1), belly, 1 + 0.3 * (belly - 1), 1.0, 1.0))
        apart = reach * (shoulders - 1)
        girth = lambda x, y: 1 + (wide(y) - 1) * step(-0.24, -0.13, x)  # what is strapped to the back keeps its shape

        def outwards(v, by, limit):
            """Undoes a stretch by `by` that ends at `limit` from the middle, where the rest is only moved."""
            return torch.where(v.abs() < limit * by, v / by, v - v.sign() * limit * (by - 1))

        def was(node):
            """Where a point of this node came from."""
            if node.startswith("Leg"):
                s = -1 if node == "LegL" else 1
                return lambda p: torch.stack([p[:, 0], torch.where(p[:, 1] < 0.80 * legs, p[:, 1] / legs, p[:, 1] - rise), p[:, 2] - s * 0.105 * (hips - 1)], 1)
            if node.startswith("Arm") or node == "Hammer":
                if "ArmL" in m.nodes:
                    s = -1 if node == "ArmL" else 1
                    return lambda p: p - T(forward, rise, s * apart)
                # Both hands on one weapon: only the shoulders move apart
                return lambda p: torch.stack([p[:, 0] - forward * step(1.12, 0.98, p[:, 1] - rise), p[:, 1] - rise,
                                              outwards(p[:, 2], 1 + (shoulders - 1) * step(0.98, 1.12, p[:, 1] - rise), reach)], 1)
            if node == "Turret":
                return lambda p: p - T(0, rise, 0)

            def body(p):
                y = p[:, 1] - rise
                return torch.stack([torch.where(p[:, 0] > 0, outwards(p[:, 0], deep(y), front), p[:, 0]), y, outwards(p[:, 2], girth(p[:, 0], y), reach)], 1)
            return body

        def now(node, spot):
            """Where a joint or a corner of a sheet goes."""
            s = -1 if node == "LegL" or node == "ArmL" else 1
            x, y, z = spot
            if node.startswith("Leg"):
                return x, y * legs, z + s * 0.105 * (hips - 1)
            if node.startswith("Arm") or node in ("Turret", "Hammer"):
                return (x + forward, y + rise, z + s * apart) if "ArmL" in m.nodes and node != "Turret" else (x, y + rise, z)
            by = float(girth(torch.tensor([x], dtype=torch.float32), torch.tensor([y], dtype=torch.float32))[0])
            return x, y + rise, z * by if abs(z) < reach else z + (reach if z > 0 else -reach) * (by - 1)

        def through(fn, back):
            def painted(c):
                here, c.p = c.p, back(c.p)
                fn(c)
                c.p = here
            return painted
        for part in m.parts:
            back = was(part.node)
            shape, detail, sway, sheet = part.shape, part.detail, part.sway, part.sheet
            part.shape = lambda p, f=shape, b=back: f(b(p))
            part.detail = lambda p, f=detail, b=back: f(b(p))
            part.paint = through(part.paint, back)
            if sway:
                part.sway = lambda p, f=sway, b=back: f(b(p))
            if sheet:
                def moved(f=sheet, node=part.node):
                    verts, faces = f()
                    return np.array([now(node, tuple(map(float, v))) for v in verts], np.float32), faces
                part.sheet = moved
        m.nodes = {name: spot if name == "Body" else now(name, spot) for name, spot in m.nodes.items()}

    def shoulder(self, node, s):
        """A big angular pad with a panel in the team's colour, over a dark upper-arm plate."""
        place = at(-0.005, 1.180, s * 0.300, rx=-s * 16)
        pad = self.plate(node, place, (0.108, 0.080, 0.090), 0.054, (0.26, 0.16), tris=130, bevel=0.024, groove=0.018)
        self.inlay(node, pad, lambda p: torch.stack([place(p)[:, 0].abs() - 0.066, (place(p)[:, 1] - 0.028).abs() - 0.062, -s * place(p)[:, 2] - 0.030], 1).amax(1), 90)

    def arm(self, node, s, elbow, hand):
        shoulder = (-0.01, 1.15, s * 0.300)
        fore, big = along(elbow, hand), self.arms
        mid = lambda a, b, t, x=0.0, y=0.0: (a[0] + (b[0] - a[0]) * t + x, a[1] + (b[1] - a[1]) * t + y, a[2] + (b[2] - a[2]) * t)
        # Deltoid, biceps, elbow, the swell of the forearm and a wrist
        self.fatigues(node, [[(*shoulder, 0.082 * big), (*mid(shoulder, elbow, 0.45, 0.012), 0.074 * big), (*elbow, 0.056 * big)], [(*elbow, 0.056 * big), (*mid(elbow, hand, 0.35), 0.060 * big), (*mid(elbow, hand, 0.85), 0.038 * big)]], 170, 0.02)
        self.plate(node, lambda p: fore(p) - T(-0.004, -0.004, s * 0.006), (0.058 * big, 0.080, 0.058 * big), 0.032, (0.22, 0.22), tris=84)
        # A gloved fist: knuckle plate and four fingers
        grip = [[(-0.022, -0.012, 0, 0.034), (0.0, -0.036, 0, 0.032)]] + [[(0.026, -0.022, z, 0.0145), (0.034, -0.052, z, 0.0135), (0.006, -0.064, z, 0.013)] for z in (-0.030, -0.010, 0.010, 0.030)]
        fist, ends = tubes(grip, 0.006), T(*hand)
        frame = lambda p: fore(p) + T(0, length(T(*elbow) - ends).item() / 2, 0)
        self.m.part(node, "Main", lambda p: fist(frame(p)), lambda c: leather(c, BOOTS), 150, density=1.2)

    def leg(self, name, s, knee, foot, pivot=(0, 0.80)):
        hip = (0.0, 0.79, s * 0.105)
        ankle = (foot[0], 0.095, foot[1])
        self.m.node(name, (pivot[0], pivot[1], s * 0.105))
        thigh, shin, big = along(hip, knee), along(knee, ankle), self.thighs
        way = lambda a, b, t, x: (a[0] + (b[0] - a[0]) * t + x, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)
        # Thigh, knee, calf and the bunched cuff over the boot
        self.fatigues(name, [[(*hip, 0.106 * big), (*way(hip, knee, 0.40, 0.016), 0.099 * big), (*way(hip, knee, 0.80, 0.004), 0.074 * big), (*knee, 0.070 * big)],
                             [(*knee, 0.068 * big), (*way(knee, ankle, 0.30, -0.022), 0.074 * big), (*way(knee, ankle, 0.62, -0.010), 0.062 * big)]], 210, 0.03)
        holster = lambda p: thigh(p) - T(0.0, 0.0, s * 0.096 * big)
        self.m.part(name, "Main", lambda p: block(holster(p), (0.050, 0.070, 0.022), 0.016, bevel=0.006), lambda c: (leather(c, BOOTS * 1.1), over(c, step(0.007, 0.004, (holster(c.p)[:, 1] - 0.030).abs()), cloth, WEBBING)), 44)
        self.plate(name, at(knee[0] + 0.052 * big, knee[1] + 0.002, knee[2], rz=6), (0.038, 0.062, 0.058 * big), 0.034, (0, 0.10), tris=70)
        self.plate(name, lambda p: shin(p) - T(0.044 * big, -0.020, 0), (0.036, 0.112, 0.052 * big), 0.030, (0.05, 0.10), tris=80)
        x, z = ankle[0], ankle[2]
        boot = tubes([[(*way(knee, ankle, 0.55, -0.004), 0.060 * big), (x, 0.110, z, 0.054), (x - 0.012, 0.056, z, 0.054)], [(x - 0.012, 0.052, z, 0.054), (x + 0.060, 0.050, z + s * 0.006, 0.052), (x + 0.120, 0.038, z + s * 0.010, 0.044)]], 0.02)
        laces = lambda p: step(0.004, 0.002, ((p[:, 1] % 0.034) - 0.017).abs() - 0.002) * step(0.026, 0.022, (p[:, 2] - z).abs()) * (p[:, 0] > x + 0.020) * step(0.080, 0.090, p[:, 1])
        self.m.part(name, "Main", lambda p: smax(boot(p), -p[:, 1], 0.004), lambda c: (leather(c, BOOTS), over(c, laces(c.p), cloth, WEBBING * 0.6), over(c, step(0.022, 0.018, c.p[:, 1]), leather, UNDER * 1.2)), 170, lambda p: 0.004 * laces(p) + 0.006 * step(0.024, 0.018, p[:, 1]))

    def blade(self, node, hand, up, long, wide=0.034):
        """A long tapering blade of blue light from a slim hilt, its flat faces to the sides."""
        hand, up = T(*hand), T(*up) / length(T(*up))
        side = torch.linalg.cross(up, T(0, 0, 1))
        side = side / length(side)
        axes = torch.stack([side, up, torch.linalg.cross(side, up)], 1)
        f = lambda p: (p - hand) @ axes

        def light(p):
            q = f(p)
            x, y, z = q[:, 0].abs(), q[:, 1], q[:, 2].abs()
            half = wide * (1 - ((y - 0.10) / (long - 0.10)).clamp(0, 1) ** 1.6) + 0.0015
            return torch.stack([x - half, (z * 2.4 + x - half) * 0.38, 0.085 - y, y - long], 1).amax(1) * 0.9

        def glow(c):
            q = f(c.p)
            shine(c, BLUE)
            half = wide * (1 - ((q[:, 1] - 0.10) / (long - 0.10)).clamp(0, 1) ** 1.6)
            hot = torch.maximum(step(0.30, 0.10, q[:, 0].abs() / half.clamp(min=0.002)), bump(q[:, 0].abs() / half.clamp(min=0.002) - 0.62, 0.07) * 0.8)
            c.glow = mix(BLUE.expand(len(c.p), 3) * 0.85, hexa("e4f5ff").expand(len(c.p), 3), hot)
        self.m.part(node, "Main", light, glow, 80, grid=130)
        self.suit(node, [[tuple((hand - up * 0.105).tolist()) + (0.0145,), tuple((hand + up * 0.060).tolist()) + (0.0145,)]], 40, rib=0.014)
        self.plate(node, lambda p: f(p) - T(0, 0.072, 0), (0.058, 0.016, 0.020), 0.012, tris=50, colour=GUN, groove=0)
        for s in (1, -1):
            self.plate(node, lambda p, s=s: turned(f(p), (s * 0.044, 0.100, 0), rz=-s * 14), (0.010, 0.034, 0.013), 0.008, (0.10, 0), tris=30, colour=PLATE, groove=0)
        self.plate(node, lambda p: f(p) + T(0, 0.112, 0), (0.019, 0.013, 0.019), 0.010, tris=26, colour=GUN, groove=0)


def at_region(place, centre, half):
    """Negative inside a box in the frame of a plate."""
    return lambda p: ((place(p) - T(*centre)).abs() - T(*half)).amax(1)


@sculpture
def human_vanguard(m):
    """The line soldier: a bareheaded, caped swordsman in light plate over fatigues, with a long blade of blue light."""
    m.scale = 0.96, 1.01, 0.94  # an athlete: long legs, broad shoulders over a narrow waist
    k = Power(m)
    k.torso()
    man = FAIR, hexa("5a3d24"), False
    k.head(man)
    k.locks(man[1])
    k.scarf()
    m.node("ArmL", (0, 1.15, -0.30))
    m.node("ArmR", (0, 1.15, 0.30))
    for node, s, elbow, hand in (("ArmL", -1, (-0.050, 0.910, -0.390), (0.060, 0.715, -0.385)), ("ArmR", 1, (-0.045, 0.910, 0.395), (0.170, 0.780, 0.400))):
        k.shoulder("Body", s)
        k.arm(node, s, elbow, hand)
    # A knight's cape in the team's colour, with a pale hem (the game tints this material, so gold would turn green)
    cape = drape(1.235, 0.230, (0.200, 0.350), (-0.245, -0.440), 0.12, 8, 0.024, lambda u: 0.03 * u.abs(), cols=12)
    m.hang("Loose_Cape_1", cape.pivot)
    m.part("Loose_Cape_1", "Team", cape.shape, lambda c: (cloth(c, TEAM, 0.7), over(c, step(0.340, 0.334, c.p[:, 1]), cloth, hexa("ffffff"))), 0, sway=cape.sway, sheet=cape.sheet)
    k.blade("ArmR", (0.212, 0.756, 0.400), (0.87, 0.48, -0.06), 1.00, 0.042)  # rises out of the fist, never in line with the forearm
    k.leg("LegL", -1, (0.075, 0.450, -0.155), (0.030, -0.185))
    k.leg("LegR", 1, (0.020, 0.450, 0.160), (-0.065, 0.195))
    k.figure(shoulders=1.10, waist=0.84, hips=0.92, legs=1.07)
