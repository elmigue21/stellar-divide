"""Elven buildings are grown: roots, mushrooms and blossoms on rings of mossy, rune-lit paving.

Laid out small, with a footprint about 0.94 wide; m.scale makes them full size."""
from math import cos, pi, sin

import torch

from .elf_elderheart import MOSS, STONE
from .elf_thornling import CLOTH, GLOW, GOLD, IVY, SILVER, WOOD, filigree, gilded, painted
from .elf_units import CREAM, POISON, ROSE, Grove, at, ring
from .sculpt import T, bump, cylinder, ellipsoid, hexa, length, mix, noise, over, sculpture, shine, smax, smin, spline, step, tubes, turned

NECTAR = hexa("ffcf4a")
AMBER = hexa("a5713f")


class Garden(Grove):
    def __init__(self, m, scale, half):
        super().__init__(m)
        m.scale = scale, scale, scale
        m.reach = 1.2
        self.half = half

    def dais(self, hole=0.0, high=0.035, rune=0.80):
        """A round of worn paving with a lit line of runes, broken and mossy at the edge."""
        rim, wide = self.half, 0.098

        def paving(p):
            r, around = length(p[:, [0, 2]]), torch.atan2(p[:, 2], p[:, 0])
            row = torch.floor(r / wide)
            count = torch.round((row + 0.5) * 4.4)
            slide = around * count / 6.2832 + 0.37 * row
            joint = torch.minimum((0.5 - (slide % 1 - 0.5).abs()) * 6.2832 * r / count, (0.5 - ((r / wide) % 1 - 0.5).abs()) * wide)
            return joint, torch.sin(row * 7.3 + torch.floor(slide) * 3.1)

        def paint(c):
            joint, tone = paving(c.p)
            painted(c, STONE, hexa("6d6a86"), hexa("f7eed0"), 0.9)
            c.albedo = c.albedo * ((0.80 + 0.35 * noise(c.p, 60, 3)) * (0.86 + 0.14 * tone))[:, None]
            c.albedo = mix(c.albedo, MOSS * (0.45 + 0.6 * noise(c.p, 110, 2))[:, None], step(0.011, 0.003, joint - 0.012 * noise(c.p, 24, 2)))
            r, a = length(c.p[:, [0, 2]]), torch.atan2(c.p[:, 2], c.p[:, 0])
            line = bump(r - rim * rune - 0.010 * torch.sin(a * 24), 0.0045) * (c.n[:, 1] > 0.5)
            over(c, step(0.4, 0.7, line), shine, GLOW)
            grow = step(0.56, 0.72, noise(c.p, 10, 3) + 0.25 * r / rim - 0.12) * 0.9
            c.albedo = mix(c.albedo, mix(MOSS * 0.62, hexa("c9de62"), noise(c.p, 70, 2)), grow)

        def shape(p):
            d = smax(cylinder(p, (0, -0.02, 0), (0, 1, 0), rim, high + 0.02, 0.010) + 0.018 * noise(p, 12, 2) - 0.004, length(p[:, [0, 2]]) - rim + 0.002, 0.003)
            return smax(d, hole - length(p[:, [0, 2]]), 0.008) if hole else d
        self.m.part("Body", "Main", shape, paint, 420, lambda p: 0.005 * step(0.002, 0.008, paving(p)[0]) + 0.003 * noise(p, 45, 2), 150)

    def menhir(self, x, z, tall, wide, yaw=0.0, tris=150):
        place = at(x, 0, z, 0, yaw, 5)

        def carving(p):
            q = place(p)
            u, v = q[:, 2], q[:, 1] - tall * 0.66
            r, a = torch.sqrt(u * u + v * v), torch.atan2(v, u)
            braid = bump(q[:, 2].abs() - wide * 0.74 - 0.006 * torch.sin(q[:, 1] * 80), 0.0045) * step(tall * 0.94, tall * 0.88, q[:, 1])
            return torch.maximum(step(0.45, 0.8, torch.cos(a * 2 - r / wide * 13)) * step(wide * 0.60, wide * 0.55, r), braid) * (q[:, 0].abs() > 0.018)

        def paint(c):
            painted(c, STONE, hexa("6d6a86"), hexa("f7eed0"), 0.9)
            c.albedo = c.albedo * (0.80 + 0.35 * noise(c.p, 50, 3))[:, None]
            over(c, carving(c.p), shine, GLOW * 0.9)
            grow = step(0.50, 0.70, c.n[:, 1] + 0.9 * (noise(c.p, 14, 3) - 0.5))
            c.albedo = mix(c.albedo, mix(MOSS * 0.62, hexa("c9de62"), noise(c.p, 70, 2)), grow)

        def shape(p):
            q = place(p)
            lean = wide - 0.18 * q[:, 1].clamp(min=0) * wide / tall
            return smax(smax(q[:, 0].abs() - 0.034, q[:, 2].abs() - lean, 0.014), smax(q[:, 1] - tall + 0.8 * q[:, 2].abs() * (q[:, 2] > 0), -q[:, 1] - 0.05, 0.01), 0.014) + 0.008 * noise(p, 16, 2)
        self.m.part("Body", "Main", shape, paint, tris, lambda p: 0.004 * noise(p, 45, 3) - 0.005 * carving(p))

    def door(self, x, y, z, wide, high, yaw=0.0, colour=NECTAR):
        """A pointed doorway, lit from within, in a frame of gilded roots."""
        place = at(x, y, z, ry=yaw)

        def arch(q):
            t = (q[:, 1] / high).clamp(min=0)
            return torch.maximum(length(torch.stack([t, q[:, 2].abs() / wide + 0.35 * t], 1)) - 1, -q[:, 1] / high - 0.02) * wide

        def lit(c):
            q = place(c.p)
            shine(c, colour)
            c.glow = c.glow * (0.35 + 0.65 * step(high, 0.0, q[:, 1]))[:, None]
            bars = bump(q[:, 2], 0.004) + bump((q[:, 1] % (high * 0.34)) - high * 0.17, 0.003)
            over(c, bars.clamp(0, 1), painted, WOOD * 0.6)
        self.m.part("Body", "Main", lambda p: smax(arch(place(p)), place(p)[:, 0].abs() - 0.014, 0.003), lit, 60)
        f = tubes([spline([(0.012, -0.01, s * wide * 1.12, 0.017), (0.018, high * 0.45, s * wide * 1.02, 0.014), (0.022, high * 0.85, s * wide * 0.55, 0.012), (0.026, high * 1.10, 0, 0.011), (0.028, high * 1.22, -s * wide * 0.22, 0.003)]) for s in (1, -1)], 0.008)
        self.m.part("Body", "Main", lambda p: f(place(p)), gilded, 130)

    def grown(self, paths, tris, sap=0.4, colour=AMBER, k=0.02, grid=160, moss=0.7):
        return self.woody("Body", paths, tris, k, colour, sap, 1.0, grid, moss, lambda p: -p[:, 1])


def polar(r, a, y, w):
    return r * cos(a), y, r * sin(a), w


@sculpture
def elf_nectar_well(m):
    """Roots drink from the open ground; the nectar collects in a hanging flower and a brimming ring."""
    e = Garden(m, 3.0, 0.4667)
    e.dais(hole=0.25, rune=0.93)
    # Brim of twined roots with a channel of nectar
    rounds = ring(28, 0, 2 * pi) + [2 * pi]
    e.grown([[polar(0.300 + 0.022 * cos(a * 7 + o), a, 0.055 + 0.022 * sin(a * 7 + o), 0.026) for a in rounds] for o in (0, 2.1, 4.2)], 900, 0.0, k=0.012)

    def nectar(c):
        shine(c, NECTAR)
        c.glow = c.glow * (0.55 + 0.45 * noise(c.p, 30, 2))[:, None]
    m.part("Body", "Main", lambda p: torch.sqrt((length(p[:, [0, 2]]) - 0.355) ** 2 + (p[:, 1] - 0.045) ** 2) - 0.026, nectar, 220, lambda p: 0.004 * noise(p, 40, 2))
    # Three limbs meet over the pit and carry the flower
    limbs = []
    for a in ring(3, pi / 3, 2 * pi):
        for o in (-0.10, 0.10):
            limbs.append(spline([polar(0.42, a + o * 1.8, 0.0, 0.034), polar(0.40, a + o, 0.20, 0.030), polar(0.31, a - o, 0.48, 0.026), polar(0.13, a + o * 2, 0.68, 0.024), polar(0.03, a + pi, 0.72, 0.018)]))
        limbs.append(spline([polar(0.36, a, 0.36, 0.018), polar(0.45, a + 0.25, 0.50, 0.012), polar(0.43, a + 0.5, 0.60, 0.003)]))
    e.grown(limbs, 1100)
    e.mantle("Loose_Petal_1", (0, 0.715, 0), 9, 0.42, 0.125, 104, 20, out=0.03, tris=90, curl=0.9, cup=1.6)
    e.mantle("Body", (0, 0.735, 0), 6, 0.25, 0.085, 64, 0, out=0.015, curl=1.4, cup=2.0)
    e.gem("Body", (0, 0.79, 0), (0.050, 0.072, 0.050), NECTAR, 90)
    bell = lambda p: smax(length(p[:, [0, 2]]) - 0.035 - 1.45 * (0.66 - p[:, 1]).clamp(min=0) ** 1.6, (p[:, 1] - 0.56).abs() - 0.11 + 0.016 * torch.sin(torch.atan2(p[:, 2], p[:, 0]) * 6), 0.006)
    m.part("Body", "Main", bell, lambda c: (painted(c, ROSE), over(c, step(0.475, 0.462, c.p[:, 1]), shine, NECTAR)), 200)
    m.part("Body", "Main", tubes([[(0, 0.47, 0, 0.014), (0, 0.30, 0, 0.007), (0, 0.02, 0, 0.010)]]), nectar, 60)
    # Jars of nectar by the brim
    for a in (0.55, 1.15, -0.85):
        x, z = 0.415 * cos(a), 0.415 * sin(a)
        m.part("Body", "Main", lambda p, x=x, z=z: smin(ellipsoid(p, (x, 0.090, z), (0.042, 0.055, 0.042)), cylinder(p, (x, 0.145, z), (0, 1, 0), 0.022, 0.018, 0.005), 0.012),
               lambda c: (painted(c, SILVER), over(c, step(0.095, 0.085, c.p[:, 1]) * 0.9, shine, NECTAR), over(c, step(0.140, 0.144, c.p[:, 1]), gilded)), 80)


@sculpture
def elf_thorn_sanctuary(m):
    """A leaf pavilion inside a crown of giant thorns: where the blades are taught."""
    e = Garden(m, 2.92, 0.4767)
    e.dais()
    claws = []
    for a in ring(9, 0.35, 2 * pi):
        claws.append(spline([polar(0.405, a, 0.0, 0.050), polar(0.435, a + 0.05, 0.16, 0.042), polar(0.41, a + 0.14, 0.36, 0.030), polar(0.30, a + 0.25, 0.56, 0.003)]))
        claws.append(spline([polar(0.42, a + 0.02, 0.10, 0.022), polar(0.452, a + 0.14, 0.17, 0.012), polar(0.445, a + 0.22, 0.25, 0.002)]))
    e.grown(claws, 1300, 0.5, hexa("8f7a4a"))
    planks = lambda p: noise(p * T(1, 0.15, 1), 70, 2)

    def wall(c):
        painted(c, WOOD, hexa("6b4030"))
        c.albedo = c.albedo * (0.6 + 0.5 * planks(c.p))[:, None]
    m.part("Body", "Main", lambda p: cylinder(p, (-0.03, 0.14, 0), (0, 1, 0), 0.215, 0.13, 0.03) + 0.010 * torch.sin(torch.atan2(p[:, 2], p[:, 0] + 0.03) * 16), wall, 220, lambda p: 0.005 * planks(p))
    for n, (count, long, lean, y, out) in enumerate(((10, 0.34, 116, 0.330, 0.02), (8, 0.29, 98, 0.420, 0.01), (6, 0.24, 62, 0.470, 0.0))):
        e.mantle("Body", (-0.03, y, 0), count, long, 0.115 - 0.012 * n, lean, 18 * n, out=out, tris=80, curl=1.0, cup=1.8)
    e.gem("Body", (-0.03, 0.60, 0), (0.038, 0.070, 0.038))
    e.door(0.190, 0.035, 0, 0.070, 0.175)
    # Two great blades guard the way in
    for s in (1, -1):
        e.blade("Body", at(0.335, 0.05, s * 0.165, rx=s * 8), 0.42, 0.048, -s * 0.5, 0.014, 130)
        m.part("Body", "Main", lambda p, s=s: ellipsoid(p, (0.335, 0.055, s * 0.165), (0.045, 0.035, 0.045)), gilded, 60)


@sculpture
def elf_spore_enclave(m):
    """A village of mushrooms, doors and windows alight."""
    e = Garden(m, 3.0, 0.4667)
    e.dais()
    for x, z, r, tall, cap, high, tilt in ((-0.06, -0.02, 0.125, 0.44, 0.330, 0.250, 3), (0.20, 0.285, 0.070, 0.22, 0.165, 0.120, -5), (-0.255, 0.285, 0.060, 0.30, 0.150, 0.115, 4), (0.225, -0.285, 0.080, 0.27, 0.170, 0.130, -4), (-0.29, -0.28, 0.055, 0.17, 0.135, 0.095, 5)):
        stem = tubes([spline([(x, 0.0, z, r * 1.25), (x, tall * 0.35, z, r), (x - 0.01, tall * 0.8, z, r * 0.85), (x, tall + 0.05, z, r * 0.8)])], 0.03)

        def flesh(c, x=x, z=z, r=r, tall=tall):
            painted(c, CREAM, hexa("b08a8a"))
            c.albedo = c.albedo * (0.72 + 0.32 * noise(c.p * T(1, 0.12, 1), 60, 2))[:, None]
            a = torch.atan2(c.p[:, 2] - z, c.p[:, 0] - x)
            n = max(3, round(r * 48))
            window = length(torch.stack([(a * n / 6.2832 + 0.5) % 1 - 0.5, (c.p[:, 1] - tall * 0.70) / (r * 1.4)], 1))
            over(c, step(0.24, 0.21, window), painted, WOOD * 0.6)
            over(c, step(0.17, 0.14, window), shine, NECTAR)
        m.part("Body", "Main", stem, flesh, 240 if r > 0.1 else 130, lambda p: 0.004 * noise(p * T(1, 0.12, 1), 60, 2))
        e.cap("Body", (x, tall + 0.02, z), cap, high, tilt, 620 if r > 0.1 else 230)
    e.door(0.080, 0.035, -0.02, 0.058, 0.150)
    e.door(0.300, 0.035, -0.285, 0.038, 0.100)
    for k, a in enumerate(ring(9, 0.9, 2 * pi)):
        e.gem("Body", polar(0.405, a, 0.055 + 0.012 * (k % 3), 0)[:3], (0.020, 0.028, 0.020), POISON, 36)


@sculpture
def elf_genesis_bloom(m):
    """One enormous flower open to the sky, its seed of light the source of new life."""
    e = Garden(m, 3.0, 0.4667)
    e.dais(rune=0.93)
    e.grown([spline([polar(0.41, a, 0.02, 0.012), polar(0.27, a + 0.3, 0.055, 0.034), polar(0.12, a + 0.8, 0.12, 0.044), polar(0.06, a + 1.8, 0.28, 0.034)]) for a in ring(9, 0.2, 2 * pi)], 1000, 0.5, hexa("7fa04a"))
    for n, (count, long, wide, lean, y, out) in enumerate(((9, 0.43, 0.140, 84, 0.200, 0.03), (8, 0.41, 0.130, 60, 0.230, 0.03), (6, 0.36, 0.115, 34, 0.245, 0.04))):
        e.mantle("Loose_Petal_%d" % (n + 1), (0, y, 0), count, long, wide, lean, 20 * n, out=out, tris=130, curl=0.8, cup=1.6, thick=0.012)
    e.mantle("Body", (0, 0.13, 0), 7, 0.30, 0.085, 74, 12, out=0.10, colour=IVY, tris=60)
    e.gem("Body", (0, 0.42, 0), (0.105, 0.150, 0.105), tris=200)
    m.part("Body", "Main", tubes([spline([polar(0.04, a, 0.25, 0.018), polar(0.125, a + 0.1, 0.36, 0.014), polar(0.105, a + 0.6, 0.52, 0.012), polar(0.03, a + 1.1, 0.63, 0.003)]) for a in ring(4, 0, 2 * pi)], 0.01), gilded, 280)
    stamens = [spline([polar(0.08, a, 0.27, 0.007), polar(0.17, a, 0.42, 0.006), polar(0.21, a, 0.52, 0.004)]) for a in ring(8, 0.4, 2 * pi)]
    m.part("Body", "Main", tubes(stamens), lambda c: painted(c, hexa("ffe9a0")), 220)
    for path in stamens:
        e.gem("Body", path[-1][:3], (0.017, 0.022, 0.017), NECTAR, 30)


@sculpture
def elf_briar_cathedral(m):
    """Living buttresses, a leaf-shaped window of light and a tall spire of petals."""
    e = Garden(m, 3.0, 0.4667)
    e.dais()

    def walls(c):
        painted(c, hexa("d9cba6"), hexa("7a6a7a"))
        c.albedo = c.albedo * (0.70 + 0.35 * noise(c.p * T(1, 0.2, 1), 60, 3) - 0.18 * filigree(c.p, 26))[:, None]
        side = length(torch.stack([(c.p[:, 0] + 0.115) % 0.11 - 0.055, (c.p[:, 1] - 0.22) * 0.32], 1)) - 0.024
        over(c, step(0.006, 0.003, side) * (c.n[:, 2].abs() > 0.5), painted, GOLD)
        over(c, step(0.0, -0.003, side) * (c.n[:, 2].abs() > 0.5), shine, NECTAR)
    m.part("Body", "Main", lambda p: smax(smax(p[:, 2].abs() - 0.165 * (1 - (p[:, 1] / 0.66).clamp(0, 1) ** 2.2), (p[:, 0] + 0.06).abs() - 0.235, 0.02), smax(-p[:, 1], p[:, 1] - 0.66, 0.01), 0.01) * 0.8, walls, 360, lambda p: 0.004 * noise(p, 60, 2))
    ribs = []
    for x in (-0.27, -0.13, 0.01, 0.15):
        for s in (1, -1):
            ribs.append(spline([(x, 0.0, s * 0.385, 0.036), (x + 0.01, 0.20, s * 0.335, 0.030), (x - 0.01, 0.40, s * 0.200, 0.026), (x, 0.62, s * 0.045, 0.022), (x + 0.02, 0.76, -s * 0.035, 0.004)]))
            ribs.append(spline([(x, 0.0, s * 0.200, 0.026), (x, 0.18, s * 0.255, 0.018), (x, 0.32, s * 0.265, 0.014)]))
            ribs.append([(x + 0.01, 0.22, s * 0.325, 0.016), (x + 0.02, 0.33, s * 0.385, 0.002)])
    e.grown(ribs, 1700, 0.45)
    # Roof of overlapping leaves
    for row, (y, z, lean) in enumerate(((0.560, 0.075, 152), (0.665, 0.02, 146))):
        for s in (1, -1):
            for x in (-0.26, -0.12, 0.02, 0.16):
                e.petal("Body", "Team", CLOTH, lambda p, x=x - 0.05 * row, s=s, y=y, z=z, lean=lean: turned(turned(turned(p, (x, y, s * z), ry=-s * 90), (0, 0, 0), rz=-lean), (0, 0, 0), ry=180), 0.30, 0.095, 70, 0.5, 1.6, 0.010)
    # Window of coloured light over the door
    pane = lambda q: length(torch.stack([(q[:, 1] - 0.37) * 0.60, q[:, 2]], 1)) - 0.066 + 0.15 * (q[:, 1] - 0.37).clamp(min=0)

    def glass(c):
        q = c.p
        a, r = torch.atan2(q[:, 2], q[:, 1] - 0.36) * 9 / 6.2832, length(torch.stack([q[:, 1] - 0.36, q[:, 2]], 1))
        cell = torch.floor(a + 0.5) + 3 * torch.floor(r / 0.04)
        shine(c, T(1, 1, 1))
        c.glow = torch.stack([0.55 + 0.45 * torch.sin(cell * 2.1), 0.75 + 0.25 * torch.sin(cell * 1.3 + 2), 0.55 + 0.45 * torch.sin(cell * 1.7 + 4)], 1) * 0.95
        lead = torch.maximum(bump(a % 1 - 0.5, 0.05), bump(r % 0.04 - 0.02, 0.0022))
        over(c, step(0.4, 0.7, lead), painted, GOLD * 0.7)
        over(c, step(-0.010, -0.007, pane(q)), gilded)
    m.part("Body", "Main", lambda p: smax(pane(p), (p[:, 0] - 0.178).abs() - 0.018, 0.004), glass, 150, density=1.5)
    e.door(0.190, 0.030, 0, 0.066, 0.165)
    # Spire
    e.grown([spline([polar(0.05, a, 0.55, 0.030), polar(0.045, a + 1.2, 0.75, 0.026), polar(0.030, a + 2.4, 0.95, 0.016), polar(0.008, a + 3.2, 1.10, 0.003)]) for a in ring(4, 0.2, 2 * pi)], 380, 0.5)
    for y, long, lean in ((0.72, 0.17, 118), (0.84, 0.13, 112)):
        e.mantle("Body", (0, y, 0), 5, long, 0.050, lean, y * 90, out=0.02, tris=50)
    e.gem("Body", (0, 1.00, 0), (0.030, 0.050, 0.030), tris=60)


@sculpture
def elf_colossus_grove(m):
    """A ring of old trees and rune stones where a sleeping treant is woken."""
    e = Garden(m, 4.0, 0.475)
    e.dais(rune=0.60)
    lumps, limbs = [], []
    for k, a in enumerate((0.95, 1.95, 2.72, 3.56, 4.33, 5.33)):
        x, z = 0.350 * cos(a), 0.350 * sin(a)
        tall = 0.44 + 0.07 * (k % 3)
        for o in ring(3, k, 2 * pi):
            limbs.append(spline([(x + 0.075 * cos(o), 0.01, z + 0.075 * sin(o), 0.018), (x + 0.030 * cos(o + 0.5), 0.09, z + 0.030 * sin(o + 0.5), 0.030), (x + 0.020 * cos(o + 1.6), tall * 0.6, z + 0.020 * sin(o + 1.6), 0.024), (x * 0.96 + 0.05 * cos(o + 2.4), tall, z * 0.96 + 0.05 * sin(o + 2.4), 0.012)]))
        r = 0.105 + 0.010 * (k % 2)
        lumps += [((x * 0.93, tall + 0.07, z * 0.93), (r, r * 0.72, r)), ((x * 0.70, tall + 0.03, z * 0.70), (r * 0.62, r * 0.48, r * 0.62))]
    e.grown(limbs, 2100, 0.3, grid=190)
    e.foliage("Body", lumps, 900, 0.078, 4, 60)
    for a in (28, 82, 128, 180, 232, 278, 332):
        e.menhir(0.265 * cos(a * pi / 180), 0.265 * sin(a * pi / 180), 0.15 + 0.03 * (a % 3), 0.036, -a, 110)
    # The sleeper, half risen from the ground
    e.grown([spline([(-0.03 + 0.055 * cos(a), 0.0, 0.075 * sin(a), 0.045), (-0.03 + 0.06 * cos(a + 0.5), 0.13, 0.085 * sin(a + 0.5), 0.042), (0.05 * cos(a + 1.0), 0.25, 0.070 * sin(a + 1.0), 0.036), (0.05, 0.32, 0.01 * sin(a), 0.036)]) for a in ring(5, 0.2, 2 * pi)]
            + [spline([(0.0, 0.25, s * 0.06, 0.036), (0.02, 0.20, s * 0.15, 0.030), (0.10, 0.10, s * 0.165, 0.030), (0.15, 0.03, s * 0.135, 0.034), (0.20, 0.025, s * 0.12, 0.010)]) for s in (1, -1)], 900, 0.6, grid=150)
    e.eyes("Body", (0.088, 0.325, 0), 0.018, (0.009, 0.008, 0.012))
    e.gem("Body", (0.040, 0.16, 0), (0.026, 0.042, 0.030))
    e.mantle("Body", (0.0, 0.34, 0), 5, 0.12, 0.040, 70, 100, 200, out=0.03, colour=IVY, tris=50)


@sculpture
def elf_thornspire(m):
    """A twisted spire crowned with a bud that spits thorns."""
    e = Garden(m, 2.2, 0.409)
    e.dais(rune=0.86)
    e.grown([spline([polar(0.37, a, 0.01, 0.014), polar(0.24, a + 0.2, 0.06, 0.045), polar(0.12, a + 0.7, 0.20, 0.052), polar(0.085, a + 1.5, 0.45, 0.042), polar(0.10, a + 2.3, 0.68, 0.028)]) for a in ring(6, 0.3, 2 * pi)], 1200, 0.5)
    e.grown([spline([polar(0.10, a, y, 0.024), polar(0.19, a + 0.1, y + 0.03, 0.017), polar(0.255, a + 0.25, y + 0.12, 0.002)]) for a, y in ((0.4, 0.30), (2.4, 0.36), (4.4, 0.30), (1.4, 0.48), (3.4, 0.46), (5.4, 0.50))], 420, 0.0, hexa("d9c08a"), moss=0)
    e.mantle("Body", (0, 0.16, 0), 6, 0.31, 0.120, 96, 10, out=0.08, tris=90)
    m.node("Turret", (0, 0.727, 0))
    e.mantle("Turret", (0, 0.70, 0), 7, 0.27, 0.095, 78, 20, out=0.02, tris=80)
    sepal = lambda p: noise(p * T(1, 0.3, 1), 45, 2)

    def green(c):
        painted(c, IVY)
        c.albedo = c.albedo * (0.7 + 0.4 * sepal(c.p))[:, None]
    m.part("Turret", "Main", lambda p: ellipsoid(p, (0, 0.76, 0), (0.105, 0.085, 0.105)), green, 130, lambda p: 0.004 * sepal(p))
    aim = at(0.03, 0.82, 0, rz=-82)
    for material, colour, count, long, lean, start in (("Team", CLOTH, 6, 0.31, 17, 0), ("Main", ROSE, 5, 0.27, 9, 25)):
        for a in ring(count, start):
            e.petal("Turret", material, colour, lambda p, a=a, lean=lean: turned(turned(turned(aim(p), (0, 0, 0), ry=a), (0.045, 0, 0), rz=-lean), (0, 0, 0), ry=180), long, 0.075, 70, 0.9, 3.0, 0.009)
    spike = tubes([[(0, 0.05, 0, 0.034), (0, 0.30, 0, 0.022), (0, 0.46, 0, 0.002)]] + [[(0.025 * cos(a), 0.12, 0.025 * sin(a), 0.014), (0.05 * cos(a), 0.36, 0.05 * sin(a), 0.002)] for a in ring(4, 0.4, 2 * pi)])
    m.part("Turret", "Main", lambda p: spike(aim(p)), lambda c: (painted(c, CREAM, hexa("a07a4a")), over(c, step(0.16, 0.10, aim(c.p)[:, 1]), shine, GLOW)), 200)
    e.eyes("Turret", (-0.02, 0.86, 0), 0.075, (0.022, 0.022, 0.022))


@sculpture
def elf_sporewatch(m):
    """A stout mushroom whose four trumpets cough burning spores at the sky."""
    e = Garden(m, 2.3, 0.391)
    e.dais(rune=0.88)
    fibre = lambda p: noise(p * T(1, 0.12, 1), 55, 2)

    def flesh(c):
        painted(c, CREAM, hexa("a07a9a"))
        c.albedo = c.albedo * (0.70 + 0.35 * fibre(c.p))[:, None]
    m.part("Body", "Main", tubes([spline([(0, 0, 0, 0.190), (0, 0.14, 0, 0.140), (0, 0.32, 0, 0.115), (0, 0.44, 0, 0.13)])], 0.03), flesh, 260, lambda p: 0.006 * fibre(p))
    e.grown([spline([polar(0.36, a, 0.01, 0.012), polar(0.24, a + 0.3, 0.05, 0.032), polar(0.15, a + 1.0, 0.18, 0.026), polar(0.125, a + 2.0, 0.34, 0.012)]) for a in ring(5, 0.5, 2 * pi)], 640, 0.5)
    for a, w in ((0.9, 0.085), (2.6, 0.095), (4.5, 0.080)):
        e.cap("Body", polar(0.255, a, 0.13, 0)[:3], w, w * 0.7, 0, 130)
        m.part("Body", "Main", tubes([[polar(0.255, a, 0.01, 0.028), polar(0.255, a, 0.12, 0.022)]]), flesh, 40)
    m.node("Turret", (0, 0.44, 0))
    e.cap("Turret", (0, 0.460, 0), 0.310, 0.170, 0, 620)
    for s in (1, -1):
        for x, lean in ((0.13, -38), (-0.08, -18)):
            place = at(x, 0.52, s * 0.115, rx=s * 12, rz=lean)

            def wall(p, place=place):
                q = place(p)
                return q, length(q[:, [0, 2]]) - 0.036 - 2.3 * (q[:, 1] - 0.16).clamp(min=0) ** 1.7

            def horn(c, wall=wall):
                q, out = wall(c.p)
                painted(c, hexa("f08ab0"), hexa("8a3a6a"))
                c.albedo = c.albedo * (0.75 + 0.35 * step(-0.3, 0.5, torch.sin(torch.atan2(q[:, 2], q[:, 0]) * 10)))[:, None]
                # The throat is dark and veined, and only burns deep inside
                inside, deep = step(-0.006, -0.012, out) * (q[:, 1] > 0.12), step(0.285, 0.215, q[:, 1])
                veins = step(0.2, 0.9, torch.sin(torch.atan2(q[:, 2], q[:, 0]) * 14 + 3 * noise(c.p, 30, 2)))
                over(c, inside, lambda d: painted(d, hexa("6a2a5e"), hexa("2c0f33")))
                over(c, inside * (deep + 0.45 * veins * step(0.33, 0.26, q[:, 1])).clamp(max=1) * (0.55 + 0.45 * noise(c.p, 45, 2)), shine, POISON)

            def trumpet(p, wall=wall):
                q, out = wall(p)
                return smax(smax(out, (q[:, 1] - 0.14).abs() - 0.20, 0.008), -smax(out + 0.014, 0.20 - q[:, 1], 0.004), 0.004)
            m.part("Turret", "Main", trumpet, horn, 190)
    for x, z in ((0.0, 0.0), (0.03, 0.05), (-0.03, -0.045)):
        e.gem("Turret", (x, 0.645, z), (0.042, 0.048, 0.042), POISON, 60)
    e.eyes("Turret", (0.265, 0.545, 0), 0.060, (0.022, 0.022, 0.022), POISON)
