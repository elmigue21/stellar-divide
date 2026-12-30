"""The rest of the human force: the Vanguard's armour with other gear, and the two walking machines."""
from math import cos, pi, sin

import torch

from .human_vanguard import BLUE, GOLD, GUN, PLATE, TEAM, UNDER, Power, at, slats
from .sculpt import (T, along, block, bump, cells, cloth, cylinder, drape, ellipsoid, hexa, length, metal, mix, noise, over, sculpture, shine,
                     smax, smin, spline, step, tubes, turned, weathered)

AMBER, BLACK, CLOAK, BRASS, FIRE = (hexa(c) for c in ("ffa02e", "23262c", "6a6156", "d59a35", "ff7a1c"))


def strokes(points, wide):
    """Distance, in the face of a plate (up, side), to lines drawn on it."""
    def line(q, a, b):
        a, d = T(*a), T(*b) - T(*a)
        v = q - a
        return length(v - ((v @ d) / (d @ d)).clamp(0, 1)[:, None] * d)
    return lambda q: torch.stack([line(q, a, b) for run in points for a, b in zip(run, run[1:])], 1).amin(1) - wide


def wings(q, size):
    """The winged arrow of the humans on a face (up, side): below 0 inside it."""
    u, v = q[:, 0] / size, q[:, 1].abs() / size
    arrow = torch.maximum(v - 0.14 * (1.05 - u).clamp(0, 0.75), torch.maximum(u - 1.05, -0.95 - u))
    feather = lambda a, b, long: torch.stack([(u - a - 0.75 * v).abs() - 0.10 * (1.25 - v), 0.22 - v, v - long], 1).amax(1)
    return torch.stack([arrow, feather(-0.05, 0, 0.95), feather(-0.42, 0, 0.72), feather(-0.76, 0, 0.48)], 1).amin(1) * size * 0.7


class Trooper(Power):
    """A soldier with a weapon. In a weapon's frame x is up, y runs towards the muzzle and z to the side."""

    def slab(self, node, place, half, cut=0.02, taper=(0, 0), colour=PLATE, tris=60, team=False, **more):
        if not team:
            return self.plate(node, place, half, cut, taper, colour=colour, tris=tris, **more)
        rim = lambda q: bump((torch.stack([q[:, 0].abs() - half[0], q[:, 1].abs() - half[1], q[:, 2].abs() - half[2]], 1).topk(2, 1).values[:, 1] + 0.012), 0.002)
        self.m.part(node, "Team", lambda p: block(place(p), half, cut, taper, bevel=0.005),
                    lambda c: (weathered(c, TEAM, 0.55), setattr(c, "albedo", c.albedo * (1 - 0.45 * rim(place(c.p)))[:, None])), tris, lambda p: -0.002 * rim(place(p)))

    def box(self, node, f, centre, half, cut=0.012, colour=GUN, tris=50, **more):
        return self.slab(node, lambda p: f(p) - T(*centre), half, cut, colour=colour, tris=tris, groove=0.007, **more)

    def pipe(self, node, f, up, side, y0, y1, radius, bore=0.6, colour=GUN, tris=80, light=None, rings=(), trim=None, flare=0.0):
        mid, half = (y0 + y1) / 2, (y1 - y0) / 2
        q = lambda p: f(p) - T(up, mid, side)
        r = lambda v: length(v[:, [0, 2]])
        wide = lambda v: radius * (1 + flare * step(-half, half, v[:, 1]))
        hoop = lambda v: torch.stack([step(0.014, 0.011, (v[:, 1] + mid - y).abs()) for y in rings], 1).amax(1) if rings else v[:, 0] * 0

        def shape(p):
            v = q(p)
            tube = smax(r(v) - wide(v) - 0.14 * radius * hoop(v), v[:, 1].abs() - half, 0.004)
            return smax(tube, -smax(r(v) - wide(v) * bore, half * 0.5 - v[:, 1], 0.003), 0.003) if bore else tube

        def paint(c):
            v = q(c.p)
            weathered(c, colour, 0.6)
            if rings:
                over(c, hoop(v), weathered, trim if trim is not None else UNDER * 1.5, 0.5)
            if bore:
                inside = step(bore * 1.03, bore * 0.98, r(v) / wide(v)) * (v[:, 1] > half * 0.4)
                over(c, inside, metal, UNDER * 0.6, 0.2, 0.2)
                if light is not None:
                    over(c, inside * step(half * 0.98, half * 0.8, v[:, 1]), shine, light)
        self.m.part(node, "Main", shape, paint, tris)

    def cuisses(self, shins=False):
        """Team-coloured plates on the thighs, for the legs of `stand`, and on the shins of the heavier ones."""
        for name, s, knee in (("LegL", -1, self.knees[0]), ("LegR", 1, self.knees[1])):
            thigh = along((0.0, 0.79, s * 0.105), knee)
            self.slab(name, lambda p, f=thigh, s=s: f(p) - T(0.034, 0.020, s * 0.034), (0.088, 0.070, 0.082), 0.036, (-0.12, -0.12), tris=70, team=True)
            if shins:
                shin = along(knee, (knee[0] - 0.070, 0.110, knee[2] * 1.25))
                self.slab(name, lambda p, f=shin: f(p) - T(0.052, -0.010, 0), (0.040, 0.125, 0.074), 0.020, (-0.10, -0.10), tris=50, team=True)

    def stand(self, wide=1.0, stride=0.0):
        """Legs planted apart."""
        self.knees = (0.075 + stride, 0.450, -0.160 * wide), (0.035 - stride, 0.450, 0.165 * wide)
        self.leg("LegL", -1, self.knees[0], (0.010 + stride, -0.205 * wide))
        self.leg("LegR", 1, self.knees[1], (-0.045 - stride, 0.210 * wide))

    def pads(self, node="Body"):
        for s in (1, -1):
            self.shoulder(node, s)

    def both_arms(self, right, left, elbows=((-0.060, 0.900, 0.400), (0.080, 0.900, -0.360))):
        """Both arms on one joint, so that neither hand leaves the weapon."""
        self.m.node("ArmR", (0, 1.15, 0))
        self.arm("ArmR", 1, elbows[0], right)
        self.arm("ArmR", -1, elbows[1], left)

    def one_arm(self, node, s, elbow, hand):
        self.m.node(node, (0, 1.15, s * 0.30))
        self.arm(node, s, elbow, hand)

    def pouches(self, yaws=(75, 105, 140)):
        for s in (1, -1):
            for yaw in yaws:
                place = lambda p, a=-s * yaw: turned(turned(p, (0, 0.835, 0), ry=a), (0.165, 0, 0))
                self.slab("Body", place, (0.026, 0.044, 0.034), 0.012, colour=UNDER * 2.0, tris=36, groove=0.007)

    def ribbon(self, node, path, thick, colour=UNDER * 1.3, tris=90, gap=0.022):
        """A ribbed hose."""
        f = tubes([[(*p, thick) for p in path]], 0.01)
        self.m.part(node, "Main", f, lambda c: metal(c, colour, 0.3, 0.4), tris, lambda p: -0.004 * slats(f(p, True)[1][:, 1], gap))


def trooper(m, scale, reach=1.0):
    m.scale, m.reach = scale, reach
    return Trooper(m)


@sculpture
def human_breacher(m):
    """Braced behind a black shield as tall as a door, a short shotgun in the other hand."""
    k = trooper(m, (0.98, 1.0, 0.98))
    k.torso()
    k.helmet()
    k.pads()
    k.one_arm("ArmL", -1, (0.060, 0.930, -0.400), (0.260, 0.850, -0.370))
    k.one_arm("ArmR", 1, (-0.080, 0.900, 0.400), (0.150, 0.790, 0.390))
    # The shield, its face forwards and a little out
    face = at(0.360, 0.760, -0.340, ry=10, rz=4)
    edge = lambda q: torch.stack([q[:, 2].abs() - 0.250, q[:, 1].abs() - 0.560, (q[:, 1].abs() + 0.95 * q[:, 2].abs() - 0.665) * 0.725], 1).amax(1)
    slab = lambda p: smax(face(p)[:, 0].abs() - 0.024, edge(face(p)), 0.012)
    lip = lambda q: step(-0.034, -0.030, edge(q))
    sign = lambda q: wings(torch.stack([q[:, 1] - 0.14, q[:, 2]], 1), 0.205)

    def paint(c):
        q = face(c.p)
        weathered(c, BLACK * 1.25, 0.8, "6a6e74")
        crack = bump(noise(c.p, 5, 2) - 0.5, 0.004) * 0.4
        c.albedo = c.albedo * (1 - crack)[:, None]
        over(c, lip(q), weathered, GOLD * 0.80, 0.8)
        over(c, step(0.0015, -0.0015, sign(q)) * (q[:, 0] > 0), weathered, hexa("e6e8ea"), 0.4)
    m.part("ArmL", "Main", slab, paint, 220, lambda p: 0.007 * lip(face(p)) + 0.004 * step(0.002, -0.002, sign(face(p))) * (face(p)[:, 0] > 0), 130, 1.5)
    for y in (-0.36, 0.46):  # bands in the team's colour above and below the sign
        m.part("ArmL", "Team", lambda p, y=y: smax(slab(p) - 0.006, torch.maximum((face(p)[:, 1] - y).abs() - 0.040, edge(face(p)) + 0.036), 0.003), lambda c: weathered(c, TEAM, 0.6), 60)
    k.slab("ArmL", lambda p: face(p) - T(-0.055, 0.070, 0), (0.040, 0.090, 0.060), 0.020, colour=GUN, tris=44)
    # The shotgun
    f = along((0.560, 0.660, 0.330), (0.020, 0.860, 0.400), (0, 1, 0))
    k.box("ArmR", f, (0.0, -0.110, 0), (0.044, 0.130, 0.032), 0.014, tris=70)
    k.box("ArmR", f, (-0.060, -0.140, 0), (0.044, 0.026, 0.022), 0.008, UNDER * 1.6)
    k.box("ArmR", f, (-0.022, 0.110, 0), (0.030, 0.070, 0.034), 0.012, UNDER * 1.9)
    k.pipe("ArmR", f, 0.018, 0, 0.0, 0.310, 0.026, 0.66, tris=90, rings=(0.29,))
    k.pipe("ArmR", f, -0.026, 0, 0.0, 0.260, 0.018, 0.6, tris=60)
    k.box("ArmR", f, (0.056, -0.110, 0), (0.014, 0.080, 0.014), 0.005, GOLD, 30)
    k.pouches((80, 115))
    k.stand(1.15, 0.03)
    k.cuisses()


@sculpture
def human_juggernaut(m):
    """An exosuit with a tiny sunk head and enormous shoulders, a gold-faced hammer held low across it."""
    k = trooper(m, (1.10, 1.02, 1.12))
    m.thrift = 0.86
    k.torso()
    k.helmet("Body", -0.035, 0.80)
    # A hull over the chest, and shoulders that rise above the head line
    hull = at(0.030, 1.120, 0, rz=-6)
    k.slab("Body", hull, (0.155, 0.110, 0.205), 0.060, (-0.10, -0.18), tris=130, light=lambda q: step(0.024, 0.020, length(torch.stack([q[:, 1] - 0.012, q[:, 2]], 1))) * (q[:, 0] > 0.10))
    for s in (1, -1):
        k.slab("Body", at(0.150, 1.165, s * 0.115, ry=-s * 14, rz=-10), (0.040, 0.050, 0.070), 0.022, tris=60, team=True)
        k.slab("Body", at(-0.090, 1.290, s * 0.130, rx=s * 10), (0.090, 0.050, 0.070), 0.030, tris=60)
        pad = lambda p, s=s: turned(p, (-0.010, 1.245, s * 0.365), rx=-s * 10)
        shape = k.slab("Body", pad, (0.165, 0.130, 0.125), 0.075, (0.18, 0.12), tris=170, bevel=0.030, groove=0.020)
        k.inlay("Body", shape, lambda p, f=pad, s=s: torch.stack([f(p)[:, 0].abs() - 0.085, (f(p)[:, 1] - 0.050).abs() - 0.085, -s * f(p)[:, 2] - 0.030], 1).amax(1), 100)
        m.part("Body", "Main", lambda p, f=pad, s=s, shape=shape: smax(shape(p) - 0.007, torch.maximum((f(p)[:, 1] + 0.075).abs() - 0.010, -f(p)[:, 0].abs() * 0 - s * f(p)[:, 2]), 0.003), lambda c: weathered(c, GOLD, 0.7), 70)
        k.slab("Body", at(-0.010, 1.080, s * 0.400, rx=-s * 6), (0.105, 0.050, 0.075), 0.034, tris=60, colour=GUN)
    k.both_arms((0.240, 0.780, 0.340), (0.330, 0.700, -0.090), ((-0.060, 0.900, 0.450), (0.130, 0.900, -0.420)))
    for elbow, hand in (((-0.060, 0.900, 0.450), (0.240, 0.780, 0.340)), ((0.130, 0.900, -0.420), (0.330, 0.700, -0.090))):
        fore = along(elbow, hand)
        k.slab("ArmR", lambda p, f=fore: f(p) - T(0, 0.020, 0), (0.098, 0.115, 0.098), 0.044, (0.12, 0.12), tris=100)
        k.slab("ArmR", lambda p, f=fore: f(p) - T(0.088, 0.030, 0), (0.022, 0.060, 0.045), 0.014, tris=44, team=True)
    # The hammer: the haft slopes down to a claw-faced head of gold on dark steel
    haft = along((0.470, 0.500, -0.420), (0.190, 0.860, 0.560), (0, 1, 0))
    k.pipe("ArmR", haft, 0, 0, -0.545, 0.480, 0.027, 0, GUN * 0.9, 90, rings=(-0.52, -0.30, 0.20, 0.30), trim=GOLD)
    head = lambda p: haft(p) - T(-0.020, 0.500, 0)
    k.slab("ArmR", head, (0.150, 0.095, 0.105), 0.034, tris=110, colour=GUN * 1.2)
    k.slab("ArmR", lambda p: head(p) - T(0.150, 0, 0), (0.030, 0.075, 0.085), 0.020, tris=60)
    for y in (1, -1):
        gold = lambda p, y=y: head(p) - T(-0.145, y * 0.055, 0)
        m.part("ArmR", "Main", lambda p, f=gold, y=y: block(turned(f(p), (0, 0, 0), rz=-y * 12), (0.100, 0.046, 0.128), 0.022, (-0.14, 0), bevel=0.004),
               lambda c: (weathered(c, GOLD * 1.12, 0.5, "fff0c0"), setattr(c, "glow", (GOLD * 0.35).expand(len(c.p), 3) * step(0.0, 0.6, c.edge)[:, None])), 80)
    k.stand(1.28, 0.03)
    k.cuisses()
    for name, s, knee in (("LegL", -1, k.knees[0]), ("LegR", 1, k.knees[1])):
        k.slab(name, at(knee[0] + 0.030, 0.290, knee[2] + s * 0.016), (0.100, 0.130, 0.098), 0.044, (-0.10, -0.08), tris=100)


@sculpture
def human_rifleman(m):
    """The line infantry: slim, an amber face plate and an assault rifle held across the chest."""
    k = trooper(m, (0.95, 1.03, 0.90))
    k.torso()
    k.helmet(visor=AMBER)
    k.pads()
    k.both_arms((0.200, 0.900, 0.250), (0.420, 0.900, -0.060))
    f = along((0.820, 0.830, -0.020), (-0.020, 1.060, 0.240), (0, 1, 0))
    k.box("ArmR", f, (-0.008, -0.340, 0), (0.050, 0.090, 0.024), 0.016, GUN, 60)
    k.box("ArmR", f, (0.0, -0.130, 0), (0.050, 0.140, 0.034), 0.014, GUN * 1.2, 80)
    k.box("ArmR", f, (-0.090, -0.050, 0), (0.060, 0.030, 0.020), 0.008, UNDER * 1.7)
    k.box("ArmR", f, (-0.075, -0.190, 0), (0.040, 0.022, 0.018), 0.008, UNDER * 1.7)
    k.box("ArmR", f, (0.0, 0.110, 0), (0.036, 0.110, 0.034), 0.014, GUN, 60)
    k.box("ArmR", f, (0.072, -0.110, 0), (0.022, 0.070, 0.016), 0.008, UNDER * 1.8)
    k.box("ArmR", f, (0.004, -0.130, 0.034), (0.010, 0.060, 0.006), 0.003, BLUE, 24)
    k.pipe("ArmR", f, 0.006, 0, 0.18, 0.420, 0.018, 0.6, rings=(0.385,), tris=70)
    k.pouches()
    k.stand()
    k.cuisses()


@sculpture
def human_marksman(m):
    """A hooded sniper in a long torn cloak, with a rifle as long as his body is tall."""
    k = trooper(m, (0.94, 1.06, 0.90))
    k.torso()
    k.pads()
    # A dark mask with two blue eyes deep in a pointed hood
    m.part("Body", "Main", lambda p: ellipsoid(p, (0.020, 1.345, 0), (0.078, 0.105, 0.070)), lambda c: metal(c, UNDER * 0.8, 0.3, 0.3), 90)
    for s in (1, -1):
        m.part("Body", "Main", lambda p, s=s: block(turned(p, (0.093, 1.362, s * 0.030), rx=s * 14), (0.012, 0.008, 0.019), 0.005), lambda c: shine(c, BLUE), 30, density=1.4)
    hood = lambda p: smin(ellipsoid(p, (-0.012, 1.360, 0), (0.128, 0.150, 0.118)), tubes([[(0.050, 1.460, 0, 0.055), (-0.060, 1.490, 0, 0.050), (-0.170, 1.430, 0, 0.012)], [(-0.015, 1.225, 0.120, 0.075), (-0.060, 1.235, 0, 0.090), (-0.015, 1.225, -0.120, 0.075)]], 0.05)(p), 0.05)
    hole = lambda p: torch.maximum(ellipsoid(p, (0.150, 1.340, 0), (0.150, 0.135, 0.080)), (p[:, 1] - 1.480) * 0.8 + 1.1 * p[:, 2].abs())
    rough = lambda p: noise(p * T(1, 0.35, 1), 24, 2)

    def cloaked(c, low=0.2):
        cloth(c, CLOAK, 0.7)
        c.albedo = c.albedo * (0.72 + 0.50 * rough(c.p))[:, None]
    m.part("Body", "Main", lambda p: smax(hood(p), -hole(p), 0.010), lambda c: (cloaked(c), over(c, step(0.018, 0.014, hole(c.p)), cloth, CLOAK * 0.55)), 330, lambda p: 0.006 * rough(p))
    tatter = lambda u: 0.055 * torch.sin(u * 13 + 1).abs() + 0.05 * torch.sin(u * 29).abs()
    back = drape(1.235, 0.200, (0.240, 0.400), (-0.245, -0.420), 0.12, 9, 0.022, tatter, cols=14)
    m.hang("Loose_Cape_1", back.pivot)
    m.part("Loose_Cape_1", "Main", back.shape, cloaked, 0, sway=back.sway, sheet=back.sheet)
    mark = drape(1.150, 0.480, (0.130, 0.165), (-0.285, -0.415), 0.020, 3.4, 0.010, lambda u: 0.05 * u.abs(), cols=4)
    m.part("Loose_Cape_1", "Team", mark.shape, lambda c: (cloth(c, TEAM, 0.7), over(c, step(0.0, -0.003, wings(torch.stack([c.p[:, 1] - 0.86, c.p[:, 2]], 1), 0.10)), cloth, TEAM * 0.40)), 0, sway=back.sway, sheet=mark.sheet)
    # Wings of the cloak over both sides, open in front
    for s in (1, -1):
        path = [(-0.060, 1.215, s * 0.300), (-0.090, 0.900, s * 0.440), (-0.120, 0.560, s * 0.480), (-0.150, 0.300, s * 0.500)]
        side = along(path[0], path[-1], (0, 0, s))
        sheet = lambda p, f=side: smax((f(p)[:, 0] - 0.030 * torch.cos(f(p)[:, 1] * 3.2) - 0.014 * torch.sin(f(p)[:, 2] * 45 + 2)).abs() * 0.75 - 0.010,
                                      torch.maximum(f(p)[:, 2].abs() - 0.120 - 0.10 * (0.45 - f(p)[:, 1]).clamp(0, 1), torch.maximum(f(p)[:, 1] - 0.46, -f(p)[:, 1] - 0.47 + 0.06 * torch.sin(f(p)[:, 2] * 30).abs() + 0.05 * torch.sin(f(p)[:, 2] * 71).abs())), 0.006) * 0.8
        m.part("Body", "Main", sheet, cloaked, 170)
    k.both_arms((0.200, 0.930, 0.250), (0.480, 0.900, -0.020))
    f = along((1.170, 0.780, -0.030), (-0.060, 1.110, 0.240), (0, 1, 0))
    k.box("ArmR", f, (-0.010, -0.560, 0), (0.052, 0.080, 0.024), 0.018, GUN, 60)
    k.box("ArmR", f, (0.004, -0.420, 0), (0.026, 0.100, 0.020), 0.008, UNDER * 1.8)
    k.box("ArmR", f, (0.0, -0.250, 0), (0.046, 0.140, 0.032), 0.014, GUN * 1.2, 80)
    k.box("ArmR", f, (-0.074, -0.230, 0), (0.044, 0.028, 0.018), 0.008, UNDER * 1.7)
    k.box("ArmR", f, (0.0, 0.020, 0), (0.030, 0.140, 0.030), 0.012, GUN, 60)
    k.pipe("ArmR", f, 0.006, 0, 0.12, 0.590, 0.017, 0.6, rings=(0.22, 0.36), tris=80)
    k.pipe("ArmR", f, 0.006, 0, 0.560, 0.660, 0.028, 0.6, tris=60, rings=(0.59, 0.63))
    k.box("ArmR", f, (0.062, -0.230, 0), (0.024, 0.024, 0.012), 0.005, tris=24)
    k.pipe("ArmR", f, 0.104, 0, -0.360, -0.120, 0.027, 0, tris=60, rings=(-0.33,))
    k.pipe("ArmR", f, 0.104, 0, -0.150, -0.050, 0.041, 0.8, tris=80, light=BLUE)
    k.stand(0.88)


@sculpture
def human_suppressor(m):
    """A broad gunner: a belt-fed machine gun at the hip and a loop of brass hanging from it."""
    k = trooper(m, (1.03, 1.0, 1.06))
    k.torso()
    k.helmet("Body", -0.010, 0.84)
    k.pads()
    for s in (1, -1):
        k.slab("Body", at(-0.005, 1.262, s * 0.300, rx=-s * 20), (0.105, 0.030, 0.090), 0.026, tris=70, team=True)
    k.both_arms((0.170, 0.800, 0.330), (0.470, 0.830, -0.010), ((-0.090, 0.900, 0.420), (0.120, 0.900, -0.360)))
    f = along((0.960, 0.780, 0.060), (-0.040, 0.910, 0.330), (0, 1, 0))
    k.box("ArmR", f, (0.0, -0.250, 0), (0.066, 0.200, 0.050), 0.018, GUN * 1.15, 90)
    k.box("ArmR", f, (0.082, -0.200, 0), (0.026, 0.090, 0.022), 0.008, UNDER * 1.8)
    k.box("ArmR", f, (0.0, 0.020, 0), (0.050, 0.100, 0.046), 0.016, GUN, 70)
    k.pipe("ArmR", f, 0.012, 0, 0.05, 0.400, 0.036, 0, UNDER * 1.9, 100, rings=(0.12, 0.18, 0.24, 0.30, 0.36))
    k.pipe("ArmR", f, 0.012, 0, 0.36, 0.520, 0.023, 0.6, tris=60, rings=(0.50,))
    k.pipe("ArmR", f, -0.044, 0, 0.05, 0.330, 0.014, 0, tris=40)
    k.box("ArmR", f, (-0.090, -0.330, 0), (0.044, 0.026, 0.020), 0.008, UNDER * 1.7)
    # The belt: brass rounds side by side along a hanging loop
    loop = spline([(0.360, 0.800, 0.150, 0), (0.385, 0.640, 0.130, 0), (0.365, 0.510, 0.060, 0), (0.300, 0.470, -0.030, 0), (0.220, 0.530, -0.110, 0), (0.165, 0.700, -0.140, 0)], 5)
    points = torch.tensor([p[:3] for p in loop], dtype=torch.float32)
    far = torch.cat([torch.zeros(1), length(points[1:] - points[:-1]).cumsum(0)])
    count = int(far[-1] / 0.030)
    rounds = []
    for n in range(count + 1):
        d = far[-1] * n / count
        i = min(int((far <= d).sum()) - 1, len(points) - 2)
        spot = points[i] + (points[i + 1] - points[i]) * ((d - far[i]) / (far[i + 1] - far[i]))
        way = (points[i + 1] - points[i]) / length(points[i + 1] - points[i])
        side = torch.linalg.cross(way, T(1, 0.2, 0.3))
        side = side / length(side)
        rounds.append([(*(spot + side * 0.050).tolist(), 0.0135), (*(spot - side * 0.020).tolist(), 0.0125), (*(spot - side * 0.055).tolist(), 0.004)])
    shells = tubes(rounds, 0.001)
    m.part("Body", "Main", shells, lambda c: metal(c, BRASS * 1.1, 0.9, 0.4), 460, grid=150, density=1.2)
    k.slab("Body", at(-0.020, 0.760, 0.235), (0.090, 0.085, 0.045), 0.020, colour=UNDER * 2.0, tris=50)
    k.pouches((90, 130))
    k.stand(1.22)
    k.cuisses()


@sculpture
def human_aegis(m):
    """A white and blue guard behind a tall pane of blue energy in a white frame."""
    k = trooper(m, (1.27, 1.32, 1.25), 1.25)
    k.torso()
    k.helmet()
    k.pads()
    k.one_arm("ArmL", -1, (0.060, 0.930, -0.400), (0.250, 0.840, -0.360))
    k.one_arm("ArmR", 1, (-0.050, 0.905, 0.400), (0.110, 0.720, 0.390))
    face = at(0.365, 0.720, -0.335, ry=12, rz=4)
    edge = lambda q: torch.stack([q[:, 2].abs() - 0.255, q[:, 1].abs() - 0.590, (q[:, 1].abs() + 1.15 * q[:, 2].abs() - 0.735) * 0.656], 1).amax(1)

    def framed(c):
        weathered(c, hexa("cfd3d8"), 0.5)
        over(c, bump(edge(face(c.p)) + 0.006, 0.004) * 0.8, shine, BLUE)
    m.part("ArmL", "Main", lambda p: smax(smax(face(p)[:, 0].abs() - 0.022, edge(face(p)), 0.008), -(edge(face(p)) + 0.032), 0.004), framed, 260, grid=130)

    def energy(c):
        q = face(c.p)
        first, second, tone = cells(torch.stack([q[:, 1], q[:, 2], q[:, 0] * 0], 1), 5.6)
        cell = step(0.075, 0.015, second - first)
        core = length(q[:, 1:] - T(0.02, 0))
        shine(c, hexa("1d55b8"))
        haze = 0.22 + 0.25 * noise(c.p, 6, 2) + 0.30 * step(-0.12, -0.02, edge(q)) + 0.10 * tone
        c.glow = hexa("2a78f0") * haze[:, None] + hexa("6cc4ff") * (cell * (0.55 + 0.45 * step(0.35, 0.05, core)))[:, None] + hexa("e6f6ff") * (step(0.050, 0.020, core) + 0.6 * bump(core - 0.072, 0.007))[:, None]
        c.glow = c.glow.clamp(0, 1)
    m.part("ArmL", "Main", lambda p: smax(face(p)[:, 0].abs() - 0.009, edge(face(p)) + 0.028, 0.002), energy, 60, grid=130, density=1.5)
    k.slab("ArmL", lambda p: face(p) - T(-0.050, 0.110, 0), (0.036, 0.070, 0.050), 0.018, colour=GUN, tris=40)
    for s in (1, -1):
        k.slab("Body", at(0.140, 1.150, s * 0.105, ry=-s * 20, rz=-10), (0.030, 0.044, 0.062), 0.018, tris=50, team=True)
    k.stand(1.10)
    k.cuisses(True)


@sculpture
def human_demolisher(m):
    """A big launcher on the shoulder, both hands up on it and his head beside the tube."""
    k = trooper(m, (1.22, 1.24, 1.22), 1.25)
    tan = hexa("c2b49b")
    k.torso()
    k.helmet("Body", 0.0, 0.88)
    k.shoulder("Body", -1)
    k.slab("Body", at(-0.005, 1.130, 0.310, rx=-14), (0.110, 0.055, 0.095), 0.040, (0.2, 0.14), colour=tan, tris=100)
    k.slab("Body", at(0.006, 1.092, 0.420, rx=-52), (0.090, 0.014, 0.062), 0.016, tris=44, team=True)
    m.node("Turret", (0, 1.22, 0.16))
    for s, elbow, hand in ((1, (0.130, 1.040, 0.470), (0.200, 1.262, 0.330)), (-1, (0.260, 1.060, -0.170), (0.430, 1.285, 0.200))):
        k.arm("Turret", s, elbow, hand)
    f = along((0.780, 1.370, 0.265), (-0.560, 1.370, 0.285), (0, 1, 0))
    k.pipe("Turret", f, 0, 0, -0.42, 0.18, 0.070, 0, GUN * 1.1, 130, rings=(-0.20, -0.02, 0.15), trim=GOLD * 0.8)
    k.pipe("Turret", f, 0, 0, 0.14, 0.560, 0.042, 0.62, GUN, 100, rings=(0.30, 0.42), trim=UNDER * 1.6)
    k.pipe("Turret", f, 0, 0, 0.540, 0.670, 0.056, 0.66, GUN * 0.8, 90, light=AMBER, rings=(0.655,), trim=GOLD)
    # The open bell at the back faces the other way
    back = lambda p: f(p) * T(1, -1, -1)
    k.pipe("Turret", back, 0, 0, 0.36, 0.66, 0.080, 0.70, GUN * 0.9, 130, light=FIRE * 0.7, rings=(0.44, 0.64), trim=GOLD, flare=0.42)
    k.box("Turret", f, (0.085, -0.020, 0), (0.030, 0.110, 0.034), 0.012, tan, 60)
    k.box("Turret", f, (0.060, 0.060, -0.090), (0.036, 0.070, 0.024), 0.010, UNDER * 1.9)
    k.box("Turret", f, (-0.090, -0.150, 0), (0.030, 0.090, 0.060), 0.014, GUN)
    k.slab("Turret", lambda p: f(p) - T(0, -0.110, 0.074), (0.052, 0.200, 0.016), 0.012, tris=40, team=True)
    for yaw in (60, 95, 130, -60, -95, -130):  # grenades at the belt
        spot = 0.190 * cos(yaw * pi / 180), 0.800, 0.215 * sin(yaw * pi / 180)
        m.part("Body", "Main", lambda p, c=spot: smin(ellipsoid(p, c, (0.034, 0.046, 0.034)), cylinder(p, (c[0], c[1] + 0.050, c[2]), (0, 1, 0), 0.014, 0.016, 0.004), 0.008),
               lambda c, y=spot: (weathered(c, hexa("4d5340"), 0.7), over(c, step(0.007, 0.004, (c.p[:, 1] - 0.800).abs()), weathered, GOLD)), 50)
    k.stand(1.22, 0.04)
    k.cuisses(True)
    for name, knee in (("LegL", k.knees[0]), ("LegR", k.knees[1])):
        k.slab(name, at(knee[0] + 0.080, knee[1] + 0.010, knee[2], rz=6), (0.044, 0.088, 0.080), 0.036, (0, 0.10), colour=tan, tris=70)


@sculpture
def human_incinerator(m):
    """A heavy soldier with glowing fuel tanks and a flamethrower at the hip."""
    k = trooper(m, (1.27, 1.29, 1.29), 1.25)
    k.torso()
    k.helmet("Body", 0.0, 0.88)
    k.pads()
    scorched = hexa("8f8a83")
    for s in (1, -1):
        tank = lambda p, s=s: turned(p, (-0.255, 1.170, s * 0.092), rx=s * 4)
        body = lambda q: smax(length(q[:, [0, 2]]) - 0.076, torch.sqrt(q[:, 1] ** 2 + 0.6 * (q[:, 0] ** 2 + q[:, 2] ** 2)) - 0.205, 0.02)
        hot = lambda q: step(0.022, 0.016, ((q[:, 1] + 0.02).abs() - 0.060).abs()) * (q[:, 0] < 0.03)

        def paint(c, f=tank):
            q = f(c.p)
            weathered(c, hexa("5a3b2c"), 0.8)
            over(c, step(0.012, 0.009, (q[:, 1].abs() - 0.140).abs()), weathered, GUN)
            over(c, hot(q), shine, FIRE)
            c.glow = c.glow + FIRE * (0.30 * step(0.05, 0.20, q[:, 1]))[:, None]
        m.part("Body", "Main", lambda p, f=tank: body(f(p)), paint, 150, lambda p, f=tank: -0.005 * hot(f(p)))
        flame = tubes([spline([(-0.255, 1.360, s * 0.095, 0.028), (-0.270, 1.420, s * 0.090, 0.022), (-0.245, 1.480, s * 0.105, 0.003)], 3)], 0.01)
        m.part("Body", "Main", flame, lambda c: (shine(c, FIRE), setattr(c, "glow", mix(hexa("ffd060").expand(len(c.p), 3), FIRE.expand(len(c.p), 3), step(1.37, 1.44, c.p[:, 1])))), 50)
    k.slab("Body", at(-0.215, 1.080, 0), (0.050, 0.060, 0.170), 0.022, colour=GUN, tris=60)
    k.ribbon("Body", spline([(-0.270, 0.985, 0.110), (-0.300, 0.850, 0.260), (-0.200, 0.720, 0.420), (-0.050, 0.760, 0.440), (0.060, 0.850, 0.370)], 4), 0.026, tris=130)
    k.both_arms((0.160, 0.800, 0.330), (0.460, 0.830, -0.010), ((-0.090, 0.900, 0.420), (0.120, 0.900, -0.360)))
    f = along((0.850, 0.755, 0.080), (0.0, 0.890, 0.340), (0, 1, 0))
    k.box("ArmR", f, (0.0, -0.250, 0), (0.060, 0.170, 0.050), 0.018, GUN * 1.15, 80)
    k.box("ArmR", f, (0.088, -0.130, 0), (0.014, 0.090, 0.016), 0.006, GUN, 30)
    k.pipe("ArmR", f, 0, 0, -0.10, 0.300, 0.050, 0, scorched, 100, rings=(-0.04, 0.06, 0.16, 0.26), trim=FIRE * 0.75)
    k.pipe("ArmR", f, -0.072, 0, -0.12, 0.200, 0.026, 0, GOLD * 0.8, 60, rings=(-0.08, 0.16))
    k.pipe("ArmR", f, 0, 0, 0.27, 0.420, 0.054, 0.72, GUN * 0.8, 110, light=FIRE, rings=(0.40,), trim=GOLD, flare=0.18)
    flame = tubes([[tuple(((T(0.0, 0.890, 0.340) + (T(0.850, 0.755, 0.080) - T(0.0, 0.890, 0.340)) * t) + T(0, dy, dz)).tolist()) + (r,) for t, dy, dz, r in run]
                   for run in (((0.95, 0, 0, 0.030), (1.06, 0.008, 0, 0.036), (1.20, 0.022, 0.012, 0.004)), ((1.0, 0, 0, 0.022), (1.10, -0.015, -0.02, 0.018), (1.17, -0.010, -0.040, 0.003)))], 0.012)
    tip = lambda p: f(p)[:, 1]
    m.part("ArmR", "Main", flame, lambda c: (shine(c, FIRE), setattr(c, "glow", mix(hexa("fff0a0").expand(len(c.p), 3), FIRE.expand(len(c.p), 3), step(0.44, 0.58, tip(c.p))))), 80)
    k.stand(1.18, 0.03)
    k.cuisses(True)
    for name, s, knee in (("LegL", -1, k.knees[0]), ("LegR", 1, k.knees[1])):  # heat in the joints
        m.part(name, "Main", lambda p, c=knee: cylinder(p, (c[0] - 0.010, c[1], c[2]), (0, 0, 1), 0.034, 0.092, 0.006), lambda c: (weathered(c, GUN), over(c, step(0.024, 0.020, length(c.p[:, :2] - T(knee[0] - 0.010, knee[1]))), shine, FIRE)), 50)


# --- walking machines ---------------------------------------------------------------------------

class Walker(Trooper):
    """The two mechs: white slabs over black joints. Made 1.5 high and enlarged."""

    def limb(self, node, a, b, r0, r1, tris=60):
        f = along(a, b)
        self.m.part(node, "Main", tubes([[(*a, r0), (*b, r1)]]), lambda c: metal(c, UNDER * 1.2, 0.5, 0.6), tris, lambda p: -0.006 * slats(f(p)[:, 1], 0.036))

    def hub(self, node, centre, radius, half, axis=(0, 0, 1), light=None, tris=70):
        side = T(*axis)
        rim = lambda p: length(p - T(*centre) - ((p - T(*centre)) @ side)[:, None] * side)

        def paint(c):
            weathered(c, GUN * 0.9, 0.6)
            over(c, step(0.010, 0.006, (rim(c.p) - radius * 0.62).abs()), metal, UNDER, 0.3, 0.3)
            if light is not None:
                over(c, step(radius * 0.30, radius * 0.24, rim(c.p)), shine, light)
        self.m.part(node, "Main", lambda p: cylinder(p, centre, axis, radius, half, 0.010), paint, tris)

    def leg_of(self, name, s, hip, knee, ankle, thick=1.0, toes=3):
        m = self.m
        m.node(name, hip)
        z = ankle[2]
        self.hub(name, (hip[0], hip[1], s * (abs(hip[2]) + 0.020)), 0.075 * thick, 0.050)
        self.limb(name, hip, knee, 0.058 * thick, 0.050 * thick)
        self.limb(name, knee, ankle, 0.050 * thick, 0.042 * thick)
        thigh = along((hip[0] + 0.020, hip[1] + 0.010, hip[2] + s * 0.030), knee)
        self.slab(name, thigh, (0.088 * thick, 0.130, 0.086 * thick), 0.034, (-0.12, -0.10), tris=100)
        self.slab(name, lambda p: thigh(p) - T(0.074 * thick, 0.010, 0), (0.024, 0.075, 0.052 * thick), 0.016, tris=50, team=True)
        self.hub(name, (knee[0], knee[1], knee[2]), 0.062 * thick, 0.100 * thick, light=AMBER * 0.8)
        self.slab(name, at(knee[0] + 0.058, knee[1] + 0.006, knee[2], rz=-8), (0.042, 0.074, 0.070 * thick), 0.030, (0, 0.10), tris=70)
        shin = along((knee[0] - 0.005, knee[1] - 0.030, knee[2]), (ankle[0], ankle[1] - 0.010, ankle[2]))
        self.slab(name, shin, (0.080 * thick, 0.140, 0.080 * thick), 0.030, (-0.16, -0.12), tris=110)
        self.slab(name, lambda p: shin(p) - T(0.080 * thick, -0.010, 0), (0.018, 0.090, 0.040 * thick), 0.012, colour=GUN, tris=50, light=lambda q: step(0.007, 0.004, q[:, 2].abs()) * step(0.030, 0.026, (q[:, 1] - 0.03).abs()) * (q[:, 0] > 0.006))
        self.slab(name, at(ankle[0] + 0.005, 0.070, z), (0.100 * thick, 0.058, 0.090 * thick), 0.030, (0.5, 0.30), colour=GUN * 1.2, tris=80)
        for k in range(toes):
            t = k - (toes - 1) / 2
            self.slab(name, at(ankle[0] + 0.140 * thick, 0.036, z + t * 0.068 * thick, ry=-t * 13), (0.085, 0.036, 0.029 * thick), 0.016, (0.8, 0.2), tris=44)
        self.slab(name, at(ankle[0] - 0.125 * thick, 0.034, z), (0.055, 0.034, 0.046 * thick), 0.016, (0.6, 0.2), tris=40)

    def fist(self, node, centre, size, s=1):
        x, y, z = centre
        self.slab(node, at(x, y, z, rz=-20), (0.062 * size, 0.056 * size, 0.074 * size), 0.022, colour=GUN * 1.2, tris=60)
        fingers = [[(x + 0.030 * size, y - 0.010, z + o * size, 0.026 * size), (x + 0.085 * size, y - 0.050 * size, z + o * size, 0.024 * size), (x + 0.050 * size, y - 0.110 * size, z + o * size, 0.017 * size)] for o in (-0.052, 0.0, 0.052)]
        self.m.part(node, "Main", tubes(fingers + [[(x - 0.02, y - 0.030, z - s * 0.060 * size, 0.024 * size), (x + 0.030, y - 0.090 * size, z - s * 0.050 * size, 0.017 * size)]], 0.004), lambda c: weathered(c, GUN * 1.3, 0.6), 130)


@sculpture
def human_atlas(m):
    """A towering walker with a sunk head, slab shoulders, a rotary cannon for one arm and a fist for the other."""
    m.scale, m.reach = (2.50, 2.52, 2.50), 2.2
    k = Walker(m)
    k.slab("Body", at(-0.010, 0.660, 0), (0.105, 0.065, 0.135), 0.030, colour=GUN, tris=80)
    k.slab("Body", at(0.100, 0.625, 0, rz=-6), (0.032, 0.085, 0.056), 0.020, (0, 0.2), tris=50)
    for name, s in (("LegL", -1), ("LegR", 1)):
        k.leg_of(name, s, (-0.010, 0.660, s * 0.150), (0.120, 0.420, s * 0.245), (-0.060, 0.150, s * 0.310), 1.08)
    m.node("Turret", (-0.010, 0.755, 0))
    k.hub("Turret", (-0.010, 0.755, 0), 0.115, 0.045, (0, 1, 0))
    k.slab("Turret", at(0.0, 0.880, 0), (0.115, 0.085, 0.125), 0.040, (-0.2, -0.2), colour=GUN, tris=90)
    k.slab("Turret", at(-0.020, 1.080, 0), (0.185, 0.150, 0.215), 0.070, (-0.08, -0.16), tris=160)
    k.slab("Turret", at(0.150, 1.100, 0, rz=-12), (0.060, 0.105, 0.115), 0.036, (-0.10, -0.12), tris=100, light=lambda q: step(0.016, 0.012, (q[:, 1] - 0.045).abs()) * step(0.060, 0.056, q[:, 2].abs()) * (q[:, 0] > 0.03))
    for s in (1, -1):
        k.slab("Turret", at(0.140, 1.130, s * 0.150, ry=-s * 16, rz=-12), (0.045, 0.070, 0.048), 0.022, tris=60, team=True)
    k.slab("Turret", at(-0.185, 1.080, 0), (0.070, 0.130, 0.140), 0.036, colour=GUN, tris=80)
    k.slab("Turret", at(-0.256, 1.085, 0), (0.012, 0.092, 0.104), 0.022, tris=50, team=True)
    for z in (-0.07, 0.07):
        m.part("Turret", "Main", tubes([[(-0.150, 1.200, z, 0.008), (-0.170, 1.440 + z, z, 0.004)]]), lambda c: metal(c, UNDER * 1.5), 24)
    k.helmet("Turret", -0.055, 0.62)
    for s in (1, -1):
        k.limb("Turret", (-0.020, 1.140, s * 0.170), (-0.020, 1.130, s * 0.400), 0.075, 0.075)
        pad = lambda p, s=s: turned(p, (-0.015, 1.225, s * 0.420), rx=-s * 20)
        k.slab("Turret", pad, (0.170, 0.115, 0.130), 0.060, (0.22, 0.10), tris=160, groove=0.018)
        k.slab("Turret", lambda p, f=pad: f(p) - T(0, 0.112, 0), (0.118, 0.016, 0.092), 0.012, tris=50, team=True)
        k.slab("Turret", lambda p, f=pad, s=s: f(p) - T(0, -0.030, s * 0.122), (0.100, 0.060, 0.014), 0.014, tris=50, colour=PLATE * 0.85)
    # The cannon: housing, drum and six barrels
    k.limb("Turret", (-0.030, 1.080, 0.455), (0.0, 0.900, 0.500), 0.062, 0.058)
    k.slab("Turret", at(0.020, 0.850, 0.510), (0.170, 0.085, 0.095), 0.034, tris=110)
    k.slab("Turret", at(0.010, 0.850, 0.608), (0.100, 0.050, 0.010), 0.010, tris=40, team=True)
    k.slab("Turret", at(-0.160, 0.890, 0.510), (0.070, 0.080, 0.080), 0.030, colour=GUN, tris=70)
    f = along((0.700, 0.835, 0.500), (0.120, 0.845, 0.505), (0, 1, 0))
    for n in range(6):
        a = 2 * pi * n / 6
        k.pipe("Turret", f, 0.050 * cos(a), 0.050 * sin(a), -0.20, 0.285, 0.024, 0.58, hexa("4a515c"), 60)
    for y, r in ((-0.215, 0.092), (0.020, 0.082), (0.235, 0.084)):
        k.pipe("Turret", f, 0, 0, y - 0.022, y + 0.022, r, 0, GUN * 0.9, 60)
    # The other arm
    k.limb("Turret", (-0.030, 1.080, -0.455), (0.0, 0.880, -0.500), 0.062, 0.058)
    k.slab("Turret", along((-0.010, 0.930, -0.505), (0.100, 0.710, -0.510)), (0.090, 0.125, 0.090), 0.034, (0.06, 0.05), tris=110)
    k.slab("Turret", lambda p: along((-0.010, 0.930, -0.505), (0.100, 0.710, -0.510))(p) - T(0, 0.010, -0.092), (0.050, 0.075, 0.010), 0.010, tris=40, team=True)
    k.fist("Turret", (0.130, 0.660, -0.510), 1.05, -1)


@sculpture
def human_paladin(m):
    """A knightly machine: a small helmet, a blue window in its chest, a gun and a tall barrier of light."""
    m.scale, m.reach = (2.46, 2.46, 2.46), 2.2
    k = Walker(m)
    k.slab("Body", at(0, 0.720, 0), (0.100, 0.060, 0.130), 0.030, colour=GUN, tris=80)
    k.slab("Body", at(0.100, 0.690, 0, rz=-6), (0.030, 0.090, 0.050), 0.020, (0, 0.25), tris=60, team=True)
    for s in (1, -1):
        k.slab("Body", at(0.040, 0.700, s * 0.135, rx=-s * 14), (0.080, 0.080, 0.022), 0.022, tris=50)
        k.leg_of("LegR" if s > 0 else "LegL", s, (0, 0.720, s * 0.125), (0.070, 0.435, s * 0.175), (-0.020, 0.150, s * 0.215), 1.0)
    k.hub("Body", (0, 0.810, 0), 0.100, 0.040, (0, 1, 0))
    k.slab("Body", at(0.005, 0.890, 0), (0.105, 0.070, 0.115), 0.034, (-0.2, -0.2), colour=GUN, tris=80)
    k.slab("Body", at(0.0, 1.080, 0), (0.165, 0.140, 0.200), 0.064, (-0.10, -0.20), tris=150)
    window = at(0.160, 1.075, 0, rz=-6)
    k.slab("Body", window, (0.040, 0.082, 0.082), 0.026, tris=80, light=lambda q: step(0.046, 0.042, torch.maximum(q[:, 1].abs(), q[:, 2].abs())) * (q[:, 0] > 0.02))
    for s in (1, -1):
        k.slab("Body", at(0.145, 1.130, s * 0.130, ry=-s * 16, rz=-10), (0.036, 0.062, 0.042), 0.020, tris=60, team=True)
        k.slab("Body", at(-0.180, 1.120, s * 0.090), (0.060, 0.120, 0.065), 0.030, colour=GUN, tris=60)
        k.slab("Body", at(-0.242, 1.120, s * 0.090), (0.010, 0.088, 0.044), 0.014, tris=40, team=True)
    m.part("Body", "Main", tubes([[(-0.150, 1.230, 0.110, 0.008), (-0.165, 1.470, 0.115, 0.004)]]), lambda c: metal(c, UNDER * 1.5), 24)
    k.helmet("Body", -0.020, 0.70)
    for node, s in (("ArmL", -1), ("ArmR", 1)):
        m.node(node, (0, 1.150, s * 0.290))
        k.limb(node, (0, 1.150, s * 0.170), (0, 1.140, s * 0.360), 0.070, 0.070)
        pad = lambda p, s=s: turned(p, (0.0, 1.200, s * 0.385), rx=-s * 18)
        k.slab(node, pad, (0.150, 0.110, 0.115), 0.056, (0.20, 0.10), tris=150, groove=0.018)
        k.slab(node, lambda p, f=pad: f(p) - T(0, 0.108, 0), (0.106, 0.016, 0.082), 0.012, tris=50, team=True)
        elbow, hand = ((0.0, 0.900, 0.450), (0.120, 0.690, 0.445)) if s > 0 else ((0.030, 0.920, -0.440), (0.200, 0.800, -0.430))
        k.limb(node, (0, 1.110, s * 0.410), elbow, 0.056, 0.052)
        fore = along(elbow, hand)
        k.slab(node, fore, (0.080, 0.125, 0.080), 0.032, (0.06, 0.05), tris=110)
        k.slab(node, lambda p, f=fore: f(p) - T(0.078, 0, 0), (0.014, 0.090, 0.052), 0.010, tris=40, team=True)
        k.fist(node, (hand[0] + 0.020, hand[1] - 0.030, hand[2]), 0.85, s)
    # Gun
    f = along((0.520, 0.620, 0.445), (0.090, 0.690, 0.445), (0, 1, 0))
    k.box("ArmR", f, (0.0, -0.020, 0), (0.044, 0.140, 0.036), 0.014, tris=70)
    k.box("ArmR", f, (-0.062, -0.120, 0), (0.044, 0.026, 0.022), 0.008, UNDER * 1.7)
    k.pipe("ArmR", f, 0.006, 0, 0.10, 0.270, 0.025, 0.62, tris=70, light=BLUE, rings=(0.245,))
    # The barrier: a tall pane with slanted ends, bright round the rim
    face = at(0.330, 0.800, -0.440, ry=10, rz=4)
    edge = lambda q: torch.stack([q[:, 2].abs() - 0.185, (q[:, 1] - 0.55 * q[:, 2] - 0.560) * 0.876, (-q[:, 1] - 0.80 * q[:, 2] - 0.560) * 0.78, (-q[:, 1] + 1.6 * q[:, 2] - 0.72) * 0.53], 1).amax(1)

    def energy(c):
        q = face(c.p)
        first, second, tone = cells(torch.stack([q[:, 1], q[:, 2], q[:, 0] * 0], 1), 6.5)
        shine(c, hexa("2a66c8"))
        e = edge(q)
        c.glow = (hexa("2f7ff0") * (0.25 + 0.20 * noise(c.p, 6, 2) + 0.12 * tone + 0.35 * step(-0.09, -0.02, e))[:, None] + hexa("6cc4ff") * (0.6 * step(0.065, 0.015, second - first))[:, None]
                  + hexa("d8f0ff") * step(-0.020, -0.013, e)[:, None]).clamp(0, 1)
    m.part("ArmL", "Main", lambda p: smax(face(p)[:, 0].abs() - 0.010, edge(face(p)), 0.003), energy, 90, lambda p: 0.004 * step(-0.020, -0.015, edge(face(p))), 130, 1.5)
    k.slab("ArmL", lambda p: face(p) - T(-0.045, 0.010, 0), (0.040, 0.075, 0.060), 0.022, colour=GUN, tris=60)
