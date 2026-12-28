"""The other dwarves: axes, guns, great armour and walking forges, from the Ironguard's parts.

Laid out at a dwarf's size (before the Ironguard's squash); m.scale makes the bigger ones."""
from math import cos, pi, sin

import torch

from .dwarf_ironguard import BEARD, BLUSH, BRONZE, FIRE, FUR, IRON, LEATHER, SKIN, TEAM, Dwarf, barrel, bronze, dents, hammered, marks, rivets
from .sculpt import (T, along, block, bump, cells, cloth, cylinder, ellipsoid, hair, hanging, hexa, leather, length, metal, mix, noise, over,
                     sculpture, shine, skin, smax, smin, spline, step, tubes, turned)

RUNE = hexa("6fd8ff")
STONE = hexa("8a8580")
WOOD = hexa("7a5230")
HOT = hexa("ffe08a")


def at(x, y, z, rx=0, ry=0, rz=0):
    return lambda p: turned(p, (x, y, z), rx, ry, rz)


def around(q, axis=1):
    """The angle and distance about an axis of a frame."""
    a, b = [i for i in range(3) if i != axis]
    return torch.atan2(q[:, b], q[:, a]), length(q[:, [a, b]])


class Forge(Dwarf):
    """Adds plates, barrels, runes and furnaces."""

    def plate(self, node, place, half, cut=0.03, taper=(0, 0), team=False, colour=IRON, tris=80, trim=None, runes=None, lamp=None, studs=True, density=1.0, light=FIRE):
        """A slab of hammered iron with a bronze edge (or, on Team, a darker one), rivets and lit runes."""
        hx, hy, hz = half
        base = TEAM if team else colour
        trim = min(0.022, hy * 0.35) if trim is None else trim

        def edge(q):
            return step(hy - trim, hy - trim + 0.004, q[:, 1].abs()) if trim else q[:, 1] * 0

        def stud(q):
            a, b, w = (q[:, 0], q[:, 1], hz) if hx > hz else (q[:, 2], q[:, 1], hx)
            return rivets(a, b.abs() - hy + trim * 0.5 + 0.004, 0.052, 0.010) * ((q[:, 2].abs() > hz * 0.8) if hx > hz else (q[:, 0].abs() > hx * 0.6)) * studs

        def paint(c):
            q = place(c.p)
            hammered(c, base)
            over(c, edge(q), hammered if team else bronze, *((TEAM * 0.55,) if team else ()))
            c.albedo = c.albedo * (1 + 0.35 * stud(q))[:, None]
            if runes:
                over(c, runes(q), shine, light)
            if lamp:
                over(c, lamp(q), furnace)

        def relief(p):
            q = place(p)
            h = dents(p) + 0.005 * edge(q) + 0.006 * stud(q)
            if runes:
                h = h - 0.004 * runes(q)
            return h - 0.010 * lamp(q) if lamp else h
        self.m.part(node, "Team" if team else "Main", lambda p: block(place(p), half, cut, taper), paint, tris, relief, density=density)

    def bolt_runes(self, axis=2, size=0.05, row=0.0, face=0):
        """Lit signs in a row along an axis, on the front."""
        return lambda q: marks(q[:, axis] + size / 2, q[:, 1] - row, size) * (q[:, face] > 0)

    def barrel(self, node, muzzle, breech, radius, bore=0.68, rings=(0.02, 0.45, 0.97), colour=IRON, tris=170, fire=FIRE, flare=0.0):
        """A gun barrel with bronze rings and an ember glowing down the bore."""
        f = along(muzzle, breech, (0, 1, 0))
        long = float(length(T(*muzzle) - T(*breech)))

        def run(p):
            q = f(p)
            return q, q[:, 1] / long + 0.5, length(q[:, [0, 2]])

        def wide(t):
            return radius * (1 + flare * step(0.75, 1.0, t))

        def hoop(t):
            return torch.stack([step(0.040, 0.034, (t - r).abs()) for r in rings], 1).amax(1)

        def shape(p):
            q, t, r = run(p)
            shell = smax(r - wide(t), q[:, 1].abs() - long / 2, 0.005)
            return smax(shell, -smax(r - wide(t) * bore, long * 0.40 - q[:, 1], 0.004), 0.004)

        def paint(c):
            q, t, r = run(c.p)
            hammered(c, colour)
            over(c, hoop(t), bronze)
            over(c, step(bore * 1.02, bore * 0.97, r / wide(t)) * (t > 0.88), shine, fire)
        self.m.part(node, "Main", shape, paint, tris, lambda p: 0.10 * radius * hoop(run(p)[1]) + dents(p))
        return f

    def stock(self, node, muzzle, breech, wide=0.028, high=0.045):
        """A carved wooden stock with bronze plates."""
        f = along(muzzle, breech, (0, 1, 0))
        long = float(length(T(*muzzle) - T(*breech))) / 2
        grain = lambda p: noise(f(p) * T(1, 0.08, 1), 130, 2)

        def paint(c):
            c.albedo = WOOD * (0.55 + 0.75 * grain(c.p))[:, None]
            c.rough = torch.full((len(c.p),), 0.6)
            over(c, step(long * 0.86, long * 0.88, f(c.p)[:, 1].abs()), bronze)
        self.m.part(node, "Main", lambda p: block(f(p), (high, long, wide), 0.018, (0.10, 0)), paint, 80, lambda p: 0.003 * grain(p))

    def axe(self, node, hand, up, wide=0.17, long=0.62, light=FIRE, double=True):
        """A bearded axe, edge towards x of its haft."""
        hand, up = T(*hand), T(*up) / length(T(*up))
        haft = along(tuple((hand + up * long * 0.62).tolist()), tuple((hand - up * long * 0.38).tolist()), (1, 0, 0))
        self.m.part(node, "Main", lambda p: cylinder(haft(p), (0, 0, 0), (0, 1, 0), 0.023, long / 2, 0.008), lambda c: leather(c, LEATHER * 1.2), 70, lambda p: 0.005 * torch.sin(haft(p)[:, 1] * 200))
        top = lambda p: haft(p) - T(0, long * 0.36, 0)

        def outline(q):
            x = q[:, 0].abs() if double else torch.where(q[:, 0] > 0, q[:, 0], q[:, 0].abs() * 2.6)
            y = q[:, 1]
            bow = length(torch.stack([x - 0.02, y * 0.86], 1)) - wide
            return torch.maximum(bow, y.abs() - 0.055 - 0.85 * (x - 0.03).clamp(min=0) ** 1.25)

        def paint(c):
            q = top(c.p)
            hammered(c, IRON * 1.15)
            over(c, step(-0.032, -0.022, outline(q)) * step(0.05, 0.07, q[:, 0].abs()), metal, hexa("c4ccd2"), 0.9, 0.6)
            over(c, step(0.045, 0.040, q[:, 0].abs()), bronze)
            over(c, step(0.4, 0.7, bump(length(q[:, :2]) - 0.090, 0.0055)) * (q[:, 1].abs() < 0.06), shine, light)
        self.m.part(node, "Main", lambda p: smax(top(p)[:, 2].abs() - 0.024 + 0.10 * top(p)[:, 0].abs(), outline(top(p)), 0.004) * 0.9, paint, 200, lambda p: dents(p), 130)

    def furnace_door(self, node, place, half, tris=90):
        """An iron door with a fire behind its grate."""
        self.plate(node, place, half, 0.022, tris=tris, trim=0.014, lamp=lambda q: step(half[1] * 0.66, half[1] * 0.62, q[:, 1].abs()) * step(half[2] * 0.72, half[2] * 0.68, q[:, 2].abs()) * (q[:, 0] > 0) * step(-0.35, 0.1, torch.sin(q[:, 2] * 6.2832 / (half[2] * 0.36))))

    def chimney(self, node, x, z, low, high, radius, tris=110):
        r = lambda p: length(p[:, [0, 2]] - T(x, z))
        mid, half = (low + high) / 2, (high - low) / 2
        lip = lambda p: step(high - 0.045, high - 0.040, p[:, 1])

        def paint(c):
            hammered(c, IRON * 0.8)
            over(c, lip(c.p) + step(0.014, 0.010, (c.p[:, 1] - mid).abs()), bronze)
            over(c, step(radius * 0.78, radius * 0.72, r(c.p)) * (c.p[:, 1] > high - 0.05), shine, FIRE)
        self.m.part(node, "Main", lambda p: smax(cylinder(p, (x, mid, z), (0, 1, 0), radius, half, 0.006), -smax(r(p) - radius * 0.76, high - 0.03 - p[:, 1], 0.003), 0.003), paint, tris, lambda p: dents(p) + 0.008 * lip(p) + 0.006 * step(0.014, 0.010, (p[:, 1] - mid).abs()))

    def heavy_legs(self, high=0.40, spread=0.19, size=1.0, team=True):
        """Iron pillars on great square boots."""
        for name, s in (("LegL", -1), ("LegR", 1)):
            self.m.node(name, (0, high, s * spread * 0.9))
            x, z = 0.03 * s, s * spread
            self.m.part(name, "Main", tubes([[(0, high, z * 0.9, 0.085 * size), (x, high * 0.4, z, 0.075 * size)]]), lambda c: metal(c, IRON * 0.7, 0.6), 60, lambda p: -0.006 * step(0.3, 0.7, torch.sin(p[:, 1] * 190)))
            self.plate(name, at(x + 0.010, high * 0.72, z), (0.115 * size, high * 0.22, 0.105 * size), 0.035, (0.1, 0.1), team, tris=80)
            self.plate(name, at(0.070 * size + x, high * 0.50, z, rz=10), (0.040, high * 0.17, 0.065 * size), 0.026, (0, 0.2), tris=60)
            self.plate(name, at(x, high * 0.30, z), (0.105 * size, high * 0.17, 0.100 * size), 0.030, (-0.12, -0.10), tris=70)
            self.plate(name, at(0.040 + x, 0.048, z), (0.165 * size, 0.048, 0.118 * size), 0.030, (0.7, 0.3), tris=80)


def furnace(c):
    """Coals: bright cracks in a dark crust."""
    first, second, tone = cells(c.p, 26 / c.model.reach)
    shine(c, FIRE)
    c.glow = mix(hexa("c8330a").expand(len(c.p), 3), HOT.expand(len(c.p), 3), step(0.35, 0.05, second - first))


SQUASH = 0.92, 0.82, 0.92


@sculpture
def dwarf_worker(m):
    """A miner: lamp on the helmet, pickaxe in hand and a crate of ore on the back."""
    m.scale = 0.78, 0.68, 0.78
    d = Forge(m)
    d.body(LEATHER * 1.5)
    d.belt()
    d.skirt()
    d.face(hexa("d9a441"))
    helm = lambda p: ellipsoid(p, (0.015, 1.095, 0), (0.150, 0.155, 0.142))
    brim = lambda p: smax(ellipsoid(p, (0.03, 1.115, 0), (0.215, 0.030, 0.185)), -helm(p) - 0.05, 0.01)
    m.part("Body", "Team", lambda p: smax(smin(helm(p), brim(p), 0.015), 1.095 - p[:, 1], 0.010), lambda c: (hammered(c, TEAM), over(c, step(0.018, 0.014, c.p[:, 2].abs()) * (c.p[:, 1] > 1.15), hammered, TEAM * 0.55)), 260, lambda p: dents(p) + 0.006 * step(0.018, 0.014, p[:, 2].abs()) * (p[:, 1] > 1.15))
    m.part("Body", "Main", lambda p: cylinder(p, (0.170, 1.190, 0), (1, 0.15, 0), 0.044, 0.035, 0.008), lambda c: (bronze(c), over(c, step(0.032, 0.028, length(c.p[:, 1:] - T(1.193, 0))) * (c.p[:, 0] > 0.18), shine, HOT)), 80)
    d.beard(hexa("d9a441"), 590)
    crate = at(-0.345, 0.80, 0, rz=-6)

    def slatted(c):
        q = crate(c.p)
        c.albedo = WOOD * (0.55 + 0.7 * noise(c.p * T(0.3, 1, 0.3), 90, 2))[:, None]
        c.albedo = c.albedo * (1 - 0.7 * bump(q[:, 1] % 0.09 - 0.045, 0.005))[:, None]
        c.rough = torch.full((len(c.p),), 0.8)
        over(c, step(0.135, 0.139, q[:, 2].abs()), hammered)
    m.part("Body", "Main", lambda p: block(crate(p), (0.120, 0.165, 0.175), 0.018, (-0.1, -0.1)), slatted, 90, lambda p: -0.006 * bump(crate(p)[:, 1] % 0.09 - 0.045, 0.005))
    for x, z, r in ((-0.36, 0.07, 0.085), (-0.33, -0.07, 0.092), (-0.40, -0.01, 0.075)):
        def ore(c):
            first, second, tone = cells(c.p, 22)
            c.albedo = STONE * (0.45 + 0.5 * tone)[:, None]
            over(c, step(0.62, 0.70, tone), shine, RUNE)
        m.part("Body", "Main", lambda p, x=x, z=z, r=r: length(p - T(x, 0.985, z)) - r + 0.02 * cells(p, 14)[0], ore, 70)
    for s in (1, -1):
        d.plate("Body", at(0.0, 0.940, s * 0.355, rx=-s * 20), (0.155, 0.060, 0.120), 0.045, (0.4, 0.3), True)
    d.arm("Body", -1, (0.02, 0.70, -0.46), (0.215, 0.62, -0.42))
    d.arm("ArmR", 1, (0.0, 0.70, 0.475), (0.215, 0.64, 0.455))
    hand, up = T(0.235, 0.64, 0.455), T(0.35, 0.93, 0.0)
    haft = along(tuple((hand + up * 0.50).tolist()), tuple((hand - up * 0.22).tolist()), (0.93, -0.35, 0))
    m.part("ArmR", "Main", lambda p: cylinder(haft(p), (0, 0, 0), (0, 1, 0), 0.025, 0.36, 0.008), lambda c: (setattr(c, "albedo", WOOD * (0.55 + 0.7 * noise(haft(c.p) * T(1, 0.06, 1), 130, 2))[:, None])), 60)
    pick = tubes([spline([(-0.25, 0.225, 0, 0.004), (-0.13, 0.310, 0, 0.028), (0, 0.335, 0, 0.040), (0.13, 0.310, 0, 0.028), (0.25, 0.225, 0, 0.004)])])
    m.part("ArmR", "Main", lambda p: pick(haft(p)), lambda c: (hammered(c, IRON * 1.2), over(c, step(0.045, 0.040, haft(c.p)[:, 0].abs()), bronze), over(c, step(0.17, 0.20, haft(c.p)[:, 0].abs()), metal, hexa("c4ccd2"), 0.9)), 170, dents)
    d.legs()


def berserk_skin(d, ink):
    """Bare arms and chest, tattooed with lit runes."""
    m = d.m

    def lines(p):
        a = torch.atan2(p[:, 2], p[:, 0])
        wave = bump(p[:, 1] - 0.79 - 0.035 * torch.sin(a * 6), 0.008) + bump(p[:, 1] - 0.72 - 0.035 * torch.sin(a * 6 + 1), 0.006)
        return wave.clamp(max=1) * (p[:, 1] > 0.6)

    def paint(c):
        skin(c, SKIN, BLUSH, 150)
        over(c, step(0.4, 0.7, lines(c.p)), shine, ink)
    chest = tubes([[(0.17, 0.83, s * 0.05, 0.075), (0.13, 0.86, s * 0.18, 0.080)] for s in (1, -1)], 0.03)
    m.part("Body", "Main", lambda p: smin(barrel(p) + 0.010, chest(p), 0.04), paint, 460, lambda p: 0.005 * noise(p, 26, 3))
    return paint


@sculpture
def dwarf_rune_berserker(m):
    """Bare-chested and tattooed, a flame of a crest, an axe in each fist."""
    m.thrift = 0.95
    m.scale = 0.92, 0.80, 0.92
    d = Forge(m)
    ink = berserk_skin(d, FIRE)
    d.belt()
    d.skirt()
    d.face(eyes=hexa("ff5a1e"))
    m.part("Body", "Main", lambda p: ellipsoid(p, (0.010, 1.10, 0), (0.122, 0.118, 0.115)), lambda c: skin(c, SKIN, BLUSH, 170), 100, density=1.2)
    crest = []
    for k in range(9):
        a = (k - 1.5) / 7 * 2.3
        x, y = 0.01 + 0.10 * cos(a + 0.35), 1.10 + 0.10 * sin(a + 0.35)
        for z in (0.018, -0.018):
            crest.append(spline([(x, y, z, 0.030), (0.01 + 0.19 * cos(a + 0.45), 1.10 + 0.21 * sin(a + 0.45), z * 1.2, 0.028), (0.0 + 0.27 * cos(a + 0.65) - 0.03, 1.10 + 0.30 * sin(a + 0.65), z * 0.6, 0.003)]))
    mane = tubes(crest, 0.012)
    m.hang("Loose_Mane_1", (0.01, 1.28, 0))
    m.part("Loose_Mane_1", "Team", mane, lambda c: hair(c, TEAM, mane(c.p, True)[1]), 420, lambda p: 0.008 * noise(mane(p, True)[1], 170, 2), 130,
           sway=lambda p: ((p[:, 2] / 0.08 + 0.5).clamp(0, 1), ((length(p[:, :2] - T(0.01, 1.10)) - 0.19) / 0.11).clamp(0, 1)))
    d.beard(hexa("e8742a"), 620)
    for s in (1, -1):
        d.plate("Body", at(0.0, 0.945, s * 0.375, rx=-s * 22), (0.125, 0.045, 0.095), 0.036, (0.4, 0.3), True)
        m.part("Body", "Main", tubes([[(x, 0.97, s * 0.39, 0.026), (x * 1.2, 1.09, s * 0.47, 0.002)] for x in (-0.075, 0.0, 0.075)]), bronze, 90)
    d.cloak(0.24, 0.26, -0.42, -0.27)
    for node, s, elbow, hand in (("ArmL", -1, (0.03, 0.72, -0.47), (0.24, 0.72, -0.44)), ("ArmR", 1, (0.0, 0.72, 0.475), (0.20, 0.80, 0.465))):
        m.node(node, (0, 0.92, s * 0.36))
        limb = tubes([[(0, 0.92, s * 0.34, 0.098), (0.01, 0.82, s * 0.43, 0.100), (*elbow, 0.074)], [(*elbow, 0.080), (*hand, 0.058)]], 0.03)
        m.part(node, "Main", limb, ink, 190, lambda p: 0.005 * noise(p, 26, 3))
        fore = along(elbow, hand)
        m.part(node, "Main", lambda p, f=fore: smax(length(f(p)[:, [0, 2]]) - 0.082, f(p)[:, 1].abs() - 0.055, 0.010), lambda c, f=fore: (leather(c, LEATHER), over(c, step(0.040, 0.044, f(c.p)[:, 1].abs()), bronze)), 90)
        m.part(node, "Main", lambda p, h=hand: block(turned(p, h), (0.060, 0.056, 0.056), 0.03), lambda c: skin(c, SKIN, BLUSH, 150), 60, lambda p, h=hand: -0.008 * bump((p[:, 2] - h[2]) % 0.028 - 0.014, 0.004) * (p[:, 0] > h[0] + 0.02))
        d.axe(node, hand, (0.62, 0.76, s * 0.10), 0.165, 0.62)
    d.legs()


@sculpture
def dwarf_mountainbreaker(m):
    """A dwarf inside a small fortress of plate, with a maul as big as himself."""
    m.thrift = 0.92
    m.scale = 1.02, 0.92, 1.02
    d = Forge(m)
    d.body()
    d.belt()
    d.skirt()
    d.plate("Body", at(0.160, 0.800, 0, rz=-8), (0.110, 0.130, 0.215), 0.05, (0.1, 0.25), True, tris=130, runes=d.bolt_runes(row=0.02))
    d.face()
    d.helmet(False)
    horns = tubes([spline([(0.01, 1.13, s * 0.125, 0.036), (0.02, 1.16, s * 0.215, 0.032), (0.05, 1.25, s * 0.255, 0.020), (0.07, 1.34, s * 0.230, 0.003)]) for s in (1, -1)])
    m.part("Body", "Main", horns, lambda c: (setattr(c, "albedo", hexa("d9c7a0") * (0.55 + 0.6 * noise(c.p * T(1, 0.4, 1), 70, 2))[:, None]), over(c, step(0.165, 0.158, c.p[:, 2].abs()), bronze)), 170, lambda p: 0.005 * torch.sin(p[:, 1] * 160))
    d.beard(hexa("8a8f96"), 590)
    for s in (1, -1):
        for k, (y, z, w) in enumerate(((1.005, 0.375, 0.175), (0.925, 0.430, 0.150), (0.850, 0.465, 0.125))):
            d.plate("Body", at(0.0, y, s * z, rx=-s * (14 + 10 * k)), (w, 0.050, w * 0.80), 0.045, (0.7, 0.5), k == 0 or k == 1, tris=100)
        m.part("Body", "Main", tubes([[(x, 1.03, s * 0.40, 0.030), (x * 1.3, 1.17, s * 0.46, 0.002)] for x in (-0.08, 0.08)]), bronze, 70)
    d.plate("Body", at(-0.255, 0.83, 0, rz=6), (0.070, 0.170, 0.225), 0.04, team=True, tris=90)
    d.arm("ArmL", -1, (0.05, 0.70, -0.47), (0.255, 0.66, -0.27))
    d.arm("ArmR", 1, (0.0, 0.70, 0.475), (0.205, 0.60, 0.40))
    # The maul, held in both hands
    haft = along((0.42, 1.02, -0.52), (0.18, 0.52, 0.52), (1, 0, 0))
    m.part("ArmR", "Main", lambda p: cylinder(haft(p), (0, 0, 0), (0, 1, 0), 0.028, 0.60, 0.01), lambda c: leather(c, LEATHER * 1.2), 80, lambda p: 0.006 * torch.sin(haft(p)[:, 1] * 180))
    top = lambda p: haft(p) - T(0.0, 0.52, 0)
    d.plate("ArmR", top, (0.225, 0.115, 0.120), 0.045, tris=130, trim=0.0, runes=lambda q: marks(q[:, 0] + 0.03, q[:, 1], 0.06) * (q[:, 2].abs() > 0.09), light=RUNE)
    for s in (1, -1):
        d.plate("ArmR", lambda p, s=s: (top(p) - T(s * 0.215, 0, 0)), (0.040, 0.135, 0.138), 0.035, colour=BRONZE, tris=80, trim=0)
    d.heavy_legs(0.40, 0.18, 1.15)


def gun_arms(d, right, left, node="ArmR"):
    d.m.node(node, (0, 0.92, 0))
    d.arm(node, 1, (-0.03, 0.72, 0.47), right, pivot=False)
    d.arm(node, -1, (0.10, 0.72, -0.44), left, pivot=False)


@sculpture
def dwarf_thunderer(m):
    """A blunderbuss with a mouth like a church bell."""
    m.thrift = 0.95
    m.scale = SQUASH
    d = Forge(m)
    d.body()
    d.belt()
    d.skirt()
    d.cloak(0.28, 0.29, -0.42, -0.26)
    d.fur(hexa("8a7050"), 480)
    d.shoulders()
    d.face(hexa("3a2a22"))
    d.helmet()
    d.beard(hexa("3a2a22"), 590)
    gun_arms(d, (0.17, 0.66, 0.33), (0.44, 0.70, 0.02))
    d.stock("ArmR", (0.38, 0.755, 0.10), (-0.03, 0.70, 0.40))
    d.barrel("ArmR", (0.78, 0.82, -0.16), (0.26, 0.755, 0.19), 0.052, 0.74, (0.04, 0.40, 0.72), tris=230, flare=1.0)
    d.plate("ArmR", along((0.31, 0.815, 0.155), (0.17, 0.795, 0.25), (0, 1, 0)), (0.030, 0.060, 0.040), 0.016, colour=BRONZE, tris=50, trim=0, runes=None)
    d.legs()


@sculpture
def dwarf_longshot(m):
    """Hooded, goggled, with a rifle twice his length on a forked rest."""
    m.thrift = 0.95
    m.scale = 0.90, 0.80, 0.90
    d = Forge(m)
    d.body(LEATHER * 1.3)
    d.belt()
    d.skirt()
    d.cloak(0.12, 0.36, -0.46, -0.26)
    d.face(hexa("b8a184"))
    hood = lambda p: smin(ellipsoid(p, (-0.005, 1.105, 0), (0.170, 0.175, 0.160)), tubes([[(-0.05, 1.18, 0, 0.09), (-0.20, 1.17, 0, 0.045), (-0.29, 1.09, 0, 0.005)], [(-0.02, 0.985, 0.17, 0.080), (-0.02, 0.985, -0.17, 0.080)]], 0.05)(p), 0.05)
    opening = lambda p: ellipsoid(p, (0.165, 1.06, 0), (0.165, 0.130, 0.112))
    m.part("Body", "Team", lambda p: smax(hood(p), -opening(p), 0.012), lambda c: (cloth(c, TEAM, 0.9), over(c, step(0.026, 0.021, opening(c.p)), cloth, TEAM * 0.5)), 340, lambda p: 0.006 * noise(p, 26, 2))
    for s in (1, -1):
        m.part("Body", "Main", lambda p, s=s: cylinder(p, (0.150, 1.068, s * 0.048), (1, 0, 0), 0.040, 0.030, 0.006), lambda c: (bronze(c), over(c, step(0.028, 0.024, length(torch.stack([c.p[:, 1] - 1.068, c.p[:, 2].abs() - 0.048], 1))) * (c.p[:, 0] > 0.165), shine, RUNE)), 60, density=1.3)
    d.beard(hexa("b8a184"), 590)
    for s in (1, -1):
        d.plate("Body", at(0.0, 0.930, s * 0.360, rx=-s * 20), (0.115, 0.040, 0.095), 0.034, (0.3, 0.2), tris=60)
    gun_arms(d, (0.17, 0.72, 0.30), (0.50, 0.74, 0.02))
    d.stock("ArmR", (0.42, 0.825, 0.07), (-0.06, 0.785, 0.34), 0.026, 0.042)
    d.barrel("ArmR", (1.24, 0.90, -0.32), (0.26, 0.825, 0.15), 0.030, 0.6, (0.02, 0.33, 0.62, 0.97), tris=230, fire=RUNE)
    scope = along((0.44, 0.915, 0.055), (0.20, 0.900, 0.19), (0, 1, 0))
    m.part("ArmR", "Main", lambda p: cylinder(scope(p), (0, 0, 0), (0, 1, 0), 0.027, 0.115, 0.005), lambda c: (bronze(c), over(c, (scope(c.p)[:, 1] > 0.108) * 1.0, shine, RUNE)), 70, lambda p: 0.004 * step(0.085, 0.09, scope(p)[:, 1].abs()))
    m.part("ArmR", "Main", tubes([[(0.74, 0.83, -0.075, 0.020), (0.78, 0.42, -0.10, 0.015), (0.80, 0.03, -0.11, 0.012)]]), lambda c: hammered(c), 60)
    d.legs()


@sculpture
def dwarf_bombardier(m):
    """A mortar on his back and bombs on his belt."""
    m.thrift = 0.95
    m.scale = SQUASH
    d = Forge(m)
    d.body()
    d.belt()
    d.skirt()
    d.shoulders()
    d.face(hexa("e0b04a"))
    d.helmet()
    d.beard(hexa("e0b04a"), 590)

    def bomb(node, x, y, z, r):
        m.part(node, "Main", lambda p: smin(length(p - T(x, y, z)) - r, cylinder(p, (x, y + r * 1.02, z), (0, 1, 0), r * 0.34, r * 0.18, 0.004), 0.006), lambda c: (hammered(c, IRON * 0.7), over(c, step(r * 1.0, r * 1.04, c.p[:, 1] - y), shine, FIRE), over(c, step(r * 0.16, r * 0.12, (c.p[:, 1] - y).abs()), bronze)), 90)
    for x, z in ((0.20, 0.265), (0.06, 0.350), (0.20, -0.265)):
        bomb("Body", x, 0.440, z, 0.066)
    d.arm("Body", -1, (0.05, 0.70, -0.46), (0.250, 0.70, -0.33))
    bomb("Body", 0.330, 0.745, -0.300, 0.085)
    d.arm("Body", 1, (0.0, 0.70, 0.475), (0.200, 0.74, 0.44))
    d.plate("Body", at(-0.270, 0.78, 0, rz=4), (0.070, 0.190, 0.200), 0.035, team=True, tris=80)
    m.node("Turret", (-0.08, 0.98, 0.0))
    d.plate("Turret", at(-0.22, 1.02, 0), (0.115, 0.075, 0.150), 0.035, (0, 0), True, tris=80)
    d.barrel("Turret", (0.10, 1.52, 0.0), (-0.32, 1.02, 0.0), 0.122, 0.74, (0.05, 0.42, 0.93), tris=280)
    for s in (1, -1):
        d.plate("Turret", at(-0.215, 1.12, s * 0.140), (0.090, 0.135, 0.026), 0.020, team=True, tris=60)
    d.legs()


def great_body(d, bulk=1.0, team_chest=True):
    """The heavies' armour: a riveted boiler with a furnace in the belly."""
    m = d.m
    boiler = lambda p: smin(ellipsoid(p, (0.0, 0.66, 0), (0.265 * bulk, 0.265, 0.300 * bulk)), ellipsoid(p, (-0.01, 0.85, 0), (0.225 * bulk, 0.170, 0.315 * bulk)), 0.06)
    seam = lambda p: torch.maximum(step(0.016, 0.012, (p[:, 1] - 0.55).abs()), step(0.014, 0.010, (p[:, 1] - 0.80).abs()))
    m.part("Body", "Main", boiler, lambda c: (hammered(c), over(c, seam(c.p), bronze)), 380, lambda p: dents(p) + 0.006 * seam(p) + 0.006 * rivets(torch.atan2(p[:, 2], p[:, 0]) * 0.28, (p[:, 1] - 0.675).abs() - 0.100, 0.055))
    d.furnace_door("Body", at(0.255 * bulk, 0.625, 0, rz=-4), (0.045, 0.100, 0.115))
    d.plate("Body", at(0.165 * bulk, 0.865, 0, rz=-12), (0.110, 0.080, 0.225 * bulk), 0.045, (0.2, 0.2), team_chest, tris=110)
    m.part("Body", "Main", lambda p: block(p - T(0, 0.43, 0), (0.17 * bulk, 0.055, 0.235 * bulk), 0.035), lambda c: hammered(c, IRON * 0.8), 60, dents)


def buried_head(d, x=0.10, y=1.02, beard=BEARD, team=True):
    """A small helmeted face looking out over the collar of a great suit."""
    m = d.m
    m.part("Body", "Main", lambda p: ellipsoid(p, (x, y, 0), (0.100, 0.105, 0.098)), lambda c: (skin(c, SKIN, BLUSH, 170), over(c, step(0.016, 0.011, length(torch.stack([(c.p[:, 1] - y - 0.012) * 1.4, c.p[:, 2].abs() - 0.040], 1))) * (c.p[:, 0] > x + 0.05), shine, hexa("ffd27a"))), 90, density=1.3)
    m.part("Body", "Main", lambda p: ellipsoid(p, (x + 0.105, y - 0.018, 0), (0.030, 0.026, 0.028)), lambda c: skin(c, SKIN, BLUSH, 170), 30)
    d.plate("Body", at(x - 0.015, y + 0.085, 0), (0.115, 0.055, 0.110), 0.045, (0.6, 0.6), team, tris=90)
    d.plate("Body", at(x + 0.090, y + 0.055, 0, rz=6), (0.016, 0.050, 0.016), 0.010, colour=BRONZE, tris=30, trim=0, studs=False)
    locks = [spline([(x + 0.075 - 0.05 * a * a, y - 0.045, a * 0.085, 0.030), (x + 0.150 - 0.06 * a * a, y - 0.13, a * 0.115, 0.034), (x + 0.170 - 0.05 * a * a, y - 0.27 + 0.05 * abs(a), a * 0.075, 0.005)]) for a in (-1, -0.66, -0.33, 0, 0.33, 0.66, 1)]
    f = tubes(locks, 0.008)
    m.hang("Loose_Beard_1", (x + 0.10, y - 0.09, 0))
    m.part("Loose_Beard_1", "Main", f, lambda c: hair(c, beard, f(c.p, True)[1]), 260, lambda p: 0.006 * noise(f(p, True)[1], 190, 2),
           sway=hanging((x + 0.10, y - 0.09, 0), (x + 0.17, y - 0.27, 0), wide=0.26))


@sculpture
def dwarf_bulwark(m):
    """A walking gate: two great shields that meet in front."""
    m.scale = 1.36, 1.40, 1.36
    m.reach = 1.3
    d = Forge(m)
    great_body(d, 1.02)
    buried_head(d)
    for s in (1, -1):
        d.plate("Body", at(-0.02, 1.00, s * 0.345, rx=-s * 12), (0.165, 0.080, 0.125), 0.055, (0.5, 0.3), True, tris=110)
        d.chimney("Body", -0.235, s * 0.13, 0.80, 1.25, 0.045)
    d.plate("Body", at(-0.245, 0.80, 0), (0.075, 0.150, 0.210), 0.035, tris=70)
    for node, s in (("ArmL", -1), ("ArmR", 1)):
        d.arm(node, s, (0.04, 0.74, s * 0.42), (0.24, 0.66, s * 0.33))
        wall = at(0.355, 0.555, s * 0.225, ry=-s * 14, rz=4)
        d.plate(node, wall, (0.038, 0.440, 0.195), 0.05, (0, 0.06), True, tris=140, trim=0.035)
        d.plate(node, lambda p, f=wall: f(p) - T(0.030, 0.0, 0), (0.034, 0.075, 0.200), 0.024, tris=80, trim=0.014)
        disc = lambda q: length(q[:, 1:])

        def boss(c, f=wall):
            bronze(c)
            over(c, step(0.5, 0.8, bump(disc(f(c.p)) - 0.052, 0.009)) + step(0.022, 0.018, disc(f(c.p))), shine, FIRE)
        m.part(node, "Main", lambda p, f=wall: smax(disc(f(p)) - 0.090, (f(p)[:, 0] - 0.05).abs() - 0.036, 0.016), boss, 110, lambda p: dents(p, 60))
        for y in (0.30, -0.27):
            spikes = tubes([[(0.03, y, z, 0.036), (0.115, y, z, 0.003)] for z in (-0.10, 0.10)])
            m.part(node, "Main", lambda p, f=wall, g=spikes: g(f(p)), bronze, 70)
    d.heavy_legs(0.42, 0.185, 1.0)


@sculpture
def dwarf_siegebreaker(m):
    """A great bombard carried on two iron legs by a very stubborn dwarf."""
    m.scale = 1.36, 1.36, 1.36
    m.reach = 1.3
    d = Forge(m)
    great_body(d, 1.05)
    buried_head(d, 0.13, 0.985, hexa("8a8f96"))
    for s in (1, -1):
        d.plate("Body", at(-0.02, 0.97, s * 0.345, rx=-s * 14), (0.145, 0.070, 0.105), 0.045, (0.5, 0.3), True, tris=90)
        d.arm("Body", s, (0.04, 0.72, s * 0.43), (0.23, 0.66, s * 0.40))
    d.furnace_door("Body", at(-0.262, 0.70, 0, ry=180), (0.050, 0.110, 0.130))
    m.node("Turret", (-0.07, 1.12, 0))
    d.plate("Turret", at(-0.10, 1.135, 0), (0.150, 0.050, 0.160), 0.030, tris=70)
    for s in (1, -1):
        d.plate("Turret", at(-0.06, 1.245, s * 0.175), (0.130, 0.115, 0.026), 0.020, (0.5, 0), True, tris=70)
    d.barrel("Turret", (0.62, 1.36, 0), (-0.34, 1.23, 0), 0.128, 0.70, (0.03, 0.30, 0.60, 0.96), tris=360, flare=0.10)
    m.part("Turret", "Main", lambda p: ellipsoid(p, (-0.36, 1.225, 0), (0.085, 0.105, 0.105)), bronze, 90, lambda p: dents(p, 60))
    d.chimney("Turret", -0.20, 0.0, 1.32, 1.50, 0.035, 70)
    d.heavy_legs(0.42, 0.20, 1.10)


@sculpture
def dwarf_runewarden(m):
    """Keeper of the wards: a rune staff, and stone tablets that float behind his shoulders."""
    m.scale = 1.38, 1.36, 1.38
    m.reach = 1.3
    d = Forge(m)
    great_body(d, 0.96)
    d.cloak(0.06, 0.34, -0.44, -0.26)
    buried_head(d, 0.10, 1.02, hexa("e9e4da"))
    for s in (1, -1):
        d.plate("Body", at(-0.02, 1.00, s * 0.335, rx=-s * 14), (0.140, 0.065, 0.110), 0.045, (0.5, 0.3), True, tris=90, runes=lambda q, s=s: marks(q[:, 0] + 0.02, q[:, 1], 0.045) * (q[:, 2] * s > 0.06), light=RUNE)

    def tablet(y, z, lean):
        place = at(-0.30, y, z, rx=lean, rz=8)
        lines = lambda q: torch.stack([marks(q[:, 2] + 0.03, q[:, 1] - v, 0.055) for v in (0.085, 0.0, -0.085)], 1).amax(1)

        def paint(c):
            q = place(c.p)
            c.albedo = STONE * (0.55 + 0.7 * noise(c.p, 34, 3))[:, None]
            c.rough = torch.full((len(c.p),), 0.9)
            over(c, step(0.140, 0.146, q[:, 1].abs()), bronze)
            over(c, lines(q), shine, RUNE)
        m.part("Body", "Main", lambda p: block(place(p), (0.030, 0.170, 0.095), 0.024) + 0.006 * noise(p, 18, 2), paint, 90, lambda p: 0.004 * noise(p, 50, 2) - 0.004 * lines(place(p)), density=1.2)
    tablet(1.22, 0.0, 0)
    tablet(1.12, 0.245, 22)
    tablet(1.12, -0.245, -22)
    d.arm("Body", -1, (0.04, 0.72, -0.42), (0.235, 0.78, -0.33))
    m.part("Body", "Main", lambda p: length(p - T(0.30, 0.93, -0.33)) - 0.062, lambda c: (shine(c, RUNE), setattr(c, "glow", c.glow * (0.45 + 0.55 * step(0.4, 0.6, noise(c.p, 26, 2)))[:, None])), 90)
    d.arm("ArmR", 1, (0.0, 0.74, 0.44), (0.225, 0.76, 0.40))
    haft = along((0.34, 1.36, 0.405), (0.20, 0.10, 0.405), (1, 0, 0))
    m.part("ArmR", "Main", lambda p: cylinder(haft(p), (0, 0, 0), (0, 1, 0), 0.026, 0.63, 0.008), lambda c: (hammered(c), over(c, step(-0.2, 0.2, torch.sin(haft(c.p)[:, 1] * 24)), bronze)), 90)
    head = lambda p: haft(p) - T(0, 0.60, 0)
    d.plate("ArmR", head, (0.105, 0.100, 0.048), 0.040, tris=90, trim=0.016, runes=lambda q: marks(q[:, 0] + 0.045, q[:, 1], 0.09) * (q[:, 2].abs() > 0.03), light=RUNE)
    m.part("ArmR", "Main", lambda p: ellipsoid(head(p), (0, 0.135, 0), (0.036, 0.060, 0.036)), lambda c: shine(c, RUNE), 50)
    d.heavy_legs(0.42, 0.180, 0.98)


@sculpture
def dwarf_behemoth(m):
    """A walking battery: a boiler on legs with two siege guns on a turntable."""
    m.scale = 2.55, 2.42, 2.55
    m.reach = 2.2
    d = Forge(m)
    d.plate("Body", at(0, 0.585, 0), (0.220, 0.080, 0.235), 0.045, (0, 0), tris=90)
    d.furnace_door("Body", at(0.212, 0.590, 0), (0.030, 0.060, 0.100))
    m.part("Body", "Main", lambda p: cylinder(p, (-0.02, 0.695, 0), (0, 1, 0), 0.200, 0.040, 0.01), bronze, 100, lambda p: -0.006 * step(0.3, 0.7, torch.sin(torch.atan2(p[:, 2], p[:, 0] + 0.02) * 26)))
    m.node("Turret", (-0.02, 0.735, 0))
    d.plate("Turret", at(-0.03, 0.860, 0), (0.230, 0.125, 0.205), 0.06, (0.25, 0.2), True, tris=150, trim=0.03, runes=d.bolt_runes(size=0.055, row=0.03))
    d.plate("Turret", at(0.165, 0.905, 0, rz=6), (0.050, 0.055, 0.105), 0.025, tris=70, trim=0.012, lamp=lambda q: step(0.018, 0.014, q[:, 1].abs()) * step(0.080, 0.076, q[:, 2].abs()) * (q[:, 0] > 0.02))
    d.plate("Turret", at(-0.03, 1.005, 0), (0.175, 0.030, 0.160), 0.026, (0.6, 0.6), True, tris=80)
    d.plate("Turret", at(-0.02, 1.050, 0), (0.090, 0.035, 0.090), 0.026, (0.5, 0.5), True, tris=70)
    for s in (1, -1):
        d.plate("Turret", at(-0.01, 0.935, s * 0.250), (0.125, 0.105, 0.055), 0.034, team=True, tris=80)
        d.plate("Turret", at(-0.02, 1.035, s * 0.335, rx=s * 4), (0.150, 0.022, 0.085), 0.016, (0.6, 0.6), True, tris=60)
        d.barrel("Turret", (0.60, 0.975, s * 0.335), (-0.21, 0.915, s * 0.335), 0.078, 0.70, (0.04, 0.32, 0.62, 0.95), tris=300, flare=0.12)
        d.chimney("Turret", -0.205, s * 0.115, 0.90, 1.32, 0.042, 100)
        m.part("Turret", "Main", tubes([spline([(-0.22, 0.80, s * 0.15, 0.022), (-0.30, 0.86, s * 0.13, 0.022), (-0.27, 0.98, s * 0.12, 0.022)])]), bronze, 60)
    beard = [spline([(0.215, 0.835, a * 0.12, 0.022), (0.262, 0.76, a * 0.135, 0.022), (0.262, 0.62 + 0.05 * abs(a), a * 0.09, 0.004)]) for a in (-1, -0.6, -0.2, 0.2, 0.6, 1)]
    m.part("Turret", "Main", tubes(beard, 0.004), lambda c: (hammered(c, IRON * 1.1), over(c, step(0.3, 0.6, torch.sin(c.p[:, 1] * 130)), bronze)), 170, lambda p: 0.004 * torch.sin(p[:, 1] * 260))
    d.heavy_legs(0.54, 0.185, 1.15)


@sculpture
def dwarf_iron_golem(m):
    """A statue of an ancestor in iron and stone, woken by the runes and the fire inside it."""
    m.scale = 2.45, 2.28, 2.45
    m.reach = 2.2
    d = Forge(m)
    d.plate("Body", at(0, 0.60, 0), (0.150, 0.075, 0.195), 0.045, tris=80)
    d.plate("Body", at(0, 0.735, 0), (0.165, 0.080, 0.185), 0.045, tris=80, lamp=lambda q: step(0.042, 0.038, q[:, 1].abs()) * step(0.12, 0.116, q[:, 2].abs()) * step(-0.3, 0.1, torch.sin(q[:, 2] * 170)) * (q[:, 0] > 0.1))
    d.plate("Body", at(0, 0.955, 0), (0.200, 0.150, 0.275), 0.075, (-0.1, -0.12), True, tris=160, trim=0.03, runes=lambda q: marks(q[:, 2] + 0.05, q[:, 1] + 0.02, 0.10) * (q[:, 0] > 0.1))
    d.plate("Body", at(-0.195, 0.945, 0), (0.060, 0.130, 0.170), 0.035, tris=70)
    for s in (1, -1):
        d.chimney("Body", -0.215, s * 0.105, 0.95, 1.32, 0.045)
    # Ancestor's mask
    d.plate("Body", at(0.075, 1.200, 0), (0.115, 0.105, 0.105), 0.045, (0.1, 0.1), tris=110, trim=0, lamp=lambda q: step(0.014, 0.010, (q[:, 1] - 0.010 - 0.25 * (q[:, 2].abs() - 0.045)).abs()) * step(0.026, 0.022, (q[:, 2].abs() - 0.048).abs()) * (q[:, 0] > 0.06), studs=False)
    d.plate("Body", at(0.070, 1.275, 0), (0.135, 0.030, 0.125), 0.024, colour=BRONZE, tris=60, trim=0)
    d.plate("Body", at(0.050, 1.345, 0), (0.100, 0.055, 0.095), 0.045, (0.7, 0.7), True, tris=80)
    d.plate("Body", at(0.200, 1.185, 0, rz=6), (0.018, 0.050, 0.020), 0.012, colour=BRONZE, tris=30, trim=0, studs=False)
    for z, low in ((0, 0.21), (0.052, 0.175), (-0.052, 0.175), (0.098, 0.125), (-0.098, 0.125)):
        d.plate("Body", at(0.185 - 0.5 * abs(z), 1.130 - low / 2, z, rz=-6), (0.024, low / 2, 0.024), 0.014, (0, 0.10), colour=BRONZE, tris=50, trim=0, studs=False)
    for node, s in (("ArmL", -1), ("ArmR", 1)):
        m.node(node, (0, 1.05, s * 0.32))
        d.plate(node, at(0, 1.10, s * 0.375, rx=-s * 10), (0.150, 0.100, 0.115), 0.055, (0.4, 0.3), True, tris=110, trim=0.025)
        m.part(node, "Main", tubes([[(0, 1.05, s * 0.36, 0.072), (0.0, 0.80, s * 0.42, 0.062)]]), lambda c: metal(c, IRON * 0.7, 0.6), 60, lambda p: -0.006 * step(0.3, 0.7, torch.sin(p[:, 1] * 190)))
        fore = along((0.0, 0.84, s * 0.42), (0.11, 0.60, s * 0.42))
        d.plate(node, fore, (0.098, 0.135, 0.095), 0.040, (0.15, 0.12), tris=100, runes=lambda q, s=s: marks(q[:, 0] + 0.03, q[:, 1], 0.06) * (q[:, 2] * s > 0.05))
        if s > 0:  # a rune hammer in place of the right hand, to slam the ground
            head = at(0.170, 0.455, s * 0.43, rz=-20)
            d.plate(node, head, (0.150, 0.110, 0.115), 0.040, tris=110, trim=0, runes=lambda q: marks(q[:, 0] + 0.045, q[:, 1], 0.09) * (q[:, 2].abs() > 0.08), light=RUNE)
            for end in (1, -1):
                d.plate(node, lambda p, h=head, end=end: h(p) - T(end * 0.140, 0, 0), (0.034, 0.128, 0.132), 0.032, colour=BRONZE, tris=80, trim=0)
            continue
        hand = at(0.140, 0.500, s * 0.42, rz=-24)
        d.plate(node, hand, (0.105, 0.080, 0.105), 0.040, tris=80, trim=0)
        for k in range(3):
            d.plate(node, lambda p, k=k, h=hand: h(p) - T(0.055, -0.095, (k - 1) * 0.068), (0.055, 0.042, 0.028), 0.018, colour=BRONZE, tris=40, trim=0, studs=False)
    d.heavy_legs(0.56, 0.180, 1.12)
