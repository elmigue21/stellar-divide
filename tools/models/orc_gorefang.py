"""Orcs are gore: hunched slabs of scarred green muscle with open wounds, bone growing and nailed
through them, rusted scrap grafted onto flesh, and blood over everything."""
import torch

from .sculpt import (T, along, block, bloody, bone, bump, cells, cloth, cylinder, drape, ellipsoid, hexa, leather, length, metal, mix,
                     noise, over, rust, sculpture, shine, skin, smax, smin, spline, step, tubes, turned, weathered)

GREEN, SORE, MEAT, RED, HIDE, TEAM = hexa("5a6b30"), hexa("70402a"), hexa("8e1f18"), hexa("ff2a12"), hexa("5b4028"), hexa("f0f0f0")


def hide(p):
    """Warts, sinews and wrinkles."""
    first, _, name = cells(p, 34)
    warts = step(0.30, 0.08, first) * (name > 0.62)
    return 0.005 * warts + 0.006 * noise(p, 26, 3) - 0.0025 * bump(noise(p * T(1, 2.4, 1), 30) - 0.5, 0.05)


def scars(p):
    """Long slashes, badly stitched."""
    q = p @ T([0.80, 0.55, 0.24], [-0.58, 0.81, 0.05], [-0.17, -0.18, 0.97])
    lane = q[:, 0] / 0.115
    n = torch.floor(lane)
    off = (lane - n - 0.5) * 0.115 + 0.012 * torch.sin(q[:, 1] * 22 + n)
    on = step(0.56, 0.62, noise(torch.stack([n * 3.1, q[:, 1] * 6, q[:, 2] * 3], 1), 1.0))
    stitch = bump((q[:, 1] % 0.026) - 0.013, 0.0032) * step(0.017, 0.014, off.abs())
    return bump(off, 0.0055) * on, stitch * on


def flesh(c, gore=0.35):
    skin(c, GREEN, SORE, 130)
    first, _, name = cells(c.p, 34)
    c.albedo = mix(c.albedo, hexa("a7a860").expand(len(c.p), 3), step(0.26, 0.06, first) * (name > 0.62) * 0.6)
    c.albedo = c.albedo * (0.70 + 0.60 * noise(c.p, 20, 3))[:, None]
    cut, stitch = scars(c.p)
    c.albedo = mix(c.albedo, MEAT.expand(len(c.p), 3), cut)
    c.albedo = mix(c.albedo, hexa("1d140e").expand(len(c.p), 3), stitch * 0.9)
    bloody(c, gore + 0.05 + 0.35 * cut)


def muscle(p):
    cut, stitch = scars(p)
    return hide(p) - 0.006 * cut + 0.004 * stitch


def meat(c):
    """Raw flesh: wet fibres and fat."""
    fibre = noise(c.p * T(1, 0.2, 1), 130, 2)
    c.albedo = mix(MEAT.expand(len(c.p), 3) * 0.55, hexa("c8473a").expand(len(c.p), 3), fibre)
    c.albedo = mix(c.albedo, hexa("d9b48c").expand(len(c.p), 3), step(0.66, 0.74, noise(c.p, 30, 2)) * 0.8)
    c.rough = torch.full((len(c.p),), 0.18)


def old_bone(gore):
    return lambda c: (bone(c), bloody(c, gore))


SPINE = tubes([spline([(-0.06, 0.56, 0, 0.135), (-0.075, 0.72, 0, 0.150), (-0.02, 0.92, 0, 0.190), (0.08, 1.08, 0, 0.155), (0.19, 1.14, 0, 0.100)])], 0.05)
SLABS = tubes([[(-0.055, 1.05, 0.05 * s, 0.150), (0.02, 1.08, 0.29 * s, 0.145)] for s in (1, -1)]
              + [[(0.115, 0.985, 0.06 * s, 0.100), (0.070, 1.02, 0.20 * s, 0.110)] for s in (1, -1)]
              + [[(-0.05, 0.70, 0.07 * s, 0.115), (0.0, 0.88, 0.17 * s, 0.10)] for s in (1, -1)], 0.045)


def trunk(p):
    return smin(smin(SPINE(p), SLABS(p), 0.05), ellipsoid(p, (0.045, 0.71, 0), (0.155, 0.135, 0.165)), 0.05) - 0.014


SNOUT = tubes([[(0.335, 1.235, 0.012, 0.030), (0.310, 1.225, 0.075, 0.026)], [(0.335, 1.235, -0.012, 0.030), (0.310, 1.225, -0.075, 0.026)],
              [(0.355, 1.185, 0, 0.026), (0.350, 1.165, 0, 0.032)], [(0.20, 1.09, 0.085, 0.050), (0.345, 1.070, 0.055, 0.045)], [(0.20, 1.09, -0.085, 0.050), (0.345, 1.070, -0.055, 0.045)],
              [(0.345, 1.070, 0.055, 0.045), (0.345, 1.070, -0.055, 0.045)]], 0.02)


def head(p):
    return smin(ellipsoid(p, (0.235, 1.205, 0), (0.125, 0.105, 0.098)), SNOUT(p), 0.035)


def ragged(u):
    return 0.07 * (torch.sin(u * 13) * 0.5 + 0.5) + 0.05 * (torch.sin(u * 29 + 1) * 0.5 + 0.5)


def rag(c, gore):
    cloth(c, TEAM, 1.4)
    slash = bump(noise(c.p * T(1, 0.3, 1), 24) - 0.5, 0.03)
    c.albedo = c.albedo * (1 - 0.5 * slash)[:, None]
    bloody(c, gore)


class Orc:
    """The parts orcs are made of. The defaults are the Gorefang's."""

    def __init__(self, m):
        self.m = m

    def torso(self):
        # Hunched torso: a great hump of shoulders, the ribs laid open on one side
        hole = lambda p: ellipsoid(p, (0.165, 0.845, -0.085), (0.075, 0.105, 0.085))

        def trunk_paint(c):
            flesh(c, 0.30 + 0.35 * step(0.14, 0.0, hole(c.p)) + 0.15 * step(0.95, 0.75, c.p[:, 1]) * (c.p[:, 0] > 0))
            over(c, step(0.012, 0.0, hole(c.p)), meat)
        self.m.part("Body", "Main", lambda p: smax(trunk(p), -hole(p), 0.02), trunk_paint, 740, muscle, 140)
        self.m.part("Body", "Main", lambda p: ellipsoid(p, (0.105, 0.84, -0.08), (0.055, 0.075, 0.060)), lambda c: (meat(c), over(c, bump(noise(c.p, 38) - 0.5, 0.05), shine, RED * 0.8)), 90,
               lambda p: 0.012 * noise(p, 38, 2))
        ribs = [spline([(0.125, 0.915 - 0.042 * k, -0.004, 0.012), (0.198 - 0.006 * k, 0.895 - 0.044 * k, -0.045, 0.014), (0.178 - 0.006 * k, 0.880 - 0.044 * k, -0.125, 0.013), (0.105, 0.890 - 0.042 * k, -0.170, 0.010)]) for k in range(4)]
        self.m.part("Body", "Main", tubes(ribs, 0.004), old_bone(0.55), 240, lambda p: 0.003 * noise(p, 90, 2), 100, density=1.2)
        # Bone spurs along the hump, meat torn where they come out
        for k, (x, y, z, h) in enumerate(((0.05, 1.215, 0.02, 0.15), (-0.09, 1.185, -0.03, 0.21), (-0.18, 1.06, 0.03, 0.19), (-0.205, 0.91, -0.02, 0.15), (-0.185, 0.77, 0.01, 0.10))):
            back = -0.5 - 0.45 * k / 4
            self.m.part("Body", "Main", tubes([spline([(x + 0.04, y - 0.05, z, 0.036), (x + back * h * 0.45, y + h * 0.40, z * 1.8, 0.024), (x + back * h * 1.25, y + h * 0.72, z * 2.5, 0.002)])]), old_bone(0.38), 70,
                   lambda p: 0.004 * noise(p * T(1, 0.3, 1), 80, 2))
            self.m.part("Body", "Main", lambda p, a=(x + 0.02, y - 0.030, z): ellipsoid(p, a, (0.058, 0.032, 0.052)), meat, 50, lambda p: 0.010 * noise(p, 45, 2))

    def head(self, eyes_=RED):
        # Head: low, all jaw and tusks
        mouth = lambda p: bump(p[:, 1] - 1.122 + 0.9 * (p[:, 2].abs() - 0.03).clamp(min=0) ** 1.0 * 0.15, 0.010) * (p[:, 0] > 0.30) * step(0.085, 0.075, p[:, 2].abs())
        eyes = lambda p: step(0.015, 0.011, length(torch.stack([(p[:, 1] - 1.203 - 0.35 * (p[:, 2].abs() - 0.045)) * 1.7, p[:, 2].abs() - 0.045], 1))) * (p[:, 0] > 0.29)

        def head_paint(c):
            flesh(c, 0.32 + 0.35 * step(1.15, 1.06, c.p[:, 1]))
            sockets = bump(length(torch.stack([(c.p[:, 1] - 1.203) * 1.3, c.p[:, 2].abs() - 0.045], 1)), 0.022) * (c.p[:, 0] > 0.29)
            c.albedo = mix(c.albedo, hexa("1a0c08").expand(len(c.p), 3), torch.maximum(sockets * 0.9, mouth(c.p)))
            over(c, eyes(c.p), shine, eyes_)
        self.m.part("Body", "Main", head, head_paint, 400, lambda p: muscle(p) * 0.7 - 0.012 * mouth(p) - 0.006 * eyes(p), 120, density=1.5)
        tusks = [spline([(0.350, 1.095, s * 0.058, 0.022), (0.400, 1.130, s * 0.078, 0.019), (0.415, 1.200, s * 0.088, 0.012), (0.400, 1.262, s * 0.086, 0.002)]) for s in (1, -1)]
        teeth = [[(0.372 - 0.006 * abs(k), 1.103, k * 0.0125, 0.0085), (0.380 - 0.006 * abs(k), 1.133 + 0.006 * (k % 2), k * 0.0125, 0.002)] for k in range(-3, 4)]
        self.m.part("Body", "Main", tubes(tusks, 0.002), old_bone(0.36), 130, lambda p: 0.002 * noise(p, 120, 2), density=1.3)
        self.m.part("Body", "Main", tubes(teeth, 0.002), old_bone(0.42), 130, density=1.3)
        for s in (1, -1):
            ear = tubes([spline([(0.205, 1.215, s * 0.085, 0.024), (0.165, 1.245, s * 0.150, 0.020), (0.115, 1.262, s * 0.205, 0.002)])])
            self.m.part("Body", "Main", lambda p, f=ear: f(p * T(1, 1, 1)), lambda c: flesh(c, 0.25), 60, muscle)

    def crown(self):
        # An iron jaw plate bolted over the crown, painted in the clan's colour
        crown = lambda p: smax(head(p) - 0.014, torch.stack([1.232 - p[:, 1] + 0.2 * p[:, 0], (p[:, 2] - 0.02).abs() - 0.075, 0.130 - p[:, 0]], 1).amax(1), 0.01)
        self.m.part("Body", "Team", crown, lambda c: (weathered(c, TEAM, 1.4, "5a3018"), bloody(c, torch.full((len(c.p),), 0.30))), 110,
               lambda p: 0.004 * noise(p, 40, 3) + 0.007 * step(0.010, 0.006, length(torch.stack([p[:, 0] % 0.06 - 0.03, (p[:, 2] - 0.02).abs() - 0.058], 1))))

    def scrap_shoulder(self):
        # Lopsided armour: a huge spiked scrap shoulder on the left
        dish = lambda p: turned(p, (0.0, 1.115, -0.375), rx=20)

        def scrap(p):
            q = dish(p)
            lid = ellipsoid(q, (0, 0, 0), (0.205, 0.130, 0.185))
            torn = -q[:, 1] - 0.02 + 0.030 * torch.sin(torch.atan2(q[:, 2], q[:, 0]) * 7) + 0.015 * torch.sin(torch.atan2(q[:, 2], q[:, 0]) * 17)
            return smax(lid, torn, 0.008)

        def patches(p):
            q = dish(p)
            seam = torch.minimum((q[:, 0] - 0.035 + 0.25 * q[:, 2]).abs(), (q[:, 2] + 0.03 - 0.2 * q[:, 0]).abs())
            return bump(seam, 0.007), step(0.010, 0.006, length(torch.stack([(q[:, 0] + q[:, 2]) % 0.05 - 0.025, seam - 0.020], 1)))

        def scrap_paint(c):
            weathered(c, TEAM, 1.6, "5b2d14")
            rough = noise(c.p, 13, 4)
            c.albedo = mix(c.albedo, hexa("8a5a3c").expand(len(c.p), 3), step(0.58, 0.68, rough) * 0.85)
            weld, bolt = patches(c.p)
            c.albedo = mix(c.albedo, hexa("4a3428").expand(len(c.p), 3), weld * 0.8)
            jaws = step(0.55, 0.75, bump(length(dish(c.p)[:, [0, 2]]) - 0.095 - 0.02 * torch.sin(torch.atan2(dish(c.p)[:, 2], dish(c.p)[:, 0]) * 9), 0.011))
            c.albedo = mix(c.albedo, c.albedo * 0.3, jaws * step(0.35, 0.45, noise(c.p, 40, 2)))
            bloody(c, torch.full((len(c.p),), 0.33))
        self.m.part("Body", "Team", scrap, scrap_paint, 330, lambda p: 0.007 * noise(p, 24, 3) + 0.006 * patches(p)[0] + 0.007 * patches(p)[1], 120)
        for x, z, out in ((0.10, -0.42, (0.10, 0.17, -0.10)), (-0.03, -0.47, (-0.02, 0.19, -0.13)), (-0.11, -0.36, (-0.13, 0.19, -0.05)), (0.03, -0.32, (0.04, 0.21, 0.02))):
            self.m.part("Body", "Main", tubes([[(x, 1.18, z, 0.030), (x + out[0], 1.18 + out[1], z + out[2], 0.002)]]), lambda c: (rust(c), bloody(c, 0.25 + 1.2 * (c.p[:, 1] - 1.23))), 50, lambda p: 0.004 * noise(p, 60, 2))

        self.m.part("Body", "Main", tubes([spline([(0.20, 0.98, -0.16, 0.020), (0.18, 1.07, 0.05, 0.020), (0.05, 1.215, 0.20, 0.020), (-0.13, 1.17, 0.22, 0.020), (-0.21, 0.95, 0.05, 0.020), (-0.16, 0.76, -0.12, 0.020)])]),
               lambda c: (rust(c), bloody(c, torch.full((len(c.p),), 0.3))), 220, lambda p: 0.008 * torch.sin((p[:, 1] + p[:, 2]) * 150))

    def skull(self, centre, ry, rx=0, size=1.0, node="Body"):
        def at(p):
            return turned(p, centre, rx, ry, 0) / size

        def sockets(q):
            holes = torch.minimum(length(torch.stack([q[:, 1] - 0.004, q[:, 2].abs() - 0.024], 1)) - 0.016, length(torch.stack([q[:, 1] + 0.026, q[:, 2]], 1)) - 0.007)
            return step(0.003, -0.002, holes) * (q[:, 0] > 0.02)

        def shape(p):
            q = at(p)
            return smin(ellipsoid(q, (0, 0.012, 0), (0.066, 0.058, 0.053)), rbox_(q), 0.02) * size
        rbox_ = lambda q: ellipsoid(q, (0.038, -0.040, 0), (0.032, 0.036, 0.033))

        def paint(c):
            old_bone(0.36)(c)
            q = at(c.p)
            c.albedo = mix(c.albedo, hexa("170b07").expand(len(c.p), 3), sockets(q))
            gaps = bump(q[:, 2] % 0.011 - 0.0055, 0.0015) * step(0.014, 0.010, (q[:, 1] + 0.052).abs()) * (q[:, 0] > 0.03)
            c.albedo = c.albedo * (1 - 0.8 * gaps)[:, None]
        self.m.part(node, "Main", shape, paint, 130, lambda p: -0.014 * sockets(at(p)) + 0.003 * noise(p, 60, 2), 80, density=1.2)

    def belt(self):
        # Belt, ragged hide in front
        self.m.part("Body", "Main", lambda p: smax(trunk(p) - 0.016, (p[:, 1] - 0.605 + 0.1 * p[:, 0]).abs() - 0.036, 0.01), lambda c: leather(c, HIDE), 200, lambda p: 0.006 * noise(p, 40, 2))
        cloth = drape(0.60, 0.20, (0.085, 0.115), (-0.150, -0.185), 0.08, 8, 0.014, ragged, True, 5, 8)
        self.m.hang("Loose_Loincloth_1", cloth.pivot)
        self.m.part("Loose_Loincloth_1", "Team", cloth.shape, lambda c: rag(c, 0.30 + 0.8 * (0.42 - c.p[:, 1]).clamp(min=0)), 0,
                    lambda p: 0.004 * noise(p, 60, 2), sway=cloth.sway, sheet=cloth.sheet)

    def banner(self, low=0.20, wide=0.30, back=-0.37):
        cape = drape(1.10, low, (0.20, wide), (-0.215, back), 0.09, 10, 0.026, lambda u: ragged(u) * 1.6, cols=14)
        self.m.hang("Loose_Cape_1", cape.pivot)
        self.m.part("Loose_Cape_1", "Team", cape.shape, lambda c: rag(c, 0.24 + 0.6 * (0.55 - c.p[:, 1]).clamp(min=0)), 0,
                    lambda p: 0.004 * noise(p, 60, 2), sway=cape.sway, sheet=cape.sheet)

    def fist(self, node="ArmL", pivot=True):
        # Left arm: a bare fist, red to the elbow
        if pivot:
            self.m.node(node, (0, 1.06, -0.34))
        left = tubes([[(0, 1.05, -0.34, 0.120), (0.0, 0.93, -0.43, 0.110)], [(0.0, 0.93, -0.43, 0.110), (0.04, 0.76, -0.47, 0.082)], [(0.05, 0.75, -0.47, 0.100), (0.16, 0.62, -0.46, 0.098)],
                      [(0.16, 0.62, -0.46, 0.098), (0.255, 0.50, -0.42, 0.062)], [(0.265, 0.485, -0.415, 0.078), (0.290, 0.445, -0.405, 0.072)]], 0.03)
        self.m.part(node, "Main", lambda p: left(p) - 0.016, lambda c: flesh(c, 0.28 + 1.1 * (0.70 - c.p[:, 1]).clamp(min=0)), 300, muscle, 120)
        claws, nails = [], []
        for k in range(4):
            z, sp = -0.465 + 0.040 * k, (k - 1.5) * 0.012
            claws.append([(0.300, 0.455, z, 0.028), (0.372, 0.425 + 0.008 * k, z + sp, 0.025), (0.392, 0.365 + 0.008 * k, z + sp * 1.5, 0.020)])
            nails.append(spline([(0.392, 0.372 + 0.008 * k, z + sp * 1.5, 0.017), (0.390, 0.325 + 0.008 * k, z + sp * 1.8, 0.012), (0.355, 0.285 + 0.008 * k, z + sp * 1.8, 0.001)]))
        claws.append([(0.255, 0.47, -0.350, 0.028), (0.300, 0.415, -0.315, 0.022)])
        nails.append([(0.300, 0.420, -0.315, 0.018), (0.325, 0.345, -0.315, 0.001)])
        self.m.part(node, "Main", tubes(claws, 0.006), lambda c: flesh(c, 0.60), 210, muscle)
        self.m.part(node, "Main", tubes(nails, 0.001), old_bone(0.52), 130)
        wrap = along((0.06, 0.74, -0.47), (0.22, 0.545, -0.435))
        self.m.part(node, "Team", lambda p: smax(left(p) - 0.030, wrap(p)[:, 1].abs() - 0.080, 0.008), lambda c: rag(c, 0.40), 170,
               lambda p: 0.007 * torch.sin((wrap(p)[:, 1] + 0.35 * wrap(p)[:, 2]) * 170).abs())

    def stump(self, node="ArmR", pivot=True):
        # Right arm: flesh to the elbow, then a scrap cleaver bolted into the stump
        if pivot:
            self.m.node(node, (0, 1.06, 0.34))
        stump = tubes([[(0, 1.05, 0.34, 0.120), (-0.01, 0.92, 0.43, 0.112)], [(-0.01, 0.92, 0.43, 0.112), (0.03, 0.77, 0.47, 0.085)], [(0.03, 0.77, 0.47, 0.085), (0.125, 0.70, 0.475, 0.078)]], 0.03)
        self.m.part(node, "Main", lambda p: stump(p) - 0.014, lambda c: (flesh(c, 0.30 + 0.5 * step(0.04, 0.12, c.p[:, 0])), over(c, step(0.105, 0.125, c.p[:, 0]), meat)), 260, muscle, 110)
        for t in (0.0, 1.0):
            centre = (0.105 + 0.065 * t, 0.715 - 0.035 * t, 0.475)
            self.m.part(node, "Main", lambda p, c0=centre: cylinder(p, c0, (0.84, -0.5, 0), 0.098, 0.022, 0.008), lambda c: (rust(c), bloody(c, torch.full((len(c.p),), 0.42))), 90,
                   lambda p: 0.005 * noise(p, 50, 2))
        self.m.part(node, "Main", tubes([spline([(-0.03, 0.88, 0.53, 0.016), (0.03, 0.83, 0.585, 0.017), (0.14, 0.75, 0.585, 0.017), (0.20, 0.68, 0.53, 0.016)]), spline([(0.05, 0.93, 0.44, 0.014), (0.14, 0.88, 0.46, 0.015), (0.22, 0.76, 0.475, 0.014)])]),
               lambda c: rust(c), 140, lambda p: 0.004 * torch.sin((p[:, 0] - p[:, 1]) * 260))

    def cleaver(self):
        # Cleaver: y runs out along the blade, z is its edge side
        base, out = T(0.17, 0.68, 0.475), T(0.86, 0.50, 0.02) / length(T(0.86, 0.50, 0.02))
        edge_way = torch.linalg.cross(out, T(0, 0, 1.0))
        edge_way = -edge_way / length(edge_way) * -1
        axes = torch.stack([torch.linalg.cross(out, edge_way), out, edge_way], 1)
        blade = lambda p: (p - base) @ axes

        def outline(q):
            y, z = q[:, 1], q[:, 2]
            teeth = 0.016 * (2 * ((y / 0.052) % 1 - 0.5).abs())
            chips = 0.030 * bump(y - 0.33, 0.022) + 0.02 * bump(y - 0.17, 0.014)
            return torch.stack([z - 0.045 - 0.18 * y + chips, -z - 0.105 - 0.10 * y + teeth, -y, y - 0.55 - 0.5 * z], 1).amax(1)

        def blade_paint(c):
            q = blade(c.p)
            rust(c)
            ground = step(0.045, 0.030, -outline(q)) * step(0, 0.02, q[:, 1] - 0.03)
            over(c, ground * step(0.35, 0.5, noise(c.p, 50, 3)), metal, hexa("a7a39a"), 0.8, 1.0)
            bloody(c, 0.36 + 0.40 * step(0.06, 0.0, -outline(q)))
        self.m.part("ArmR", "Main", lambda p: smax(blade(p)[:, 0].abs() - 0.017 + 0.10 * (outline(blade(p)) + 0.10).clamp(min=0), outline(blade(p)), 0.004) * 0.85, blade_paint, 260,
               lambda p: 0.006 * noise(p, 34, 3) - 0.010 * step(0.030, 0.025, length(blade(p)[:, 1:] - T(0.42, 0.055))) + 0.007 * step(0.013, 0.008, length(torch.stack([blade(p)[:, 1] % 0.08 - 0.04, blade(p)[:, 2] - 0.045], 1))) * (blade(p)[:, 1] < 0.3), 130)
        self.m.part("ArmR", "Main", lambda p: block(turned(p, (0.215, 0.705, 0.475), rz=30), (0.085, 0.052, 0.044), 0.02), lambda c: (rust(c), bloody(c, torch.full((len(c.p),), 0.36))), 80,
               lambda p: 0.005 * noise(p, 40, 2))
        strings = tubes([spline([(0.45, 0.80, 0.49, 0.020), (0.47, 0.74, 0.50, 0.013), (0.465, 0.68, 0.495, 0.015), (0.47, 0.62, 0.50, 0.003)]), spline([(0.36, 0.74, 0.465, 0.018), (0.365, 0.67, 0.46, 0.010), (0.36, 0.61, 0.465, 0.002)])], 0.008)
        self.m.part("ArmR", "Main", strings, meat, 110, lambda p: 0.007 * noise(p, 60, 2))

    def legs(self):
        # Bowed legs, wrapped shins, clawed feet
        for name, s in (("LegL", -1), ("LegR", 1)):
            self.m.node(name, (-0.05, 0.56, s * 0.12))
            x, z = -0.03 + 0.07 * s, s * 0.205
            leg = tubes([[(-0.05, 0.56, s * 0.12, 0.125), (0.04 + x, 0.38, z, 0.098)], [(0.05 + x, 0.36, z, 0.085), (-0.05 + x, 0.20, z, 0.080)], [(-0.05 + x, 0.20, z, 0.080), (-0.03 + x, 0.07, z, 0.062)],
                         [(-0.05 + x, 0.045, z, 0.058), (0.10 + x, 0.040, z, 0.062)]], 0.035)
            self.m.part(name, "Main", lambda p, f=leg: smax(f(p) - 0.017, -p[:, 1], 0.008), lambda c: flesh(c, 0.26), 290, muscle, 120)
            toes = [[(0.10 + x, 0.038, z + 0.042 * k, 0.036), (0.165 + x - 0.012 * abs(k), 0.030, z + 0.056 * k, 0.027)] for k in (-1, 0, 1)]
            hooks = [spline([(0.170 + x - 0.012 * abs(k), 0.036, z + 0.057 * k, 0.019), (0.212 + x - 0.012 * abs(k), 0.032, z + 0.062 * k, 0.012), (0.238 + x - 0.012 * abs(k), 0.008, z + 0.065 * k, 0.002)]) for k in (-1, 0, 1)]
            self.m.part(name, "Main", tubes(toes, 0.010), lambda c: flesh(c, 0.30), 130, muscle)
            self.m.part(name, "Main", tubes(hooks, 0.001), old_bone(0.33), 90)
            self.m.part(name, "Main", lambda p, f=leg: smax(f(p) - 0.030, (p[:, 1] - 0.215).abs() - 0.075, 0.008), lambda c: (leather(c, HIDE), bloody(c, torch.full((len(c.p),), 0.33))), 150,
                   lambda p: 0.007 * torch.sin((p[:, 1] + 0.4 * p[:, 2]) * 180).abs())
            self.m.part(name, "Main", lambda p, x=x, z=z: smax(ellipsoid(p, (0.100 + x, 0.385, z), (0.080, 0.095, 0.098)), 0.075 + x - p[:, 0], 0.012), lambda c: (rust(c), bloody(c, torch.full((len(c.p),), 0.30))), 90,
                   lambda p: 0.007 * noise(p, 30, 3))
            self.m.part(name, "Main", tubes([[(0.135 + x, 0.39, z, 0.022), (0.225 + x, 0.425, z, 0.002)]]), old_bone(0.40), 40)


@sculpture
def orc_gorefang(m):
    m.thrift = 0.9
    m.scale = 1.18, 1.18, 1.24  # looms over everyone else
    o = Orc(m)
    o.torso()
    o.head()
    o.crown()
    o.scrap_shoulder()
    o.skull((0.075, 1.205, 0.290), -35, 0, 1.25)
    o.skull((-0.050, 1.215, 0.345), -80, 0, 1.1)
    o.belt()
    o.skull((0.190, 0.600, 0.0), 0, 0, 1.15)
    o.skull((0.120, 0.580, 0.150), -50, 0, 0.85)
    o.banner()
    o.fist()
    o.stump()
    o.cleaver()
    o.legs()
