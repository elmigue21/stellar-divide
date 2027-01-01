"""The horde's siege vehicles and the shed they come out of.

The vehicles are laid out at the size of the workers and scaled up by BIG; the garage like the other buildings in orc_strongholds.
The mouths of the exhaust pipes are where src/ui/blaze.gd should put flames."""
from math import cos, pi, sin

import torch

from .dwarf_works import LUGS, belt, treads
from .meshkit import rotation
from .orc_expansion import GREY, RUBBER, SUNNY, Junk
from .orc_strongholds import ivory, timber
from .orc_units import EMBER, IRON, at, hot
from .orc_warband import AMBERED, BARE, RUSTY, TEAM, WARRED
from .sculpt import (Placed, T, along, block, bump, cylinder, ellipsoid, hanging, hexa, length, metal, mix, noise, over, scatter, sculpture, smax,
                     spline, step, tubes, turned, weathered)

BIG = 2.2
RED, DARKWOOD, BLACK = hexa("a8281a"), hexa("50382a"), hexa("1f1b18")


class Wrecker(Junk):
    """Parts that the siege vehicles share."""

    def tyre(self, name, x, z, r, half, spikes=7, tris=(170, 80)):
        """One of the horde's fat wheels with spikes standing out of its side and hub, none past the tread."""
        self.wheel(name, x, z, r, half, tris)
        s = 1 if z > 0 else -1
        side = z + s * half
        self.w.spike(name, (x, r, side - s * 0.03), (x, r, side + s * 0.075), 0.30 * r, 40)
        paths = []
        for a in (2 * pi * (i + 0.5) / spikes for i in range(spikes)):
            paths.append([(x + 0.78 * r * cos(a), r + 0.78 * r * sin(a), side - s * 0.02, 0.020), (x + 0.86 * r * cos(a), r + 0.86 * r * sin(a), side + s * 0.060, 0.002)])
        self.steel(name, paths, 24 * spikes, k=0.0005)

    def axles(self, spots, half, r=0.034):
        self.m.part("Body", "Main", tubes([[(x, y, -half, r), (x, y, half, r)] for x, y in spots]), lambda c: self.w.iron(c, IRON, 0 * c.edge), 30 * len(spots))

    def drum(self, node, spot, rad, half, colour=RUSTY * 1.6, axis=(0, 0, 1), tris=80):
        """A bolted iron disc with a dark middle."""
        way = T(*axis)
        out = lambda p: length((p - T(*spot)) - ((p - T(*spot)) @ way)[:, None] * way)
        self.m.part(node, "Main", lambda p: cylinder(p, spot, axis, rad, half, 0.008),
                    lambda c: (self.w.iron(c, colour, step(0.84 * rad, 0.90 * rad, out(c.p))), over(c, step(0.52 * rad, 0.46 * rad, out(c.p)), weathered, IRON * 0.7)), tris,
                    lambda p: -0.006 * step(0.52 * rad, 0.46 * rad, out(p)))

    def loose_chain(self, name, top, long, r=0.016, node="Body", end=0.030):
        """A chain that swings, with a lump of iron at its end."""
        x, y, z = top
        self.m.hang(name, top, node)
        swing = hanging((x, y - 0.006, z), (x, y - long - end, z), wide=0.06)
        rope = tubes([[(x, y - long * k / 6, z, r) for k in range(7)], [(x, y - long + 0.01, z, r), (x, y - long - end * 0.4, z, end)]], 0.004)
        knots = lambda p: torch.sin((p[:, 1] - y) * 150)
        self.m.part(name, "Main", rope, lambda c: (self.w.iron(c, RUSTY * 1.9, step(0.3, 0.8, knots(c.p)) * 0.7), setattr(c, "albedo", c.albedo * (0.5 + 0.5 * step(-0.6, 0.2, knots(c.p)))[:, None])), 90, lambda p: 0.3 * r * knots(p), sway=swing)

    def patchwork(self, place, half, size=0.10, seed=0.0, cut=0.010, tris=150, hole=None, colours=(RUSTY * 1.6, hexa("8a4a1e"), hexa("5c5650"), AMBERED, hexa("4c5862"), hexa("7a2a1c"))):
        """A wall or a roof of whatever plates there were: every one its own colour, some of them corrugated, lapping over the next."""
        hx, hy, hz = half
        thin = min(range(3), key=lambda k: half[k])

        def cell(p):
            q = place(p)
            u, v = [(q[:, 2], q[:, 1]), (q[:, 0], q[:, 2]), (q[:, 0], q[:, 1])][thin]
            row = torch.floor(v / size + 0.5 + seed)
            wide = size * (1.1 + 0.9 * scatter(row, row * 0 + seed))
            col = torch.floor(u / wide + scatter(row, row * 0 + seed + 3) * 5)
            fu, fv = (u / wide + scatter(row, row * 0 + seed + 3) * 5) % 1, (v / size + 0.5 + seed) % 1
            tone = scatter(row, col, row * 0 + seed + 1)
            gap = torch.minimum(torch.minimum(fu, 1 - fu) * wide, torch.minimum(fv, 1 - fv) * size)
            ribs = (scatter(row, col, row * 0 + seed + 9) > 0.55) * torch.sin(u * 2 * pi / 0.022)
            return tone, gap, ribs, fv, fu

        def paint(c):
            tone, gap, ribs, fv, fu = cell(c.p)
            bolts = step(0.007, 0.0045, (gap - 0.011).abs() + 0.5 * (((fu * 4) % 1) - 0.5).abs() * size * 0.5)
            self.w.iron(c, colours[0], bolts)
            for k, colour in enumerate(colours[1:], 1):
                over(c, (tone > k / len(colours)) * 1.0, lambda s, colour=colour: self.w.iron(s, colour, bolts))
            c.albedo = c.albedo * ((0.45 + 0.55 * step(0.0, 0.006, gap)) * (1 + 0.16 * ribs) * (0.80 + 0.30 * fv))[:, None]
        shape = lambda p: block(place(p), half, cut, bevel=0.004)
        self.m.part("Body", "Main", (lambda p: smax(shape(p), -hole(p), 0.004)) if hole else shape, paint, tris,
                    lambda p: (lambda t, g, r, v, u: 0.007 * (t - 0.5) * step(0.0, 0.004, g) + 0.0025 * r - 0.004 * step(0.005, 0.0, g))(*cell(p)), 150)

    def tyres(self, x, z, count, r=0.050, y=0.045, lean=0.0, tris=150, thick=0.030):
        """A stack of old tyres."""
        place = at(x, y, z, rz=lean)
        ring = lambda q: torch.stack([length(q[:, [0, 2]] - T(0.004 * sin(x * 90 + k * 2.3), 0.004 * cos(z * 70 + k * 1.7))) for k in range(count)], 1)

        def shape(p):
            q = place(p)
            far = ring(q)
            high = torch.stack([q[:, 1] - thick * (k + 0.5) for k in range(count)], 1)
            return (torch.stack([(far - 0.70 * r).abs() / (0.30 * r), high / (0.52 * thick)], 2).abs().pow(3).sum(2) ** (1 / 3) - 1).amin(1) * min(0.30 * r, 0.5 * thick) * 0.9

        def paint(c):
            q = place(c.p)
            turn = torch.atan2(q[:, 2], q[:, 0])
            metal(c, RUBBER * 1.15, 0.05, 0.4)
            c.albedo = c.albedo * (0.65 + 0.5 * step(-0.2, 0.2, torch.sin(turn * 14 + q[:, 1] * 120)) * step(0.86 * r, 0.93 * r, length(q[:, [0, 2]])))[:, None]
            c.albedo = mix(c.albedo, hexa("6a5238").expand(len(c.p), 3), step(0.50, 0.68, noise(c.p, 22, 3)) * 0.6)
        self.m.part("Body", "Main", shape, paint, tris, None, 130)


def vehicle(m):
    k = Wrecker(m, BIG, 0.8)
    m.reach = 1.0
    return k


# --- the Fire Hog ---------------------------------------------------------------------------------

NECK = (0.235, 0.400, 0)
JAW = (0.395, 0.500, 0)


def hog_hull(k, wheels=("Wheel_FL", "Wheel_FR", "Wheel_BL", "Wheel_BR")):
    """Everything below the top of the wheels."""
    spots = {"Wheel_FL": (0.420, -0.385, 0.195, 0.090), "Wheel_FR": (0.420, 0.385, 0.195, 0.090), "Wheel_BL": (-0.405, -0.390, 0.225, 0.110), "Wheel_BR": (-0.405, 0.390, 0.225, 0.110)}
    for name in wheels:
        k.tyre(name, *spots[name])
    k.axles(((0.420, 0.195), (-0.405, 0.225)), 0.320)
    k.sheet(at(-0.040, 0.265, 0), (0.560, 0.065, 0.205), IRON * 1.1, 0.030, tris=70)
    k.sheet(at(-0.040, 0.345, 0), (0.480, 0.026, 0.235), RED, 0.022, (0.1, 0.1), tris=80)
    for s in (1, -1):
        # Running boards between the wheels, in the clan's colour, and a red cheek over each
        k.sheet(at(0.010, 0.300, s * 0.350, rx=s * 10), (0.195, 0.022, 0.120), WARRED, 0.022, tris=70, team=True)
        k.sheet(at(0.010, 0.235, s * 0.330), (0.175, 0.045, 0.095), RUSTY * 1.3, 0.020, tris=50)
        k.w.piston("Body", [[(0.420, 0.215, s * 0.250, 0.022), (0.300, 0.350, s * 0.190, 0.022)]], 24)
    # A ram in front with spikes
    k.sheet(at(0.545, 0.225, 0, rz=-8), (0.028, 0.055, 0.250), RUSTY * 1.6, 0.020, tris=60)
    k.spikes([((0.560, 0.220, z), (0.690, 0.205, z * 1.12), 0.032) for z in (-0.200, -0.070, 0.070, 0.200)], 34)
    k.w.barrel("Body", at(NECK[0], 0.370, 0), 0, 0.035, 0.150, rings=(0.010,), tris=80, colour=RUSTY * 1.5)


def hog_head(k, turret="Turret", barrel="Barrel", share=1.0):
    """A boar hammered out of plate, looking along +x, with the nozzle between its jaws."""
    m = k.m
    skull = tubes([spline([(0.180, 0.600, 0, 0.130), (0.300, 0.635, 0, 0.150), (0.430, 0.610, 0, 0.122), (0.560, 0.585, 0, 0.088), (0.670, 0.580, 0, 0.078)], 4)], 0.01)
    cheeks = tubes([[(0.290, 0.560, s * 0.095, 0.085), (0.400, 0.540, s * 0.085, 0.060)] for s in (1, -1)], 0.02)
    brow = lambda p: torch.maximum((p[:, 1] - 0.665 - 0.42 * (0.440 - p[:, 0])).abs() - 0.019, (p[:, 0] - 0.437).abs() - 0.050)
    glare = lambda p: step(0.004, -0.004, brow(p)) * (p[:, 2].abs() > 0.045)
    seams = lambda p: torch.stack([bump(p[:, 0] - x - 0.30 * (p[:, 1] - 0.6), 0.006) for x in (0.325, 0.490, 0.585)] + [bump(p[:, 2], 0.005) * (p[:, 0] > 0.49)], 1).amax(1)
    rivets = lambda p: step(0.5, 0.8, torch.sin((p[:, 1] + p[:, 2].abs()) * 120)) * torch.stack([step(0.008, 0.005, (p[:, 0] - x - 0.30 * (p[:, 1] - 0.6)).abs()) for x in (0.343, 0.472, 0.603)], 1).amax(1)

    def hide(c):
        weathered(c, hexa("9a958e"), 1.0, "6b3f22")
        c.albedo = c.albedo * ((0.62 + 0.52 * noise(c.p, 12, 3)) * (1 - 0.7 * seams(c.p)))[:, None]
        over(c, step(0.62, 0.70, noise(c.p, 9, 3)) * 0.8, lambda s: k.w.iron(s, hexa("8a3a1c"), 0 * s.edge))
        over(c, rivets(c.p), weathered, BARE, 1.0)
        over(c, glare(c.p), hot, hexa("ff6a14"))
    m.part(turret, "Main", lambda p: smax(torch.minimum(skull(p), cheeks(p)), 0.500 + 0.020 * (p[:, 0] > 9) - p[:, 1], 0.012), hide, round(430 * share), lambda p: -0.012 * glare(p) - 0.007 * seams(p) + 0.007 * rivets(p) + 0.004 * noise(p, 15, 3), 140, 1.3)
    # The flat snout
    holes = lambda p: length(torch.stack([(p[:, 1] - 0.585) * 0.75, p[:, 2].abs() - 0.038], 1)) - 0.021
    m.part(turret, "Main", lambda p: smax(cylinder(p, (0.700, 0.583, 0), (1, 0.06, 0), 0.096, 0.034, 0.014), -torch.maximum(holes(p), 0.712 - p[:, 0]), 0.004),
           lambda c: (k.w.iron(c, hexa("b06a4a"), step(0.080, 0.086, length(c.p[:, 1:] - T(0.583, 0)))), over(c, step(0.003, -0.003, holes(c.p)) * (c.p[:, 0] > 0.700), weathered, IRON * 0.15, 0.2)), round(170 * share))
    # Lower jaw with teeth, and the tusks
    jaw = tubes([spline([(0.240, 0.480, s * 0.090, 0.060), (0.400, 0.432, s * 0.085, 0.040), (0.540, 0.420, s * 0.062, 0.036), (0.600, 0.424, 0, 0.034)], 4) for s in (1, -1)], 0.01)
    m.part(turret, "Main", jaw, lambda c: k.w.iron(c, RUSTY * 1.9, step(0.4, 0.8, torch.sin(c.p[:, 0] * 90)) * 0.4), round(180 * share))
    m.part(turret, "Main", tubes([spline([(0.560, 0.440, s * 0.075, 0.034), (0.610, 0.470, s * 0.150, 0.036), (0.640, 0.570, s * 0.195, 0.028), (0.610, 0.720, s * 0.190, 0.003)], 5) for s in (1, -1)]), ivory, round(240 * share), lambda p: 0.004 * noise(p * T(1, 0.3, 1), 40, 3))
    m.part(turret, "Main", tubes([[(x, 0.440, s * 0.070, 0.016), (x + 0.008, 0.505, s * 0.072, 0.002)] for x in (0.440, 0.500) for s in (1, -1)]), ivory, round(70 * share))
    # Ears, and a mask and bristles in the clan's colour
    for s in (1, -1):
        k.w.spike(turret, (0.265, 0.700, s * 0.120), (0.200, 0.840, s * 0.235), 0.055, round(50 * share), "8d8880")
        k.sheet(at(0.300, 0.715, s * 0.090, rx=s * 42, rz=4), (0.090, 0.014, 0.062), WARRED, 0.018, tris=round(54 * share), node=turret, team=True)
    k.sheet(at(0.395, 0.752, 0, rz=-16), (0.110, 0.015, 0.062), WARRED, 0.018, (0, 0), round(60 * share), node=turret, team=True)
    for x, y, h in ((0.380, 0.755, 0.110), (0.300, 0.765, 0.150), (0.215, 0.730, 0.150), (0.140, 0.680, 0.120)):
        k.spikes([((x, y, 0), (x - 0.090, y + h, 0), 0.030)], round(36 * share), turret, "c9bfae")
    k.w.piston(turret, [[(NECK[0], 0.400, 0, 0.115), (NECK[0], 0.560, 0, 0.100)]], round(50 * share))
    # The nozzle, its feed and the little flame holder under it
    k.w.barrel(barrel, along((0.765, 0.497, 0), (JAW[0], 0.500, 0), (0, 1, 0)), -0.185, 0.185, 0.040, bore=0.74, rings=(0.060, 0.115), light=EMBER, tris=round(150 * share), colour=hexa("8a5a24"))
    k.w.barrel(barrel, along((0.765, 0.497, 0), (JAW[0], 0.500, 0), (0, 1, 0)), 0.130, 0.190, 0.052, bore=0.80, rings=(), light=EMBER, tris=round(110 * share), colour=RUSTY * 1.8)


@sculpture
def orc_fire_hog(m):
    """The Fire Hog: a boar's head of steel on four fat wheels, with its dinner in two drums behind."""
    k = vehicle(m)
    m.nodes["Body"] = (0, 0.225, 0)
    m.node("Turret", NECK)
    m.node("Barrel", JAW, "Turret")
    m.node("Muzzle_1", (0.780, 0.497, 0), "Barrel")
    hog_hull(k)
    hog_head(k)
    # Fuel: two drums in an iron cradle, a band in the clan's colour round each, hoses to the neck
    for s in (1, -1):
        y, z, r = 0.495, s * 0.137, 0.128
        out = lambda p, y=y, z=z: length(p[:, 1:] - T(y, z))
        hoops = lambda p: torch.stack([step(0.014, 0.010, (p[:, 0] - x).abs()) for x in (-0.345, -0.470, -0.630, -0.735)], 1).amax(1)

        def fuel(c, o=out):
            k.w.iron(c, RED * 1.15, hoops(c.p))
            over(c, step(0.040, 0.036, o(c.p)) * (c.p[:, 0] < -0.72), weathered, SUNNY)
        m.part("Body", "Main", lambda p, o=out: smax(o(p) - r, (p[:, 0] + 0.540).abs() - 0.205, 0.022), fuel, 190, lambda p: 0.007 * hoops(p))
        m.part("Body", "Team", lambda p, o=out: smax(smax(o(p) - r - 0.007, r - 0.01 - o(p), 0.002), (p[:, 0] + 0.550).abs() - 0.062, 0.004), lambda c: k.w.iron(c, TEAM, step(0.050, 0.056, (c.p[:, 0] + 0.550).abs())), 130)
        m.part("Body", "Main", tubes([spline([(-0.345, 0.520, s * 0.110, 0.022), (-0.240, 0.500, s * 0.130, 0.022), (-0.090, 0.385, s * 0.110, 0.022), (0.110, 0.380, s * 0.060, 0.022)], 4)]), lambda c: k.w.iron(c, IRON * 0.8, step(0.2, 0.8, torch.sin(c.p[:, 0] * 130)) * 0.5), 90, lambda p: 0.004 * torch.sin(p[:, 0] * 130))
        k.sheet(at(-0.540, 0.375, s * 0.150), (0.200, 0.030, 0.105), RUSTY * 1.5, 0.014, tris=44)
        # Guards over the back wheels, too low for the head to hit
        k.sheet(at(-0.430, 0.478, s * 0.385), (0.150, 0.014, 0.105), WARRED, 0.018, tris=54, team=True)
        k.sheet(at(-0.620, 0.425, s * 0.385, rz=42), (0.075, 0.014, 0.100), RED, 0.014, tris=44)
        k.pipe((-0.640, 0.900, s * 0.330), (-0.440, 0.500, s * 0.290), 0.042, 110, rings=2)
        k.spikes([((-0.560, 0.470, s * 0.440), (-0.690, 0.580, s * 0.480), 0.030)], 36)
    k.sheet(at(-0.630, 0.300, 0), (0.030, 0.060, 0.240), RUSTY * 1.5, 0.016, tris=50)
    k.loose_chain("Loose_Chain_1", (-0.680, 0.290, 0.120), 0.130)
    k.loose_chain("Loose_Chain_2", (-0.680, 0.290, -0.120), 0.110)


# --- the Skull Hurler -----------------------------------------------------------------------------

AXLE = (0.130, 0.740, 0)
BOWL = (-0.560, 0.585, 0)


@sculpture
def orc_skull_hurler(m):
    """The Skull Hurler: two tusks, a girder between them, and a skull with nails in it."""
    k = vehicle(m)
    r, z = 0.190, 0.375
    m.nodes["Body"] = (0, r, 0)
    for name, x, s in (("Wheel_FL", 0.430, -1), ("Wheel_FR", 0.430, 1), ("Wheel_BL", -0.430, -1), ("Wheel_BR", -0.430, 1)):
        m.node(name, (x, r, s * z))
        out = lambda p, x=x: length(p[:, :2] - T(x, r))
        wood = lambda p, x=x: bump((p[:, 1] - r) % 0.095 - 0.0475, 0.005)
        straps = lambda p, x=x: step(0.022, 0.017, (p[:, 0] - x).abs())
        nails = lambda p, x=x, o=out: step(0.6, 0.85, torch.sin(torch.atan2(p[:, 1] - r, p[:, 0] - x) * 12)) * step(0.016, 0.010, (o(p) - 0.91 * r).abs())

        def disc(c, out=out, wood=wood, straps=straps, nails=nails):
            timber(c, hexa("7a5838"))
            c.albedo = c.albedo * (1 - 0.7 * wood(c.p))[:, None]
            over(c, torch.maximum(step(0.80 * r, 0.83 * r, out(c.p)), straps(c.p)), lambda q: k.w.iron(q, RUSTY * 1.5, nails(q.p)))
        m.part(name, "Main", lambda p, o=out, s=s: smax(o(p) - r, (p[:, 2] - s * z).abs() - 0.062, 0.010), disc, 190,
               lambda p, o=out, w=wood, t=straps, n=nails: 0.010 * torch.maximum(step(0.80 * r, 0.83 * r, o(p)), t(p)) - 0.005 * w(p) + 0.006 * n(p), 120)
        # A knuckle of bone for a hub
        m.part(name, "Main", lambda p, x=x, s=s: ellipsoid(p, (x, r, s * (z + 0.062)), (0.062, 0.062, 0.050)), ivory, 60)
        k.w.spike(name, (x, r, s * (z + 0.090)), (x, r, s * (z + 0.165)), 0.034, 30)
    k.axles(((0.430, r), (-0.430, r)), 0.330)
    # Bed of split logs between two beams
    for s in (1, -1):
        m.part("Body", "Main", lambda p, s=s: block(p - T(-0.010, 0.275, s * 0.245), (0.640, 0.052, 0.046), 0.014, bevel=0.006), lambda c: (timber(c, DARKWOOD * 1.1), over(c, torch.stack([step(0.030, 0.026, (c.p[:, 0] - x).abs()) for x in (-0.560, -0.150, 0.150, 0.560)], 1).amax(1), lambda q: k.w.iron(q, RUSTY * 1.6, 0 * q.edge))), 90,
               lambda p: 0.007 * torch.stack([step(0.030, 0.026, (p[:, 0] - x).abs()) for x in (-0.560, -0.150, 0.150, 0.560)], 1).amax(1))
        # Guards in the clan's colour, low enough for the arm to pass over
        for x in (0.430, -0.430):
            k.sheet(at(x, 0.408, s * 0.375, rx=s * 6), (0.185, 0.014, 0.100), WARRED, 0.022, tris=60, team=True)
            k.sheet(at(x, 0.370, s * 0.280), (0.050, 0.040, 0.020), RUSTY * 1.5, 0.008, tris=36)
        # Ribs of something big along the side
        m.part("Body", "Main", tubes([spline([(x, 0.325, s * 0.270, 0.026), (x + 0.010, 0.315, s * 0.370, 0.030), (x + 0.020, 0.215, s * 0.420, 0.024), (x + 0.020, 0.120, s * 0.390, 0.006)], 4) for x in (-0.145, -0.045, 0.055, 0.155)]), ivory, 260)
    planks = lambda p: bump(p[:, 0] % 0.088 - 0.044, 0.006)
    m.part("Body", "Main", lambda p: block(p - T(-0.010, 0.318, 0), (0.610, 0.028, 0.255), 0.012, bevel=0.005), lambda c: (timber(c, DARKWOOD * 1.35), setattr(c, "albedo", c.albedo * (1 - 0.75 * planks(c.p))[:, None] * (0.75 + 0.5 * scatter(torch.floor(c.p[:, 0] / 0.088)))[:, None])), 120, lambda p: -0.007 * planks(p))
    # Tusks for a ram, out of an iron collar
    for s in (1, -1):
        m.part("Body", "Main", tubes([spline([(0.560, 0.260, s * 0.150, 0.056), (0.660, 0.225, s * 0.185, 0.050), (0.740, 0.270, s * 0.170, 0.034), (0.765, 0.385, s * 0.130, 0.003)], 5)]), ivory, 130, lambda p: 0.005 * noise(p, 36, 3))
        k.drum("Body", (0.585, 0.255, s * 0.158), 0.066, 0.030, axis=(0.94, -0.22, 0.26 * s), tris=54)
    k.sheet(at(0.610, 0.300, 0), (0.022, 0.060, 0.120), WARRED, 0.016, tris=50, team=True)
    k.w.barrel("Body", at(0, 0.335, 0), 0, 0.030, 0.230, rings=(0.008,), tris=80, colour=RUSTY * 1.4)
    # What turns: a wooden cross, the two great tusks, the bar that stops the arm
    m.node("Turret", (0, 0.365, 0))
    k.logs([[(-0.300, 0.400, s * 0.165, 0.038), (0.300, 0.400, s * 0.165, 0.038)] for s in (1, -1)] + [[(x, 0.395, -0.230, 0.034), (x, 0.395, 0.230, 0.034)] for x in (0.235, -0.255)], 190, DARKWOOD * 1.3, "Turret")
    for s in (1, -1):
        m.part("Turret", "Main", tubes([spline([(-0.060, 0.400, s * 0.210, 0.066), (0.060, 0.560, s * 0.235, 0.070), (0.130, 0.740, s * 0.225, 0.062), (0.160, 0.930, s * 0.200, 0.046), (0.110, 1.180, s * 0.210, 0.003)], 6)]), ivory, 280, lambda p: 0.006 * noise(p * T(1, 0.3, 1), 30, 3), 140, 1.2)
        k.drum("Turret", (-0.050, 0.425, s * 0.212), 0.082, 0.030, axis=(0.55, 0.80, 0.24 * s), tris=60)
        k.drum("Turret", (AXLE[0], AXLE[1], s * 0.235), 0.080, 0.074, RUSTY * 1.7, tris=90)
        k.logs([[(0.255, 0.400, s * 0.185, 0.030), (0.165, 0.840, s * 0.200, 0.024)]], 50, DARKWOOD * 1.4, "Turret")
    k.logs([[(0.190, 0.940, -0.265, 0.034), (0.190, 0.940, 0.265, 0.034)]], 70, DARKWOOD * 1.5, "Turret")
    m.part("Turret", "Team", lambda p: smax(length(p[:, :2] - T(0.190, 0.940)) - 0.054 - 0.006 * torch.sin(p[:, 2] * 90), p[:, 2].abs() - 0.110, 0.012), lambda c: k.w.iron(c, TEAM, 0 * c.edge, 0.6), 110)
    # Winch under the arm
    coil = lambda p: torch.sin(p[:, 2] * 210)
    m.part("Turret", "Main", lambda p: cylinder(p, (-0.235, 0.475, 0), (0, 0, 1), 0.052, 0.130, 0.006), lambda c: (k.w.iron(c, RUSTY * 2.0, step(0.2, 0.8, coil(c.p))), setattr(c, "albedo", c.albedo * (0.55 + 0.45 * step(-0.5, 0.4, coil(c.p)))[:, None])), 90, lambda p: 0.007 * coil(p))
    for s in (1, -1):
        k.drum("Turret", (-0.235, 0.475, s * 0.150), 0.076, 0.018, hexa("9a5a24"), tris=70)
        k.w.piston("Turret", [[(-0.235, 0.475, s * 0.160, 0.016), (-0.235, 0.475, s * 0.235, 0.016)]] + [[(-0.235 - 0.085 * cos(a), 0.475 - 0.085 * sin(a), s * 0.230, 0.012), (-0.235 + 0.085 * cos(a), 0.475 + 0.085 * sin(a), s * 0.230, 0.012)] for a in (0.5, 0.5 + pi / 2)], 80)
        k.loose_chain("Loose_Chain_%d" % (1 if s > 0 else 2), (0.190, 0.905, s * 0.245), 0.190, node="Turret", r=0.018, end=0.036)
    # The arm: a girder lying back, two rails laced with flat iron
    m.node("Barrel", AXLE, "Turret")
    tail = (0.300, AXLE[1] + 0.170 * (AXLE[1] - BOWL[1]) / (AXLE[0] - BOWL[0]), 0)
    arm = along(tail, (-0.440, AXLE[1] - 0.570 * (AXLE[1] - BOWL[1]) / (AXLE[0] - BOWL[0]), 0), (0, 1, 0))
    half = 0.380
    for s in (1, -1):
        k.sheet(lambda p, s=s: arm(p) - T(0, 0, s * 0.062), (0.036, half, 0.016), hexa("7a3d22"), 0.006, tris=60, node="Barrel")
        k.sheet(lambda p, s=s: arm(p) - T(s * 0.036, 0, 0.062), (0.007, half, 0.028), RUSTY * 1.9, 0.004, tris=40, node="Barrel")
        k.sheet(lambda p, s=s: arm(p) - T(s * 0.036, 0, -0.062), (0.007, half, 0.028), RUSTY * 1.9, 0.004, tris=40, node="Barrel")
    lace = []
    for i in range(6):
        y0, y1, s = -0.340 + i * 0.110, -0.230 + i * 0.110, 1 if i % 2 else -1
        lace.append([(y0, -s), (y1, s)])
    for (y0, z0), (y1, z1) in lace:
        place = lambda p, y0=y0, y1=y1, z0=z0: turned(arm(p), (0.014, (y0 + y1) / 2, 0), rx=(1 if z0 < 0 else -1) * 48)
        k.sheet(place, (0.010, 0.085, 0.015), RUSTY * 2.1, 0.004, tris=30, node="Barrel")
    k.sheet(lambda p: arm(p) - T(0, half + 0.010, 0), (0.085, 0.070, 0.115), hexa("5c5650"), 0.022, tris=70, node="Barrel")
    k.sheet(lambda p: arm(p) - T(0.090, half + 0.010, 0), (0.012, 0.050, 0.090), WARRED, 0.010, tris=44, node="Barrel", team=True)
    k.drum("Barrel", AXLE, 0.060, 0.160, RUSTY * 1.9, tris=70)
    k.chain([(-0.235, 0.525, 0.050), (-0.250, 0.620, 0.040)], 0.014, "Barrel", 30, colour=GREY * 1.3)
    # The bowl
    centre, rim = T(*BOWL), 0.172
    cup = lambda p: smax(length(p - centre) - rim, p[:, 1] - BOWL[1] - 0.015, 0.006)
    bands = lambda p: torch.maximum(step(0.028, 0.022, (BOWL[1] + 0.015 - p[:, 1]).abs()), step(0.020, 0.015, torch.minimum((p[:, 2]).abs(), (p[:, 0] - BOWL[0]).abs())))
    m.part("Barrel", "Main", lambda p: smax(cup(p), -(length(p - centre) - rim + 0.020), 0.004), lambda c: k.w.iron(c, hexa("5c5650"), bands(c.p)), 260, lambda p: 0.006 * bands(p), 130)
    k.spikes([((BOWL[0] + 0.165 * cos(a), BOWL[1] - 0.010, 0.165 * sin(a)), (BOWL[0] + 0.245 * cos(a), BOWL[1] + 0.060, 0.245 * sin(a)), 0.028) for a in (pi * k_ / 3 for k_ in (1, 2, 3, 4, 5))], 34, "Barrel")
    m.node("Muzzle_1", (BOWL[0], BOWL[1] + 0.060, 0), "Barrel")
    # The boulder: a skull's face looking up, tipped towards the front, where the camera and the enemy are
    look = at(BOWL[0], BOWL[1] + 0.055, 0, rz=52)
    face = lambda p: look(p) / 0.158  # x ahead, y to the crown
    ball = lambda q: smax(length(q * T(1, 0.94, 1)) - 1.0 - 0.05 * noise(q, 3, 2), -q[:, 1] - 0.92, 0.1)
    eyes = lambda q: length(torch.stack([(q[:, 1] - 0.08 - 0.30 * (q[:, 2].abs() - 0.38)) * 1.15, q[:, 2].abs() - 0.38], 1)) - 0.25
    nose = lambda q: torch.maximum(torch.stack([(q[:, 2].abs() * 1.9 + q[:, 1] + 0.18) * 0.5, -0.50 - q[:, 1]], 1).amax(1), -q[:, 0])
    grin = lambda q: torch.maximum((q[:, 1] + 0.70).abs() - 0.10, q[:, 2].abs() - 0.42)
    dark = lambda q: torch.where(q[:, 0] > 0, torch.stack([eyes(q), nose(q), torch.maximum(grin(q), 0.35 - (torch.sin(q[:, 2] * 21)).abs())], 1).amin(1), torch.ones(len(q)))

    def stone(c):
        q = face(c.p)
        ivory(c)
        c.albedo = mix(c.albedo, hexa("e8dcc0").expand(len(c.p), 3), torch.full((len(c.p),), 0.35))
        c.albedo = c.albedo * (1 - 0.45 * bump(noise(c.p, 15, 2) - 0.5, 0.014))[:, None]
        c.albedo = mix(c.albedo, hexa("1a0e08").expand(len(c.p), 3), step(0.03, -0.03, dark(q)))
    m.part("Barrel", "Main", lambda p: smax(ball(face(p)), -torch.maximum(torch.minimum(eyes(face(p)), nose(face(p))), 0.55 - face(p)[:, 0]), 0.05) * 0.158 * 0.9, stone, 420, lambda p: 0.004 * noise(p, 30, 3), 130, 1.4)
    nails = []
    for a, b in ((90, 0), (62, 75), (62, -75), (40, 130), (40, -130), (70, 180), (18, 90), (18, -90), (25, 180)):
        up, turn = a * pi / 180, b * pi / 180
        way = T(cos(up) * cos(turn), sin(up), cos(up) * sin(turn))
        tilt = 52 * pi / 180
        world = (float(way[0] * cos(tilt) - way[1] * sin(tilt)), float(way[0] * sin(tilt) + way[1] * cos(tilt)), float(way[2]))
        if world[1] > -0.1:
            base = (BOWL[0], BOWL[1] + 0.055, 0)
            nails.append((tuple(base[i] + 0.140 * world[i] for i in range(3)), tuple(base[i] + 0.260 * world[i] for i in range(3)), 0.034))
    k.spikes(nails, 34, "Barrel", "8d8880")


# --- the Sky Basher -------------------------------------------------------------------------------

MOUNT, TRUNNION, TIP_UP = (-0.215, 0.445, 0), (-0.170, 0.690, 0), 42


@sculpture
def orc_sky_basher(m):
    """The Sky Basher: a yellow half-track under four guns from four different wrecks."""
    k = vehicle(m)
    front, rear, radius, z = -0.060, -0.505, 0.165, 0.345
    m.nodes["Body"] = (0, 0.2, 0)
    treads(m)
    for name, s in (("TrackL", -1), ("TrackR", 1)):
        belt(m, name, s * z, 0.100, front, rear, radius)
    # The belt's picture is a metre long in the finished size too
    lugs = round(float(m.cards[0][5 - 1][:, 1].max()) * LUGS)
    stretch = round(lugs * BIG) / lugs
    for card in m.cards:
        card[4][:, 1] *= stretch
    for side, s in (("L", -1), ("R", 1)):
        for n, x in ((1, front), (2, rear)):
            name, w = f"Wheel_B{side}{n}", radius - 0.032
            m.node(name, (x, radius, s * z))
            rim = lambda p, x=x: length(p[:, :2] - T(x, radius))
            spoke = lambda p, x=x, f=rim: step(0.45, 0.65, torch.cos(torch.atan2(p[:, 1] - radius, p[:, 0] - x) * 5)) * step(0.105, 0.100, f(p)) * step(0.045, 0.050, f(p))
            m.part(name, "Main", lambda p, x=x, s=s, w=w: cylinder(p, (x, radius, s * z), (0, 0, 1), w, 0.092, 0.010), lambda c, f=rim, h=spoke: (k.w.iron(c, hexa("9a5a24"), step(0.108, 0.112, f(c.p))), over(c, h(c.p), weathered, IRON * 0.5)), 100, lambda p, h=spoke: -0.010 * h(p))
        for x in (-0.205, -0.360):
            m.part("Body", "Main", lambda p, s=s, x=x: cylinder(p, (x, 0.110, s * z), (0, 0, 1), 0.072, 0.080, 0.008), lambda c: k.w.iron(c, hexa("9a5a24"), 0 * c.edge), 40)
        # Guards over the belts: striped edge, plate in the clan's colour on top
        k.striped("Body", at(-0.285, 0.378, s * 0.350), (0.330, 0.020, 0.118), 0.020, tris=80, wide=0.060)
        k.sheet(at(-0.285, 0.402, s * 0.375), (0.240, 0.012, 0.075), WARRED, 0.018, tris=54, team=True)
        k.spikes([((-0.600, 0.375, s * 0.410), (-0.720, 0.440, s * 0.440), 0.030)], 34)
    k.tyre("Wheel_FL", 0.470, -0.345, 0.185, 0.085, 6)
    k.tyre("Wheel_FR", 0.470, 0.345, 0.185, 0.085, 6)
    k.axles(((0.470, 0.185),), 0.290)
    k.sheet(at(-0.010, 0.270, 0), (0.600, 0.075, 0.225), IRON * 1.1, 0.030, tris=70)
    k.sheet(at(-0.250, 0.372, 0), (0.350, 0.032, 0.245), SUNNY * 0.95, 0.016, tris=70)
    # Bonnet and cab
    k.sheet(at(0.490, 0.405, 0), (0.150, 0.095, 0.180), SUNNY, 0.036, (0.05, 0.10), 110)
    k.sheet(at(0.480, 0.508, 0, rz=-4), (0.125, 0.012, 0.120), WARRED, 0.018, tris=54, team=True)
    grille = lambda q: step(0.055, 0.050, q[:, 1].abs()) * step(0.125, 0.120, q[:, 2].abs()) * step(0.0, 0.5, torch.sin(q[:, 2] * 150)) * (q[:, 0] > 0)
    k.sheet(at(0.640, 0.390, 0), (0.020, 0.085, 0.160), IRON, 0.016, tris=70, lamp=grille)
    k.steel("Body", [[(0.655, 0.320, z_, 0.024), (0.680, 0.410, z_ * 1.02, 0.002)] for z_ in (-0.130, -0.065, 0.0, 0.065, 0.130)] + [[(0.655, 0.475, z_, 0.022), (0.680, 0.400, z_ * 1.02, 0.002)] for z_ in (-0.097, -0.033, 0.033, 0.097)], 220)
    k.sheet(at(0.650, 0.265, 0), (0.034, 0.040, 0.260), RUSTY * 1.7, 0.018, tris=54)
    k.sheet(at(0.255, 0.475, 0), (0.115, 0.135, 0.215), SUNNY * 0.92, 0.036, (0.20, 0.12), 120)
    pane = at(0.352, 0.540, 0, rz=12)
    k.sheet(pane, (0.018, 0.050, 0.170), IRON * 0.8, 0.012, tris=54, lamp=lambda q: step(0.024, 0.020, q[:, 1].abs()) * step(0.140, 0.136, q[:, 2].abs()) * step(0.006, 0.010, (q[:, 2].abs() - 0.060).abs()) * (q[:, 0] > 0))
    k.sheet(at(0.245, 0.622, 0, rz=3), (0.105, 0.014, 0.185), WARRED, 0.020, tris=60, team=True)
    for s in (1, -1):
        k.sheet(at(0.470, 0.392, s * 0.345), (0.170, 0.014, 0.100), SUNNY, 0.020, tris=50)
        k.sheet(at(0.655, 0.330, s * 0.345, rz=-48), (0.060, 0.012, 0.095), SUNNY * 0.9, 0.014, tris=40)
        k.pipe((0.060, 0.860, s * 0.335), (0.110, 0.430, s * 0.290), 0.040, 100, rings=2)
        # Shells in crates at the back
        k.crate(-0.530, s * 0.130, 0.050, 6 * s, y=0.395)
    # The mount
    m.node("Turret", MOUNT)
    k.drum("Turret", (MOUNT[0], 0.432, 0), 0.205, 0.030, RUSTY * 1.6, (0, 1, 0), 110)
    k.sheet(at(MOUNT[0], 0.475, 0), (0.160, 0.026, 0.170), SUNNY * 0.9, 0.024, tris=60, node="Turret")
    for s in (1, -1):
        k.sheet(along((TRUNNION[0], 0.715, s * 0.245), (MOUNT[0], 0.470, s * 0.165)), (0.070, 0.135, 0.022), SUNNY, 0.022, (0.15, 0), 70, "Turret")
        k.drum("Turret", (TRUNNION[0], TRUNNION[1], s * 0.250), 0.062, 0.034, tris=70)
        # A half of the shield on each side of the guns, tipped back
        shield = at(-0.095, 0.735, s * 0.365, ry=-s * 16, rz=16)
        k.sheet(shield, (0.016, 0.190, 0.120), WARRED, 0.050, (0, 0.10), 110, "Turret", True)
        k.sheet(lambda p, f=shield: f(p) - T(0.006, -0.165, 0), (0.020, 0.024, 0.126), RUSTY * 1.8, 0.012, tris=44, node="Turret")
        k.sign(lambda p, f=shield: f(p)[:, 0] - 0.016, lambda p, f=shield: (f(p)[:, 2], f(p)[:, 1] - 0.010), 0.085, lambda p, f=shield: -f(p)[:, 0], 210, "Turret")
        k.spikes([((-0.150, 0.905, s * 0.390), (-0.205, 1.030, s * 0.420), 0.030)], 34, "Turret")
        k.w.piston("Turret", [[(-0.120, 0.640, s * 0.290, 0.018), (-0.180, 0.500, s * 0.150, 0.018)]], 24)
    # The gunner's seat, out behind
    k.w.piston("Turret", [[(-0.330, 0.475, 0, 0.030), (-0.455, 0.520, 0, 0.026)]], 30)
    k.sheet(at(-0.465, 0.545, 0), (0.085, 0.024, 0.095), hexa("5a3a26"), 0.022, tris=60, node="Turret")
    k.sheet(at(-0.560, 0.645, 0, rz=12), (0.020, 0.110, 0.092), hexa("5a3a26"), 0.030, tris=60, node="Turret")
    k.spikes([((-0.580, 0.740, s * 0.065), (-0.620, 0.840, s * 0.085), 0.024) for s in (1, -1)], 30, "Turret")
    # Guns: each its own thickness, length, colour and mouth
    m.node("Barrel", TRUNNION, "Turret")
    way = T(cos(TIP_UP * pi / 180), sin(TIP_UP * pi / 180), 0)
    up = T(-float(way[1]), float(way[0]), 0)
    base = T(*TRUNNION)
    spot = lambda far, high, z_: tuple(float(v) for v in base + way * far + up * high + T(0, 0, z_))
    gun = along(spot(1.0, 0, 0), spot(-1.0, 0, 0), (0, 1, 0))  # y along the guns, x up
    k.sheet(lambda p: gun(p) - T(0, -0.020, 0), (0.070, 0.095, 0.205), IRON * 1.2, 0.026, tris=80, node="Barrel")
    k.striped("Barrel", lambda p: gun(p) - T(0.076, -0.020, 0), (0.010, 0.085, 0.190), 0.010, tris=60, wide=0.050)
    k.drum("Barrel", TRUNNION, 0.050, 0.235, tris=54)
    guns = ((-0.158, 0.660, 0.036, hexa("77716a"), 0.010), (-0.056, 0.740, 0.046, hexa("7a3d22"), -0.004), (0.054, 0.610, 0.056, hexa("5c6258"), 0.004), (0.160, 0.710, 0.031, hexa("a8702a"), 0.014))
    for n, (z_, far, r, colour, high) in enumerate(guns, 1):
        frame = lambda p, z_=z_, high=high: gun(p) - T(high, 0, z_)
        k.w.barrel("Barrel", frame, 0.050, far, r, bore=0.66, rings=(0.16, 0.30) if n % 2 else (0.20, 0.36, 0.50), tris=130, colour=colour)
        if n in (1, 4):  # a brake on the slim ones
            k.w.barrel("Barrel", frame, far - 0.090, far + 0.010, r * 1.55, bore=0.60, rings=(far - 0.070,), tris=90, colour=RUSTY * 1.9)
        else:
            k.w.barrel("Barrel", frame, 0.050, 0.240, r * 1.35, bore=0.5, rings=(0.10, 0.16), tris=80, colour=colour * 0.8)
        k.sheet(lambda p, f=frame, r=r: f(p) - T(0, -0.160, 0), (r * 1.1, 0.060, r * 1.0), RUSTY * 1.6, 0.012, tris=44, node="Barrel")
        m.node("Muzzle_%d" % n, spot(far + 0.012, high, z_), "Barrel")
    k.sheet(lambda p: gun(p) - T(-0.004, 0.400, 0), (0.014, 0.022, 0.205), RUSTY * 1.7, 0.008, tris=50, node="Barrel")


# --- the Wreck Garage -----------------------------------------------------------------------------

@sculpture
def orc_wreck_garage(m):
    """A shed that fell over once and was propped up again, with a crane beside it and a buggy on its way out."""
    k = Wrecker(m, 3.94, 0.475)
    k.ground(0.045)
    lean = lambda p: turned(p, (0, 0.045, -0.130), rx=-6, rz=3)
    put = lambda x, y, z, rx=0, ry=0, rz=0: (lambda p: turned(lean(p), (x, y, z), rx, ry, rz))
    # Walls round a hollow, open in front
    k.patchwork(put(-0.395, 0.215, 0), (0.014, 0.235, 0.270), 0.115, 1, tris=150)
    for s, seed in ((1, 2), (-1, 3)):
        k.patchwork(put(-0.185, 0.215, s * 0.262), (0.225, 0.235, 0.014), 0.110, seed, tris=150)
    gate = lambda p: torch.maximum(lean(p)[:, 2].abs() - 0.165, lean(p)[:, 1] - 0.330)
    k.patchwork(put(0.040, 0.225, 0), (0.015, 0.250, 0.275), 0.100, 4, tris=200, hole=gate)
    k.sheet(put(0.052, 0.348, 0), (0.022, 0.022, 0.195), RUSTY * 1.9, 0.010, tris=54)
    for s in (1, -1):
        k.sheet(put(0.052, 0.170, s * 0.182), (0.022, 0.180, 0.020), RUSTY * 1.8, 0.010, tris=54)
        k.logs([[(0.055, 0.03, -0.130 + s * 0.285, 0.026), (0.045, 0.560, -0.100 + s * 0.280, 0.020)], [(-0.400, 0.03, -0.130 + s * 0.280, 0.026), (-0.400, 0.500, -0.090 + s * 0.280, 0.020)]], 90)
    # A forge burning at the back, and the floor lit by it
    m.part("Body", "Main", lambda p: block(lean(p) - T(-0.365, 0.120, 0.040), (0.016, 0.090, 0.120), 0.016), lambda c: hot(c, hexa("ff8a24")), 60)
    k.sheet(put(-0.340, 0.030, 0.040), (0.040, 0.030, 0.140), IRON, 0.010, tris=44)
    # Props where it leans
    k.logs([[(x, 0.03, 0.245, 0.018), (x + 0.02, 0.370, 0.155, 0.015)] for x in (-0.300, -0.100)], 60)
    # Roof: patched iron, and crooked sheets in the clan's colour nailed over it
    roof = put(-0.180, 0.478, 0, rz=7)
    k.patchwork(roof, (0.270, 0.014, 0.310), 0.130, 5, tris=170)
    for x, z, hx, hz, ry, h in ((0.130, -0.170, 0.115, 0.110, 7, 0.022), (0.110, 0.120, 0.120, 0.125, -5, 0.024), (-0.125, 0.010, 0.110, 0.120, 9, 0.022), (-0.130, -0.225, 0.105, 0.070, -6, 0.026)):
        k.sheet(lambda p, x=x, z=z, h=h, ry=ry: turned(roof(p), (x, h, z), 0, ry, 2), (hx, 0.010, hz), WARRED, 0.014, tris=70, team=True)
    k.tyres(-0.245, 0.040, 1, 0.046, y=0.545, lean=3, tris=80)
    k.spikes([((0.085, 0.490, z), (0.150, 0.610, z * 1.05 - 0.01), 0.026) for z in (-0.400, -0.260, -0.020, 0.110)], 34)
    # Chimneys
    for z, top, r in ((-0.300, 0.985, 0.040), (-0.155, 0.900, 0.046)):
        k.pipe((-0.380, top, z), (-0.325, 0.460, z), r, 130, rings=3, colour=RUSTY * 1.5)
        k.sheet(at(-0.330, 0.505, z), (0.064, 0.022, 0.064), RUSTY * 1.9, 0.014, tris=44)
    # Tusks over the gate
    for s in (1, -1):
        k.tusk([(0.115, 0.050, -0.130 + s * 0.235, 0.050), (0.150, 0.220, -0.125 + s * 0.290, 0.050), (0.150, 0.400, -0.120 + s * 0.250, 0.040), (0.135, 0.530, -0.115 + s * 0.140, 0.024), (0.120, 0.580, -0.110 + s * 0.035, 0.004)], 210)
    k.flag(0.085, 0.470, -0.120, 0.062, 0.160)
    # The buggy they are at work on: no drums yet, one wheel still off
    size = 0.400
    hog = Wrecker(Placed(m, lambda p: turned(p, (0.170, 0.050, -0.120), ry=-9) / size, size, "Body", 0.42, 1.1), 1, 1)
    hog_hull(hog, ("Wheel_FL", "Wheel_BL", "Wheel_BR"))
    hog_head(hog, share=1.1)
    k.crate(0.390, 0.035, 0.026, 12)
    k.tyres(0.425, 0.120, 1, 0.060, lean=0, tris=110, thick=0.038)
    # Crane: a lattice mast on a turntable, a jib, a chain, a hook and what was once somebody's truck
    cx, cz = -0.130, 0.345
    k.drum("Body", (cx, 0.075, cz), 0.105, 0.035, RUSTY * 1.7, (0, 1, 0), 90)
    k.sheet(at(cx, 0.150, cz), (0.072, 0.055, 0.072), SUNNY, 0.018, tris=70)
    k.sheet(at(cx, 0.214, cz), (0.060, 0.010, 0.060), WARRED, 0.012, tris=50, team=True)
    legs = [(0.036, 0.036), (0.036, -0.036), (-0.036, 0.036), (-0.036, -0.036)]
    rails = [[(cx + a, 0.180, cz + b, 0.011), (cx + 0.02 + a * 0.7, 0.930, cz + b * 0.7, 0.010)] for a, b in legs]
    for i in range(6):
        y0, y1 = 0.220 + i * 0.115, 0.335 + i * 0.115
        f = lambda y: (cx + 0.02 * (y - 0.18) / 0.75, 1 - 0.3 * (y - 0.18) / 0.75)
        (x0, s0), (x1, s1) = f(y0), f(y1)
        t = 1 if i % 2 else -1
        rails += [[(x0 + side * 0.036 * s0, y0, cz - t * 0.036 * s0, 0.007), (x1 + side * 0.036 * s1, y1, cz + t * 0.036 * s1, 0.007)] for side in (1, -1)]
        rails += [[(x0 - t * 0.036 * s0, y0, cz + side * 0.036 * s0, 0.007), (x1 + t * 0.036 * s1, y1, cz + side * 0.036 * s1, 0.007)] for side in (1, -1)]
    m.part("Body", "Main", tubes(rails, 0.001), lambda c: k.w.iron(c, SUNNY, step(0.60, 0.70, noise(c.p, 18, 2))), 620, None, 170)
    head, nose = (cx + 0.020, 0.945, cz), (0.300, 1.030, cz - 0.030)
    k.drum("Body", head, 0.052, 0.050, RUSTY * 1.8, tris=70)
    jib = along(nose, (cx - 0.120, 0.915, cz + 0.010), (0, 1, 0))
    long = float(length(T(*nose) - T(cx - 0.120, 0.915, cz + 0.010))) / 2
    k.striped("Body", jib, (0.026, long, 0.022), 0.008, (0.02, 0.01), 90, 0.050)
    k.sheet(lambda p: jib(p) - T(0.032, 0.02, 0), (0.007, long * 0.60, 0.030), WARRED, 0.006, tris=50, team=True)
    k.sheet(at(cx - 0.125, 0.895, cz + 0.010, rz=8), (0.052, 0.055, 0.048), hexa("5c5650"), 0.016, tris=60)
    k.horns([((cx + 0.02, 0.975, cz), (cx - 0.01, 1.100, cz), 0.026)], 36)
    k.chain([(cx - 0.100, 0.950, cz), (cx + 0.02, 1.060, cz), (0.200, 1.025, cz - 0.020)], 0.008, tris=50)
    k.drum("Body", (nose[0] - 0.006, nose[1] - 0.012, nose[2]), 0.034, 0.034, RUSTY * 1.9, tris=60)
    hx, hz = nose[0] + 0.020, nose[2]
    k.chain([(hx, 1.010, hz), (hx, 0.700, hz)], 0.013, tris=70, colour=GREY * 1.4)
    m.part("Body", "Main", tubes([spline([(hx, 0.715, hz, 0.018), (hx + 0.036, 0.675, hz, 0.018), (hx + 0.020, 0.625, hz, 0.018), (hx - 0.020, 0.620, hz, 0.014), (hx - 0.034, 0.655, hz, 0.004)], 4)]), lambda c: k.w.iron(c, RUSTY * 2.1, 0 * c.edge), 110)
    spot, turns = (hx - 0.005, 0.505, hz + 0.010), (16, 28, -24)
    wreck(k, at(*spot, *turns))
    # Four chains from the hook to the corners of its frame
    axes = torch.tensor(rotation(*turns), dtype=torch.float32)
    for corner in ((0.150, 0.008, 0.050), (0.150, 0.008, -0.050), (-0.160, -0.040, 0.034), (-0.160, -0.040, -0.034)):
        end = [float(v) for v in T(*spot) + axes @ T(*corner)]
        top = (hx, 0.618, hz)
        k.chain([top, [(a + b) / 2 for a, b in zip(top, end)], end], 0.0095, tris=44, colour=GREY * 1.4)
    # Tyres, drums and bits
    k.tyres(0.400, -0.395, 5, 0.056, tris=260)
    k.tyres(0.285, -0.420, 3, 0.054, tris=180)
    k.tyres(0.415, -0.275, 2, 0.055, tris=130)
    k.tyres(0.120, 0.405, 4, 0.052, lean=2, tris=220)
    k.tyres(0.020, 0.430, 2, 0.050, tris=120)
    for x, z in ((-0.420, 0.300), (-0.425, 0.385), (-0.345, 0.420)):
        k.keg(x, z, 0.034, 0.095, colour=hexa("8a2a1a"))
    k.crate(0.230, 0.420, 0.030, 20)
    k.sheet(at(0.160, 0.090, -0.440, rx=-18), (0.055, 0.060, 0.007), hexa("8a4a1e"), 0.010, tris=36)
    k.horns([((x, 0.04, z), (x * 1.03, 0.170, z * 1.03), 0.020) for x, z in ((0.445, 0.440), (-0.440, 0.440), (-0.445, -0.440), (0.450, -0.170))], 30)


def wreck(k, place):
    """The front half of a truck: a crushed cab, a bare frame, one wheel left."""
    m = k.m
    part = lambda x, y, z, rx=0, ry=0, rz=0: (lambda p: turned(place(p), (x, y, z), rx, ry, rz))
    for s in (1, -1):
        k.sheet(part(-0.020, -0.045, s * 0.034), (0.150, 0.012, 0.010), RUSTY * 1.7, 0.004, tris=40)
    k.sheet(part(0.060, 0.015, 0), (0.062, 0.046, 0.066), hexa("4f6a72"), 0.022, (0.25, 0.15), 110, lamp=None)
    k.sheet(part(0.068, 0.030, 0, rz=10), (0.050, 0.014, 0.071), BLACK, 0.004, tris=44)
    k.sheet(part(-0.060, -0.018, 0.010, rx=12), (0.060, 0.010, 0.060), hexa("8a4a1e"), 0.010, tris=44)
    k.sheet(part(0.140, -0.015, 0, rz=-12), (0.040, 0.030, 0.056), hexa("4f6a72") * 0.9, 0.014, tris=60)
    for x, s in ((0.105, 1), (-0.120, -1), (-0.120, 1)):
        spot = T(x, -0.060, s * 0.070)
        out = lambda p, c=spot: length((place(p) - c)[:, :2])
        m.part("Body", "Main", lambda p, c=spot, o=out: smax(o(p) - 0.046, (place(p) - c)[:, 2].abs() - 0.018, 0.010), lambda c, o=out: (metal(c, RUBBER * 1.2, 0.05, 0.4), over(c, step(0.026, 0.023, o(c.p)), lambda s: k.w.iron(s, hexa("9a5a24"), 0 * s.edge))), 90)


# --- the wall -------------------------------------------------------------------------------------

NAILED = 40  # triangles of a plate: with 44 or 50 the unwrapper makes a sheet 4096 wide and the build fails

def shaded_apart(m, groups):
    """Gives every group of nodes its own soft shadows, for models whose parts are not all shown together."""
    measure, texels, spaces = m._measure_space, m._texels, {}

    def each(lo, hi):
        parts = m.parts
        for group in set(groups.values()):
            m.parts = [part for part in parts if groups[part.node] == group]
            measure(lo, hi)
            spaces[group] = m.space
        m.parts = parts

    def lit(part, *more):
        m.space = spaces[groups[part.node]]
        return texels(part, *more)
    m._measure_space, m._texels = each, lit


@sculpture
def orc_wall(m):
    """A metre of palisade: split logs, a rail in the clan's colour, whatever plates were left over. Its four sides join at the middle."""
    k = Wrecker(m, 1, 0.5)
    m.reach = 1.0
    m.small = "Team", "Main"
    m.nodes = {name: (0, 0, 0) for name in ("Post", "Side_E", "Side_W", "Side_S", "Side_N")}
    shaded_apart(m, {"Post": "post", "Side_E": "along", "Side_W": "along", "Side_S": "across", "Side_N": "across"})
    for name, local, way in (("Side_E", lambda p: p, 1), ("Side_W", lambda p: p, -1), ("Side_S", lambda p: torch.stack([p[:, 2], p[:, 1], -p[:, 0]], 1), 1), ("Side_N", lambda p: torch.stack([p[:, 2], p[:, 1], -p[:, 0]], 1), -1)):
        wall_half(Wrecker(Placed(m, local, 1.0, name), 1, 0.5), way)
    # The post: a squared trunk in an iron boot, with plates nailed round it and a spiked hat
    m.part("Post", "Main", lambda p: block(p - T(0, 0.760, 0), (0.235, 0.760, 0.235), 0.060, bevel=0.012), lambda c: timber(c, hexa("5a4230")), 90, lambda p: 0.006 * noise(p * T(1, 0.1, 1), 34, 3))
    k.sheet(at(0, 0.110, 0), (0.310, 0.110, 0.310), RUSTY * 1.5, 0.060, (0.25, 0.25), 80, "Post")
    for turn, (y, tall, colour) in zip((0, 90, 180, 270), ((0.66, 0.26, RUSTY * 1.8), (0.80, 0.30, hexa("8a4a1e")), (0.72, 0.22, hexa("5c5650")), (0.62, 0.28, AMBERED))):
        k.sheet(lambda p, a=turn, y=y: turned(turned(p, (0, 0, 0), ry=a), (0.248, y, 0.010), rx=4), (0.020, tall, 0.170), colour, 0.020, tris=44, node="Post")
    k.sheet(at(0, 1.220, 0), (0.285, 0.055, 0.285), RUSTY * 1.9, 0.060, tris=70, node="Post")
    k.sheet(at(0, 1.530, 0), (0.300, 0.070, 0.300), WARRED, 0.060, (0.9, 0.9), 90, "Post", True)
    k.spikes([((0, 1.560, 0), (0.015, 1.900, 0), 0.090)], 44, "Post")
    k.spikes([((0.235 * a, 1.500, 0.235 * b), (0.300 * a, 1.700, 0.300 * b), 0.042) for a in (1, -1) for b in (1, -1)], 24, "Post")


def wall_half(k, way):
    """Half a metre of wall from the middle to x = 0.5 way. Everything that crosses a joint has the same outline there."""
    m = k.m
    tops = (1.450, 1.340) if way > 0 else (1.385, 1.430)
    ahead = lambda p: p[:, 0] * way
    inside = lambda p: torch.maximum(-ahead(p), ahead(p) - 0.5)
    which = lambda p: (ahead(p) > 0.25) * 1.0
    off = lambda p: ahead(p) - 0.125 - 0.25 * which(p)
    far = lambda p: ((off(p) / 0.140).abs() ** 3 + (p[:, 2] / 0.170).abs() ** 3 + 1e-9) ** (1 / 3)

    def logs(p):
        top = tops[0] + (tops[1] - tops[0]) * which(p)
        d = (far(p) - 1) * 0.130
        return smax(smax(d, (p[:, 1] - top + 0.190 * far(p)) * 0.75, 0.008).maximum(-p[:, 1] - 0.02), inside(p), 0.001)

    def bark(c):
        timber(c, hexa("5a4230"))
        c.albedo = c.albedo * (0.80 + 0.40 * scatter(which(c.p), which(c.p) * 0 + way))[:, None]
        c.albedo = c.albedo * (1 - 0.65 * step(0.095, 0.124, off(c.p).abs()))[:, None]
        c.albedo = mix(c.albedo, hexa("a88660").expand(len(c.p), 3), step(1.16, 1.26, c.p[:, 1]) * 0.55)  # cut to a point
    m.part("Side", "Main", logs, bark, 150, lambda p: 0.006 * noise(p * T(1, 0.1, 1), 34, 3), 120)
    # Rails on both faces, the upper one painted; their joints fall where the pieces meet
    joint = lambda p: torch.maximum(step(0.485, 0.495, ahead(p)), step(0.015, 0.005, ahead(p)))
    bolts = lambda p: step(0.018, 0.013, length(torch.stack([(ahead(p) - 0.25).abs() - 0.19, (p[:, 1] - 1.130) * 1.0], 1)))

    def rail(p, y, high, deep):
        return smax(block(torch.stack([p[:, 0] * 0, p[:, 1] - y, p[:, 2]], 1), (1.0, high, deep), 0.018, bevel=0.005), inside(p), 0.001)
    m.part("Side", "Team", lambda p: rail(p, 1.130, 0.050, 0.205), lambda c: (k.w.iron(c, TEAM, bolts(c.p)), setattr(c, "albedo", c.albedo * (1 - 0.6 * joint(c.p))[:, None])), 40, lambda p: 0.008 * bolts(p) - 0.004 * joint(p))
    m.part("Side", "Main", lambda p: rail(p, 0.330, 0.045, 0.195), lambda c: (k.w.iron(c, RUSTY * 1.8, 0 * c.edge), setattr(c, "albedo", c.albedo * (1 - 0.6 * joint(c.p))[:, None])), 36)
    # A plate nailed on each face, no two of the four alike, and a spike beside it
    for s in (1, -1):
        x, y, wide, tall, tilt, colour = {(1, 1): (0.235, 0.740, 0.190, 0.210, 5, hexa("8a4a1e")), (1, -1): (0.260, 0.660, 0.170, 0.170, -7, hexa("5c5650")),
                                          (-1, 1): (0.255, 0.670, 0.175, 0.170, -6, hexa("6a5c50")), (-1, -1): (0.240, 0.750, 0.190, 0.200, 4, RUSTY * 1.9)}[way, s]
        k.sheet(at(way * x, y, s * 0.178, rz=tilt), (wide, tall, 0.014), colour, 0.030, tris=NAILED)
        k.spikes([((way * 0.250, 0.480, s * 0.170), (way * 0.255, 0.600, s * 0.360), 0.045), ((way * 0.125, 0.960, s * 0.160), (way * 0.120, 1.040, s * 0.310), 0.034)], 20)
