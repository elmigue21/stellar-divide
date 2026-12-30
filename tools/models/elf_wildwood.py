"""The elves of the concept picture: slender armoured women, giants of bark, walking mushrooms and a flytrap, all of a kind
with the Thornling, and the harvester that hovers between them."""
from math import cos, pi, sin

import torch

from .elf_thornling import BARK, CLOTH, GOLD, GREEN, IVORY, LIME, MOSS, Creature, brush, gilded, painted
from .sculpt import (T, along, bump, cells, drape, ellipsoid, hexa, length, mix, noise, over, sculpture, shine, smax, smin, spline, step, tubes, turned)

VIOLET, ORCHID, PALE, DEEP = hexa("8a3fc4"), hexa("d77be6"), hexa("f3c9ff"), hexa("3b1a5c")


def mid(a, b, t=0.5, lift=(0, 0, 0)):
    return tuple(x + (y - x) * t + z for x, y, z in zip(a, b, lift))


class Grown(Creature):
    """The parts these are made of."""

    def sinew(self, node, paths, tris, k=0.03, green=0.5, grid=120, density=1.0):
        """Limbs of light wood, ridged along the grain, with moss in the furrows: more for a stem, little for a giant."""
        f = tubes(paths, k)
        ridge = lambda p: noise(f(p, True)[1], 62, 2)

        def paint(c):
            h = ridge(c.p)
            painted(c, BARK * 1.45, hexa("33220f"), hexa("d9b680"))
            moss = step(0.44 + 0.22 * green, 0.30 + 0.22 * green, h + 0.6 * (noise(c.p, 9, 2) - 0.5))
            over(c, moss * 0.85, painted, GREEN * 0.75, MOSS * 0.7, hexa("9cc048"))
            c.albedo = c.albedo * (0.50 + 0.85 * step(0.25, 0.6, h))[:, None]
        self.m.part(node, "Main", f, paint, tris, lambda p: 0.011 * (ridge(p) - 0.5), grid, density)

    def heart(self, centre, size=0.036, node="Body"):
        """A green light in the chest, in a gilded setting."""
        x, y, z = centre
        self.m.part(node, "Main", lambda p: ellipsoid(p, centre, (size * 0.8, size * 1.25, size)), lambda c: (shine(c, LIME), over(c, step(size, size * 0.4, length(c.p[:, 1:] - T(y, z))) * 0.8, shine, hexa("f2ffc4"))), 60, density=1.4)

    def cracks(self, node, paths, wide=0.010):
        """Green light deep in the bark."""
        self.m.part(node, "Main", tubes([[(*p, wide * (1 - 0.6 * k / max(1, len(path) - 1))) for k, p in enumerate(path)] for path in paths], 0.003), lambda c: shine(c, LIME), 26 * len(paths))

    def bark(self, c, mossy=0.5):
        """Furrowed bark, moss where the rain lies and ivory along the ridges."""
        h = noise(c.p * T(1, 0.28, 1), 36 / c.model.reach, 3)
        painted(c, BARK * 1.25, hexa("2e2214"), hexa("c9a873"))
        c.albedo = c.albedo * (0.50 + 0.95 * step(0.25, 0.70, h))[:, None]
        grown = step(0.35, 0.70, c.n[:, 1] + 0.7 * brush(c.p, 9 / c.model.reach)) * mossy
        over(c, grown, painted, GREEN * 0.75, MOSS * 0.8, hexa("a5d04a"))
        c.albedo = c.albedo * (0.75 + 0.4 * h)[:, None]

    def limb(self, node, a, b, c_, r, tris=230, green=0.45):
        """Upper and lower part of an arm or leg in one, swelling at the muscles. r is the radius at each point."""
        self.sinew(node, [[(*a, r[0]), (*mid(a, b, 0.45), r[0] * 1.02), (*b, r[1]), (*mid(b, c_, 0.35), r[1] * 1.12), (*c_, r[2])]], tris, 0.02, green)

    def claws(self, node, palm, size, s=1, reach=(0.55, -0.85), fingers=3, tris=44):
        """A hand of root fingers: long and hooked."""
        x, y, z = palm
        self.sinew(node, [[(x - 0.02 * size, y + 0.03 * size, z, 0.050 * size), (x + 0.02 * size, y - 0.03 * size, z, 0.046 * size)]], 60, green=0.2)
        a, b = reach
        for k in range(fingers):
            o = (k - (fingers - 1) / 2) * 0.052 * size
            path = [(x + 0.02 * size, y - 0.03 * size, z + o, 0.026 * size), (x + (0.03 + 0.07 * a) * size, y + 0.10 * b * size, z + 1.5 * o, 0.022 * size),
                    (x + (0.03 + 0.10 * a) * size, y + 0.18 * b * size, z + 1.6 * o, 0.016 * size), (x + 0.03 * size, y + 0.24 * b * size, z + 1.4 * o, 0.002)]
            self.m.part(node, "Main", tubes([spline(path, 3)], 0.001), self.husk, tris)
        path = [(x, y - 0.01 * size, z - s * 0.045 * size, 0.024 * size), (x + 0.05 * size, y + 0.06 * b * size, z - s * 0.080 * size, 0.018 * size), (x + 0.075 * size, y + 0.13 * b * size, z - s * 0.060 * size, 0.002)]
        self.m.part(node, "Main", tubes([spline(path, 3)], 0.001), self.husk, 36)

    def rootfoot(self, name, ankle, size, toes=3):
        x, y, z = ankle
        paths = [spline([(x, y, z, 0.040 * size), (x + 0.060 * size, 0.038 * size, z + d * 0.050 * size, 0.032 * size), (x + 0.150 * size, 0.022 * size, z + d * 0.085 * size, 0.018 * size), (x + 0.215 * size, 0.010, z + d * 0.100 * size, 0.003)], 3)
                 for d in [k - (toes - 1) / 2 for k in range(toes)]] + [spline([(x, y, z, 0.036 * size), (x - 0.070 * size, 0.030 * size, z, 0.026 * size), (x - 0.130 * size, 0.012, z, 0.003)], 3)]
        self.sinew(name, paths, 130, 0.012, 0.2)

    def dome(self, node, place, radius, high, trim=0.20, tris=360, spots=9.0, under=True, seed=0.0):
        """A mushroom's cap: lobed, spotted, with a rim in the team's colour and glowing gills beneath."""
        lobes = lambda q: 1 + 0.035 * torch.sin(torch.atan2(q[:, 2], q[:, 0]) * 5 + seed) + 0.020 * torch.sin(torch.atan2(q[:, 2], q[:, 0]) * 9 + 2 * seed)

        def shape(p):
            q = place(p)
            w = torch.stack([q[:, 0] / lobes(q), q[:, 1], q[:, 2] / lobes(q)], 1)
            top = ellipsoid(w, (0, 0, 0), (radius, high, radius))
            hollow = ellipsoid(w, (0, -0.16 * high, 0), (radius * 0.94, high * 0.52, radius * 0.94))
            return smax(smax(top, -hollow, 0.012), -0.17 * high - w[:, 1], 0.02) * 0.8
        out = lambda q: length(q[:, [0, 2]]) / radius
        below = lambda p: step(0.02, -0.10, gradient_y(shape, p)) * step(1.02, 0.96, out(place(p)))

        def paint(c):
            q = place(c.p)
            first, second, tone = cells(q * T(1, 0.6, 1) + seed, spots / radius / 2.4)
            painted(c, VIOLET, DEEP, ORCHID)
            c.albedo = c.albedo * (0.70 + 0.55 * noise(q, 14 / radius / 2, 3))[:, None]
            spot = step(0.30, 0.22, first) * (tone > 0.35)
            over(c, spot, painted, PALE, ORCHID, T(1, 1, 1))
            c.glow = mix(VIOLET * 0.16, PALE * 0.45, spot)
            gills = 0.5 + 0.5 * torch.sin(torch.atan2(q[:, 2], q[:, 0]) * 34)
            under_ = below(c.p)
            over(c, under_, shine, VIOLET)
            near = step(1.0, 0.15, out(q))
            c.glow = mix(c.glow, (mix(hexa("7a22c0").expand(len(c.p), 3), hexa("f0b0ff").expand(len(c.p), 3), near) * (0.30 + 0.70 * gills * (0.35 + 0.65 * near))[:, None]), under_)
        self.m.part(node, "Main", shape, paint, tris, lambda p: 0.008 * noise(place(p), 16 / radius / 2, 2), 130)
        rim = lambda p: torch.maximum(place(p)[:, 1] - trim * high, -0.12 * high - place(p)[:, 1])

        def hem(c):
            painted(c, CLOTH, CLOTH * 0.55, CLOTH)
            c.albedo = c.albedo * (0.72 + 0.45 * noise(place(c.p) * T(1, 0.3, 1), 26 / radius / 2, 2))[:, None]
        self.m.part(node, "Team", lambda p: smax(smax(shape(p) - 0.008 * self.m.reach ** 0.5, rim(p), 0.006), 0.80 * radius - length(place(p)[:, [0, 2]]), 0.004), hem, round(tris * 0.5), None, 130)

    def stalk(self, node, a, b, r0, r1, tris=100):
        f = tubes([[(*a, r0), (*mid(a, b), r1 * 0.9), (*b, r1 * 1.25)]], 0.02)

        def paint(c):
            painted(c, hexa("c9a7d6"), hexa("5a3a70"), hexa("f4dcff"))
            c.albedo = c.albedo * (0.55 + 0.75 * noise(f(c.p, True)[1], 60, 2))[:, None]
            c.glow = ORCHID * (0.35 * step(a[1] + 0.3 * (b[1] - a[1]), b[1], c.p[:, 1]))[:, None]
        self.m.part(node, "Main", f, paint, tris, lambda p: 0.006 * noise(f(p, True)[1], 60, 2))


def gradient_y(shape, p, e=0.006):
    """How far the surface faces upwards, about -1 to 1."""
    return (shape(p + T(0, e, 0)) - shape(p - T(0, e, 0))) / (2 * e) / 0.8


# --- the women ----------------------------------------------------------------------------------

class Lady(Grown):
    """A slender elf in ivory and gold, one leg forward, in a split skirt."""

    def figure(self, lining=ORCHID, crest=(GREEN, ORCHID), stride=0.10):
        m = self.m
        chest = lambda p: smin(smin(ellipsoid(p, (0.005, 1.095, 0), (0.078, 0.120, 0.112)), ellipsoid(torch.stack([p[:, 0], p[:, 1], p[:, 2].abs()], 1), (0.062, 1.085, 0.046), (0.050, 0.052, 0.048)), 0.025),
                               tubes([[(0.0, 1.17, 0, 0.050), (0.012, 1.300, 0, 0.032)]])(p), 0.030)
        trunk = lambda p: smin(smin(chest(p), ellipsoid(p, (0, 0.955, 0), (0.058, 0.110, 0.070)), 0.050), ellipsoid(p, (-0.005, 0.825, 0), (0.078, 0.085, 0.108)), 0.045)
        seam = lambda p: 1.040 + 0.05 * p[:, 2].abs() - 0.35 * (0.04 - p[:, 2].abs()).clamp(min=0)

        def paint(c):
            p = c.p
            painted(c, hexa("7a5a34"), hexa("33240f"), IVORY)
            c.albedo = c.albedo * (0.60 + 0.65 * noise(p * T(1, 0.3, 1), 70, 2))[:, None]
            belly = step(0.034, 0.028, p[:, 2].abs() - 0.10 * (p[:, 1] - 0.95)) * (p[:, 0] > 0) * step(1.120, 1.112, p[:, 1])
            over(c, belly, painted, GREEN * 0.75, MOSS, LIME * 0.8)
            plate = step(0.0, 0.004, p[:, 1] - seam(p)) * step(1.205, 1.198, p[:, 1])
            over(c, plate, painted, hexa("ece2c4"), hexa("8f7a58"), T(1, 0.99, 0.93), 0.45)
            lines = torch.maximum(bump(p[:, 1] - seam(p), 0.006), bump(p[:, 2].abs() - 0.034 - 0.10 * (p[:, 1] - 0.95), 0.004) * (p[:, 0] > 0) * (p[:, 1] < 1.09))
            over(c, torch.maximum(lines, bump(p[:, 1] - 1.200, 0.007)), gilded)
            over(c, step(1.205, 1.212, p[:, 1]), painted, hexa("2b2a22"))
        m.part("Body", "Main", trunk, paint, 480, lambda p: 0.004 * step(0.0, 0.004, p[:, 1] - seam(p)) * (p[:, 1] < 1.2) + 0.004 * noise(p * T(1, 0.3, 1), 70, 2), 130, 1.2)
        self.heart((0.088, 1.030, 0), 0.016)
        # Shoulders: leaves of the team's colour under gilded green ones
        for s in (1, -1):
            self.frond("Body", (0.010, 1.185, s * 0.060), (-0.075, 1.165, s * 0.300), 0.096, CLOTH, (0.1, 1, s * 0.25), 100, -1.4, -3.0, 0.010)
            self.frond("Body", (0.035, 1.195, s * 0.070), (0.020, 1.140, s * 0.255), 0.066, GREEN, (0.35, 1, s * 0.4), 80, -1.8, -4.0, 0.010, GOLD)
            self.frond("Body", (-0.010, 1.200, s * 0.060), (-0.180, 1.325, s * 0.210), 0.040, IVORY, (0.4, 1, 0), 60, 0.8, -3.0, 0.009, GOLD)
        # Mask and swept crest
        self.mask("Body", (0.042, 1.385, 0), -8, 0.64)
        m.part("Body", "Main", lambda p: ellipsoid(p, (-0.015, 1.405, 0), (0.085, 0.092, 0.070)), lambda c: painted(c, GREEN * 0.8, MOSS), 90)
        self.frond("Body", (0.115, 1.455, 0), (-0.140, 1.600, 0), 0.040, IVORY, (0.5, 0.85, 0), 90, -0.8, -5.0, 0.012, GOLD)
        for s in (1, -1):
            self.frond("Body", (0.080, 1.440, s * 0.030), (-0.255, 1.640, s * 0.070), 0.056, crest[0], (0.45, 0.8, s * 0.5), 100, -0.6, -4.0, 0.010, GOLD)
            self.frond("Body", (0.040, 1.400, s * 0.055), (-0.265, 1.490, s * 0.130), 0.050, crest[1], (0.3, 0.6, s * 0.8), 90, -0.6, -4.0, 0.009, IVORY)
        # Belt and split skirt
        turns = [k * 2 * pi / 20 for k in range(21)]
        m.part("Body", "Main", tubes([[(0.078 * cos(a) - 0.005, 0.862 - 0.030 * cos(a) + 0.006 * sin(a * 5 + o), 0.106 * sin(a), 0.012) for a in turns] for o in (0, pi)], 0.004), gilded, 180)
        m.hang("Loose_Skirt_1", (0, 0.86, 0))
        self.frond("Loose_Skirt_1", (0.085, 0.850, 0), (0.150, 0.440, 0), 0.066, CLOTH, (1, 0.2, 0), 90, 0.0, -2.0, sway=True)
        for s in (1, -1):
            self.frond("Loose_Skirt_1", (0.020, 0.850, s * 0.108), (-0.060, 0.330, s * 0.270), 0.100, GREEN, (0.4, 0.2, s), 100, 0.3, -1.5, edge=GOLD, sway=True)
            self.frond("Loose_Skirt_1", (-0.060, 0.850, s * 0.085), (-0.290, 0.220, s * 0.210), 0.115, lining, (-0.9, 0.3, s * 0.6), 110, 0.4, -1.5, sway=True)
        self.frond("Loose_Skirt_1", (-0.085, 0.850, 0), (-0.330, 0.200, 0), 0.115, CLOTH, (-1, -0.3, 0), 110, 0.3, -1.5, sway=True)
        for name, s, x in (("LegL", -1, stride), ("LegR", 1, -stride)):
            hip, knee, ankle = (0, 0.800, s * 0.065), (0.055 + x, 0.440, s * 0.105), (-0.035 + x * 1.3, 0.090, s * 0.130)
            m.node(name, hip)
            self.limb(name, hip, knee, ankle, (0.064, 0.036, 0.025), 220, 0.35)
            self.frond(name, mid(hip, knee, 0.12, (0.050, 0, s * 0.012)), mid(knee, hip, 0.05, (0.030, 0, 0)), 0.046, IVORY, (1, 0.2, s * 0.35), 70, -0.3, -4.0, 0.009, GOLD)
            self.frond(name, mid(knee, ankle, 0.95, (0.030, 0, 0)), mid(knee, hip, 0.16, (0.050, 0, 0)), 0.040, IVORY, (1, 0.1, 0), 80, 0.0, -6.0, 0.010, GOLD)
            m.part(name, "Main", lambda p, k=knee: ellipsoid(p, (k[0] + 0.044, k[1] + 0.006, k[2]), (0.018, 0.030, 0.020)), lambda c: (gilded(c), over(c, step(0.016, 0.011, length(c.p[:, 1:] - T(knee[1] + 0.006, knee[2]))), shine, LIME)), 44)
            foot = tubes([[(*ankle, 0.028), (ankle[0] + 0.015, 0.035, ankle[2], 0.030), (ankle[0] + 0.110, 0.022, ankle[2] + s * 0.012, 0.018), (ankle[0] + 0.170, 0.030, ankle[2] + s * 0.016, 0.003)], [(ankle[0], 0.050, ankle[2], 0.026), (ankle[0] - 0.050, 0.020, ankle[2], 0.012)]], 0.015)
            m.part(name, "Main", foot, self.husk, 90)

    def slim_arm(self, node, s, elbow, hand, grip=True):
        m, shoulder = self.m, (0, 1.150, s * 0.135)
        m.node(node, shoulder)
        self.limb(node, shoulder, elbow, hand, (0.036, 0.026, 0.020), 170, 0.3)
        face = (0.5, 0.5, s)
        self.frond(node, mid(hand, elbow, 0.10, (0, 0.014, s * 0.014)), mid(elbow, hand, -0.42, (0, 0.03, s * 0.02)), 0.038, IVORY, face, 80, 0.0, -6.0, 0.010, GOLD)
        x, y, z = hand
        if grip:
            fingers = tubes([[(x + 0.018, y + o, z - s * 0.014, 0.0085), (x + 0.026, y + o, z + s * 0.012, 0.0075)] for o in (-0.021, -0.007, 0.007, 0.021)], 0.003)
        else:
            fingers = tubes([[(x, y, z + o, 0.0090), (x + 0.030, y - 0.045, z + 1.4 * o, 0.0080), (x + 0.050, y - 0.080, z + 1.3 * o, 0.002)] for o in (-0.018, -0.006, 0.006, 0.018)], 0.003)
        m.part(node, "Main", lambda p, f=fingers: smin(ellipsoid(p, hand, (0.024, 0.030, 0.020)), f(p), 0.006), lambda c: painted(c, hexa("8f6f42"), BARK * 0.7), 90)


@sculpture
def elf_sylvan_stalker(m):
    """A huntress with a long thorn of a blade trailing low behind her."""
    m.scale = 1.0, 0.97, 1.0
    m.thrift = 0.92
    k = Lady(m)
    k.figure(ORCHID, (GREEN, ORCHID), 0.11)
    k.slim_arm("ArmL", -1, (0.060, 0.960, -0.270), (0.150, 0.790, -0.300), False)
    k.slim_arm("ArmR", 1, (-0.090, 0.965, 0.255), (-0.080, 0.770, 0.330))
    hand, way = T(-0.065, 0.765, 0.330), T(-0.60, -0.78, 0.18)
    way = way / length(way)
    spot = lambda d: tuple((hand + way * d).tolist())
    m.part("ArmR", "Main", tubes([[(*spot(-0.080), 0.004), (*spot(-0.055), 0.013), (*spot(0.055), 0.013)]]), gilded, 50)
    k.frond("ArmR", spot(0.045), spot(0.640), 0.046, GREEN, (0, 0, 1), 170, 0, 0, 0.013, hexa("f4ffd2"), True, tip_=0.50)
    for side in (1, -1):  # guard and barbs
        off = T(0.78, -0.60, 0) * side
        k.thorns("ArmR", [[(*spot(0.050), 0.013), (*(hand + way * 0.030 + off * 0.060).tolist(), 0.010), (*(hand + way * -0.035 + off * 0.095).tolist(), 0.002)],
                          [(*spot(0.170), 0.012), (*(hand + way * 0.150 + off * 0.060).tolist(), 0.008), (*(hand + way * 0.080 + off * 0.080).tolist(), 0.002)]])


@sculpture
def elf_vineweaver(m):
    """An archer at full draw, with a living bow of twisted vine."""
    m.scale = 1.0, 0.97, 1.0
    m.thrift = 0.88
    k = Lady(m)
    k.figure(ORCHID, (GREEN, ORCHID), 0.12)
    k.slim_arm("ArmL", -1, (0.230, 1.120, -0.205), (0.440, 1.150, -0.150))
    k.slim_arm("ArmR", 1, (-0.160, 1.170, 0.265), (0.055, 1.205, 0.120))
    # The bow stands in the left hand; both halves twist round each other and end in curls
    x, y, z = 0.455, 1.150, -0.150
    stems = []
    for s in (1, -1):
        for o in (0.0, pi):
            stems.append(spline([(x, y + s * 0.02, z, 0.017), (x + 0.045, y + s * 0.13, z + 0.014 * cos(o), 0.020), (x + 0.020, y + s * 0.28, z - 0.014 * cos(o), 0.016),
                                 (x - 0.090, y + s * 0.42, z + 0.006 * cos(o), 0.011)] + ([(x - 0.060, y + s * 0.50, z, 0.008), (x + 0.010, y + s * 0.495, z, 0.006), (x - 0.005, y + s * 0.455, z, 0.002)] if o == 0 else [(x - 0.150, y + s * 0.485, z, 0.002)]), 4))
        k.frond("ArmL", (x + 0.050, y + s * 0.150, z), (x + 0.080, y + s * 0.330, z), 0.028, GREEN, (0, 0, 1), 50, 0, 0, 0.008, LIME)
        k.frond("ArmL", (x + 0.010, y + s * 0.300, z), (x + 0.075, y + s * 0.440, z), 0.022, GREEN, (0, 0, 1), 44, 0, 0, 0.008, LIME)
    vine = tubes(stems, 0.005)

    def green(c):
        painted(c, GREEN, MOSS, LIME)
        c.albedo = c.albedo * (0.55 + 0.75 * noise(vine(c.p, True)[1], 90, 2))[:, None]
        c.glow = LIME * (0.22 * step(0.5, 0.8, noise(vine(c.p, True)[1], 90, 2)))[:, None]
    m.part("ArmL", "Main", vine, green, 420, lambda p: 0.004 * noise(vine(p, True)[1], 90, 2), 150)
    m.part("ArmL", "Main", lambda p: ellipsoid(p, (x + 0.012, y, z), (0.026, 0.040, 0.026)), gilded, 60)
    # String to the cheek, and the arrow
    nock = (0.075, 1.215, 0.095)
    for s in (1, -1):
        m.part("ArmL", "Main", tubes([[(x - 0.090, y + s * 0.420, z, 0.0065), (*nock, 0.0065)]]), lambda c: shine(c, hexa("e6ffb0"), 0.6), 48, grid=170)
    tip = (0.620, 1.142, -0.175)
    m.part("ArmL", "Main", tubes([[(*nock, 0.010), (*tip, 0.010)]]), lambda c: painted(c, IVORY), 64, grid=150)
    for face in ((0, 1, 0), (0, 0.2, 1)):
        k.frond("ArmL", mid(tip, nock, 0.03), (0.715, 1.129, -0.205), 0.030, LIME, face, 44, 0, 0, 0.007, hexa("f4ffd2"), True)


@sculpture
def elf_bloomcaster(m):
    """A mage in violet with a lotus of light floating over her raised hand."""
    m.scale = 1.0, 0.97, 1.0
    m.thrift = 0.90
    k = Lady(m)
    k.figure(VIOLET, (IVORY, ORCHID), 0.08)
    k.slim_arm("ArmL", -1, (-0.060, 0.960, -0.250), (0.010, 0.760, -0.320), False)
    k.slim_arm("ArmR", 1, (0.130, 0.970, 0.250), (0.300, 1.120, 0.255))
    x, y, z = 0.330, 1.225, 0.255
    m.part("ArmR", "Main", lambda p: ellipsoid(p, (x, y + 0.115, z), (0.055, 0.105, 0.055)), lambda c: (shine(c, ORCHID), setattr(c, "glow", mix(hexa("ffe9ff").expand(len(c.p), 3), hexa("e27bff").expand(len(c.p), 3), step(y + 0.06, y + 0.21, c.p[:, 1])))), 100)

    def lit(root, tip, wide, face, colour, tris):
        k.frond("ArmR", root, tip, wide, colour, face, tris, 0.0, 3.5, 0.007, PALE)
        part, high = m.parts[-1], tip[1] - root[1]
        plain = part.paint

        def paint(c):
            plain(c)
            c.glow = mix(hexa("ff9cf4").expand(len(c.p), 3), hexa("7a1fc8").expand(len(c.p), 3), step(0.0, high, c.p[:, 1] - root[1])) * 0.55
        part.paint = paint
    for ring, (count, out, high, wide) in enumerate(((5, 0.085, 0.280, 0.060), (6, 0.165, 0.200, 0.062))):
        for n in range(count):
            a = 2 * pi * n / count + 0.5 * ring
            lit((x + 0.018 * cos(a), y, z + 0.018 * sin(a)), (x + out * cos(a), y + high, z + out * sin(a)), wide, (-cos(a), 0.4, -sin(a)), VIOLET if ring else ORCHID, 60)
    for n in range(4):
        a = 2 * pi * n / 4 + 0.3
        k.frond("ArmR", (x, y - 0.035, z), (x + 0.140 * cos(a), y + 0.050, z + 0.140 * sin(a)), 0.034, GREEN, (-cos(a), 1.5, -sin(a)), 44, 0.0, 3.0, 0.007, GOLD)
    m.part("ArmR", "Main", tubes([spline([(x, y - 0.010, z, 0.016), (x - 0.010, y - 0.060, z, 0.010), (x - 0.025, y - 0.100, z, 0.004)], 3)]), gilded, 44)
    for n, (dx, dy, dz) in enumerate(((-0.10, 0.32, 0.05), (0.09, 0.34, -0.06), (0.02, 0.38, 0.09))):  # sparks
        m.part("ArmR", "Main", lambda p, c=(x + dx, y + dy, z + dz): length(p - T(*c)) - 0.013, lambda c: shine(c, PALE), 20)


# --- the giants ---------------------------------------------------------------------------------

class Giant(Grown):
    """A hulk of bark: huge shoulders over a narrow waist. Made 1.5 high."""

    def trunk(self, chest=0.185, stoop=0.05, hips=0.11, green=0.55, tris=620):
        x = stoop
        self.sinew("Body", [[(-0.01, 0.660, 0, hips), (0.0, 0.790, 0, hips * 0.88), (x * 0.6, 0.930, 0, chest * 0.82), (x, 1.060, 0, chest)],
                            [(x, 1.090, 0.06, chest * 0.80), (x * 0.8, 1.130, 0.235, chest * 0.62)], [(x, 1.090, -0.06, chest * 0.80), (x * 0.8, 1.130, -0.235, chest * 0.62)],
                            [(0, 0.670, 0.03, hips * 0.9), (0, 0.650, 0.125, hips * 0.80)], [(0, 0.670, -0.03, hips * 0.9), (0, 0.650, -0.125, hips * 0.80)]], tris, 0.05, green, 130)
        f = x + chest
        for s in (1, -1):
            self.frond("Body", (f - 0.030, 1.180, s * 0.175), (f + 0.018, 0.985, s * 0.014), 0.080, IVORY, (1, 0.1, s * 0.35), 80, -0.3, -2.5, 0.012, GREEN)
            self.frond("Body", (f - 0.060, 1.010, s * 0.150), (f - 0.055, 0.820, s * 0.012), 0.066, GREEN, (1, -0.2, s * 0.4), 70, -0.3, -2.5, 0.011, GOLD)
            self.frond("Body", (0.060, 0.760, s * 0.115), (0.115, 0.600, s * 0.020), 0.056, IVORY, (1, 0.2, s * 0.4), 60, -0.3, -3.0, 0.011, GREEN)
            self.frond("Body", (-0.030, 0.760, s * 0.110), (-0.050, 0.555, s * 0.225), 0.070, IVORY, (0.1, 0.4, s), 60, 0.3, -2.5, 0.011, GREEN)
        self.frond("Body", (0.105, 0.735, 0), (0.130, 0.480, 0), 0.060, CLOTH, (1, 0.1, 0), 70, 0, -3.0, 0.011)
        self.heart((f + 0.002, 0.985, 0), 0.036)
        self.cracks("Body", [spline([(f - 0.004, 0.940, 0), (f - 0.035, 0.870, s * 0.030), (f - 0.075, 0.800, s * 0.010)], 2) for s in (1, -1)] + [spline([(f + 0.000, 1.010, 0), (f - 0.005, 1.075, s * 0.060), (f - 0.040, 1.130, s * 0.120)], 2) for s in (1, -1)])

    def shingles(self, s, rows=3, long=0.30, wide=0.115, lift=0.0, node="Body", x=0.05, tris=70):
        """Shoulder plates of layered bark, each row under the last, with the team's colour on the outermost."""
        for k in range(rows):
            y, out = 1.300 + lift - 0.055 * k, 0.130 + 0.050 * k
            for j, yaw in enumerate((-46, 0, 46)):
                a = yaw * pi / 180
                root = (x + 0.055 * sin(a), y, s * (out + 0.030 * cos(a)))
                tip = (x + long * 0.85 * sin(a), y - 0.085 - 0.045 * k, s * (out + long * cos(a) * 0.95))
                colour = CLOTH if k == rows - 1 or (k == 0 and j == 1) else IVORY
                self.frond(node, root, tip, wide, colour, (0.35 * sin(a), 1, s * 0.35), tris, -0.9, -1.8, 0.013, *(() if colour is CLOTH else (GREEN,)))

    def mantle(self, s, over=None):
        """Broad leaves of the team's colour down the back and beside the loins, and over a shoulder where `over` is its height."""
        self.frond("Body", (-0.150, 1.200, s * 0.070), (-0.270, 0.700, s * 0.185), 0.165, CLOTH, (-1, 0.25, s * 0.25), 130, 0.3, -2.0, 0.014)
        self.frond("Body", (0.085, 0.760, s * 0.060), (0.170, 0.430, s * 0.085), 0.090, CLOTH, (1, 0.1, s * 0.3), 80, 0, -2.6, 0.012)
        if over is not None:
            self.frond("Body", (0.030, over, s * 0.130), (0.020, over - 0.190, s * 0.500), 0.170, CLOTH, (0.1, 1, s * 0.4), 130, -0.9, -1.6, 0.014)

    def crown(self, horns, centre=(0.20, 1.235, 0), tilt=-14, size=0.86):
        """A sunk wooden face under horns, each given for one side by its points."""
        self.mask("Body", centre, tilt, size)
        for path in horns:
            for s in (1, -1):
                self.m.part("Body", "Main", tubes([spline([(x, y, s * z, r) for x, y, z, r in path], 4)], 0.004), lambda c: self.husk(c), 60)

    def great_arm(self, node, s, elbow, hand, thick=1.0, shoulder=(0.030, 1.130, 0.300), bracer=True, tris=260):
        a = (shoulder[0], shoulder[1], s * shoulder[2])
        self.m.node(node, a)
        self.limb(node, a, elbow, hand, (0.092 * thick, 0.066 * thick, 0.050 * thick), tris, 0.45)
        if bracer:
            axis = along(elbow, hand)
            for turn, colour in ((0, IVORY), (110, IVORY), (-110, GREEN)):
                out = T(cos(turn * pi / 180), 0, sin(turn * pi / 180))
                back = axis(torch.zeros(1, 3))[0]  # the origin in the forearm's frame gives its turn
                axes = torch.stack([axis(T(1, 0, 0)[None])[0] - back, axis(T(0, 1, 0)[None])[0] - back, axis(T(0, 0, 1)[None])[0] - back])
                o = (axes @ out).tolist()
                root = mid(hand, elbow, 0.05, [v * 0.050 * thick for v in o])
                tip = mid(elbow, hand, -0.38, [v * 0.120 * thick for v in o])
                self.frond(node, root, tip, 0.072 * thick, colour, o, 70, 0.2, -3.5, 0.012, GOLD if colour is GREEN else GREEN)

    def great_leg(self, name, s, knee, ankle, thick=1.0, hip=(0, 0.660, 0.120), tris=280):
        a = (hip[0], hip[1], s * hip[2])
        self.m.node(name, a)
        self.limb(name, a, knee, ankle, (0.098 * thick, 0.070 * thick, 0.052 * thick), tris, 0.5)
        self.frond(name, mid(a, knee, 0.05, (0.080 * thick, 0, s * 0.035)), mid(knee, a, 0.02, (0.055 * thick, 0, s * 0.01)), 0.070 * thick, IVORY, (1, 0.1, s * 0.4), 70, -0.2, -3.0, 0.012, GREEN)
        self.frond(name, mid(ankle, knee, 0.02, (0.045 * thick, 0, 0)), mid(knee, ankle, -0.24, (0.080 * thick, 0, 0)), 0.064 * thick, IVORY, (1, 0.1, 0), 80, 0.0, -4.0, 0.012, GOLD)
        self.cracks(name, [[(knee[0] + 0.066 * thick, knee[1] + 0.03, knee[2] - s * 0.020), (knee[0] + 0.072 * thick, knee[1] - 0.03, knee[2] + s * 0.012)]], 0.012 * thick)
        self.rootfoot(name, ankle, 1.25 * thick)

    def leaf_sword(self, node, hand, way, long, wide):
        hand, way = T(*hand), T(*way)
        way = way / length(way)
        spot = lambda d: tuple((hand + way * d).tolist())
        self.m.part(node, "Main", tubes([[(*spot(-0.110), 0.006), (*spot(-0.080), 0.022), (*spot(0.080), 0.022)]]), lambda c: painted(c, BARK), 50)
        self.frond(node, spot(0.050), spot(long), wide, GREEN, (0, 0, 1), 180, 0, 0, 0.018, IVORY, True, tip_=0.55)
        off = T(-float(way[1]), float(way[0]), 0)
        self.thorns(node, [[(*spot(0.060), 0.022), (*(hand + way * 0.040 + off * d * 0.09).tolist(), 0.016), (*(hand - way * 0.030 + off * d * 0.150).tolist(), 0.003)] for d in (1, -1)], 40)


@sculpture
def elf_briar_guardian(m):
    """A horned bark warrior behind a tall shield of layered wood, a short leaf sword in the other hand."""
    m.scale = 1.0, 0.98, 1.0
    m.thrift = 0.74
    k = Giant(m)
    k.trunk(0.160, 0.055, 0.100)
    for s in (1, -1):
        k.shingles(s, 2, 0.240, 0.100, -0.030)
    k.crown([[(0.150, 1.330, 0.050, 0.030), (0.110, 1.420, 0.130, 0.026), (0.130, 1.560, 0.175, 0.003)], [(0.115, 1.400, 0.115, 0.018), (0.050, 1.470, 0.170, 0.012), (0.050, 1.540, 0.200, 0.002)],
             [(0.210, 1.360, 0.020, 0.022), (0.150, 1.460, 0.040, 0.014), (0.120, 1.520, 0.050, 0.002)]], (0.205, 1.245, 0), -14, 0.78)
    k.great_arm("ArmR", 1, (-0.010, 0.900, 0.420), (0.140, 0.720, 0.430), 0.86)
    k.leaf_sword("ArmR", (0.165, 0.700, 0.430), (0.80, -0.60, 0), 0.470, 0.070)
    k.claws("ArmR", (0.150, 0.730, 0.430), 0.75, 1, (0.6, -0.5))
    k.great_arm("ArmL", -1, (0.050, 0.900, -0.400), (0.230, 0.800, -0.380), 0.86, bracer=False)
    # The shield: long shingles of bark round a green seam
    for (y0, z0), (y1, z1), wide, x, colour in (((0.200, 0.020), (1.280, -0.030), 0.140, 0.345, IVORY), ((0.280, 0.120), (1.130, 0.150), 0.100, 0.325, IVORY), ((0.250, -0.110), (1.160, -0.170), 0.105, 0.325, IVORY),
                                                ((0.420, 0.055), (1.060, 0.050), 0.066, 0.372, CLOTH), ((0.380, -0.070), (1.020, -0.090), 0.066, 0.370, CLOTH), ((0.130, 0.010), (0.620, 0.020), 0.090, 0.362, IVORY)):
        k.frond("ArmL", (x, y0, -0.385 + z0), (x - 0.045, y1, -0.385 + z1), wide, colour, (1, 0.05, -0.18), 110, -0.10, -1.6, 0.017, *(() if colour is CLOTH else (GREEN,)), tip_=0.80)
    k.cracks("ArmL", [spline([(0.385, 0.560, -0.385), (0.398, 0.760, -0.375), (0.376, 0.960, -0.390)], 3)], 0.018)
    k.great_leg("LegL", -1, (0.140, 0.390, -0.215), (0.030, 0.110, -0.240), 0.86)
    k.great_leg("LegR", 1, (0.070, 0.385, 0.215), (-0.100, 0.110, 0.250), 0.86)


@sculpture
def elf_rootbound(m):
    """A stooping lump of knotted roots whose claws nearly drag on the ground."""
    m.scale, m.reach = (1.30, 1.34, 1.30), 1.3
    m.thrift = 0.74
    k = Giant(m)
    k.trunk(0.205, 0.090, 0.115, 0.35)
    for s in (1, -1):
        k.shingles(s, 2, 0.225, 0.110, -0.020, x=0.02)
        k.mantle(s, 1.345)
        # Knots of root over the shoulders, moss in between
        k.sinew("Body", [spline([(0.200, 1.090, s * 0.080, 0.030), (0.120, 1.260, s * 0.170, 0.040), (-0.060, 1.270, s * 0.210, 0.040), (-0.140, 1.060, s * 0.150, 0.026)], 3),
                         spline([(0.220, 1.000, s * 0.040, 0.022), (0.215, 1.080, s * 0.150, 0.032), (0.130, 1.120, s * 0.260, 0.030)], 3)], 150, 0.012, 0.15)
    k.crown([[(0.230, 1.300, 0.050, 0.024), (0.200, 1.380, 0.090, 0.016), (0.215, 1.450, 0.105, 0.002)]], (0.275, 1.190, 0), -20, 0.72)
    k.thorns("Body", [[(-0.080 + 0.05 * (n % 2), 1.180 + 0.03 * (n % 3), z, 0.034), (-0.150, 1.330, 1.15 * z, 0.022), (-0.190 + 0.05 * (n % 2), 1.440 + 0.045 * (n % 3 - 1), 1.3 * z, 0.003)] for n, z in enumerate((-0.200, -0.110, -0.020, 0.080, 0.170, 0.230))], 40)
    for node, s in (("ArmL", -1), ("ArmR", 1)):
        elbow, hand = (0.030, 0.800, s * 0.460), (0.180, 0.470, s * 0.440)
        k.great_arm(node, s, elbow, hand, 1.12, (0.060, 1.110, 0.320))
        k.claws(node, (0.195, 0.420, s * 0.440), 1.35, s, (0.8, -0.95))
        k.thorns(node, [[(elbow[0] - 0.03, elbow[1], elbow[2], 0.040), (elbow[0] - 0.110, elbow[1] + 0.060, elbow[2] + s * 0.02, 0.022), (elbow[0] - 0.150, elbow[1] + 0.160, elbow[2] + s * 0.03, 0.003)]], 40)
    k.great_leg("LegL", -1, (0.120, 0.360, -0.210), (0.020, 0.120, -0.235), 1.12, (0, 0.620, 0.125))
    k.great_leg("LegR", 1, (0.080, 0.360, 0.215), (-0.060, 0.120, 0.240), 1.12, (0, 0.620, 0.125))


@sculpture
def elf_ironbark(m):
    """A bark knight, crowned, with shoulders of layered shingles and a blade grown as a leaf."""
    m.scale, m.reach = (1.28, 1.28, 1.28), 1.3
    m.thrift = 0.70
    k = Giant(m)
    k.trunk(0.190, 0.040, 0.098)
    for s in (1, -1):
        k.shingles(s, 3, 0.290, 0.112, 0.030)
        k.frond("Body", (0.020, 1.300, s * 0.130), (-0.060, 1.520, s * 0.330), 0.056, IVORY, (0.6, 0.6, -s * 0.5), 70, 0.4, -3.0, 0.012, GOLD)
    k.crown([[(0.180, 1.400, 0.045, 0.026), (0.110, 1.500, 0.085, 0.020), (0.100, 1.610, 0.110, 0.003)], [(0.140, 1.385, 0.080, 0.024), (0.040, 1.450, 0.150, 0.018), (-0.010, 1.560, 0.180, 0.003)],
             [(0.215, 1.420, 0.010, 0.020), (0.170, 1.530, 0.018, 0.014), (0.160, 1.620, 0.020, 0.002)]], (0.190, 1.300, 0), -12, 0.82)
    k.great_arm("ArmL", -1, (0.020, 0.880, -0.440), (0.140, 0.650, -0.420), 1.05)
    k.claws("ArmL", (0.150, 0.610, -0.420), 1.05, -1, (0.7, -0.8))
    k.great_arm("ArmR", 1, (-0.030, 0.890, 0.440), (0.120, 0.690, 0.450), 1.05)
    k.leaf_sword("ArmR", (0.145, 0.660, 0.450), (0.76, -0.62, 0), 0.640, 0.085)
    k.claws("ArmR", (0.130, 0.695, 0.450), 0.95, 1, (0.6, -0.5))
    k.great_leg("LegL", -1, (0.120, 0.385, -0.210), (0.010, 0.115, -0.240), 1.0)
    k.great_leg("LegR", 1, (0.080, 0.385, 0.215), (-0.080, 0.115, 0.250), 1.0)


@sculpture
def elf_treant_colossus(m):
    """A tree giant with violet blossom on its shoulders and moss hanging under it."""
    m.scale, m.reach = (2.30, 2.38, 2.30), 2.2
    m.thrift = 0.62
    k = Giant(m)
    k.trunk(0.195, 0.050, 0.112)
    k.heart((0.252, 1.000, 0), 0.050)
    k.crown([[(0.150, 1.370, 0.060, 0.028), (0.110, 1.450, 0.120, 0.022), (0.150, 1.545, 0.135, 0.003)], [(0.200, 1.380, 0.018, 0.022), (0.130, 1.470, 0.035, 0.014), (0.110, 1.520, 0.040, 0.002)]], (0.195, 1.275, 0), -12, 0.80)
    for s in (1, -1):
        k.great_arm("ArmL" if s < 0 else "ArmR", s, (0.020, 0.860, s * 0.470), (0.150, 0.560, s * 0.480), 1.12, (0.030, 1.150, 0.310), tris=300)
        node = "ArmL" if s < 0 else "ArmR"
        k.claws(node, (0.165, 0.510, s * 0.480), 1.30, s, (0.7, -0.9))
        # Blossom: a heap of round clusters, moss below them
        spots = [(0.000, 1.330, 0.340, 0.125), (0.110, 1.300, 0.300, 0.095), (-0.110, 1.320, 0.320, 0.100), (0.040, 1.270, 0.440, 0.100), (-0.070, 1.270, 0.450, 0.095), (0.020, 1.410, 0.270, 0.080), (-0.060, 1.400, 0.250, 0.075)]
        cloud = lambda p, s=s: (torch.stack([ellipsoid(p, (x, y, s * z), (r, r * 0.72, r)) for x, y, z, r in spots], 1).amin(1) - 0.045 * (0.72 - cells(p, 11)[0]).clamp(min=0)) * 0.65
        leafy = lambda p: cells(p, 15)

        def petals(c):
            first, second, tone = leafy(c.p)
            painted(c, mix(hexa("9a45cc").expand(len(c.p), 3), hexa("e08be8").expand(len(c.p), 3), tone), DEEP, PALE)
            c.albedo = c.albedo * ((1.45 - 0.6 * first.clamp(max=0.75)) * (1.15 - 0.45 * step(0.35, 0.95, cells(c.p, 11)[0])))[:, None]
            c.albedo = mix(c.albedo, hexa("fff0c8").expand(len(c.p), 3), step(0.10, 0.05, first) * (tone > 0.5))
            c.glow = c.albedo * 0.12
        m.part("Body", "Main", cloud, petals, 620, lambda p: 0.030 * (0.6 - leafy(p)[0]).clamp(min=0) + 0.012 * noise(p, 40, 2), 140)
        k.mantle(s)
        k.frond("Body", (0.060, 1.250, s * 0.200), (0.110, 1.120, s * 0.480), 0.150, CLOTH, (0.5, 1, s * 0.3), 110, -0.8, -1.4, 0.014)
        k.frond("Body", (-0.060, 1.250, s * 0.200), (-0.130, 1.120, s * 0.470), 0.150, CLOTH, (-0.5, 1, s * 0.3), 110, -0.8, -1.4, 0.014)
        strands = [spline([(x, 1.225, s * z, 0.022), (x * 1.05, 1.140 - 0.02 * (n % 2), s * (z + 0.010), 0.017), (x * 1.05, 1.060 - 0.055 * (n % 3), s * (z + 0.012), 0.003)], 2) for n, (x, z) in enumerate(((0.170, 0.330), (0.130, 0.420), (0.070, 0.500), (0.0, 0.535), (-0.070, 0.520), (-0.140, 0.450), (-0.180, 0.350)))]
        m.part("Body", "Main", tubes(strands, 0.004), lambda c: painted(c, GREEN * 0.8, MOSS, hexa("b4d94f")), 210)
    # A crest of blossom behind the face
    tuft = lambda p: torch.minimum(ellipsoid(p, (0.010, 1.420, 0.045), (0.090, 0.070, 0.080)), ellipsoid(p, (-0.030, 1.400, -0.050), (0.095, 0.070, 0.080)))
    m.part("Body", "Main", tuft, petals, 160, lambda p: 0.030 * (0.6 - cells(p, 15)[0]).clamp(min=0), 130)
    k.great_leg("LegL", -1, (0.110, 0.370, -0.215), (0.010, 0.120, -0.240), 1.20, tris=300)
    k.great_leg("LegR", 1, (0.080, 0.370, 0.215), (-0.060, 0.120, 0.245), 1.20, tris=300)


# --- mushrooms and the flytrap ------------------------------------------------------------------

@sculpture
def elf_sporeling(m):
    """A stumpy thing under a glowing cap wider than it is tall, about to throw a ball of spores."""
    m.scale = 1.0, 1.0, 1.0
    m.thrift = 0.95
    k = Grown(m)
    k.dome("Body", lambda p: turned(p, (-0.010, 1.080, 0), rz=-5), 0.500, 0.390, tris=560, spots=9)
    k.stalk("Body", (0.0, 0.800, 0), (-0.005, 1.090, 0), 0.105, 0.095, 120)
    k.sinew("Body", [[(-0.010, 0.420, 0, 0.140), (0.0, 0.560, 0, 0.165), (0.0, 0.720, 0, 0.130), (0.0, 0.840, 0, 0.090)], [(0.0, 0.690, 0, 0.09), (0.0, 0.690, 0.150, 0.066)], [(0.0, 0.690, 0, 0.09), (0.0, 0.690, -0.150, 0.066)]], 340, 0.05, 0.45)
    # Face: a dark hollow with two hot eyes under a ragged brow
    face = lambda p: ellipsoid(p, (0.085, 0.735, 0), (0.082, 0.080, 0.092))
    m.part("Body", "Main", face, lambda c: painted(c, hexa("1b1512"), hexa("0b0908")), 90)
    for s in (1, -1):
        m.part("Body", "Main", lambda p, s=s: ellipsoid(turned(p, (0.150, 0.752, s * 0.038), rx=s * 28), (0, 0, 0), (0.017, 0.013, 0.024)), lambda c: (shine(c, LIME), over(c, step(0.012, 0.006, length(c.p[:, 1:].abs() - T(0.752, 0.038))), shine, hexa("fbffd8"))), 44, density=2.0)
        k.frond("Body", (0.170, 0.775, s * 0.006), (0.105, 0.860, s * 0.120), 0.030, IVORY, (1, 0.4, s * 0.3), 50, 0, -4.0, 0.012, GREEN)
        k.frond("Body", (0.060, 0.690, s * 0.050), (0.060, 0.610, s * 0.290), 0.076, CLOTH, (0.7, 0.8, s * 0.3), 70, -0.8, -3.0, 0.010)
        k.frond("Body", (0.140, 0.655, s * 0.080), (0.165, 0.440, s * 0.012), 0.060, GREEN, (1, 0, s * 0.4), 60, -0.4, -3.0, 0.010, GOLD)
    k.frond("Body", (-0.110, 0.800, 0), (-0.190, 0.380, 0), 0.130, CLOTH, (-1, 0.2, 0), 80, 0.2, -2.0, 0.011)
    k.heart((0.168, 0.560, 0), 0.020)
    m.node("ArmL", (0.0, 0.690, -0.170))
    k.limb("ArmL", (0.0, 0.690, -0.170), (0.040, 0.560, -0.330), (0.180, 0.640, -0.370), (0.050, 0.040, 0.034), 160)
    k.claws("ArmL", (0.195, 0.655, -0.370), 0.80, -1, (0.6, 0.55))
    m.node("ArmR", (0.0, 0.690, 0.170))
    k.limb("ArmR", (0.0, 0.690, 0.170), (0.020, 0.540, 0.330), (0.170, 0.590, 0.385), (0.050, 0.042, 0.036), 160)
    k.claws("ArmR", (0.190, 0.600, 0.385), 0.90, 1, (0.9, 0.45))
    ball = (0.265, 0.745, 0.385)

    def spores(c):
        first, second, tone = cells(c.p, 17)
        painted(c, VIOLET, DEEP, ORCHID)
        core = step(0.40, 0.15, first)
        c.glow = mix(hexa("5a169a").expand(len(c.p), 3) * 0.6, hexa("ffb8ff").expand(len(c.p), 3), core * (0.35 + 0.65 * tone))
    m.part("ArmR", "Main", lambda p: length(p - T(*ball)) - 0.118, spores, 260, lambda p: 0.026 * (0.55 - cells(p, 17)[0]).clamp(min=0), 120, 1.2)
    # Spores adrift, on the body so that they go along
    for x, y, z, r in ((0.33, 0.93, 0.30, 0.016), (0.24, 0.96, 0.48, 0.012), (0.36, 0.62, 0.20, 0.012), (0.20, 0.86, -0.36, 0.014), (-0.25, 0.70, 0.36, 0.013), (-0.22, 0.80, -0.32, 0.012), (0.30, 0.85, -0.12, 0.011)):
        m.part("Body", "Main", lambda p, c=(x, y, z), r=r: length(p - T(*c)) - r, lambda c: shine(c, ORCHID), 20)
    for name, s in (("LegL", -1), ("LegR", 1)):
        hip, knee, ankle = (-0.010, 0.420, s * 0.095), (0.070, 0.250, s * 0.200), (-0.010, 0.085, s * 0.215)
        m.node(name, hip)
        k.limb(name, hip, knee, ankle, (0.080, 0.062, 0.050), 170)
        k.frond(name, mid(ankle, knee, 0.0, (0.045, 0, 0)), (0.125, 0.330, s * 0.205), 0.052, IVORY, (1, 0.2, 0), 50, 0, -4.0, 0.011, GREEN)
        k.rootfoot(name, ankle, 1.05)


@sculpture
def elf_spore_titan(m):
    """A bark beast on all fours with three glowing mushrooms growing from its back."""
    m.scale, m.reach = (2.20, 2.30, 2.20), 2.2
    m.thrift = 0.78
    k = Grown(m)
    # The biggest cap is wider than the body
    for place, r, high, root, seed, tris in (((-0.100, 1.300, 0.060), 0.430, 0.270, (-0.060, 0.820, 0.030), 0.0, 480), ((-0.060, 1.060, -0.390), 0.255, 0.165, (-0.060, 0.800, -0.110), 2.0, 260), ((-0.300, 0.980, 0.400), 0.200, 0.135, (-0.200, 0.770, 0.120), 4.0, 220)):
        x, y, z = place
        lean = -14 if z < 0 else 14 if z > 0.2 else 3
        k.dome("Body", lambda p, c=place, a=lean: turned(p, c, rx=a, rz=6), r, high, tris=tris, seed=seed)
        k.stalk("Body", root, (x, y + 0.02, z), r * 0.30, r * 0.20, 110)
    k.sinew("Body", [[(-0.300, 0.560, 0, 0.125), (-0.150, 0.670, 0, 0.165), (0.050, 0.720, 0, 0.185), (0.210, 0.720, 0, 0.130)], [(0.080, 0.740, 0.05, 0.13), (0.090, 0.740, 0.215, 0.100)], [(0.080, 0.740, -0.05, 0.13), (0.090, 0.740, -0.215, 0.100)],
                     [(-0.270, 0.560, 0.03, 0.11), (-0.270, 0.545, 0.150, 0.080)], [(-0.270, 0.560, -0.03, 0.11), (-0.270, 0.545, -0.150, 0.080)]], 520, 0.05, 0.5, 130)
    k.mask("Body", (0.330, 0.700, 0), -34, 0.92)
    for s in (1, -1):
        k.thorns("Body", [spline([(0.330, 0.830, s * 0.070, 0.030), (0.270, 0.920, s * 0.150, 0.024), (0.330, 1.010, s * 0.185, 0.003)], 2), [(0.360, 0.850, s * 0.025, 0.022), (0.310, 0.930, s * 0.045, 0.014), (0.300, 0.990, s * 0.050, 0.002)]], 44)
        k.frond("Body", (0.160, 0.880, s * 0.100), (0.150, 0.790, s * 0.390), 0.110, CLOTH, (0.3, 1, s * 0.4), 90, -0.9, -2.2, 0.013)
        k.frond("Body", (0.060, 0.880, s * 0.090), (-0.080, 0.850, s * 0.380), 0.090, IVORY, (0.1, 1, s * 0.4), 70, -0.9, -2.2, 0.013, GREEN)
        k.frond("Body", (0.270, 0.620, s * 0.110), (0.250, 0.450, s * 0.010), 0.070, GREEN, (1, 0, s * 0.4), 60, -0.3, -3.0, 0.012, GOLD)
        k.frond("Body", (-0.250, 0.670, s * 0.080), (-0.360, 0.440, s * 0.230), 0.090, CLOTH, (-0.6, 0.5, s), 70, 0.2, -2.0, 0.012)
    k.heart((0.268, 0.545, 0), 0.034)
    for name, s in (("ArmL", -1), ("ArmR", 1)):
        shoulder, elbow, hand = (0.100, 0.740, s * 0.290), (0.150, 0.480, s * 0.440), (0.300, 0.170, s * 0.420)
        m.node(name, shoulder)
        k.limb(name, shoulder, elbow, hand, (0.092, 0.072, 0.056), 230)
        k.claws(name, (0.320, 0.120, s * 0.420), 1.15, s, (1.5, -0.42))
        k.frond(name, mid(hand, elbow, 0.0, (0.060, 0, s * 0.02)), (0.110, 0.620, s * 0.530), 0.080, IVORY, (1, 0.3, s * 0.5), 80, 0.1, -3.0, 0.013, GREEN)
        k.thorns(name, [[(elbow[0] - 0.02, elbow[1], elbow[2], 0.040), (elbow[0] - 0.100, elbow[1] + 0.050, elbow[2] + s * 0.03, 0.024), (elbow[0] - 0.140, elbow[1] + 0.140, elbow[2] + s * 0.05, 0.003)]], 40)
    for name, s in (("LegL", -1), ("LegR", 1)):
        hip, knee, ankle = (-0.280, 0.540, s * 0.150), (-0.200, 0.330, s * 0.290), (-0.340, 0.110, s * 0.310)
        m.node(name, hip)
        k.limb(name, hip, knee, ankle, (0.094, 0.066, 0.050), 210)
        k.frond(name, mid(ankle, knee, 0.0, (0.050, 0, 0)), (-0.140, 0.420, s * 0.300), 0.062, IVORY, (1, 0.3, 0), 60, 0, -3.5, 0.012, GREEN)
        k.rootfoot(name, ankle, 1.20)


@sculpture
def elf_carnivora(m):
    """A flytrap on a neck of green stem: the mouth gapes wider than the rest of it is thick."""
    m.scale, m.reach = (1.30, 1.24, 1.30), 1.3
    m.thrift = 0.80
    k = Grown(m)
    k.sinew("Body", [[(-0.060, 0.130, 0, 0.190), (-0.080, 0.300, 0, 0.140), (-0.110, 0.480, 0, 0.105)]], 220, 0.04, 0.6)
    for n in range(7):  # husks round the foot of the stem
        a = 2 * pi * n / 7 + 0.4
        colour = CLOTH if n % 2 else IVORY
        k.frond("Body", (-0.060 + 0.150 * cos(a), 0.090, 0.150 * sin(a)), (-0.070 + 0.200 * cos(a), 0.480, 0.200 * sin(a)), 0.092, colour, (cos(a), 0.3, sin(a)), 70, 0.5, -3.0, 0.012, *(() if n % 2 else (GREEN,)))
    for name, s in (("LegL", -1), ("LegR", 1)):
        m.node(name, (-0.060, 0.200, s * 0.100))
        paths = [[(-0.020, 0.200, s * 0.080, 0.062), (0.150, 0.120, s * 0.190, 0.050), (0.330, 0.045, s * 0.240, 0.038), (0.450, 0.070, s * 0.270, 0.028), (0.470, 0.170, s * 0.280, 0.020), (0.400, 0.190, s * 0.275, 0.012), (0.385, 0.140, s * 0.272, 0.003)],
                 [(-0.080, 0.200, s * 0.110, 0.060), (-0.060, 0.110, s * 0.300, 0.046), (0.020, 0.040, s * 0.430, 0.034), (0.110, 0.060, s * 0.490, 0.024), (0.130, 0.140, s * 0.500, 0.015), (0.080, 0.150, s * 0.495, 0.003)],
                 [(-0.120, 0.200, s * 0.070, 0.060), (-0.270, 0.110, s * 0.200, 0.046), (-0.400, 0.035, s * 0.270, 0.032), (-0.500, 0.060, s * 0.260, 0.022), (-0.530, 0.140, s * 0.230, 0.003)]]
        k.sinew(name, [spline(p, 4) for p in paths], 520, 0.01, 0.6, 150)
        k.thorns(name, [[(x, 0.080, s * z, 0.020), (x + 0.02, 0.150, s * (z + 0.03), 0.012), (x - 0.01, 0.200, s * (z + 0.04), 0.002)] for x, z in ((0.180, 0.200), (-0.020, 0.340), (-0.300, 0.215))])
    # Neck and head turn together
    m.node("Turret", (-0.110, 0.480, 0))
    k.sinew("Turret", [spline([(-0.110, 0.440, 0, 0.115), (-0.180, 0.600, 0, 0.100), (-0.225, 0.720, 0, 0.092), (-0.210, 0.800, 0, 0.082)], 3)], 240, 0.03, 0.75)
    head = lambda p: turned(p, (0.060, 0.960, 0), rz=16)
    gape = lambda q: q[:, 0] - 0.030 - 0.92 * q[:, 1].abs() + 0.10 * (q[:, 1] < 0) * q[:, 1].abs()  # above 0 in front of the opening
    outer = lambda q: ellipsoid(q, (0.030, 0, 0), (0.330, 0.330, 0.255))
    inner = lambda q: ellipsoid(q, (0.070, 0, 0), (0.310, 0.275, 0.212))

    def hide(c):
        q = head(c.p)
        painted(c, GREEN * 0.75, MOSS, hexa("c2cf6a"))
        c.albedo = c.albedo * (0.55 + 0.80 * noise(q * T(0.3, 1, 1), 40, 3))[:, None]
        over(c, step(0.05, 0.26, q[:, 1]) * 0.9, painted, VIOLET, DEEP, ORCHID)
        throat = step(0.017, 0.006, inner(q))
        over(c, throat, painted, hexa("b52cc4"), DEEP, hexa("ff9cf0"))
        folds = 0.5 + 0.5 * torch.sin(torch.atan2(q[:, 1], q[:, 2]) * 14 + 3 * noise(q, 8, 2))
        c.albedo = c.albedo * (1 - 0.45 * throat * folds)[:, None]
        c.glow = c.glow + hexa("c22be0") * (throat * (0.10 + 0.40 * step(-0.02, 0.22, q[:, 0])) * (0.4 + 0.6 * folds))[:, None]
        over(c, step(-0.045, -0.030, gape(q)) * step(-0.004, 0.006, inner(q)), painted, IVORY, BARK, hexa("fff2c8"))
    m.part("Turret", "Main", lambda p: smax(smax(outer(head(p)), -inner(head(p)), 0.012), gape(head(p)) * 0.72, 0.012), hide, 900, lambda p: 0.007 * noise(head(p) * T(0.3, 1, 1), 40, 3), 150, 1.2)
    back = lambda x, y, z: tuple((T(x, y, z) @ (head(torch.eye(3)) - head(torch.zeros(1, 3))).T + T(0.060, 0.960, 0)).tolist())
    # Teeth stand all along the rim, the longest above and below
    teeth = []
    for n in range(26):
        a = 2 * pi * (n + 0.5) / 26
        y, z = 0.285 * sin(a), 0.222 * cos(a)
        rim = 0.030 + 0.92 * abs(y) - (0.10 * abs(y) if y < 0 else 0)
        long = (0.060 + 0.085 * abs(sin(a))) * (1 if n % 2 else 0.7)
        x, y, z = rim - 0.012, y * 0.97, z * 0.97
        teeth.append([(*back(x, y, z), 0.0165), (*back(x + 0.45 * long, y - 0.55 * long * sin(a), z - 0.35 * long * cos(a)), 0.0115), (*back(x + 0.55 * long, y - long * sin(a), z - 0.70 * long * cos(a)), 0.002)])
    m.part("Turret", "Main", tubes(teeth, 0.002), lambda c: painted(c, hexa("f6efd8"), hexa("b8a27a"), T(1, 1, 1), 0.3), 720, None, 170)
    # Tongue, and beaks over and under the mouth
    m.part("Turret", "Main", tubes([spline([(*back(-0.10, -0.150, 0), 0.055), (*back(0.080, -0.170, 0), 0.050), (*back(0.200, -0.120, 0), 0.034), (*back(0.290, -0.040, 0), 0.006)], 4)]), lambda c: (painted(c, hexa("e05ad6"), hexa("6a1a80"), hexa("ffc8f6"), 0.3), setattr(c, "glow", c.albedo * 0.25)), 110)
    k.thorns("Turret", [[(*back(0.260, 0.270, 0), 0.045), (*back(0.360, 0.270, 0), 0.026), (*back(0.420, 0.190, 0), 0.003)], [(*back(0.230, -0.280, 0), 0.040), (*back(0.320, -0.270, 0), 0.024), (*back(0.370, -0.200, 0), 0.003)]], 60)
    # A mane of petals swept back
    for n, (lift, side, long, wide) in enumerate(((0.200, 0.0, 0.560, 0.105), (0.170, 0.120, 0.540, 0.100), (0.170, -0.120, 0.540, 0.100), (0.050, 0.200, 0.520, 0.100), (0.050, -0.200, 0.520, 0.100), (-0.080, 0.190, 0.440, 0.085), (-0.080, -0.190, 0.440, 0.085))):
        root = back(-0.080, lift + 0.055, side * (1.0 if lift > 0.1 else 1.22))
        tip = (root[0] - long, root[1] + 0.10 + 0.75 * lift, root[2] * 1.9)
        colour = CLOTH if n in (3, 4) else VIOLET if n < 3 else GREEN
        k.frond("Turret", root, tip, wide, colour, (0.25, 1, side * 4), 110, -0.45, -2.4, 0.012, *(() if colour is CLOTH else (ORCHID if n < 3 else GOLD,)))


# --- the harvester ------------------------------------------------------------------------------

@sculpture
def elf_worker(m):
    """The Wisp Harvester: ivory shells and gilded ribs round a green crystal, hovering on four fins."""
    m.scale = 1.0, 1.0, 1.0
    k = Grown(m)
    m.nodes["Body"] = (0, 0.560, 0)

    def pearl(c, gold):
        painted(c, hexa("f1ece0"), hexa("9a93a6"), T(1, 1, 1), 0.35)
        c.albedo = c.albedo * (0.86 + 0.25 * noise(c.p * T(1, 1, 0.3), 30, 2))[:, None]
        over(c, gold, gilded)
    # Hull: a long pointed seed, ivory over a dark green keel, with gilded ribs
    hull = lambda p: smin(ellipsoid(p * T(1, 1, 1), (-0.030, 0.560, 0), (0.340, 0.085, 0.125)), tubes([[(0.200, 0.560, 0, 0.055), (0.420, 0.500, 0, 0.022), (0.560, 0.420, 0, 0.002)]])(p), 0.050)
    ribs = lambda p: torch.maximum(bump(p[:, 1] - 0.562 + 0.12 * p[:, 0].clamp(min=0.1) - 0.012, 0.012), bump(torch.sin((p[:, 0] - 0.6 * p[:, 1]) * 26) * 0.04, 0.010) * (p[:, 1] < 0.565))

    def shell(c):
        pearl(c, torch.zeros(len(c.p)))
        over(c, step(0.560, 0.552, c.p[:, 1] + 0.12 * c.p[:, 0].clamp(min=0.1) - 0.012), painted, hexa("2f6a3c"), MOSS)
        over(c, ribs(c.p), gilded)
    m.part("Body", "Main", hull, shell, 520, lambda p: 0.007 * ribs(p), 140, 1.2)
    # The crystal lies in the back like a flame, between two raised shells
    crystal = lambda p: turned(p, (-0.045, 0.690, 0), rz=24)

    def cut(p):  # facets drawn to a point at both ends
        q = crystal(p)
        t = (q[:, 0] / 0.235).clamp(-1, 1)
        wide = 0.105 * (1 - t.abs() ** 1.7)
        a = torch.stack([(q[:, 1] * cos(v) + q[:, 2] * sin(v)).abs() for v in (0.3, 0.3 + pi / 3, 0.3 + 2 * pi / 3)], 1).amax(1)
        return smax(a - wide, q[:, 0].abs() - 0.235, 0.004) * 0.8

    def gem(c):
        q = crystal(c.p)
        shine(c, hexa("25b83c"))
        core = step(0.18, 0.02, length(q * T(0.8, 1, 1) - T(-0.03, 0, 0)))
        streak = noise(q * T(0.25, 1, 1), 26, 2)
        c.glow = (hexa("138a2c") * (0.45 + 0.5 * streak)[:, None] + hexa("d8ff6a") * (core * 0.55)[:, None] + T(0.6, 1, 0.7) * (0.8 * c.edge.clamp(min=0))[:, None]).clamp(0, 1)
    m.part("Body", "Main", cut, gem, 150, None, 130, 1.3)
    for s in (1, -1):
        k.frond("Body", (0.270, 0.590, s * 0.030), (-0.300, 0.800, s * 0.135), 0.070, IVORY * 1.05, (0.35, 0.55, s), 110, -0.3, -2.5, 0.011, GOLD)
        k.frond("Body", (0.240, 0.575, s * 0.070), (-0.390, 0.655, s * 0.190), 0.080, CLOTH, (0.1, 0.8, s * 0.8), 110, -0.3, -2.5, 0.011)
        m.part("Body", "Main", lambda p, s=s: ellipsoid(p, (0.300, 0.560, s * 0.052), (0.034, 0.012, 0.012)), lambda c: shine(c, LIME), 36)
        k.frond("Body", (-0.300, 0.560, s * 0.030), (-0.620, 0.500, s * 0.120), 0.060, GREEN, (0, 1, s * 0.3), 80, 0.3, -2.5, 0.009, GOLD)  # tail
    k.frond("Body", (-0.300, 0.585, 0), (-0.660, 0.620, 0), 0.066, CLOTH, (0.1, 1, 0), 90, 0.3, -2.5, 0.010)
    m.node("Bed", (-0.045, 0.760, 0))
    m.node("Siphon", (0.480, 0.440, 0))
    # Fins: up and out from the hull, then sweeping down to a point
    for name, root, knee, tip, wide in (("1", (0.170, 0.590, 0.110), (0.330, 0.630, 0.330), (0.560, 0.030, 0.480), 0.075), ("2", (-0.130, 0.600, 0.130), (-0.200, 0.745, 0.420), (-0.330, 0.030, 0.740), 0.115)):
        for side, s in (("L", -1), ("R", 1)):
            a, b, c_ = ((x, y, s * z) for x, y, z in (root, knee, tip))
            node = f"Fin_{side}{name}"
            m.node(node, a)
            out = torch.linalg.cross(T(*b) - T(*a), T(*c_) - T(*b))
            face = (out * (1 if float(out[1]) > 0 or float(out[0]) > 0 else -1)).tolist()
            line = spline([(*a, 0.022), (*mid(a, b, 0.6, (0, 0.045, 0)), wide * 0.62), (*b, wide), (*mid(b, c_, 0.45, (0, 0.05, s * 0.03)), wide * 0.66), (*c_, 0.002)], 5)
            blade = tubes([line], 0.02)
            normal = T(*face) / length(T(*face))
            # Squeezed flat along its own normal; the paint tells rim from middle
            spots = torch.tensor([q[:3] for q in line], dtype=torch.float32)

            def off(p, spots=spots, normal=normal):
                near = ((p[:, None] - spots[None]) ** 2).sum(2)
                w = torch.softmax(-near * 260, 1)
                centre = w @ spots
                return (p - centre) @ normal
            flat = lambda p, f=blade, o=off, n=normal: f(p + o(p)[:, None] * n * 3.2) * 0.30
            core = tubes([[(q[0], q[1], q[2], q[3] * 0.74) for q in line]], 0.02)
            inside = lambda p, f=core, o=off, n=normal: step(0.006, -0.002, f(p - o(p)[:, None] * n))
            m.part(node, "Main", flat, lambda c, i=inside: pearl(c, 1 - i(c.p)), 200, lambda p, i=inside: 0.004 * (1 - i(p)), 140, 1.2)
