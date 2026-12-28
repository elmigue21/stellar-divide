"""Elves are high fantasy, painted like a storybook: tall and slender with long ears and great eyes, in
big leaf-shaped gilded plates and flowing cloth, all clean, bright colour and broad brush strokes."""
from math import cos, pi, sin

import torch

from .sculpt import (T, along, bump, drape, ellipsoid, hanging, hexa, leaf, length, mix, noise, over, sculpture, shine, smax, smin,
                     spline, step, tubes, turned, veins)

GOLD, SILVER, LEATHER, WOOD = hexa("f2bd45"), hexa("a9ddcb"), hexa("8a5a34"), hexa("cfa56a")
SKIN, BLUSH, HAIR, GLOW, CLOTH = hexa("f6cfae"), hexa("ee9478"), hexa("f7cf62"), hexa("8dff7a"), hexa("fafafa")
IVY = hexa("4fae4a")


def brush(p, scale=11):
    """Broad, soft strokes, instead of grit."""
    return noise(p * T(1, 0.45, 1), scale, 2) - 0.5


def painted(c, colour, low=None, high=None, rough=0.7):
    """Clean colour, warm and light above, cooler and deeper below."""
    up = (0.5 + 0.5 * c.n[:, 1] + 0.5 * brush(c.p)).clamp(0, 1)
    dark = colour * T(0.50, 0.56, 0.72) if low is None else low
    light = colour * 0.72 + T(1, 0.97, 0.86) * 0.28 if high is None else high
    c.albedo = mix(mix(dark.expand(len(c.p), 3), colour.expand(len(c.p), 3), step(0.05, 0.5, up)), light.expand(len(c.p), 3), step(0.55, 1.0, up))
    c.rough, c.metal = torch.full((len(c.p),), rough), torch.zeros(len(c.p))


def tresses(c, colour, grain):
    """Hair as a painter does it: a few broad strands with a band of light."""
    lock = noise(grain, 75)
    painted(c, colour)
    c.albedo = c.albedo * (0.62 + 0.62 * step(0.25, 0.75, lock))[:, None]
    c.albedo = mix(c.albedo, hexa("fff3bf").expand(len(c.p), 3), step(0.55, 0.72, lock) * bump((c.p[:, 1] - 1.52).abs(), 0.05) * 0.8)


def filigree(p, scale=34):
    """Curling engraved vines."""
    bend = noise(p, scale * 0.6, 2) * 9 + (p[:, 1] + p[:, 2].abs()) * scale * 2.2
    return bump(torch.sin(bend), 0.30)


def gilded(c):
    painted(c, GOLD, hexa("b3642a"), hexa("fff0b0"), 0.4)
    c.metal = torch.full((len(c.p),), 0.2)
    c.albedo = c.albedo * (1 - 0.25 * filigree(c.p, 24))[:, None]


def near(p):
    """Heads are a quarter larger than life; this goes back to their own space."""
    return (p - T(0.0, 1.335, 0)) / 1.25 + T(0.0, 1.375, 0)


def big(f):
    return lambda p: f(near(p)) * 1.25


class Elf:
    """The parts elves are made of. The defaults are the Thornling's."""

    def __init__(self, m):
        self.m = m

    def petal(self, node, material, colour, frame, long, wide, tris=60, curl=0.0, cup=2.0, thick=0.008):
        """A leaf-shaped plate: hammered, veined, with a gilded border."""
        def border(p):
            q = frame(p)
            t = (q[:, 1] / long).clamp(0, 1)
            half = wide * (pi * t ** 0.75).sin().clamp(min=0) ** 0.8 + 0.12 * wide * (1 - t)
            return step(-0.011, -0.009, q[:, 2].abs() - half)

        def paint(c):
            painted(c, colour)
            t = (frame(c.p)[:, 1] / long).clamp(0, 1)
            c.albedo = c.albedo * (0.70 + 0.42 * t)[:, None]
            c.albedo = mix(c.albedo, c.albedo * 0.45 + 0.55 * T(1, 1, 0.85), veins(frame(c.p), long) * 0.75)
            over(c, border(c.p), painted, *((colour * 0.66,) if material == "Team" else (GOLD, hexa("b3642a"), hexa("fff0b0"))))
        self.m.part(node, material, lambda p: leaf(frame(p), long, wide, thick, curl, cup), paint, tris,
               lambda p: -0.0035 * veins(frame(p), long) * (1 - border(p)) + 0.003 * border(p),
               sway=(lambda p: ((frame(p)[:, 2] / wide / 2 + 0.5).clamp(0, 1), ((frame(p)[:, 1] / long - 0.05) / 0.93).clamp(0, 1))) if node.startswith("Loose") else None, grid=190 if node.startswith("Loose") else 110)

    def body(self, armour=SILVER, skin=SKIN):
        # Body, in mail of small scales
        neck = tubes([[(-0.01, 1.2, 0, 0.045), (0.012, 1.38, 0, 0.036)]])

        def torso(p):
            chest = ellipsoid(p, (0.0, 1.13, 0), (0.095, 0.15, 0.135))
            waist = ellipsoid(p, (0.0, 0.97, 0), (0.072, 0.13, 0.088))
            hips = ellipsoid(p, (0, 0.83, 0), (0.09, 0.10, 0.118))
            return smin(smin(smin(chest, waist, 0.06), hips, 0.05), neck(p), 0.03)

        def scales(p):
            around = torch.atan2(p[:, 2], p[:, 0]) / 0.30
            row = p[:, 1] / 0.038
            n = torch.floor(row)
            slide = around + 0.5 * (n % 2)
            return row - n, ((slide % 1 - 0.5).abs() * 2) ** 2, torch.sin(n * 17.1 + torch.floor(slide) * 5.3)

        def mail(p):
            v, u, _ = scales(p)
            return 0.0075 * step(0.0, 0.5, v - 0.45 * u) * (1.1 - v) * (p[:, 1] < 1.235)

        def body_paint(c):
            v, u, tone = scales(c.p)
            painted(c, armour)
            c.albedo = c.albedo * (0.50 + 0.55 * step(0.0, 0.45, v - 0.45 * u) + 0.08 * tone)[:, None]
            over(c, step(1.235, 1.245, c.p[:, 1]), painted, skin, BLUSH)
        self.m.part("Body", "Main", torso, body_paint, 380, mail)

    def leaves(self, collar=SILVER, shoulders=((124, 0.23, 1.19), (94, 0.28, 1.22), (60, 0.27, 1.245))):
        # Breast leaves, collar leaves and shoulder leaves
        for s in (1, -1):
            self.petal("Body", "Team", CLOTH, lambda p, s=s: turned(p, (0.098, 0.985, s * 0.018), s * 24, -s * 22, 4), 0.245, 0.085, 70, -1.2, -3.0)
            self.petal("Body", "Main", collar, lambda p, s=s: turned(p, (0.03, 1.215, s * 0.062), s * 28, -s * 60, -12), 0.13, 0.042, 50, -1.0, -4.0)
            for k, (lean, long, y) in enumerate(shoulders):
                self.petal("Body", "Team", CLOTH, lambda p, s=s, a=lean, y=y: turned(turned(p, (0, y, s * 0.095), rx=s * a), (0, 0, 0), ry=s * 90),
                      long, 0.112 - 0.010 * k, 90, 1.2, 2.4)
        self.m.part("Body", "Main", lambda p: ellipsoid(p, (0.108, 1.135, 0), (0.016, 0.030, 0.020)), lambda c: shine(c, GLOW), 50)
        self.m.part("Body", "Main", tubes([spline([(0.10, 1.178, 0, 0.006), (0.102, 1.145, s * 0.026, 0.009), (0.103, 1.09, 0, 0.007)]) for s in (1, -1)]), gilded, 90)

    def belt(self, skirt=((48, 0.30), (92, 0.34), (136, 0.30)), colours=(IVY, SILVER)):
        # Belt of twisted vine and hanging leaves
        turns = [k * 2 * pi / 24 for k in range(25)]
        belt = [[(0.082 * cos(a), 0.905 + 0.010 * sin(a * 6 + o), 0.102 * sin(a), 0.011) for a in turns] for o in (0, pi)]
        self.m.part("Body", "Main", tubes(belt, 0.004), gilded, 200)
        self.m.hang("Loose_Leaf_1", (0, 0.905, 0))
        for s in (1, -1):
            for yaw, long in skirt:
                self.petal("Loose_Leaf_1", "Main", colours[yaw == 92],
                      lambda p, a=-s * yaw: turned(turned(p, (0, 0.905, 0), ry=a), (0.090, 0, 0), 180, 0, 21), long, 0.076, 84, -0.35, 2.0)

    def cloth(self, tabard=True, cloak=(0.085, 0.285, -0.34)):
        # Tabard and cloak, with an embroidered border
        def embroidered(c, edge):
            painted(c, CLOTH, CLOTH * 0.62, CLOTH)
            c.albedo = c.albedo * (0.92 + 0.05 * torch.sin(c.p[:, 1] * 700) * torch.sin((c.p[:, 0] + c.p[:, 2]) * 700))[:, None]
            band = step(-0.045, -0.042, edge)
            run = c.p[:, 1] + c.p[:, 2].abs()
            vine = bump(edge + 0.026 + 0.011 * torch.sin(run * 48), 0.0055)
            dots = step(0.0095, 0.0070, length(torch.stack([edge + 0.026, run % 0.0654 - 0.0327], 1)))
            c.albedo = mix(c.albedo, c.albedo * 0.50, band)
            c.albedo = mix(c.albedo, hexa("fffbe8").expand(len(c.p), 3), torch.maximum(vine, dots) * band)

        def points(u):
            return 0.10 * u.abs() ** 1.5

        def lobes(u):
            return 0.075 * (1 - torch.cos(u * 9.4).abs()) + 0.05 * u ** 2

        def edge_of(p, top, low, wide, hem):
            half = wide[0] + (wide[1] - wide[0]) * ((top - p[:, 1]) / (top - low)).clamp(0, 1)
            return torch.maximum(p[:, 2].abs() - half, low + hem(p[:, 2] / half) - p[:, 1])
        if tabard:
            front = drape(0.905, 0.36, (0.052, 0.075), (-0.096, -0.190), 0.02, 7, 0.010, points, True, cols=5)
            self.m.hang("Loose_Tabard_1", front.pivot)
            self.m.part("Loose_Tabard_1", "Team", front.shape,
               lambda c: embroidered(c, edge_of(c.p, 0.905, 0.36, (0.052, 0.075), points) + 0.008), 0, sway=front.sway, sheet=front.sheet)
        low, wide, back = cloak
        cloak = drape(1.235, low, (0.105, wide), (-0.085, back), 0.13, 12, 0.026, lobes, cols=16)
        self.m.hang("Loose_Cape_1", cloak.pivot)
        self.m.part("Loose_Cape_1", "Team", cloak.shape,
               lambda c: embroidered(c, edge_of(c.p, 1.235, low, (0.105, wide), lobes)), 0, sway=cloak.sway, sheet=cloak.sheet)

    def head(self, skin=SKIN, eyes=GLOW, war_paint="2f7a46"):
        # Head, a quarter larger than life: high cheekbones, a slim chin, slanted almond eyes under real lids
        bones = tubes([[(0.080, 1.476, 0, 0.0055), (0.0935, 1.446, 0, 0.0058), (0.1010, 1.428, 0, 0.0068)],
                       [(0.0915, 1.4245, 0.0062, 0.0042), (0.0915, 1.4245, -0.0062, 0.0042)]], 0.006)
        lips = tubes([[(0.0760, 1.4065, s * 0.0160, 0.0014), (0.0838, 1.4082, s * 0.0050, 0.0032), (0.0842, 1.4072, 0, 0.0029)] for s in (1, -1)]
                     + [[(0.0775, 1.4050, s * 0.0135, 0.0014), (0.0835, 1.4010, s * 0.0040, 0.0037), (0.0838, 1.4008, 0, 0.0038)] for s in (1, -1)], 0.002)

        def eye(p):
            """Across the eye, up from its middle, and how far outside its opening."""
            w = p[:, 2].abs() - 0.0285
            h = p[:, 1] - 1.4585 - 0.20 * w
            arc = 1 - (w / 0.0180) ** 2
            return w, h, torch.maximum(h - 0.0099 * arc, -h - 0.0064 * arc)

        def head(p):
            q = torch.stack([p[:, 0], p[:, 1], p[:, 2].abs()], 1)
            shape = smin(ellipsoid(p, (0.004, 1.476, 0), (0.080, 0.086, 0.064)), ellipsoid(p, (0.034, 1.430, 0), (0.049, 0.060, 0.044)), 0.035)
            shape = smin(shape, ellipsoid(p, (0.066, 1.380, 0), (0.016, 0.014, 0.013)), 0.030)
            shape = smin(shape, ellipsoid(q, (0.052, 1.437, 0.038), (0.022, 0.013, 0.013)), 0.022)
            shape = smax(shape, -ellipsoid(q, (0.096, 1.459, 0.0285), (0.020, 0.013, 0.020)), 0.012)
            shape = smin(smin(shape, bones(p), 0.010), lips(p), 0.0035)
            ball = length(q - T(0.0650, 1.4585, 0.0285)) - 0.0188
            lids = smax(ball - 0.0022, -eye(p)[2] - 0.0002, 0.0012)
            return torch.minimum(smin(shape, lids, 0.005), ball)

        def face_paint(c):
            c.q = near(c.p)
            painted(c, skin, hexa("d08e70"), hexa("ffe9d4"), 0.55)
            c.light = c.light.clamp(min=0.8)  # the hair would shade it too much
            front, wide, high = c.q[:, 0], c.q[:, 2].abs(), c.q[:, 1]
            w, h, outside = eye(c.q)
            facing = step(0.045, 0.055, front)

            def tint(colour, amount):
                c.albedo = mix(c.albedo, colour.expand(len(c.p), 3), (amount * facing).clamp(0, 1))
            tint(BLUSH, 0.42 * bump(length(torch.stack([(high - 1.430) * 1.3, wide - 0.040], 1)), 0.017))
            tint(BLUSH, 0.35 * bump(length(torch.stack([high - 1.427, wide], 1)), 0.009) * (front > 0.095))
            tint(hexa("b4685a"), 0.45 * step(0.010, 0.0, outside) * (h > 0))  # shadow on the lids
            # Two slim strokes of war paint on each cheek
            for k in (0, 1):
                along_, off = (1.444 - 0.007 * k - high) / (0.026 - 0.006 * k), wide - 0.0400 - 0.0065 * k + 0.25 * (high - 1.44)
                tint(hexa(war_paint), 0.85 * step(0.0, -0.0008, off.abs() - 0.0022 * (3.14 * along_.clamp(0, 1)).sin()))
            mouth = 1.4046 + 8 * wide ** 2 - 0.0008 * bump(wide, 0.004)
            tint(hexa("b9524e"), 0.80 * step(0.0014, 0.0002, lips(c.q)))
            tint(hexa("6e2c2a"), 0.9 * step(0.0011, 0.0004, (high - mouth).abs()) * step(0.0165, 0.0135, wide))
            # Brows: thin, arched and tapering outwards
            arch = 1.4810 + 0.24 * (wide - 0.012) - 14 * (wide - 0.032).clamp(min=0) ** 2
            tint(hexa("7a4c20"), 0.95 * step(0.0, -0.0010, (high - arch).abs() - 0.0027 * step(0.054, 0.022, wide) * step(0.0105, 0.0190, wide) - 0.0003) * step(0.0115, 0.0135, wide) * step(0.053, 0.050, wide))
            # Eyes: white, a ringed iris, a pupil and a glint, with a dark line of lashes above
            inside = step(0.0002, -0.0006, outside) * facing
            iris = length(torch.stack([w + 0.0008, h - 0.0012], 1))
            over(c, inside, shine, T(0.93, 0.93, 0.90) * 0.95, 0.0)
            c.albedo = c.albedo * (1 - 0.35 * inside * step(0.002, 0.0075, h))[:, None]
            over(c, inside * step(0.0090, 0.0084, iris), shine, eyes * 0.28, 0.0)
            over(c, inside * step(0.0078, 0.0064, iris), shine, eyes * 0.85, 0.35)
            over(c, inside * step(0.0037, 0.0031, iris), shine, hexa("10201a"), 0.0)
            glint = length(torch.stack([c.q[:, 2] - c.q[:, 2].sign() * 0.0285 - 0.0026, h - 0.0042], 1))
            over(c, inside * step(0.0020, 0.0014, glint), shine, T(1, 1, 1), 0.6)
            lash = step(0.0, -0.0006, (outside - 0.0006).abs() - 0.0011 - 0.045 * (w + 0.004).clamp(0, 0.020)) * step(-0.0008, 0.0008, h)
            tint(hexa("3a1f1c"), lash * step(0.0205, 0.0190, w))
            tint(hexa("8a5348"), 0.6 * step(0.0009, 0.0003, (outside - 0.0004).abs()) * (h <= 0))
        self.m.part("Body", "Main", big(head), face_paint, 420, density=2.6, grid=150)
        for s in (1, -1):
            ear = tubes([spline([(0.008, 1.445, s * 0.056, 0.013), (-0.030, 1.478, s * 0.105, 0.018), (-0.110, 1.545, s * 0.180, 0.002)])])
            bowl = tubes([spline([(0.022, 1.454, s * 0.070, 0.004), (-0.012, 1.482, s * 0.107, 0.0095), (-0.070, 1.522, s * 0.150, 0.001)])])
            self.m.part("Body", "Main", big(lambda p, f=ear, g=bowl: smax(f(p), -g(p), 0.006)),
                        lambda c, g=bowl: (painted(c, skin, BLUSH, hexa("ffe6cd")), over(c, step(0.004, 0.0, g(near(c.p))) * 0.7, painted, BLUSH * 0.85)), 170, density=1.2, grid=150)

    def hair(self, colour=HAIR, tris=620):
        # Long hair
        locks = []
        for k in range(17):
            a, sway = (k - 8) / 8, (-1) ** k
            z = a * 0.066
            locks.append(spline([(0.055 - 0.045 * abs(a), 1.545 - 0.030 * a * a, z * 0.55, 0.020), (-0.035, 1.535 - 0.02 * a * a, z * 1.05, 0.028),
                                 (-0.082 + 0.045 * a * a, 1.43, z * 1.25, 0.029), (-0.095 + 0.03 * a * a, 1.26, z * 1.7 + 0.012 * sway, 0.027),
                                 (-0.135 + 0.02 * a * a, 1.07 + 0.05 * (k % 3), z * 1.9 - 0.014 * sway, 0.017),
                                 (-0.165, 0.93 + 0.06 * (k % 3), z * 2.0, 0.003)], 3))
        for s in (1, -1):
            locks.append(spline([(0.045, 1.53, s * 0.045, 0.014), (0.040, 1.44, s * 0.070, 0.013), (0.075, 1.28, s * 0.088, 0.014), (0.092, 1.10, s * 0.080, 0.003)]))
        mane = tubes(locks)
        # Rigid on the head, free from the nape down
        self.m.hang("Loose_Hair_1", (-0.10, 1.36, 0))
        self.m.part("Loose_Hair_1", "Main", big(mane), lambda c: tresses(c, colour, mane(near(c.p), True)[1]), tris, lambda p: 0.009 * noise(mane(near(p), True)[1], 75, 2), 150,
                    sway=hanging((-0.10, 1.36, 0), (-0.20, 0.82, 0), wide=0.32))

    def circlet(self):
        # Circlet of branches
        sprigs = []
        for s in (1, -1):
            sprigs += [spline([(0.092, 1.495, 0, 0.007), (0.055, 1.508, s * 0.056, 0.007), (-0.03, 1.52, s * 0.078, 0.007), (-0.09, 1.50, s * 0.04, 0.006)]),
                       spline([(0.055, 1.508, s * 0.056, 0.008), (0.050, 1.565, s * 0.078, 0.007), (0.015, 1.600, s * 0.098, 0.007), (0.0, 1.630, s * 0.100, 0.002)]),
                       [(0.044, 1.578, s * 0.082, 0.006), (0.075, 1.625, s * 0.090, 0.002)], [(0.0, 1.512, s * 0.072, 0.007), (-0.055, 1.60, s * 0.115, 0.002)]]
        self.m.part("Body", "Main", big(tubes(sprigs, 0.006)), gilded, 260, grid=130)
        self.m.part("Body", "Main", big(lambda p: ellipsoid(p, (0.097, 1.504, 0), (0.008, 0.014, 0.0095))), lambda c: shine(c, GLOW), 40)

    def arm(self, node, s, elbow, hand, sleeve="fff4d6", colours=(IVY, SILVER), pivot=True):
        # Arms: cloth sleeves, leaf vambraces, slim gloves
        shoulder = (0, 1.20, s * 0.150)
        if pivot:
            self.m.node(node, shoulder)
        self.m.part(node, "Main", tubes([[(*shoulder, 0.050), (*elbow, 0.038)], [(*elbow, 0.038), (*hand, 0.026)]], 0.02),
               lambda c: painted(c, hexa(sleeve)), 150, lambda p: 0.004 * noise(p * T(1, 2.2, 1), 32, 2))
        fore = along(elbow, hand)
        for turn in (0, 125, 235):
            self.petal(node, "Main", colours[turn > 0], lambda p, f=fore, a=turn: turned(turned(f(p), (0, 0, 0), ry=a), (0.030, -0.095, 0), rz=-8),
                  0.21, 0.048, 50, 0.5, -5.0)
        fingers = tubes([[(hand[0] + 0.022, hand[1] - 0.02 + 0.015 * k, hand[2] - s * 0.018, 0.009),
                          (hand[0] + 0.034, hand[1] - 0.02 + 0.015 * k, hand[2] + s * 0.014, 0.008)] for k in range(4)], 0.004)
        self.m.part(node, "Main", lambda p, f=fingers, h=hand: smin(ellipsoid(p, h, (0.034, 0.034, 0.024)), f(p), 0.008), lambda c: painted(c, LEATHER), 90)

    def legs(self, cloth="6f9a55", cuffs=SILVER):
        # Legs: fitted cloth, tall laced boots with leaf cuffs
        def laces(p):
            return step(0.82, 0.95, torch.sin(p[:, 1] * 190 + 6 * p[:, 2])) * (p[:, 1] < 0.48) * (p[:, 1] > 0.07)

        def leg_paint(c):
            painted(c, hexa(cloth))
            over(c, step(0.505, 0.50, c.p[:, 1]), painted, LEATHER)
            c.albedo = mix(c.albedo, (GOLD * 0.75).expand(len(c.p), 3), laces(c.p) * 0.8)
        for name, s in (("LegL", -1), ("LegR", 1)):
            self.m.node(name, (0, 0.80, s * 0.065))
            x = 0.05 * s
            hip, knee, ankle = (0, 0.80, s * 0.062), (0.028 + x, 0.45, s * 0.080), (-0.02 + x, 0.09, s * 0.085)
            leg = tubes([[(*hip, 0.068), (*knee, 0.042), (0.0 + x, 0.30, s * 0.084, 0.044), (*ankle, 0.028)],
                         [(-0.028 + x, 0.045, s * 0.086, 0.036), (0.05 + x, 0.032, s * 0.090, 0.032), (0.125 + x, 0.026, s * 0.096, 0.016), (0.150 + x, 0.045, s * 0.098, 0.004)]], 0.03)
            self.m.part(name, "Main", lambda p, f=leg: smax(f(p), -p[:, 1], 0.006), leg_paint, 300, lambda p: 0.003 * laces(p) + 0.003 * noise(p, 40, 2))
            self.petal(name, "Team", CLOTH, lambda p, k=knee: turned(p, (k[0] + 0.022, k[1] - 0.20, k[2]), rz=-6), 0.31, 0.050, 70, 0.2, -5.0)
            for turn in (100, -100):
                self.petal(name, "Main", cuffs, lambda p, k=knee, a=turn: turned(turned(p, (k[0] - 0.008, k[1] - 0.09, k[2]), ry=a), (0.038, 0, 0), rz=-12), 0.17, 0.034, 40, 0.0, -4.0)

    def staff(self, node, tip, tail):
        """A living staff of two twined stems. Gives the frame of its top, with y pointing on."""
        pole = along(tip, tail, (1, -0.45, 0))
        reach = float(length(T(*tip) - T(*tail))) / 2
        staff = tubes([[(0.011 * cos(a * 1.3 + o), -reach + a * reach / 11, 0.011 * sin(a * 1.3 + o), 0.0095) for a in range(23)] for o in (0, pi)], 0.004)

        def bark(c):
            painted(c, WOOD)
            c.albedo = c.albedo * (0.70 + 0.45 * noise(staff(pole(c.p), True)[1], 110))[:, None]
        self.m.part(node, "Main", lambda p: staff(pole(p)), bark, 260, lambda p: 0.003 * noise(staff(pole(p), True)[1], 210, 2), 170)
        return lambda p: pole(p) - T(0, reach - 0.02, 0)

    def blade(self, node, frame, long, wide, bend, thick=0.011, tris=110):
        """A leaf-shaped blade with a lit rune along it, growing along y and bent towards z."""
        bent = lambda p: frame(p) + T(0, 0, bend) * frame(p)[:, 1:2] ** 2

        def paint(c):
            q = bent(c.p)
            painted(c, SILVER * 1.1, hexa("5a9a92"), T(1, 1, 1), 0.35)
            rune = step(0.006, 0.004, (q[:, 2] - 0.012 * torch.sin(q[:, 1] * 70)).abs()) * step(0.03, 0.05, q[:, 1]) * step(long * 0.8, long * 0.7, q[:, 1])
            over(c, (step(0.045, 0.02, q[:, 1]) + step(0.4, 0.7, filigree(c.p, 60)) * step(0.022, 0.016, q[:, 2].abs())).clamp(0, 1), painted, GOLD)
            over(c, rune, shine, GLOW)
        self.m.part(node, "Main", lambda p: leaf(bent(p), long, wide, thick, tip=0.62), paint, tris,
                    lambda p: 0.004 * bump(bent(p)[:, 2], 0.012) - 0.002 * filigree(p, 60) * step(0.022, 0.016, bent(p)[:, 2].abs()))

    def glaive(self, node, tip, tail):
        crown = self.staff(node, tip, tail)
        self.blade(node, crown, 0.34, 0.058, 0.9)
        for s, long in ((1, 0.17), (-1, 0.13)):
            self.blade(node, lambda p, s=s: turned(crown(p), (0, -0.01, 0), rx=s * 58), long, 0.030, -s * 2.0, 0.009, 60)
        self.m.part(node, "Main", lambda p: ellipsoid(crown(p), (0, -0.015, 0), (0.024, 0.032, 0.024)), gilded, 60)


@sculpture
def elf_thornling(m):
    m.thrift = 0.80
    e = Elf(m)
    e.body()
    e.leaves()
    e.belt()
    e.cloth()
    e.head()
    e.hair()
    e.circlet()
    e.arm("ArmL", -1, (-0.035, 1.00, -0.235), (0.135, 0.93, -0.21))
    e.arm("ArmR", 1, (-0.045, 0.985, 0.245), (0.165, 0.955, 0.235))
    e.glaive("ArmR", (0.36, 1.40, 0.315), (-0.02, 0.40, 0.175))
    e.legs()
