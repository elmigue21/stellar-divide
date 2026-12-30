"""Dwarven buildings of the concept picture: great faceted blocks of dark stone with fire and gold runes set in them.

Laid out small, with a footprint about 0.94 wide; m.scale makes them full size."""
from math import cos, pi, sin

import torch

from .dwarf_buildings import Keep
from .dwarf_ironguard import FIRE, TEAM, gilt, marks
from .dwarf_units import HOT, at, furnace
from .dwarf_warband import GUN, dwarf_behemoth, strokes
from .sculpt import (Placed, T, along, block, bump, cloth, cylinder, ellipsoid, hexa, length, made_of, mix, noise, over, scatter, sculpture, shine, smax, smin,
                     spline, step, tubes, turned, weathered)

SLATE, MOSS, EMBER = hexa("4b4d56"), hexa("5c7038"), hexa("ff4a10")


def hewn(c, colour=SLATE):
    """Dark stone with chipped pale edges, stains, and a little moss near the ground."""
    c.albedo = colour * (0.46 + 0.62 * noise(c.p, 17, 4))[:, None]
    c.albedo = mix(c.albedo, colour * 0.8 + 0.30, step(0.15, 0.6, c.edge) * 0.65)
    c.albedo = c.albedo * (1 - 0.18 * bump(noise(c.p, 9, 2) - 0.5, 0.012))[:, None]
    c.albedo = mix(c.albedo, MOSS * (0.5 + 0.7 * noise(c.p, 60, 2))[:, None], step(0.52, 0.66, noise(c.p, 7, 3)) * step(0.16, 0.02, c.p[:, 1]) * (c.n[:, 1] > 0.3) * 0.8)
    c.rough = torch.full((len(c.p),), 0.92)


def lit(c, signs):
    """A field of firelight with brighter signs cut in it."""
    shine(c, hexa("d2600c"))
    c.glow = c.glow * (0.50 + 0.35 * noise(c.p, 14, 2))[:, None]
    over(c, signs.clamp(0, 1), shine, HOT)


def ribbon(u, v, points):
    """Distance in a plane to a line whose width changes, how wide it is there, how far along, and how far to the side."""
    best = None
    run = 0.0
    q = torch.stack([u, v], 1)
    for (ax, ay, ar), (bx, by, br) in zip(points, points[1:]):
        a, d = T(ax, ay), T(bx - ax, by - ay)
        long = float(length(d))
        t = ((q - a) @ d / long ** 2).clamp(0, 1)
        off = q - a - t[:, None] * d
        side = (d[0] * off[:, 1] - d[1] * off[:, 0]) / long
        r = ar + (br - ar) * t
        now = torch.stack([length(off) - r, r, run + t * long, side], 1)
        best = now if best is None else torch.where((now[:, 0] < best[:, 0])[:, None], now, best)
        run += long
    return best.unbind(1)


class Hall(Keep):
    def rock(self, place, half, cut=0.04, taper=(0, 0), tris=80, colour=SLATE, node="Body"):
        """A cut block of dark stone: hard edges worn bright, courses scored across the tall ones."""
        def sides(p):
            q = place(p)
            x, y, z = q[:, 0].abs() + taper[0] * q[:, 1] - half[0], q[:, 1].abs() - half[1], q[:, 2].abs() + taper[1] * q[:, 1] - half[2]
            two = torch.stack([x, y, z, (x + z + cut) * 0.7071, (y + z + cut) * 0.7071, (x + y + cut) * 0.7071], 1).topk(2, 1).values
            return two[:, 0] - two[:, 1]
        course = lambda p: step(0.0045, 0.002, ((place(p)[:, 1] + half[1]) % 0.125 - 0.0625).abs()) if half[1] > 0.10 else torch.zeros(len(p))

        def paint(c):
            hewn(c, colour)
            c.albedo = mix(c.albedo, colour * 0.7 + 0.33, step(0.010, 0.003, sides(c.p) + 0.006 * (noise(c.p, 40, 2) - 0.5)) * 0.55)
            c.albedo = c.albedo * (1 - 0.6 * course(c.p))[:, None]
        self.m.part(node, "Main", lambda p: block(place(p), half, cut, taper, bevel=0.003), paint, tris, lambda p: 0.004 * noise(p, 26, 3) - 0.005 * course(p))

    def ground(self, high=0.045, corner=0.14):
        h = self.half
        self.m.part("Body", "Main", lambda p: smax(block(p - T(0, high / 2, 0), (h, high / 2, h), 0.014), (p[:, 0].abs() + p[:, 2].abs() - 2 * h + corner) * 0.7071, 0.006), lambda c: self.flags(c), 140, lambda p: -0.005 * self.joints(p)[0])

    def joints(self, p):
        row = torch.floor(p[:, 0] / 0.13)
        u = p[:, 2] / 0.17 + scatter(row, row * 0 + 3)
        edge = torch.minimum((p[:, 0] / 0.13 - row - 0.5).abs() * -0.13 + 0.065, ((u - torch.floor(u)) - 0.5).abs() * -0.17 + 0.085)
        return step(0.008, 0.003, edge), scatter(row, torch.floor(u))

    def flags(self, c):
        joint, tone = self.joints(c.p)
        hewn(c, SLATE * 0.95)
        c.albedo = c.albedo * ((0.80 + 0.35 * tone) * (1 - 0.6 * joint))[:, None]

    def rubble(self, spots):
        """Loose blocks round the foot."""
        for k, (x, z, r) in enumerate(spots):
            self.rock(at(x, 0.04 + r * 0.6, z, rx=k * 17 % 30 - 15, ry=k * 47, rz=k * 29 % 24 - 12), (r, r * 0.8, r * 1.15), r * 0.4, tris=36)

    def plaque(self, place, high, wide, size=0.075, pointed=False, node="Body", rows=None):
        """A plate of fire framed in gold, facing x of its place, with a column of signs."""
        count = rows or max(1, round(high * 2 / (size * 0.95)))
        ys = [(k - (count - 1) / 2) * size * 0.95 for k in range(count)]
        signs = lambda q: sum(marks((q[:, 2] + (0.5 + k * 3) * size) / size * 0.034, (q[:, 1] - y) / size * 0.034, 0.034) * (q[:, 2].abs() < size / 2) for k, y in enumerate(ys))
        rim = lambda q: torch.maximum(torch.maximum(q[:, 1].abs() - high, q[:, 2].abs() - wide), (-q[:, 1] + 0.9 * q[:, 2].abs() - high) * 0.75 if pointed else q[:, 1] * 0 - 1)
        self.m.part(node, "Main", lambda p: smax(rim(place(p)), place(p)[:, 0].abs() - 0.016, 0.004), lambda c: (lit(c, signs(place(c.p))), over(c, step(-0.017, -0.013, rim(place(c.p))), gilt)), 56,
                    lambda p: 0.005 * step(-0.017, -0.013, rim(place(p))) - 0.004 * signs(place(p)))

    def gate(self, place, wide, high, deep=0.05, stone=0.045, tris=130, signs=True):
        """A pointed doorway full of firelight in a stone frame, facing x of its place, standing on y = 0."""
        arch = lambda q, w, h: torch.maximum(torch.maximum(q[:, 2].abs() - w, (q[:, 1] + 0.62 * q[:, 2].abs() - h) * 0.85), -q[:, 1])
        hole = lambda q: smax(arch(q, wide, high), 0.004 - q[:, 0], 0.004)
        self.m.part("Body", "Main", lambda p: smax(smax(arch(place(p), wide + stone, high + stone), place(p)[:, 0].abs() - deep, 0.010), -hole(place(p)), 0.004),
                    lambda c: (hewn(c), over(c, step(0.011, 0.008, arch(place(c.p), wide, high)) * (place(c.p)[:, 0] > deep * 0.7), gilt)), tris)
        leaves = lambda q: (step(0.0055, 0.003, q[:, 2].abs()) + step(0.007, 0.004, (arch(q, wide, high) + 0.022).abs()) + sum(marks((q[:, 2].abs() - wide * 0.48) / (wide * 0.6) * 0.034 + 0.017, (q[:, 1] - y * high) / (wide * 0.6) * 0.034, 0.034) * ((q[:, 2].abs() - wide * 0.48).abs() < wide * 0.3) for y in (0.28, 0.58))) if signs else q[:, 0] * 0
        self.m.part("Body", "Main", lambda p: smax(arch(place(p), wide + 0.01, high + 0.01), (place(p)[:, 0] - 0.002).abs() - 0.010, 0.002), lambda c: lit(c, leaves(place(c.p))), 40)

    def stairs(self, place, wide, count=4, rise=0.020, run=0.028):
        """Steps going up against x of their place, from the ground at x = 0."""
        for k in range(count):
            deep = run * (count - k) / 2
            self.m.part("Body", "Main", lambda p, k=k, deep=deep: block(place(p) - T(-run * k - deep, rise * (k + 0.5), 0), (deep, rise / 2 + 0.002, wide), 0.006, bevel=0.004), lambda c: hewn(c, SLATE * 1.12), 30)

    def banner(self, x, z, high, wide, long, yaw=0.0, foot=0.04):
        """A war banner on a pole: cloth in the team's colour, edged and signed in gold."""
        place = lambda p: turned(p, (x, high - 0.030, z), ry=yaw)
        self.m.part("Body", "Main", tubes([[(x, foot, z, 0.012), (x, high + 0.02, z, 0.011)], [(x, high + 0.02, z, 0.022), (x, high + 0.085, z, 0.002)]]), gilt, 50)
        self.m.part("Body", "Main", lambda p: cylinder(place(p), (0.016, 0.006, 0), (0, 0, 1), 0.010, wide + 0.018, 0.004), gilt, 40)
        cut = lambda q: torch.maximum(torch.maximum(q[:, 2].abs() - wide, q[:, 1]), (-q[:, 1] + 0.75 * q[:, 2].abs() - long) * 0.8)
        wave = lambda q: q[:, 0] - 0.022 - 0.008 * torch.sin(q[:, 1] * 24)
        knot = strokes([[(long * -0.24, 0), (long * -0.42, wide * 0.42), (long * -0.58, 0), (long * -0.42, -wide * 0.42), (long * -0.24, 0)], [(long * -0.50, wide * 0.36), (long * -0.72, 0), (long * -0.50, -wide * 0.36)]], 0.007)

        def paint(c):
            q = place(c.p)
            cloth(c, TEAM, 0)
            made_of(c, None)  # no weave: from afar it would shimmer
            c.albedo = TEAM * (0.62 + 0.45 * noise(c.p, 8, 3) + 0.12 * c.n[:, 1])[:, None]
            c.albedo = c.albedo * (1 - 0.62 * torch.maximum(step(-0.013, -0.010, cut(q)), step(0.003, 0.0, knot(q))))[:, None]
        self.m.part("Body", "Team", lambda p: smax(cut(place(p)), wave(place(p)).abs() - 0.006, 0.002) * 0.85, paint, 90)

    def painted(self, place, half, cut=0.02, taper=(0, 0), tris=60, node="Body"):
        """A slab of stone painted in the team's colour, worn at the edges."""
        self.m.part(node, "Team", lambda p: block(place(p), half, cut, taper, bevel=0.008), lambda c: (weathered(c, TEAM * (0.62 + 0.45 * noise(c.p, 15, 3))[:, None], 1.0, "9a9a9a"),
                    over(c, step(0.007, 0.004, (place(c.p)[:, 0].abs() - half[0] * 0.55).abs()), weathered, TEAM * 0.40)), tris, lambda p: 0.004 * noise(p, 30, 3))

    def curve(self, place, points, thick, tris=160, tip=None, size=0.055, signs=True, node="Body"):
        """A horn or an arch: a square-edged beam bent in the plane of y and z of its place, signs of fire along its face.
        thick is how deep it is for its width; tip says from how far along it is gold."""
        path = [tuple(p) for p in spline(points, 5)]
        run = lambda p: ribbon(place(p)[:, 2], place(p)[:, 1], path)

        def shape(p):
            d, r, _, _ = run(p)
            return smax(d, place(p)[:, 0].abs() - thick * r, 0.012) * 0.92

        def paint(c):
            d, r, s, side = run(c.p)
            hewn(c)
            c.albedo = c.albedo * (1 - 0.65 * step(0.008, 0.004, (s % 0.17 - 0.085).abs()))[:, None]
            if signs:
                face = place(c.p)[:, 0].abs() > thick * r * 0.80
                over(c, step(size * 0.52, size * 0.46, side.abs()) * face * (r > size * 0.62) * (s % 0.17 > 0.050), lambda k: lit(k, marks(run(k.p)[2] / size * 0.034, run(k.p)[3] / size * 0.034, 0.034)))
            if tip:
                over(c, step(tip - 0.004, tip + 0.004, s), lambda k: (gilt(k), setattr(k, "glow", (FIRE * 0.55).expand(len(k.p), 3).clone())))
        self.m.part(node, "Main", shape, paint, tris, lambda p: 0.004 * noise(p, 26, 3))

    def crystals(self, x, y, z, size, count=5, node="Body", tris=60, float_=False):
        """A cluster of burning crystals."""
        for k in range(count):
            turn = k * 2.4 + 0.5
            lean = 0 if k == 0 else 24 + 6 * (k % 3)
            tall, wide = size * (1.0 if k == 0 else 0.62 - 0.05 * (k % 3)), size * (0.20 if k == 0 else 0.15)
            gem = at(x + (0 if k == 0 else 0.12 * size * cos(turn)), y, z + (0 if k == 0 else 0.12 * size * sin(turn)), rx=lean * sin(turn), rz=-lean * cos(turn))

            def shard(p, gem=gem, tall=tall, wide=wide):
                q = gem(p)
                side = torch.maximum(q[:, 0].abs(), q[:, 0].abs() * 0.5 + q[:, 2].abs() * 0.866)
                return torch.stack([side - wide, (side + (q[:, 1] - tall) * 0.50) * 0.89, (side - (q[:, 1] + wide * (1.6 if float_ else 0.3)) * 0.62) * 0.85], 1).amax(1)

            def paint(c, gem=gem, tall=tall):
                q = gem(c.p)
                shine(c, EMBER)
                c.glow = mix((EMBER * 0.50).expand(len(c.p), 3), HOT.expand(len(c.p), 3) * 0.95, step(0.4, 0.8, noise(c.p, 26, 2)) * 0.25 + 0.45 * step(tall * 0.5, 0, q[:, 1]))
                c.glow = c.glow * (0.70 + 0.45 * (c.n @ T(0.45, 0.75, 0.5)).clamp(0, 1))[:, None]
            self.m.part(node, "Main", shard, paint, tris if k == 0 else round(tris * 0.65))


def beards(p):
    return noise(p * T(1, 0.16, 1), 62, 3)


@sculpture
def dwarf_worldforge_citadel(m):
    """A fortress carved as a giant dwarf's head: a helmet for a roof and a burning gate in his beard."""
    k = Hall(m, 3.95, 0.475)
    k.ground(0.05, 0.16)
    # The head
    brow = tubes([[(0.268, 0.672, s * 0.018, 0.030), (0.262, 0.702, s * 0.085, 0.034), (0.190, 0.682, s * 0.165, 0.020)] for s in (1, -1)], 0.02)
    nose = tubes([[(0.255, 0.680, 0, 0.028), (0.300, 0.600, 0, 0.034), (0.318, 0.553, 0, 0.044)], [(0.285, 0.548, 0.036, 0.028), (0.285, 0.548, -0.036, 0.028)]], 0.015)

    def face(p):
        d = smin(ellipsoid(p, (0.060, 0.640, 0), (0.205, 0.235, 0.200)), nose(p), 0.02)
        d = smin(d, torch.minimum(ellipsoid(p, (0.185, 0.565, 0.105), (0.075, 0.062, 0.062)), ellipsoid(p, (0.185, 0.565, -0.105), (0.075, 0.062, 0.062))), 0.03)
        d = smax(d, -torch.minimum(ellipsoid(p, (0.268, 0.640, 0.078), (0.050, 0.030, 0.050)), ellipsoid(p, (0.268, 0.640, -0.078), (0.050, 0.030, 0.050))), 0.015)
        return smin(d, brow(p), 0.012)

    def carved(c):
        hewn(c, SLATE * 1.12)
        c.albedo = c.albedo * (0.72 + 0.40 * c.light)[:, None]
    m.part("Body", "Main", face, carved, 620, lambda p: 0.004 * noise(p, 34, 3), 150, 1.2)
    for s in (1, -1):
        m.part("Body", "Main", lambda p, s=s: ellipsoid(p, (0.226, 0.640, s * 0.078), (0.026, 0.015, 0.034)), lambda c: (shine(c, FIRE), setattr(c, "glow", mix(FIRE.expand(len(c.p), 3), HOT.expand(len(c.p), 3), torch.full((len(c.p),), 0.5)))), 40, density=1.2)
        m.part("Body", "Main", lambda p, s=s: smax(ellipsoid(p, (0.055, 0.620, s * 0.200), (0.045, 0.062, 0.030)), -ellipsoid(p, (0.072, 0.620, s * 0.226), (0.026, 0.040, 0.022)), 0.006), carved, 60)
    # Beard and moustache, parted round the gate
    locks = []
    for i in range(17):
        a = (i - 8) / 8
        out = 0.112 * (1 if a > 0 else -1 if a < 0 else 0)
        low = 0.425 if abs(a) < 0.30 else 0.10 + 0.10 * abs(a)
        z1 = a * 0.150 + (out if abs(a) >= 0.30 else 0) * 0.8
        locks.append(spline([(0.215 - 0.09 * a * a, 0.535 + 0.04 * a * a, a * 0.165, 0.040), (0.300 - 0.10 * a * a, 0.455, a * 0.190, 0.046),
                             (0.320 - 0.07 * a * a, max(low + 0.05, 0.330), z1 * 1.05, 0.044), (0.325 - 0.05 * a * a, low, z1 * 1.02, 0.012)], 3))
    for s in (1, -1):
        locks.append(spline([(0.300, 0.520, s * 0.015, 0.030), (0.318, 0.495, s * 0.085, 0.038), (0.292, 0.430, s * 0.150, 0.030), (0.295, 0.360, s * 0.190, 0.006)]))
    mane = tubes(locks, 0.012)

    def hairy(c):
        carved(c)
        c.albedo = c.albedo * (0.55 + 0.75 * beards(mane(c.p, True)[1]))[:, None]
    m.part("Body", "Main", mane, hairy, 900, lambda p: 0.010 * beards(mane(p, True)[1]), 150)
    k.rock(at(0.095, 0.250, 0), (0.175, 0.215, 0.215), 0.06, (-0.02, 0.05), 80)
    # Helmet: a cap of stone with painted bands, and a point
    dome = lambda p: smax(ellipsoid(p, (0.045, 0.705, 0), (0.222, 0.205, 0.214)), 0.722 - p[:, 1] - 0.10 * (0.06 - p[:, 0]).clamp(min=0), 0.012)
    m.part("Body", "Main", dome, carved, 260, lambda p: 0.004 * noise(p, 30, 3))
    m.part("Body", "Team", lambda p: smax(dome(p) - 0.013, torch.minimum(p[:, 2].abs() - 0.052, (p[:, 1] - 0.752).abs() - 0.026), 0.004), lambda c: (weathered(c, TEAM * 0.85, 1.0, "9a9a9a"), over(c, marks(c.p[:, 2] / 2.0, (c.p[:, 1] - 0.752) / 2.0, 0.034), weathered, TEAM * 0.35)), 260)
    k.rock(at(0.030, 0.945, 0, rz=8), (0.105, 0.080, 0.040), 0.030, (0.8, 0.3), 70)
    # Leaning towers of rock
    for s in (1, -1):
        k.rock(at(-0.010, 0.400, s * 0.285, rx=s * 6, rz=4), (0.130, 0.385, 0.078), 0.050, (0.12, 0.06), 100)
        k.painted(lambda p, f=at(-0.010, 0.400, s * 0.285, rx=s * 6, rz=4): f(p) - T(0, 0.388, 0), (0.078, 0.018, 0.048), 0.014, (0.3, 0.3))
        k.rock(at(0.020, 0.270, s * 0.390, rx=s * 9), (0.120, 0.260, 0.062), 0.040, (0.10, 0.05), 90)
        k.curve(at(0.165, 0, s * 0.372), [(0, 0.040, 0.050), (0, 0.250, 0.048), (-s * 0.060, 0.380, 0.044), (-s * 0.110, 0.480, 0.040)], 0.9, 120, size=0.050)
        k.rock(at(-0.250, 0.300, s * 0.220, rz=-8, rx=s * 5), (0.120, 0.290, 0.130), 0.060, (0.15, 0.12), 90)
        k.banner(0.400, s * 0.265, 0.400, 0.062, 0.235)
    k.rock(at(-0.270, 0.420, 0, rz=-7), (0.120, 0.400, 0.130), 0.060, (0.15, 0.15), 100)
    k.painted(lambda p, f=at(-0.270, 0.420, 0, rz=-7): f(p) - T(0, 0.402, 0), (0.056, 0.018, 0.066), 0.014, (0.4, 0.3))
    k.gate(at(0.375, 0.085, 0), 0.080, 0.300, 0.046, 0.044, 150)
    k.stairs(at(0.472, 0.030, 0), 0.130, 3, 0.019, 0.022)
    for s in (1, -1):
        k.rock(at(0.420, 0.095, s * 0.158), (0.040, 0.060, 0.030), 0.014, tris=40)
    k.rubble([(0.30, 0.42, 0.034), (0.34, -0.42, 0.030), (-0.38, 0.38, 0.045), (-0.40, -0.36, 0.040), (0.43, 0.36, 0.022)])


@sculpture
def dwarf_deepcore_extractor(m):
    """A giant upright grinding wheel, runes burning round its rim, on an axle as thick as a tree."""
    k = Hall(m, 3.0, 0.4667)
    k.ground(0.045, 0.16)
    hub = lambda p: turned(p, (-0.110, 0.425, -0.130), ry=36)
    big, deep = 0.370, 0.080
    r = lambda q: length(q[:, :2])
    turn = lambda q: torch.atan2(q[:, 1], q[:, 0])

    def wheel(p):
        q = hub(p)
        rim = smax(r(q) - big, q[:, 2].abs() - deep, 0.014)
        return smax(rim, -smax(r(q) - 0.285, deep - 0.030 - q[:, 2].abs(), 0.006), 0.006)

    def paint(c):
        q = hub(c.p)
        a, d = turn(q), r(q)
        hewn(c)
        tread = d > big - 0.012
        c.albedo = c.albedo * (1 - 0.65 * step(0.010, 0.005, ((a / (2 * pi) * 14) % 1 - 0.5).abs() * big * 0.45) * (d > 0.290))[:, None]
        over(c, (d < 0.283) * 1.0, weathered, hexa("3a3330"), 0.6, "8a7a60")
        over(c, (d < 0.283) * step(0.006, 0.003, ((a / (2 * pi) * 20) % 1 - 0.5).abs() * d * 0.31), weathered, hexa("17130f"))
        ring = step(0.032, 0.029, (d - 0.238).abs()) * (d < 0.283)
        over(c, ring, lambda v: lit(v, marks(turn(hub(v.p)) * 0.238 / 0.058 * 0.034, (r(hub(v.p)) - 0.238) / 0.058 * 0.034, 0.034)))
        over(c, step(0.007, 0.004, (d - 0.200).abs()) + step(0.008, 0.005, (d - 0.277).abs()), gilt)
        plate = tread * step(0.040, 0.037, q[:, 2].abs()) * (((a / (2 * pi) * 14) % 1 - 0.5).abs() < 0.36)
        over(c, plate, lambda v: lit(v, marks(turn(hub(v.p)) * big / 0.070 * 0.034, hub(v.p)[:, 2] / 0.070 * 0.034, 0.034)))
    m.part("Body", "Main", wheel, paint, 900, lambda p: 0.004 * noise(p, 26, 3), 150)
    for s in (1, -1):  # painted bands round both faces
        m.part("Body", "Team", lambda p, s=s: smax((r(hub(p)) - 0.326).abs() - 0.024, (hub(p)[:, 2] - s * deep).abs() - 0.008, 0.003), lambda c: weathered(c, TEAM * 0.9, 1.0, "9a9a9a"), 190, grid=140)
    m.part("Body", "Team", lambda p: smax((r(hub(p)) - big).abs() - 0.008, (hub(p)[:, 2].abs() - 0.064).abs() - 0.011, 0.003), lambda c: weathered(c, TEAM * 0.9, 1.0, "9a9a9a"), 260, grid=140)
    # Axle
    ribs = lambda q: step(0.3, 0.6, torch.sin(q[:, 2] * 120)) * (q[:, 2] > 0.18) * (q[:, 2] < 0.29)
    m.part("Body", "Main", lambda p: cylinder(hub(p), (0, 0, 0.200), (0, 0, 1), 0.052, 0.340, 0.010), lambda c: (weathered(c, GUN * 1.3, 0.8, "9aa0a6"), over(c, step(0.014, 0.011, (hub(c.p)[:, 2] - 0.42).abs()), gilt)), 130, lambda p: -0.010 * ribs(hub(p)))
    for z, wide, half in ((0.0, 0.092, 0.115), (0.135, 0.078, 0.022), (0.345, 0.082, 0.050), (0.500, 0.072, 0.040)):
        m.part("Body", "Main", lambda p, z=z, w=wide, h=half: block(hub(p) - T(0, 0, z), (w, w, h), w * 0.55, bevel=0.008), lambda c, z=z, h=half: (hewn(c, SLATE * 0.9), over(c, step(h - 0.016, h - 0.012, (hub(c.p)[:, 2] - z).abs()), gilt)), 90)
    # Cradles under it
    for z, wide in ((0.345, 0.110), (0.500, 0.085)):
        k.rock(lambda p, z=z: hub(p) - T(0, -0.225, z), (wide, 0.175, 0.066), 0.030, (0.14, 0), 90)
    k.plaque(lambda p: turned(hub(p) - T(0, -0.215, 0.418), (0, 0, 0), ry=-90), 0.075, 0.045, 0.060)
    k.plaque(lambda p: hub(p) - T(0.098, -0.225, 0.345), 0.085, 0.040, 0.060)
    for s in (1, -1):
        k.rock(lambda p, s=s: hub(p) - T(s * 0.215, -0.340, 0), (0.120, 0.060, 0.115), 0.030, (0.5, 0.2), 70)
    k.crystals(0.355, 0.040, -0.020, 0.200, 6)
    k.crystals(0.330, 0.150, 0.385, 0.165, 5)
    k.rock(at(0.330, 0.095, 0.380), (0.095, 0.065, 0.070), 0.026, (0.15, 0.15), 60)
    k.banner(-0.390, 0.300, 0.520, 0.070, 0.280, 0)
    k.rubble([(0.22, -0.36, 0.045), (0.40, -0.26, 0.034), (0.10, 0.10, 0.032), (0.42, 0.16, 0.028), (-0.36, -0.40, 0.030), (-0.20, 0.38, 0.045)])


@sculpture
def dwarf_runebound_hall(m):
    """A lodge under a great stone roof beam that ends in two burning horns."""
    k = Hall(m, 3.0, 0.4667)
    k.ground(0.045, 0.14)
    k.rock(at(-0.030, 0.200, 0), (0.300, 0.165, 0.330), 0.050, (0.10, 0.10), 110)
    # Roof slopes in the team's colour, between ribs of stone
    for s in (1, -1):
        for z in (0.170, -0.170):
            k.painted(lambda p, s=s, z=z: turned(p, (-0.030 + s * 0.170, 0.425, z), rz=-s * 42), (0.175, 0.020, 0.100), 0.014, tris=70)
    k.rock(at(-0.030, 0.400, 0), (0.190, 0.120, 0.285), 0.040, (0.9, 0.08), 80)
    for z in (0.300, 0.0, -0.300):
        for s in (1, -1):
            k.rock(lambda p, s=s, z=z: turned(p, (-0.030 + s * 0.190, 0.420, z), rz=-s * 42), (0.215, 0.034, 0.042), 0.016, tris=60)
    # Ridge beam and the horns on its ends
    beam = lambda p: p - T(-0.030, 0.575, 0)
    m.part("Body", "Main", lambda p: block(beam(p), (0.072, 0.066, 0.320), 0.040, bevel=0.010), lambda c: (hewn(c), over(c, step(0.015, 0.011, (c.p[:, 2].abs() - 0.215).abs()), gilt)), 110, lambda p: 0.004 * noise(p * T(1, 1, 0.2), 40, 2))
    k.rock(lambda p: beam(p) - T(0, 0.004, 0), (0.092, 0.084, 0.066), 0.040, tris=70)
    for s in (1, -1):
        k.curve(at(-0.030, 0, 0), [(s * 0.285, 0.580, 0.076), (s * 0.372, 0.655, 0.080), (s * 0.392, 0.790, 0.062), (s * 0.350, 0.900, 0.036), (s * 0.262, 0.965, 0.004)], 0.95, 230, tip=0.250, size=0.062)
    # Front: chevron of beams, the clan's plate, and three burning doors
    for s in (1, -1):
        k.rock(at(0.300, 0.420, s * 0.120, rx=s * 40), (0.050, 0.036, 0.185), 0.016, tris=70)
        k.plaque(at(0.352, 0.428, s * 0.130, rx=s * 40), 0.017, 0.110, 0.030, rows=1)
        k.gate(at(0.285, 0.060, s * 0.262), 0.045, 0.175, 0.040, 0.036, 100)
        k.rock(at(0.315, 0.170, s * 0.160), (0.048, 0.140, 0.038), 0.022, (0.12, 0.1), 70)
        k.plaque(at(0.364, 0.160, s * 0.160), 0.060, 0.026, 0.044)
        for x in (0.200, -0.310):
            k.rock(at(x, 0.130, s * 0.385, rx=s * 12), (0.085, 0.120, 0.055), 0.032, (0.2, 0.2), 70)
    k.gate(at(0.315, 0.090, 0), 0.066, 0.225, 0.046, 0.038, 130)
    crest = at(0.372, 0.475, 0)
    rim = lambda q: torch.maximum(torch.maximum(q[:, 1] - 0.090, q[:, 2].abs() - 0.066), (-q[:, 1] + 0.9 * q[:, 2].abs() - 0.105) * 0.75)
    m.part("Body", "Main", lambda p: smax(rim(crest(p)), crest(p)[:, 0].abs() - 0.028, 0.006), lambda c: weathered(c, GUN, 0.7, "9aa0a6"), 70)
    m.part("Body", "Main", lambda p: smax((crest(p)[:, 0] - 0.028).abs() - 0.010, torch.minimum((rim(crest(p)) + 0.014).abs() - 0.009, strokes([[(-0.070, 0), (0.050, 0)], [(-0.040, 0.0), (0.045, 0.034)], [(-0.040, 0.0), (0.045, -0.034)]], 0.008)(crest(p))), 0.003),
           lambda c: (gilt(c), setattr(c, "glow", (FIRE * 0.45).expand(len(c.p), 3).clone())), 170, grid=130)
    k.stairs(at(0.462, 0.030, 0), 0.105, 4, 0.016, 0.022)
    for s in (1, -1):
        k.rock(at(0.415, 0.085, s * 0.138), (0.040, 0.050, 0.026), 0.012, tris=36)
    k.rubble([(0.40, 0.36, 0.030), (0.42, -0.34, 0.026), (-0.41, 0.25, 0.030), (-0.40, -0.30, 0.036)])


@sculpture
def dwarf_thunderforge_arsenal(m):
    """A gun like a giant's crossbow bolt on a stone tower, over a lodge with a burning arch."""
    k = Hall(m, 2.93, 0.4667)
    k.ground(0.045, 0.14)
    k.rock(at(-0.110, 0.130, -0.030), (0.270, 0.095, 0.330), 0.050, (0.15, 0.12), 100)
    # Tower
    k.rock(at(-0.110, 0.370, 0.070), (0.130, 0.200, 0.130), 0.040, (0.18, 0.18), 100)
    k.rock(at(-0.110, 0.590, 0.070), (0.105, 0.030, 0.105), 0.020, tris=50)
    k.plaque(at(0.024, 0.365, 0.070, rz=9), 0.125, 0.030, 0.052)
    k.plaque(lambda p: turned(turned(p, (-0.110, 0.365, 0.070), ry=-90), (0.134, 0, 0), rz=9), 0.125, 0.030, 0.052)
    for x, z in ((0.0, 0.180), (0.0, -0.040), (-0.220, 0.180), (-0.220, -0.040)):
        k.rock(at(x, 0.300, z, ry=45), (0.040, 0.140, 0.040), 0.014, (0.1, 0.1), 40)
    # Turning mount with a round gear at the side
    k.rock(at(-0.110, 0.690, 0.070), (0.072, 0.080, 0.052), 0.022, tris=60)
    for s in (1, -1):
        k.painted(at(-0.110, 0.715, 0.070 + s * 0.072), (0.090, 0.085, 0.020), 0.030, tris=60)
    gear = lambda p: p - T(-0.080, 0.725, 0.185)
    face = lambda q: length(q[:, :2])
    cog = lambda q: 0.012 * step(-0.2, 0.2, torch.sin(torch.atan2(q[:, 1], q[:, 0]) * 10))
    m.part("Body", "Main", lambda p: smax(face(gear(p)) - 0.088 - cog(gear(p)), gear(p)[:, 2].abs() - 0.030, 0.006) * 0.85, lambda c: (weathered(c, GUN * 1.2, 0.8, "9aa0a6"), over(c, step(0.060, 0.057, face(gear(c.p))), lambda v: lit(v, step(0.008, 0.005, (face(gear(v.p)) - 0.038).abs()) + step(0.014, 0.010, face(gear(v.p))))), over(c, step(0.008, 0.005, (face(gear(c.p)) - 0.066).abs()), gilt)), 190)
    # The gun: long, and pointed at both ends
    gun = along((0.430, 1.030, 0.070), (-0.420, 0.640, 0.070), (0, 1, 0))
    wide = lambda q: 0.012 + 0.056 * (1 - (q[:, 1].abs() / 0.470).clamp(max=1) ** 1.6)
    half = float(length(T(0.850, 0.390, 0.0))) / 2
    m.part("Body", "Main", lambda p: smax(torch.maximum(torch.maximum(gun(p)[:, 0].abs(), gun(p)[:, 2].abs()) - wide(gun(p)), (gun(p)[:, 0].abs() + gun(p)[:, 2].abs()) * 0.7071 - wide(gun(p)) * 0.95), gun(p)[:, 1].abs() - half, 0.004),
           lambda c: (weathered(c, hexa("585c64"), 0.9, "a8acb2"), over(c, step(0.012, 0.009, ((gun(c.p)[:, 1] + 0.02) % 0.150 - 0.075).abs()), gilt), over(c, marks(gun(c.p)[:, 1] / 1.4, gun(c.p)[:, 0] / 1.4, 0.034) * (gun(c.p)[:, 2].abs() > wide(gun(c.p)) * 0.8) * (gun(c.p)[:, 1].abs() < 0.25), shine, FIRE)), 260, grid=140)
    for y in (0.230, 0.300):
        m.part("Body", "Main", lambda p, y=y: cylinder(gun(p), (0, y, 0), (0, 1, 0), 0.054 - 0.10 * (y - 0.23), 0.016, 0.004), gilt, 50)
    bow = tubes([spline([(-0.300, 0.770, 0.070, 0.010), (-0.170, 0.905, 0.070, 0.013), (0.010, 0.975, 0.070, 0.013), (0.170, 0.965, 0.070, 0.008)])])
    m.part("Body", "Main", bow, gilt, 80)
    # Lodge with a burning arch
    k.rock(at(0.200, 0.150, -0.190), (0.150, 0.120, 0.180), 0.050, (0.12, 0.10), 90)
    for s in (1, -1):
        k.painted(at(0.200, 0.300, -0.190 + s * 0.092, rx=s * 32), (0.165, 0.022, 0.118), 0.014, tris=70)
        k.rock(at(0.345, 0.292, -0.190 + s * 0.092, rx=s * 32), (0.030, 0.034, 0.125), 0.014, tris=50)
    k.gate(at(0.345, 0.075, -0.190), 0.085, 0.215, 0.040, 0.042, 140)
    k.stairs(at(0.462, 0.030, -0.190), 0.110, 3, 0.017, 0.022)
    k.plaque(at(0.382, 0.360, -0.190), 0.042, 0.026, 0.045)
    k.crystals(0.330, 0.040, 0.190, 0.170, 6)
    k.crystals(0.220, 0.040, 0.340, 0.130, 4)
    k.rock(at(-0.280, 0.160, 0.340), (0.100, 0.130, 0.080), 0.034, (0.15, 0.15), 60)
    k.banner(0.300, -0.420, 0.640, 0.040, 0.300, 0)
    k.banner(-0.200, 0.375, 0.480, 0.060, 0.190, 0)
    k.rubble([(0.42, 0.32, 0.030), (0.05, 0.40, 0.034), (-0.40, -0.38, 0.034), (0.42, 0.06, 0.026)])


@sculpture
def dwarf_grand_anvil(m):
    """A standing ring of runes with a burning crystal floating inside it, at the head of a stair."""
    k = Hall(m, 3.0, 0.4667)
    k.ground(0.045, 0.14)
    k.rock(at(-0.100, 0.095, 0), (0.310, 0.055, 0.350), 0.040, (0.10, 0.10), 100)
    k.rock(at(-0.110, 0.165, 0), (0.230, 0.040, 0.260), 0.028, (0.10, 0.10), 80)
    k.painted(at(-0.110, 0.207, 0), (0.190, 0.010, 0.215), 0.008, tris=44)
    for s in (1, -1):  # carpets down the sides of the platform
        k.painted(at(-0.110, 0.148, s * 0.270, rx=s * 60), (0.100, 0.010, 0.075), 0.008, tris=44)
    ring = lambda p: p - T(-0.110, 0.545, 0)
    d = lambda q: length(q[:, 1:])
    a = lambda q: torch.atan2(q[:, 1], q[:, 2])

    def paint(c):
        q = ring(c.p)
        hewn(c)
        c.albedo = c.albedo * (1 - 0.65 * step(0.008, 0.004, ((a(q) / (2 * pi) * 12) % 1 - 0.5).abs() * 0.15))[:, None]
        over(c, step(0.030, 0.027, (d(q) - 0.303).abs()) * (q[:, 0].abs() > 0.040), lambda v: lit(v, marks(a(ring(v.p)) * 0.303 / 0.056 * 0.034, (d(ring(v.p)) - 0.303) / 0.056 * 0.034, 0.034)))
        over(c, step(0.268, 0.264, d(q)) + step(0.007, 0.004, (d(q) - 0.337).abs()), gilt)
    m.part("Body", "Main", lambda p: smax((d(ring(p)) - 0.303).abs() - 0.047, ring(p)[:, 0].abs() - 0.050, 0.010), paint, 760, lambda p: 0.003 * noise(p, 26, 3), 150)
    k.crystals(-0.110, 0.440, 0, 0.300, 7, tris=90, float_=True)
    for s in (1, -1):
        k.rock(at(-0.110, 0.250, s * 0.190, rx=-s * 16), (0.080, 0.070, 0.060), 0.022, (0.1, 0.1), 60)
        k.rock(at(0.170, 0.150, s * 0.180), (0.090, 0.110, 0.045), 0.024, (0.08, 0.05), 60)
        k.plaque(at(0.264, 0.150, s * 0.180), 0.050, 0.024, 0.042)
        k.rock(at(0.330, 0.085, s * 0.170), (0.080, 0.050, 0.040), 0.018, tris=44)
        k.banner(0.110, s * 0.350, 0.560, 0.080, 0.340)
        k.banner(-0.300, s * 0.385, 0.460, 0.050, 0.220)
        # Lamp pillars
        k.rock(at(0.330, 0.120, s * 0.330), (0.034, 0.090, 0.034), 0.012, (0.15, 0.15), 40)
        m.part("Body", "Main", lambda p, s=s: block(p - T(0.330, 0.235, s * 0.330), (0.020, 0.030, 0.020), 0.008), lambda c: shine(c, HOT), 30)
        k.rock(at(0.330, 0.275, s * 0.330), (0.034, 0.014, 0.034), 0.010, (0.6, 0.6), 36)
    k.stairs(at(0.460, 0.030, 0), 0.130, 8, 0.022, 0.036)
    k.rubble([(0.40, 0.24, 0.026), (0.22, -0.42, 0.030), (0.20, 0.42, 0.026), (-0.42, 0.20, 0.034), (-0.41, -0.22, 0.030)])


@sculpture
def dwarf_ironclad_bastion(m):
    """A forge like a horned mask of stone, molten metal pouring from between its eyes."""
    k = Hall(m, 2.90, 0.4667)
    k.ground(0.045, 0.14)
    k.rock(at(-0.120, 0.250, 0), (0.260, 0.215, 0.260), 0.070, (0.12, 0.10), 110)
    k.rock(at(0.150, 0.395, 0), (0.078, 0.110, 0.165), 0.050, tris=60)
    # Helmet of the mask, with a painted crown
    dome = lambda p: smax(ellipsoid(p, (0.020, 0.460, 0), (0.240, 0.180, 0.185)), 0.440 - p[:, 1], 0.012)
    m.part("Body", "Main", dome, hewn, 200, lambda p: 0.005 * noise(p, 26, 3))
    m.part("Body", "Team", lambda p: smax(dome(p) - 0.014, torch.minimum(p[:, 2].abs() - 0.045, (p[:, 2].abs() - 0.125).abs() - 0.026), 0.004), lambda c: weathered(c, TEAM * 0.85, 1.0, "9a9a9a"), 230)
    for s in (1, -1):
        brow = tubes([[(0.272, 0.445, s * 0.008, 0.040), (0.248, 0.488, s * 0.090, 0.042), (0.175, 0.535, s * 0.180, 0.030)]])
        m.part("Body", "Main", brow, lambda c: (hewn(c, SLATE * 1.1)), 110)
        m.part("Body", "Main", lambda p, s=s: block(turned(p, (0.232, 0.425, s * 0.098), rx=-s * 24), (0.018, 0.015, 0.050), 0.008), lambda c: (shine(c, HOT)), 40)
        m.part("Body", "Main", lambda p, s=s: ellipsoid(p, (0.180, 0.385, s * 0.120), (0.085, 0.090, 0.070)), hewn, 80)
        mous = tubes([spline([(0.250, 0.375, s * 0.055, 0.026), (0.262, 0.330, s * 0.105, 0.030), (0.235, 0.275, s * 0.165, 0.020)])])
        m.part("Body", "Main", mous, hewn, 70)
        # Tusks of stone curving in over the mask
        k.curve(at(0.060, 0, 0), [(s * 0.330, 0.400, 0.085), (s * 0.300, 0.560, 0.092), (s * 0.235, 0.690, 0.070), (s * 0.130, 0.745, 0.012)], 0.90, 170, size=0.060)
        # Shoulders of rock with lit plates
        k.rock(at(0.010, 0.235, s * 0.345, rx=s * 7), (0.200, 0.205, 0.088), 0.050, (0.15, 0.10), 100)
        k.painted(at(0.0, 0.440, s * 0.345, rx=s * 14), (0.150, 0.018, 0.075), 0.014, tris=50)
        k.plaque(at(0.196, 0.250, s * 0.330, rz=7), 0.105, 0.030, 0.052)
        k.rock(at(0.290, 0.090, s * 0.330), (0.090, 0.060, 0.090), 0.030, (0.15, 0.15), 60)
        # Shelf, and lamps on blocks
        k.rock(at(0.265, 0.250, s * 0.125), (0.085, 0.026, 0.092), 0.012, tris=60)
        k.banner(0.300, s * 0.262, 0.390, 0.036, 0.170)
        k.rock(at(0.390, 0.080, s * 0.200), (0.036, 0.050, 0.036), 0.012, tris=36)
        m.part("Body", "Main", lambda p, s=s: ellipsoid(p, (0.390, 0.155, s * 0.200), (0.018, 0.030, 0.018)), lambda c: shine(c, HOT), 30)
        k.gate(at(0.225, 0.045, s * 0.085), 0.050, 0.165, 0.030, 0.022, 90)
    # The fall, and the pool it runs into

    def pouring(c):
        streak = noise(c.p * T(1, 0.10, 1), 70, 3)
        shine(c, FIRE)
        c.glow = mix(FIRE.expand(len(c.p), 3) * 0.9, HOT.expand(len(c.p), 3) * 1.1, step(0.40, 0.62, streak))
    fall = tubes([[(0.262, 0.440, 0, 0.030), (0.330, 0.425, 0, 0.038), (0.362, 0.350, 0, 0.042), (0.368, 0.060, 0, 0.052)]], 0.01)
    m.part("Body", "Main", lambda p: smax(fall(p), (p[:, 0] - 0.340).abs() - 0.075, 0.006), pouring, 130, lambda p: 0.008 * noise(p * T(1, 0.10, 1), 70, 2))
    m.part("Body", "Main", lambda p: smax(length((p - T(0.360, 0, 0))[:, [0, 2]] * T(1.35, 1)) - 0.130, (p[:, 1] - 0.052).abs() - 0.012, 0.004), furnace, 60)
    pool = lambda p: smax((length((p - T(0.360, 0, 0))[:, [0, 2]] * T(1.35, 1)) - 0.145).abs() - 0.018, (p[:, 1] - 0.055).abs() - 0.026, 0.006)
    m.part("Body", "Main", pool, hewn, 120)
    k.rubble([(0.40, 0.34, 0.028), (0.41, -0.33, 0.030), (-0.40, 0.22, 0.036), (-0.40, -0.26, 0.034)])


@sculpture
def dwarf_titanforge(m):
    """A great runed arch with a war machine standing under it."""
    k = Hall(m, 4.0, 0.475)
    k.ground(0.050, 0.12)
    # The arch, wide enough for the machine to walk out
    k.curve(at(-0.060, 0, 0), [(0.372, 0.050, 0.082), (0.372, 0.260, 0.080), (0.366, 0.470, 0.086), (0.275, 0.680, 0.088), (0.110, 0.790, 0.066), (0, 0.808, 0.060), (-0.110, 0.790, 0.066), (-0.275, 0.680, 0.088), (-0.366, 0.470, 0.086), (-0.372, 0.260, 0.080), (-0.372, 0.050, 0.082)], 1.35, 620, size=0.085)
    for s in (1, -1):
        k.rock(at(-0.060, 0.500, s * 0.372), (0.135, 0.075, 0.096), 0.034, tris=70)
        k.painted(at(-0.060, 0.700, s * 0.330, rx=s * 48), (0.128, 0.020, 0.110), 0.014, tris=60)
        k.painted(at(-0.060, 0.330, s * 0.456), (0.090, 0.110, 0.012), 0.012, tris=50)
        k.rock(at(-0.060, 0.095, s * 0.372), (0.155, 0.055, 0.098), 0.026, (0.2, 0.1), 60)
        k.plaque(at(0.064, 0.265, s * 0.372), 0.120, 0.038, 0.066)
        k.plaque(at(0.080, 0.500, s * 0.372), 0.036, 0.040, 0.058)
        k.rock(at(0.230, 0.085, s * 0.400), (0.065, 0.045, 0.062), 0.020, (0.15, 0.15), 50)
        k.crystals(0.330, 0.045, s * 0.395, 0.115, 4)
        k.crystals(-0.340, 0.045, s * 0.360, 0.150, 4)
        k.rock(at(-0.330, 0.150, s * 0.200), (0.070, 0.110, 0.095), 0.034, (0.15, 0.15), 60)
        # Chains to the machine's shoulders
        m.part("Body", "Main", tubes([[(-0.060, 0.780, s * 0.120, 0.010), (-0.030, 0.560, s * 0.135, 0.010)]]), lambda c: weathered(c, GUN * 1.2, 0.8, "9aa0a6"), 50, lambda p: 0.005 * torch.sin(p[:, 1] * 260))
        k.banner(0.215, s * 0.300, 0.360, 0.052, 0.200)
    k.painted(at(-0.060, 0.878, 0), (0.105, 0.020, 0.110), 0.014, (0.2, 0.2), 50)
    k.rock(at(-0.060, 0.835, 0), (0.095, 0.040, 0.070), 0.022, tris=50)
    dwarf_behemoth(Placed(m, lambda p: (p - T(0.010, 0.050, 0)) / 0.41, 0.41, "Body", 0.50, 1.2))
    k.rubble([(0.42, 0.22, 0.026), (0.42, -0.24, 0.024), (-0.42, 0.02, 0.040)])


def foundation(k, size=1.0):
    """The stepped foot of the guard towers, with a gate in front."""
    h = k.half
    k.ground(0.050, 0.10)
    k.rock(at(0, 0.115, 0), (h * 0.80, 0.075, h * 0.80), 0.040, (0.10, 0.10), 110)
    k.rock(at(0, 0.215, 0), (h * 0.60, 0.050, h * 0.60), 0.030, (0.12, 0.12), 90)


@sculpture
def dwarf_stonebreaker_cannon(m):
    """One huge gun with fire in its rings, on a bastion of stepped stone."""
    k = Hall(m, 2.17, 0.409)
    foundation(k)
    for sx in (1, -1):
        for sz in (1, -1):
            k.rock(at(sx * 0.300, 0.115, sz * 0.300, ry=45), (0.072, 0.095, 0.085), 0.026, (0.2, 0.15), 60)
            corner = lambda p, sx=sx, sz=sz: turned(turned(p, (sx * 0.300, 0.125, sz * 0.300), ry=-sx * sz * 45 + (180 if sx < 0 else 0)), (0.078, 0, 0), rz=10)
            shield = lambda q: torch.maximum(torch.maximum(q[:, 1] - 0.075, q[:, 2].abs() - 0.056), (-q[:, 1] + 0.9 * q[:, 2].abs() - 0.090) * 0.75)
            m.part("Body", "Team", lambda p, f=corner: smax(shield(f(p)), f(p)[:, 0].abs() - 0.016, 0.004), lambda c, f=corner: (weathered(c, TEAM * 0.9, 1.0, "9a9a9a"), over(c, step(-0.012, -0.009, shield(f(c.p))) + marks(f(c.p)[:, 2] / 1.8 + 0.017, f(c.p)[:, 1] / 1.8, 0.034), weathered, TEAM * 0.38)), 60)
    k.gate(at(0.338, 0.050, 0), 0.075, 0.150, 0.034, 0.030, 140)
    k.plaque(at(0.262, 0.250, 0), 0.020, 0.070, 0.036, rows=1)
    for s in (1, -1):
        k.plaque(lambda p, s=s: turned(turned(p, (0, 0.125, 0), ry=-s * 90), (0.318, 0, 0), rz=6), 0.026, 0.110, 0.044, rows=1)
    great_gun(k, 0.310)


def great_gun(k, y):
    """The gun house and its one huge barrel, turning at height y."""
    m = k.m
    m.part("Body", "Main", lambda p: cylinder(p, (0, y - 0.025, 0), (0, 1, 0), 0.165, 0.028, 0.008), lambda c: weathered(c, GUN, 0.8, "9aa0a6"), 90)
    m.node("Turret", (0, y, 0))
    tilt = lambda p: turned(p, (-0.030, y + 0.165, 0), rz=9)
    k.rock(at(0.010, y + 0.050, 0), (0.120, 0.055, 0.110), 0.026, (0.1, 0.1), 60, node="Turret")
    k.plaque(at(0.128, y + 0.045, 0), 0.026, 0.060, 0.042, node="Turret", rows=1)
    k.rock(lambda p: tilt(p) - T(-0.110, 0, 0), (0.165, 0.112, 0.145), 0.050, tris=110, node="Turret")
    k.rock(lambda p: tilt(p) - T(0.115, 0, 0), (0.075, 0.092, 0.112), 0.040, tris=90, node="Turret")
    for s in (1, -1):
        k.painted(lambda p, s=s: tilt(p) - T(-0.110, 0.0, s * 0.146), (0.110, 0.070, 0.012), 0.024, tris=50, node="Turret")
        k.plaque(lambda p, s=s: turned(tilt(p) - T(0.115, 0, s * 0.112), (0, 0, 0), ry=-s * 90), 0.045, 0.028, 0.050, node="Turret", rows=1)
    k.painted(lambda p: tilt(p) - T(-0.110, 0.114, 0), (0.115, 0.012, 0.095), 0.010, tris=50, node="Turret")
    k.painted(lambda p: tilt(p) - T(-0.276, 0.0, 0), (0.012, 0.070, 0.095), 0.024, tris=44, node="Turret")
    gun = lambda p: tilt(p) - T(0.400, 0.005, 0)
    r = lambda q: length(q[:, 1:])
    wide = lambda q: 0.062 + 0.018 * step(0.140, 0.146, q[:, 0]) + 0.016 * step(-0.120, -0.126, q[:, 0])

    def paint(c):
        q = gun(c.p)
        weathered(c, hexa("5a5e66"), 0.8, "a8acb2")
        slots = (((torch.atan2(q[:, 1], q[:, 2]) / (2 * pi) * 6) % 1 - 0.5).abs() < 0.24) * step(0.100, 0.096, (q[:, 0] - 0.010).abs())
        over(c, slots, lambda v: lit(v, marks(gun(v.p)[:, 0], torch.sin(torch.atan2(gun(v.p)[:, 1], gun(v.p)[:, 2]) * 3) * 0.02, 0.040)))
        over(c, step(0.009, 0.006, (q[:, 0] - 0.150).abs()) + step(0.009, 0.006, (q[:, 0] - 0.212).abs()) + step(0.009, 0.006, (q[:, 0] + 0.130).abs()), gilt)
        over(c, step(0.050, 0.047, r(q)) * (q[:, 0] > 0.10), shine, FIRE)
    m.part("Turret", "Main", lambda p: smax(smax(r(gun(p)) - wide(gun(p)), gun(p)[:, 0].abs() - 0.222, 0.005), -smax(r(gun(p)) - 0.050, 0.120 - gun(p)[:, 0], 0.003), 0.003), paint, 420, grid=130)


@sculpture
def dwarf_stormhammer_battery(m):
    """Twin burning guns raised at the sky between two horns of stone."""
    k = Hall(m, 2.4, 0.370)
    foundation(k)
    for s in (1, -1):
        k.curve(at(-0.020, 0, 0), [(s * 0.290, 0.050, 0.070), (s * 0.296, 0.300, 0.062), (s * 0.268, 0.520, 0.046), (s * 0.190, 0.710, 0.006)], 1.15, 240, size=0.056)
        k.rock(at(-0.020, 0.105, s * 0.285), (0.115, 0.060, 0.078), 0.026, (0.15, 0.1), 60)
        k.plaque(at(0.064, 0.240, s * 0.290, rz=3), 0.100, 0.028, 0.050)
        k.painted(at(-0.020, 0.310, s * 0.358, rx=-s * 2), (0.064, 0.165, 0.012), 0.010, tris=50)
        k.painted(at(-0.302, 0.120, s * 0.150, rz=6), (0.012, 0.050, 0.095), 0.012, tris=50)
        k.rock(at(0.270, 0.090, s * 0.200), (0.060, 0.055, 0.060), 0.020, (0.15, 0.15), 50)
        k.painted(at(0.300, 0.128, s * 0.200, rz=-30), (0.044, 0.010, 0.046), 0.008, tris=40)
    k.gate(at(0.312, 0.050, 0), 0.052, 0.140, 0.032, 0.026, 110)
    twin_guns(k, 0.310)


def twin_guns(k, y):
    """Two burning guns raised at the sky, turning at height y."""
    m = k.m
    m.part("Body", "Main", lambda p: cylinder(p, (0, y - 0.025, 0), (0, 1, 0), 0.150, 0.028, 0.008), lambda c: (weathered(c, GUN, 0.8, "9aa0a6"), over(c, step(0.006, 0.004, (c.p[:, 1] - y + 0.020).abs()), shine, FIRE)), 90)
    m.node("Turret", (0, y, 0))
    k.rock(at(-0.020, y + 0.060, 0), (0.115, 0.065, 0.085), 0.028, (0.1, 0.1), 60, node="Turret")
    up = 48
    tilt = lambda p: turned(p, (-0.020, y + 0.165, 0), rz=up)
    k.rock(lambda p: tilt(p) - T(-0.020, 0, 0), (0.120, 0.070, 0.070), 0.030, tris=70, node="Turret")
    k.painted(lambda p: tilt(p) - T(-0.020, 0.074, 0), (0.085, 0.010, 0.045), 0.008, tris=44, node="Turret")
    for s in (1, -1):
        pod = lambda p, s=s: tilt(p) - T(-0.010, 0, s * 0.128)
        k.rock(pod, (0.120, 0.074, 0.058), 0.030, tris=80, node="Turret")
        k.painted(lambda p, f=pod: f(p) - T(-0.010, 0.077, 0), (0.090, 0.010, 0.044), 0.008, tris=44, node="Turret")
        k.painted(lambda p, f=pod, s=s: f(p) - T(-0.010, 0.0, s * 0.060), (0.080, 0.048, 0.010), 0.016, tris=44, node="Turret")
        gun = lambda p, f=pod: f(p) - T(0.260, 0, 0)
        r = lambda q: length(q[:, 1:])

        def paint(c, gun=gun):
            q = gun(c.p)
            weathered(c, hexa("5a5e66"), 0.8, "a8acb2")
            over(c, (q[:, 0] > -0.090) * (((torch.atan2(q[:, 1], q[:, 2]) / (2 * pi) * 4) % 1 - 0.5).abs() < 0.34), lambda v: lit(v, step(0.45, 0.6, noise(v.p, 30, 2))))
            over(c, torch.stack([step(0.009, 0.006, (q[:, 0] - x).abs()) for x in (-0.100, 0.030, 0.150)], 1).amax(1), gilt)
            over(c, step(0.024, 0.021, r(q)) * (q[:, 0] > 0.10), shine, HOT)
        m.part("Turret", "Main", lambda p, g=gun: smax(smax(r(g(p)) - 0.050 + 0.018 * step(-0.095, -0.090, g(p)[:, 0]) + 0.02 * (g(p)[:, 0] + 0.09).clamp(min=0), g(p)[:, 0].abs() - 0.175, 0.004), -smax(r(g(p)) - 0.022, 0.110 - g(p)[:, 0], 0.002), 0.002), paint, 190, grid=120)


def striding(k):
    """The same guns on the move: an iron engine room on two armoured legs."""
    k.rock(at(0, 0.385, 0), (0.215, 0.075, 0.185), 0.050, (0.10, 0.10), 100)
    k.plaque(at(0.212, 0.385, 0), 0.090, 0.036, 0.040, rows=1)
    for s in (1, -1):
        k.painted(at(0, 0.392, s * 0.186), (0.120, 0.046, 0.012), 0.014, tris=50)
    k.painted(at(-0.216, 0.392, 0), (0.012, 0.046, 0.110), 0.014, tris=50)
    k.heavy_legs(0.36, 0.200, 1.05)


@sculpture
def dwarf_stonebreaker_cannon_mobile(m):
    k = Hall(m, 2.05, 0.4)
    striding(k)
    great_gun(k, 0.485)


@sculpture
def dwarf_stormhammer_battery_mobile(m):
    k = Hall(m, 2.25, 0.4)
    striding(k)
    twin_guns(k, 0.485)
