"""Dwarves are short and stout: wider than they are tall, a braided beard to the belt, hammered black
iron with bronze bands and rivets, fur, and a forge burning inside."""
from math import cos, pi, sin

import torch

from .sculpt import (T, along, block, bump, cells, cloth, cylinder, drape, ellipsoid, eye, hair, hanging, hexa, leather, length, metal, mix, noise,
                     over, scatter, sculpture, shine, skin, smax, smin, spline, step, tubes, turned, weathered)

IRON, BRONZE, LEATHER, FUR = hexa("565c63"), hexa("c07a35"), hexa("5a3a22"), hexa("6e5238")
SKIN, BLUSH, BEARD, FIRE, TEAM = hexa("d69a78"), hexa("b0573f"), hexa("c4561c"), hexa("ff8a1e"), hexa("f0f0f0")


def dents(p, scale=42):
    """Hammer marks: shallow bowls with sharp ridges between."""
    first, second, _ = cells(p, scale)
    return 0.0024 * first.clamp(max=0.7) ** 2 - 0.0012 * noise(p, 90, 2)


def hammered(c, colour=IRON):
    first, second, tone = cells(c.p, 42)
    weathered(c, colour * (0.86 + 0.26 * tone)[:, None], 0.9, "9aa0a6")
    c.albedo = c.albedo * (0.94 + 0.10 * step(0.12, 0.0, second - first))[:, None]


def bronze(c):
    first, _, tone = cells(c.p, 60)
    metal(c, BRONZE, 0.8, 1.0)
    c.albedo = c.albedo * (0.80 + 0.30 * tone)[:, None]
    c.albedo = mix(c.albedo, hexa("3f7a68").expand(len(c.p), 3), step(0.55, 0.75, noise(c.p, 24, 3)) * step(0.6, 0.3, c.light) * 0.7)


def rivets(along_, across, gap, radius=0.011):
    return step(radius, radius * 0.65, length(torch.stack([along_ % gap - gap / 2, across], 1)))


def marks(u, v, size=0.034):
    """Rows of made-up angular signs: one upright, with up to two slanting strokes."""
    n = torch.floor(u / size)
    x, y = u - (n + 0.5) * size, v
    pick = scatter(n, n * 0 + 3)
    lean = torch.where(pick > 0.5, 1.0, -1.0)
    high = bump(y - 0.010 - lean * (x - 0.004), 0.0026) * (x > -0.001)
    low = bump(y + 0.010 + lean * (x + 0.004), 0.0026) * (x < 0.001) * (scatter(n, n * 0 + 9) > 0.35)
    return torch.maximum(torch.maximum(bump(x, 0.0026), high), low) * step(0.022, 0.020, y.abs()) * step(size * 0.36, size * 0.30, x.abs())


def barrel(p):
    return smin(ellipsoid(p, (0.02, 0.63, 0), (0.265, 0.25, 0.315)), ellipsoid(p, (-0.01, 0.82, 0), (0.215, 0.19, 0.315)), 0.08)


class Dwarf:
    """The parts dwarves are made of. The defaults are the Ironguard's."""

    def __init__(self, m):
        self.m = m

    def body(self, plate=IRON):
        # Barrel of a body in a hammered breastplate, with a forge grate in the belly

        def bands(p):
            """Bronze straps: how far inside the nearest one."""
            ring = 0.020 - (p[:, 1] - 0.745).abs()
            ribs = 0.018 - (p[:, 2].abs() - 0.165 - 0.10 * (p[:, 1] - 0.6)).abs()
            return torch.maximum(ring, ribs * (p[:, 1] > 0.5))

        def studs(p):
            around = torch.atan2(p[:, 2], p[:, 0]) * 0.29
            return torch.maximum(rivets(around, p[:, 1] - 0.745, 0.056), rivets(p[:, 1], p[:, 2].abs() - 0.165 - 0.10 * (p[:, 1] - 0.6), 0.056) * (p[:, 1] > 0.5))

        def body_paint(c):
            hammered(c, plate)
            over(c, step(0.0, 0.002, bands(c.p)), bronze)
            c.albedo = c.albedo * (1 + 0.35 * studs(c.p))[:, None]
        self.m.part("Body", "Main", barrel, body_paint, 480, lambda p: 0.007 * step(-0.001, 0.003, bands(p)) + 0.007 * studs(p) + dents(p) * (bands(p) < 0))

    def belt(self):
        # Belt with a great square buckle holding the forge glow
        belt = lambda p: smax(barrel(p) - 0.018, (p[:, 1] - 0.505).abs() - 0.042, 0.012)
        self.m.part("Body", "Main", belt, lambda c: leather(c, LEATHER), 260,
               lambda p: 0.004 * noise(p, 70, 2) + 0.004 * bump((p[:, 1] - 0.505).abs() - 0.034, 0.004))
        square = lambda p: torch.maximum((p[:, 1] - 0.505).abs(), p[:, 2].abs())

        def buckle_paint(c):
            bronze(c)
            hole = step(0.048, 0.044, square(c.p)) * (c.p[:, 0] > 0.29)
            bars = step(-0.2, 0.2, torch.sin(c.p[:, 2] * 240))
            over(c, hole * bars, shine, FIRE)
            c.glow = mix(c.glow, hexa("ffe08a").expand(len(c.p), 3), hole * bars * bump(square(c.p), 0.022))
        self.m.part("Body", "Main", lambda p: block(turned(p, (0.285, 0.505, 0)), (0.032, 0.075, 0.080), 0.024), buckle_paint, 90,
               lambda p: -0.012 * step(0.050, 0.046, square(p)) * step(-0.2, 0.2, torch.sin(p[:, 2] * 240)) * (p[:, 0] > 0.29) + dents(p, 60))

    def skirt(self):
        # Skirt of thick lames, Team cloth in front
        for s in (1, -1):
            for k, yaw in enumerate((38, 90, 142)):
                place = lambda p, a=-s * yaw: turned(turned(p, (0, 0.405, 0), ry=a), (0.268, 0, 0), rz=12)
                self.m.part("Body", "Main", lambda p, f=place: block(f(p), (0.018, 0.095, 0.092), 0.022, (0, -0.15)),
                       lambda c, f=place: (hammered(c), over(c, step(-0.062, -0.065, f(c.p)[:, 1]), bronze)), 60,
                       lambda p, f=place: dents(p) + 0.004 * step(-0.062, -0.065, f(p)[:, 1]) + 0.007 * rivets(f(p)[:, 2] + 0.021, f(p)[:, 1] - 0.070, 0.042))
        tabard = drape(0.486, 0.245, (0.080, 0.080), (-0.281, -0.322), 0.010, 5, 0.003, front=True, cols=4)
        self.m.hang("Loose_Tabard_1", tabard.pivot)
        self.m.part("Loose_Tabard_1", "Team", tabard.shape,
               lambda c: (cloth(c, TEAM), over(c, marks(c.p[:, 2] + 0.017, c.p[:, 1] - 0.345), cloth, TEAM * 0.35)), 0, lambda p: 0.003 * noise(p, 60, 2),
               sway=tabard.sway, sheet=tabard.sheet)

    def cloak(self, low=0.16, wide=0.33, back=-0.42, top=-0.285):
        hem = lambda u: 0.05 * u.abs() + 0.02 * torch.sin(u * 23)
        cloak = drape(0.98, low, (0.25, wide), (top, back), 0.10, 9, 0.022, hem)
        self.m.hang("Loose_Cape_1", cloak.pivot)
        self.m.part("Loose_Cape_1", "Team", cloak.shape,
               lambda c: (cloth(c, TEAM, 0.9), over(c, step(0.055, 0.05, (c.p[:, 1] - low - 0.17).abs()) * 0.8, cloth, TEAM * 0.55),
                          over(c, marks(c.p[:, 2], c.p[:, 1] - low - 0.17, 0.05), cloth, TEAM)), 0, sway=cloak.sway, sheet=cloak.sheet)

    def fur(self, colour=FUR, tris=620):
        # Shaggy fur over the shoulders
        tufts = []
        for ring, (y, r, drop) in enumerate(((0.995, 0.16, 0.10), (1.03, 0.10, 0.11))):
            for k in range(22 - 4 * ring):
                a = 2 * pi * k / (22 - 4 * ring) + ring * 0.2
                if abs(((a + pi) % (2 * pi)) - pi) < 0.75:
                    continue
                x, z, w = cos(a), sin(a), 0.030 + 0.006 * (k * 7 % 3)
                tufts.append([(x * r * 0.9 - 0.03, y, z * r * 1.35, w), (x * r * 1.45 - 0.03, y - drop * 0.35, z * r * 1.9, w * 0.95),
                              (x * r * 1.75 - 0.04, y - drop * (1.05 + 0.1 * (k % 3)), z * r * 2.15, 0.005)])
        fur = tubes(tufts, 0.012)
        self.m.part("Body", "Main", fur, lambda c: hair(c, colour, fur(c.p, True)[1]), tris, lambda p: 0.008 * noise(fur(p, True)[1], 150, 2), 130)

    def shoulders(self):
        # Shoulders: stepped slabs of iron with a painted top
        for s in (1, -1):
            place = lambda p, s=s: turned(p, (0.0, 0.925, s * 0.385), rx=-s * 16)
            side = lambda q, s=s: q[:, 2] * s
            self.m.part("Body", "Team", lambda p, f=place: block(f(p), (0.150, 0.085, 0.115), 0.05, (0.35, 0.2)),
                   lambda c, f=place, s=s: (hammered(c, TEAM), over(c, step(-0.040, -0.043, f(c.p)[:, 1]), hammered, TEAM * 0.6),
                                            over(c, marks(f(c.p)[:, 0] + 0.017, f(c.p)[:, 1] - 0.012) * (side(f(c.p)) > 0.05), hammered, TEAM * 0.28)), 170,
                   lambda p, f=place, s=s: dents(p) + 0.006 * step(-0.040, -0.043, f(p)[:, 1]) + 0.007 * rivets(f(p)[:, 0], f(p)[:, 1] + 0.062, 0.05)
                   - 0.005 * marks(f(p)[:, 0] + 0.017, f(p)[:, 1] - 0.012) * (side(f(p)) > 0.05))
            low = lambda p, s=s: turned(p, (0.0, 0.835, s * 0.415), rx=-s * 10)
            self.m.part("Body", "Main", lambda p, f=low: block(f(p), (0.125, 0.045, 0.085), 0.035, (-0.3, -0.2)), lambda c: hammered(c), 90,
                   lambda p, f=low: dents(p) + 0.007 * rivets(f(p)[:, 0], f(p)[:, 1] + 0.022, 0.05))

    def face(self, beard=BEARD, eyes=hexa("ffd27a")):
        # Head: ruddy face, great nose, bushy brows, banded helmet
        face = tubes([[(0.150, 1.055, 0, 0.022), (0.188, 1.020, 0, 0.032)], [(0.115, 1.01, 0.060, 0.045), (0.115, 1.01, -0.060, 0.045)]], 0.02)
        self.m.part("Body", "Main", lambda p: smin(ellipsoid(p, (0.03, 1.07, 0), (0.118, 0.125, 0.112)), face(p), 0.02),
               lambda c: skin(c, SKIN, BLUSH, 170), 200, density=1.4)
        for s in (1, -1):
            eye(self.m, (0.124, 1.062, s * 0.048), 0.0215, (1, -0.04, s * 0.10), eyes, lambda c: skin(c, SKIN * 0.72, BLUSH, 170), s, scowl=0.30, above=0.36, below=0.44)
        brows = tubes([[(0.150, 1.082, s * 0.018, 0.013), (0.142, 1.098, s * 0.060, 0.017), (0.100, 1.085, s * 0.105, 0.006)] for s in (1, -1)])
        self.m.part("Body", "Main", brows, lambda c: hair(c, beard, brows(c.p, True)[1]), 90, lambda p: 0.005 * noise(brows(p, True)[1], 220))

    def helmet(self, crest=True):
        def helm_bands(p):
            rim = 0.024 - (p[:, 1] - 1.118).abs()
            return torch.maximum(rim, torch.maximum(0.020 - p[:, 2].abs(), 0.013 - (p[:, 0] - 0.02).abs()) * (p[:, 1] > 1.1))
        helm = lambda p: smax(ellipsoid(p, (0.015, 1.095, 0), (0.150, 0.165, 0.142)), 1.092 - p[:, 1], 0.012)
        self.m.part("Body", "Main", helm, lambda c: (hammered(c, IRON * 1.15), over(c, step(0.0, 0.002, helm_bands(c.p)), bronze)), 300,
               lambda p: 0.007 * step(-0.001, 0.003, helm_bands(p)) + dents(p) * (helm_bands(p) < 0)
               + 0.006 * rivets(torch.atan2(p[:, 2], p[:, 0]) * 0.145, p[:, 1] - 1.118, 0.046), density=1.3)
        self.m.part("Body", "Main", lambda p: block(turned(p, (0.170, 1.075, 0), rz=8), (0.014, 0.060, 0.017), 0.012), bronze, 50)
        if crest:
            self.m.part("Body", "Team", lambda p: block(turned(p, (0.0, 1.262, 0), rz=0), (0.115, 0.034, 0.020), 0.014), lambda c: hammered(c, TEAM), 70, dents)
        for s in (1, -1):
            self.m.part("Body", "Main", lambda p, s=s: block(turned(p, (0.055, 1.030, s * 0.128), rx=s * 8), (0.052, 0.080, 0.016), 0.03, (0.15, 0)), lambda c: hammered(c, IRON * 1.15), 60, dents)

    def beard(self, colour=BEARD, tris=700):
        # The beard: thick locks, three braids with bronze rings
        locks = []
        for k in range(15):
            a = (k - 7) / 7
            locks.append(spline([(0.118 - 0.05 * a * a, 1.005 - 0.01 * abs(a), a * 0.105, 0.034), (0.205 - 0.075 * a * a, 0.905, a * 0.155, 0.041),
                                 (0.268 - 0.075 * a * a, 0.78, a * 0.150 + 0.010 * (-1) ** k, 0.036), (0.300 - 0.06 * a * a, 0.665 + 0.07 * abs(a), a * 0.105, 0.007)], 3))
        for s in (1, -1):
            locks.append(spline([(0.185, 0.985, s * 0.012, 0.016), (0.200, 0.965, s * 0.075, 0.021), (0.165, 0.90, s * 0.135, 0.015), (0.175, 0.85, s * 0.160, 0.004)]))
        braids = []
        for z, low in ((0, 0.50), (0.105, 0.60), (-0.105, 0.60)):
            for o in range(3):
                braids.append([(0.302 - 0.3 * abs(z) + 0.0095 * t + 0.013 * cos(2 * t + o * 2.094 * 2), 0.74 - (0.74 - low) * t / 7, z + 0.017 * sin(t + o * 2.094), 0.0175 - 0.0008 * t) for t in [i * 0.5 for i in range(15)]])
        beard = tubes(locks + braids, 0.008)
        # It is rooted in the face down to the chin, and swings from there
        swing = hanging((0.215, 0.90, 0), (0.340, 0.50, 0), wide=0.30)
        self.m.hang("Loose_Beard_1", (0.215, 0.90, 0))
        self.m.part("Loose_Beard_1", "Main", beard, lambda c: hair(c, colour, beard(c.p, True)[1]), tris, lambda p: 0.006 * noise(beard(p, True)[1], 190, 2), 150, 1.15, swing)
        for z, y in ((0, 0.515), (0.105, 0.615), (-0.105, 0.615)):
            self.m.part("Loose_Beard_1", "Main", lambda p, z=z, y=y: cylinder(p, (0.366 - 0.3 * abs(z), y, z), (0, 1, 0), 0.031, 0.017, 0.008), bronze, 60, sway=swing)

    def arm(self, node, s, elbow, hand, pivot=True):
        shoulder = (0, 0.92, s * 0.36)
        if pivot:
            self.m.node(node, shoulder)
        sleeve = tubes([[(*shoulder, 0.090), (*elbow, 0.080)], [(*elbow, 0.080), (*hand, 0.060)]], 0.02)
        links = lambda p: torch.sin(p[:, 1] * 230) * torch.sin((p[:, 0] + p[:, 2]) * 230)
        self.m.part(node, "Main", sleeve, lambda c: (metal(c, IRON * 0.85, 0.6, 0.8), setattr(c, "albedo", c.albedo * (0.70 + 0.45 * links(c.p))[:, None])), 170, lambda p: 0.004 * links(p))
        fore = along(elbow, hand)
        self.m.part(node, "Main", lambda p: block(fore(p), (0.088, 0.085, 0.088), 0.036, (0.12, 0.12)),
               lambda c: (hammered(c), over(c, step(0.050, 0.054, fore(c.p)[:, 1].abs()), bronze)), 120,
               lambda p: dents(p) + 0.005 * step(0.050, 0.054, fore(p)[:, 1].abs()))
        self.m.part(node, "Main", lambda p: block(turned(p, (hand[0] + 0.02, hand[1], hand[2])), (0.062, 0.058, 0.058), 0.03), lambda c: leather(c, LEATHER * 0.9), 90,
               lambda p: -0.008 * bump((p[:, 2] - hand[2]) % 0.028 - 0.014, 0.004) * (p[:, 0] > hand[0] + 0.02))

    def shield(self, node):
        # Door of a shield: iron frame, painted boards
        front = lambda p: turned(p, (0.325, 0.60, -0.415), 0, 12, 6)
        edge = lambda q: torch.stack([q[:, 1].abs() - 0.315, q[:, 2].abs() - 0.205, (q[:, 1].abs() + q[:, 2].abs() - 0.445) * 0.72], 1).amax(1)
        boards = lambda q: bump(q[:, 2] % 0.082 - 0.041, 0.004)
        frame_ = lambda q: torch.maximum(step(-0.044, -0.040, edge(q)), step(0.026, 0.022, q[:, 1].abs()))
        outer = lambda q: step(0.0, 0.01, q[:, 0] + 1.1 * q[:, 2] ** 2)

        def shield_paint(c):
            q = front(c.p)
            weathered(c, TEAM * (0.80 + 0.20 * noise(c.p * T(1, 0.08, 1), 120, 2) + 0.10 * scatter(torch.floor(q[:, 2] / 0.082)))[:, None], 0.9, "5a4632")
            c.albedo = c.albedo * (1 - 0.7 * boards(q))[:, None]
            over(c, frame_(q), hammered, TEAM * 0.42)
        self.m.part(node, "Team", lambda p: smax((front(p)[:, 0] + 1.1 * front(p)[:, 2] ** 2).abs() - 0.021, edge(front(p)), 0.008) * 0.9, shield_paint, 200,
               lambda p: 0.009 * frame_(front(p)) * outer(front(p)) - 0.006 * boards(front(p)) * (1 - frame_(front(p))) + dents(p) * frame_(front(p))
               + 0.007 * outer(front(p)) * torch.maximum(rivets(front(p)[:, 2], front(p)[:, 1].abs() - 0.295, 0.06), rivets(front(p)[:, 1], front(p)[:, 2].abs() - 0.185, 0.06)))
        self.m.part(node, "Main", lambda p: smin(ellipsoid(front(p), (0.012, 0, 0), (0.055, 0.082, 0.082)), cylinder(front(p), (0.02, 0, 0), (1, 0, 0), 0.10, 0.012), 0.01),
               lambda c: (bronze(c), over(c, step(0.5, 0.8, bump(length(front(c.p)[:, 1:]) - 0.045, 0.008)), shine, FIRE)), 150,
               lambda p: dents(p, 60) - 0.004 * bump(length(front(p)[:, 1:]) - 0.045, 0.008) + 0.006 * rivets(torch.atan2(front(p)[:, 1], front(p)[:, 2]) * 0.088, length(front(p)[:, 1:]) - 0.088, 0.069))

    def hammer(self, node, hand, up):
        # Hammer: a glowing block of an anvil on a short haft
        hand, up = T(*hand), T(*up) / length(T(*up))
        haft = along(tuple((hand + up * 0.46).tolist()), tuple((hand - up * 0.24).tolist()), (0.9, -0.42, 0))
        self.m.part(node, "Main", lambda p: cylinder(haft(p), (0, 0, 0), (0, 1, 0), 0.026, 0.34, 0.01), lambda c: leather(c, LEATHER * 1.2), 90,
               lambda p: 0.006 * torch.sin(haft(p)[:, 1] * 200 + 2 * torch.atan2(haft(p)[:, 2], haft(p)[:, 0])))
        top = lambda p: haft(p) - T(0, 0.27, 0)

        def cracks(p):
            first, second, _ = cells(p, 15)
            return step(0.075, 0.03, second - first) * step(0.06, 0.09, top(p)[:, 0].abs()) * step(0.155, 0.150, top(p)[:, 0].abs())
        self.m.part(node, "Main", lambda p: smin(block(top(p), (0.165, 0.080, 0.080), 0.035), block(top(p), (0.055, 0.100, 0.095), 0.03), 0.01),
               lambda c: (hammered(c, IRON * 1.1), over(c, step(0.055, 0.050, top(c.p)[:, 0].abs()), bronze), over(c, cracks(c.p), shine, FIRE)), 200,
               lambda p: dents(p, 34) - 0.007 * cracks(p) + 0.005 * step(0.055, 0.050, top(p)[:, 0].abs()), density=1.2)
        self.m.part(node, "Main", lambda p: ellipsoid(haft(p), (0, -0.35, 0), (0.038, 0.034, 0.038)), bronze, 60)

    def legs(self):
        # Short legs, huge iron-shod boots
        for name, s in (("LegL", -1), ("LegR", 1)):
            self.m.node(name, (0, 0.38, s * 0.16))
            x, z = 0.03 * s, s * 0.175
            self.m.part(name, "Main", tubes([[(0, 0.40, s * 0.15, 0.115), (x, 0.20, z, 0.095)]]), lambda c: cloth(c, hexa("4b4238")), 100, lambda p: 0.008 * noise(p * T(1, 2.5, 1), 22, 2))
            self.m.part(name, "Main", lambda p, x=x, z=z: smax(smin(ellipsoid(p, (0.055 + x, 0.045, z), (0.180, 0.095, 0.115)), tubes([[(-0.03 + x, 0.09, z, 0.100), (-0.02 + x, 0.21, z, 0.112)]])(p), 0.04), -p[:, 1], 0.008),
                   lambda c: leather(c, LEATHER * 1.1), 220, lambda p: 0.004 * noise(p, 60, 2) - 0.006 * bump(p[:, 1] - 0.035, 0.004))
            self.m.part(name, "Main", lambda p, x=x, z=z: smax(ellipsoid(p, (0.060 + x, 0.045, z), (0.192, 0.107, 0.125)), 0.140 + x - p[:, 0], 0.012), lambda c: hammered(c), 100,
                   lambda p, x=x: dents(p) + 0.006 * step(0.162 + x, 0.159 + x, p[:, 0]))
            self.m.part(name, "Main", lambda p, x=x, z=z: block(turned(p, (0.090 + x, 0.225, z), rz=8), (0.022, 0.085, 0.070), 0.03, (0, 0.2)),
                   lambda c: (hammered(c), over(c, step(0.045, 0.048, (c.p[:, 1] - 0.225).abs()), bronze)), 70, lambda p: dents(p) + 0.004 * step(0.045, 0.048, (p[:, 1] - 0.225).abs()))
            for y in (0.205, 0.14):
                self.m.part(name, "Main", lambda p, x=x, z=z, y=y: cylinder(p, (-0.022 + x, y, z), (0, 1, 0), 0.122, 0.013, 0.006), lambda c: leather(c, LEATHER * 0.7), 60)


PLATE, GILT, ORANGE = hexa("4a5364"), hexa("c8802a"), hexa("e8791c")


class Clansman(Dwarf):
    """Dwarves in clan armour: thick smooth plates of dark steel, every rim bound in bronze, over a dark quilted suit."""

    steel = PLATE  # each clansman's own metal, to be told apart by from above

    def plate(self, node, place, half, cut=0.03, taper=(0, 0), colour=None, trim=0.016, sides=None, tris=80, bevel=0.010, density=1.0, lamp=None):
        """sides(q) limits where the bronze binding goes. Gives its shape back, for inlays."""
        shape = lambda p: block(place(p), half, cut, taper, 0.0, bevel)

        def bound(q):
            x, y, z = q[:, 0].abs() + taper[0] * q[:, 1] - half[0], q[:, 1].abs() - half[1], q[:, 2].abs() + taper[1] * q[:, 1] - half[2]
            second = torch.stack([x, y, z], 1).topk(2, 1).values[:, 1]
            on = step(-trim - 0.003, -trim, second) if trim else torch.zeros(len(q))
            return on if sides is None else on * sides(q)

        def paint(c):
            q = place(c.p)
            weathered(c, self.steel if colour is None else colour, 0.6, "9aa0a6")
            c.albedo = c.albedo * (1 - 0.55 * bump(bound(q) - 0.5, 0.25))[:, None]
            over(c, bound(q), gilt)
            if lamp:
                over(c, lamp(q), shine, FIRE)
        self.m.part(node, "Main", shape, paint, tris, lambda p: 0.0045 * bound(place(p)), 90, density)
        return shape

    def inlay(self, node, shape, region, tris=50, thick=0.006, density=0.9):
        """Team colour laid over part of a plate; region is negative where it goes."""
        self.m.part(node, "Team", lambda p: smax(shape(p) - thick, region(p), 0.003), lambda c: weathered(c, TEAM, 0.7, "9aa0a6"), tris, density=density)

    def quilt(self, node, shape, tris, colour="1c1c21"):
        pads = lambda p: (torch.sin((p[:, 1] + p[:, 2]) * 95) * torch.sin((p[:, 1] - p[:, 2]) * 95)).abs() ** 0.5
        self.m.part(node, "Main", shape, lambda c: (leather(c, hexa(colour) * 1.5), setattr(c, "albedo", c.albedo * (0.55 + 0.5 * pads(c.p))[:, None])), tris, lambda p: 0.005 * pads(p))

    def torso(self):
        self.quilt("Body", lambda p: barrel(p) - 0.004, 200)
        # Breastplate in two broad halves, a gorget, and a plated belly
        for s in (1, -1):
            self.plate("Body", lambda p, s=s: turned(p, (0.178, 0.805, s * 0.140), 0, -s * 28, -8), (0.066, 0.130, 0.140), 0.050, (0, -0.10), tris=110)
            self.plate("Body", lambda p, s=s: turned(p, (0.225, 0.600, s * 0.140), 0, -s * 32, 6), (0.050, 0.060, 0.125), 0.030, (0, -0.10), trim=0.010, tris=70)
        self.plate("Body", lambda p: turned(p, (-0.190, 0.800, 0), rz=6), (0.070, 0.160, 0.220), 0.060, (0, -0.10), tris=90)
        ring = lambda p: smax((length((p[:, [0, 2]] - T(0.01, 0)) / T(0.165, 0.185)) - 1).abs() * 0.16 - 0.018, (p[:, 1] - 0.968).abs() - 0.034, 0.008)
        self.m.part("Body", "Main", ring, lambda c: (weathered(c, self.steel, 0.6, "9aa0a6"), over(c, step(0.984, 0.987, c.p[:, 1]), gilt)), 160)
        # Belt with a square bronze buckle, and pouches
        self.m.part("Body", "Main", lambda p: smax(barrel(p) - 0.022, (p[:, 1] - 0.490).abs() - 0.040, 0.012), lambda c: leather(c, LEATHER), 180, lambda p: 0.004 * bump((p[:, 1] - 0.490).abs() - 0.032, 0.004))
        eye = lambda q: step(0.026, 0.022, length(q[:, 1:])) * (q[:, 0] > 0.01)
        self.plate("Body", lambda p: turned(p, (0.292, 0.490, 0)), (0.026, 0.066, 0.072), 0.022, colour=self.steel * 0.7, trim=0.018, tris=80, lamp=eye)
        for s in (1, -1):
            self.plate("Body", lambda p, s=s: turned(p, (0.170, 0.475, s * 0.245), 0, -s * 55, 0), (0.030, 0.055, 0.050), 0.016, colour=LEATHER, trim=0, tris=44)
            # Hip plates
            for yaw in (58, 112):
                self.plate("Body", lambda p, a=-s * yaw: turned(turned(p, (0, 0.375, 0), ry=a), (0.275, 0, 0), rz=12), (0.020, 0.100, 0.098), 0.024, (0, -0.12), tris=64)

    def tabard(self):
        front = drape(0.462, 0.170, (0.078, 0.088), (-0.285, -0.340), 0.010, 5, 0.004, front=True, cols=4)

        def paint(c):
            cloth(c, TEAM, 0.6)
            t = ((0.462 - c.p[:, 1]) / 0.292).clamp(0, 1)
            over(c, step(-0.020, -0.017, torch.maximum(c.p[:, 2].abs() - 0.078 - 0.010 * t, 0.176 - c.p[:, 1])), cloth, TEAM * 0.45)
        self.m.hang("Loose_Tabard_1", front.pivot)
        self.m.part("Loose_Tabard_1", "Team", front.shape, paint, 0, sway=front.sway, sheet=front.sheet)

    def pauldrons(self):
        # Great round shoulders of three lapped plates, the outermost with a panel in the team's colour
        for s in (1, -1):
            place = lambda p, s=s: turned(p, (-0.005, 0.915, s * 0.395), rx=-s * 14)
            dome = lambda p, f=place: smax(ellipsoid(f(p), (0, -0.045, 0), (0.185, 0.175, 0.150)), -0.060 - f(p)[:, 1], 0.012)
            rim = lambda q: torch.maximum(step(-0.022, -0.026, q[:, 1]), step(0.012, 0.009, (q[:, 0].abs() - 0.112 + 0.2 * q[:, 1]).abs()) * 0)
            self.m.part("Body", "Main", dome, lambda c, f=place: (weathered(c, self.steel, 0.6, "9aa0a6"), over(c, rim(f(c.p)), gilt)), 230, lambda p, f=place: 0.007 * rim(f(p)))
            self.inlay("Body", dome, lambda p, f=place: torch.stack([f(p)[:, 0].abs() - 0.082, (f(p)[:, 1] - 0.050).abs() - 0.056], 1).amax(1), 110, 0.007, 1.0)
            for x in (0.098, -0.098):
                self.m.part("Body", "Main", lambda p, f=place, x=x: smax(dome(p, f) - 0.012, torch.maximum((f(p)[:, 0] - x).abs() - 0.016, -0.026 - f(p)[:, 1]), 0.004), gilt, 60)
            low = lambda p, s=s: turned(p, (0.0, 0.800, s * 0.430), rx=-s * 8)
            self.plate("Body", low, (0.120, 0.048, 0.086), 0.040, (-0.25, -0.2), trim=0.014, sides=lambda q: (q[:, 1] < 0).float(), tris=80)

    def head(self, colour=ORANGE):
        # Ruddy face with a broad nose under a steel dome bound in bronze, a brow ridge and round ear guards
        self.face(colour, hexa("ffb84a"))
        dome = lambda p: smax(ellipsoid(p, (0.012, 1.098, 0), (0.154, 0.150, 0.142)), 1.098 - p[:, 1] - 0.10 * (0.06 - p[:, 0]).clamp(min=0), 0.012)
        bands = lambda p: torch.maximum(step(0.031, 0.027, p[:, 2].abs()), step(0.024, 0.020, (p[:, 1] - 1.124).abs()))
        self.m.part("Body", "Main", dome, lambda c: (weathered(c, self.steel * 1.2, 0.5, "9aa0a6"), over(c, bands(c.p), gilt), over(c, step(0.011, 0.008, c.p[:, 2].abs()) * (c.p[:, 1] > 1.15), weathered, self.steel * 0.6)), 280,
                    lambda p: 0.007 * bands(p) + 0.006 * rivets(torch.atan2(p[:, 2], p[:, 0]) * 0.145, p[:, 1] - 1.124, 0.055), density=1.3)
        peak = tubes([[(0.120, 1.112, -0.112, 0.013), (0.176, 1.112, -0.050, 0.016), (0.186, 1.100, 0, 0.019), (0.176, 1.112, 0.050, 0.016), (0.120, 1.112, 0.112, 0.013)]], 0.01)
        self.m.part("Body", "Main", peak, lambda c: weathered(c, self.steel * 1.1, 0.5, "9aa0a6"), 80)
        for s in (1, -1):
            hub = lambda p, s=s: cylinder(p, (0.010, 1.065, s * 0.138), (0, 0, 1), 0.054, 0.022, 0.010)
            self.m.part("Body", "Main", hub, lambda c: (weathered(c, self.steel * 1.1, 0.5, "9aa0a6"), over(c, step(0.032, 0.029, length(c.p[:, :2] - T(0.010, 1.065))), gilt)), 80)
            self.plate("Body", lambda p, s=s: turned(p, (0.060, 0.995, s * 0.122), rx=s * 8, rz=-8), (0.040, 0.062, 0.018), 0.024, (0.15, 0), trim=0, tris=44, colour=self.steel * 1.1)

    def wings(self):
        """Tall gilded feathers on either side of the helmet."""
        for s in (1, -1):
            quills = tubes([[(0.030 - 0.055 * k, 1.110, s * 0.150, 0.020), (-0.010 - 0.095 * k, 1.230 - 0.022 * k, s * (0.215 + 0.012 * k), 0.034), (-0.090 - 0.120 * k, 1.420 - 0.075 * k, s * (0.250 + 0.022 * k), 0.004)] for k in range(3)], 0.006)
            self.m.part("Body", "Main", quills, gilt, 110)

    def mane(self, colour=ORANGE):
        # A great orange beard in one mass, drawn to a point over the belt, and a sweeping moustache
        locks = []
        for k in range(17):
            a = (k - 8) / 8
            locks.append(spline([(0.120 - 0.05 * a * a, 1.000 - 0.01 * abs(a), a * 0.108, 0.034), (0.250 - 0.060 * a * a, 0.900, a * 0.160, 0.042),
                                 (0.328 - 0.040 * a * a, 0.760, a * 0.140 + 0.008 * (-1) ** k, 0.038), (0.350 - 0.030 * a * a, 0.620 + 0.06 * abs(a), a * 0.085 + 0.008 * (-1) ** k, 0.026),
                                 (0.356 - 0.030 * a * a, 0.500 + 0.16 * abs(a), a * 0.030, 0.005)], 3))
        for s in (1, -1):
            locks.append(spline([(0.196, 0.990, s * 0.012, 0.021), (0.222, 0.968, s * 0.070, 0.027), (0.190, 0.915, s * 0.135, 0.021), (0.196, 0.850, s * 0.172, 0.005)]))
        beard = tubes(locks, 0.012)
        swing = hanging((0.215, 0.90, 0), (0.358, 0.495, 0), wide=0.30)
        self.m.hang("Loose_Beard_1", (0.215, 0.90, 0))
        self.m.part("Loose_Beard_1", "Main", beard, lambda c: hair(c, colour, beard(c.p, True)[1] * T(0.75, 0.10, 0.75)), 640, lambda p: 0.007 * noise(beard(p, True)[1] * T(1, 0.35, 1), 75), 150, 1.15, swing)

    def arm(self, node, s, elbow, hand, pivot=True):
        shoulder = (0, 0.90, s * 0.370)
        if pivot:
            self.m.node(node, shoulder)
        self.quilt(node, tubes([[(*shoulder, 0.092), (*elbow, 0.084)], [(*elbow, 0.082), (*hand, 0.062)]], 0.02), 130)
        fore = along(elbow, hand)
        cuff = lambda p: smax(length(fore(p)[:, [0, 2]]) - 0.106 - 0.10 * fore(p)[:, 1], fore(p)[:, 1].abs() - 0.094, 0.012) * 0.95
        ends = lambda c: step(0.064, 0.068, fore(c)[:, 1].abs())
        self.m.part(node, "Main", cuff, lambda c: (weathered(c, self.steel, 0.6, "9aa0a6"), over(c, ends(c.p), gilt)), 150, lambda p: 0.006 * ends(p))
        self.plate(node, lambda p: fore(p) - T(-0.070, 0.105, 0), (0.044, 0.044, 0.062), 0.026, tris=50, trim=0.010)
        fist = [[(hand[0] + 0.020, hand[1], hand[2] - 0.02, 0.050), (hand[0] + 0.020, hand[1], hand[2] + 0.02, 0.050)]] + [
            [(hand[0] + 0.045, hand[1] + 0.034, hand[2] + z, 0.022), (hand[0] + 0.078, hand[1] + 0.002, hand[2] + z, 0.021), (hand[0] + 0.048, hand[1] - 0.034, hand[2] + z, 0.020)] for z in (-0.045, -0.015, 0.015, 0.045)]
        self.m.part(node, "Main", tubes(fist, 0.008), lambda c: leather(c, hexa("3a3230")), 170)

    def kite(self, node, emblem=None):
        # A door of a shield: six-sided, thick steel bound in bronze, with a knot of runes on a field of the team's colour
        front = lambda p: turned(p, (0.350, 0.610, -0.400), 0, 12, 4)
        edge = lambda q: torch.stack([q[:, 1] - 0.480, q[:, 2].abs() - 0.265, (q[:, 1] + 0.55 * q[:, 2].abs() - 0.525) * 0.88, (-q[:, 1] + 1.00 * q[:, 2].abs() - 0.590) * 0.71], 1).amax(1)
        trim = lambda q: step(-0.052, -0.048, edge(q)) * step(-0.030, -0.034, edge(q))
        studs = lambda q: rivets(q[:, 1], q[:, 2].abs() - 0.248, 0.10, 0.012) * (q[:, 1] > -0.32) * (q[:, 1] < 0.37)
        slab = lambda p: smax(front(p)[:, 0].abs() - 0.030, edge(front(p)), 0.012) * 0.9
        self.m.part(node, "Main", lambda p: smax(slab(p), -smax(edge(front(p)) + 0.052, 0.012 - front(p)[:, 0], 0.003), 0.003),
                    lambda c: (weathered(c, self.steel * 1.15, 0.7, "9aa0a6"), over(c, trim(front(c.p)) * (front(c.p)[:, 0] > 0), gilt)), 260,
                    lambda p: 0.006 * trim(front(p)) + 0.007 * studs(front(p)))
        field = lambda p: smax((front(p)[:, 0] - 0.012).abs() - 0.006, edge(front(p)) + 0.050, 0.002)

        def boards(c):
            q = front(c.p)
            weathered(c, TEAM * (0.62 + 0.20 * noise(c.p * T(1, 0.08, 1), 90, 2))[:, None], 0.8, "9aa0a6")
            c.albedo = c.albedo * (1 - 0.6 * bump(q[:, 2].abs() - 0.098, 0.003))[:, None]
        self.m.part(node, "Team", field, boards, 60)

        def knot(q):
            q = q / T(1, 1.12, 1.08)
            diamond = lambda y, z, r: ((q[:, 2] - z).abs() + (q[:, 1] - y).abs() * 0.80 - r).abs() * 0.75 - 0.0125
            lines = [diamond(0.165, 0, 0.080), diamond(-0.150, 0, 0.100), diamond(0.020, 0.075, 0.062), diamond(0.020, -0.075, 0.062)]
            spots = [((q[:, 1] - y).abs() * 0.8 + q[:, 2].abs() - 0.022) * 0.75 for y in (0.165, -0.150)]
            return torch.stack(lines + spots, 1).amin(1)
        self.m.part(node, "Main", lambda p: smax((front(p)[:, 0] - 0.019).abs() - 0.014, (emblem or knot)(front(p)), 0.003),
                    lambda c: (gilt(c), setattr(c, "glow", (ORANGE * 0.45).expand(len(c.p), 3).clone())), 420, grid=170)

    def boots(self, fine=1.0, shaft=0.122, flare=0.10):
        """Legs in quilted cloth and steel boots; `fine` spends more triangles where they bend, and a narrow `shaft` with little `flare` stretches less."""
        for name, s in (("LegL", -1), ("LegR", 1)):
            self.m.node(name, (0, 0.40, s * 0.16))
            x, z = 0.045 * s, s * 0.185
            self.quilt(name, tubes([[(0, 0.42, s * 0.15, 0.118), (x, 0.20, z, 0.098)]]), int(90 * fine))
            thigh = self.plate(name, lambda p, x=x, z=z, s=s: turned(p, (0.070 + x * 0.6, 0.325, z + s * 0.010), rz=10), (0.060, 0.070, 0.090), 0.034, (0, 0.10), tris=80, trim=0.012)
            self.plate(name, lambda p, x=x, z=z: turned(p, (0.120 + x, 0.235, z), rz=4), (0.030, 0.052, 0.062), 0.030, (0, 0.1), tris=int(70 * fine), colour=self.steel * 1.15, trim=0.012)
            shin = lambda p, x=x, z=z: smax(length((p - T(x, 0, z))[:, [0, 2]]) - shaft - flare * (0.14 - p[:, 1]), (p[:, 1] - 0.130).abs() - 0.068, 0.012) * 0.95
            self.m.part(name, "Main", shin, lambda c: (weathered(c, self.steel, 0.7, "9aa0a6"), over(c, step(0.050, 0.053, (c.p[:, 1] - 0.130).abs()), gilt)), int(130 * fine), lambda p: 0.005 * step(0.050, 0.053, (p[:, 1] - 0.130).abs()))
            foot = lambda p, x=x, z=z: smax(ellipsoid(p, (0.075 + x, 0.028, z), (0.200, 0.108, 0.122)), -p[:, 1], 0.008)
            self.m.part(name, "Main", foot, lambda c, x=x: (weathered(c, self.steel * 0.9, 0.8, "9aa0a6"), over(c, step(0.010, 0.007, (c.p[:, 0] - 0.165 - x).abs()), gilt), over(c, step(0.026, 0.022, c.p[:, 1]), leather, LEATHER * 0.7)), 170,
                        lambda p, x=x: 0.005 * step(0.010, 0.007, (p[:, 0] - 0.165 - x).abs()))


def gilt(c):
    """Bright worn bronze, smooth, dark in its corners."""
    weathered(c, GILT, 0.45, "7a4a1c")
    c.metal = torch.full((len(c.p),), 0.3)


@sculpture
def dwarf_ironguard(m):
    """The clans' wall: a broad dwarf in dark steel and bronze and a winged helmet, behind a six-sided rune shield."""
    m.thrift = 0.82
    m.scale = 0.92, 0.84, 0.92  # a head shorter than anyone else
    d = Clansman(m)
    d.torso()
    d.tabard()
    d.pauldrons()
    d.head()
    d.wings()
    d.mane()
    d.arm("ArmL", -1, (0.03, 0.68, -0.46), (0.215, 0.60, -0.42))
    d.arm("ArmR", 1, (0.0, 0.68, 0.475), (0.215, 0.62, 0.455))
    d.kite("ArmL")
    d.hammer("ArmR", (0.250, 0.62, 0.455), (0.42, 0.90, 0.05))
    d.boots()
