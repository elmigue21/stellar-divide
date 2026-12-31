"""The dwarves' later works: the core bore, stores, aircraft and where those are forged, the reactor and two more workers.

Buildings are laid out small, as in dwarf_halls.py; m.scale makes them full size. So are the aircraft."""
import json
import struct
from math import cos, pi, sin

import numpy as np
import torch

from .dwarf_halls import EMBER, SLATE, Hall, hewn, lit
from .dwarf_ironguard import FIRE, GILT, PLATE, TEAM, gilt, marks
from .dwarf_units import HOT, WOOD, at, furnace
from .dwarf_warband import DARK, GUN, ICE, YELLOW, Engine, steel
from .sculpt import (FIBRE, Placed, Sculpture, T, along, block, bump, cloth, cylinder, ellipsoid, hexa, length, made_of, mix, noise, over, sculpture, shine,
                     smax, step, tubes, turned, weathered)

CORE, CORE_HOT = hexa("b01cff"), hexa("ff8cf4")  # Corepower
MOSS = hexa("5f7a34")


def inside(place, *offset):
    """A frame moved within another."""
    return lambda p: place(p) - T(*offset)


def spin(p, turn):
    return turned(p, (0, 0, 0), ry=turn)


def glowing(c, low, high, share):
    shine(c, low)
    c.glow = mix(low.expand(len(c.p), 3), high.expand(len(c.p), 3), share)


def molten(c, way=(0.12, 1, 1)):
    """Metal running along a channel."""
    streak = noise(c.p * T(*way), 60 / c.model.reach, 3)
    glowing(c, FIRE * 0.9, HOT, step(0.40, 0.62, streak))


def corepower(c):
    glowing(c, CORE, CORE_HOT, step(0.35, 0.70, noise(c.p * T(1, 0.25, 1), 40, 2)))


def rings_at(x, places, half):
    """1 near any of some places along a line."""
    return torch.stack([step(half, half * 0.75, (x - a).abs()) for a in places], 1).amax(1)


class Works(Hall):
    """Adds what the later buildings share."""

    def plaque(self, place, high, wide, size=0.075, pointed=False, node="Body", rows=None):
        """A lying one has its signs in a row."""
        if wide < high * 2 or pointed:
            return super().plaque(place, high, wide, size, pointed, node, rows)
        rim = lambda q: torch.maximum(q[:, 1].abs() - high, q[:, 2].abs() - wide)
        size = high * 1.7
        signs = lambda q: marks((q[:, 2] + size / 2) / size * 0.034, q[:, 1] / size * 0.034, 0.034) * (q[:, 2].abs() < (wide / size - 0.5) // 1 * size + size / 2 if wide > size else q[:, 2].abs() < wide)
        self.m.part(node, "Main", lambda p: smax(rim(place(p)), place(p)[:, 0].abs() - 0.016, 0.004), lambda c: (lit(c, signs(place(c.p))), over(c, step(-0.010, -0.007, rim(place(c.p))), gilt)), 56,
                    lambda p: 0.004 * step(-0.010, -0.007, rim(place(p))))

    def shard(self, x, y, z, up, down, wide, low=CORE, high=CORE_HOT, rx=0.0, rz=0.0, tris=60):
        """One six-sided crystal, pointed at both ends, reaching up and down from its middle."""
        gem = at(x, y, z, rx=rx, rz=rz)

        def shape(p):
            q = gem(p)
            side = torch.maximum(q[:, 0].abs(), q[:, 0].abs() * 0.5 + q[:, 2].abs() * 0.866)
            above, below = wide / (up * 0.62), wide / (down * 0.75)
            return torch.stack([side - wide, (side + (q[:, 1] - up) * above) / (1 + above ** 2) ** 0.5, (side - (q[:, 1] + down) * below) / (1 + below ** 2) ** 0.5], 1).amax(1)

        def paint(c):
            q = gem(c.p)
            glowing(c, low * 0.75, high, step(0.4, 0.8, noise(c.p, 22, 2)) * 0.25 + 0.40 * step(up * 0.7, -down * 0.4, q[:, 1]))
            c.glow = c.glow * (0.50 + 0.60 * (c.n @ T(0.50, 0.66, 0.56)).clamp(0, 1) + 0.35 * c.edge.clamp(min=0))[:, None]
        self.m.part("Body", "Main", shape, paint, tris)

    def gems(self, x, y, z, size, count=5, low=CORE, high=CORE_HOT):
        """A cluster growing out of the ground."""
        for k in range(count):
            turn, lean = k * 2.4 + 0.5, 0 if k == 0 else 24 + 6 * (k % 3)
            tall = size * (1.0 if k == 0 else 0.62 - 0.05 * (k % 3))
            out = 0 if k == 0 else 0.13 * size
            self.shard(x + out * cos(turn), y, z + out * sin(turn), tall, size * 0.3, size * (0.19 if k == 0 else 0.14), low, high, lean * sin(turn), -lean * cos(turn), 48)

    def post(self, x, z, low, high, radius, paint=gilt, tris=60):
        self.m.part("Body", "Main", lambda p: cylinder(p, (x, (low + high) / 2, z), (0, 1, 0), radius, (high - low) / 2, 0.004), paint, tris)

    def boulder(self, centre, radii, seed, tris=200, cuts=17, moss=1.0, clip=None):
        """A crag: an egg of living rock split off along flat faces, with moss where it lies open to the sky."""
        rng = np.random.default_rng(seed)
        ways = rng.normal(size=(cuts, 3))
        ways = np.concatenate([ways, [[0.15, 1, 0.1], [1, 0.25, 0.1], [0.9, -0.1, -0.5], [-1, 0.2, 0], [0, 0.2, 1], [0, 0.2, -1]]])
        ways /= np.linalg.norm(ways, axis=1, keepdims=True)
        far = torch.tensor(np.linalg.norm(ways * radii, axis=1) * rng.uniform(0.80, 0.98, len(ways)), dtype=torch.float32)
        ways = torch.tensor(ways, dtype=torch.float32)
        sides = lambda p: (p - T(*centre)) @ ways.T - far

        def shape(p):
            d = sides(p).amax(1)
            return smax(d, torch.maximum(p[:, 0].abs(), p[:, 2].abs()) - (clip or self.half - 0.004), 0.004)

        def paint(c):
            two = sides(c.p).topk(2, 1)
            hewn(c, SLATE * 1.05)
            c.albedo = c.albedo * (0.82 + 0.36 * torch.sin(two.indices[:, 0] * 2.7).abs())[:, None]
            c.albedo = mix(c.albedo, SLATE * 0.7 + 0.33, step(0.012, 0.003, two.values[:, 0] - two.values[:, 1] + 0.006 * noise(c.p, 40, 2)) * 0.6)
            crack = bump(noise(c.p * T(1, 0.5, 1), 11, 3) - 0.5, 0.006)
            c.albedo = c.albedo * (1 - 0.40 * crack)[:, None]
            green = step(0.42, 0.54, noise(c.p, 8, 3) + 0.25 * (c.n[:, 1] - 0.75)) * step(0.45, 0.75, c.n[:, 1]) * moss
            c.albedo = mix(c.albedo, MOSS * (0.40 + 0.95 * noise(c.p, 70, 2))[:, None], green * 0.92)
        self.m.part("Body", "Main", shape, paint, tris, lambda p: 0.007 * noise(p, 22, 3) - 0.002 * bump(noise(p * T(1, 0.5, 1), 11, 3) - 0.5, 0.010), 120)

    def crate(self, place, half, cover=False):
        """A bronze-bound chest of planks, perhaps under a cloth in the team's colour."""
        def paint(c):
            q = place(c.p)
            c.albedo = WOOD * (0.55 + 0.75 * noise(q * T(0.15, 1, 0.15), 120, 2))[:, None]
            c.albedo = c.albedo * (1 - 0.65 * step(0.0045, 0.002, (q[:, 1] % (half * 0.5) - half * 0.25).abs()))[:, None]
            c.rough = torch.full((len(q),), 0.8)
            made_of(c, FIBRE)
            second = (q.abs() / half).topk(2, 1).values[:, 1]
            over(c, step(0.78, 0.82, second), gilt)
        self.m.part("Body", "Main", lambda p: block(place(p), (half, half, half), half * 0.12), paint, 50, lambda p: 0.004 * step(0.78, 0.82, (place(p).abs() / half).topk(2, 1).values[:, 1]))
        if cover:
            sheet = lambda q: block(q - T(0, half * 0.42, 0), (half * 1.24, half * 0.78, half * 1.24), half * 0.25, bevel=0.010) - 0.006 * torch.sin(q[:, 0] * 75) * torch.sin(q[:, 2] * 75 + 1)
            self.m.part("Body", "Team", lambda p: sheet(place(p)) * 0.85, lambda c: (cloth(c, TEAM, 0), made_of(c, None), setattr(c, "albedo", TEAM * (0.62 + 0.45 * noise(c.p, 14, 3) + 0.12 * c.n[:, 1])[:, None]),
                             setattr(c, "albedo", c.albedo * (1 - 0.45 * step(0.007, 0.004, (place(c.p)[:, 0].abs() - half * 0.45).abs()))[:, None])), 90)

    def chain(self, a, b, radius=0.007):
        f = along(a, b)
        self.m.part("Body", "Main", tubes([[(*a, radius), (*b, radius)]]), steel(GUN * 1.3), 40, lambda p: 0.004 * torch.sin(f(p)[:, 1] * 260))


# --- buildings ----------------------------------------------------------------------------------

@sculpture
def dwarf_worldstone_bore(m):
    """A great crystal of Corepower hanging in a ring over a shaft, between four towers."""
    m.thrift = 1.35
    k = Works(m, 3.0, 0.4667)
    k.ground(0.045, 0.12)
    k.rock(at(0, 0.100, 0), (0.285, 0.060, 0.285), 0.060, (0.25, 0.25), 130)
    k.rock(at(0, 0.215, 0), (0.185, 0.070, 0.185), 0.055, (0.35, 0.35), 120)
    r = lambda p: length(p[:, [0, 2]])
    collar = lambda p: smax((r(p) - 0.118).abs() - 0.030, (p[:, 1] - 0.300).abs() - 0.026, 0.006)
    m.part("Body", "Main", collar, lambda c: (hewn(c), over(c, step(0.006, 0.004, ((r(c.p) - 0.118).abs() - 0.024).abs()), gilt),
                                              over(c, (c.p[:, 1] > 0.322) * step(0.016, 0.013, (r(c.p) - 0.118).abs()), lambda v: lit(v, marks(torch.atan2(v.p[:, 2], v.p[:, 0]) * 0.118, r(v.p) - 0.118, 0.034)))), 260)
    # The shaft and the light standing in it
    m.part("Body", "Main", lambda p: cylinder(p, (0, 0.298, 0), (0, 1, 0), 0.092, 0.012, 0.003), lambda c: glowing(c, CORE, CORE_HOT, step(0.075, 0.02, r(c.p))), 50)
    m.part("Body", "Main", tubes([[(0, 0.300, 0, 0.070), (0, 0.370, 0, 0.042), (0, 0.560, 0, 0.020)]], 0.02), corepower, 120, lambda p: 0.006 * torch.sin(torch.atan2(p[:, 2], p[:, 0]) * 3 + p[:, 1] * 50))
    # Four sides: a runed slab down each, painted steps, sloping buttresses
    for turn in (0, 90, 180, 270):
        side = lambda p, t=turn: spin(p, t)
        slab = lambda p, f=side: turned(f(p), (0.222, 0.165, 0), rz=33)
        k.rock(slab, (0.040, 0.180, 0.052), 0.016, tris=70)
        k.plaque(inside(slab, 0.040, 0, 0), 0.150, 0.030, 0.054)
        for z in (0.165, -0.165):
            k.painted(lambda p, f=side, z=z: turned(f(p), (0.255, 0.163, z * 0.92), rz=0), (0.026, 0.010, 0.080), 0.008, tris=44)
            foot = lambda p, f=side, z=z: turned(f(p), (0.360, 0.090, z), rz=24)
            k.rock(foot, (0.046, 0.080, 0.042), 0.018, tris=50)
            k.plaque(inside(foot, 0.046, 0.004, 0), 0.040, 0.021, 0.040, rows=1)
        # Corepower running out of the foot
        m.part("Body", "Main", lambda p, f=side: block(f(p) - T(0.385, 0.046, 0), (0.066, 0.006, 0.020), 0.003), corepower, 24)
        k.painted(lambda p, f=side: turned(f(p), (0.150, 0.262, 0.090), rz=-66), (0.036, 0.008, 0.030), 0.006, tris=36)
        k.painted(lambda p, f=side: turned(f(p), (0.150, 0.262, -0.090), rz=-66), (0.036, 0.008, 0.030), 0.006, tris=36)
    for sx in (1, -1):
        for sz in (1, -1):
            x, z = sx * 0.355, sz * 0.355
            k.rock(at(x, 0.080, z), (0.092, 0.045, 0.092), 0.030, (0.3, 0.3), 60)
            k.rock(at(x, 0.255, z), (0.066, 0.165, 0.066), 0.022, (0.10, 0.10), 80)
            k.plaque(at(x + 0.066, 0.250, z, rz=6), 0.110, 0.022, 0.040)
            k.plaque(lambda p, x=x, z=z, s=sz: turned(turned(p, (x, 0.250, z), ry=-s * 90), (0.066, 0, 0), rz=6), 0.110, 0.022, 0.040)
            k.rock(at(x, 0.430, z), (0.076, 0.022, 0.076), 0.016, tris=50)
            k.painted(at(x, 0.468, z), (0.068, 0.022, 0.068), 0.014, (0.9, 0.9), 60)
            m.part("Body", "Main", tubes([[(x, 0.480, z, 0.026), (x, 0.520, z, 0.016)], [(x, 0.530, z, 0.022), (x, 0.640, z, 0.002)]], 0.004), gilt, 70)
    # The crystal: one great spike with others clustered round it, in a ring of runes
    k.shard(0, 0.760, 0, 0.290, 0.210, 0.066, tris=90)
    for i in range(5):
        a = 2 * pi * i / 5 + 0.4
        k.shard(0.070 * cos(a), 0.720 + 0.030 * (i % 2), 0.070 * sin(a), 0.170 + 0.030 * (i * 2 % 3), 0.130, 0.040, rx=7 * sin(a), rz=-7 * cos(a), tris=64)
    hoop = lambda p: smax((r(p) - 0.232).abs() - 0.012, (p[:, 1] - 0.790).abs() - 0.024, 0.004)
    m.part("Body", "Main", hoop, lambda c: (gilt(c), over(c, step(0.017, 0.014, (c.p[:, 1] - 0.790).abs()), lambda v: lit(v, marks(torch.atan2(v.p[:, 2], v.p[:, 0]) * 0.232 / 1.1, (v.p[:, 1] - 0.790) / 0.8, 0.034)))), 560, grid=150)
    k.gems(0.415, 0.040, 0.235, 0.110, 4)
    k.gems(-0.415, 0.040, -0.245, 0.120, 4)
    k.gems(-0.235, 0.040, 0.420, 0.100, 4)
    k.gems(0.245, 0.040, -0.420, 0.100, 4)
    k.rubble([(0.43, -0.23, 0.026), (-0.42, 0.23, 0.030), (0.22, 0.43, 0.024), (-0.23, -0.42, 0.026)])


@sculpture
def dwarf_supply_cavern(m):
    """A mossy overhang of rock with the clan's stores under it."""
    m.thrift = 1.5
    k = Works(m, 2.0, 0.448)
    k.ground(0.045, 0.16)
    # The crag: a back, two arms, and a brow leaning out over the store
    k.boulder((-0.290, 0.270, 0.020), (0.190, 0.430, 0.400), 3, 260)
    k.boulder((-0.190, 0.560, -0.060), (0.260, 0.150, 0.360), 8, 260)
    k.boulder((-0.140, 0.220, -0.350), (0.230, 0.420, 0.120), 5, 180)
    k.boulder((-0.200, 0.200, 0.350), (0.200, 0.340, 0.120), 12, 180)
    k.boulder((0.110, 0.060, -0.400), (0.120, 0.110, 0.070), 21, 90)
    # Beams under the brow, a lit way in, and lanterns
    for s in (1, -1):
        k.rock(at(0.010, 0.205, s * 0.235), (0.030, 0.170, 0.030), 0.012, (0.05, 0.05), 50)
        k.plaque(at(0.041, 0.210, s * 0.235, rz=3), 0.090, 0.018, 0.036)
    k.rock(at(0.010, 0.395, 0), (0.036, 0.030, 0.290), 0.014, tris=60)
    k.plaque(at(0.047, 0.395, 0), 0.018, 0.180, 0.034, rows=1)
    k.gate(at(-0.110, 0.045, 0), 0.080, 0.260, 0.030, 0.036, 130)
    for z, y in ((-0.150, 0.270), (0.0, 0.300), (0.150, 0.270)):
        k.chain((0.062, 0.400, z), (0.062, y + 0.030, z), 0.006)
        m.part("Body", "Main", lambda p, z=z, y=y: block(p - T(0.062, y, z), (0.024, 0.032, 0.024), 0.010),
               lambda c, z=z, y=y: (gilt(c), over(c, step(0.022, 0.018, (c.p[:, 1] - y).abs()) * step(0.004, 0.007, torch.minimum((c.p[:, 0] - 0.062).abs(), (c.p[:, 2] - z).abs())), shine, HOT)), 44)
    # Stores
    for x, y, z, half, yaw, cover in ((0.300, 0.110, 0.290, 0.066, 12, True), (0.160, 0.110, 0.330, 0.062, -8, False), (0.170, 0.229, 0.325, 0.056, 20, True), (0.200, 0.102, 0.180, 0.055, 4, True),
                                      (0.375, 0.092, 0.150, 0.046, 35, False), (0.090, 0.110, -0.170, 0.064, 6, True), (0.385, 0.092, -0.385, 0.040, 15, True)):
        k.crate(at(x, y, z, ry=yaw), half, cover)
    k.rock(at(0.270, 0.085, -0.260), (0.090, 0.048, 0.105), 0.020, (-0.1, -0.1), 60)
    k.plaque(at(0.366, 0.085, -0.260, rz=-6), 0.022, 0.065, 0.036, rows=1)
    k.gems(0.270, 0.125, -0.260, 0.165, 6, EMBER * 0.75, HOT)
    k.gems(0.030, 0.045, 0.040, 0.120, 4, EMBER * 0.75, HOT)
    # The clan's plate on top, and banners
    k.painted(at(-0.200, 0.690, -0.060, rz=-8.5, rx=5.6), (0.095, 0.026, 0.115), 0.022, (0.15, 0.15), 70)
    k.banner(0.400, 0.378, 0.560, 0.045, 0.300)
    k.banner(0.130, -0.342, 0.600, 0.075, 0.330)
    k.rubble([(0.41, 0.02, 0.018), (0.36, -0.10, 0.014), (-0.10, 0.42, 0.028)])


@sculpture
def dwarf_aeroforge(m):
    """Where aircraft are forged: a launch deck between two giant anvils, metal running along it."""
    m.thrift = 1.45
    k = Works(m, 4.0, 0.4744)
    k.ground(0.040, 0.12)
    k.rock(at(0.055, 0.075, 0), (0.405, 0.040, 0.150), 0.018, (0.05, 0.05), 110)
    for s in (1, -1):
        k.painted(at(0.055, 0.116, s * 0.104), (0.385, 0.005, 0.013), 0.004, tris=44)
        lamp = lambda p, s=s: torch.stack([torch.sin((p[:, 0] - 0.055) * pi / 0.110).abs() * 0.035 - 0.009, (p[:, 2] - s * 0.126).abs() - 0.006, (p[:, 1] - 0.118).abs() - 0.009, (p[:, 0] - 0.055).abs() - 0.390], 1).amax(1) * 0.7
        m.part("Body", "Main", lamp, lambda c: shine(c, HOT), 130, grid=170)
        # A channel of molten metal between two kerbs
        m.part("Body", "Main", lambda p, s=s: block(p - T(0.030, 0.044, s * 0.186), (0.400, 0.010, 0.024), 0.003), molten, 40, lambda p: 0.004 * noise(p * T(0.2, 1, 1), 60, 2))
        k.rock(at(0.030, 0.052, s * 0.215), (0.410, 0.016, 0.010), 0.004, tris=36)
        # The anvil
        z = s * 0.345
        k.rock(at(0, 0.090, z), (0.270, 0.054, 0.118), 0.030, (0.7, 0.35), 90)
        k.rock(at(0, 0.215, z), (0.150, 0.090, 0.074), 0.026, (0.10, 0.10), 80)
        iron = lambda c: weathered(c, hexa("565a63"), 0.9, "a8acb2")
        head = lambda p, z=z: block(p - T(-0.060, 0.355, z), (0.260, 0.064, 0.116), 0.030, (-0.55, -0.25), bevel=0.006)
        m.part("Body", "Main", head, lambda c: (iron(c), over(c, step(0.012, 0.009, (c.p[:, 1] - 0.395).abs()), gilt), over(c, step(0.010, 0.007, (c.p[:, 1] - 0.306).abs()), gilt)), 150, lambda p: 0.003 * noise(p, 30, 3))
        horn = tubes([[(0.170, 0.352, z, 0.066), (0.300, 0.368, z, 0.052), (0.440, 0.398, z, 0.012)]], 0.01)
        m.part("Body", "Main", lambda p, f=horn: smax(f(p), p[:, 1] - 0.408, 0.006), lambda c: (iron(c), over(c, rings_at(c.p[:, 0], (0.235, 0.330), 0.010), gilt)), 150)
        k.painted(at(-0.075, 0.424, z), (0.235, 0.009, 0.098), 0.008, tris=60)
        for x in (0.070, -0.070):
            k.plaque(lambda p, x=x, z=z, s=s: turned(turned(p, (x, 0.215, z), ry=-s * 90), (0.074, 0, 0), rz=6), 0.066, 0.034, 0.056)
        k.plaque(at(0.151, 0.215, z, rz=6), 0.066, 0.038, 0.056)
        k.plaque(lambda p, z=z, s=s: turned(turned(p, (0, 0.092, z), ry=-s * 90), (0.106, 0, 0), rz=18), 0.022, 0.170, 0.036, rows=1)
        k.chimney("Body", -0.405, s * 0.105, 0.300, 0.540, 0.036)
        k.rock(at(0.415, 0.075, z), (0.040, 0.036, 0.070), 0.014, (0.2, 0.2), 44)
    # The forge at the head of the deck, and the drop hammer in front of it
    k.rock(at(-0.388, 0.180, 0), (0.074, 0.145, 0.185), 0.036, (0.10, 0.12), 100)
    k.painted(at(-0.385, 0.332, 0), (0.050, 0.010, 0.060), 0.008, tris=44)
    k.gate(at(-0.318, 0.045, 0), 0.082, 0.215, 0.034, 0.034, 150)
    k.rock(at(-0.215, 0.462, 0), (0.034, 0.030, 0.330), 0.012, tris=60)
    for z in (0.330, 0.110, -0.110, -0.330):
        m.part("Body", "Main", lambda p, z=z: block(p - T(-0.215, 0.462, z), (0.042, 0.038, 0.016), 0.010), gilt, 44)
    k.post(-0.215, 0, 0.370, 0.500, 0.020, steel(PLATE * 1.3))
    m.part("Body", "Main", lambda p: block(p - T(-0.215, 0.335, 0), (0.050, 0.046, 0.072), 0.018), lambda c: (gilt(c), over(c, step(0.312, 0.308, c.p[:, 1]), steel(PLATE * 1.2)), over(c, marks(c.p[:, 2] / 1.5, (c.p[:, 1] - 0.345) / 1.5, 0.034) * (c.p[:, 0] > -0.17), shine, FIRE)), 90)
    stormwing(Placed(m, lambda p: (p - T(0.150, 0.115, 0)) / 0.36, 0.36, "Body", 0.55, 1.2), bare=1)
    # Tools and stock round the edges
    k.crate(at(0.420, 0.070, 0.270, ry=20), 0.028)
    k.crate(at(-0.428, 0.072, 0.330, ry=5), 0.032, True)
    k.rubble([(-0.42, -0.33, 0.026), (0.43, -0.25, 0.018)])


@sculpture
def dwarf_skyforge_hangar(m):
    """An airship moored between two great horns of runed stone."""
    m.thrift = 1.4
    k = Works(m, 3.0, 0.4667)
    k.ground(0.045, 0.12)
    for s in (1, -1):
        k.curve(at(0, 0, 0), [(s * 0.380, 0.045, 0.080), (s * 0.386, 0.260, 0.076), (s * 0.366, 0.470, 0.070), (s * 0.295, 0.660, 0.060), (s * 0.185, 0.780, 0.046), (s * 0.090, 0.812, 0.034)], 1.55, 420, size=0.070)
        k.rock(at(0, 0.090, s * 0.370), (0.180, 0.055, 0.094), 0.028, (0.25, 0.05), 80)
        k.plaque(at(0.118, 0.265, s * 0.380), 0.130, 0.034, 0.060)
        k.plaque(lambda p, s=s: turned(turned(p, (0, 0.265, s * 0.380), ry=180), (0.118, 0, 0)), 0.130, 0.034, 0.060)
        k.painted(at(0, 0.622, s * 0.372, rx=s * 60), (0.094, 0.024, 0.084), 0.014, tris=60)
        k.painted(at(0, 0.765, s * 0.262, rx=s * 38), (0.074, 0.021, 0.056), 0.012, tris=60)
        for x in (0.300, -0.300):  # bollards the ship is tied to
            k.rock(at(x, 0.085, s * 0.330), (0.060, 0.045, 0.060), 0.018, (0.2, 0.2), 50)
            m.part("Body", "Main", tubes([[(x, 0.120, s * 0.330, 0.020), (x, 0.165, s * 0.330, 0.014)], [(x, 0.170, s * 0.330, 0.024), (x, 0.172, s * 0.330, 0.024)]], 0.004), gilt, 50)
            k.chain((x, 0.160, s * 0.330), (x * 0.80, 0.385, s * 0.070), 0.005)
        for x in (0.045, -0.045):
            k.chain((x, 0.800, s * 0.095), (x, 0.545, s * 0.050), 0.006)
    # Cradle under the keel
    for x in (0.105, -0.130):
        k.rock(at(x, 0.115, 0), (0.044, 0.080, 0.110), 0.020, (0.1, 0.25), 60)
    k.plaque(at(0.156, 0.110, 0, rz=6), 0.028, 0.060, 0.044, rows=1)
    iron_leviathan(Placed(m, lambda p: (p - T(0.0, 0.215, 0)) / 0.46, 0.46, "Body", 0.62, 1.25), gun=False)
    # Mooring tower with a gangway
    k.rock(at(-0.380, 0.210, -0.215), (0.048, 0.175, 0.048), 0.018, (0.12, 0.12), 80)
    k.plaque(at(-0.331, 0.200, -0.215, rz=7), 0.100, 0.018, 0.036)
    k.rock(at(-0.380, 0.398, -0.215), (0.052, 0.018, 0.052), 0.012, tris=44)
    m.part("Body", "Main", tubes([[(-0.380, 0.400, -0.215, 0.016), (-0.380, 0.560, -0.215, 0.014), (-0.250, 0.590, -0.080, 0.010)], [(-0.380, 0.500, -0.215, 0.009), (-0.300, 0.578, -0.132, 0.008)]], 0.004), gilt, 90)
    k.chain((-0.250, 0.588, -0.080), (-0.250, 0.500, -0.040), 0.005)
    k.crate(at(0.405, 0.085, 0.215, ry=14), 0.040, True)
    k.crate(at(0.330, 0.080, 0.190, ry=-12), 0.034)
    k.banner(0.300, -0.398, 0.470, 0.045, 0.230)
    k.banner(-0.330, 0.398, 0.470, 0.045, 0.230)
    k.crystals(-0.400, 0.045, 0.200, 0.120, 4)
    k.rubble([(0.42, -0.24, 0.026), (-0.42, 0.02, 0.028)])


@sculpture
def dwarf_forgeheart_reactor(m):
    """A heart of molten metal in a cage of steel, with pistons pumping round it."""
    m.thrift = 1.2
    k = Works(m, 3.0, 0.4667)
    k.ground(0.045, 0.22)
    r = lambda p: length(p[:, [0, 2]])
    a = lambda p: torch.atan2(p[:, 2], p[:, 0])
    joints = lambda p, n: step(0.007, 0.004, ((a(p) / (2 * pi) * n) % 1 - 0.5).abs() * r(p) * 2 * pi / n)
    for radius, low, high in ((0.355, 0.040, 0.105), (0.285, 0.095, 0.165)):
        m.part("Body", "Main", lambda p, w=radius, l=low, h=high: smax(cylinder(p, (0, (l + h) / 2, 0), (0, 1, 0), w, (h - l) / 2, 0.010), 0.215 - r(p) if w < 0.3 else r(p) * 0 - 1, 0.006),
               lambda c, w=radius: (hewn(c), setattr(c, "albedo", c.albedo * (1 - 0.6 * joints(c.p, 16))[:, None]), over(c, step(0.008, 0.005, (r(c.p) - w + 0.016).abs()) * (c.n[:, 1] > 0.5), gilt)), 260, lambda p: 0.004 * noise(p, 26, 3) - 0.004 * joints(p, 16))
    m.part("Body", "Main", lambda p: cylinder(p, (0, 0.128, 0), (0, 1, 0), 0.222, 0.014, 0.004), furnace, 70)
    # The heart
    y, big = 0.420, 0.188
    middle = T(0, y, 0)

    def heart(c):
        furnace(c)
        crust = step(0.42, 0.62, noise(c.p, 11, 3))
        c.glow = mix(c.glow * 1.05, hexa("d8400c") * (0.55 + 0.6 * noise(c.p, 40, 2))[:, None], crust * 0.55)
        c.glow = mix(c.glow, HOT.expand(len(c.p), 3), step(0.25, 0.9, c.n[:, 1]) * 0.35)
    m.part("Body", "Main", lambda p: length(p - middle) - big, heart, 420, lambda p: 0.007 * noise(p, 20, 3))
    # Its cage: ribs from the basin to a crown
    ribs = 8
    aside = lambda p: ((a(p) / (2 * pi) * ribs) % 1 - 0.5).abs() * 2 * pi / ribs * r(p)
    shell = lambda p: length(p - middle)
    cage = lambda p: smax(smax((shell(p) - 0.232).abs() - 0.021, aside(p) - 0.017, 0.006), 0.110 - p[:, 1], 0.004)
    m.part("Body", "Main", cage, lambda c: (weathered(c, DARK * 1.35, 0.7, "9aa0a6"), over(c, step(0.246, 0.249, shell(c.p)) * step(0.010, 0.007, aside(c.p)), gilt)), 1000, grid=150)
    m.part("Body", "Team", lambda p: smax((shell(p) - 0.248).abs() - 0.022, 0.628 - p[:, 1], 0.004), lambda c: (weathered(c, TEAM * 0.9, 1.0, "9a9a9a"), over(c, joints(c.p, 8), weathered, TEAM * 0.4)), 190)
    m.part("Body", "Main", lambda p: smax((r(p) - 0.140).abs() - 0.014, (p[:, 1] - 0.622).abs() - 0.016, 0.004), gilt, 170)
    m.part("Body", "Main", tubes([[(0, 0.670, 0, 0.040), (0, 0.710, 0, 0.026)], [(0, 0.720, 0, 0.034), (0, 0.800, 0, 0.003)]], 0.006), gilt, 90)
    # Rings of runes
    for out, half, tilt, tris in ((0.290, 0.020, 0, 640), (0.340, 0.016, 24, 640)):
        turn = lambda p, t=tilt: turned(p, (0, y, 0), rz=t)
        flat = lambda q: length(q[:, [0, 2]])

        def paint(c, turn=turn, out=out, half=half):
            q = turn(c.p)
            gilt(c)
            over(c, step(half * 0.70, half * 0.58, (flat(q) - out).abs()) + (flat(q) > out) * step(0.011, 0.009, q[:, 1].abs()), lambda v: lit(v, marks(torch.atan2(turn(v.p)[:, 2], turn(v.p)[:, 0]) * out / 1.1, (flat(turn(v.p)) - out) / half * 0.028, 0.034)))
        m.part("Body", "Main", lambda p, f=turn, o=out, h=half: smax((flat(f(p)) - o).abs() - h, f(p)[:, 1].abs() - 0.014, 0.004), paint, tris, grid=160)
    # Pistons at the corners, piped to the basin
    for turn in (45, 135, 225, 315):
        f = lambda p, t=turn: spin(p, t) - T(0.470, 0, 0)
        d = lambda p, f=f: length(f(p)[:, [0, 2]])
        k.rock(inside(f, 0.0, 0.085, 0), (0.078, 0.050, 0.092), 0.026, (0.2, 0.2), 70)
        m.part("Body", "Main", lambda p, d=d: smax(d(p) - 0.062 - 0.008 * rings_at(p[:, 1], (0.150, 0.250, 0.345), 0.016), (p[:, 1] - 0.240).abs() - 0.122, 0.005), lambda c, f=f: (gilt(c), over(c, rings_at(c.p[:, 1], (0.150, 0.250, 0.345), 0.016), steel(DARK * 1.4)),
               over(c, step(0.018, 0.014, (c.p[:, 1] - 0.200).abs()), lambda v: lit(v, marks(torch.atan2(f(v.p)[:, 2], f(v.p)[:, 0]) * 0.062, v.p[:, 1] - 0.200, 0.034)))), 230)
        m.part("Body", "Main", lambda p, d=d: smax(d(p) - 0.032, (p[:, 1] - 0.430).abs() - 0.090, 0.004), steel(hexa("8a929c"), 0.4), 70)
        m.part("Body", "Main", lambda p, f=f: block(f(p) - T(0, 0.530, 0), (0.062, 0.034, 0.062), 0.022), gilt, 70)
        k.painted(inside(f, 0, 0.572, 0), (0.054, 0.012, 0.054), 0.014, (0.4, 0.4), 50)
        way = lambda x, h, t=turn * pi / 180: (x * cos(t), h, -x * sin(t))
        m.part("Body", "Main", tubes([[(*way(0.440, 0.215), 0.027), (*way(0.360, 0.225), 0.027), (*way(0.300, 0.180), 0.027), (*way(0.262, 0.130), 0.027)]], 0.01), lambda c: (gilt(c), over(c, step(0.3, 0.7, torch.sin(r(c.p) * 150)), steel(DARK * 1.5))), 110)
    # Channels to the four sides, between painted steps
    for turn in (0, 90, 180, 270):
        f = lambda p, t=turn: spin(p, t)
        m.part("Body", "Main", lambda p, f=f: block(f(p) - T(0.408, 0.046, 0), (0.058, 0.010, 0.026), 0.003), lambda c: molten(c, (1, 1, 1)), 30)
        for z in (0.037, -0.037):
            k.rock(lambda p, f=f, z=z: f(p) - T(0.410, 0.055, z), (0.054, 0.020, 0.010), 0.005, tris=36)
        k.rock(lambda p, f=f: f(p) - T(0.330, 0.110, 0), (0.040, 0.068, 0.062), 0.018, (0.2, 0.1), 60)
        k.plaque(lambda p, f=f: turned(f(p), (0.371, 0.115, 0), rz=11), 0.044, 0.040, 0.060, rows=1)
        for yaw in (24, -24):
            k.painted(lambda p, f=f, w=yaw: turned(spin(f(p), w), (0.322, 0.109, 0)), (0.026, 0.008, 0.066), 0.010, tris=44)


# --- workers ------------------------------------------------------------------------------------

def wheel(m, name, x, z, radius, half, tris=210):
    """A thick black tyre with square lugs on a golden hub."""
    m.node(name, (x, radius, z))
    out = lambda p: length(p[:, :2] - T(x, radius))
    turn = lambda p: torch.atan2(p[:, 1] - radius, p[:, 0] - x)
    away = lambda p: (p[:, 2] - z).abs()
    lugs = lambda p: step(-0.25, 0.25, torch.sin(turn(p) * 14 + 3.1416 * (p[:, 2] > z))) * step(radius * 0.76, radius * 0.80, out(p))
    m.part(name, "Main", lambda p: smax(smax(out(p) - radius, away(p) - half, radius * 0.12), (radius * 0.58 - out(p)).minimum(away(p) - half * 0.6), 0.005),
           lambda c: (weathered(c, hexa("30323a"), 0.5, "70747c"), setattr(c, "albedo", c.albedo * (0.60 + 0.60 * lugs(c.p))[:, None])), tris, lambda p: 0.060 * radius * (lugs(p) - 1), 120)

    def hub(c):
        d = out(c.p) / radius
        gilt(c)
        over(c, step(0.44, 0.42, d) * step(0.24, 0.26, d), weathered, DARK)
        over(c, step(0.5, 0.7, torch.cos(turn(c.p) * 6)) * step(0.46, 0.44, d) * step(0.22, 0.24, d), gilt)
        over(c, step(0.15, 0.13, d), shine, FIRE)
    m.part(name, "Main", lambda p: cylinder(p, (x, radius, z), (0, 0, 1), radius * 0.62, half * 0.92, radius * 0.06), hub, round(tris * 0.4),
           lambda p: radius * (0.05 * step(0.24, 0.22, out(p) / radius) - 0.05 * step(0.44, 0.42, out(p) / radius) * (1 - step(0.5, 0.7, torch.cos(turn(p) * 6)))))


def pane(u, v, a, b):
    return step(0.004, 0.0, torch.maximum(u.abs() - a, v.abs() - b))


@sculpture
def dwarf_ore_mule(m):
    """A six-wheeled armoured lorry with a long open bed."""
    m.thrift = 1.25
    d = Engine(m)
    radius = 0.158
    m.node("Body", (0, 0.22, 0))
    for side, s in (("L", -1), ("R", 1)):
        for name, x in ((f"Wheel_F{side}", 0.415), (f"Wheel_B{side}", -0.120), (f"Wheel_B{side}2", -0.490)):
            wheel(m, name, x, s * 0.365, radius, 0.074)
            m.part("Body", "Main", lambda p, x=x, s=s: cylinder(p, (x, radius, s * 0.225), (0, 0, 1), 0.036, 0.085, 0.006), steel(DARK * 1.2), 30)
        # Mudguard over the front wheel, with room to steer

        def arch(p, s=s):
            u, v = (p[:, 0] - 0.415).abs(), p[:, 1] - radius
            ring = torch.maximum(torch.maximum(u, v), (u + v) * 0.7071)
            return smax(smax((ring - 0.222).abs() - 0.020, (p[:, 2] * s - 0.362).abs() - 0.096, 0.006), 0.190 - p[:, 1], 0.004)
        m.part("Body", "Main", arch, lambda c, s=s: (weathered(c, PLATE * 1.15, 0.6, "9aa0a6"), over(c, step(0.440, 0.444, c.p[:, 2] * s), gilt)), 130)
        d.inlay("Body", arch, lambda p, s=s: torch.stack([(p[:, 0] - 0.415).abs() - 0.150, (p[:, 2] * s - 0.360).abs() - 0.058, 0.300 - p[:, 1]], 1).amax(1), 70)
    d.slab("Body", at(-0.040, 0.245, 0), (0.600, 0.070, 0.215), 0.026, colour=DARK, trim=0, tris=70)
    # Nose and cab
    d.slab("Body", at(0.545, 0.330, 0), (0.105, 0.110, 0.240), 0.036, (0.15, 0.05), tris=90)
    cab = at(0.350, 0.560, 0)

    def windows(q):
        sides = pane(q[:, 0] - 0.005, q[:, 1] - 0.030, 0.085, 0.062) * (q[:, 2].abs() > 0.14) * (1 - 0.9 * step(0.007, 0.004, (q[:, 0] - 0.030).abs()))
        return torch.maximum(sides, pane(q[:, 2], q[:, 1] - 0.060, 0.120, 0.034) * (q[:, 0] < -0.10))
    d.slab("Body", cab, (0.185, 0.170, 0.232), 0.040, (0.16, 0.16), tris=150, lamp=windows, density=1.2)
    glass = at(0.535, 0.525, 0, rz=30)
    d.slab("Body", glass, (0.045, 0.150, 0.195), 0.026, (0, 0.12), tris=100, density=1.2, lamp=lambda q: pane(q[:, 2], q[:, 1] + 0.004, 0.150, 0.108) * (q[:, 0] > 0.02) * (1 - 0.9 * step(0.008, 0.005, q[:, 2].abs())))
    d.slab("Body", at(0.330, 0.738, 0), (0.165, 0.022, 0.205), 0.020, (0.3, 0.3), tris=60, team=("+y",))
    d.slab("Body", at(0.330, 0.766, 0), (0.050, 0.014, 0.060), 0.012, tris=40, colour=GILT, trim=0, lamp=lambda q: pane(q[:, 0], q[:, 2], 0.030, 0.038) * (q[:, 1] > 0))
    for s in (1, -1):
        d.slab("Body", at(0.330, 0.400, s * 0.236), (0.100, 0.060, 0.014), 0.018, tris=44, team=("+z" if s > 0 else "-z",))
        m.part("Body", "Main", lambda p, s=s: cylinder(p, (0.135, 0.690, s * 0.175), (0, 1, 0), 0.028, 0.170, 0.004), lambda c, s=s: (steel(DARK * 1.4)(c), over(c, rings_at(c.p[:, 1], (0.845, 0.700), 0.016), gilt),
               over(c, step(0.019, 0.016, length(c.p[:, [0, 2]] - T(0.135, s * 0.175))) * (c.p[:, 1] > 0.85), shine, FIRE)), 60)
    # Bumper with lamps
    m.part("Body", "Main", lambda p: block(p - T(0.655, 0.225, 0), (0.030, 0.044, 0.250), 0.018), gilt, 60)
    for s in (1, -1):
        m.part("Body", "Main", lambda p, s=s: block(p - T(0.682, 0.232, s * 0.175), (0.012, 0.024, 0.046), 0.008), lambda c: shine(c, HOT), 30)
    # The bed
    ribs = lambda q: step(0.2, 0.5, torch.sin(q[:, 0] * 75)) * (q[:, 1] > 0) * (q[:, 2].abs() < 0.27)
    m.part("Body", "Main", lambda p: block(p - T(-0.290, 0.385, 0), (0.375, 0.040, 0.310), 0.018), lambda c: (weathered(c, DARK * 1.25, 1.0, "9aa0a6"), setattr(c, "albedo", c.albedo * (0.7 + 0.5 * ribs(c.p - T(-0.290, 0.385, 0)))[:, None])), 70, lambda p: 0.006 * ribs(p - T(-0.290, 0.385, 0)))
    signs = lambda q: marks(q[:, 0], q[:, 1], 0.062) * (q[:, 0].abs() < 0.20)
    for s in (1, -1):
        wall = at(-0.290, 0.490, s * 0.335, rx=s * 10)
        d.slab("Body", wall, (0.385, 0.095, 0.020), 0.018, tris=80, lamp=lambda q, s=s: signs(q) * (q[:, 2] * s > 0))
        rail = at(-0.290, 0.592, s * 0.355)
        d.slab("Body", rail, (0.392, 0.018, 0.038), 0.012, tris=60, team=("+y",))
        for x in (0.040, -0.290, -0.620):
            m.part("Body", "Main", lambda p, x=x, s=s: block(turned(p, (x, 0.490, s * 0.358), rx=s * 10), (0.022, 0.100, 0.016), 0.010), gilt, 36)
    d.slab("Body", at(-0.664, 0.485, 0), (0.018, 0.090, 0.315), 0.016, tris=60, team=("-x",))
    d.slab("Body", at(0.086, 0.520, 0), (0.022, 0.130, 0.300), 0.018, tris=60)
    for s in (1, -1):
        m.part("Body", "Main", lambda p, s=s: block(p - T(-0.660, 0.330, s * 0.200), (0.010, 0.020, 0.034), 0.006), lambda c: shine(c, hexa("ff4a1e"), 0.8), 24)
    m.node("Bed", (-0.290, 0.430, 0))


@sculpture
def dwarf_build_rig(m):
    """A hut of stone and steel on four splayed legs, with a crane that carries a frame of light."""
    m.thrift = 1.25
    d = Engine(m)
    m.node("Body", (0, 0.38, 0))
    for front, sx in (("F", 1), ("B", -1)):
        for side, sz in (("L", -1), ("R", 1)):
            wheel(m, f"Wheel_{front}{side}", sx * 0.450, sz * 0.450, 0.082, 0.036, 150)
            hip, knee, foot = (sx * 0.150, 0.350, sz * 0.150), (sx * 0.345, 0.430, sz * 0.345), (sx * 0.440, 0.190, sz * 0.440)
            out = (sx * 0.7, 0.7, sz * 0.7)
            d.joint("Body", hip, knee, 0.044, 0.040, 40)
            thigh = along(knee, (sx * 0.190, 0.366, sz * 0.190), (0, 1, 0))
            d.slab("Body", thigh, (0.048, 0.110, 0.054), 0.020, colour=YELLOW, team=("+x",), tris=70)
            shin = along((sx * 0.352, 0.450, sz * 0.352), foot, out)
            d.slab("Body", shin, (0.042, 0.130, 0.056), 0.020, (-0.08, -0.08), colour=YELLOW, tris=80)
            # Fork over the wheel
            d.slab("Body", at(sx * 0.450, 0.186, sz * 0.450), (0.070, 0.020, 0.068), 0.014, (0.5, 0.3), colour=PLATE, trim=0.008, tris=44)
            for z in (0.054, -0.054):
                d.slab("Body", at(sx * 0.450, 0.128, sz * 0.450 + z), (0.026, 0.060, 0.010), 0.008, colour=PLATE * 0.9, trim=0, tris=30)
    # The hut: a stone foot, steel walls with tall windows, a lid and a hatch
    m.part("Body", "Main", lambda p: block(p - T(0, 0.335, 0), (0.225, 0.070, 0.225), 0.110, bevel=0.006), lambda c: (hewn(c, hexa("77736f")), over(c, step(0.008, 0.005, (c.p[:, 1] - 0.385).abs()), gilt)), 90, lambda p: 0.006 * noise(p, 24, 3))

    def windows(q):
        tall = lambda u: pane(u.abs() - 0.044, q[:, 1] + 0.008, 0.026, 0.092)
        return torch.maximum(tall(q[:, 2]) * (q[:, 0].abs() > 0.12), tall(q[:, 0]) * (q[:, 2].abs() > 0.12))

    def eight(p, y, wide, high, lean):
        """How far outside an eight-sided block that narrows upwards: its sides, and its ends."""
        q = p - T(0, y, 0)
        x, z = q[:, 0].abs(), q[:, 2].abs()
        return torch.maximum(torch.maximum(x, z), (x + z) * 0.7071 * 1.03) + lean * q[:, 1] - wide, q[:, 1].abs() - high
    walls = lambda p: smax(*eight(p, 0.540, 0.200, 0.150, 0.20), 0.010)
    corners = lambda p: step(0.012, 0.008, (torch.maximum(p[:, 0].abs(), p[:, 2].abs()) - (p[:, 0].abs() + p[:, 2].abs()) * 0.7284).abs())
    m.part("Body", "Main", walls, lambda c: (weathered(c, PLATE * 1.35, 0.6, "9aa0a6"), over(c, torch.maximum(corners(c.p), rings_at(c.p[:, 1], (0.405, 0.678), 0.014)), gilt), over(c, windows(c.p - T(0, 0.540, 0)), shine, FIRE)), 220,
           lambda p: 0.004 * corners(p) - 0.006 * windows(p - T(0, 0.540, 0)), density=1.2)
    lid = lambda p: smax(*eight(p, 0.706, 0.192, 0.022, 0.5), 0.008)
    m.part("Body", "Main", lid, gilt, 80)
    d.inlay("Body", lid, lambda p: torch.maximum(eight(p, 0.706, 0.160, 1, 0)[0], 0.712 - p[:, 1]), 60)
    d.hub("Body", (-0.105, 0.722, 0.080), 0.050, 0.014, (0, 1, 0), 60)
    # Mast and crane
    d.slab("Body", at(0.215, 0.620, 0), (0.046, 0.270, 0.066), 0.022, colour=YELLOW, tris=80)
    d.slab("Body", at(0.215, 0.380, 0), (0.062, 0.050, 0.084), 0.020, colour=PLATE, tris=50)
    shoulder, elbow, wrist = (0.215, 0.920, 0), (0.690, 1.210, 0), (0.760, 0.965, 0)
    m.node("Arm", shoulder)
    m.node("Fore", elbow, "Arm")
    m.node("Tool", wrist, "Fore")
    d.hub("Arm", shoulder, 0.078, 0.072, tris=110)
    boom = along(elbow, shoulder, (0, 1, 0))
    d.slab("Arm", boom, (0.040, 0.250, 0.042), 0.016, (0.05, 0.05), colour=YELLOW, team=("+x",), tris=90)
    for z in (0.050, -0.050):  # lattice cheeks
        d.slab("Arm", inside(boom, -0.036, -0.030, z), (0.016, 0.190, 0.010), 0.008, colour=DARK * 1.3, trim=0, tris=36)
    m.part("Arm", "Main", tubes([[(0.690, 1.280, 0, 0.007), (0.300, 1.045, 0, 0.007), (0.070, 0.838, 0, 0.007)]]), steel(GUN * 1.4), 60)
    d.hub("Fore", elbow, 0.066, 0.062, tris=100)
    fore = along(elbow, wrist)
    d.slab("Fore", fore, (0.030, 0.110, 0.032), 0.012, colour=YELLOW, tris=60)
    d.hub("Tool", wrist, 0.034, 0.040, tris=60)
    m.part("Tool", "Main", tubes([[(0.760, 0.945, 0, 0.016), (0.760, 0.890, 0, 0.016), (0.790, 0.862, 0, 0.014), (0.760, 0.838, 0, 0.012), (0.735, 0.855, 0, 0.006)]], 0.003), gilt, 80)
    # The frame of light
    half, y = 0.122, 0.600
    corner = lambda p: p - T(0.760, y, 0)

    def frame(p):
        q = corner(p).abs() - half
        two = q.topk(2, 1).values
        return torch.maximum(q.amax(1) - 0.009, -two[:, 1] - 0.009) * 0.8
    m.part("Tool", "Main", frame, lambda c: glowing(c, FIRE, HOT, step(0.012, 0.004, corner(c.p).abs().sub(half).abs().amax(1)) * 0.5 + 0.35), 330, grid=120)
    m.part("Tool", "Main", tubes([[(0.760, 0.842, 0, 0.005), (0.760 + sx * half, y + half, sz * half, 0.005)] for sx in (1, -1) for sz in (1, -1)]), lambda c: gilt(c), 70)
    # Winch behind the crane
    m.node("Winch", (0.040, 0.790, 0))
    drum = lambda p, r, w: cylinder(p, (0.040, 0.790, 0), (0, 0, 1), r, w, 0.004)
    m.part("Winch", "Main", lambda p: torch.minimum(drum(p, 0.038, 0.076), torch.maximum(drum(p, 0.056, 0.084), 0.066 - p[:, 2].abs())), lambda c: (steel(DARK * 1.4)(c), over(c, step(0.064, 0.068, c.p[:, 2].abs()), gilt)), 110,
           lambda p: 0.004 * torch.sin(p[:, 2] * 330) * (p[:, 2].abs() < 0.064))
    for s in (1, -1):
        d.slab("Body", at(0.040, 0.750, s * 0.100), (0.042, 0.052, 0.011), 0.010, tris=36, trim=0.008)


# --- aircraft -----------------------------------------------------------------------------------

def thrust(m, widths):
    """Tells the game how wide the flames of the jets are, by the scale of their empty nodes."""
    if not isinstance(m, Sculpture):
        return
    save = m.save

    def saved(path):
        save(path)
        data = path.read_bytes()
        long = struct.unpack("<I", data[12:16])[0]
        doc = json.loads(data[20:20 + long])
        for node in doc["nodes"]:
            if node["name"] in widths:
                node["scale"] = [widths[node["name"]]] * 3
        text = json.dumps(doc, separators=(",", ":")).encode()
        text += b" " * (-len(text) % 4)
        rest = data[20 + long:]
        path.write_bytes(struct.pack("<4sII", b"glTF", 2, 20 + len(text) + len(rest)) + struct.pack("<I4s", len(text), b"JSON") + text + rest)
    m.save = saved


def coil(m, node, centre, axis, long, core, out, count, tris=200):
    """Copper windings round a core that crackles with blue light."""
    axis_, middle = T(*axis), T(*centre)
    run = lambda p: (p - middle) @ axis_
    away = lambda p: length(p - middle - run(p)[:, None] * axis_)
    wind = lambda p: step(-0.15, 0.35, torch.cos(run(p) / long * pi * count)) * (run(p).abs() < long * 0.98)

    def paint(c):
        w = wind(c.p)
        glowing(c, ICE, hexa("dff4ff"), step(0.45, 0.7, noise(c.p, 45, 2)))
        over(c, w, weathered, hexa("c8682a"), 0.4, "7a4a1c")
    m.part(node, "Main", lambda p: smax(away(p) - core - (out - core) * wind(p), run(p).abs() - long, 0.004) * 0.6, paint, tris, None, 130)


def stormwing(m, bare=0):
    """bare is the side, 1 or -1, whose wing is still nothing but ribs."""
    d = Engine(m)
    m.node("Body", (-0.05, 0.27, 0))
    d.slab("Body", at(-0.090, 0.270, 0), (0.350, 0.130, 0.175), 0.060, (0.05, 0.12), tris=170)
    d.slab("Body", at(-0.060, 0.120, 0), (0.270, 0.045, 0.110), 0.026, (-0.4, -0.2), colour=DARK * 1.2, trim=0, tris=60)
    # The hammer
    d.slab("Body", at(0.285, 0.265, 0), (0.060, 0.090, 0.110), 0.026, colour=DARK * 1.2, tris=60, lamp=lambda q: marks(q[:, 2] + 0.017, q[:, 0], 0.040) * (q[:, 1] > 0.06))
    d.slab("Body", at(0.415, 0.265, 0), (0.085, 0.128, 0.225), 0.034, colour=YELLOW * 0.85, team=("+y",), tris=130, trim=0.020)
    d.slab("Body", at(0.510, 0.265, 0), (0.030, 0.100, 0.190), 0.022, (0.10, 0.05), colour=hexa("98a2ae"), trim=0, tris=80, lamp=lambda q: marks(q[:, 2] / 2.2 + 0.017, q[:, 1] / 2.2, 0.034) * (q[:, 0] > 0.015))
    # Cockpit and spine
    d.slab("Body", at(0.105, 0.410, 0, rz=-5), (0.130, 0.056, 0.092), 0.026, (0.75, 0.40), tris=100, density=1.3,
           lamp=lambda q: torch.maximum(pane(q[:, 2], q[:, 1], 0.052, 0.030) * (q[:, 0] > 0.07), pane(q[:, 0] - 0.010, q[:, 1], 0.060, 0.026) * (q[:, 2].abs() > 0.055)))
    d.slab("Body", at(-0.215, 0.410, 0), (0.170, 0.030, 0.075), 0.022, (0.4, 0.3), team=("+y",), tris=70)
    for s in (1, -1):
        # Engines, tail fins and skids
        pipe = T(0, 0.285, s * 0.135)
        r = lambda p, a=pipe: length((p - a)[:, 1:])
        m.part("Body", "Main", lambda p, r=r: smax(smax(r(p) - 0.098 + 0.10 * (-0.50 - p[:, 0]).clamp(min=0), (p[:, 0] + 0.430).abs() - 0.140, 0.008), -smax(r(p) - 0.070, p[:, 0] + 0.500, 0.004), 0.004),
               lambda c, r=r: (weathered(c, DARK * 1.4, 0.7, "9aa0a6"), over(c, rings_at(c.p[:, 0], (-0.555, -0.400), 0.018), gilt), over(c, step(0.072, 0.068, r(c.p)) * (c.p[:, 0] < -0.49), lambda v: glowing(v, FIRE, HOT, step(0.05, 0.0, r(v.p))))), 170)
        d.slab("Body", at(-0.420, 0.450, s * 0.150, rx=s * 20, rz=12), (0.095, 0.110, 0.017), 0.030, (0.25, 0), team=("+z", "-z"), tris=90)
        m.part("Body", "Main", tubes([[(0.200, 0.040, s * 0.130, 0.014), (0.150, 0.014, s * 0.130, 0.014), (-0.250, 0.014, s * 0.130, 0.014)], [(0.080, 0.014, s * 0.130, 0.012), (0.060, 0.120, s * 0.080, 0.012)], [(-0.180, 0.014, s * 0.130, 0.012), (-0.160, 0.120, s * 0.080, 0.012)]], 0.004), gilt, 90)
        # The wing, swept back
        name = "WingR" if s > 0 else "WingL"
        m.node(name, (-0.080, 0.285, s * 0.165))
        swept = lambda p, s=s: turned(p + T(0.30, 0, 0) * ((p[:, 2] * s - 0.165).clamp(min=0))[:, None], (-0.080, 0.285, s * 0.165), rx=s * 4)
        m.part(name, "Main", tubes([[(-0.080, 0.285, s * 0.140, 0.060), (-0.095, 0.283, s * 0.210, 0.056)]]), steel(DARK * 1.2), 50)
        if s == bare:
            tip = lambda x, z, s=s: (x - 0.30 * z, 0.285 - 0.07 * z, s * (0.165 + z))
            bones = [[(*tip(x, 0.02), 0.013), (*tip(x * 0.85 - 0.01, 0.45), 0.010)] for x in (0.080, -0.080, -0.230)]
            bones += [[(*tip(0.095, z), 0.012), (*tip(-0.245, z), 0.012)] for z in (0.05, 0.16, 0.27, 0.38, 0.45)]
            m.part(name, "Main", tubes(bones, 0.003), lambda c: (gilt(c), over(c, step(0.56, 0.66, noise(c.p, 9, 2)), lambda v: glowing(v, FIRE, HOT, torch.full((len(v.p),), 0.3)))), 420, grid=170)
            continue
        shape = d.slab(name, inside(swept, 0, 0, s * 0.255), (0.180, 0.042, 0.225), 0.032, (0.6, 0.3), tris=170, trim=0.018)
        for x in (0.085, -0.085):
            d.inlay(name, shape, lambda p, x=x, f=swept, s=s: torch.stack([(f(p)[:, 0] - x).abs() - 0.062, (f(p)[:, 2] * s - 0.375).abs() - 0.075, -f(p)[:, 1]], 1).amax(1), 60)
            d.inlay(name, shape, lambda p, x=x, f=swept, s=s: torch.stack([(f(p)[:, 0] - x).abs() - 0.062, (f(p)[:, 2] * s - 0.080).abs() - 0.045, -f(p)[:, 1]], 1).amax(1), 50)
        # A standing coil on it, and a great one along its tip
        x = -0.080 - 0.30 * 0.205
        d.hub(name, (x, 0.325, s * 0.370), 0.070, 0.016, (0, 1, 0), 60)
        coil(m, name, (x, 0.380, s * 0.370), (0, 1, 0), 0.050, 0.030, 0.056, 3, 210)
        m.part(name, "Main", lambda p, x=x, s=s: length(p - T(x, 0.446, s * 0.370)) - 0.030, lambda c: glowing(c, ICE, hexa("e8f8ff"), torch.full((len(c.p),), 0.5)), 60)
        x, y, z = -0.200, 0.262, s * 0.690
        coil(m, name, (x, y, z), (1, 0, 0), 0.130, 0.050, 0.082, 5, 430)
        for e, r0 in ((0.155, 0.070), (-0.155, 0.076)):
            m.part(name, "Main", lambda p, e=e, r0=r0, x=x, y=y, z=z: cylinder(p, (x + e, y, z), (1, 0, 0), r0, 0.028, 0.012), lambda c: (weathered(c, PLATE * 1.2, 0.6, "9aa0a6"), over(c, step(0.010, 0.007, ((c.p[:, 0] - x).abs() - 0.158).abs()), gilt)), 80)
        m.part(name, "Main", tubes([[(x + 0.170, y, z, 0.034), (x + 0.250, y, z, 0.010)]], 0.004), lambda c: glowing(c, ICE, hexa("e8f8ff"), step(0.0, 0.05, c.p[:, 0])), 60)
        n = 2 if s > 0 else 1
        m.node(f"Muzzle_{n}", (x + 0.255, y, z))
        m.node(f"Jet_{n}", (-0.555, 0.285, s * 0.135))


@sculpture
def dwarf_stormwing(m):
    """A stubby armoured fighter with a hammer for a nose and lightning in its coils."""
    m.bounds = (-0.75, -0.10, -0.95), (0.75, 0.80, 0.95)
    m.scale = 2.05, 2.05, 2.05
    m.reach = 1.8
    m.thrift = 1.3
    stormwing(m)
    thrust(m, {"Jet_1": 0.28, "Jet_2": 0.28})


def iron_leviathan(m, gun=True):
    d = Engine(m)
    y = 0.470
    m.node("Body", (0, y, 0))
    wide = lambda x: 0.258 * (1 - (x.abs() / 0.945).clamp(max=1.2) ** 2.3)

    def around(p):
        """Distance from the hull's axis, a little eight-sided."""
        v, w = (p[:, 1] - y).abs(), p[:, 2].abs()
        return 0.55 * torch.maximum(torch.maximum(v, w), (v + w) * 0.7071) + 0.45 * length(p[:, 1:] - T(y, 0))
    hull = lambda p: (around(p) - wide(p[:, 0])) * 0.85
    bands = (-0.720, -0.480, -0.240, 0.0, 0.240, 0.480, 0.720)
    seams = lambda p: step(0.004, 0.002, torch.minimum((p[:, 1] - y).abs(), ((p[:, 1] - y).abs() - p[:, 2].abs() * 0.95).abs() * 0.7)) + step(0.004, 0.002, ((p[:, 0] % 0.120) - 0.060).abs())
    runes = lambda p: step(0.040, 0.037, (p[:, 1] - y - 0.052).abs()) * step(0.092, 0.089, ((p[:, 0] % 0.240) - 0.120).abs()) * (p[:, 0].abs() < 0.700) * (p[:, 2].abs() > 0.06)

    def paint(c):
        weathered(c, PLATE * 1.10, 0.8, "9aa0a6")
        c.albedo = c.albedo * (1 - 0.6 * seams(c.p).clamp(max=1))[:, None]
        over(c, runes(c.p), lambda v: lit(v, marks(v.p[:, 0] / 1.7, (v.p[:, 1] - y - 0.052) / 1.7, 0.034)))
    m.part("Body", "Main", hull, paint, 760, lambda p: -0.004 * seams(p).clamp(max=1) - 0.004 * runes(p), 150)
    m.part("Body", "Main", lambda p: smax(hull(p) - 0.013, torch.stack([(p[:, 0] - x).abs() for x in bands], 1).amin(1) - 0.017, 0.004), gilt, 700, grid=170)
    # Armour laid over its back, in the team's colour
    for x in (-0.600, -0.360, -0.120, 0.120, 0.360, 0.600):
        d.inlay("Body", hull, lambda p, x=x: torch.stack([(p[:, 0] - x).abs() - 0.084, p[:, 2].abs() - 0.105, y + 0.020 - p[:, 1]], 1).amax(1), 70, 0.011)
    # Ram on the bow, bridge on the back
    m.part("Body", "Main", lambda p: smax(hull(p) - 0.016, 0.800 - p[:, 0], 0.006), lambda c: (gilt(c), over(c, step(0.010, 0.007, (c.p[:, 0] - 0.835).abs()), weathered, DARK)), 90)
    d.slab("Body", at(0.240, y + 0.262, 0), (0.105, 0.036, 0.062), 0.020, (0.7, 0.4), tris=90, lamp=lambda q: torch.maximum(pane(q[:, 2], q[:, 1], 0.040, 0.014) * (q[:, 0] > 0.05), pane(q[:, 0], q[:, 1], 0.070, 0.014) * (q[:, 2].abs() > 0.04)))
    # Gondola with lit windows
    slits = lambda q: pane(q[:, 1] - 0.006, q[:, 0] * 0, 0.022, 1) * step(-0.1, 0.2, torch.sin(q[:, 0] * 95)) * (q[:, 0].abs() < 0.17) * (q[:, 2].abs() > 0.06)
    d.slab("Body", at(-0.390, 0.215, 0), (0.200, 0.062, 0.088), 0.026, (0.35, 0.15), tris=110, lamp=lambda q: torch.maximum(slits(q), pane(q[:, 2], q[:, 1] - 0.006, 0.056, 0.022) * (q[:, 0] > 0.15)))
    # Fins
    for turn in (0, 90, 180, 270):
        blade = lambda p, t=turn: turned(turned(p, (0, y, 0), rx=t), (-0.790, 0.160, 0), rz=-24)
        d.slab("Body", blade, (0.105, 0.120, 0.015), 0.034, (0.35, 0), team=("+z", "-z"), tris=90)
    # Propellers on outriggers
    for n, s in ((1, -1), (2, 1)):
        x, z = -0.440, s * 0.355
        d.slab("Body", at(x, y - 0.020, s * 0.265), (0.060, 0.020, 0.085), 0.012, trim=0.010, tris=50)
        m.part("Body", "Main", tubes([[(x + 0.130, y - 0.020, z, 0.018), (x + 0.070, y - 0.020, z, 0.054), (x - 0.100, y - 0.020, z, 0.050)]], 0.01), lambda c: (weathered(c, PLATE * 1.1, 0.6, "9aa0a6"), over(c, rings_at(c.p[:, 0], (-0.360, -0.520), 0.014), gilt)), 130)
        hub = (x - 0.165, y - 0.020, z)
        m.node(f"Prop_{n}", hub)
        q = lambda p, h=hub: p - T(*h)

        def blades(p, q=q, s=s):
            v = q(p)
            r = length(v[:, 1:])
            a = ((torch.atan2(v[:, 2], v[:, 1]) / (pi / 2)) % 1 - 0.5) * (pi / 2)
            u = r * torch.sin(a)
            return torch.stack([(v[:, 0] - 0.55 * s * u).abs() * 0.85 - 0.0075, u.abs() - 0.016 - 0.12 * r, r - 0.162], 1).amax(1) * 0.85
        m.part(f"Prop_{n}", "Main", blades, lambda c, q=q: (gilt(c), over(c, step(0.138, 0.142, length(q(c.p)[:, 1:])), steel(PLATE * 1.4))), 230, grid=130)
        m.part(f"Prop_{n}", "Main", tubes([[(hub[0] + 0.035, *hub[1:], 0.034), (hub[0] - 0.045, *hub[1:], 0.012)]]), steel(DARK * 1.4), 60)
    if not gun:
        return
    # The siege cannon, hanging from a ring under the bow
    px, gy = 0.420, 0.108
    m.part("Body", "Main", lambda p: cylinder(p, (px, 0.250, 0), (0, 1, 0), 0.125, 0.026, 0.006), lambda c: (weathered(c, GUN, 0.8, "9aa0a6"), over(c, step(0.008, 0.005, (c.p[:, 1] - 0.240).abs()), shine, FIRE)), 90)
    m.node("Turret", (px, 0.225, 0))
    d.slab("Turret", at(px - 0.020, 0.150, 0), (0.150, 0.080, 0.128), 0.036, (-0.05, -0.05), tris=120, team=("+z", "-z"))
    axis = lambda p: length(p[:, 1:] - T(gy, 0))
    size = lambda x: 0.070 + 0.022 * step(1.120, 1.128, x) + 0.020 * step(0.700, 0.692, x) + 0.012 * rings_at(x, (0.780, 0.900, 1.020), 0.018)

    def barrel(c):
        x = c.p[:, 0]
        weathered(c, hexa("5a5e66"), 0.8, "a8acb2")
        a = torch.atan2(c.p[:, 2], c.p[:, 1] - gy)
        slots = (((a / (2 * pi) * 6) % 1 - 0.5).abs() < 0.26) * rings_at(x, (0.840, 0.960, 1.080), 0.034)
        over(c, slots, lambda v: lit(v, step(0.45, 0.65, noise(v.p, 30, 2))))
        over(c, rings_at(x, (0.780, 0.900, 1.020, 1.200, 0.690), 0.018), gilt)
        over(c, step(0.055, 0.050, axis(c.p)) * (x > 1.10), lambda v: glowing(v, FIRE, HOT, step(1.17, 1.10, v.p[:, 0])))
    m.part("Turret", "Main", lambda p: smax(smax(axis(p) - size(p[:, 0]), (p[:, 0] - 0.880).abs() - 0.340, 0.006), -smax(axis(p) - 0.052, 1.090 - p[:, 0], 0.003), 0.003), barrel, 420, grid=150)
    d.slab("Turret", at(0.600, gy + 0.075, 0), (0.090, 0.030, 0.045), 0.014, (0.2, 0.2), team=("+y",), tris=60)
    m.node("Muzzle_1", (1.225, gy, 0))


@sculpture
def dwarf_iron_leviathan(m):
    """An armoured airship with runes along its sides and one huge siege cannon under its bow."""
    m.bounds = (-1.05, -0.08, -0.65), (1.30, 0.95, 0.65)
    m.scale = 2.84, 2.84, 2.84
    m.reach = 2.2
    m.thrift = 1.15
    iron_leviathan(m)
