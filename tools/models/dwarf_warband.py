"""The dwarves of the concept picture: every one of them the Ironguard's clansman, with his own weapon and gear."""
from math import cos, pi, sin

import torch

from .dwarf_ironguard import FIRE, GILT, LEATHER, ORANGE, PLATE, SKIN, BLUSH, TEAM, Clansman, gilt, marks
from .sculpt import (T, along, block, bump, cloth, cylinder, drape, ellipsoid, hair, hexa, leather, length, noise, over, sculpture, shine, skin,
                     smax, smin, spline, step, tubes, turned, weathered)

ICE, GUN, BROWN = hexa("4fb4ff"), hexa("3b414b"), hexa("6b5444")
HOT = hexa("ffb52e")
WOODLAND = hexa("2f5140")


def at(x, y, z, rx=0, ry=0, rz=0):
    return lambda p: turned(p, (x, y, z), rx, ry, rz)


def steel(colour=PLATE, worn=0.6):
    return lambda c: weathered(c, colour, worn, "9aa0a6")


def line(q, a, b):
    """Distance in the face of a plate, (y, z), to a stroke from a to b."""
    a, b = T(*a), T(*b)
    d = b - a
    v = q[:, 1:] - a
    return length(v - ((v @ d) / (d @ d)).clamp(0, 1)[:, None] * d)


def strokes(points, wide):
    return lambda q: torch.stack([line(q, a, b) for run in points for a, b in zip(run, run[1:])], 1).amin(1) - wide


class Veteran(Clansman):
    """Adds painted shoulders, belts, bare arms and guns."""

    def pads(self, size=1.0, colour=None, sides=(1, -1), node="Body"):
        """Great round shoulders in the team's colour, framed in bronze."""
        for s in sides:
            place = lambda p, s=s: turned(p, (-0.005, 0.915, s * (0.395 + 0.10 * (size - 1))), rx=-s * 14) / size
            dome = lambda p, f=place: smax(ellipsoid(f(p), (0, -0.045, 0), (0.185, 0.175, 0.150)), -0.060 - f(p)[:, 1], 0.012) * size

            def paint(c, f=place, s=s):
                q = f(c.p)
                weathered(c, TEAM * 0.92 if colour is None else colour, 0.8, "9aa0a6")
                c.albedo = c.albedo * (1 - 0.6 * bump(q[:, 0].abs() - 0.045, 0.004) * (q[:, 1] > -0.02))[:, None]
                over(c, marks(q[:, 0] + 0.017, q[:, 1] - 0.012, 0.040) * (q[:, 2] * s > 0.05), gilt if colour is not None else weathered, *(() if colour is not None else (TEAM * 0.45,)))
            self.m.part(node, "Main" if colour is not None else "Team", dome, paint, 210)
            hoop = lambda q: torch.minimum((q[:, 1] + 0.040).abs() - 0.021, torch.maximum((q[:, 0].abs() - 0.118).abs() - 0.017, -0.040 - q[:, 1]))
            self.m.part(node, "Main", lambda p, f=place: smax(dome(p, f) - 0.013, hoop(f(p)) * size, 0.004), gilt, 190)
            low = lambda p, s=s: turned(p, (0.0, 0.800, s * 0.430), rx=-s * 8)
            self.plate(node, low, (0.120, 0.048, 0.086), 0.040, (-0.25, -0.2), trim=0.014, sides=lambda q: (q[:, 1] < 0).float(), tris=70)

    def bald(self, colour):
        """A bare head, but for a crest of hair standing up from brow to nape, dyed in the team's colour."""
        self.face(colour, hexa("ffb84a"))
        self.m.part("Body", "Main", lambda p: ellipsoid(p, (0.018, 1.100, 0), (0.132, 0.126, 0.122)), lambda c: skin(c, SKIN, BLUSH, 170), 110)
        crest = tubes([[(0.130 * cos(a), 1.105 + 0.120 * sin(a), z, 0.036), (0.215 * cos(a) - 0.020, 1.110 + 0.235 * sin(a), 0.8 * z, 0.032), (0.300 * cos(a) - 0.070, 1.110 + 0.345 * sin(a), 0, 0.005)]
                       for k in range(8) for a in [(35 + 21 * k) * pi / 180] for z in (0.016, -0.016)], 0.012)
        self.m.part("Body", "Team", crest, lambda c: hair(c, TEAM, crest(c.p, True)[1]), 230, lambda p: 0.007 * noise(crest(p, True)[1], 120, 2))

    def hat(self, felt, colour):
        """A broad felt hat in the team's colour, with a dark band and a long pale feather."""
        self.face(colour, hexa("ffb84a"))
        bent = lambda p: p - T(0, 1, 0) * (0.55 * p[:, 2] ** 2 - 0.10 * p[:, 0])[:, None]
        brim = lambda p: ellipsoid(bent(p), (0.010, 1.150, 0), (0.300, 0.026, 0.285))
        crown = lambda p: smax(ellipsoid(p, (0.000, 1.150, 0), (0.158, 0.215, 0.150)), 1.120 - p[:, 1], 0.01)
        self.m.part("Body", "Team", lambda p: smin(brim(p), crown(p), 0.018), lambda c: (cloth(c, TEAM * 0.8, 0.6), over(c, step(0.024, 0.020, (c.p[:, 1] - 1.205).abs()) * step(0.175, 0.170, length(c.p[:, [0, 2]])), leather, felt)), 260, lambda p: 0.005 * noise(p, 14, 2))
        plume = tubes([spline([(-0.020, 1.200, 0.150, 0.012), (-0.120, 1.330, 0.215, 0.040), (-0.290, 1.390, 0.240, 0.044), (-0.430, 1.310, 0.225, 0.005)], 4)], 0.01)
        self.m.part("Body", "Main", plume, lambda c: (cloth(c, hexa("efe6d0"), 0.4), setattr(c, "albedo", c.albedo * (0.7 + 0.45 * noise(c.p * T(1, 0.4, 1), 60, 2))[:, None])), 120)

    def horns(self):
        """A bull's horns on the helmet."""
        for s in (1, -1):
            curve = tubes([spline([(0.010, 1.140, s * 0.130, 0.050), (0.000, 1.190, s * 0.270, 0.046), (0.030, 1.310, s * 0.370, 0.034), (0.090, 1.450, s * 0.360, 0.004)], 4)], 0.006)
            self.m.part("Body", "Main", curve, lambda c, s=s: (weathered(c, hexa("e4d6b4"), 0.5, "8a7350"), over(c, step(0.185, 0.178, c.p[:, 2].abs()), gilt)), 100, lambda p: 0.004 * torch.sin(p[:, 2].abs() * 170))

    def gear(self, sides=(1, -1)):
        """Pouches and a strap."""
        for s in sides:
            for k, (yaw, high) in enumerate(((100, 0.070), (128, 0.085))):
                place = lambda p, a=-s * yaw: turned(turned(p, (0, 0.440, 0), ry=a), (0.290, 0, 0))
                self.m.part("Body", "Main", lambda p, f=place, h=high: block(f(p), (0.038, h, 0.050), 0.020), lambda c, f=place: (leather(c, LEATHER * 1.1), over(c, step(0.016, 0.012, length(f(c.p)[:, 1:] - T(0.018, 0))), gilt)), 50,
                            lambda p, f=place: 0.006 * step(0.010, 0.014, f(p)[:, 1]))

    def bracer(self, node, elbow, hand):
        fore = along(elbow, hand)
        cuff = lambda p: smax(length(fore(p)[:, [0, 2]]) - 0.100 - 0.12 * fore(p)[:, 1], fore(p)[:, 1].abs() - 0.090, 0.012) * 0.95
        ends = lambda p: step(0.062, 0.066, fore(p)[:, 1].abs())
        self.m.part(node, "Main", cuff, lambda c: (weathered(c, self.steel, 0.6, "9aa0a6"), over(c, ends(c.p), gilt)), 140, lambda p: 0.006 * ends(p))

    def fist(self, node, hand, paint):
        grip = [[(hand[0] + 0.020, hand[1], hand[2] - 0.02, 0.050), (hand[0] + 0.020, hand[1], hand[2] + 0.02, 0.050)]] + [
            [(hand[0] + 0.045, hand[1] + 0.034, hand[2] + z, 0.022), (hand[0] + 0.078, hand[1] + 0.002, hand[2] + z, 0.021), (hand[0] + 0.048, hand[1] - 0.034, hand[2] + z, 0.020)] for z in (-0.045, -0.015, 0.015, 0.045)]
        self.m.part(node, "Main", tubes(grip, 0.008), paint, 160)

    def bare_arm(self, node, s, elbow, hand):
        """Swollen bare muscle with a lit tattoo round the upper arm, and a steel bracer."""
        shoulder = (0, 0.90, s * 0.370)
        self.m.node(node, shoulder)
        mid = tuple((shoulder[k] + elbow[k]) / 2 for k in range(3))
        flesh = tubes([[(*shoulder, 0.090), (mid[0] + 0.015, mid[1], mid[2] + s * 0.010, 0.112), (*elbow, 0.076)], [(*elbow, 0.082), (*hand, 0.056)]], 0.025)
        upper = along(shoulder, elbow)
        ink = lambda p: marks(torch.atan2(upper(p)[:, 2], upper(p)[:, 0]) * 0.11, upper(p)[:, 1] + 0.010, 0.050) * (upper(p)[:, 1].abs() < 0.08)
        paint = lambda c: (skin(c, SKIN, BLUSH, 150), over(c, ink(c.p), shine, ICE))
        self.m.part(node, "Main", flesh, paint, 200, lambda p: 0.004 * noise(p, 26, 3))
        self.bracer(node, elbow, hand)
        self.fist(node, hand, lambda c: skin(c, SKIN, BLUSH, 150))

    def both_arms(self, right, left, elbows=((-0.03, 0.70, 0.47), (0.10, 0.70, -0.45))):
        """Both arms on one joint, so that neither hand leaves the weapon."""
        self.m.node("ArmR", (0, 0.92, 0))
        self.arm("ArmR", 1, elbows[0], right, pivot=False)
        self.arm("ArmR", -1, elbows[1], left, pivot=False)

    def box(self, node, f, centre, half, cut=0.012, colour=GUN, trim=0.0, tris=60, **more):
        """A slab in a weapon's frame: x up, y towards the muzzle, z to the left."""
        return self.plate(node, lambda p: f(p) - T(*centre), half, cut, colour=colour, trim=trim, tris=tris, bevel=0.006, **more)

    def pipe(self, node, f, up, side, y0, y1, radius, bore=0.6, rings=(), colour=GUN, tris=90, light=None, flare=0.0, band=0.016):
        """A barrel in a weapon's frame, with bronze rings and a dark or lit mouth."""
        mid, half = (y0 + y1) / 2, (y1 - y0) / 2
        q = lambda p: f(p) - T(up, mid, side)
        r = lambda v: length(v[:, [0, 2]])
        wide = lambda v: radius * (1 + flare * step(half * 0.35, half * 0.75, v[:, 1]))
        hoop = lambda v: torch.stack([step(band, band * 0.8, (v[:, 1] + mid - y).abs()) for y in rings], 1).amax(1) if rings else v[:, 0] * 0

        def shape(p):
            v = q(p)
            tube = smax(r(v) - wide(v) - 0.12 * radius * hoop(v), v[:, 1].abs() - half, 0.004)
            return smax(tube, -smax(r(v) - wide(v) * bore, half * 0.55 - v[:, 1], 0.003), 0.003) if bore else tube

        def paint(c):
            v = q(c.p)
            weathered(c, colour, 0.7, "9aa0a6")
            over(c, hoop(v), gilt)
            if bore:
                inside = step(bore * 1.03, bore * 0.98, r(v) / wide(v)) * (v[:, 1] > half * 0.4)
                over(c, inside, weathered, hexa("0c0c0e"))
                if light is not None:
                    over(c, inside * step(half * 0.95, half * 0.80, v[:, 1]), shine, light)
        self.m.part(node, "Main", shape, paint, tris)


def quiet(m):
    m.thrift = 0.86
    m.scale = 0.92, 0.84, 0.92
    return Veteran(m)


def great(m):
    """Heavier plate and weapons, but no bigger a dwarf than the Mountainbreaker."""
    m.scale = 0.98, 0.88, 0.98
    return Veteran(m)


def braided(d):
    """A long beard of locks and ringed braids."""
    d.beard(ORANGE, 660)


@sculpture
def dwarf_rune_berserker(m):
    """Bareheaded under a tall crest of dyed hair, bare arms lit with runes, an axe with an edge of ice, and a beard to his belt."""
    d = quiet(m)
    m.thrift = 0.82
    d.torso()
    d.tabard()
    d.bald(ORANGE)
    braided(d)
    furs = tubes([[(0.16 * cos(a), 0.985, 0.20 * sin(a), 0.032), (0.24 * cos(a), 0.945, 0.29 * sin(a), 0.026), (0.27 * cos(a), 0.880 - 0.02 * (k % 3), 0.32 * sin(a), 0.004)] for k in range(20) for a in [2 * pi * k / 20] if cos(a) < 0.72], 0.010)
    m.part("Body", "Team", furs, lambda c: hair(c, TEAM * 0.6, furs(c.p, True)[1]), 330, lambda p: 0.007 * noise(furs(p, True)[1], 140, 2))
    d.bare_arm("ArmL", -1, (0.02, 0.68, -0.480), (0.190, 0.545, -0.470))
    d.bare_arm("ArmR", 1, (0.0, 0.68, 0.485), (0.180, 0.545, 0.480))
    # Axe: held up before him, the edge forwards and down so that it leads every blow
    hand, way = T(0.205, 0.545, 0.480), T(0.643, 0.766, 0.0)
    haft = along(tuple((hand + way * 0.46).tolist()), tuple((hand - way * 0.20).tolist()), (0.766, -0.643, 0))
    m.part("ArmR", "Main", lambda p: cylinder(haft(p), (0, 0, 0), (0, 1, 0), 0.024, 0.33, 0.008), lambda c: (leather(c, LEATHER * 1.2), over(c, step(0.27, 0.275, haft(c.p)[:, 1].abs()), gilt)), 70)
    top = lambda p: turned(haft(p) - T(0, 0.190, 0), (0, 0, 0), ry=14) / 1.38

    def outline(q):
        x, y = q[:, 0], q[:, 1]
        front = length(torch.stack([x + 0.075, y * 0.80], 1)) - 0.275
        return torch.maximum(torch.maximum(front, y.abs() - 0.052 - 1.05 * (x - 0.030).clamp(min=0) ** 1.15), -0.055 - x)

    def paint(c):
        q = top(c.p)
        weathered(c, hexa("6a7484"), 0.7, "c4ccd2")
        over(c, step(0.040, 0.036, q[:, 0].abs()), gilt)
        over(c, marks(q[:, 1] + 0.025, q[:, 0] - 0.085, 0.05), gilt)
        lit = step(-0.100, -0.085, outline(q)) * step(0.050, 0.070, q[:, 0])
        over(c, lit, shine, hexa("2a8cf0"))
        c.glow = c.glow + (hexa("8fd4ff") * 0.6 * (lit * step(-0.040, -0.004, outline(q)))[:, None])
    m.part("ArmR", "Main", lambda p: smax(top(p)[:, 2].abs() - 0.030 + 0.105 * top(p)[:, 0].abs(), outline(top(p)), 0.003) * 1.2, paint, 220, grid=130, density=1.2)
    # A broad short blade in the other hand
    hand, way = T(0.210, 0.545, -0.470), T(0.966, 0.259, 0.0)
    blade = along(tuple((hand + way * 0.44).tolist()), tuple((hand - way * 0.10).tolist()), (0.259, -0.966, 0))
    m.part("ArmL", "Main", lambda p: cylinder(blade(p), (0, -0.18, 0), (0, 1, 0), 0.022, 0.095, 0.008), lambda c: leather(c, LEATHER), 50)

    def edge(q):
        y = q[:, 1] + 0.075
        return torch.stack([-y, q[:, 0] - 0.062 + 0.9 * (y - 0.20).clamp(min=0) ** 1.4, -q[:, 0] - 0.030 + 0.35 * (y - 0.12).clamp(min=0), y - 0.345], 1).amax(1)
    m.part("ArmL", "Main", lambda p: smax(blade(p)[:, 2].abs() - 0.018 + 0.16 * (blade(p)[:, 0] + 0.01).clamp(min=0), edge(blade(p)), 0.003) * 0.9,
           lambda c: (weathered(c, hexa("8d7a63"), 0.7, "d9d2c4"), over(c, step(-0.018, -0.014, edge(blade(c.p))) * (blade(c.p)[:, 0] > 0), weathered, hexa("d6d2c8"))), 110, density=1.2)
    m.part("ArmL", "Main", lambda p: block(blade(p) - T(0.005, -0.078, 0), (0.060, 0.016, 0.026), 0.008), gilt, 40)
    d.boots()


def rune_face(a, b):
    """Nested signs on a hammer's face, 0 where they are drawn."""
    diamond = (a.abs() + b.abs() * 0.85 - 0.075).abs() - 0.0085
    bars = torch.minimum(torch.maximum(a.abs() - 0.0075, b.abs() - 0.040), torch.maximum((a.abs() - 0.024).abs() - 0.0065, (b - 0.004).abs() - 0.026))
    return torch.minimum(diamond, bars)


@sculpture
def dwarf_mountainbreaker(m):
    """A broad, black-bearded dwarf in oxblood plate and a horned helmet, with a hammer whose head is as big as his chest, a rune burning on every face."""
    d = quiet(m)
    m.thrift = 0.78
    d.steel = hexa("6b2b24")
    m.scale = 0.98, 0.88, 0.98
    d.torso()
    d.tabard()
    d.pads(1.10)
    black = hexa("2b2524")
    d.head(black)
    d.horns()
    d.beard(black, 660)
    d.arm("ArmR", 1, (0.0, 0.68, 0.475), (0.230, 0.620, 0.420))
    d.arm("ArmL", -1, (0.0, 0.68, -0.475), (0.230, 0.620, -0.420))
    grip = 0.250, 0.620, 0.420
    m.node("Hammer", grip)
    half = 0.480
    haft = lambda p: p - T(*grip) - T(0, 0.110, 0)  # y towards the head
    bands = lambda y: step(half - 0.09, half - 0.085, -y) + step(0.035, 0.031, (y - 0.040).abs())
    m.part("Hammer", "Main", lambda p: smin(cylinder(haft(p), (0, 0, 0), (0, 1, 0), 0.029, half, 0.008), cylinder(haft(p), (0, -half + 0.040, 0), (0, 1, 0), 0.045, 0.045, 0.012), 0.01),
           lambda c: (leather(c, LEATHER * 1.1), over(c, bands(haft(c.p)[:, 1]), gilt)), 130, lambda p: 0.005 * bands(haft(p)[:, 1]))
    head = lambda p: haft(p) - T(0.0, half - 0.150, 0)
    size = 0.200, 0.140, 0.145  # longest from face to face

    def frame(q):
        """How deep inside the nearest face's window a point is, below 0 in the window."""
        a, b, c = q[:, 0].abs() - size[0], q[:, 1].abs() - size[1], q[:, 2].abs() - size[2]
        most = torch.stack([a, b, c], 1).topk(2, 1).values[:, 1]
        return most + 0.042

    def sign(q):
        x, y, z = q.unbind(1)
        side = (z.abs() - size[2]) > (x.abs() - size[0])
        return torch.where(side, rune_face(x, y), rune_face(z, y))

    def paint(c):
        q = head(c.p)
        weathered(c, hexa("6d737c"), 0.8, "b9bfc4")
        ends = (q[:, 1].abs() - size[1]) > torch.maximum(q[:, 0].abs() - size[0], q[:, 2].abs() - size[2])
        window = step(0.003, -0.003, frame(q))
        over(c, window, lambda k: (shine(k, hexa("d8650c")), setattr(k, "glow", k.glow * 0.55)))
        over(c, window * step(0.004, 0.0, sign(q)) * (~ends), shine, HOT)
        over(c, step(0.007, 0.004, (frame(q) - 0.004).abs()), gilt)
    m.part("Hammer", "Main", lambda p: block(head(p), size, 0.040, bevel=0.010), paint, 260,
           lambda p: -0.012 * step(0.003, -0.003, frame(head(p))) + 0.007 * step(0.004, -0.001, sign(head(p))) * step(0.003, -0.003, frame(head(p))), 130, 1.4)
    d.boots(1.6, 0.108, 0.05)


@sculpture
def dwarf_thunderer(m):
    """A clan gunner in a leather coat and a broad feathered hat, with a long, heavy, two-barrelled gun."""
    d = quiet(m)
    m.thrift = 0.82
    d.steel = hexa("7a5231")
    brown = hexa("5e3216")
    d.torso()
    d.tabard()
    d.pads(0.80, node="ArmR")
    d.gear()
    d.hat(hexa("3a2a20"), brown)
    d.mane(brown)
    d.both_arms((0.215, 0.690, 0.330), (0.500, 0.690, 0.060))
    f = along((0.92, 0.690, 0.085), (-0.02, 0.800, 0.330), (0, 1, 0))
    d.box("ArmR", f, (0.0, -0.330, 0), (0.060, 0.130, 0.030), 0.020, trim=0.012)
    d.box("ArmR", f, (0.010, -0.080, 0), (0.066, 0.150, 0.046), 0.016, hexa("4a505b"), 0.010, 90)
    d.box("ArmR", f, (-0.095, -0.020, 0), (0.060, 0.040, 0.030), 0.010, tris=50)
    d.box("ArmR", f, (0.005, 0.170, 0), (0.050, 0.120, 0.044), 0.016, trim=0.010, tris=70)
    d.box("ArmR", f, (0.108, -0.060, 0), (0.024, 0.130, 0.024), 0.010, tris=50)
    d.pipe("ArmR", f, 0.024, 0, 0.26, 0.50, 0.036, 0.62, (0.30, 0.475), tris=130)
    d.pipe("ArmR", f, -0.036, 0, 0.26, 0.44, 0.026, 0.60, (0.420,), tris=90)
    d.boots(1.6, 0.108, 0.05)


@sculpture
def dwarf_longshot(m):
    """A hooded hunter: lit goggles, a woodland cloak to the ground and a rifle longer than he is tall."""
    d = quiet(m)
    m.thrift = 0.80
    d.torso()
    d.tabard()
    d.pads(0.88, node="ArmR")
    # Long green cloak, with the team's banner down the middle of it
    cloak = drape(1.00, 0.05, (0.26, 0.40), (-0.300, -0.460), 0.10, 9, 0.016, lambda u: 0.03 * u.abs() + 0.02 * torch.sin(u * 23), cols=10)
    m.hang("Loose_Cape_1", cloak.pivot)
    m.part("Loose_Cape_1", "Main", cloak.shape, lambda c: (cloth(c, WOODLAND, 1.0), over(c, step(0.16, 0.05, c.p[:, 1]) * 0.7, cloth, WOODLAND * 0.45)), 0, sway=cloak.sway, sheet=cloak.sheet)
    banner = drape(0.90, 0.16, (0.130, 0.165), (-0.334, -0.484), 0.022, 3.4, 0.010, lambda u: 0.05 * u.abs(), cols=4)
    m.part("Loose_Cape_1", "Team", banner.shape, lambda c: (cloth(c, TEAM, 0.9), over(c, step(0.022, 0.016, (length((c.p[:, 1:] - T(0.56, 0)) / T(1.25, 1)) - 0.075).abs()), cloth, TEAM * 0.45)), 0, sway=cloak.sway, sheet=banner.sheet)
    d.face(ORANGE)
    hood = lambda p: smin(ellipsoid(p, (-0.010, 1.110, 0), (0.172, 0.180, 0.162)), tubes([[(0.02, 1.20, 0, 0.085), (-0.14, 1.215, 0, 0.055), (-0.25, 1.150, 0, 0.012)], [(-0.02, 0.985, 0.15, 0.085), (-0.02, 0.985, -0.15, 0.085)]], 0.05)(p), 0.05)
    opening = lambda p: ellipsoid(p, (0.175, 1.050, 0), (0.170, 0.150, 0.110))
    m.part("Body", "Main", lambda p: smax(hood(p), -opening(p), 0.012), lambda c: (cloth(c, WOODLAND, 1.0), over(c, step(0.026, 0.021, opening(c.p)), leather, LEATHER)), 330, lambda p: 0.006 * noise(p, 26, 2))
    for s in (1, -1):
        m.part("Body", "Main", lambda p, s=s: cylinder(p, (0.152, 1.066, s * 0.047), (1, 0, 0), 0.041, 0.032, 0.006), lambda c: (weathered(c, GUN, 0.6, "9aa0a6"), over(c, step(0.030, 0.026, length(torch.stack([c.p[:, 1] - 1.066, c.p[:, 2].abs() - 0.047], 1))) * (c.p[:, 0] > 0.168), shine, hexa("45f0e6"))), 60, density=1.3)
    d.mane()
    d.both_arms((0.215, 0.715, 0.330), (0.500, 0.690, 0.075))
    f = along((1.16, 0.650, 0.030), (-0.04, 0.830, 0.330), (0, 1, 0))
    d.box("ArmR", f, (-0.010, -0.490, 0), (0.055, 0.130, 0.026), 0.020, LEATHER, 0.010)
    d.box("ArmR", f, (0.0, -0.240, 0), (0.052, 0.170, 0.036), 0.016, hexa("4a505b"), 0.009, 80)
    d.box("ArmR", f, (-0.085, -0.170, 0), (0.050, 0.036, 0.026), 0.010, tris=44)
    d.box("ArmR", f, (-0.005, 0.030, 0), (0.036, 0.120, 0.032), 0.012, tris=50)
    d.pipe("ArmR", f, 0.008, 0, 0.12, 0.63, 0.026, 0.55, (0.20, 0.40), tris=110)
    d.pipe("ArmR", f, 0.008, 0, 0.55, 0.64, 0.038, 0.55, (0.60,), tris=80, band=0.022)
    d.box("ArmR", f, (0.070, -0.180, 0), (0.024, 0.030, 0.014), 0.006, tris=30)
    d.pipe("ArmR", f, 0.118, 0, -0.34, -0.12, 0.034, 0, (-0.33,), tris=70)
    d.pipe("ArmR", f, 0.118, 0, -0.14, -0.03, 0.056, 0.80, (-0.045,), tris=110, light=hexa("45f0e6"), band=0.012)
    d.boots(2.0, 0.108, 0.05)


@sculpture
def dwarf_bombardier(m):
    """A yellow-plated grenadier: three fat bombs on the back, a bronze-mouthed mortar at the shoulder."""
    d = quiet(m)
    m.thrift = 0.76
    d.steel = hexa("c9981f")
    blond = hexa("efcf7a")
    d.torso()
    d.tabard()
    d.pads(1.0, sides=(-1,), node="ArmR")
    d.gear()
    d.head(blond)
    d.mane(blond)
    # A rack of fat bombs on the back, fuses up
    d.plate("Body", at(-0.300, 0.760, 0), (0.030, 0.170, 0.250), 0.020, colour=LEATHER, tris=60)
    for y, z in ((0.665, 0.135), (0.665, -0.135), (0.920, 0.0)):
        ball = lambda p, y=y, z=z: length(p - T(-0.415, y, z)) - 0.128
        m.part("Body", "Team", lambda p, f=ball, y=y, z=z: smin(f(p), cylinder(p, (-0.415, y + 0.130, z), (0, 1, 0), 0.034, 0.030, 0.006), 0.008),
               lambda c, y=y: (weathered(c, TEAM * 0.85, 0.7, "9aa0a6"), over(c, step(0.024, 0.020, (c.p[:, 1] - y).abs()), weathered, hexa("25262b"))), 130)
        m.part("Body", "Main", tubes([[(-0.415, y + 0.150, z, 0.010), (-0.440, y + 0.215, z + 0.020, 0.008)]]), lambda c, y=y: (leather(c, LEATHER), over(c, step(y + 0.190, y + 0.200, c.p[:, 1]), shine, HOT)), 24)
    d.both_arms((0.270, 0.670, 0.330), (0.380, 0.690, -0.030), ((-0.02, 0.68, 0.48), (0.12, 0.68, -0.42)))
    f = along((0.720, 0.985, 0.150), (0.060, 0.850, 0.265), (0, 1, 0))
    d.pipe("ArmR", f, 0, 0, -0.32, 0.24, 0.128, 0, (), hexa("4a505b"), 200)
    d.pipe("ArmR", f, 0, 0, 0.14, 0.36, 0.146, 0.74, (0.205, 0.335), tris=240, light=hexa("c4600c"), band=0.030)
    d.pipe("ArmR", f, 0, 0, -0.36, -0.27, 0.105, 0, (-0.31,), tris=90, band=0.030)
    for y in (-0.19, 0.10):
        d.pipe("ArmR", f, 0, 0, y - 0.022, y + 0.022, 0.139, 0, (), GUN, 90)
    # Yellow warning panels on its flanks
    for s in (1, -1):
        sign = lambda p, s=s: f(p) - T(0.0, -0.045, s * 0.118)

        def paint(c, g=sign):
            q = g(c.p)
            weathered(c, hexa("e8a21c"), 0.6, "7a4a1c")
            over(c, step(0.004, 0.0, torch.maximum((q[:, 0] * 0.8 + (q[:, 1] - 0.015).abs() * 1.2 - 0.030), -0.040 - q[:, 0])), weathered, hexa("1b1b1e"))
        m.part("ArmR", "Main", lambda p, g=sign: block(g(p), (0.068, 0.082, 0.026), 0.014, bevel=0.005), paint, 60)
    d.box("ArmR", f, (0.150, -0.050, 0), (0.026, 0.110, 0.030), 0.012, tris=50)
    d.box("ArmR", f, (-0.150, -0.090, 0), (0.050, 0.034, 0.028), 0.010, tris=40)
    d.boots()


@sculpture
def dwarf_bulwark(m):
    """The heaviest plate of all, polished bright, behind a shield as tall as its bearer."""
    m.thrift = 0.86
    d = great(m)
    d.steel = hexa("c3cbd3")
    black = hexa("2b2524")
    d.torso()
    d.tabard()
    d.pads(1.18)
    d.head(black)
    d.mane(black)
    d.arm("ArmL", -1, (0.03, 0.68, -0.46), (0.215, 0.60, -0.42))
    d.arm("ArmR", 1, (0.0, 0.68, 0.485), (0.215, 0.60, 0.470))
    ribbon = strokes([[(0.215, 0.0), (0.140, z * 0.062), (0.020, -z * 0.030), (-0.085, -z * 0.092), (-0.050, -z * 0.130)] for z in (1, -1)]
                     + [[(0.015, z * 0.175), (0.075, z * 0.135), (0.030, z * 0.085), (0.075, z * 0.050)] for z in (1, -1)]
                     + [[(-0.075, 0), (-0.140, 0.034), (-0.215, 0), (-0.140, -0.034), (-0.075, 0)]], 0.0155)
    d.kite("ArmL", ribbon)
    # A steel knuckle block on the right fist
    fist = lambda p: turned(p, (0.300, 0.600, 0.470))
    d.plate("ArmR", fist, (0.052, 0.072, 0.088), 0.020, colour=hexa("6d737c"), trim=0.013, tris=90, lamp=lambda q: step(0.022, 0.018, (q[:, 1].abs() + q[:, 2].abs() - 0.030).abs() * 2) * (q[:, 0] > 0.045))
    d.boots()


@sculpture
def dwarf_siegebreaker(m):
    """A sooty, grey-bearded dwarf with a smoking furnace on the back, leaning against the weight of a cannon as thick as himself."""
    m.thrift = 0.78
    d = great(m)
    d.steel = hexa("33302f")
    grey = hexa("a7a39c")
    d.torso()
    d.tabard()
    d.pads(1.0, node="ArmR")
    d.gear()
    d.head(grey)
    # A furnace on the back that feeds the cannon, with a chimney on either side
    oven = at(-0.345, 0.720, 0)
    furnace = d.plate("Body", oven, (0.110, 0.200, 0.210), 0.040, colour=hexa("5a3626"), tris=100,
            lamp=lambda q: step(0.075, 0.070, q[:, 2].abs()) * step(0.075, 0.070, (q[:, 1] + 0.02).abs()) * (q[:, 0] < -0.09) * step(-0.2, 0.2, torch.sin(q[:, 1] * 170)))
    d.inlay("Body", furnace, lambda p: 0.105 - (oven(p)[:, 1:].abs()).amax(1), 110)  # painted all round the grate
    for s in (1, -1):
        d.pipe("Body", along((-0.400, 1.400, s * 0.150), (-0.350, 0.860, s * 0.130), (1, 0, 0)), 0, 0, -0.27, 0.27, 0.056, 0.70, (0.0, 0.22), hexa("45403d"), 100, light=FIRE, flare=0.25)
    for s in (1, -1):
        m.part("Body", "Main", lambda p, s=s: cylinder(p, (0.142, 1.158, s * 0.050), (1, 0.35, 0), 0.040, 0.030, 0.006),
               lambda c: (gilt(c), over(c, step(0.030, 0.026, length(torch.stack([c.p[:, 1] - 1.166, c.p[:, 2].abs() - 0.050], 1))) * (c.p[:, 0] > 0.155), shine, hexa("d87a1c"))), 60, density=1.3)
    d.mane(grey)
    d.both_arms((0.230, 0.610, 0.360), (0.480, 0.640, -0.020))
    f = along((0.980, 0.925, 0.060), (-0.080, 0.660, 0.330), (0, 1, 0))
    d.box("ArmR", f, (0.0, -0.330, 0), (0.095, 0.210, 0.090), 0.030, hexa("4a505b"), 0.016, 120)
    d.box("ArmR", f, (0.130, -0.270, 0), (0.042, 0.090, 0.050), 0.016, trim=0.012, tris=60)
    d.pipe("ArmR", f, 0, 0, -0.16, 0.32, 0.112, 0, (-0.12, 0.10), hexa("59606b"), 170, band=0.026)
    for s in (1, -1):
        d.box("ArmR", f, (0.0, -0.040, s * 0.100), (0.040, 0.160, 0.028), 0.012, trim=0.010, tris=60)
    d.pipe("ArmR", f, 0, 0, 0.24, 0.55, 0.158, 0.76, (0.285, 0.510), hexa("59606b"), 270, band=0.034)
    d.boots()


@sculpture
def dwarf_runewarden(m):
    """An old rune lord, white-bearded and crowned, in a blue cloak, with a staff of ice and bronze."""
    m.thrift = 0.74
    d = great(m)
    d.torso()
    d.tabard()
    d.pads(1.04)
    d.cloak(0.05, 0.42, -0.50, -0.300)
    white = hexa("efe9de")
    d.head(white)
    crown = [[(0.012 + 0.165 * cos(a), 1.150, 0.155 * sin(a), 0.020), (0.012 + 0.185 * cos(a), 1.215, 0.175 * sin(a), 0.017), (0.012 + 0.180 * cos(a), 1.300 + 0.045 * (k % 2 == 0), 0.170 * sin(a), 0.003)] for k in range(10) for a in [2 * pi * k / 10]]
    m.part("Body", "Main", lambda p: smin(tubes(crown, 0.01)(p), smax((length((p[:, [0, 2]] - T(0.012, 0)) / T(1, 0.94)) - 0.163).abs() - 0.015, (p[:, 1] - 1.155).abs() - 0.024, 0.006), 0.01), gilt, 300)
    m.part("Body", "Main", lambda p: ellipsoid(p, (0.186, 1.190, 0), (0.018, 0.034, 0.024)), lambda c: shine(c, ICE), 40)
    d.mane(white)
    # Skirts of blue cloth with a lit rune on each
    for s in (1, -1):
        place = lambda p, s=s: turned(turned(p, (0, 0.300, 0), ry=-s * 47), (0.330, 0, 0), rz=10)
        lit = lambda q: marks(q[:, 2] + 0.040, q[:, 1] - 0.060, 0.080) + marks(q[:, 2] + 0.040, q[:, 1] - 0.005, 0.080) + marks(q[:, 2] + 0.040, q[:, 1] + 0.050, 0.080)
        shape = lambda p, f=place: smax(block(f(p), (0.014, 0.190, 0.088), 0.012, (0, -0.12)), (-f(p)[:, 1] + 0.8 * f(p)[:, 2].abs() - 0.190) * 0.8, 0.004)
        m.part("Body", "Team", shape, lambda c, f=place: (cloth(c, TEAM, 0.7), over(c, lit(f(c.p)).clamp(max=1), shine, ICE)), 90, density=1.2)
        m.part("Body", "Main", lambda p, f=place: smax(shape(p, f) - 0.005, -torch.maximum(f(p)[:, 2].abs() + 0.12 * -f(p)[:, 1] - 0.074, -f(p)[:, 1] + 0.8 * f(p)[:, 2].abs() - 0.165), 0.002), gilt, 110)
    d.arm("ArmL", -1, (0.03, 0.67, -0.47), (0.180, 0.545, -0.470))
    d.arm("ArmR", 1, (0.0, 0.68, 0.475), (0.255, 0.660, 0.420))
    x, z = 0.280, 0.420
    m.node("Hammer", (x, 0.660, z))
    staff = lambda p: p - T(x, 0, z)
    rings = lambda p: step(0.050, 0.046, (p[:, 1] - 0.560).abs()) + step(0.030, 0.026, (p[:, 1] - 1.000).abs()) + step(0.040, 0.036, (p[:, 1] - 0.260).abs())
    m.part("Hammer", "Main", lambda p: cylinder(p, (x, 0.68, z), (0, 1, 0), 0.026, 0.48, 0.008), lambda c: (weathered(c, GUN, 0.6, "9aa0a6"), over(c, rings(c.p), gilt)), 90, lambda p: 0.007 * rings(p))
    core = lambda p: staff(p) - T(0, 1.270, 0)
    d.plate("Hammer", core, (0.062, 0.140, 0.062), 0.016, (0.08, 0.08), colour=hexa("5a6270"), trim=0.013, tris=110)
    m.part("Hammer", "Main", lambda p: smin(ellipsoid(core(p), (0, 0, 0), (0.030, 0.085, 0.072)), ellipsoid(core(p), (0, 0, 0), (0.072, 0.085, 0.030)), 0.004), lambda c: shine(c, ICE), 90)
    m.part("Hammer", "Main", tubes([[(x, 1.390, z, 0.062), (x, 1.440, z, 0.045), (x, 1.500, z, 0.004)]]), gilt, 60)
    # Blades of blue crystal on either side, like the horns of a hammer
    for s in (1, -1):
        horn = tubes([spline([(x + s * 0.070, 1.270, z, 0.020), (x + s * 0.150, 1.290, z, 0.026), (x + s * 0.165, 1.390, z, 0.022), (x + s * 0.110, 1.480, z, 0.003)]),
                      spline([(x + s * 0.150, 1.285, z, 0.026), (x + s * 0.215, 1.270, z, 0.018), (x + s * 0.165, 1.150, z, 0.022), (x + s * 0.105, 1.070, z, 0.003)])], 0.008)
        m.part("Hammer", "Main", horn, lambda c: (shine(c, ICE), setattr(c, "glow", c.glow * (0.65 + 0.6 * step(0.3, 0.7, noise(c.p, 24, 2)))[:, None])), 150)
    d.boots()


# --- walking machines ---------------------------------------------------------------------------

YELLOW, ROCK, DARK = hexa("d8911a"), hexa("6f6a66"), hexa("33373e")


def rock(c, colour=ROCK):
    c.albedo = colour * (0.50 + 0.75 * noise(c.p, 30, 3))[:, None]
    c.rough = torch.full((len(c.p),), 0.92)


class Engine(Veteran):
    """Great machines of riveted slabs."""

    def slab(self, node, place, half, cut=0.03, taper=(0, 0), team=None, colour=PLATE, trim=0.014, tris=90, **more):
        """team lists faces to paint in the team's colour, like "+x" or "+y"."""
        shape = self.plate(node, place, half, cut, taper, colour, trim, tris=tris, **more)
        for face in team or ():
            axis = "xyz".index(face[1])
            others = [k for k in range(3) if k != axis]
            sign = 1 if face[0] == "+" else -1

            def region(p, axis=axis, others=others, sign=sign):
                q = place(p)
                return torch.stack([q[:, k].abs() - half[k] * 0.74 + 0.004 for k in others] + [half[axis] * 0.35 - sign * q[:, axis]], 1).amax(1)
            self.inlay(node, shape, region, 44, 0.007)
        return shape

    def joint(self, node, a, b, r0, r1, tris=60):
        """A dark limb of rings between two joints."""
        f = along(a, b)
        self.m.part(node, "Main", tubes([[(*a, r0), (*b, r1)]]), steel(DARK, 0.5), tris, lambda p: -0.007 * step(0.3, 0.7, torch.sin(f(p)[:, 1] * 170)))

    def hub(self, node, centre, radius, half, axis=(0, 0, 1), tris=80):
        side = T(*axis)
        rim = lambda p: length(p - T(*centre) - ((p - T(*centre)) @ side)[:, None] * side)
        self.m.part(node, "Main", lambda p: cylinder(p, centre, axis, radius, half, 0.012), lambda c: (weathered(c, DARK * 1.3, 0.6, "9aa0a6"), over(c, step(0.012, 0.008, (rim(c.p) - radius * 0.62).abs()), gilt)), tris)


@sculpture
def dwarf_behemoth(m):
    """A squat headless walker: a sunk hull on bent legs, a six-barrelled gun for one arm and a fist for the other."""
    m.scale = 2.50, 2.42, 2.50
    m.reach = 2.2
    d = Engine(m)
    # Hips and bent legs
    d.slab("Body", at(-0.01, 0.560, 0), (0.115, 0.070, 0.150), 0.035)
    d.slab("Body", at(0.115, 0.520, 0, rz=-6), (0.036, 0.090, 0.066), 0.022, (0, 0.2), colour=YELLOW * 0.85, trim=0.012, tris=60, lamp=lambda q: marks(q[:, 2] + 0.022, q[:, 1], 0.044) * (q[:, 0] > 0.02))
    for name, s in (("LegL", -1), ("LegR", 1)):
        hip, knee, ankle = (-0.01, 0.560, s * 0.170), (0.130, 0.360, s * 0.290), (-0.030, 0.140, s * 0.345)
        m.node(name, hip)
        d.hub(name, (hip[0], hip[1], s * 0.185), 0.080, 0.045)
        d.joint(name, hip, knee, 0.062, 0.055)
        d.joint(name, knee, ankle, 0.055, 0.045)
        d.slab(name, along((0.012, 0.585, s * 0.215), (0.135, 0.400, s * 0.300)), (0.085, 0.120, 0.085), 0.030, (-0.10, -0.08), colour=PLATE, team=("+x",), tris=100)
        d.slab(name, at(0.170, 0.365, s * 0.295, rz=-12), (0.052, 0.070, 0.074), 0.026, colour=YELLOW, tris=70)
        d.slab(name, along((0.115, 0.335, s * 0.300), (-0.010, 0.120, s * 0.345)), (0.072, 0.115, 0.078), 0.026, (-0.15, -0.12), tris=90)
        d.slab(name, at(0.0, 0.060, s * 0.355), (0.110, 0.050, 0.100), 0.026, (0.5, 0.35), tris=80)
        for k in (-1, 0, 1):
            d.slab(name, at(0.140, 0.036, s * 0.355 + k * 0.070, ry=-k * 14), (0.090, 0.036, 0.030), 0.016, (0.7, 0.2), colour=PLATE * 0.8, trim=0, tris=44)
        d.slab(name, at(-0.135, 0.034, s * 0.355), (0.060, 0.034, 0.045), 0.016, (0.6, 0.2), colour=PLATE * 0.8, trim=0, tris=40)
    # Sunk hull
    m.node("Turret", (-0.02, 0.655, 0))
    d.hub("Turret", (-0.02, 0.655, 0), 0.130, 0.040, (0, 1, 0), 90)
    d.slab("Turret", at(-0.040, 0.880, 0), (0.220, 0.190, 0.225), 0.085, (0.05, 0.05), team=("+z", "-z", "-x"), tris=170)
    d.slab("Turret", at(0.165, 0.900, 0, rz=-10), (0.090, 0.150, 0.135), 0.050, (0.12, 0.10), team=("+x",), tris=120)
    d.slab("Turret", at(-0.020, 1.085, 0), (0.120, 0.036, 0.100), 0.026, (0.6, 0.5), team=("+y",), tris=70)
    d.slab("Turret", at(0.080, 1.075, 0), (0.052, 0.030, 0.066), 0.016, (0.4, 0.2), colour=DARK, trim=0.008, tris=60, lamp=lambda q: step(0.012, 0.009, (q[:, 1] - 0.002).abs()) * step(0.050, 0.046, q[:, 2].abs()) * (q[:, 0] > 0.03))
    for s in (1, -1):
        # Shoulders with yellow pods on them
        d.joint("Turret", (-0.03, 0.930, s * 0.180), (-0.03, 0.940, s * 0.400), 0.085, 0.085)
        d.slab("Turret", at(-0.030, 0.985, s * 0.400, rx=-s * 6), (0.135, 0.085, 0.110), 0.040, team=("+y",), tris=110)
        d.slab("Turret", at(-0.010, 1.145, s * 0.370, rz=4), (0.150, 0.090, 0.095), 0.034, colour=YELLOW, team=("+y",), tris=110)
        d.slab("Turret", at(0.140, 1.150, s * 0.370, rz=4), (0.020, 0.070, 0.074), 0.016, colour=DARK, trim=0.008, tris=60,
               lamp=lambda q: step(0.024, 0.020, length(torch.stack([q[:, 1].abs() - 0.032, q[:, 2].abs() - 0.034], 1))) * (q[:, 0] > 0.012))
    # The gun arm hangs straight from the shoulder, so that raising it points the gun
    m.node("ArmR", (-0.030, 0.940, 0.460))
    m.node("ArmL", (-0.030, 0.940, -0.460))
    ahead = lambda d: (-0.030 + 0.820 * d, 0.940 - 0.572 * d, 0.520)
    f = along(ahead(0.820), ahead(0.300), (0, 1, 0))  # x up, y towards the muzzles
    d.joint("ArmR", (-0.030, 0.940, 0.450), ahead(0.240), 0.074, 0.066)
    d.slab("ArmR", lambda p: f(p) - T(0, -0.200, 0), (0.095, 0.140, 0.100), 0.034, colour=YELLOW, team=("+z", "+x"), tris=110)
    d.slab("ArmR", lambda p: f(p) - T(-0.020, -0.330, 0), (0.060, 0.044, 0.064), 0.020, colour=PLATE, tris=60)
    for k in range(6):
        a = 2 * pi * k / 6
        d.pipe("ArmR", f, 0.056 * cos(a), 0.056 * sin(a), -0.20, 0.26, 0.026, 0.58, (), hexa("565d68"), 60)
    for y, r in ((-0.180, 0.098), (0.020, 0.090), (0.215, 0.090)):
        d.pipe("ArmR", f, 0, 0, y - 0.020, y + 0.020, r, 0, (y,) if y < 0 else (), GUN, 70)
    # The fist
    d.joint("ArmL", (-0.04, 0.940, -0.460), (0.0, 0.730, -0.540), 0.070, 0.064)
    d.slab("ArmL", along((0.0, 0.790, -0.535), (0.120, 0.600, -0.540)), (0.095, 0.115, 0.095), 0.034, (0.08, 0.05), colour=YELLOW, team=("-z",), tris=110)
    d.slab("ArmL", at(0.165, 0.555, -0.540, rz=-25), (0.070, 0.060, 0.080), 0.026, colour=PLATE, tris=80)
    claws = [[(0.200, 0.555, -0.540 + z, 0.030), (0.275, 0.510, -0.540 + z, 0.027), (0.270, 0.430, -0.540 + z, 0.018)] for z in (-0.058, 0.0, 0.058)] + [[(0.150, 0.500, -0.500, 0.028), (0.180, 0.430, -0.490, 0.018)]]
    m.part("ArmL", "Main", tubes(claws, 0.005), steel(PLATE * 0.9), 160)


@sculpture
def dwarf_iron_golem(m):
    """A giant of iron and rock with a shield as tall as itself, both lit by the same blue runes."""
    m.scale = 2.42, 2.36, 2.42
    m.reach = 2.2
    d = Engine(m)
    d.slab("Body", at(0, 0.590, 0), (0.125, 0.070, 0.165), 0.035, tris=80)
    m.part("Body", "Main", lambda p: block(p - T(0, 0.700, 0), (0.115, 0.070, 0.145), 0.040), rock, 80, lambda p: 0.007 * noise(p, 20, 2))
    d.slab("Body", at(0, 0.930, 0), (0.185, 0.175, 0.250), 0.070, (-0.12, -0.16), team=("-x",), tris=170, trim=0.018)
    d.slab("Body", at(0.170, 1.030, 0, rz=-14), (0.050, 0.055, 0.190), 0.024, colour=YELLOW * 0.9, tris=80)
    # Lit rune shield on the chest
    front = at(0.215, 0.870, 0, rz=-6)
    crest = lambda q: torch.stack([q[:, 1] - 0.110, q[:, 2].abs() - 0.080, (-q[:, 1] + 0.9 * q[:, 2].abs() - 0.130) * 0.75], 1).amax(1)
    m.part("Body", "Main", lambda p: smax(front(p)[:, 0].abs() - 0.034, crest(front(p)), 0.006), lambda c: (weathered(c, PLATE * 0.8, 0.6, "9aa0a6"), over(c, step(-0.020, -0.017, crest(front(c.p))), gilt)), 90)
    m.part("Body", "Main", lambda p: smax((front(p)[:, 0] - 0.034).abs() - 0.008, rune_face(front(p)[:, 1] * 1.05, front(p)[:, 2] * 1.35), 0.002) * 0.8, lambda c: shine(c, ICE), 130, grid=150)
    # Small helmeted head
    d.slab("Body", at(0.060, 1.165, 0), (0.080, 0.075, 0.080), 0.034, (0.15, 0.15), colour=DARK * 1.2, tris=90, trim=0, lamp=lambda q: step(0.013, 0.010, (q[:, 1] - 0.004).abs()) * step(0.022, 0.018, (q[:, 2].abs() - 0.034).abs()) * (q[:, 0] > 0.04))
    d.slab("Body", at(0.050, 1.235, 0), (0.098, 0.030, 0.094), 0.026, (0.6, 0.6), team=("+y",), tris=70)
    for node, s in (("ArmL", -1), ("ArmR", 1)):
        m.node(node, (0, 1.040, s * 0.320))
        d.slab(node, at(-0.010, 1.090, s * 0.400, rx=-s * 8), (0.165, 0.110, 0.135), 0.050, (0.12, 0.10), team=("+y",), tris=120)
        d.slab(node, at(0.150, 1.060, s * 0.400), (0.030, 0.090, 0.080), 0.026, team=("+x",), tris=70)
        d.slab(node, at(-0.020, 1.215, s * 0.415), (0.090, 0.040, 0.085), 0.026, (0.4, 0.3), colour=YELLOW, tris=70)
        m.part(node, "Main", lambda p, s=s: block(turned(p, (0.0, 0.865, s * 0.440)), (0.080, 0.120, 0.080), 0.030), rock, 80, lambda p: 0.007 * noise(p, 20, 2))
        fore = along((0.0, 0.790, s * 0.455), (0.085, 0.560, s * 0.460))
        d.slab(node, fore, (0.108, 0.120, 0.108), 0.038, (0.05, 0.05), tris=110, team=("+z",) if s > 0 else ())
        d.slab(node, at(0.100, 0.500, s * 0.460, rz=-15), (0.075, 0.062, 0.078), 0.026, colour=PLATE * 0.8, trim=0, tris=70)
        fingers = tubes([[(0.150, 0.515, s * 0.460 + z, 0.028), (0.195, 0.470, s * 0.460 + z, 0.027), (0.150, 0.425, s * 0.460 + z, 0.024)] for z in (-0.056, 0.0, 0.056)], 0.004)
        m.part(node, "Main", fingers, steel(PLATE * 0.8), 110)
    # An iron club in the right hand
    club = along((0.330, 0.140, 0.460), (0.090, 0.600, 0.460))
    d.joint("ArmR", (0.080, 0.620, 0.460), (0.230, 0.330, 0.460), 0.030, 0.030, 50)
    d.slab("ArmR", lambda p: club(p) - T(0, 0.150, 0), (0.062, 0.130, 0.062), 0.022, (-0.12, -0.12), colour=YELLOW * 0.85, tris=90)
    # The tall shield on the left arm
    face = at(0.270, 0.690, -0.480, ry=8, rz=3)
    edge = lambda q: torch.stack([q[:, 2].abs() - 0.215, (q[:, 1] + 0.50 * q[:, 2].abs() - 0.560) * 0.89, (-q[:, 1] + 0.70 * q[:, 2].abs() - 0.600) * 0.82], 1).amax(1)
    lip = lambda q: step(-0.052, -0.048, edge(q)) * step(-0.030, -0.034, edge(q))
    m.part("ArmL", "Main", lambda p: smax(smax(face(p)[:, 0].abs() - 0.034, edge(face(p)), 0.012), -smax(edge(face(p)) + 0.052, 0.014 - face(p)[:, 0], 0.003), 0.003) * 0.9,
           lambda c: (weathered(c, PLATE * 1.2, 0.8, "9aa0a6"), over(c, lip(face(c.p)) * (face(c.p)[:, 0] > 0), gilt)), 260, lambda p: 0.006 * lip(face(p)))

    def planks(c):
        q = face(c.p)
        weathered(c, TEAM * (0.60 + 0.22 * noise(c.p * T(1, 0.08, 1), 90, 2))[:, None], 0.8, "9aa0a6")
        c.albedo = c.albedo * (1 - 0.6 * bump(q[:, 2].abs() % 0.085 - 0.0425, 0.003))[:, None]
    m.part("ArmL", "Team", lambda p: smax((face(p)[:, 0] - 0.014).abs() - 0.007, edge(face(p)) + 0.050, 0.002), planks, 70)

    def knot(q):
        diamond = lambda y, z, r: ((q[:, 2] - z).abs() + (q[:, 1] - y).abs() * 0.72 - r).abs() * 0.8 - 0.0115
        return torch.stack([diamond(0.115, 0, 0.066), diamond(-0.115, 0, 0.066), diamond(0, 0.083, 0.066), diamond(0, -0.083, 0.066)], 1).amin(1)
    m.part("ArmL", "Main", lambda p: smax((face(p)[:, 0] - 0.024).abs() - 0.012, knot(face(p) - T(0, 0.02, 0)), 0.003), lambda c: shine(c, ICE), 330, grid=170)
    # Thick block legs
    for name, s in (("LegL", -1), ("LegR", 1)):
        m.node(name, (0, 0.560, s * 0.165))
        z = s * 0.190
        m.part(name, "Main", lambda p, z=z: block(p - T(0, 0.440, z), (0.092, 0.130, 0.088), 0.030), rock, 80, lambda p: 0.007 * noise(p, 20, 2))
        d.slab(name, at(0.062, 0.455, z, rz=4), (0.050, 0.095, 0.082), 0.026, team=("+x",), tris=80)
        d.slab(name, at(0.085, 0.300, z), (0.055, 0.060, 0.078), 0.026, colour=YELLOW, tris=70)
        d.slab(name, at(0, 0.190, z), (0.115, 0.095, 0.108), 0.034, (-0.12, -0.10), tris=100)
        d.slab(name, at(0.040, 0.052, z), (0.170, 0.052, 0.118), 0.030, (0.6, 0.25), colour=PLATE * 0.85, tris=90)
