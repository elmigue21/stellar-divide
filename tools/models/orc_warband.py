"""The horde after its concept pictures: hunched greenskins under red scrap plates studded with spikes.

Laid out at the Raider's size; m.scale makes the bigger ones."""
from math import cos, pi, sin

import torch

from .orc_gorefang import HIDE, TEAM
from .orc_units import EMBER, IRON, at, hot
from .sculpt import (Placed, T, along, block, bone, bump, cloth, cylinder, drape, ellipsoid, eye, hair, hexa, leather, length, metal, mix, noise, over, sculpture, shine, skin, smax,
                     smin, spline, step, tubes, turned, weathered)

HIDEGREEN, WARRED, WOODEN = hexa("64801f"), hexa("9c2118"), hexa("7a5030")
AMBERED = hexa("a8661c")  # old hazard paint on the machines


def greenskin(c):
    """Thick green hide, yellower on top, dark and cool in the creases. No blood or open wounds."""
    skin(c, HIDEGREEN, hexa("465c1a"), 190)
    low = step(0.75, 0.25, c.light)
    c.albedo = c.albedo * (0.80 + 0.45 * noise(c.p, 15, 3))[:, None]
    c.albedo = mix(c.albedo, hexa("26340f").expand(len(c.p), 3), (low * 0.75).clamp(0, 1))
    c.albedo = mix(c.albedo, hexa("9fb23c").expand(len(c.p), 3), step(0.45, 1.0, c.n[:, 1]) * 0.35)


def ellipsoid_of(centre, radii):
    return lambda p: ellipsoid(p, centre, radii)


def grown_ear(s):
    out = tubes([spline([(-0.010, 0.020, s * 0.085, 0.026), (-0.040, 0.050, s * 0.140, 0.026), (-0.085, 0.080, s * 0.200, 0.003)])], 0.01)
    dip = tubes([spline([(0.018, 0.026, s * 0.100, 0.014), (-0.014, 0.055, s * 0.146, 0.015), (-0.060, 0.080, s * 0.190, 0.003)])], 0.01)
    return lambda q: smax(out(q), -dip(q), 0.004)


def painted_bone(c):
    bone(c)
    c.albedo = mix(c.albedo, hexa("efe2bd").expand(len(c.p), 3), step(0.2, 0.8, c.light) * 0.5)


def skullmark(u, v):
    """The horde's sign, about one unit to each side: a scowling skull with jagged horns and long fangs."""
    w = u.abs()

    def cut(*corners):  # a convex patch, its corners running anticlockwise
        sides = []
        for (x0, y0), (x1, y1) in zip(corners, corners[1:] + corners[:1]):
            long = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5
            sides.append(((w - x0) * (y1 - y0) - (v - y0) * (x1 - x0)) / long)
        return torch.stack(sides, 1).amax(1)
    white = torch.stack([cut((-0.1, -0.40), (0.34, -0.40), (0.62, -0.02), (0.56, 0.34), (0.20, 0.42), (-0.1, 0.34)),
                         cut((0.36, 0.20), (0.62, 0.05), (0.98, 0.50), (0.90, 0.98), (0.66, 0.72)), cut((0.24, 0.36), (0.52, 0.30), (0.44, 0.74)),
                         cut((0.11, -0.98), (0.17, -0.38), (0.02, -0.38)), cut((0.32, -0.76), (0.36, -0.36), (0.20, -0.38))], 1).amin(1)
    holes = torch.minimum(cut((0.12, -0.08), (0.42, -0.02), (0.50, 0.26), (0.10, 0.06)), cut((-0.1, -0.30), (0.09, -0.30), (0.0, -0.06), (-0.1, -0.06)))
    return step(0.02, -0.02, white) * step(-0.02, 0.02, holes)


class Raider:
    """Broad, hunched orcs with their heads hung forwards, in plates of scrap painted red and studded with spikes."""

    def __init__(self, m):
        self.m = m

    def flesh(self, node, shape, tris, grid=120, density=1.0):
        self.m.part(node, "Main", shape, greenskin, tris, lambda p: 0.004 * noise(p, 14, 2) + 0.0012 * noise(p, 90, 2), grid, density)

    def scrap(self, node, place, half, cut=0.02, taper=(0, 0), colour=IRON, rim=0.014, tris=60, team=False, density=1.0, sign=0, lamp=None):
        """A bent plate, painted in the middle and bare along its rim, with a few big rivets.

        sign paints the skull that large, lamp burns through it."""
        def bare(q):
            sizes = torch.stack([q[:, 0].abs() + taper[0] * q[:, 1] - half[0], q[:, 1].abs() - half[1], q[:, 2].abs() + taper[1] * q[:, 1] - half[2]], 1)
            return step(-rim - 0.004, -rim, sizes.topk(2, 1).values[:, 1] + 0.006 * (noise(q, 45, 2) - 0.5))

        def paint(c):
            q = place(c.p)
            weathered(c, TEAM if team else colour, 1.3, "5a5450")
            over(c, bare(q), weathered, TEAM * 0.45 if team else IRON * 0.9, 1.2)
            if sign:
                over(c, skullmark((q[:, 2] if half[0] < half[2] else q[:, 0]) / sign, q[:, 1] / sign), weathered, hexa("d8d0bc"), 0.9, "8a8078")
            if lamp:
                over(c, lamp(q), hot, EMBER)
        self.m.part(node, "Team" if team else "Main", lambda p: block(place(p), half, cut, taper, 0, 0.008), paint, tris, lambda p: 0.004 * bare(place(p)) + 0.004 * noise(p, 26, 3), 90, density)

    def spike(self, node, root, tip, radius, tris=34, colour="b9b2a4"):
        mid = [(a + b) / 2 for a, b in zip(root, tip)]
        self.m.part(node, "Main", tubes([[(*root, radius), (*mid, radius * 0.58), (*tip, 0.002)]]),
                    lambda c: (weathered(c, hexa(colour), 0.9, "6a625a"), over(c, step(0.045, 0.020, length(c.p - T(*root))) * 0.8, weathered, IRON * 0.7)), tris)

    def pad(self, centre, rx, radii, spikes, team=False, tris=230, thick=0.030):
        """A dome of scrap over the shoulder: painted panels, a rolled steel rim, spikes on top."""
        place = lambda p: turned(p, centre, rx=rx)
        way = 1 if centre[2] > 0 else -1

        def shape(p):
            q = place(p)
            turn = torch.atan2(q[:, 2], q[:, 0])
            return smax(ellipsoid(q, (0, 0, 0), radii), -q[:, 1] - 0.030 + 0.012 * torch.sin(turn * 5), 0.012)
        rim = lambda q: step(0.012, 0.006, q[:, 1] + 0.012 * torch.sin(torch.atan2(q[:, 2], q[:, 0]) * 5) * -1)
        seams = lambda q: torch.maximum(bump(q[:, 0] - 0.055 + 0.15 * q[:, 2], 0.005), bump(q[:, 0] + 0.060 + 0.1 * q[:, 2], 0.005)) * (1 - rim(q))

        def paint(c):
            q = place(c.p)
            weathered(c, TEAM if team else WARRED, 1.3, "6a625a")
            bare = step(0.60, 0.66, noise(q, 17, 4))
            over(c, torch.maximum(bare, rim(q)), weathered, TEAM * 0.42 if team else IRON * 1.1, 1.1)
            c.albedo = c.albedo * (1 - 0.65 * seams(q))[:, None]
        self.m.part("Body", "Team" if team else "Main", shape, paint, tris, lambda p: 0.010 * rim(place(p)) - 0.004 * seams(place(p)) + 0.004 * noise(p, 22, 3), 120)
        for x, z, long in spikes:  # they stand on the dome, leaning outwards
            y = radii[1] * (1 - (x / radii[0]) ** 2 - (z / radii[2]) ** 2) ** 0.5
            out = T(x / radii[0] ** 2, y / radii[1] ** 2, z / radii[2] ** 2)
            out = out / length(out)
            back = turned(torch.eye(3), (0, 0, 0), rx=rx)  # rows: the local axes of the world's
            root, tip = T(x, y, z) - out * 0.02, T(x, y, z) + out * long
            self.spike("Body", tuple((back @ root + T(*centre)).tolist()), tuple((back @ tip + T(*centre)).tolist()), thick)

    def head(self, centre, size=1.12):
        """Bald, all brow and jaw, with big tusks and long ears."""
        up = lambda p: (p - T(*centre)) / size
        skull = lambda q: ellipsoid(q, (-0.020, 0.030, 0), (0.118, 0.112, 0.098))
        jaw = tubes([[(0.000, -0.055, 0.074, 0.040), (0.088, -0.088, 0.054, 0.040)], [(0.000, -0.055, -0.074, 0.040), (0.088, -0.088, -0.054, 0.040)], [(0.090, -0.088, 0.050, 0.040), (0.090, -0.088, -0.050, 0.040)],
                     [(0.075, 0.000, 0.052, 0.036), (0.075, 0.000, -0.052, 0.036)]], 0.02)
        brow = tubes([[(0.040, 0.066, 0.088, 0.022), (0.098, 0.050, 0.050, 0.027), (0.118, 0.022, 0.010, 0.022), (0.118, 0.022, -0.010, 0.022), (0.098, 0.050, -0.050, 0.027), (0.040, 0.066, -0.088, 0.022)]], 0.01)
        nose = tubes([[(0.098, 0.020, 0, 0.014), (0.122, -0.008, 0, 0.021)], [(0.112, -0.012, 0.018, 0.014), (0.112, -0.012, -0.018, 0.014)]], 0.012)
        mouth = lambda q: smax(torch.maximum((q[:, 1] + 0.046 - 1.2 * q[:, 2] ** 2).abs() - 0.019, q[:, 2].abs() - 0.058), 0.070 - q[:, 0], 0.004)
        whole = lambda q: smin(smin(smin(skull(q), jaw(q), 0.03), brow(q), 0.012), nose(q), 0.010)

        def paint(c):
            greenskin(c)
            q = up(c.p)
            hole = step(0.006, 0.0, mouth(q))
            socket = bump(length(torch.stack([(q[:, 1] - 0.018) * 1.3, q[:, 2].abs() - 0.044], 1)), 0.020) * (q[:, 0] > 0.05)
            c.albedo = mix(c.albedo, hexa("141808").expand(len(c.p), 3), socket * 0.85)
            c.albedo = mix(c.albedo, hexa("30100c").expand(len(c.p), 3), hole)
        self.m.part("Body", "Main", lambda p: smax(whole(up(p)), -mouth(up(p)), 0.005) * size, paint, 480, lambda p: 0.003 * noise(p, 26, 2) - 0.004 * bump((up(p)[:, 1] - 0.070 - 0.02 * torch.sin(up(p)[:, 2] * 40)).abs() % 0.022 - 0.011, 0.003) * step(0.03, 0.06, up(p)[:, 0]) * step(0.055, 0.065, up(p)[:, 1]), 140, 1.6)
        eye = lambda p: torch.minimum(ellipsoid(up(p), (0.100, 0.013, 0.046), (0.019, 0.0130, 0.021)), ellipsoid(up(p), (0.100, 0.013, -0.046), (0.019, 0.0130, 0.021))) * size
        self.m.part("Body", "Main", eye, lambda c: (shine(c, hexa("ffb52e")), over(c, step(0.006, 0.004, (up(c.p)[:, 2].abs() - 0.044).abs()), shine, hexa("5a1200"))), 60, density=1.6)
        teeth = []
        for k in range(-3, 4):
            teeth.append([(0.112 - 0.0035 * k * k, -0.072, k * 0.0150, 0.0085), (0.116 - 0.0035 * k * k, -0.046, k * 0.0150, 0.0050)])
        for k in (-2, -1, 1, 2):
            teeth.append([(0.100 - 0.0035 * k * k, -0.022, k * 0.0150, 0.0085), (0.104 - 0.0035 * k * k, -0.044, k * 0.0150, 0.0050)])
        ivory = lambda c: painted_bone(c)
        self.m.part("Body", "Main", lambda p, f=tubes(teeth, 0.002): f(up(p)) * size, ivory, 170, density=1.2)
        tusks = [spline([(0.098, -0.080, s * 0.066, 0.021), (0.134, -0.066, s * 0.084, 0.019), (0.148, -0.030, s * 0.090, 0.012), (0.142, 0.012, s * 0.086, 0.002)]) for s in (1, -1)]
        self.m.part("Body", "Main", lambda p, f=tubes(tusks, 0.002): f(up(p)) * size, ivory, 130, density=1.3)
        for s in (1, -1):
            ear = grown_ear(s)
            self.m.part("Body", "Main", lambda p, f=ear: f(up(p)) * size, greenskin, 80)

    def joints(self):
        self.m.node("ArmL", (0.02, 1.03, -0.29))
        self.m.node("ArmR", (0.02, 1.03, 0.29))
        self.m.node("LegL", (-0.04, 0.56, -0.12))
        self.m.node("LegR", (-0.04, 0.56, 0.12))

    def torso(self, gut=1.0):
        """A slab of a back, the neck thrust forwards."""
        frame = tubes([spline([(-0.05, 0.56, 0, 0.140), (-0.045, 0.72, 0, 0.145), (0.00, 0.89, 0, 0.165), (0.08, 1.03, 0, 0.130), (0.20, 1.09, 0, 0.095)]),
                       [(-0.02, 0.99, 0.06, 0.145), (0.02, 1.03, 0.24, 0.115)], [(-0.02, 0.99, -0.06, 0.145), (0.02, 1.03, -0.24, 0.115)]], 0.04)
        brawn = [ellipsoid_of((0.140, 0.955, s * 0.098), (0.085, 0.088, 0.112)) for s in (1, -1)] + [
            ellipsoid_of((0.095, 0.715, 0), (0.135 * gut, 0.130 * gut, 0.160 * gut)), ellipsoid_of((0.115, 0.835, 0.062), (0.080, 0.045, 0.072)), ellipsoid_of((0.115, 0.835, -0.062), (0.080, 0.045, 0.072)),
            ellipsoid_of((0.000, 0.830, 0.150), (0.100, 0.130, 0.075)), ellipsoid_of((0.000, 0.830, -0.150), (0.100, 0.130, 0.075))]

        def torso(p):
            d = frame(p)
            for lump in brawn:
                d = smin(d, lump(p), 0.012)
            return d
        self.flesh("Body", torso, 460, 140)

    def belt(self, right=None, left=IRON):
        """Straps across the chest, a wide belt, a buckle and hip plates."""
        self.m.part("Body", "Main", tubes([spline([(0.075, 1.080, 0.200, 0.022), (0.185, 0.960, 0.080, 0.022), (0.205, 0.820, -0.055, 0.022), (0.130, 0.700, -0.160, 0.022)])]), lambda c: leather(c, HIDE), 90)
        self.scrap("Body", at(0.205, 0.895, 0.015, rx=-48), (0.018, 0.034, 0.034), 0.010, colour=IRON * 1.2, tris=36)
        hips = lambda p: ellipsoid(p, (0.005, 0.620, 0), (0.205, 0.260, 0.205))
        self.m.part("Body", "Main", lambda p: smax(hips(p), (p[:, 1] - 0.610).abs() - 0.050, 0.012), lambda c: leather(c, HIDE * 0.75), 150, lambda p: 0.005 * noise(p, 40, 2) + 0.004 * bump((p[:, 1] - 0.610).abs() - 0.040, 0.004))
        self.scrap("Body", at(0.208, 0.610, 0), (0.018, 0.052, 0.058), 0.016, colour=IRON * 1.3, tris=50)
        for s in (1, -1):
            self.scrap("Body", at(0.020, 0.500, s * 0.262, rx=-s * 16), (0.115, 0.110, 0.024), 0.030, (-0.15, 0), (WARRED if right is None else right) if s > 0 else left, tris=60)
            self.scrap("Body", at(-0.215, 0.520, s * 0.085, rz=-14), (0.024, 0.095, 0.078), 0.024, colour=IRON * 0.9, tris=44)

    def rags(self, cape=True):
        """Ragged cloth in the team's colour, before and behind."""
        for name, sheet in (("Loose_Loincloth_1", drape(0.575, 0.235, (0.085, 0.105), (-0.205, -0.245), 0.05, 6, 0.012, lambda u: 0.07 * torch.sin(u * 8 + 1).abs(), True, 8, 7)),
                            ("Loose_Cape_1", drape(1.040, 0.330, (0.150, 0.235), (-0.205, -0.360), 0.10, 9, 0.024, lambda u: 0.12 * torch.sin(u * 7).abs() + 0.03 * torch.sin(u * 23), rows=8, cols=12)))[:2 if cape else 1]:
            self.m.hang(name, sheet.pivot)
            self.m.part(name, "Team", sheet.shape, lambda c: (cloth(c, TEAM, 1.0), setattr(c, "albedo", c.albedo * (1 - 0.45 * bump(noise(c.p * T(1, 0.3, 1), 24) - 0.5, 0.03))[:, None])), 0, sway=sheet.sway, sheet=sheet.sheet)

    def arm(self, node, s, elbow, hand, size=1.0, bracer=1.0, iron=0.9):
        """An arm like a ham, a banded bracer and a fist."""
        self.flesh(node, tubes([[(0.02, 1.03, s * 0.290, 0.105 * size), (0.030, 0.915, s * 0.372, 0.106 * size), (*elbow, 0.066 * size)], [(-0.045, 0.930, s * 0.375, 0.082 * size), (*elbow, 0.070 * size)], [(*elbow, 0.078 * size), (*hand, 0.060 * size)]], 0.012), 210)
        fore = along(elbow, hand)
        band = lambda q: step(0.046 * bracer, 0.050 * bracer, q[:, 1].abs())
        self.m.part(node, "Main", lambda p, f=fore: smax(length(f(p)[:, [0, 2]]) - 0.096 * size * bracer - 0.18 * f(p)[:, 1], f(p)[:, 1].abs() - 0.074 * bracer, 0.010) * 0.92,
               lambda c, f=fore: (weathered(c, IRON * iron, 1.3), over(c, band(f(c.p)), weathered, IRON * iron * 1.5, 1.0)), 120, lambda p, f=fore: 0.006 * band(f(p)) + 0.004 * noise(p, 28, 3))
        root = T(*elbow) * 0.75 + T(*hand) * 0.25
        self.spike(node, tuple((root + T(-0.045, -0.04, s * 0.055)).tolist()), tuple((root + T(-0.115, -0.085, s * 0.150)).tolist()), 0.026)
        fingers = [[(hand[0] + 0.015, hand[1], hand[2] - 0.022, 0.052), (hand[0] + 0.015, hand[1], hand[2] + 0.022, 0.052)]] + [
            [(hand[0] + 0.040, hand[1] + 0.040, hand[2] + z, 0.023), (hand[0] + 0.080, hand[1] + 0.012, hand[2] + z, 0.023), (hand[0] + 0.062, hand[1] - 0.034, hand[2] + z, 0.021)] for z in (-0.050, -0.017, 0.017, 0.050)]
        self.flesh(node, tubes(fingers, 0.007), 170)

    #: What a weapon is part of: the arm, or a great hammer of its own
    weapon = "ArmR"

    def haft(self, foot, head, radius=0.028):
        """A wooden shaft bound in hide. Gives its frame: x towards the cutting edge, forwards and down, y towards the head."""
        frame = along(head, foot, (0.5, -0.85, 0))
        half = float(length(T(*head) - T(*foot))) / 2
        self.m.part(self.weapon, "Main", lambda p: cylinder(frame(p), (0, 0, 0), (0, 1, 0), radius, half, 0.008),
                    lambda c: (leather(c, WOODEN), over(c, step(0.0, 0.3, torch.sin(frame(c.p)[:, 1] * 75)) * (frame(c.p)[:, 1].abs() < 0.17), leather, HIDE * 0.8)), 90,
                    lambda p: 0.005 * torch.sin(frame(p)[:, 1] * 150))
        return frame

    def blade(self, outline, place, thick, edge, tris=260):
        """A slab of steel flat to the sides, ground thin where edge comes near 0, painted red further in."""
        def steel(c):
            q = place(c.p)
            weathered(c, IRON * 1.35, 1.4, "5a4a40")
            over(c, step(0.055, 0.045, edge(q)), metal, hexa("c9c6bf"), 0.8, 0.9)
            over(c, step(0.60, 0.66, noise(c.p, 15, 4)) * step(0.055, 0.075, edge(q)), weathered, WARRED * 0.9, 1.2)
        self.m.part(self.weapon, "Main", lambda p: smax(outline(place(p)) * 0.85, place(p)[:, 2].abs() - thick + 0.30 * (0.055 - edge(place(p))).clamp(min=0) * thick / 0.021, 0.003) * 0.9,
                    steel, tris, lambda p: 0.004 * noise(p, 24, 3) * step(0.045, 0.060, edge(place(p))), 170)

    def cleaver(self):
        """The cleaver: a notched slab on a wooden haft, flat to the sides, its edge down and forwards."""
        a, b = (-0.115, 0.560, 0.375), (0.560, 0.955, 0.375)
        haft = along(b, a, (0.5, -0.85, 0))  # x towards the edge, y towards the head
        self.m.part("ArmR", "Main", lambda p: cylinder(haft(p), (0, 0, 0), (0, 1, 0), 0.027, 0.390, 0.008), lambda c: (leather(c, WOODEN), over(c, step(0.0, 0.3, torch.sin(haft(c.p)[:, 1] * 75)) * (haft(c.p)[:, 1].abs() < 0.17), leather, HIDE * 0.8)), 90,
               lambda p: 0.005 * torch.sin(haft(p)[:, 1] * 150))
        head = lambda p: (haft(p) - T(0.090, 0.345, 0)) / 1.22

        def outline(q):
            y = q[:, 1] + 0.175
            teeth = 0.030 * ((y % 0.070) / 0.070)
            flat = torch.stack([q[:, 0] - 0.140 - 0.20 * q[:, 1] - teeth + 0.015, -q[:, 0] - 0.110, q[:, 1].abs() - 0.170, (q[:, 1] - q[:, 0] - 0.235) * 0.7], 1).amax(1)
            return smax(flat, 0.022 - length(q[:, :2] - T(-0.055, 0.110)), 0.003)
        slab = lambda q: smax(outline(q) * 0.85, q[:, 2].abs() - 0.021 + 0.16 * (q[:, 0] - 0.050).clamp(min=0), 0.003) * 0.9

        def steel(c):
            q = head(c.p)
            weathered(c, IRON * 1.35, 1.4, "5a4a40")
            over(c, step(0.048, 0.056, q[:, 0]), metal, hexa("c9c6bf"), 0.8, 0.9)
            over(c, step(0.60, 0.66, noise(c.p, 15, 4)) * step(0.075, 0.055, q[:, 0]), weathered, WARRED * 0.9, 1.2)
        self.m.part("ArmR", "Main", lambda p: slab(head(p)) * 1.22, steel, 260, lambda p: 0.004 * noise(p, 24, 3) * step(0.06, 0.04, head(p)[:, 0]), 170)
        for y in (0.190, 0.395):
            self.scrap("ArmR", lambda p, y=y: haft(p) - T(0.004, y - 0.03, 0), (0.044, 0.018, 0.038), 0.012, colour=IRON * 0.8, rim=0, tris=36)

    def barrel(self, node, frame, start, end, radius, up=0.0, side=0.0, bore=0.68, rings=(), light=None, tris=110, colour=IRON):
        """A pipe along the frame's y, open at its end; light burns inside it."""
        def run(p):
            q = frame(p)
            return q[:, 1], length(q[:, [0, 2]] - T(up, side))

        def hoop(y):
            return torch.stack([step(0.020, 0.016, (y - r).abs()) for r in (end - 0.018, *rings)], 1).amax(1)

        def shape(p):
            y, r = run(p)
            return smax(smax(r - radius, (y - (start + end) / 2).abs() - (end - start) / 2, 0.005), -smax(r - radius * bore, end - 0.07 - y, 0.003), 0.003)

        def paint(c):
            y, r = run(c.p)
            weathered(c, colour * 1.1, 1.4, "6a4a34")
            over(c, hoop(y), weathered, IRON * 1.7, 1.1)
            inside = step(radius * bore * 1.03, radius * bore * 0.97, r) * (y > end - 0.075)
            over(c, inside, hot, light) if light is not None else over(c, inside, weathered, IRON * 0.2, 0.3)
        self.m.part(node, "Main", shape, paint, tris, lambda p: 0.10 * radius * hoop(run(p)[0]) + 0.003 * noise(p, 30, 2))

    def topknot(self, centre, spikes=((0.0, 0.0, 0.17),)):
        """A strapped iron cap on the back of the skull, with spikes: x and z on the cap, and how long."""
        x, y, z = centre
        cap = lambda p: smax(ellipsoid(p, (x - 0.030, y + 0.040, 0), (0.138, 0.130, 0.116)), 0.075 - (p[:, 1] - y) + 0.55 * (p[:, 0] - x), 0.008)
        self.m.part("Body", "Main", cap, lambda c: (leather(c, HIDE * 0.8), over(c, step(0.016, 0.012, c.p[:, 2].abs()), weathered, IRON * 1.3)), 110, lambda p: 0.007 * step(0.016, 0.012, p[:, 2].abs()))
        for dx, dz, long in spikes:
            self.spike("Body", (x - 0.045 + dx, y + 0.150 - 2 * dz * dz, dz), (x - 0.090 + 1.5 * dx, y + 0.150 + long, dz * 2.2), 0.030)

    def shot(self, node, frame, start, end, radius, side=0.0, up=0.0, tris=130):
        """A rocket: a steel case with a ring, and a red nose."""
        long = end - start
        body = tubes([[(up, start, side, radius), (up, start + 0.42 * long, side, radius)], [(up, start + 0.42 * long, side, radius), (up, start + 0.72 * long, side, radius * 0.66), (up, end, side, 0.003)]])
        self.m.part(node, "Main", lambda p: body(frame(p)), lambda c: (weathered(c, IRON * 1.3, 1.2), over(c, step(start + 0.40 * long, start + 0.41 * long, frame(c.p)[:, 1]), weathered, hexa("c0281a"), 0.9, "8a8078")), tris)

    def legs(self, knees=None, size=1.0):
        """Short bowed legs in hide and iron."""
        for name, s in (("LegL", -1), ("LegR", 1)):
            x, z = 0.055 * s, s * 0.235
            self.m.part(name, "Main", tubes([[(-0.04, 0.55, s * 0.12, 0.118 * size), (0.090 + x, 0.340, z, 0.086 * size), (-0.030 + x, 0.130, z, 0.072 * size)]], 0.02), lambda c: leather(c, hexa("3a302b")), 150, lambda p: 0.006 * noise(p * T(1, 2.5, 1), 20, 2))
            self.scrap(name, at(0.160 + x, 0.350, z, rz=-8), (0.034, 0.080, 0.080), 0.030, (0, 0.12), WARRED if knees is None else knees, 0.014, 70)
            self.spike(name, (0.180 + x, 0.365, z), (0.275 + x, 0.410, z), 0.022, 30)
            self.scrap(name, at(0.050 + x, 0.180, z, rz=-14), (0.052, 0.090, 0.086), 0.030, (0, -0.05), IRON * 0.95, 0.012, 70)
            foot = lambda p, x=x, z=z: smax(ellipsoid(p, (0.060 + x, 0.020, z), (0.180, 0.105, 0.105)), -p[:, 1], 0.008)
            self.m.part(name, "Main", foot, lambda c, x=x: (leather(c, HIDE * 0.55), over(c, step(0.180 + x, 0.186 + x, c.p[:, 0]), weathered, IRON, 1.3)), 150, lambda p, x=x: 0.006 * step(0.180 + x, 0.186 + x, p[:, 0]))


OLIVE, RUSTY, BARE, HORN = hexa("62661c"), hexa("4b3b32"), hexa("a08c7a"), hexa("d9c6a8")
RUST = hexa("a8441a")  # the orange-red of the gunners' plates
BONEWHITE, SOOT, SULPHUR, COPPER = hexa("dccfa8"), hexa("2c2a2d"), hexa("d29a16"), hexa("b8622a")  # each boy's own paint, to be told apart by from above


def olive(c, hue=None):
    """Dark olive hide, or another hue: yellow where the light falls, nearly black in the creases."""
    skin(c, OLIVE if hue is None else hue, hexa("4a4414") if hue is None else hue * 0.6, 190)
    c.albedo = c.albedo * (0.60 + 0.52 * noise(c.p, 12, 3))[:, None]
    c.albedo = mix(c.albedo, (hexa("a9a138") if hue is None else hue * 1.5).expand(len(c.p), 3), step(0.35, 1.0, c.n[:, 1]) * 0.45)
    c.albedo = mix(c.albedo, hexa("191b08").expand(len(c.p), 3), (step(0.85, 0.30, c.light) * 0.85).clamp(0, 1))


class Brawler(Raider):
    """The horde as drawn: as wide as tall, a small scowling head sunk under layered plates, forearms like barrels."""

    hue = None  # the colour of the hide, where it isn't olive

    def flesh(self, node, shape, tris, grid=130, density=1.0):
        self.m.part(node, "Main", shape, lambda c: olive(c, self.hue), tris, lambda p: 0.004 * noise(p, 14, 2) + 0.0012 * noise(p, 90, 2), grid, density)

    def joints(self):
        self.m.node("ArmL", (0.00, 0.93, -0.33))
        self.m.node("ArmR", (0.00, 0.93, 0.33))
        self.m.node("LegL", (-0.03, 0.46, -0.15))
        self.m.node("LegR", (-0.03, 0.46, 0.15))

    def iron(self, c, colour, rim, amount=1.4):
        """Painted scrap: chips down to brown iron, soot in the hollows and bright bare metal along the rim."""
        weathered(c, colour, amount, "3a2c26")
        chips = step(0.65, 0.70, noise(c.p, 15, 4))
        over(c, chips, weathered, RUSTY, 1.2)
        c.albedo = c.albedo * (0.62 + 0.55 * noise(c.p, 9, 3))[:, None]
        over(c, rim, weathered, BARE, 1.0, "5a4638")

    def horn(self, node, root, tip, radius, tris=60):
        """A fat curved spike in an iron collar, dark at the root and pale at the point."""
        a, b = T(*root), T(*tip)
        long = float(length(b - a))
        bow = T(0.13 * long, 0.13 * long * (abs(tip[1] - root[1]) < 0.7 * long), 0)
        far = lambda p: ((p - a) @ (b - a)) / long ** 2

        def curve(p):
            t = far(p).clamp(0, 1)
            return (length(p - a - (b - a) * t[:, None] - bow * (4 * t * (1 - t))[:, None]) - radius * (1 - t) ** 0.8 - 0.0015) * 0.85

        def paint(c):
            t = far(c.p)
            weathered(c, HORN, 0.7, "6a5038")
            c.albedo = mix(hexa("4a3020").expand(len(c.p), 3), c.albedo, step(0.12, 0.75, t + 0.25 * (noise(c.p, 40, 2) - 0.5)))
            over(c, step(0.20, 0.17, t), weathered, RUSTY * 1.4, 1.0)
        self.m.part(node, "Main", curve, paint, tris, lambda p: 0.10 * radius * step(0.20, 0.17, far(p)) + 0.07 * radius * noise(p * T(1, 0.25, 1), 60, 2))

    def shell(self, place, radii, edge, colour=WARRED, team=False, tris=200, thick=0.015):
        """A bent plate: a slice of an ellipsoid inside edge, its rim rolled and bare, with rivets along it."""
        rim = lambda q: step(-0.026, -0.022, edge(q))
        rivets = lambda q: step(0.010, 0.007, (edge(q) + 0.040).abs()) * step(0.80, 0.90, torch.sin(torch.atan2(q[:, 2], q[:, 0]) * 14))

        def paint(c):
            q = place(c.p)
            self.iron(c, TEAM if team else colour, torch.maximum(rim(q), rivets(q)))
        self.m.part("Body", "Team" if team else "Main", lambda p: smax(ellipsoid(place(p), (0, 0, 0), radii).abs() - thick, edge(place(p)), 0.004) * 0.9, paint, tris,
                    lambda p: 0.009 * rim(place(p)) + 0.006 * rivets(place(p)) + 0.006 * noise(p, 13, 3), 150)

    def shoulder(self, s, team=False, size=1.0, spikes=3, colour=WARRED):
        """An iron plate under a painted one, both drawn down to points."""
        lower = lambda q, low, deep: -q[:, 1] + low - deep * (1 - torch.sin(2 * torch.atan2(q[:, 2], q[:, 0])).abs()) ** 1.5
        under, top = at(-0.005, 0.930, s * 0.385, rx=s * 32), at(0.000, 0.950, s * 0.355, rx=s * 24)
        self.shell(under, (0.222 * size, 0.165 * size, 0.205 * size), lambda q: lower(q, -0.015, 0.060), RUSTY * 1.1, tris=170)
        self.shell(top, (0.235 * size, 0.180 * size, 0.220 * size), lambda q: lower(q, 0.055, 0.080), colour, team, tris=230)
        for x, y, z, tx, ty, tz, r in ((0.020, 1.105, 0.430, 0.000, 1.330, 0.560, 0.050), (0.110, 1.040, 0.470, 0.160, 1.150, 0.620, 0.034), (-0.110, 1.050, 0.460, -0.220, 1.190, 0.590, 0.040))[:spikes]:
            self.horn("Body", (x, y, s * z), (tx, ty, s * tz), r)

    def hood(self, colour=WARRED):
        """The plate over the neck, arched above the brow, with the tallest horns."""
        place = at(0.000, 0.940, 0)
        edge = lambda q: torch.stack([q[:, 0] - 0.215 + 0.25 * q[:, 2].abs(), -q[:, 1] + 0.020, q[:, 2].abs() - 0.215], 1).amax(1)
        self.shell(place, (0.300, 0.235, 0.260), edge, colour, tris=260, thick=0.018)
        for x, z, tx, ty, tz, r in ((0.045, 0.0, 0.010, 1.450, 0.0, 0.056), (-0.030, 0.125, -0.080, 1.360, 0.170, 0.042), (-0.030, -0.125, -0.080, 1.360, -0.170, 0.042), (-0.185, 0.0, -0.330, 1.220, 0.0, 0.044)):
            y = 0.940 + 0.235 * max(0.05, 1 - (x / 0.300) ** 2 - (z / 0.260) ** 2) ** 0.5
            self.horn("Body", (x, y - 0.012, z), (tx, ty, tz), r)

    def nape(self):
        """A small iron plate over the back of the neck."""
        self.scrap("Body", at(-0.130, 1.000, 0, rz=36), (0.050, 0.120, 0.170), 0.045, (0, 0.15), RUSTY * 1.3, 0.018, 70)

    def torso(self, gut=1.0):
        frame = tubes([spline([(-0.040, 0.460, 0, 0.150), (-0.030, 0.620, 0, 0.180), (0.000, 0.790, 0, 0.185), (0.090, 0.900, 0, 0.150), (0.200, 0.925, 0, 0.110)]),
                       [(-0.010, 0.870, 0.080, 0.165), (0.000, 0.915, 0.290, 0.130)], [(-0.010, 0.870, -0.080, 0.165), (0.000, 0.915, -0.290, 0.130)]], 0.03)
        lumps = [ellipsoid_of((0.100, 0.610, 0), (0.165 * gut, 0.140 * gut, 0.200 * gut))] + [ellipsoid_of(at_, size) for s in (1, -1) for at_, size in (
            ((0.145, 0.805, s * 0.108), (0.100, 0.082, 0.128)), ((0.000, 0.690, s * 0.165), (0.125, 0.150, 0.085)))]

        def whole(p):
            d = frame(p)
            for lump in lumps:
                d = smin(d, lump(p), 0.008)
            return d
        self.flesh("Body", whole, 420, 140)

    def head(self, centre, size=1.0):
        """Square and scowling: a slab of a brow over small deep eyes, a flat nose, a wide jaw with two short tusks."""
        up = lambda p: (p - T(*centre)) / size
        skull = lambda q: ellipsoid(q, (-0.020, 0.022, 0), (0.122, 0.108, 0.104))
        jaw = tubes([[(-0.010, -0.060, 0.082, 0.040), (0.078, -0.092, 0.058, 0.043)], [(-0.010, -0.060, -0.082, 0.040), (0.078, -0.092, -0.058, 0.043)], [(0.084, -0.094, 0.050, 0.043), (0.084, -0.094, -0.050, 0.043)]], 0.018)
        cheeks = tubes([[(0.070, -0.008, 0.070, 0.030), (0.092, -0.034, 0.036, 0.026)], [(0.070, -0.008, -0.070, 0.030), (0.092, -0.034, -0.036, 0.026)]], 0.01)
        brow = tubes([[(0.020, 0.062, 0.098, 0.022), (0.082, 0.056, 0.066, 0.027), (0.114, 0.030, 0.016, 0.026), (0.114, 0.030, -0.016, 0.026), (0.082, 0.056, -0.066, 0.027), (0.020, 0.062, -0.098, 0.022)]], 0.008)
        nose = tubes([[(0.112, 0.012, 0, 0.015), (0.126, -0.018, 0, 0.018)], [(0.120, -0.022, 0.024, 0.014), (0.120, -0.022, -0.024, 0.014)]], 0.008)
        mouth = lambda q: smax(torch.maximum((q[:, 1] + 0.056 + 3.2 * q[:, 2] ** 2).abs() - 0.0085, q[:, 2].abs() - 0.074), 0.060 - q[:, 0], 0.003)
        sockets = lambda q: torch.minimum(ellipsoid(q, (0.114, 0.008, 0.045), (0.036, 0.022, 0.029)), ellipsoid(q, (0.114, 0.008, -0.045), (0.036, 0.022, 0.029)))

        def whole(q):
            d = smin(smin(smin(smin(skull(q), jaw(q), 0.018), cheeks(q), 0.010), brow(q), 0.007), nose(q), 0.006)
            return smax(smax(d, -mouth(q), 0.004), -sockets(q), 0.005)
        lines = lambda q: torch.maximum(bump(q[:, 2].abs() - 0.040 - 0.45 * (-0.020 - q[:, 1]), 0.0035) * step(0.0, -0.01, q[:, 1]) * step(-0.075, -0.065, q[:, 1]),
                                        bump((q[:, 1] - 0.078 - 0.012 * torch.cos(q[:, 2] * 60)).abs() % 0.020 - 0.010, 0.003) * step(0.066, 0.072, q[:, 1])) * step(0.03, 0.06, q[:, 0])

        def paint(c):
            q = up(c.p)
            olive(c, self.hue)
            dark = torch.maximum(torch.maximum(step(0.008, 0.0, mouth(q)), step(0.010, 0.0, sockets(q))), 0.7 * lines(q))
            c.albedo = mix(c.albedo, hexa("120f07").expand(len(c.p), 3), dark * 0.92)
        self.m.part("Body", "Main", lambda p: whole(up(p)) * size, paint, 520, lambda p: 0.003 * noise(p, 26, 2) - 0.005 * lines(up(p)), 150, 1.8)
        shaded = lambda c: (olive(c, self.hue), setattr(c, "albedo", c.albedo * 0.62))
        for s in (1, -1):
            eye(self.m, (T(*centre) + T(0.088, 0.008, s * 0.045) * size).tolist(), 0.0225 * size, (1, -0.10, s * 0.12), hexa("ffae24"), shaded, s, above=0.30, below=0.46, white="a98d4e")
        teeth = [spline([(0.108, -0.086, s * 0.052, 0.0190), (0.127, -0.060, s * 0.057, 0.0165), (0.131, -0.024, s * 0.059, 0.002)]) for s in (1, -1)] + [
            [(0.118 - 6 * z * z, -0.072, z, 0.0085), (0.122 - 6 * z * z, -0.046, z, 0.003)] for z in (-0.030, -0.011, 0.011, 0.030)]
        self.m.part("Body", "Main", lambda p, f=tubes(teeth, 0.002): f(up(p)) * size, painted_bone, 170, density=1.4)
        for s in (1, -1):
            out = tubes([spline([(-0.010, 0.018, s * 0.092, 0.027), (-0.030, 0.040, s * 0.130, 0.024), (-0.070, 0.074, s * 0.172, 0.003)])], 0.01)
            dip = tubes([spline([(0.018, 0.022, s * 0.106, 0.014), (-0.006, 0.042, s * 0.136, 0.013), (-0.048, 0.072, s * 0.166, 0.003)])], 0.01)
            self.flesh("Body", lambda p, f=out, g=dip: smax(f(up(p)), -g(up(p)), 0.004) * size, 70)

    def arm(self, node, s, elbow, hand, size=1.0, spikes=True):
        """Deltoid, biceps and triceps cut deep, a banded barrel of a bracer and a fist to match."""
        e, h = T(*elbow), T(*hand)
        swell = [ellipsoid_of(tuple(v), r) for v, r in (((0.000, 0.895, s * 0.375), (0.125 * size, 0.130 * size, 0.115 * size)),
                 ((0.030 + 0.5 * elbow[0], 0.775, s * 0.455), (0.082 * size, 0.118 * size, 0.080 * size)), ((-0.062 + 0.5 * elbow[0], 0.780, s * 0.465), (0.072 * size, 0.125 * size, 0.078 * size)))]
        fore = tubes([[(*elbow, 0.086 * size), (*hand, 0.070 * size)]])

        def flesh(p):
            d = fore(p)
            for lump in swell:
                d = smin(d, lump(p), 0.010)
            return d
        self.flesh(node, flesh, 260)
        axis = along(elbow, hand, (0, 1, 0) if abs(hand[0] - elbow[0]) > 0.1 else (1, 0, 0))  # y towards the elbow
        bands = lambda y: torch.maximum(step(0.080, 0.084, y), torch.maximum(step(-0.088, -0.092, y), bump(y + 0.006, 0.011)))
        girth = lambda y: (0.132 + 0.16 * y + 0.4 * (y - 0.04).clamp(min=0)) * size

        def bracer(p):
            q = axis(p)
            turn = torch.atan2(q[:, 2], q[:, 0])
            return smax(length(q[:, [0, 2]]) - girth(q[:, 1]), (q[:, 1] - 0.010).abs() - 0.122 - 0.020 * torch.sin(turn * 5), 0.010) * 0.88
        self.m.part(node, "Main", bracer, lambda c: self.iron(c, RUSTY * 1.25, bands(axis(c.p)[:, 1])), 170, lambda p: 0.010 * bands(axis(p)[:, 1]) + 0.005 * noise(p, 24, 3), 130)
        if spikes:
            back = e - h
            back = back / length(back)
            for t, y in ((0.45, 0.02), (0.75, -0.05)):
                root = h + (e - h) * t + T(-0.02, y, s * 0.095 * size)
                self.horn(node, tuple(root.tolist()), tuple((root + T(-0.03, y, s * 0.115) + 0.03 * back).tolist()), 0.030, 40)
        x, y, z = hand
        knuckles = [[(x + 0.020, y, z - 0.035, 0.066 * size), (x + 0.020, y, z + 0.035, 0.066 * size)]] + [
            [(x + 0.045, y + 0.052 * size, z + d * size, 0.032 * size), (x + 0.100 * size, y + 0.018, z + d * size, 0.033 * size), (x + 0.082 * size, y - 0.048 * size, z + d * size, 0.029 * size)] for d in (-0.066, -0.022, 0.022, 0.066)]
        self.flesh(node, tubes(knuckles, 0.004), 220, density=1.2)

    def belt(self):
        """Crossed straps, a wide belt with an iron buckle, and hide and scrap over the hips."""
        for s in (1, -1):
            self.m.part("Body", "Main", tubes([spline([(0.120, 0.950, s * 0.190, 0.022), (0.235, 0.815, s * 0.085, 0.022), (0.250, 0.690, -s * 0.030, 0.022), (0.215, 0.540, -s * 0.170, 0.022)])]), lambda c: leather(c, HIDE * 0.7), 70)
        self.scrap("Body", at(0.262, 0.750, 0.010, rx=45), (0.020, 0.042, 0.042), 0.012, colour=RUSTY * 1.6, tris=40)
        hips = lambda p: ellipsoid(p, (0.020, 0.500, 0), (0.232, 0.260, 0.238))
        self.m.part("Body", "Main", lambda p: smax(hips(p), (p[:, 1] - 0.490).abs() - 0.048, 0.012), lambda c: leather(c, HIDE * 0.6), 130, lambda p: 0.005 * noise(p, 40, 2) + 0.005 * bump((p[:, 1] - 0.490).abs() - 0.038, 0.004))
        self.scrap("Body", at(0.255, 0.490, 0), (0.020, 0.060, 0.070), 0.018, colour=RUSTY * 1.6, tris=50)
        for s in (1, -1):
            self.scrap("Body", at(0.030, 0.385, s * 0.285, rx=-s * 20), (0.130, 0.110, 0.022), 0.034, (-0.15, 0), RUSTY * 1.2, tris=56)

    def rags(self, cape=True):
        """Ragged cloth in the team's colour, before and behind."""
        for name, sheet in (("Loose_Loincloth_1", drape(0.462, 0.130, (0.090, 0.120), (-0.250, -0.300), 0.05, 6, 0.012, lambda u: 0.08 * torch.sin(u * 7 + 1).abs(), True, 8, 7)),
                            ("Loose_Cape_1", drape(0.900, 0.240, (0.170, 0.250), (-0.240, -0.370), 0.10, 9, 0.024, lambda u: 0.13 * torch.sin(u * 7).abs() + 0.03 * torch.sin(u * 23), rows=8, cols=12)))[:2 if cape else 1]:
            self.m.hang(name, sheet.pivot)
            self.m.part(name, "Team", sheet.shape, lambda c: (cloth(c, TEAM, 1.0), setattr(c, "albedo", c.albedo * (0.62 + 0.5 * noise(c.p, 9, 3))[:, None])), 0, sway=sheet.sway, sheet=sheet.sheet)

    def legs(self):
        """Short pillars in hide, spiked knees, iron shins and clawed boots, set wide."""
        for name, s in (("LegL", -1), ("LegR", 1)):
            x, z = 0.060 * s, s * 0.300
            self.m.part(name, "Main", tubes([[(-0.030, 0.450, s * 0.150, 0.140), (0.105 + x, 0.290, z - s * 0.010, 0.112), (-0.010 + x, 0.110, z, 0.086)]], 0.02), lambda c: leather(c, hexa("33291f")), 140, lambda p: 0.007 * noise(p * T(1, 2.5, 1), 20, 2))
            self.scrap(name, at(0.180 + x, 0.285, z, rz=-10), (0.036, 0.080, 0.092), 0.032, (0, 0.14), RUSTY * 1.3, 0.016, 66)
            self.horn(name, (0.205 + x, 0.295, z), (0.310 + x, 0.345, z), 0.028, 36)
            self.scrap(name, at(0.095 + x, 0.140, z, rz=-10), (0.056, 0.078, 0.100), 0.030, (0, -0.05), RUSTY, 0.014, 60)
            foot = lambda p, x=x, z=z: smax(ellipsoid(p, (0.080 + x, 0.015, z), (0.185, 0.100, 0.120)), -p[:, 1], 0.008)
            self.m.part(name, "Main", foot, lambda c: leather(c, HIDE * 0.45), 110, lambda p: 0.006 * noise(p, 24, 2))
            for d in (-0.062, 0.0, 0.062):
                self.horn(name, (0.195 + x - 0.25 * abs(d), 0.040, z + d), (0.310 + x - 0.3 * abs(d), 0.012, z + 1.25 * d), 0.030, 34)


@sculpture
def orc_gretchin_raider(m):
    """The Raider: a stooping green brute in red scrap, a ragged war flag on the back, with a square cleaver on a long haft."""
    m.thrift = 0.88
    m.scale = 1.12, 1.12, 1.14
    k = Brawler(m)
    k.joints()
    k.torso()
    k.head((0.300, 0.985, 0), 1.10)
    k.shoulder(1, size=0.92)
    k.shoulder(-1, True, 0.88, 2)
    k.nape()
    # The flag, on a pole strapped to the back
    pole = tubes([[(-0.215, 0.680, -0.120, 0.022), (-0.330, 1.520, -0.150, 0.017)]])
    m.part("Body", "Main", pole, lambda c: leather(c, WOODEN), 50)
    k.horn("Body", (-0.330, 1.500, -0.150), (-0.345, 1.610, -0.154), 0.026, 30)
    rag = lambda p: torch.stack([(p[:, 0] + 0.325 + 0.13 * (1.50 - p[:, 1]) * -1 - 0.030 * torch.sin(p[:, 2] * 16)).abs() - 0.011, (p[:, 1] - 1.300).abs() - 0.175 + 0.030 * torch.sin(p[:, 2] * 43).abs(), (p[:, 2] - 0.090).abs() - 0.235 + 0.050 * torch.sin(p[:, 1] * 40).abs()], 1).amax(1) * 0.7
    m.part("Body", "Team", rag, lambda c: (cloth(c, TEAM, 1.0), over(c, skullmark((c.p[:, 2] - 0.090) / 0.120, (c.p[:, 1] - 1.300) / 0.120), cloth, hexa("17120f"))), 190, grid=130)
    k.belt()
    k.rags()
    k.arm("ArmL", -1, (0.000, 0.670, -0.480), (0.230, 0.520, -0.390), 0.92, False)
    k.arm("ArmR", 1, (-0.020, 0.660, 0.485), (0.225, 0.500, 0.415), 0.95)
    Brawler(Placed(m, lambda p: p - T(0.060, -0.190, 0.040), node="ArmR")).cleaver()
    k.legs()


@sculpture
def orc_gorefang(m):
    """The Boneslasher: armoured in bleached bone, leaning into a run, spiked plates trailing down its back and a crescent axe held low."""
    m.thrift = 0.8
    m.scale = 1.20, 1.18, 1.20
    k = Brawler(m)
    k.hue = hexa("8f8767")
    k.joints()
    k.torso()
    k.head((0.330, 0.975, 0), 1.08)
    # A strapped red crest behind the head
    k.scrap("Body", at(0.060, 1.110, 0, rz=16), (0.130, 0.040, 0.130), 0.036, (0.5, 0.6), BONEWHITE, 0.016, 80)
    for root, tip, r in (((0.030, 1.130, 0.0), (-0.050, 1.400, 0.0), 0.046), ((0.060, 1.125, 0.085), (0.040, 1.270, 0.145), 0.030), ((0.060, 1.125, -0.085), (0.040, 1.270, -0.145), 0.030), ((-0.060, 1.100, 0.0), (-0.200, 1.260, 0.0), 0.036)):
        k.horn("Body", root, tip, r, 40)
    k.shoulder(1, size=0.86, spikes=2, colour=BONEWHITE)
    k.shoulder(-1, True, 0.86, 2)
    # Plates down the spine and over the right hip, each with its spikes
    for x, y, z, rz, half, paint in ((-0.215, 0.880, 0.0, 14, (0.040, 0.130, 0.190), None), (-0.265, 0.680, 0.030, 20, (0.034, 0.125, 0.170), None), (-0.320, 0.480, 0.060, 26, (0.032, 0.125, 0.140), None), (-0.390, 0.300, 0.080, 32, (0.028, 0.115, 0.100), RUSTY)):
        k.scrap("Body", at(x, y, z, rz=-rz), half, 0.030, (0, -0.16), RUSTY if paint is None else paint, 0.016, 60, paint is None)
        for d in (0.085, -0.085) if half[2] > 0.15 else (0.0,):
            k.horn("Body", (x - 0.015, y + 0.020, z + d), (x - 0.220, y + 0.120, z + 1.8 * d), 0.042, 44)
    k.scrap("Body", at(-0.060, 0.390, 0.330, rx=-24, rz=-8), (0.130, 0.130, 0.030), 0.040, (-0.2, 0), BONEWHITE, 0.018, 60)
    k.horn("Body", (-0.080, 0.390, 0.350), (-0.210, 0.330, 0.520), 0.040, 40)
    # A beast's skull worn as a helmet, its teeth over the brow
    lid = lambda p: smin(ellipsoid(p, (0.310, 1.045, 0), (0.170, 0.105, 0.135)), ellipsoid(p, (0.455, 1.035, 0), (0.110, 0.060, 0.080)), 0.03)
    holes = lambda p: torch.minimum(ellipsoid(p, (0.420, 1.085, 0.075), (0.050, 0.040, 0.036)), ellipsoid(p, (0.420, 1.085, -0.075), (0.050, 0.040, 0.036)))
    m.part("Body", "Main", lambda p: smax(smax(lid(p), 1.028 - p[:, 1], 0.008), -holes(p), 0.006), lambda c: (painted_bone(c), over(c, step(0.012, 0.004, holes(c.p)), weathered, hexa("1c1510"))), 170, lambda p: 0.004 * noise(p, 30, 2))
    for s in (1, -1):
        k.horn("Body", (0.280, 1.090, s * 0.110), (0.260, 1.270, s * 0.330), 0.046, 44)
    k.belt()
    k.rags(False)
    k.arm("ArmL", -1, (-0.020, 0.670, -0.480), (0.170, 0.500, -0.420), 0.92, False)
    k.arm("ArmR", 1, (0.000, 0.660, 0.485), (0.250, 0.480, 0.415), 0.95)
    frame = k.haft((-0.080, 0.340, 0.415), (0.680, 0.660, 0.415), 0.030)
    head = lambda p: (frame(p) - T(0.050, 0.250, 0)) / 1.25
    tail = lambda q: torch.stack([q[:, 0] - 0.205 - 0.25 * (q[:, 1] + 0.060), q[:, 1] + 0.040, 0.030 - q[:, 0] - 0.24 * (q[:, 1] + 0.060)], 1).amax(1)  # the long lower horn
    edge = lambda q: torch.maximum(0.235 - length(q[:, :2] - T(-0.030, -0.010)), -tail(q))
    inner = lambda q: torch.maximum(0.150 + 0.014 * torch.sin(q[:, 1] * 80).abs() - length(q[:, :2] - T(-0.110, -0.170)), -q[:, 0] - 0.075)
    neck = lambda q: torch.maximum(q[:, 1].abs() - 0.085, (q[:, 0] - 0.030).abs() - 0.100)
    k.blade(lambda q: torch.minimum(torch.minimum(smax(length(q[:, :2] - T(-0.030, -0.010)) - 0.235, inner(q), 0.003), tail(q)), neck(q)), head, 0.022, edge, 300)
    for y in (0.205, 0.345):
        k.scrap("ArmR", lambda p, y=y: frame(p) - T(0.004, y, 0), (0.048, 0.022, 0.044), 0.012, colour=RUSTY * 1.3, rim=0, tris=36)
    k.legs()


@sculpture
def orc_warbrute(m):
    """The Brute: a wall of meat under layered black iron plates and horns, with a saw-toothed maul as long as its arm."""
    m.thrift = 0.83
    m.scale = 1.27, 1.20, 1.30
    k = Brawler(m)
    k.hue = hexa("3c4428")
    k.joints()
    k.torso(1.15)
    k.head((0.300, 0.935, 0), 0.98)
    k.hood(SOOT)
    k.shoulder(1, size=1.08, colour=SOOT)
    k.shoulder(-1, True)
    k.belt()
    k.rags()
    k.arm("ArmL", -1, (0.000, 0.670, -0.500), (0.230, 0.520, -0.400))
    k.arm("ArmR", 1, (-0.020, 0.660, 0.505), (0.230, 0.540, 0.425), 1.06)
    # The maul stands upright in the fist, its teeth ahead
    m.node("Hammer", (0.270, 0.540, 0.425))
    k.weapon = "Hammer"
    frame = k.haft((0.270, 0.180, 0.425), (0.270, 1.200, 0.425), 0.040)
    head = lambda p: frame(p) - T(0.010, 0.250, 0)
    tooth = lambda q: ((q[:, 1] + 0.235) % 0.094) / 0.094
    edge = lambda q: 0.088 + 0.075 * (1 - (2 * tooth(q) - 1).abs()) - q[:, 0]
    k.blade(lambda q: smax(-edge(q) * 0.6, torch.stack([-q[:, 0] - 0.080, q[:, 1].abs() - 0.215], 1).amax(1), 0.003), head, 0.040, edge, 300)
    for y, half in ((0.215, (0.128, 0.042, 0.078)), (-0.215, (0.108, 0.034, 0.066))):
        k.scrap("Hammer", lambda p, y=y: head(p) - T(0.004, y, 0), half, 0.020, colour=RUSTY * 1.3, tris=70)
    k.horn("Hammer", (0.270, 1.170, 0.425), (0.270, 1.330, 0.425), 0.040, 50)
    for y in (-0.110, 0.0, 0.110):
        for side in (0.041, -0.041):
            m.part("Hammer", "Main", lambda p, y=y, side=side: ellipsoid(head(p), (-0.010, y, side), (0.020, 0.020, 0.014)), lambda c: weathered(c, WARRED * 1.3, 0.8), 20)
    k.legs()


@sculpture
def orc_scrapshot(m):
    """The Skullshot: a bucket for a helmet, sulphur-yellow plates and a powder keg on the back; a wide-mouthed scrap gun held level across the belly in both hands."""
    m.thrift = 0.88
    m.scale = 1.14, 1.13, 1.15
    k = Brawler(m)
    k.hue = hexa("7b9a22")
    k.joints()
    k.torso()
    k.head((0.290, 0.990, 0), 1.10)
    # The bucket, tipped back off the brow, and the keg
    pail = along((0.225, 1.330, 0), (0.285, 1.050, 0), (1, 0, 0))
    m.part("Body", "Main", lambda p: smax((length(pail(p)[:, [0, 2]]) - 0.152 + 0.16 * pail(p)[:, 1]) * 0.95, pail(p)[:, 1].abs() - 0.140, 0.012),
           lambda c: k.iron(c, SULPHUR, step(0.022, 0.018, (pail(c.p)[:, 1].abs() - 0.118).abs())), 150, lambda p: 0.008 * step(0.022, 0.018, (pail(p)[:, 1].abs() - 0.118).abs()))
    keg = along((-0.350, 1.230, 0), (-0.300, 0.740, 0), (1, 0, 0))
    hoop = lambda p: step(0.022, 0.018, (keg(p)[:, 1].abs() - 0.130).abs())
    m.part("Body", "Team", lambda p: smax(length(keg(p)[:, [0, 2]]) - 0.190 + 0.55 * keg(p)[:, 1] ** 2, keg(p)[:, 1].abs() - 0.235, 0.012) * 0.95,
           lambda c: (leather(c, TEAM * 0.8), over(c, hoop(c.p), weathered, IRON), over(c, skullmark(keg(c.p)[:, 2] / 0.105, keg(c.p)[:, 1] / 0.110) * (keg(c.p)[:, 0] < 0), weathered, hexa("e6dfcc"))), 210, lambda p: 0.010 * hoop(p))
    k.shoulder(1, size=0.90, spikes=1, colour=SULPHUR)
    k.shoulder(-1, True, 0.90, 1)
    k.belt()
    k.rags(False)
    k.arm("ArmL", -1, (0.130, 0.680, -0.440), (0.480, 0.560, -0.050), 0.90, False)
    k.arm("ArmR", 1, (-0.060, 0.670, 0.490), (0.150, 0.560, 0.350), 0.95, False)
    gun = along((1.000, 0.660, 0.090), (0.000, 0.620, 0.340), (0, 1, 0))  # x up, y towards the muzzle
    k.scrap("ArmR", lambda p: gun(p) - T(0.000, -0.080, 0), (0.090, 0.230, 0.066), 0.024, colour=IRON * 0.9, tris=90)
    k.scrap("ArmR", lambda p: gun(p) - T(0.016, 0.010, 0), (0.044, 0.090, 0.074), 0.012, colour=RUST, rim=0.010, tris=60)
    k.scrap("ArmR", lambda p: gun(p) - T(-0.045, -0.400, 0), (0.075, 0.090, 0.040), 0.020, colour=WOODEN * 0.8, rim=0, tris=44)
    k.scrap("ArmR", lambda p: gun(p) - T(-0.120, 0.090, 0), (0.060, 0.080, 0.040), 0.018, colour=RUSTY * 1.4, tris=50)
    k.barrel("ArmR", gun, 0.110, 0.500, 0.092, 0.004, rings=(0.180, 0.330), light=EMBER, tris=190)
    k.barrel("ArmR", gun, -0.250, 0.300, 0.030, 0.124, rings=(0.040,), tris=70)
    m.part("ArmR", "Main", lambda p: smax((length(gun(p)[:, :2] - T(0.185, 0.330)) - 0.050).abs() - 0.015, gun(p)[:, 2].abs() - 0.020, 0.003), lambda c: weathered(c, IRON * 1.5, 1.0), 80)
    k.legs()


@sculpture
def orc_boomshoota(m):
    """The Rokketeer: goggles, a spiked leather cap and a fat red-nosed rocket on the shoulder."""
    m.thrift = 0.84
    m.scale = 1.13, 1.12, 1.15
    k = Brawler(m)
    k.joints()
    k.torso(1.06)
    k.head((0.300, 0.975, 0), 1.10)
    k.topknot((0.280, 0.975, 0), ())
    for z in (0.060, -0.060):
        k.horn("Body", (0.190, 1.100, z), (0.140, 1.230, 1.7 * z), 0.030, 40)
        lens = lambda q, z=z: length(q[:, 1:] - T(0.985, 0.85 * z))
        m.part("Body", "Main", lambda p, z=z: cylinder(p, (0.425, 0.985, 0.85 * z), (1, 0.05, 0), 0.050, 0.030, 0.006),
               lambda c, f=lens: (weathered(c, IRON * 1.5, 1.1), over(c, step(0.037, 0.034, f(c.p)) * (c.n[:, 0] > 0.4), shine, hexa("9fc4c8") * 0.35)), 60, lambda p, f=lens: -0.008 * step(0.037, 0.034, f(p)) * (p[:, 0] > 0.43))
    m.part("Body", "Main", lambda p: smax(ellipsoid(p, (0.280, 0.990, 0), (0.158, 0.170, 0.140)).abs() - 0.008, (p[:, 1] - 0.985).abs() - 0.018, 0.004), lambda c: leather(c, HIDE * 0.6), 60)
    k.shoulder(1, size=0.80, spikes=0)
    k.shoulder(-1, True, 0.92, 2)
    k.belt()
    k.rags(False)
    k.arm("ArmL", -1, (0.020, 0.670, -0.480), (0.270, 0.530, -0.290), 0.95, False)
    k.arm("ArmR", 1, (0.090, 0.740, 0.500), (0.320, 0.975, 0.400), 0.90, False)
    tube = along((0.780, 1.330, 0.270), (-0.440, 1.130, 0.310), (0, 1, 0))
    k.barrel("ArmR", tube, -0.540, 0.250, 0.108, bore=0.80, rings=(-0.480, -0.180, 0.060), tris=210, colour=RUSTY * 1.6)
    k.shot("ArmR", tube, 0.130, 0.700, 0.128, tris=220)
    k.scrap("ArmR", lambda p: tube(p) - T(0.020, -0.060, 0), (0.114, 0.080, 0.116), 0.036, colour=HIDE, tris=70)
    k.barrel("ArmR", tube, -0.100, 0.130, 0.026, 0.146, 0.0, rings=(), tris=54)
    pack = at(-0.250, 0.700, -0.060, rz=-10)
    k.scrap("Body", pack, (0.060, 0.140, 0.150), 0.026, colour=RUSTY * 1.3, tris=60)
    for z in (-0.070, 0.070):
        k.shot("Body", lambda p: pack(p) + T(0.050, 0, 0), -0.170, 0.330, 0.056, z, tris=80)
    k.legs()


@sculpture
def orc_deadeye(m):
    """The Big Zappa: copper plates and a tall coil mast on the back, a fat copper coil gun held up across the chest. The lightning only comes when it fires."""
    m.thrift = 0.8
    m.scale = 1.12, 1.12, 1.14
    blue = hexa("1467e0")
    k = Brawler(m)
    k.hue = hexa("4d7f58")
    k.joints()
    k.torso()
    k.head((0.290, 0.985, 0), 1.10)
    k.topknot((0.270, 0.985, 0), ())
    for root, tip, r in (((0.180, 1.120, 0.0), (0.110, 1.400, 0.0), 0.048), ((0.110, 1.095, 0.080), (0.050, 1.210, 0.150), 0.030), ((0.110, 1.095, -0.080), (0.050, 1.210, -0.150), 0.030)):
        k.horn("Body", root, tip, r, 44)
    k.shoulder(1, size=0.94, spikes=1, colour=COPPER)
    k.shoulder(-1, True, 0.90, 2)
    # The generator and its mast: copper rings, smaller upwards, under a ball
    k.scrap("Body", at(-0.290, 0.800, 0, rz=-6), (0.090, 0.170, 0.170), 0.034, colour=RUSTY * 1.5, tris=70)
    mast = lambda p: length(p[:, [0, 2]] - T(-0.310, 0))
    m.part("Body", "Main", lambda p: smax(mast(p) - 0.034, (p[:, 1] - 1.190).abs() - 0.270, 0.006), lambda c: weathered(c, hexa("2b2622"), 0.8), 50)
    for y, wide in ((1.040, 0.165), (1.150, 0.140), (1.250, 0.115), (1.340, 0.090)):
        m.part("Body", "Main", lambda p, y=y, wide=wide: torch.sqrt((mast(p) - wide * 0.72) ** 2 + (p[:, 1] - y) ** 2) - 0.036, lambda c: (metal(c, COPPER * 1.25, 0.8, 0.6)), 100)
    m.part("Body", "Main", lambda p: length(p - T(-0.310, 1.480, 0)) - 0.078, lambda c: metal(c, hexa("cdb79a"), 0.9, 0.4), 80)
    k.belt()
    k.rags()
    k.arm("ArmL", -1, (0.130, 0.680, -0.440), (0.500, 0.640, -0.060), 0.90, False)
    k.arm("ArmR", 1, (-0.040, 0.660, 0.490), (0.180, 0.480, 0.370), 0.95)
    gun = along((0.920, 1.010, 0.060), (0.020, 0.390, 0.380), (0, 1, 0))
    k.scrap("ArmR", lambda p: gun(p) - T(0.000, -0.420, 0), (0.040, 0.200, 0.036), 0.018, colour=WOODEN, rim=0, tris=50)
    k.scrap("ArmR", lambda p: gun(p) - T(0.000, -0.080, 0), (0.088, 0.130, 0.084), 0.028, colour=RUSTY * 1.5, tris=90)
    k.barrel("ArmR", gun, 0.030, 0.400, 0.104, rings=(0.060, 0.215), colour=hexa("9a5428"), light=blue, tris=170)
    coil = lambda p, y: (torch.sqrt((length(gun(p)[:, [0, 2]]) - 0.108) ** 2 + (gun(p)[:, 1] - y) ** 2) - 0.024)
    for y in (0.110, 0.165, 0.285, 0.335):
        m.part("ArmR", "Main", lambda p, y=y: coil(p, y), lambda c: shine(c, blue, 0.7), 80)
    k.barrel("ArmR", gun, 0.380, 0.520, 0.056, rings=(0.450,), colour=hexa("9a5428"), light=hexa("c8ecff"), tris=70)
    k.legs()


@sculpture
def orc_crusher(m):
    """The Ironhide: a wall of an orc behind an iron door with the horde's skull on it."""
    m.thrift = 0.83
    m.scale = 1.28, 1.24, 1.22
    m.reach = 1.35
    k = Brawler(m)
    k.joints()
    k.torso(1.08)
    k.head((0.280, 0.990, 0), 1.02)
    k.topknot((0.255, 0.985, 0), ())
    for root, tip, r in (((0.170, 1.115, 0.0), (0.110, 1.330, 0.0), 0.046), ((0.100, 1.090, 0.080), (0.050, 1.200, 0.145), 0.030), ((0.100, 1.090, -0.080), (0.050, 1.200, -0.145), 0.030)):
        k.horn("Body", root, tip, r, 44)
    k.shoulder(1, size=1.0, spikes=2, colour=RUST)
    k.shoulder(-1, True, 1.0)
    k.nape()
    k.belt()
    k.rags()
    k.arm("ArmR", 1, (-0.020, 0.660, 0.505), (0.220, 0.470, 0.440), 1.12)
    k.arm("ArmL", -1, (0.080, 0.670, -0.490), (0.360, 0.600, -0.330), 0.95, False)
    door = at(0.530, 0.560, -0.230, rz=4)  # x out of the shield, y up
    inside = lambda q: torch.maximum(q[:, 1].abs() - 0.340, q[:, 2].abs() - 0.225)
    bolts = lambda q: length(torch.stack([q[:, 1].abs() - 0.375, q[:, 2].abs() - 0.262], 1))

    def paint(c):
        q = door(c.p)
        k.iron(c, RUSTY * 1.5, torch.maximum(step(0.092, 0.098, inside(q)), step(0.034, 0.030, bolts(q))))
        front = step(0.004, -0.004, inside(q)) * (c.n[:, 0] > 0.3)
        over(c, front, weathered, WARRED * 1.15, 1.3)
        over(c, front * step(0.60, 0.68, noise(c.p * T(1, 0.35, 1), 22, 3)), weathered, WARRED * 0.45, 1.2)
        over(c, front * skullmark(q[:, 2] / 0.165, (q[:, 1] - 0.010) / 0.185), weathered, hexa("e6dfcc"), 0.7, "8a8078")
    m.part("ArmL", "Main", lambda p: block(door(p), (0.044, 0.440, 0.325), 0.050, (0, 0), 0, 0.008), paint, 330,
           lambda p: 0.022 * step(-0.006, 0.006, inside(door(p))) + 0.020 * step(0.034, 0.024, bolts(door(p))) + 0.004 * noise(p, 22, 3), 150, 1.5)
    for y, z in ((0.385, 0.0), (-0.385, 0.0), (0.0, 0.275), (0.0, -0.275)):
        k.scrap("ArmL", lambda p, y=y, z=z: door(p) - T(0.056, y, z), (0.026, 0.050, 0.044), 0.018, colour=RUSTY * 1.9, tris=40)
    k.scrap("ArmL", lambda p: door(p) - T(0, 0.545, 0), (0.036, 0.030, 0.130), 0.018, colour=WOODEN * 0.9, tris=50)
    for z in (0.115, -0.115):
        k.scrap("ArmL", lambda p, z=z: door(p) - T(0, 0.485, z), (0.040, 0.070, 0.030), 0.016, colour=RUSTY * 1.6, tris=40)
    k.legs()


@sculpture
def orc_bombardier(m):
    """The Warboar: a small orc with a rocket tube riding a huge armoured boar, its mouth wide open."""
    m.thrift = 0.98
    m.scale = 1.32, 1.32, 1.27
    m.reach = 1.35
    m.node("Turret", (-0.23, 0.88, 0))
    for name, x, z in (("ArmL", 0.16, -0.20), ("ArmR", 0.16, 0.20), ("LegL", -0.40, -0.18), ("LegR", -0.40, 0.18)):
        m.node(name, (x - 0.07, 0.54, z))
    # Everything sits a little back, so the long head doesn't reach too far past its middle
    m = Placed(m, lambda p: p + T(0.07, 0, 0))
    k = Brawler(m)

    # The hide behind, dark fur over neck and chest, a spiked collar of scrap
    barrel = tubes([spline([(-0.470, 0.580, 0, 0.170), (-0.330, 0.620, 0, 0.225), (-0.080, 0.625, 0, 0.235), (0.160, 0.640, 0, 0.255)])], 0.03)
    k.flesh("Body", barrel, 330, 130)
    fur = lambda c: (hair(c, hexa("3d2c20"), c.p * T(0.16, 0.50, 0.50)), setattr(c, "albedo", c.albedo * (0.45 + 0.75 * noise(c.p * T(0.5, 1, 1), 26, 3))[:, None]))
    tufts = lambda p: 0.030 * noise(p * T(0.35, 1, 1), 24, 2) - 0.008
    mane = tubes([[(0.030, 0.640, 0, 0.245), (0.200, 0.640, 0, 0.292), (0.400, 0.590, 0, 0.250)], [(0.300, 0.420, 0, 0.170), (0.420, 0.440, 0, 0.170)]], 0.03)
    m.part("Body", "Main", mane, fur, 460, tufts, 140)
    for x, y, z, tx, ty, tz, r in ((0.120, 0.900, 0.0, 0.020, 1.060, 0.0, 0.040), (0.290, 0.880, 0.080, 0.250, 1.010, 0.140, 0.034), (0.290, 0.880, -0.080, 0.250, 1.010, -0.140, 0.034),
                                   *((x, y, s * z, x - 0.130, y + 0.030, s * (z + 0.110), 0.036) for s in (1, -1) for x, y, z in ((0.150, 0.740, 0.255), (0.230, 0.600, 0.275), (0.170, 0.480, 0.240)))):
        k.horn("Body", (x, y, z), (tx, ty, tz), r, 34)

    # The head: a snout and a jaw flung apart, red inside
    # Made long and level, then set short, broad and low
    skull = Placed(m, lambda p: (p - T(0.300, -0.070, 0)) / T(0.80, 1.0, 1.22) + T(0.300, 0, 0), 0.86)
    top = tubes([spline([(0.340, 0.715, 0, 0.195), (0.520, 0.750, 0, 0.170), (0.700, 0.725, 0, 0.118), (0.830, 0.700, 0, 0.088)]), [(0.470, 0.640, 0.095, 0.095), (0.760, 0.655, 0.055, 0.060)], [(0.470, 0.640, -0.095, 0.095), (0.760, 0.655, -0.055, 0.060)]], 0.02)
    low = tubes([[(0.340, 0.430, 0, 0.165), (0.560, 0.285, 0, 0.120)], [(0.520, 0.285, 0.070, 0.080), (0.760, 0.250, 0.040, 0.065)], [(0.520, 0.285, -0.070, 0.080), (0.760, 0.250, -0.040, 0.065)]], 0.02)
    throat = tubes([[(0.420, 0.500, 0, 0.070), (0.620, 0.480, 0, 0.125), (0.980, 0.465, 0, 0.190)]])
    socket = lambda p: torch.minimum(ellipsoid(p, (0.625, 0.795, 0.138), (0.058, 0.046, 0.050)), ellipsoid(p, (0.625, 0.795, -0.138), (0.058, 0.046, 0.050)))
    nostril = lambda p: torch.minimum(ellipsoid(p, (0.912, 0.712, 0.032), (0.024, 0.024, 0.017)), ellipsoid(p, (0.912, 0.712, -0.032), (0.024, 0.024, 0.017)))

    def face(c):
        fur(c)
        over(c, step(0.80, 0.84, c.p[:, 0]) * (c.p[:, 1] > 0.55), leather, hexa("6a4038"))
        c.albedo = mix(c.albedo, hexa("140a06").expand(len(c.p), 3), torch.maximum(step(0.012, 0.0, socket(c.p)), step(0.006, 0.0, nostril(c.p))))
        over(c, step(0.016, 0.004, throat(c.p)), leather, hexa("7a1a14"))
    skull.part("Body", "Main", lambda p: smax(smax(smax(smin(top(p), low(p), 0.05), -throat(p), 0.008), -socket(p), 0.006), -nostril(p), 0.003), face, 640, lambda p: tufts(p) * 0.5 * step(0.60, 0.45, p[:, 0]) + 0.004 * noise(p, 40, 2), 150, 1.3)
    # A plate of bone and iron over brow and snout, stained red
    scowl = tubes([[(0.520, 0.862, s * 0.140, 0.026), (0.610, 0.835, s * 0.138, 0.030), (0.705, 0.785, s * 0.092, 0.024)] for s in (1, -1)], 0.004)
    mask_edge = lambda p: torch.maximum(0.745 - p[:, 1] - 0.10 * (p[:, 0] - 0.45) + 0.012 * torch.sin(p[:, 0] * 45), torch.maximum(0.330 - p[:, 0], p[:, 0] - 0.860))
    skull.part("Body", "Main", lambda p: smin(smax(smax(top(p) - 0.017, mask_edge(p), 0.004), 0.016 - socket(p), 0.005), scowl(p), 0.012),
           lambda c: (k.iron(c, hexa("5e4a3e"), step(-0.020, -0.014, mask_edge(c.p))), over(c, step(0.52, 0.60, noise(c.p, 11, 3)) * step(0.08, 0.05, c.p[:, 2].abs()), weathered, WARRED, 1.2), over(c, step(0.046, 0.030, socket(c.p)), leather, hexa("1a100b"))),
           330, lambda p: 0.006 * noise(p, 18, 3) - 0.006 * bump(p[:, 2] + 0.01 * torch.sin(p[:, 0] * 30), 0.005), 140, 1.2)
    dark = lambda c: leather(c, hexa("2c1d14"))
    for s in (1, -1):
        eye(skull, (0.597, 0.786, s * 0.108), 0.043, (0.76, -0.06, s * 0.65), hexa("ffc814"), dark, s, True, 0.55, 0.26, 0.42)
    skull.part("Body", "Main", tubes([spline([(0.480, 0.390, 0, 0.055), (0.640, 0.372, 0, 0.050), (0.800, 0.395, 0, 0.034)])]), lambda c: leather(c, hexa("b8484a")), 70, lambda p: -0.008 * bump(p[:, 2], 0.008))
    for s in (1, -1):
        out = tubes([spline([(0.380, 0.830, s * 0.140, 0.060), (0.330, 0.930, s * 0.220, 0.058), (0.270, 1.060, s * 0.290, 0.003)])])
        dip = tubes([spline([(0.425, 0.850, s * 0.165, 0.038), (0.375, 0.940, s * 0.238, 0.040), (0.310, 1.030, s * 0.290, 0.003)])])
        skull.part("Body", "Main", lambda p, f=out, g=dip: smax(f(p), -g(p), 0.005), lambda c, g=dip: (leather(c, hexa("5a4234")), over(c, step(0.012, 0.002, g(c.p)), leather, hexa("b07a5c"))), 70)
    fangs = []
    for s in (1, -1):
        for x, z, long, r in ((0.600, 0.098, 0.060, 0.017), (0.665, 0.088, 0.105, 0.024), (0.725, 0.076, 0.055, 0.016), (0.780, 0.064, 0.055, 0.016), (0.840, 0.046, 0.090, 0.022)):
            fangs.append([(x, 0.640, s * z, r), (x + 0.010, 0.615 - long, s * z, 0.002)])
        for x, z, long, r in ((0.600, 0.110, 0.055, 0.017), (0.665, 0.098, 0.075, 0.021), (0.730, 0.080, 0.050, 0.016), (0.790, 0.055, 0.060, 0.018)):
            fangs.append([(x, 0.315, s * z, r), (x + 0.010, 0.350 + long, s * z, 0.002)])
    for z in (-0.022, 0.022):
        fangs += [[(0.880, 0.625, z, 0.014), (0.884, 0.565, z, 0.003)], [(0.815, 0.290, z, 0.014), (0.822, 0.352, z, 0.003)]]
    skull.part("Body", "Main", tubes(fangs, 0.002), painted_bone, 330, density=1.2)
    tusks = [spline([(0.580, 0.330, s * 0.110, 0.050), (0.640, 0.330, s * 0.225, 0.054), (0.700, 0.470, s * 0.275, 0.042), (0.720, 0.640, s * 0.250, 0.002)]) for s in (1, -1)] + [
        spline([(0.780, 0.270, s * 0.060, 0.032), (0.860, 0.300, s * 0.110, 0.030), (0.910, 0.440, s * 0.120, 0.002)]) for s in (1, -1)]
    skull.part("Body", "Main", tubes(tusks, 0.002), painted_bone, 260, lambda p: 0.003 * noise(p * T(1, 0.4, 1), 60, 2), 140, 1.2)

    # Legs: olive hams, iron cuffs, clawed feet
    for name, s, paths, x in (("ArmL", -1, None, 0.190), ("ArmR", 1, None, 0.190), ("LegL", -1, 1, -0.400), ("LegR", 1, 1, -0.400)):
        z = s * 0.265
        leg = tubes([[(-0.390, 0.530, s * 0.200, 0.180), (-0.300, 0.300, z, 0.100)], [(-0.300, 0.500, s * 0.235, 0.130), (-0.255, 0.330, z, 0.085)], [(-0.300, 0.295, z, 0.100), (-0.440, 0.150, z, 0.064), (-0.410, 0.055, z, 0.070)]] if paths else
                    [[(0.150, 0.530, s * 0.205, 0.150), (0.105, 0.310, z, 0.092)], [(0.085, 0.420, z + s * 0.030, 0.095), (0.080, 0.300, z, 0.070)], [(0.110, 0.290, z, 0.086), (0.195, 0.060, z, 0.070)], [(0.150, 0.230, z, 0.074), (0.190, 0.120, z, 0.060)]], 0.006)
        k.flesh(name, lambda p, f=leg: smax(f(p), -p[:, 1], 0.006), 200)
        m.part(name, "Main", lambda p, f=leg: smax(f(p) - 0.018, (p[:, 1] - 0.120).abs() - 0.034, 0.006), lambda c: k.iron(c, RUSTY * 1.2, step(0.022, 0.026, (c.p[:, 1] - 0.120).abs())), 60)
        for d in (-0.052, 0.0, 0.052):
            k.horn(name, (x + 0.030, 0.042, z + d), (x + 0.165 - 0.4 * abs(d), 0.010, z + 1.25 * d), 0.036, 30)

    # Saddle cloth in the team's colour, girth straps, packs behind the rider
    cloth_edge = lambda p: torch.stack([p[:, 0] - 0.060, -0.390 - p[:, 0], 0.430 + 0.030 * torch.sin(p[:, 0] * 40).abs() - p[:, 1]], 1).amax(1)
    m.part("Body", "Team", lambda p: smax((barrel(p) - 0.022).abs() - 0.010, cloth_edge(p), 0.004), lambda c: (cloth(c, TEAM, 1.0), over(c, step(-0.030, -0.024, cloth_edge(c.p)), leather, HIDE * 0.7)), 230, lambda p: 0.006 * noise(p, 20, 2))
    for x in (-0.230, -0.030):
        m.part("Body", "Main", lambda p, x=x: smax(barrel(p) - 0.036, (p[:, 0] - x).abs() - 0.020, 0.004), lambda c: leather(c, HIDE * 0.6), 80)
    for s in (1, -1):
        k.scrap("Body", at(-0.430, 0.780, s * 0.170, rx=s * 16, rz=14), (0.075, 0.095, 0.065), 0.022, colour=HIDE * 0.8, tris=50)
        m.part("Body", "Team", lambda p, s=s: cylinder(p, (-0.450, 0.905, 0), (0, 0, 1), 0.070, 0.215, 0.012), lambda c: cloth(c, TEAM, 1.0), 44) if s > 0 else None
        m.part("Body", "Main", tubes([[(-0.150, 0.905, s * 0.090, 0.082), (0.010, 0.840, s * 0.270, 0.066)], [(0.010, 0.835, s * 0.275, 0.058), (-0.060, 0.660, s * 0.300, 0.050)], [(-0.060, 0.640, s * 0.300, 0.050), (0.040, 0.630, s * 0.305, 0.044)]], 0.01),
               lambda c: leather(c, hexa("33291f")), 100)

    # The rider, at half size, turning on the saddle with the tube under one arm
    small = 0.52
    r = Brawler(Placed(m, lambda p: (p - T(-0.160, 0.880 - 0.460 * small, 0)) / small, small, "Turret", 0.42))
    r.torso()
    r.head((0.270, 1.000, 0), 1.12)
    r.shoulder(1, spikes=2)
    r.shoulder(-1, True, spikes=2)
    for s in (1, -1):
        r.horn("Body", (0.000, 1.060, s * 0.520), (-0.060, 1.330, s * 0.800), 0.062, 90)
    r.arm("ArmL", -1, (0.060, 0.690, -0.480), (0.330, 0.640, -0.300), spikes=False)
    r.arm("ArmR", 1, (-0.060, 0.690, 0.500), (0.200, 0.620, 0.440), spikes=False)
    tube = along((0.980, 0.860, 0.440), (-0.300, 0.690, 0.440), (0, 1, 0))
    r.barrel("ArmR", tube, -0.560, 0.330, 0.105, bore=0.80, rings=(-0.480, -0.160, 0.100), tris=260)
    r.shot("ArmR", tube, 0.200, 0.660, 0.104, tris=230)
    r.scrap("ArmR", lambda p: tube(p) - T(0.030, -0.050, 0), (0.100, 0.090, 0.110), 0.034, colour=RUSTY * 1.4, tris=110)


@sculpture
def orc_dreadnought(m):
    """The Wreckmaw: a mountain of belly under a crown of spikes, a great double axe in its fist."""
    m.thrift = 0.8
    m.scale = 1.26, 1.14, 1.31
    m.reach = 1.35
    k = Brawler(m)
    k.joints()
    k.torso(1.28)
    k.head((0.320, 0.955, 0), 0.96)
    # One great arch from shoulder to shoulder, with a crown of spikes
    place = at(-0.010, 0.960, 0)
    edge = lambda q: torch.stack([q[:, 0] - 0.200 + 0.10 * q[:, 2].abs(), -q[:, 1] + 0.030 - 0.020 * torch.sin(q[:, 2] * 28).abs(), q[:, 2].abs() - 0.390], 1).amax(1)
    k.shell(place, (0.300, 0.265, 0.450), edge, tris=330, thick=0.020)
    for z, high, r in ((0.0, 1.520, 0.050), (0.130, 1.490, 0.048), (-0.130, 1.490, 0.048), (0.265, 1.430, 0.046), (-0.265, 1.430, 0.046)):
        y = 0.960 + 0.265 * (1 - (0.03 / 0.300) ** 2 - (z / 0.450) ** 2) ** 0.5
        k.horn("Body", (0.020, y - 0.012, z), (-0.020, high, 1.35 * z), r, 54)
    k.shoulder(1, size=0.98, spikes=2)
    k.shoulder(-1, True, 0.98, 2)
    k.belt()
    k.rags()
    k.arm("ArmL", -1, (0.000, 0.660, -0.530), (0.230, 0.500, -0.430), 1.05)
    k.arm("ArmR", 1, (0.020, 0.660, 0.540), (0.330, 0.560, 0.450), 1.10)
    plate = at(0.170, 0.650, 0.655, rx=-10, rz=-20)
    k.scrap("ArmR", plate, (0.150, 0.120, 0.024), 0.036, (0.1, 0), WARRED, 0.018, 70)
    k.horn("ArmR", (0.160, 0.660, 0.670), (0.130, 0.740, 0.820), 0.040, 40)
    # A great axe with a bit on either side, the bigger one towards the enemy
    frame = k.haft((-0.080, 0.387, 0.450), (0.980, 0.834, 0.450), 0.038)
    head = lambda p: frame(p) - T(0, 0.400, 0)
    bit = lambda q: torch.where(q[:, 0] > 0, q[:, 0], -1.45 * q[:, 0])
    edge = lambda q: 0.330 - length(torch.stack([bit(q) + 0.045, q[:, 1]], 1)) + 0.010 * torch.sin(q[:, 1] * 95).abs()
    horns = lambda q: 0.170 - length(torch.stack([bit(q) - 0.060, q[:, 1].abs() - 0.285], 1))  # scooped out above and below
    k.blade(lambda q: smax(-edge(q) * 0.8, horns(q), 0.004) * 0.85, head, 0.032, edge, 420)
    for y in (0.150, -0.150):
        k.scrap("ArmR", lambda p, y=y: head(p) - T(0, y, 0), (0.058, 0.030, 0.056), 0.014, colour=RUSTY * 1.3, rim=0, tris=44)
    k.scrap("ArmR", head, (0.066, 0.085, 0.060), 0.018, colour=RUSTY * 1.3, tris=80)
    k.horn("ArmR", (0.970, 0.830, 0.450), (1.120, 0.893, 0.450), 0.044, 50)
    k.legs()


class Walker(Brawler):
    """A scrap machine with an orc in its collar: hunched under slabs of filthy painted iron, its legs bent wide apart."""

    def joints(self):
        self.m.node("ArmL", (0, 0.92, -0.38))
        self.m.node("ArmR", (0, 0.92, 0.38))
        self.m.node("LegL", (0, 0.52, -0.17))
        self.m.node("LegR", (0, 0.52, 0.17))

    def scrap(self, node, place, half, cut=0.02, taper=(0, 0), colour=RUSTY, rim=0.014, tris=60, team=False, density=1.0, sign=0, lamp=None):
        """A slab of old iron: paint chipped to rust, bare rims, bolts in the corners, soot in the seams."""
        def sizes(q):
            return torch.stack([q[:, 0].abs() + taper[0] * q[:, 1] - half[0], q[:, 1].abs() - half[1], q[:, 2].abs() + taper[1] * q[:, 1] - half[2]], 1)
        bare = lambda q: step(-rim - 0.004, -rim, sizes(q).topk(2, 1).values[:, 1] + 0.008 * (noise(q, 40, 2) - 0.5))
        bolts = lambda q: step(0.013, 0.009, sizes(q).topk(3, 1).values[:, 1:].add(rim + 0.020).square().sum(1).sqrt()) if min(sorted(half)[1:]) > 0.07 else torch.zeros(len(q))

        def paint(c):
            q = place(c.p)
            self.iron(c, TEAM if team else colour, torch.maximum(bare(q), bolts(q)))
            c.albedo = c.albedo * (0.55 + 0.75 * noise(q * T(1, 0.35, 1), 13, 3))[:, None]
            over(c, step(0.68, 0.76, noise(c.p, 24, 3)) * 0.8, weathered, hexa("8a4418"), 0.9)
            if sign:
                over(c, skullmark((q[:, 2] if half[0] < half[2] else q[:, 0]) / sign, q[:, 1] / sign), weathered, hexa("d8d0bc"), 0.9, "8a8078")
            if lamp:
                over(c, lamp(q), hot, EMBER)
        self.m.part(node, "Team" if team else "Main", lambda p: block(place(p), half, cut, taper, 0, 0.007), paint, tris, lambda p: 0.007 * bare(place(p)) + 0.009 * bolts(place(p)) + 0.006 * noise(p, 18, 3), 100, density)

    def piston(self, node, paths, tris=100):
        self.m.part(node, "Main", tubes(paths), lambda c: weathered(c, IRON * 0.45, 1.4, "7a4a28"), tris, lambda p: 0.006 * step(0.3, 0.7, torch.sin(p[:, 1] * 110)))

    def hull(self, chest=WARRED):
        """A furnace of a chest leaning forwards, the driver's head in its collar, chimneys behind."""
        lean = lambda x, y, z=0.0: at(x, y, z, rz=-12)
        self.scrap("Body", at(0, 0.540, 0), (0.120, 0.075, 0.160), 0.030, tris=60)
        self.piston("Body", [[(0, 0.560, 0, 0.130), (0.020, 0.680, 0, 0.120)]], 50)
        self.scrap("Body", at(0.140, 0.505, 0, rz=8), (0.026, 0.090, 0.085), 0.026, (0, -0.1), AMBERED * 0.8, tris=50)
        self.scrap("Body", lean(-0.010, 0.800), (0.205, 0.165, 0.250), 0.070, (0, -0.10), RUSTY * 1.1, 0.018, 130)
        self.scrap("Body", lean(0.215, 0.800), (0.030, 0.130, 0.130), 0.032, (0, -0.10), chest, 0.016, 100, sign=0.090)
        glow = lambda q: step(0.024, 0.020, q[:, 1].abs()) * step(0.024, 0.020, q[:, 2].abs()) * (q[:, 0] > 0.02)
        for s in (1, -1):
            for y in (0.860, 0.745):
                self.scrap("Body", lean(0.215 + 0.15 * (0.8 - y), y, s * 0.195), (0.040, 0.050, 0.048), 0.016, colour=RUSTY * 1.5, rim=0.010, tris=44, lamp=glow)
        self.scrap("Body", at(0.200, 0.920, 0, rz=-16), (0.075, 0.030, 0.165), 0.018, colour=RUSTY * 1.6, tris=60)
        self.head((0.225, 1.035, 0), 1.05)
        self.shell(at(-0.020, 0.930, 0), (0.300, 0.275, 0.290), lambda q: torch.stack([q[:, 0] - 0.190 + 0.35 * q[:, 2].abs(), -q[:, 1] + 0.010, q[:, 2].abs() - 0.245], 1).amax(1), WARRED, tris=220, thick=0.022)
        for s in (1, -1):
            chimney = along((-0.340, 1.250, s * 0.110), (-0.230, 0.780, s * 0.105), (1, 0, 0))
            self.barrel("Body", chimney, -0.220, 0.240, 0.050, rings=(-0.080, 0.100), light=EMBER, tris=90, colour=RUSTY)

    def shoulders(self, team, size=1.0):
        """Slabs in three layers, sloping down and out, with horns on top."""
        for s in (1, -1):
            ours = s == team
            place = at(0.000, 0.985, s * 0.455, rx=s * 24)
            self.scrap("Body", lambda p, q=place: q(p) + T(0, 0.120, 0), (0.225 * size, 0.070, 0.150), 0.045, (0.2, 0.2), RUSTY * 1.3, 0.016, 80)
            self.scrap("Body", place, (0.250 * size, 0.110, 0.170), 0.075, (0.45, 0.40), WARRED, 0.022, 130, ours)
            face = at(0.000, 0.925, s * 0.625, rx=-s * 8)
            self.scrap("Body", face, (0.170 * size, 0.115, 0.026), 0.040, (0.15, 0), WARRED * 0.9, 0.018, 90, ours, sign=0 if ours else 0.085)
            for root, tip, r in (((0.060, 1.085, 0.440), (0.050, 1.330, 0.520), 0.050), ((-0.110, 1.070, 0.440), (-0.190, 1.240, 0.530), 0.040), ((0.080, 0.980, 0.600), (0.130, 1.060, 0.760), 0.036)):
                self.horn("Body", (root[0], root[1], s * root[2]), (tip[0], tip[1], s * tip[2]), r, 46)

    def limb(self, node, s, elbow, hand, colour=RUSTY):
        """Green muscle at the top, a drum for an elbow and a riveted sleeve below."""
        self.flesh(node, tubes([[(0, 0.900, s * 0.400, 0.110), (*elbow, 0.090)]]), 100)
        self.piston(node, [[(-0.080, 0.900, s * 0.420, 0.024), (elbow[0] - 0.085, elbow[1], elbow[2], 0.024)]], 40)
        self.m.part(node, "Main", ellipsoid_of(elbow, (0.105, 0.105, 0.100)), lambda c: self.iron(c, RUSTY * 1.4, step(0.3, 0.7, torch.sin(c.p[:, 2] * 90)) * 0.6), 70)
        sleeve = along(hand, elbow, (0, 1, 0) if hand[0] - elbow[0] > 0.12 else (1, 0, 0))
        long = float(length(T(*hand) - T(*elbow)))
        self.scrap(node, lambda p: sleeve(p) - T(0, -0.010, 0), (0.108, 0.42 * long, 0.104), 0.034, (0.08, 0.08), colour, 0.018, 90)
        self.scrap(node, lambda p: sleeve(p) - T(0, 0.30 * long, 0), (0.122, 0.024, 0.118), 0.028, colour=RUSTY * 1.8, rim=0, tris=50)
        return sleeve

    def fist(self, node, hand, s):
        """Three iron claws and a thumb, hanging half open."""
        x, y, z = hand
        self.scrap(node, at(x + 0.010, y - 0.020, z), (0.075, 0.056, 0.092), 0.022, colour=RUSTY * 1.6, tris=60)
        claws = [spline([(x + 0.040, y - 0.050, z + d, 0.036), (x + 0.095, y - 0.120, z + 1.2 * d, 0.032), (x + 0.070, y - 0.225, z + d, 0.005)]) for d in (-0.062, 0.0, 0.062)] + [
            spline([(x - 0.040, y - 0.050, z - s * 0.030, 0.032), (x - 0.070, y - 0.110, z - s * 0.030, 0.026), (x - 0.020, y - 0.190, z - s * 0.030, 0.005)])]
        self.m.part(node, "Main", tubes(claws, 0.004), lambda c: self.iron(c, RUSTY * 1.8, step(0.10, 0.20, y - c.p[:, 1])), 200)

    def legs(self, knee=WARRED):
        """Thighs flung wide, a great box over each knee, a stepped shin and a broad toed foot."""
        for name, s in (("LegL", -1), ("LegR", 1)):
            x, z = 0.050 * s, s * 0.390
            self.piston(name, [[(0, 0.520, s * 0.150, 0.090), (0.120 + x, 0.370, z - s * 0.040, 0.085)], [(0.120 + x, 0.370, z - s * 0.020, 0.075), (-0.010 + x, 0.080, z, 0.066)]], 140)
            self.piston(name, [[(-0.090, 0.480, s * 0.260, 0.026), (-0.110 + x, 0.140, z, 0.026)]], 40)
            self.scrap(name, at(0.140 + x, 0.365, z, rx=-s * 10, rz=14), (0.120, 0.135, 0.125), 0.045, (-0.18, -0.12), RUSTY * 1.35, 0.020, 110)
            self.scrap(name, at(0.255 + x, 0.385, z, rx=-s * 10, rz=14), (0.022, 0.100, 0.092), 0.026, (-0.10, -0.12), knee, 0.014, 70, sign=0.064)
            self.scrap(name, at(0.050 + x, 0.180, z, rz=-14), (0.095, 0.095, 0.105), 0.032, (0.14, 0.08), AMBERED * 0.8, 0.016, 80)
            self.scrap(name, at(0.030 + x, 0.045, z), (0.180, 0.046, 0.135), 0.034, (0.5, 0.3), RUSTY * 1.1, 0.012, 80)
            for d in (-0.085, 0.0, 0.085):
                self.horn(name, (0.170 + x, 0.045, z + d), (0.330 + x - 0.4 * abs(d), 0.012, z + 1.2 * d), 0.042, 40)


@sculpture
def orc_stomper(m):
    """The War Killa: a furnace on bent legs, one arm a saw as wide as a cart. src/ui/blaze.gd lights its two exhausts."""
    m.thrift = 1.0
    m.scale = 2.80, 2.80, 2.50
    m.reach = 2.3
    k = Walker(m)
    k.joints()
    k.hull()
    k.shoulders(-1)
    k.limb("ArmL", -1, (0.010, 0.690, -0.560), (0.110, 0.430, -0.560), AMBERED * 0.8)
    k.fist("ArmL", (0.115, 0.400, -0.560), -1)
    k.limb("ArmR", 1, (0.040, 0.700, 0.560), (0.290, 0.560, 0.520))
    place = at(0.540, 0.450, 0.520)
    teeth, wide = 20, 0.300

    def outline(q):
        turn = torch.atan2(q[:, 1], q[:, 0]) * teeth / (2 * pi)
        return length(q[:, :2]) - wide * (0.76 + 0.24 * (turn % 1))

    def disc(c):
        q = place(c.p)
        far = length(q[:, :2])
        k.iron(c, RUSTY * 1.5, bump(far - 0.200, 0.008))
        over(c, step(0.215, 0.230, far), metal, hexa("c9b8a4"), 0.8, 0.9)
        over(c, step(0.125, 0.120, far), weathered, hexa("a8501c"), 1.3)
        over(c, step(0.055, 0.050, far), weathered, BARE, 1.0)
    m.part("ArmR", "Main", lambda p: smax(outline(place(p)), place(p)[:, 2].abs() - 0.024 + 0.06 * (length(place(p)[:, :2]) - 0.12).clamp(min=0), 0.003) * 0.8, disc, 420,
           lambda p: 0.012 * step(0.125, 0.120, length(place(p)[:, :2])) + 0.008 * bump(length(place(p)[:, :2]) - 0.200, 0.008) + 0.003 * noise(p, 30, 2), 160)
    for side in (1, -1):  # a fork holds the axle
        k.scrap("ArmR", lambda p, side=side: turned(p, (0.420, 0.505, 0.520 + side * 0.062), rz=-25), (0.165, 0.040, 0.018), 0.014, colour=RUSTY * 1.6, rim=0, tris=44)
    m.part("ArmR", "Main", lambda p: cylinder(p, (0.540, 0.450, 0.520), (0, 0, 1), 0.040, 0.095, 0.008), lambda c: weathered(c, BARE, 1.0), 44)
    k.legs()


@sculpture
def orc_dreadmaw(m):
    """The Scrapwalker: a hunched gun platform under arched red plates, its right arm a pair of long cannons."""
    m.thrift = 1.0
    m.scale = 2.75, 2.72, 2.48
    m.reach = 2.3
    k = Walker(m)
    k.joints()
    k.hull(hexa("b0561c"))
    k.shoulders(-1, 1.08)
    k.limb("ArmL", -1, (0.010, 0.690, -0.560), (0.110, 0.430, -0.560), WARRED * 0.8)
    k.fist("ArmL", (0.115, 0.400, -0.560), -1)
    # The gun arm hangs straight from the shoulder, so that raising it points the cannons
    k.limb("ArmR", 1, (0.170, 0.770, 0.520), (0.360, 0.630, 0.525))
    gun = along((0.920, 0.215, 0.525), (0.360, 0.630, 0.525), (0, 1, 0))  # x up, y towards the muzzles
    k.scrap("ArmR", lambda p: gun(p) - T(0, -0.180, 0), (0.115, 0.150, 0.110), 0.036, colour=RUSTY * 1.4, tris=100)
    k.scrap("ArmR", lambda p: gun(p) - T(0.112, -0.170, 0), (0.022, 0.110, 0.080), 0.016, tris=50, team=True)
    k.barrel("ArmR", gun, -0.060, 0.400, 0.062, -0.030, 0.0, rings=(0.060, 0.230), light=EMBER, tris=170, colour=RUSTY * 1.5)
    k.barrel("ArmR", gun, -0.060, 0.350, 0.042, 0.076, 0.0, rings=(0.040, 0.190), light=EMBER, tris=130, colour=RUSTY * 1.5)
    k.scrap("ArmR", lambda p: gun(p) - T(0.020, 0.030, 0), (0.105, 0.036, 0.084), 0.022, colour=AMBERED, rim=0.010, tris=60)
    m.part("ArmR", "Main", lambda p: cylinder(gun(p), (-0.135, -0.150, 0), (0, 0, 1), 0.095, 0.074, 0.010), lambda c: weathered(c, WARRED, 1.4), 70)
    k.legs(RUSTY * 1.7)
