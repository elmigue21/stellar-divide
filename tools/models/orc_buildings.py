"""Orc buildings: wreckage, hide and the bones of something enormous, on ground soaked in blood.

Laid out small, with a footprint about 0.94 wide; m.scale makes them full size."""
from math import cos, pi, radians, sin

import torch

from .orc_gorefang import RED, TEAM, flesh, muscle, old_bone, rag
from .orc_units import Horde, at, hot, orc_stomper, scrap_iron
from .sculpt import (Placed, T, along, block, bloody, bump, cylinder, ellipsoid, hanging, hexa, length, mix, noise, over, rust,
                     sculpture, shine, smax, smin, spline, step, tubes, turned, weathered)

MUD = hexa("5a4632")


def blood(c):
    """A deep pool with a skin on it."""
    c.albedo = mix(hexa("4a0805").expand(len(c.p), 3), hexa("a3140c").expand(len(c.p), 3), noise(c.p, 16, 3))
    c.rough = torch.full((len(c.p),), 0.08)


class Camp(Horde):
    def __init__(self, m, scale, half):
        super().__init__(m)
        m.scale = scale, scale, scale
        m.reach = 1.2
        self.half = half

    def ground(self, high=0.045, hole=0.0, gore=0.30):
        """Trampled mud with iron sheets and bones pressed into it."""
        h = self.half
        sheet = lambda p: step(0.50, 0.53, noise(p * T(1, 0, 1), 7)) * step(0.4, 0.8, 1 - bump((p[:, 0] + 0.3 * p[:, 2]) % 0.16 - 0.08, 0.008))

        def shape(p):
            slab = block(p - T(0, high / 2, 0), (h, high / 2, h), 0.016, (0.2, 0.2))
            corner = (p[:, 0].abs() + p[:, 2].abs() - 2 * h + 0.13) * 0.7071
            d = smax(slab, corner + 0.02 * torch.sin(p[:, 0] * 40), 0.006)
            return smax(d, hole - length(p[:, [0, 2]]) - 0.015 * torch.sin(torch.atan2(p[:, 2], p[:, 0]) * 7), 0.008) if hole else d

        def paint(c):
            c.albedo = MUD * (0.45 + 0.85 * noise(c.p, 22, 4))[:, None]
            c.rough = torch.full((len(c.p),), 0.95)
            over(c, sheet(c.p), scrap_iron)
            bloody(c, torch.full((len(c.p),), gore))
        self.m.part("Body", "Main", shape, paint, 170, lambda p: 0.012 * noise(p, 16, 4) + 0.006 * sheet(p))

    def tusk(self, points, tris=90, gore=0.28):
        self.m.part("Body", "Main", tubes([spline(points)]), old_bone(gore), tris, lambda p: 0.005 * noise(p * T(1, 0.35, 1), 34, 3))

    def giant_skull(self, centre, size, yaw=0.0, jaw=True, eyes=RED, tris=420):
        """The skull of a beast as big as a house; its open mouth is a door."""
        q_ = lambda p: turned(p, centre, 0, yaw, 0) / size
        dome = tubes([[(-0.05, 0.62, 0, 0.27), (0.10, 0.60, 0, 0.24)], [(0.12, 0.46, 0.14, 0.13), (0.28, 0.38, 0.12, 0.09)], [(0.12, 0.46, -0.14, 0.13), (0.28, 0.38, -0.12, 0.09)],
                      [(0.20, 0.68, 0.19, 0.065), (0.27, 0.64, 0.05, 0.060)], [(0.20, 0.68, -0.19, 0.065), (0.27, 0.64, -0.05, 0.060)], [(0.0, 0.45, 0.24, 0.07), (0.16, 0.44, 0.23, 0.06)], [(0.0, 0.45, -0.24, 0.07), (0.16, 0.44, -0.23, 0.06)]], 0.05)
        holes = lambda q: torch.minimum(length((torch.stack([q[:, 0] - 0.28, q[:, 1] - 0.565, q[:, 2].abs() - 0.115], 1)) * T(0.7, 1.1, 1)) - 0.078, length(torch.stack([q[:, 0] * 0.4 - 0.13, q[:, 1] - 0.45, q[:, 2] * 1.4], 1)) - 0.045)
        mouth = lambda q: torch.maximum(torch.maximum(q[:, 2].abs() - 0.165, q[:, 1] - 0.335), 0.02 - q[:, 0])

        def paint(c):
            q = q_(c.p)
            old_bone(0.26)(c)
            crack = bump(noise(c.p, 9, 2) - 0.5, 0.012)
            c.albedo = c.albedo * (1 - 0.55 * crack)[:, None]
            inside = step(0.012, -0.004, torch.minimum(holes(q), mouth(q)))
            c.albedo = mix(c.albedo, hexa("1a0b06").expand(len(c.p), 3), inside)
            over(c, step(0.050, 0.040, length(torch.stack([q[:, 1] - 0.565, q[:, 2].abs() - 0.115], 1))) * (q[:, 0] > 0.12) * inside, hot, eyes)
        self.m.part("Body", "Main", lambda p: smax(smax(dome(q_(p)), -holes(q_(p)), 0.02), -mouth(q_(p)), 0.015) * size, paint, tris, lambda p: 0.007 * noise(p, 26, 3), 140, density=1.2)
        teeth = [[(0.335 - 0.35 * z * z * 4, 0.355, z, 0.026), (0.350 - 0.35 * z * z * 4, 0.265 + 0.03 * (k % 2), z, 0.003)] for k, z in enumerate((-0.15, -0.09, -0.03, 0.03, 0.09, 0.15))]
        f = tubes(teeth)
        self.m.part("Body", "Main", lambda p: f(q_(p)) * size, old_bone(0.45), 150)
        if jaw:
            low = tubes([spline([(0.0, 0.30, s * 0.25, 0.060), (0.10, 0.10, s * 0.245, 0.062), (0.30, 0.055, s * 0.19, 0.055), (0.43, 0.050, s * 0.05, 0.050)]) for s in (1, -1)] + [[(0.37, 0.07, s * 0.15, 0.036), (0.42, 0.21, s * 0.17, 0.022), (0.44, 0.33, s * 0.165, 0.003)] for s in (1, -1)], 0.02)
            self.m.part("Body", "Main", lambda p: low(q_(p)) * size, old_bone(0.36), 260, lambda p: 0.006 * noise(p, 30, 3))

    def tent(self, node, centre, half, high, tris=300):
        """Hides stretched over poles, in the clan's colour, stitched and sagging."""
        cx, y0, cz = centre
        hx, hz = half

        def shape(p):
            q = p - T(cx, y0, cz)
            t = (q[:, 1] / high).clamp(0, 1)
            a = torch.atan2(q[:, 2] / hz, q[:, 0] / hx)
            r = length(torch.stack([q[:, 0] / hx, q[:, 2] / hz], 1))
            wide = (1 - t) ** 1.35 * (0.92 + 0.08 * torch.cos(a * 7)) + 0.10
            return smax((r - wide) * min(hx, hz) * 0.62, torch.maximum(-q[:, 1], q[:, 1] - high), 0.006)

        def seam(p):
            q = p - T(cx, y0, cz)
            a = torch.atan2(q[:, 2] / hz, q[:, 0] / hx) * 7 / (2 * pi)
            side = ((a % 1) - 0.5).abs()
            return bump(side - 0.5 + 0.0, 0.03), bump(side - 0.47, 0.02) * step(0.3, 0.7, torch.sin(q[:, 1] * 170))

        def paint(c):
            rag(c, 0.24)
            line, stitch = seam(c.p)
            c.albedo = c.albedo * (0.72 + 0.45 * noise(c.p, 9, 3))[:, None]
            c.albedo = c.albedo * (1 - 0.55 * line)[:, None]
            c.albedo = mix(c.albedo, hexa("2a1c12").expand(len(c.p), 3), stitch)
        self.m.part(node, "Team", shape, paint, tris, lambda p: 0.012 * noise(p, 14, 3) + 0.006 * seam(p)[0], 130)

    def banner(self, x, z, high, yaw=0.0, wide=0.075, long=0.26):
        """A pole with a crossbar, a skull and a torn cloth."""
        self.m.part("Body", "Main", tubes([[(x, 0.02, z, 0.016), (x, high, z, 0.012)]]), rust, 40, lambda p: 0.005 * noise(p, 60, 2))
        f = at(x, high - 0.05, z, ry=yaw)
        self.m.part("Body", "Main", lambda p: tubes([[(0.0, 0.0, -wide * 1.25, 0.010), (0.0, 0.0, wide * 1.25, 0.010)]])(f(p)), old_bone(0.3), 40)
        name = "Loose_Banner_%d" % (1 + len(self.m.parents))
        self.m.hang(name, (x, high - 0.05, z))
        swing = hanging((0, -0.012, 0), (0, -long, 0), wide=2 * wide)
        self.m.part(name, "Team", lambda p: torch.stack([(f(p)[:, 0] - 0.010 - 0.008 * torch.sin(f(p)[:, 1] * 30 + f(p)[:, 2] * 30)).abs() - 0.007, f(p)[:, 2].abs() - wide, f(p)[:, 1] - 0.005, -long + 0.05 * torch.sin(f(p)[:, 2] * 90) - f(p)[:, 1]], 1).amax(1) * 0.8, lambda c: rag(c, 0.34), 70, sway=lambda p: swing(f(p)))
        self.skull((x, high + 0.015, z), yaw, 0, 0.62)

    def fence(self, spots, high=0.17):
        """Sharpened stakes leaning out."""
        for x, z in spots:
            out = T(x, z) / length(T(x, z))
            self.spikes("Body", [((x + dx, 0.03, z + dz), (x + dx + float(out[0]) * 0.035, high * k, z + dz + float(out[1]) * 0.035), 0.022) for dx, dz, k in ((0, 0, 1.0), (0.045 * abs(float(out[1])), 0.045 * abs(float(out[0])), 0.8))], 50, rust)

    def fire(self, x, y, z, r=0.05):
        self.m.part("Body", "Main", lambda p: smax(length(p - T(x, y, z)) - r, p[:, 1] - y - 0.2 * r, 0.004), scrap_iron, 50)
        self.m.part("Body", "Main", tubes([[(x + 0.5 * r * cos(a), y, z + 0.5 * r * sin(a), 0.5 * r), (x + 0.2 * r * cos(a), y + r * 1.7, z + 0.2 * r * sin(a), 0.002)] for a in (0.3, 2.4, 4.5)]), hot, 60)


def ring_spots(r, count, skip=lambda a: False, start=0.0):
    return [(r * cos(a), r * sin(a)) for a in (start + 2 * pi * k / count for k in range(count)) if not skip((a + pi) % (2 * pi) - pi)]


@sculpture
def orc_warlords_landing(m):
    """The hull that brought them, nose down in the mud, with a dragon's skull for a gate."""
    o = Camp(m, 4.0, 0.475)
    o.ground(0.05)
    # Hull
    hull = lambda p: turned(p, (-0.112, 0.330, 0), rz=-14)

    def ribs(q):
        return bump(q[:, 0] % 0.155 - 0.0775, 0.010)

    def body(p):
        q = hull(p)
        r = length(q[:, 1:] * T(1, 0.92))
        return smax(smax(r - 0.245 - 0.10 * (0.25 - q[:, 0].clamp(-0.4, 0.25)), q[:, 0].abs() - 0.305, 0.03), 0.03 - p[:, 1], 0.004) * 0.92

    def painted(c):
        q = hull(c.p)
        weathered(c, TEAM, 1.4, "5b2d14")
        c.albedo = mix(c.albedo, hexa("7d4a2c").expand(len(c.p), 3), step(0.60, 0.70, noise(c.p, 8, 4)) * 0.85)
        c.albedo = c.albedo * (1 - 0.5 * bump(torch.atan2(q[:, 2], q[:, 1]) * 5 / pi % 1 - 0.5, 0.02))[:, None]
        over(c, ribs(q), rust)
        bloody(c, torch.full((len(c.p),), 0.24))
    m.part("Body", "Team", body, painted, 420, lambda p: 0.010 * ribs(hull(p)) + 0.010 * noise(p, 12, 3), 140)
    for s in (1, -1):
        o.pipe("Body", (-0.455, 0.470, s * 0.130), (-0.30, 0.43, s * 0.13), 0.092, 0.76, tris=130)
        o.plate("Body", at(-0.24, 0.420, s * 0.340, rx=s * 32), (0.130, 0.018, 0.105), 0.012, (0, 0), True, tris=70)
        o.tusk([(0.10, 0.05, s * 0.36, 0.050), (0.14, 0.30, s * 0.42, 0.045), (0.17, 0.52, s * 0.37, 0.030), (0.22, 0.70, s * 0.25, 0.003)], 110)
        o.tusk([(-0.32, 0.05, s * 0.38, 0.045), (-0.33, 0.26, s * 0.43, 0.040), (-0.31, 0.47, s * 0.38, 0.026), (-0.27, 0.62, s * 0.28, 0.003)], 100)
        o.banner(0.385, s * 0.330, 0.50)
        o.fire(0.430, 0.085, s * 0.200, 0.036)
        o.plate("Body", at(0.04, 0.150, s * 0.355, rx=-s * 10), (0.140, 0.110, 0.020), 0.014, tris=70)
    o.giant_skull((0.135, 0.02, 0), 0.66)
    o.tusk([(0.12, 0.50, 0.11, 0.045), (0.06, 0.60, 0.21, 0.036), (0.12, 0.72, 0.27, 0.022), (0.22, 0.79, 0.25, 0.003)], 90)
    o.tusk([(0.12, 0.50, -0.11, 0.045), (0.06, 0.60, -0.21, 0.036), (0.12, 0.72, -0.27, 0.022), (0.22, 0.79, -0.25, 0.003)], 90)
    m.part("Body", "Main", lambda p: block(p - T(0.36, 0.054, 0), (0.10, 0.010, 0.085), 0.006), lambda c: blood(c), 40)
    # Crow's nest
    o.plate("Body", at(-0.17, 0.640, 0, rz=0), (0.080, 0.022, 0.080), 0.012, tris=50)
    o.pipe("Body", (0.10, 0.76, 0), (-0.20, 0.70, 0), 0.034, tris=90)
    o.spikes("Body", [((-0.17 + 0.07 * a, 0.65, 0.07 * b), (-0.17 + 0.12 * a, 0.76, 0.12 * b), 0.018) for a in (1, -1) for b in (1, -1)], 80, rust)
    o.fence([(-0.43, 0.13), (-0.43, -0.13), (-0.12, 0.42), (-0.12, -0.42)])


@sculpture
def orc_scrap_harvester(m):
    """Toothed wheels on a gallows chew the ground open."""
    o = Camp(m, 3.0, 0.4667)
    o.ground(0.055, hole=0.235)
    o.plate("Body", at(0, 0.010, 0), (0.25, 0.010, 0.25), 0.004, tris=36, torn=0)
    for x, z, h, r, rx, rz in ((0.13, 0.10, 0.17, 0.045, 14, -14), (0.12, -0.12, 0.14, 0.040, -16, -12), (-0.11, 0.13, 0.13, 0.038, 20, 6), (-0.12, -0.11, 0.15, 0.040, -12, 8)):
        gem = at(x, 0, z, rx, 0, rz)

        def shard(p, gem=gem, h=h, r=r):
            q = gem(p)
            side = torch.maximum(q[:, 0].abs(), q[:, 0].abs() * 0.5 + q[:, 2].abs() * 0.866)
            return smax(side - r, (side + (q[:, 1] - h) * 0.45) * 0.91, 0.002)
        m.part("Body", "Main", shard, lambda c, gem=gem, h=h: (shine(c, hexa("6fd8ff")), setattr(c, "glow", hexa("6fd8ff") * (0.25 + 0.55 * step(0, h, gem(c.p)[:, 1]) + 0.15 * noise(c.p, 60))[:, None])), 50)
    for s in (1, -1):
        for x in (0.30, -0.30):
            leg = along((x * 0.25, 0.60, s * 0.200), (x, 0.04, s * 0.315), (1, 0, 0))
            o.plate("Body", leg, (0.030, 0.295, 0.026), 0.010, tris=70)
        o.plate("Body", at(0, 0.590, s * 0.200), (0.130, 0.040, 0.034), 0.016, team=True, tris=60)
    o.saw("Body", at(0.0, 0.335, 0.055), 0.250, 0.022, 16, 300)
    o.saw("Body", at(0.03, 0.345, -0.060, rz=14), 0.225, 0.020, 14, 280)
    m.part("Body", "Main", lambda p: cylinder(p, (0.0, 0.345, 0), (0, 0, 1), 0.036, 0.235, 0.006), rust, 70)
    for s in (1, -1):
        o.plate("Body", at(0.0, 0.440, s * 0.205), (0.034, 0.140, 0.020), 0.010, tris=50)
    # Engine shed and the haul
    o.plate("Body", at(-0.385, 0.165, 0), (0.070, 0.125, 0.215), 0.02, (0.1, 0.05), True, tris=100, lamp=lambda q: step(0.045, 0.040, (q[:, 1] + 0.01).abs()) * step(0.12, 0.115, q[:, 2].abs()) * step(-0.2, 0.2, torch.sin(q[:, 2] * 110)) * (q[:, 0].abs() > 0.03))
    o.plate("Body", at(-0.372, 0.310, 0, rz=8), (0.090, 0.018, 0.235), 0.012, (0, 0), True, tris=70)
    for z, h in ((0.13, 0.60), (0.05, 0.53)):
        o.pipe("Body", (-0.400, h, z), (-0.385, 0.27, z), 0.032, tris=90)
    o.skull((-0.325, 0.350, -0.10), 0, 0, 1.0)
    o.plate("Body", at(0.385, 0.105, 0), (0.062, 0.055, 0.150), 0.016, (-0.3, -0.1), True, tris=70)
    f = tubes([[(0.385, 0.155, -0.09, 0.050), (0.385, 0.165, 0.0, 0.058)], [(0.385, 0.165, 0.0, 0.058), (0.385, 0.150, 0.09, 0.050)]])
    m.part("Body", "Main", f, lambda c: (rust(c), over(c, step(0.60, 0.68, noise(c.p, 26, 2)), shine, hexa("6fd8ff"))), 130, lambda p: 0.026 * noise(p, 34, 3))
    o.fence([(0.10, 0.41), (-0.20, 0.40), (0.10, -0.41), (-0.20, -0.40)], 0.14)


@sculpture
def orc_bloodpit(m):
    """Where they are made: a pool, a ring of ribs, and what hangs over it."""
    o = Camp(m, 3.0, 0.4667)
    o.ground(0.05, hole=0.20, gore=0.45)
    ring = lambda p: length(p[:, [0, 2]])
    m.part("Body", "Main", lambda p: smax((ring(p) - 0.265).abs() - 0.050, (p[:, 1] - 0.075).abs() - 0.045, 0.016) + 0.012 * torch.sin(torch.atan2(p[:, 2], p[:, 0]) * 13), lambda c: (setattr(c, "albedo", hexa("7d756a") * (0.45 + 0.75 * noise(c.p, 24, 4))[:, None]), setattr(c, "rough", torch.full((len(c.p),), 0.95)), bloody(c, 0.38 + 0.5 * step(0.27, 0.22, ring(c.p)))), 340, lambda p: 0.012 * noise(p, 22, 3), 130)
    ripple = lambda p: torch.sin(ring(p) * 120 + 5 * noise(p, 9, 2))
    m.part("Body", "Main", lambda p: smax(ring(p) - 0.235, (p[:, 1] - 0.060).abs() - 0.012, 0.003), lambda c: (blood(c), over(c, step(0.62, 0.74, noise(c.p, 15, 3)) * 0.6, shine, RED * 0.6)), 100, lambda p: 0.004 * ripple(p), density=1.2)
    for k in range(8):
        a = 2 * pi * (k + 0.5) / 8
        x, z = cos(a), sin(a)
        if k in (0, 7):  # the way in
            continue
        o.tusk([(0.36 * x, 0.04, 0.36 * z, 0.040), (0.405 * x, 0.23, 0.405 * z, 0.036), (0.345 * x, 0.42, 0.345 * z, 0.026), (0.20 * x, 0.54, 0.20 * z, 0.003)], 90, 0.36)
    # The brute being grown
    grown = tubes([spline([(0.02, 0.05, 0, 0.09), (0.0, 0.18, 0, 0.088), (0.03, 0.27, 0, 0.070)]), [(0.09, 0.315, 0, 0.056), (0.12, 0.305, 0, 0.050)], [(0.01, 0.245, 0.02, 0.07), (0.0, 0.235, 0.125, 0.058)], [(0.01, 0.245, -0.02, 0.07), (0.0, 0.235, -0.125, 0.058)], [(0.0, 0.235, 0.125, 0.056), (0.09, 0.12, 0.165, 0.044), (0.19, 0.095, 0.15, 0.036)], [(0.0, 0.235, -0.125, 0.056), (0.09, 0.12, -0.165, 0.044), (0.19, 0.095, -0.15, 0.036)]], 0.03)
    m.part("Body", "Main", grown, lambda c: (flesh(c, 0.62), over(c, step(0.013, 0.009, length(torch.stack([c.p[:, 1] - 0.322, c.p[:, 2].abs() - 0.024], 1))) * (c.p[:, 0] > 0.14), shine, RED)), 420, muscle, 140, density=1.2)
    # Hide awning behind, banners at the way in
    o.plate("Body", at(-0.385, 0.120, 0), (0.060, 0.080, 0.230), 0.02, tris=70, gore=0.4)
    for s in (1, -1):
        sheet = at(-0.30, 0.565, s * 0.155, rx=s * 18, rz=-22)
        m.part("Body", "Team", lambda p, f=sheet: smax(block(f(p) + T(0, 0.02, 0) * torch.sin(f(p)[:, :1] * 14), (0.165, 0.010, 0.165), 0.004), -9 * torch.ones(len(p)), 0.001), lambda c: rag(c, 0.30), 130, lambda p: 0.008 * noise(p, 20, 3))
        o.banner(0.395, s * 0.225, 0.42, long=0.24)
        m.part("Body", "Team", lambda p, s=s: smax((ring(p) - 0.265).abs() - 0.058, torch.maximum(p[:, 1] - 0.132, 0.085 - p[:, 1]), 0.006) + (torch.sin(torch.atan2(p[:, 2], p[:, 0]) * 8) < 0.2) * 0.05 + (p[:, 2] * s < 0.02) * 0.05, lambda c: rag(c, 0.42), 130)
        o.fire(0.300, 0.105, s * 0.350, 0.044)
    o.skull((-0.330, 0.255, 0.10), 0, 0, 1.2)
    o.skull((-0.330, 0.255, -0.08), 12, 0, 1.0)
    chain = tubes([[(-0.10, 0.66, 0, 0.016), (0.0, 0.62, 0, 0.016)], [(0.0, 0.62, 0, 0.014), (0.0, 0.34, 0, 0.014)]])
    m.hang("Loose_Chain_1", (0, 0.62, 0))
    m.part("Loose_Chain_1", "Main", chain, rust, 80, lambda p: 0.007 * torch.sin(p[:, 1] * 170), sway=hanging((0, 0.62, 0), (0, 0.33, 0), wide=0.04))
    o.tusk([(-0.42, 0.10, 0, 0.040), (-0.40, 0.42, 0, 0.036), (-0.26, 0.64, 0, 0.028), (-0.06, 0.67, 0, 0.012)], 110)


@sculpture
def orc_ravagers_den(m):
    """A tent of hides over a ribcage. The front half of the beast is the door."""
    o = Camp(m, 3.0, 0.4667)
    o.ground()
    o.tent("Body", (-0.10, 0.03, 0), (0.345, 0.385), 0.60, 420)
    o.giant_skull((0.145, 0.02, 0), 0.60)
    for k, x in enumerate((-0.33, -0.18, -0.03, 0.12)):
        for s in (1, -1):
            w = 0.400 - 0.05 * (k == 0)
            o.tusk([(x, 0.03, s * w, 0.030), (x, 0.24, s * (w - 0.035), 0.030), (x, 0.44, s * 0.185, 0.024), (x + 0.01, 0.56, s * 0.045, 0.014)], 90)
    o.tusk([(-0.40, 0.42, 0, 0.030), (-0.20, 0.590, 0, 0.040), (0.0, 0.585, 0, 0.040), (0.16, 0.48, 0, 0.034)], 100)
    o.spikes("Body", [((x, y, 0), (x - 0.03, y + 0.12, 0), 0.032) for x, y in ((-0.26, 0.56), (-0.13, 0.60), (0.0, 0.585))], 80)
    for s in (1, -1):
        o.tusk([(0.12, 0.44, s * 0.13, 0.036), (0.13, 0.50, s * 0.24, 0.030), (0.20, 0.58, s * 0.29, 0.018), (0.28, 0.62, s * 0.26, 0.002)], 80)
        o.fire(0.405, 0.085, s * 0.260, 0.044)
        o.banner(0.27, s * 0.365, 0.44, long=0.22)
        o.plate("Body", at(-0.05, 0.110, s * 0.425, rx=-s * 12), (0.150, 0.065, 0.014), 0.010, team=True, tris=50)
    o.saw("Body", at(-0.24, 0.130, 0.430, rx=-14), 0.085, 0.010, 12, 130)
    o.skull((0.405, 0.095, 0.0), 0, 0, 0.8)


@sculpture
def orc_warboss_foundry(m):
    """Everything they find goes in at the top; guns come out of the mouth."""
    o = Camp(m, 3.0, 0.4667)
    o.ground()
    o.plate("Body", at(-0.10, 0.215, 0), (0.270, 0.180, 0.290), 0.05, (0.16, 0.14), True, tris=170)
    # A furnace with a face
    front = at(0.185, 0.225, 0, rz=8)
    maw = lambda q: step(0.092, 0.086, (q[:, 1] + 0.045).abs()) * step(0.150, 0.144, q[:, 2].abs())
    slits = lambda q: step(0.020, 0.016, (q[:, 1] - 0.110 - 0.35 * (q[:, 2].abs() - 0.09)).abs()) * step(0.048, 0.043, (q[:, 2].abs() - 0.090).abs())
    o.plate("Body", front, (0.050, 0.185, 0.215), 0.03, (0.04, 0.10), tris=130, lamp=lambda q: (maw(q) + slits(q)).clamp(max=1) * (q[:, 0] > 0))
    for up in (1, -1):
        o.spikes("Body", [((0.250 if up < 0 else 0.232, 0.180 + up * 0.105, z), (0.262, 0.180 + up * 0.022, z), 0.026) for z in (-0.12, -0.06, 0.0, 0.06, 0.12)], 130, scrap_iron)
    for s in (1, -1):
        o.tusk([(0.245, 0.08, s * 0.175, 0.034), (0.315, 0.16, s * 0.21, 0.030), (0.335, 0.27, s * 0.215, 0.018), (0.315, 0.35, s * 0.205, 0.002)], 80, 0.34)
        o.pipe("Body", (-0.31, 0.88 - 0.08 * (s > 0), s * 0.20), (-0.29, 0.10, s * 0.22), 0.072, rings=(0.97, 0.72, 0.45), tris=170)
        o.plate("Body", at(-0.03, 0.270, s * 0.300, rx=-s * 8), (0.130, 0.090, 0.020), 0.014, tris=60)
        o.fire(0.395, 0.090, s * 0.330, 0.046)
    # Crucible on top
    pot = lambda p: length(p[:, [0, 2]] - T(-0.08, 0))
    m.part("Body", "Main", lambda p: smax(smax(pot(p) - 0.150 - 0.10 * (p[:, 1] - 0.46), (p[:, 1] - 0.465).abs() - 0.085, 0.01), -smax(pot(p) - 0.120, 0.515 - p[:, 1], 0.003), 0.004), lambda c: (scrap_iron(c), over(c, step(0.124, 0.118, pot(c.p)) * (c.p[:, 1] > 0.48), hot, hexa("ffa030"))), 180, lambda p: 0.007 * noise(p, 20, 3))
    o.spikes("Body", [((-0.08 + 0.15 * cos(a), 0.53, 0.15 * sin(a)), (-0.08 + 0.205 * cos(a), 0.63, 0.205 * sin(a)), 0.022) for a in (k * pi / 3 + 0.3 for k in range(6))], 120, rust)
    # Slag, and a gun on the anvil
    m.part("Body", "Main", lambda p: block(p - T(0.345, 0.050, 0), (0.095, 0.012, 0.060), 0.008), hot, 40)
    o.pipe("Body", (0.18, 0.130, 0.405), (-0.22, 0.110, 0.400), 0.042, tris=100)
    o.pipe("Body", (0.16, 0.125, -0.405), (-0.22, 0.105, -0.400), 0.036, tris=90)
    o.plate("Body", at(-0.395, 0.130, 0), (0.045, 0.090, 0.140), 0.014, (0, 0), True, tris=60)


@sculpture
def orc_warcrusher_depot(m):
    """A garage with a war engine half out of it, roller first."""
    o = Camp(m, 3.0, 0.4667)
    o.ground()
    for s in (1, -1):
        o.plate("Body", at(-0.12, 0.215, s * 0.315, rx=s * 5), (0.285, 0.180, 0.026), 0.012, (0, 0), s > 0, tris=100)
        o.plate("Body", at(-0.12, 0.445, s * 0.170, rx=s * 22), (0.315, 0.016, 0.205), 0.010, (0, 0), True, tris=130)
        o.tusk([(0.175, 0.03, s * 0.325, 0.046), (0.20, 0.27, s * 0.375, 0.042), (0.20, 0.47, s * 0.28, 0.030), (0.21, 0.58, s * 0.13, 0.004)], 110)
        o.tusk([(-0.41, 0.03, s * 0.320, 0.036), (-0.42, 0.27, s * 0.365, 0.032), (-0.41, 0.45, s * 0.28, 0.024), (-0.40, 0.55, s * 0.13, 0.003)], 90)
    o.plate("Body", at(-0.395, 0.230, 0), (0.024, 0.195, 0.290), 0.012, tris=90)
    o.skull((0.225, 0.535, 0), 0, 0, 1.9)
    # War engine
    roller = lambda p: p - T(0.335, 0.155, 0)
    around = lambda q: torch.atan2(q[:, 1], q[:, 0])
    m.part("Body", "Main", lambda p: cylinder(roller(p), (0, 0, 0), (0, 0, 1), 0.098, 0.205, 0.010), lambda c: (rust(c), over(c, step(0.012, 0.008, (roller(c.p)[:, 2].abs() - 0.175).abs()), scrap_iron), bloody(c, torch.full((len(c.p),), 0.55))), 170, lambda p: 0.007 * noise(p, 26, 3))
    o.spikes("Body", [((0.335 + 0.09 * cos(a), 0.155 + 0.09 * sin(a), z + 0.025 * (k % 2)), (0.335 + 0.130 * cos(a), 0.155 + 0.130 * sin(a), z + 0.025 * (k % 2)), 0.022) for k, a in enumerate((-0.35, 0.45, 1.25, 2.05)) for z in (-0.15, -0.05, 0.05, 0.15)], 260, scrap_iron)
    for s in (1, -1):
        o.plate("Body", at(0.215, 0.180, s * 0.232, rz=-6), (0.155, 0.030, 0.020), 0.010, team=True, tris=50)
    o.plate("Body", at(0.075, 0.205, 0), (0.150, 0.110, 0.165), 0.03, (0.3, 0.1), True, tris=110, lamp=lambda q: step(0.024, 0.020, (q[:, 1] - 0.045).abs()) * step(0.095, 0.09, q[:, 2].abs()) * (q[:, 0] > 0.08))
    o.pipe("Body", (0.335, 0.375, 0), (0.05, 0.330, 0), 0.046, tris=120)
    for z in (0.09, -0.09):
        o.pipe("Body", (-0.10, 0.66, z), (-0.08, 0.20, z), 0.032, tris=80)
    for z, x in ((0.405, 0.12), (0.41, -0.13)):
        o.saw("Body", at(x, 0.135, z, rx=-12), 0.095, 0.012, 12, 130)
    o.fire(0.10, 0.085, -0.410, 0.044)
    o.fence([(-0.15, -0.43)], 0.15)


@sculpture
def orc_scrapworks(m):
    """A gallows for giants: a Stomper is being hammered together under it."""
    o = Camp(m, 4.0, 0.475)
    o.ground(0.05)
    for s in (1, -1):
        o.plate("Body", at(-0.16, 0.185, s * 0.350), (0.255, 0.140, 0.095), 0.026, (0.05, 0.15), s > 0, tris=120, lamp=lambda q: step(0.040, 0.036, (q[:, 1] - 0.02).abs()) * step(-0.1, 0.2, torch.sin(q[:, 0] * 75)) * step(0.20, 0.195, q[:, 0].abs()) * (q[:, 2].abs() > 0.05))
        o.plate("Body", at(-0.16, 0.355, s * 0.350, rx=-s * 14), (0.285, 0.018, 0.120), 0.010, (0, 0), True, tris=110)
        for x, h in ((-0.33, 0.70), (-0.22, 0.60)):
            o.pipe("Body", (x, h, s * 0.385), (x, 0.25, s * 0.375), 0.036, tris=90)
        o.tusk([(0.300, 0.03, s * 0.365, 0.052), (0.330, 0.32, s * 0.425, 0.048), (0.300, 0.62, s * 0.345, 0.036), (0.250, 0.82, s * 0.16, 0.012)], 130)
        o.banner(0.420, s * 0.270, 0.42, long=0.22)
        o.fire(0.430, 0.085, s * 0.130, 0.036)
    # Gantry
    o.plate("Body", at(0.18, 0.800, 0), (0.030, 0.034, 0.250), 0.014, team=True, tris=70)
    o.plate("Body", at(-0.09, 0.810, 0), (0.300, 0.026, 0.030), 0.012, tris=60)
    o.skull((0.225, 0.840, 0), 0, 0, 1.8)
    m.part("Body", "Main", tubes([[(0.04, 0.80, s * 0.10, 0.011), (0.055, 0.56, s * 0.115, 0.011)] for s in (1, -1)]), rust, 70, lambda p: 0.006 * torch.sin(p[:, 1] * 210))
    o.plate("Body", at(-0.390, 0.330, 0), (0.060, 0.290, 0.240), 0.026, (0.10, 0.06), True, tris=120, lamp=lambda q: step(0.10, 0.096, (q[:, 1] + 0.12).abs()) * step(0.15, 0.145, q[:, 2].abs()) * step(-0.2, 0.2, torch.sin(q[:, 2] * 90)) * (q[:, 0] > 0))
    o.spikes("Body", [((-0.39, 0.60, z), (-0.41, 0.76, z * 1.25), 0.034) for z in (-0.18, -0.06, 0.06, 0.18)], 100, rust)
    m.part("Body", "Main", lambda p: block(p - T(0.06, 0.056, 0), (0.25, 0.012, 0.180), 0.008), lambda c: (scrap_iron(c), bloody(c, torch.full((len(c.p),), 0.4))), 40)
    orc_stomper(Placed(m, lambda p: (p - T(0.065, 0.064, 0)) / 0.40, 0.40, "Body", 0.55, 1.2))


def mount(o, size=1.0):
    """The heap both towers stand on."""
    o.ground(0.05, gore=0.4)
    o.plate("Body", at(0, 0.165, 0), (0.205 * size, 0.125, 0.205 * size), 0.06, (0.25, 0.25), tris=120, gore=0.36)
    for s in (1, -1):
        o.plate("Body", at(0, 0.180, s * 0.215 * size, rx=-s * 14), (0.150 * size, 0.100, 0.018), 0.012, (0.2, 0), True, tris=60)
        o.plate("Body", at(s * 0.215 * size, 0.180, 0, rz=s * 14), (0.018, 0.100, 0.150 * size), 0.012, (0, 0.2), True, tris=60)
        for t in (1, -1):
            x, z = s * 0.275 * size, t * 0.275 * size
            o.tusk([(x, 0.03, z, 0.044), (x * 1.16, 0.17, z * 1.16, 0.040), (x * 1.10, 0.32, z * 1.10, 0.026), (x * 0.92, 0.42, z * 0.92, 0.003)], 90, 0.32)
    o.m.part("Body", "Main", lambda p: cylinder(p, (0, 0.300, 0), (0, 1, 0), 0.165 * size, 0.026, 0.006), rust, 70, lambda p: -0.006 * step(0.3, 0.7, torch.sin(torch.atan2(p[:, 2], p[:, 0]) * 26)))


@sculpture
def orc_skullbreaker_turret(m):
    """A cannon fired through the mouth of a dead monster."""
    o = Camp(m, 2.2, 0.409)
    mount(o)
    m.node("Turret", (0, 0.325, 0))
    o.plate("Turret", at(-0.07, 0.430, 0), (0.150, 0.100, 0.160), 0.03, (0.2, 0.2), True, tris=110)
    face = lambda p: (p - T(0.0, 0.225, 0)) / 0.52
    dome = tubes([[(-0.02, 0.66, 0, 0.25), (0.12, 0.62, 0, 0.22)], [(0.14, 0.50, 0.17, 0.12), (0.26, 0.44, 0.16, 0.09)], [(0.14, 0.50, -0.17, 0.12), (0.26, 0.44, -0.16, 0.09)], [(0.20, 0.70, 0.19, 0.065), (0.27, 0.66, 0.05, 0.060)], [(0.20, 0.70, -0.19, 0.065), (0.27, 0.66, -0.05, 0.060)]], 0.05)
    eyes = lambda q: length(torch.stack([(q[:, 0] - 0.28) * 0.7, q[:, 1] - 0.60, q[:, 2].abs() - 0.12], 1)) - 0.075
    m.part("Turret", "Main", lambda p: smax(dome(face(p)), -eyes(face(p)), 0.02) * 0.52, lambda c: (old_bone(0.28)(c), over(c, step(0.012, -0.004, eyes(face(c.p))), hot, RED)), 340, lambda p: 0.007 * noise(p, 26, 3), 130, density=1.2)
    o.pipe("Turret", (0.60, 0.445, 0), (-0.10, 0.415, 0), 0.090, 0.72, rings=(0.95, 0.68, 0.45), tris=260)
    jaw = tubes([spline([(-0.02, 0.40, s * 0.150, 0.034), (0.10, 0.335, s * 0.145, 0.034), (0.24, 0.330, s * 0.085, 0.030), (0.29, 0.335, 0.0, 0.028)]) for s in (1, -1)] + [[(0.24, 0.345, s * 0.10, 0.022), (0.27, 0.44, s * 0.125, 0.014), (0.27, 0.52, s * 0.125, 0.002)] for s in (1, -1)], 0.01)
    m.part("Turret", "Main", jaw, old_bone(0.42), 220, lambda p: 0.005 * noise(p, 34, 3))
    for s in (1, -1):
        m.part("Turret", "Main", tubes([spline([(0.0, 0.62, s * 0.10, 0.036), (-0.03, 0.68, s * 0.21, 0.032), (0.04, 0.77, s * 0.26, 0.020), (0.14, 0.82, s * 0.23, 0.002)])]), old_bone(0.24), 90, lambda p: 0.005 * torch.sin(p[:, 2] * 150))
    o.plate("Turret", at(0.0, 0.705, 0, rz=-6), (0.110, 0.022, 0.085), 0.016, (0.5, 0.5), True, tris=60)
    o.pipe("Turret", (-0.24, 0.66, 0.08), (-0.18, 0.42, 0.08), 0.030, tris=70)


@sculpture
def orc_skymauler_flak_tower(m):
    """Four guns lashed together and pointed at the sky."""
    o = Camp(m, 2.3, 0.387)
    mount(o, 0.94)
    m.node("Turret", (0, 0.325, 0))
    o.plate("Turret", at(-0.03, 0.395, 0), (0.140, 0.070, 0.115), 0.024, tris=80, lamp=lambda q: step(0.022, 0.018, q[:, 1].abs()) * step(0.075, 0.07, q[:, 2].abs()) * (q[:, 0] > 0.08))
    lean = radians(52)
    along_, over_ = T(cos(lean), sin(lean), 0), T(-sin(lean), cos(lean), 0)
    hub = T(-0.02, 0.520, 0)
    for s in (1, -1):
        o.plate("Turret", at(-0.02, 0.490, s * 0.135), (0.060, 0.120, 0.022), 0.016, tris=60)
        for v, z in ((0.050, 0.225), (-0.050, 0.225)):
            a, b = hub + along_ * 0.46 + over_ * v + T(0, 0, s * z), hub - along_ * 0.05 + over_ * v + T(0, 0, s * z)
            o.pipe("Turret", tuple(a.tolist()), tuple(b.tolist()), 0.036, 0.68, rings=(0.95, 0.55), tris=110)
        frame = lambda p, s=s: turned(p, tuple((hub + T(0, 0, s * 0.225)).tolist()), rz=52)
        o.plate("Turret", frame, (0.125, 0.105, 0.066), 0.024, team=True, tris=90)
        m.part("Turret", "Main", lambda p, f=frame, s=s: cylinder(f(p), (0.0, -0.075, s * 0.075), (0, 0, 1), 0.066, 0.026, 0.006), rust, 70, lambda p: 0.005 * noise(p, 30, 2))
    m.part("Turret", "Main", lambda p: cylinder(p, (-0.02, 0.520, 0), (0, 0, 1), 0.042, 0.170, 0.006), rust, 60)
    o.skull((0.055, 0.590, 0), 0, 0, 1.35, "Turret")
    o.plate("Turret", at(-0.13, 0.530, 0, rz=10), (0.022, 0.115, 0.115), 0.014, team=True, tris=60)
    o.spikes("Turret", [((-0.14, 0.63, z), (-0.19, 0.76, z * 1.4), 0.024) for z in (-0.08, 0, 0.08)], 80, rust)


@sculpture
def orc_drop_pod(m):
    """An iron tooth full of orcs, thrown at the ground."""
    m.scale = 2.05, 2.05, 2.05
    m.reach = 1.4
    o = Horde(m)
    around = lambda p: torch.atan2(p[:, 2], p[:, 0])
    ring = lambda p: length(p[:, [0, 2]])
    wide = lambda y: 0.215 + 0.045 * torch.sin((y - 0.20).clamp(0, 0.7) * pi / 0.7) - 0.5 * (y - 0.80).clamp(min=0) - 0.30 * (0.20 - y).clamp(min=0)
    six = lambda p: ring(p) * torch.cos((around(p) + pi / 8) % (pi / 4) - pi / 8)
    bands = lambda p: torch.maximum(step(0.022, 0.017, (p[:, 1] - 0.255).abs()), step(0.022, 0.017, (p[:, 1] - 0.745).abs()))


    def paint(c):
        weathered(c, TEAM, 1.5, "5b2d14")
        c.albedo = mix(c.albedo, hexa("1d1512").expand(len(c.p), 3), step(0.45, 0.10, c.p[:, 1] + 0.25 * noise(c.p, 9, 3)) * 0.8)
        over(c, bands(c.p), rust)
        bloody(c, torch.full((len(c.p),), 0.24))
    m.part("Body", "Team", lambda p: smax(six(p) - wide(p[:, 1]), (p[:, 1] - 0.49).abs() - 0.42, 0.012) * 0.9, paint, 420, lambda p: 0.010 * bands(p) + 0.007 * noise(p, 18, 3), 140)
    # Doors with something behind them
    for k in range(4):
        door = lambda p, k=k: turned(turned(p, (0, 0, 0), ry=90 * k), (0.252, 0.480, 0))
        o.plate("Body", door, (0.022, 0.165, 0.080), 0.016, tris=70, light=RED, lamp=lambda q: step(0.018, 0.014, (q[:, 1] - 0.070).abs()) * step(0.050, 0.046, q[:, 2].abs()) * (q[:, 0] > 0))
        fin = lambda p, k=k: turned(p, (0, 0, 0), ry=90 * k + 45)
        o.plate("Body", lambda p, f=fin: f(p) - T(0.265, 0.800, 0), (0.075, 0.120, 0.016), 0.012, (0, 0), True, tris=60)
        claw = tubes([spline([(0.205, 0.36, 0, 0.040), (0.310, 0.30, 0, 0.036), (0.355, 0.15, 0, 0.026), (0.335, 0.005, 0, 0.004)])])
        m.part("Body", "Main", lambda p, f=fin, g=claw: g(f(p)), old_bone(0.42), 80, lambda p: 0.005 * noise(p, 34, 3))
    o.spikes("Body", [((0.15 * cos(a), 0.10, 0.15 * sin(a)), (0.20 * cos(a), 0.0, 0.20 * sin(a)), 0.045) for a in (k * pi / 3 for k in range(6))], 130, scrap_iron)
    o.pipe("Body", (0, 1.00, 0), (0, 0.84, 0), 0.095, 0.76, tris=110)
    for k in range(3):
        a = k * 2 * pi / 3
        o.pipe("Body", (0.135 * cos(a), 0.97, 0.135 * sin(a)), (0.120 * cos(a), 0.80, 0.120 * sin(a)), 0.034, tris=60)
    o.skull((0.262, 0.700, 0), 0, 0, 1.0)
