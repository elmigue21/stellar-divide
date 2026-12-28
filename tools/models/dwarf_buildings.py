"""Dwarven buildings: squat keeps of cut stone, bound in bronze and hammered iron, with a forge alight in each.

Laid out small, with a footprint about 0.94 wide; m.scale makes them full size."""
from math import cos, pi, sin

import torch

from .dwarf_ironguard import BRONZE, FIRE, IRON, TEAM, bronze, dents, hammered, marks
from .dwarf_units import HOT, RUNE, STONE, Forge, at, dwarf_iron_golem, furnace
from .sculpt import Placed, T, along, block, cells, cylinder, ellipsoid, hexa, length, mix, noise, over, scatter, sculpture, shine, smax, spline, step, tubes, turned

GRANITE = hexa("9a948c")


def masonry(q, half, size):
    """Courses of cut stone: how deep the joints are, and a random tone per stone."""
    near = (q.abs() / T(*half)).argmax(1)
    u = torch.where(near == 0, q[:, 2], q[:, 0])
    v = torch.where(near == 1, q[:, 2], q[:, 1])
    row = torch.floor(v / size)
    wide = size * (1.5 + 0.9 * scatter(row, near + 2))
    slide = u / wide + scatter(row + 5, near + 1)
    column = torch.floor(slide)
    joint = torch.minimum((0.5 - (slide - column - 0.5).abs()) * wide, (0.5 - (v / size - row - 0.5).abs()) * size)
    return step(0.0085, 0.0030, joint), scatter(row, column, near)


class Keep(Forge):
    def __init__(self, m, scale, half):
        super().__init__(m)
        m.scale = scale, scale, scale
        m.reach = 1.2
        self.half = half

    def stone(self, node, place, half, cut=0.02, taper=(0, 0), tris=80, size=0.062, colour=GRANITE, band=None, runes=None, light=FIRE, extra=None):
        """Cut stone with, perhaps, a bronze band and lit runes."""
        def paint(c):
            q = place(c.p)
            joint, tone = masonry(q, half, size)
            c.albedo = colour * ((0.62 + 0.30 * tone) * (0.74 + 0.5 * noise(c.p, 46, 3)))[:, None]
            c.albedo = mix(c.albedo, colour * 0.6 + 0.36, step(0.2, 0.7, c.edge) * 0.6)
            c.albedo = c.albedo * (1 - 0.68 * joint)[:, None]
            soot = step(0.55, 0.25, c.light + 0.3 * noise(c.p, 12, 2) - 0.1)
            c.albedo = mix(c.albedo, hexa("3a2f28"), soot * 0.6)
            c.rough = torch.full((len(c.p),), 0.92)
            if band:
                over(c, band(q), bronze)
            if runes:
                over(c, runes(q), shine, light)

        def relief(p):
            q = place(p)
            h = -0.0055 * masonry(q, half, size)[0] + 0.004 * noise(p, 60, 3)
            if band:
                h = h * (1 - band(q)) + 0.006 * band(q)
            return h - 0.004 * runes(q) if runes else h
        body = lambda p: block(place(p), half, cut, taper)
        self.m.part(node, "Main", (lambda p: smax(body(p), extra(place(p)), 0.004)) if extra else body, paint, tris, relief)

    def base(self, high=0.045, corner=0.10, hole=0.0):
        h = self.half
        extra = lambda q: (q[:, 0].abs() + q[:, 2].abs() - 2 * h + corner) * 0.7071
        both = (lambda q: smax(extra(q), hole - q[:, [0, 2]].abs().amax(1), 0.004)) if hole else extra
        self.stone("Body", at(0, high / 2, 0), (h, high / 2, h), 0.014, tris=140, size=0.092, extra=both)

    def door(self, x, y, z, wide, high, yaw=0.0):
        """An arched iron door between stone jambs, firelight round its edges."""
        place = at(x, y, z, ry=yaw)

        def arch(q, w, h):
            return torch.where(q[:, 1] > h - w, length(torch.stack([q[:, 1] - h + w, q[:, 2]], 1)) - w, torch.maximum(q[:, 2].abs() - w, -q[:, 1]))

        def paint(c):
            q = place(c.p)
            d = arch(q, wide, high)
            hammered(c, IRON * 1.05)
            over(c, step(0.010, 0.007, (q[:, 1] % (high * 0.42) - high * 0.21).abs()), bronze)
            over(c, step(0.0040, 0.0025, q[:, 2].abs()) + step(-0.014, -0.010, d) * step(-0.002, -0.004, d), shine, FIRE)
            over(c, step(-0.002, 0.001, d), bronze)
        self.m.part("Body", "Main", lambda p: smax(arch(place(p), wide + 0.022, high + 0.022), place(p)[:, 0].abs() - 0.026, 0.006), paint, 130, lambda p: dents(p) - 0.010 * step(0.001, -0.002, arch(place(p), wide, high)))

    def roof(self, node, place, half, taper=(0.5, 0.5), tris=120, crest=True, cut=0.02):
        """Painted iron plates laid like slates, with a bronze ridge below."""
        hx, hy, hz = half
        row = lambda q: q[:, 1] / 0.030

        def slate(q):
            r = torch.floor(row(q))
            u = torch.where(q[:, 0].abs() * hz > q[:, 2].abs() * hx, q[:, 2], q[:, 0]) / 0.070 + 0.5 * (r % 2)
            return row(q) - r, (u % 1 - 0.5).abs(), scatter(r, torch.floor(u))

        def paint(c):
            q = place(c.p)
            v, u, tone = slate(q)
            flat = c.n[:, 1] > 0.93
            hammered(c, TEAM * (0.80 + 0.20 * tone)[:, None])
            c.albedo = c.albedo * torch.where(flat, torch.ones_like(v), 0.62 + 0.40 * step(0.0, 0.35, v) - 0.30 * step(0.44, 0.48, u))[:, None]
            over(c, step(-hy + 0.020, -hy + 0.016, q[:, 1]), hammered, TEAM * 0.45)
        self.m.part(node, "Team", lambda p: block(place(p), half, cut, taper), paint, tris, lambda p: 0.006 * (1 - slate(place(p))[0]) + dents(p))

    def brazier(self, x, y, z, r=0.034):
        self.m.part("Body", "Main", lambda p: smax(length(p - T(x, y, z)) - r, p[:, 1] - y - r * 0.2, 0.004), bronze, 50)

        def fire(c):
            shine(c, FIRE)
            c.glow = mix(FIRE.expand(len(c.p), 3), HOT.expand(len(c.p), 3), step(y + r * 1.4, y, c.p[:, 1]))
        self.m.part("Body", "Main", lambda p: smax(length((p - T(x, y + r * 0.3, z)) * T(1.2, 0.62, 1.2)) - r * 0.72, y - p[:, 1], 0.003) + 0.006 * noise(p, 50), fire, 50)

    def anvil(self, node, place, size, colour=IRON, tris=60):
        f = lambda p: place(p) / size
        for centre, half, taper in (((0, 0.05, 0), (0.17, 0.05, 0.12), (0.8, 0.4)), ((0, 0.16, 0), (0.075, 0.08, 0.075), (0, 0)), ((0.0, 0.29, 0), (0.17, 0.065, 0.10), (-0.4, -0.2))):
            self.plate(node, lambda p, c=centre: place(p) - T(*c) * size, tuple(v * size for v in half), 0.035 * size, taper, colour=colour, tris=tris, trim=0, studs=False)
        horn = tubes([[(0.14, 0.305, 0, 0.062), (0.24, 0.320, 0, 0.040), (0.36, 0.345, 0, 0.004)]])
        self.m.part(node, "Main", lambda p: horn(f(p)) * size, lambda c: hammered(c, colour), 60, dents)


@sculpture
def dwarf_worldforge_citadel(m):
    """The home forge: a stepped keep round a well of molten metal under a giant anvil."""
    k = Keep(m, 4.0, 0.475)
    k.base(0.05, 0.14)
    k.stone("Body", at(0, 0.145, 0), (0.385, 0.100, 0.385), 0.05, (0.20, 0.20), 130, 0.066, band=lambda q: step(0.080, 0.084, q[:, 1]))
    k.stone("Body", at(0, 0.315, 0), (0.270, 0.080, 0.270), 0.05, (0.20, 0.20), 120, 0.060, runes=lambda q: marks(q[:, 2] + 0.03, q[:, 1], 0.075) * (q[:, 0].abs() > 0.2) + marks(q[:, 0] + 0.03, q[:, 1], 0.075) * (q[:, 2].abs() > 0.2))
    for sx in (1, -1):
        for sz in (1, -1):
            x, z = sx * 0.345, sz * 0.345
            k.stone("Body", at(x, 0.215, z), (0.100, 0.185, 0.100), 0.034, (0.10, 0.10), 90, 0.062)
            k.plate("Body", at(x, 0.405, z), (0.112, 0.022, 0.112), 0.016, colour=BRONZE, tris=50, trim=0)
            k.roof("Body", at(x, 0.475, z), (0.098, 0.056, 0.098), (1.0, 1.0), 90)
            k.brazier(x, 0.555, z, 0.030)
            k.plate("Body", at(x + sx * 0.098, 0.245, z), (0.012, 0.060, 0.034), 0.010, tris=36, trim=0.010, lamp=lambda q: step(0.040, 0.036, q[:, 1].abs()) * step(0.020, 0.016, q[:, 2].abs()))
    for turn in (0, 90, 180, 270):
        side = lambda p, t=turn: turned(turned(p, (0, 0, 0), ry=t), (0.300, 0.305, 0), rz=-34)
        k.roof("Body", side, (0.095, 0.020, 0.205), (0, 0), 80, cut=0.014)
    # Gate
    k.stone("Body", at(0.370, 0.175, 0), (0.070, 0.130, 0.140), 0.030, (0.1, 0.1), 80)
    k.door(0.425, 0.050, 0, 0.070, 0.165)
    k.roof("Body", at(0.375, 0.330, 0), (0.080, 0.034, 0.155), (0.2, 1.6), 70)
    # Crucible and anvil
    ring = lambda p: length(p[:, [0, 2]])
    m.part("Body", "Main", lambda p: smax(cylinder(p, (0, 0.44, 0), (0, 1, 0), 0.205, 0.070, 0.012), -smax(ring(p) - 0.165, 0.455 - p[:, 1], 0.004), 0.004), lambda c: (hammered(c), over(c, step(0.485, 0.490, c.p[:, 1]), bronze), over(c, step(0.166, 0.160, ring(c.p)), furnace)), 200, lambda p: dents(p) + 0.006 * step(0.485, 0.490, p[:, 1]))
    for turn in (45, 135, 225, 315):
        k.plate("Body", lambda p, t=turn: turned(turned(p, (0, 0, 0), ry=t), (0.185, 0.530, 0), rz=22), (0.026, 0.120, 0.034), 0.016, colour=BRONZE, tris=50, trim=0)
    k.plate("Body", at(0, 0.640, 0), (0.135, 0.022, 0.125), 0.018, tris=60, trim=0)
    k.anvil("Body", at(-0.02, 0.655, 0), 0.72)
    k.plate("Body", at(-0.02, 0.895, 0), (0.105, 0.020, 0.070), 0.014, (0, 0), True, tris=60, trim=0)
    # Hammer across the anvil
    head = at(-0.02, 0.955, 0, ry=20)
    k.plate("Body", head, (0.110, 0.045, 0.050), 0.022, colour=BRONZE, tris=80, trim=0, runes=lambda q: marks(q[:, 0] + 0.02, q[:, 1], 0.045) * (q[:, 2].abs() > 0.03))
    m.part("Body", "Main", lambda p: cylinder(head(p), (0, 0.010, 0.17), (0, 0, 1), 0.014, 0.150, 0.004), lambda c: hammered(c), 40)
    for s in (1, -1):
        k.chimney("Body", -0.255, s * 0.115, 0.30, 0.80, 0.042)


@sculpture
def dwarf_deepcore_extractor(m):
    """A headframe over the shaft, a great wheel, and a crusher full of ore."""
    k = Keep(m, 3.0, 0.4667)
    k.base(0.060, 0.10, hole=0.265)
    k.plate("Body", at(0, 0.008, 0), (0.28, 0.012, 0.28), 0.005, tris=36, trim=0)
    for x, z, h, r, rx, rz in ((0.15, 0.13, 0.18, 0.050, 14, -14), (0.16, -0.13, 0.15, 0.045, -16, -12), (-0.09, 0.18, 0.15, 0.042, 20, 6), (0.0, -0.18, 0.17, 0.042, -12, 8)):
        gem = at(x, 0, z, rx, 0, rz)

        def shard(p, gem=gem, h=h, r=r):
            q = gem(p)
            side = torch.maximum(q[:, 0].abs(), q[:, 0].abs() * 0.5 + q[:, 2].abs() * 0.866)
            return smax(side - r, (side + (q[:, 1] - h) * 0.45) * 0.91, 0.002)
        m.part("Body", "Main", shard, lambda c, gem=gem, h=h: (shine(c, RUNE), setattr(c, "glow", RUNE * (0.25 + 0.55 * step(0, h, gem(c.p)[:, 1]) + 0.15 * noise(c.p, 60))[:, None])), 50)
    for s in (1, -1):
        for x0, x1 in ((0.330, 0.07), (-0.330, -0.07)):
            leg = along((x1, 0.66, s * 0.13), (x0, 0.05, s * 0.325))
            k.plate("Body", leg, (0.034, 0.330, 0.034), 0.014, tris=70, trim=0.05)
            k.stone("Body", at(x0, 0.095, s * 0.325), (0.070, 0.050, 0.070), 0.022, (0.3, 0.3), 50)
        k.plate("Body", at(0, 0.375, s * 0.225), (0.200, 0.020, 0.018), 0.010, colour=BRONZE, tris=40, trim=0)
    # Wheel
    hub = at(0, 0.700, 0)

    def wheel(p):
        q = hub(p)
        r, a = length(q[:, :2]), torch.atan2(q[:, 1], q[:, 0])
        spoke = (torch.sin(a * 4).abs() * r * 0.25 - 0.012)
        rim = (r - 0.155).abs() - 0.024 + 0.010 * step(-0.2, 0.2, torch.sin(a * 20)) * (r > 0.155)
        return smax(torch.minimum(torch.minimum(rim, r - 0.045), torch.maximum(spoke, r - 0.155)), q[:, 2].abs() - 0.034, 0.006) * 0.8
    m.part("Body", "Main", wheel, bronze, 420, lambda p: dents(p, 60), 130)
    for s in (1, -1):
        k.plate("Body", at(0, 0.700, s * 0.115), (0.080, 0.075, 0.030), 0.030, tris=60)
        k.roof("Body", at(0, 0.905, s * 0.055, rx=s * 34), (0.205, 0.016, 0.115), (0, 0), 90, cut=0.012)
        k.plate("Body", at(-0.0, 0.820, s * 0.140), (0.020, 0.075, 0.018), 0.010, tris=36, trim=0)
    m.part("Body", "Main", tubes([[(0.0, 0.56, 0, 0.012), (0.0, 0.22, 0, 0.012)]]), bronze, 40, lambda p: 0.006 * torch.sin(p[:, 1] * 200))
    k.plate("Body", at(0, 0.200, 0), (0.060, 0.055, 0.060), 0.020, (-0.3, -0.3), colour=BRONZE, tris=60, trim=0.012)
    # Smelter behind, ore crates in front
    k.stone("Body", at(-0.375, 0.200, 0), (0.070, 0.145, 0.160), 0.03, (0.15, 0.1), 80)
    k.roof("Body", at(-0.372, 0.375, 0), (0.078, 0.032, 0.170), (0.8, 0.5), 80)
    for s in (1, -1):
        k.chimney("Body", -0.390, s * 0.09, 0.34, 0.66, 0.036)
        k.roof("Body", at(s * 0.02, 0.100, 0.398 * s), (0.150, 0.040, 0.058), (0.2, 0.4), 70)
    crate = at(0.390, 0.115, 0)
    k.plate("Body", crate, (0.060, 0.060, 0.120), 0.02, (-0.2, -0.1), True, tris=70)
    for z in (-0.065, 0.0, 0.065):
        m.part("Body", "Main", lambda p, z=z: length(p - T(0.390, 0.180, z)) - 0.044 + 0.010 * cells(p, 26)[0], lambda c: (setattr(c, "albedo", STONE * (0.45 + 0.5 * cells(c.p, 40)[2])[:, None]), over(c, step(0.62, 0.70, cells(c.p, 40)[2]), shine, RUNE)), 50)


@sculpture
def dwarf_runebound_hall(m):
    """A long feasting hall under a steep roof, runes along its beams and shields on its walls."""
    k = Keep(m, 3.0, 0.4667)
    k.base()
    k.stone("Body", at(-0.04, 0.155, 0), (0.340, 0.115, 0.265), 0.03, (0.05, 0.05), 110)
    for s in (1, -1):
        k.roof("Body", at(-0.05, 0.400, s * 0.150, rx=s * 48), (0.385, 0.020, 0.245), (0, 0), 160, cut=0.014)
        for x in (-0.33, -0.12, 0.09, 0.28):
            k.stone("Body", at(x, 0.130, s * 0.295), (0.034, 0.100, 0.040), 0.018, (0, 0.2), 46, 0.05)
        for x in (-0.225, -0.015, 0.185):
            disc = lambda p, x=x, s=s: torch.stack([p[:, 0] - x, p[:, 1] - 0.165, (p[:, 2] - s * 0.285) * s], 1)
            m.part("Body", "Team", lambda p, f=disc: smax(length(f(p)[:, :2]) - 0.062, f(p)[:, 2].abs() - 0.016, 0.006), lambda c, f=disc: (hammered(c, TEAM), over(c, step(0.046, 0.050, length(f(c.p)[:, :2])) + step(0.018, 0.014, length(f(c.p)[:, :2])), hammered, TEAM * 0.45)), 60, dents)
    # Beams with runes, carved heads at the ends
    for x in (-0.420, 0.315):
        for s in (1, -1):
            beam = lambda p, x=x, s=s: turned(p, (x, 0.415, s * 0.160), rx=s * 48)
            k.plate("Body", beam, (0.022, 0.022, 0.300), 0.010, colour=BRONZE, tris=50, trim=0, runes=lambda q: marks(q[:, 2], q[:, 1], 0.045) * (q[:, 0].abs() > 0.015), studs=False)
    k.plate("Body", at(-0.05, 0.595, 0), (0.400, 0.026, 0.030), 0.014, colour=BRONZE, tris=60, trim=0, runes=lambda q: marks(q[:, 0], q[:, 1], 0.045) * (q[:, 2].abs() > 0.02), studs=False)
    for x, turn in ((0.335, 0), (-0.325, 180)):
        beast = tubes([spline([(0, 0, 0, 0.034), (0.05, 0.045, 0, 0.030), (0.045, 0.105, 0, 0.026), (0.085, 0.125, 0, 0.022), (0.125, 0.105, 0, 0.010)])])
        m.part("Body", "Main", lambda p, f=at(x, 0.595, 0, ry=turn), b=beast: b(f(p)), bronze, 80, lambda p: dents(p, 60))
    k.stone("Body", at(0.265, 0.270, 0), (0.030, 0.220, 0.175), 0.02, (0, 0.45), 80)
    k.door(0.310, 0.045, 0, 0.075, 0.190)
    eye = at(0.300, 0.370, 0)
    m.part("Body", "Main", lambda p: smax(length(eye(p)[:, 1:]) - 0.050, eye(p)[:, 0].abs() - 0.016, 0.004), lambda c: (bronze(c), over(c, step(0.036, 0.032, length(eye(c.p)[:, 1:])), furnace)), 60)
    for s in (1, -1):
        k.brazier(0.405, 0.125, s * 0.185, 0.038)
        k.stone("Body", at(0.405, 0.075, s * 0.185), (0.034, 0.035, 0.034), 0.012, (0, 0), 36)
    k.chimney("Body", -0.23, 0.13, 0.34, 0.70, 0.045)


@sculpture
def dwarf_thunderforge_arsenal(m):
    """A gun foundry: three muzzles over the roof, a rack of barrels and powder kegs."""
    k = Keep(m, 3.0, 0.4667)
    k.base()
    k.stone("Body", at(-0.08, 0.165, 0), (0.310, 0.125, 0.330), 0.04, (0.10, 0.10), 120)
    k.plate("Body", at(-0.08, 0.300, 0), (0.310, 0.018, 0.330), 0.012, colour=BRONZE, tris=60, trim=0)
    k.roof("Body", at(-0.08, 0.385, 0), (0.320, 0.075, 0.340), (1.0, 1.0), 160)
    for z in (-0.19, 0.0, 0.19):
        k.barrel("Body", (0.300, 0.640, z), (-0.22, 0.420, z), 0.068, 0.72, (0.05, 0.40, 0.66, 0.95), tris=220, flare=0.18)
        k.plate("Body", at(-0.05, 0.470, z), (0.090, 0.045, 0.085), 0.024, tris=60, trim=0.012)
    k.door(0.235, 0.045, 0, 0.080, 0.170)
    for s in (1, -1):
        k.stone("Body", at(0.215, 0.180, s * 0.265), (0.060, 0.150, 0.060), 0.026, (0.10, 0.10), 60)
        k.brazier(0.215, 0.355, s * 0.265, 0.034)
        k.chimney("Body", -0.325, s * 0.265, 0.05, 0.60, 0.052)

        def keg(c):
            c.albedo = hexa("7a5230") * (0.55 + 0.75 * noise(c.p * T(1, 0.10, 1), 90, 2))[:, None]
            c.rough = torch.full((len(c.p),), 0.75)
            over(c, step(0.010, 0.007, ((c.p[:, 1] - 0.105).abs() - 0.034).abs()), bronze)
        for x, z in ((0.385, 0.215), (0.345, 0.315), (0.415, 0.315)):
            m.part("Body", "Main", lambda p, x=x, z=z * s: smax(length(p[:, [0, 2]] - T(x, z)) - 0.040 - 0.010 * torch.cos((p[:, 1] - 0.105) * 22), (p[:, 1] - 0.105).abs() - 0.062, 0.006), keg, 56)
    for y in (0.085, 0.135, 0.185):
        k.barrel("Body", (0.18, y, 0.395), (-0.30, y, 0.395), 0.021, 0.6, (0.04, 0.5, 0.95), tris=60)
        k.barrel("Body", (0.18, y, -0.395), (-0.30, y, -0.395), 0.021, 0.6, (0.04, 0.5, 0.95), tris=60)
    for s in (1, -1):
        for x in (0.10, -0.20):
            k.plate("Body", at(x, 0.135, s * 0.397), (0.018, 0.095, 0.034), 0.010, (0, 0), True, tris=36, trim=0)


@sculpture
def dwarf_grand_anvil(m):
    """The master smith's anvil, as big as a house, under a hammer that never stops."""
    k = Keep(m, 3.0, 0.4667)
    k.base(0.045, 0.14)
    k.stone("Body", at(0, 0.100, 0), (0.365, 0.060, 0.365), 0.03, (0.3, 0.3), 110, runes=lambda q: marks(q[:, 2] + 0.03, q[:, 1], 0.075) * (q[:, 0].abs() > 0.3) + marks(q[:, 0] + 0.03, q[:, 1], 0.075) * (q[:, 2].abs() > 0.3), light=RUNE)
    k.anvil("Body", at(-0.03, 0.150, 0), 1.05, tris=110)
    k.plate("Body", at(-0.03, 0.535, 0), (0.150, 0.014, 0.085), 0.010, colour=IRON, tris=40, trim=0, lamp=lambda q: step(0.120, 0.112, q[:, 0].abs() + 0.6 * q[:, 2].abs()) * (q[:, 1] > 0))
    # Hammer frame
    for s in (1, -1):
        k.stone("Body", at(-0.03, 0.330, s * 0.265), (0.070, 0.230, 0.050), 0.026, (0.10, 0.05), 80)
        k.roof("Body", at(-0.03, 0.690, s * 0.150, rx=s * 30), (0.175, 0.020, 0.185), (0, 0), 120, cut=0.014)
        k.plate("Body", at(-0.03, 0.590, s * 0.265), (0.085, 0.030, 0.062), 0.020, colour=BRONZE, tris=50, trim=0)
        k.plate("Body", at(-0.03, 0.660, s * 0.080), (0.030, 0.110, 0.020), 0.012, tris=40, trim=0.012)
    k.plate("Body", at(-0.03, 0.640, 0), (0.115, 0.075, 0.075), 0.030, tris=90, trim=0.016, runes=lambda q: marks(q[:, 2] + 0.035, q[:, 1], 0.07) * (q[:, 0].abs() > 0.08) + marks(q[:, 0] + 0.03, q[:, 1], 0.07) * (q[:, 2].abs() > 0.05), light=RUNE)
    k.plate("Body", at(-0.03, 0.808, 0), (0.185, 0.020, 0.024), 0.012, colour=BRONZE, tris=50, trim=0)
    # Forge at the back, quench trough and tongs in front
    k.stone("Body", at(-0.345, 0.260, 0), (0.075, 0.160, 0.165), 0.03, (0.2, 0.1), 80)
    k.chimney("Body", -0.350, 0.0, 0.40, 0.86, 0.070, 130)
    trough = at(0.355, 0.115, 0.0)
    k.stone("Body", trough, (0.055, 0.065, 0.170), 0.016, tris=60)
    m.part("Body", "Main", lambda p: block(trough(p) - T(0, 0.062, 0), (0.038, 0.010, 0.150), 0.006), furnace, 40)
    for s in (1, -1):
        k.roof("Body", at(0.03, 0.180, s * 0.385), (0.190, 0.028, 0.055), (0.2, 0.7), 60)
        k.brazier(0.375, 0.110, s * 0.310, 0.040)
        k.brazier(-0.360, 0.110, s * 0.330, 0.040)


@sculpture
def dwarf_ironclad_bastion(m):
    """A drum of a fort plated in painted iron, with a furnace gate and four horned towers."""
    k = Keep(m, 3.0, 0.4667)
    k.base(0.045, 0.14)
    k.stone("Body", at(0, 0.165, 0), (0.340, 0.125, 0.340), 0.16, (0.10, 0.10), 150, band=lambda q: step(0.098, 0.102, q[:, 1]))
    for i, turn in enumerate(range(0, 360, 45)):
        if i:
            k.plate("Body", lambda p, t=turn: turned(turned(p, (0, 0, 0), ry=t), (0.300, 0.330, 0), rz=-52), (0.022, 0.125, 0.118), 0.018, (0, -0.24), True, tris=70, trim=0.018)
    k.plate("Body", at(0, 0.415, 0), (0.195, 0.045, 0.195), 0.09, (0.2, 0.2), tris=100, lamp=lambda q: step(0.018, 0.014, q[:, 1].abs()) * step(-0.3, 0.1, torch.sin(torch.atan2(q[:, 2], q[:, 0]) * 16)))
    k.roof("Body", at(0, 0.500, 0), (0.205, 0.046, 0.205), (1.6, 1.6), 120, cut=0.09)
    m.part("Body", "Main", tubes([spline([(0.0, 0.53, s * 0.03, 0.032), (0.0, 0.62, s * 0.11, 0.028), (0.0, 0.73, s * 0.11, 0.018), (0.0, 0.79, s * 0.06, 0.002)]) for s in (1, -1)]), bronze, 140, lambda p: 0.005 * torch.sin(p[:, 1] * 160))
    for sx in (1, -1):
        for sz in (1, -1):
            x, z = sx * 0.315, sz * 0.315
            k.stone("Body", at(x, 0.200, z), (0.075, 0.175, 0.075), 0.034, (0.06, 0.06), 70)
            k.plate("Body", at(x, 0.390, z), (0.088, 0.026, 0.088), 0.034, colour=BRONZE, tris=50, trim=0)
            k.roof("Body", at(x, 0.450, z), (0.084, 0.038, 0.084), (1.2, 1.2), 70, cut=0.034)
            m.part("Body", "Main", tubes([[(x, 0.47, z, 0.022), (x * 1.02, 0.58, z * 1.02, 0.002)]]), lambda c: hammered(c), 40)
    k.stone("Body", at(0.335, 0.165, 0), (0.085, 0.125, 0.150), 0.03, (0.2, 0.05), 80)
    k.furnace_door("Body", at(0.422, 0.145, 0), (0.020, 0.085, 0.100), 110)
    k.plate("Body", at(0.375, 0.300, 0, rz=-24), (0.080, 0.018, 0.165), 0.014, team=True, tris=60, trim=0)
    k.chimney("Body", -0.20, 0.0, 0.42, 0.72, 0.040)


@sculpture
def dwarf_titanforge(m):
    """An open forge floor where an iron golem is being woken between two great halls."""
    k = Keep(m, 4.0, 0.475)
    k.base(0.05, 0.12)
    for s in (1, -1):
        k.stone("Body", at(-0.03, 0.200, s * 0.355), (0.385, 0.155, 0.100), 0.034, (0.05, 0.10), 120, band=lambda q: step(0.126, 0.130, q[:, 1]), runes=lambda q: marks(q[:, 0] + 0.03, q[:, 1] - 0.01, 0.075) * (q[:, 2].abs() > 0.07))
        k.roof("Body", at(-0.03, 0.425, s * 0.350), (0.385, 0.075, 0.078), (0.3, 0.6), 150)
        for x in (-0.32, -0.12, 0.08):
            k.chimney("Body", x, s * 0.375, 0.44, 0.66 + 0.06 * (x < -0.2), 0.034, 80)
        k.stone("Body", at(0.375, 0.260, s * 0.345), (0.080, 0.215, 0.095), 0.034, (0.08, 0.08), 80)
        k.roof("Body", at(0.375, 0.525, s * 0.345), (0.062, 0.055, 0.088), (0.6, 0.6), 80)
        k.brazier(0.375, 0.605, s * 0.345, 0.034)
        k.plate("Body", at(0.462, 0.280, s * 0.345), (0.012, 0.100, 0.045), 0.010, tris=40, trim=0.012, lamp=lambda q: step(0.078, 0.074, q[:, 1].abs()) * step(0.026, 0.022, q[:, 2].abs()))
    k.stone("Body", at(-0.365, 0.260, 0), (0.095, 0.215, 0.265), 0.034, (0.08, 0.02), 110)
    k.roof("Body", at(-0.365, 0.530, 0), (0.074, 0.060, 0.260), (0.5, 0.3), 110)
    k.furnace_door("Body", at(-0.262, 0.215, 0), (0.024, 0.130, 0.170), 120)
    # Channel of molten metal along the floor
    m.part("Body", "Main", lambda p: block(turned(p, (-0.06, 0.054, 0)), (0.20, 0.010, 0.030), 0.006), furnace, 50)
    # Bridge crane with a hanging hammer
    k.plate("Body", at(0.06, 0.640, 0), (0.040, 0.032, 0.300), 0.016, colour=BRONZE, tris=60, trim=0)
    for s in (1, -1):
        k.plate("Body", at(0.06, 0.555, s * 0.285), (0.044, 0.095, 0.030), 0.018, tris=50)
    # The golem on the floor
    dwarf_iron_golem(Placed(m, lambda p: (p - T(0.10, 0.052, 0)) / 0.36, 0.36, "Body", 0.5, 1.2))


def tower_base(k, size, tris=100):
    k.base(0.050, 0.16)
    k.stone("Body", at(0, 0.180, 0), (0.270 * size, 0.140, 0.270 * size), 0.13, (0.20, 0.20), tris, band=lambda q: step(0.108, 0.112, q[:, 1]))
    for turn in (45, 135, 225, 315):
        k.plate("Body", lambda p, t=turn: turned(turned(p, (0, 0, 0), ry=t), (0.265 * size, 0.170, 0), rz=12), (0.036, 0.130, 0.075), 0.024, (0, 0.2), True, tris=60, trim=0.022, runes=lambda q: marks(q[:, 2] + 0.03, q[:, 1], 0.07) * (q[:, 0] > 0))


def walker_base(k):
    """The same tower on the move: a boiler between two iron legs."""
    k.plate("Body", at(0, 0.390, 0), (0.230, 0.060, 0.190), 0.05, tris=90)
    k.furnace_door("Body", at(0.225, 0.385, 0), (0.024, 0.045, 0.095))
    k.plate("Body", at(-0.22, 0.385, 0), (0.050, 0.075, 0.140), 0.026, (0, 0), True, tris=60)
    k.heavy_legs(0.36, 0.200, 1.05)


def cannon_top(k, y):
    m = k.m
    m.part("Body", "Main", lambda p: cylinder(p, (0, y - 0.022, 0), (0, 1, 0), 0.205, 0.026, 0.008), bronze, 90, lambda p: -0.006 * step(0.3, 0.7, torch.sin(torch.atan2(p[:, 2], p[:, 0]) * 26)))
    m.node("Turret", (0, y, 0))
    k.plate("Turret", at(-0.04, y + 0.085, 0), (0.200, 0.085, 0.185), 0.05, (0.35, 0.2), True, tris=130, trim=0.024, runes=lambda q: marks(q[:, 0] + 0.03, q[:, 1], 0.07) * (q[:, 2].abs() > 0.14))
    k.barrel("Turret", (0.60, y + 0.150, 0), (-0.20, y + 0.115, 0), 0.098, 0.70, (0.04, 0.34, 0.62, 0.95), tris=340, flare=0.14)
    for s in (1, -1):
        k.plate("Turret", at(0.035, y + 0.125, s * 0.150), (0.110, 0.080, 0.026), 0.022, tris=60)
    m.part("Turret", "Main", lambda p: ellipsoid(p, (-0.225, y + 0.115, 0), (0.060, 0.085, 0.085)), bronze, 70, lambda p: dents(p, 60))
    k.chimney("Turret", -0.150, 0.110, y + 0.12, y + 0.31, 0.030, 70)


def hammer_top(k, y):
    m = k.m
    m.part("Body", "Main", lambda p: cylinder(p, (0, y - 0.022, 0), (0, 1, 0), 0.180, 0.026, 0.008), bronze, 90, lambda p: -0.006 * step(0.3, 0.7, torch.sin(torch.atan2(p[:, 2], p[:, 0]) * 26)))
    m.node("Turret", (0, y, 0))
    k.plate("Turret", at(-0.02, y + 0.080, 0), (0.135, 0.080, 0.110), 0.036, tris=80, lamp=lambda q: step(0.022, 0.018, q[:, 1].abs()) * step(0.07, 0.066, q[:, 2].abs()) * (q[:, 0] > 0.08))
    tip = at(-0.02, y + 0.190, 0, rz=54)
    for s in (1, -1):
        k.plate("Turret", lambda p, s=s: tip(p) - T(0.02, 0, s * 0.185), (0.150, 0.105, 0.080), 0.036, (0, 0), True, tris=90, trim=0.02, runes=lambda q, s=s: marks(q[:, 0] + 0.03, q[:, 1], 0.07) * (q[:, 2] * s > 0.05), light=RUNE)
        for v in (0.045, -0.045):
            a, b = [tuple(float(w) for w in (T(-0.02, y + 0.190, 0) + T(cos(54 * pi / 180) * u - sin(54 * pi / 180) * v, sin(54 * pi / 180) * u + cos(54 * pi / 180) * v, s * 0.185))) for u in (0.46, 0.10)]
            k.barrel("Turret", a, b, 0.032, 0.66, (0.05, 0.55, 0.94), tris=100, fire=RUNE, flare=0.25)
    m.part("Turret", "Main", lambda p: cylinder(p, (-0.02, y + 0.190, 0), (0, 0, 1), 0.044, 0.120, 0.006), bronze, 60)
    # A hammer of the storm between the guns
    k.plate("Turret", at(-0.14, y + 0.330, 0, rz=10), (0.060, 0.042, 0.090), 0.020, tris=70, trim=0.012, runes=lambda q: marks(q[:, 2] + 0.02, q[:, 1], 0.045) * (q[:, 0].abs() > 0.04), light=RUNE)
    k.plate("Turret", at(-0.130, y + 0.225, 0, rz=10), (0.018, 0.075, 0.018), 0.010, colour=BRONZE, tris=36, trim=0)


@sculpture
def dwarf_stonebreaker_cannon(m):
    k = Keep(m, 2.2, 0.409)
    tower_base(k, 1.0)
    cannon_top(k, 0.365)


@sculpture
def dwarf_stormhammer_battery(m):
    k = Keep(m, 2.4, 0.370)
    tower_base(k, 0.90)
    hammer_top(k, 0.365)


@sculpture
def dwarf_stonebreaker_cannon_mobile(m):
    k = Keep(m, 2.05, 0.4)
    walker_base(k)
    cannon_top(k, 0.495)


@sculpture
def dwarf_stormhammer_battery_mobile(m):
    k = Keep(m, 2.25, 0.4)
    walker_base(k)
    hammer_top(k, 0.495)
