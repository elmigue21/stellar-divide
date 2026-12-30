"""The creatures of the concept picture: the Voidlurker, black shell and red-lit spikes, and the Thornbeast, a walking crag."""
from math import cos, pi, sin

import torch

from .sculpt import T, bump, cells, ellipsoid, eye, hexa, length, mix, noise, over, sculpture, shine, smax, smin, spline, step, tubes, turned

VOID, BLOOD = hexa("2b2a33"), hexa("ff2a12")
CRAG, MOSS, ICE = hexa("6c717c"), hexa("6f8f2c"), hexa("3fa8ff")


def shell(c):
    """Glossy black plates, grey along the edges, with red light in the deepest seams."""
    r = c.model.reach
    first, second, tone = cells(c.p * T(0.8, 1.2, 1), 11 / r)
    seam = second - first
    c.albedo = VOID * (0.55 + 0.60 * tone + 0.45 * noise(c.p, 24 / r, 3))[:, None]
    c.albedo = mix(c.albedo, hexa("9a97a6").expand(len(c.p), 3), step(0.30, 0.90, c.edge) * 0.30)
    c.albedo = mix(c.albedo, hexa("3a100e").expand(len(c.p), 3), step(0.05, 0.01, seam) * 0.8)
    c.rough = 0.20 + 0.25 * noise(c.p, 40 / r, 2)
    c.glow = BLOOD * (step(0.05, 0.01, seam) * step(0.52, 0.64, noise(c.p, 5 / r, 2)) * 0.45)[:, None]


def plated(p):
    first, second, _ = cells(p * T(0.8, 1.2, 1), 11)
    return 0.007 * step(0.0, 0.10, second - first) + 0.003 * noise(p, 40, 2)


def talon(c):
    c.albedo = mix(hexa("17161c").expand(len(c.p), 3), hexa("8f8b94").expand(len(c.p), 3), step(0.45, 0.8, noise(c.p * T(1, 0.3, 1), 26 / c.model.reach, 2)) * 0.7)
    c.rough = torch.full((len(c.p),), 0.25)


def fang(c):
    c.albedo = hexa("e8dcc4") * (0.65 + 0.45 * noise(c.p * T(1, 0.3, 1), 50 / c.model.reach, 2))[:, None]
    c.rough = torch.full((len(c.p),), 0.35)


def look(m, head, place, radius, gaze, iris, lid, s, white, **more):
    """An eye placed in the tilted frame of a head."""
    start = head(torch.zeros(1, 3))
    axes = head(torch.eye(3)) - start
    eye(m, ((T(*place) - start[0]) @ axes.T).tolist(), radius, (T(*gaze) @ axes.T).tolist(), iris, lid, s, white=white, **more)


@sculpture
def alien_small(m):
    """The Voidlurker: a lean hunter, head low, with a mane of long spikes lit red from beneath."""
    m.scale = 1.16, 1.20, 1.16
    trunk = tubes([spline([(-0.42, 0.60, 0, 0.060), (-0.28, 0.660, 0, 0.098), (-0.08, 0.680, 0, 0.088), (0.10, 0.720, 0, 0.128), (0.24, 0.765, 0, 0.092), (0.33, 0.755, 0, 0.070)])], 0.03)
    m.part("Body", "Main", trunk, shell, 460, plated, 130)
    # Ribs of shell over the shoulders and hips
    for x, y, a, tilt in ((0.115, 0.755, (0.120, 0.105, 0.150), 14), (-0.280, 0.680, (0.115, 0.085, 0.118), -8)):
        place = lambda p, x=x, y=y, t=tilt: turned(p, (x, y, 0), rz=t)
        m.part("Body", "Main", lambda p, f=place, a=a: smax(ellipsoid(f(p), (0, 0, 0), a), -0.020 - f(p)[:, 1], 0.010), shell, 200, plated, 120)
    # Head: a wedge of a skull and an open jaw, red inside
    head = lambda p: turned(p, (0.400, 0.735, 0), rz=-20)
    skull = tubes([[(-0.08, 0.030, 0, 0.082), (0.04, 0.020, 0, 0.068)], [(0.04, 0.018, 0, 0.066), (0.165, -0.008, 0, 0.034)]] + [[(-0.05, 0.045, s * 0.050, 0.036), (0.075, 0.034, s * 0.046, 0.022)] for s in (1, -1)], 0.015)
    jaw = tubes([[(-0.030, -0.060, 0, 0.044), (0.060, -0.112, 0, 0.034)], [(0.060, -0.112, 0, 0.034), (0.140, -0.138, 0, 0.020)]], 0.012)
    m.part("Body", "Main", lambda p: smax(skull(head(p)), -0.028 - head(p)[:, 1], 0.006), lambda c: (shell(c), over(c, step(-0.020, -0.024, head(c.p)[:, 1]) * step(0.044, 0.036, head(c.p)[:, 2].abs()), shine, BLOOD)), 330, lambda p: 0.004 * noise(p, 34, 3), 140, density=1.4)
    m.part("Body", "Main", lambda p: jaw(head(p)), lambda c: (shell(c), over(c, step(0.35, 0.7, c.n[:, 1]) * (head(c.p)[:, 0] > -0.02), shine, BLOOD)), 170, density=1.3)
    m.part("Body", "Main", lambda p: ellipsoid(head(p), (-0.005, -0.050, 0), (0.050, 0.042, 0.036)), lambda c: shine(c, hexa("ff5a1e")), 50)
    bite = tubes([[(x, -0.022, s * z, 0.0095), (x + 0.010, -0.022 - h, s * z * 0.95, 0.0015)] for x, z, h in ((0.060, 0.042, 0.040), (0.095, 0.034, 0.034), (0.130, 0.027, 0.050), (0.158, 0.014, 0.036)) for s in (1, -1)]
                 + [[(x, y, s * z, 0.0085), (x + 0.012, y + h, s * z, 0.0015)] for x, y, z, h in ((0.050, -0.095, 0.028, 0.034), (0.090, -0.112, 0.022, 0.032), (0.128, -0.124, 0.014, 0.044)) for s in (1, -1)])
    m.part("Body", "Main", lambda p: bite(head(p)), fang, 250, density=1.2)
    for s in (1, -1):  # slanted eyes, deep under the brow
        look(m, head, (0.064, 0.020, s * 0.060), 0.025, (1, 0.0, s * 0.75), hexa("ff3a14"), shell, s, "6a1a10", slit=True, scowl=0.6)
        brow = tubes([[(-0.03, 0.070, s * 0.060, 0.017), (0.085, 0.040, s * 0.054, 0.007)]])
        m.part("Body", "Main", lambda p, b=brow: b(head(p)), shell, 40)

    def spike(root, tip, wide, lift, tris=100):
        """A flat blade sweeping backwards, black above and burning along its lower side."""
        a, b = T(*root), T(*tip)
        mid = (a + b) / 2 + T(-0.02, lift, 0)
        path = spline([(*root, wide), (*(float(v) for v in mid), wide * 0.80), (*tip, 0.002)], 6)
        line = tubes([path])
        aim = (b - a) / length(b - a)
        over_ = T(-float(aim[1]), float(aim[0]), 0) * -1
        over_ = over_ / length(over_)
        side = torch.linalg.cross(aim, over_)
        flat = lambda p: p + ((p - a) @ side)[:, None] * side * 0.9  # squeeze it sideways
        up = lambda p: ((p - a) @ over_) - lift * 1.0 * (1 - (2 * ((p - a) @ aim) / length(b - a) - 1) ** 2).clamp(min=0)

        def paint(c):
            shell(c)
            red = step(0.10 * wide, -0.25 * wide, up(c.p) * (1 if lift > 0 else 1)) * step(0.03, 0.10, (c.p - a) @ aim)
            over(c, red, lambda k: (shine(k, hexa("ff3a14")), setattr(k, "glow", mix(hexa("8a0c04").expand(len(k.p), 3), hexa("ff4a1a").expand(len(k.p), 3), noise(k.p * T(0.4, 1, 1), 34, 3)))))
        m.part("Body", "Main", lambda p: line(flat(p)) * 0.6, paint, tris, lambda p: 0.003 * noise(p, 40, 2), 120)
    spike((0.310, 0.810, 0.0), (-0.480, 1.225, 0.0), 0.046, 0.075, 130)
    for s in (1, -1):
        spike((0.310, 0.795, s * 0.050), (-0.360, 1.185, s * 0.175), 0.042, 0.070, 110)
        spike((0.250, 0.790, s * 0.085), (-0.500, 1.010, s * 0.250), 0.044, 0.065, 110)
        spike((0.140, 0.800, s * 0.110), (-0.380, 0.900, s * 0.330), 0.036, 0.045, 80)
        spike((-0.240, 0.720, s * 0.075), (-0.530, 0.820, s * 0.150), 0.026, 0.030, 60)
    spike((-0.180, 0.740, 0), (-0.500, 0.930, 0), 0.030, 0.035, 70)
    # Long thin legs: the front pair reaches, the back pair is folded to spring
    for node, s in (("ArmL", -1), ("ArmR", 1)):
        m.node(node, (0.13, 0.70, s * 0.11))
        limb = tubes([[(0.13, 0.70, s * 0.110, 0.066), (0.085, 0.470, s * 0.205, 0.046)], [(0.085, 0.470, s * 0.205, 0.044), (0.265, 0.220, s * 0.215, 0.028)], [(0.265, 0.220, s * 0.215, 0.028), (0.300, 0.060, s * 0.215, 0.026)]], 0.012)
        m.part(node, "Main", limb, shell, 260, plated, 120)
        fin = tubes([spline([(0.120, 0.560, s * 0.200, 0.030), (0.040, 0.460, s * 0.240, 0.026), (-0.060, 0.420, s * 0.250, 0.002)])])
        m.part(node, "Main", fin, lambda c: (shell(c), over(c, step(-0.2, -0.6, c.n[:, 1]), shine, hexa("d82a10"))), 60)
        m.part(node, "Main", tubes([spline([(0.290, 0.060, s * (0.215 + d), 0.022), (0.365, 0.062, s * (0.215 + 1.7 * d), 0.018), (0.415, 0.002, s * (0.215 + 1.8 * d), 0.002)]) for d in (-0.032, 0.0, 0.032)]), talon, 130)
    for node, s in (("LegL", -1), ("LegR", 1)):
        m.node(node, (-0.28, 0.64, s * 0.09))
        limb = tubes([[(-0.28, 0.640, s * 0.090, 0.080), (-0.185, 0.430, s * 0.175, 0.050)], [(-0.185, 0.430, s * 0.175, 0.048), (-0.430, 0.265, s * 0.190, 0.030)], [(-0.430, 0.265, s * 0.190, 0.030), (-0.400, 0.055, s * 0.190, 0.024)]], 0.012)
        m.part(node, "Main", limb, shell, 270, plated, 120)
        m.part(node, "Main", tubes([spline([(-0.400, 0.055, s * (0.190 + d), 0.020), (-0.330, 0.050, s * (0.190 + 1.6 * d), 0.016), (-0.280, 0.002, s * (0.190 + 1.7 * d), 0.002)]) for d in (-0.030, 0.0, 0.030)]), talon, 120)


def crag(c):
    """Cracked grey stone in big slabs, moss wherever rain would lie."""
    r = c.model.reach
    first, second, tone = cells(c.p, 7 / r)
    c.albedo = CRAG * (0.42 + 0.45 * tone + 0.45 * noise(c.p, 15 / r, 4))[:, None]
    c.albedo = mix(c.albedo, hexa("a9b0ba").expand(len(c.p), 3), step(0.15, 0.6, c.edge) * 0.6)
    c.albedo = c.albedo * (1 - 0.75 * step(0.10, 0.02, second - first))[:, None]
    grown = step(0.45, 0.75, c.n[:, 1]) * step(0.30, 0.45, noise(c.p, 4.5 / r, 3))
    c.albedo = mix(c.albedo, MOSS * (0.45 + 0.85 * noise(c.p, 60 / r, 3))[:, None], grown * 0.92)
    c.rough = torch.full((len(c.p),), 0.94)


def slabs(p):
    first, second, tone = cells(p, 7 / 1.35)
    return 0.026 * step(0.0, 0.14, second - first) + 0.016 * tone + 0.008 * noise(p, 18, 3)


@sculpture
def alien_large(m):
    """The Thornbeast: a crag on four pillars, crystals down its back, tusks like ploughs."""
    m.scale = 1.46, 1.52, 1.48
    m.reach = 1.35
    body = tubes([spline([(-0.46, 0.50, 0, 0.170), (-0.24, 0.62, 0, 0.255), (0.04, 0.72, 0, 0.290), (0.24, 0.72, 0, 0.225)]), [(0.10, 0.74, 0.20, 0.180), (0.10, 0.74, -0.20, 0.180)]], 0.06)
    m.part("Body", "Main", body, crag, 760, slabs, 150)
    # Overlapping stone plates, green on top
    for x, y, w, h, tilt in ((0.130, 0.930, 0.290, 0.105, 12), (-0.070, 0.900, 0.330, 0.115, -8), (-0.270, 0.780, 0.300, 0.110, -26), (-0.440, 0.620, 0.225, 0.100, -44)):
        f = lambda p, x=x, y=y, t=tilt: turned(p, (x, y, 0), rz=t)
        rim = lambda q: 0.030 * torch.sin(q[:, 2] * 27) + 0.02 * torch.sin(q[:, 2] * 61 + 1)
        m.part("Body", "Main", lambda p, f=f, w=w, h=h: smax(smax(ellipsoid(f(p), (0.02, -0.060, 0), (0.190, h + 0.03, w)), -0.075 - f(p)[:, 1], 0.010), -0.150 + rim(f(p)) - f(p)[:, 0], 0.008), crag, 230, slabs, 130)
    # Crystals in three rows, tallest over the shoulders
    for i, (x, y, z, high, lean, out) in enumerate(((0.120, 0.930, 0.00, 0.330, 18, 0), (-0.060, 0.930, 0.030, 0.380, 24, 0), (-0.250, 0.830, -0.010, 0.330, 34, 0), (-0.420, 0.690, 0.010, 0.250, 48, 0),
                                                    (0.050, 0.910, 0.150, 0.250, 20, 24), (-0.140, 0.870, 0.175, 0.270, 28, 26), (-0.330, 0.740, 0.150, 0.210, 40, 26), (0.050, 0.910, -0.150, 0.250, 20, -24), (-0.140, 0.870, -0.175, 0.270, 28, -26), (-0.330, 0.740, -0.150, 0.210, 40, -26))):
        gem = lambda p, x=x, y=y, z=z, l=lean, o=out, i=i: turned(turned(p, (x, y - 0.05, z), rx=o, rz=l), (0, 0, 0), ry=37 * i)
        r = high * 0.17
        facets = lambda q: torch.stack([q[:, 0] * cos(b) + q[:, 2] * sin(b) for b in (pi / 6 + pi / 3 * n for n in range(6))], 1)

        def shard(p, gem=gem, r=r, high=high):
            q = gem(p)
            s = facets(q).amax(1)
            return torch.stack([s - r, (s + (q[:, 1] - high) * 0.50) * 0.89, -q[:, 1]], 1).amax(1)

        def paint(c, gem=gem, high=high):
            q = gem(c.p)
            two = facets(q).topk(2, 1).values
            shine(c, ICE)
            c.glow = mix(hexa("0f4fb0").expand(len(c.p), 3), hexa("5fc4ff").expand(len(c.p), 3), (q[:, 1] / high).clamp(0, 1)) * (0.40 + 0.40 * noise(c.p, 14, 2) + 0.35 * (c.n @ T(0.45, 0.75, 0.5)).clamp(0, 1))[:, None]
            c.glow = c.glow + hexa("d8f2ff") * (step(0.007, 0.001, two[:, 0] - two[:, 1]) * 0.35)[:, None]
        m.part("Body", "Crystal", shard, paint, 44)
    # Head, low between the shoulders
    head = lambda p: turned(p, (0.420, 0.700, 0), rz=-14)
    skull = tubes([[(-0.10, 0.020, 0, 0.160), (0.05, -0.010, 0, 0.130)], [(0.05, -0.010, 0, 0.125), (0.170, -0.070, 0, 0.080)]] + [[(-0.02, 0.100, s * 0.075, 0.055), (0.115, 0.045, s * 0.070, 0.040)] for s in (1, -1)] + [[(0.02, -0.130, 0, 0.070), (0.130, -0.150, 0, 0.055)]], 0.025)
    m.part("Body", "Main", lambda p: skull(head(p)), crag, 420, lambda p: 0.6 * slabs(p * 1.6) / 1.6, 140, density=1.3)
    for s in (1, -1):
        look(m, head, (0.112, 0.020, s * 0.096), 0.036, (1, 0.0, s * 0.70), hexa("38c4ff"), crag, s, "1c4a66")
        # Two pairs of tusks, the outer ones as long as the head
        big = spline([(0.090, -0.085, s * 0.105, 0.050), (0.180, -0.140, s * 0.215, 0.050), (0.265, -0.060, s * 0.260, 0.038), (0.270, 0.095, s * 0.225, 0.003)], 6)
        small = spline([(0.150, -0.120, s * 0.055, 0.032), (0.225, -0.135, s * 0.090, 0.028), (0.262, -0.050, s * 0.095, 0.003)], 5)
        tusks = tubes([big, small])
        m.part("Body", "Main", lambda p, f=tusks: f(head(p)), lambda c: (fang(c), setattr(c, "albedo", mix(c.albedo, hexa("6a5a48").expand(len(c.p), 3), step(0.150, 0.080, head(c.p)[:, 2].abs()) * 0.5))), 250, lambda p: 0.005 * noise(p * T(0.5, 1, 1), 34, 2), 130, density=1.1)
    for node, s in (("ArmL", -1), ("ArmR", 1)):
        m.node(node, (0.14, 0.72, s * 0.30))
        limb = tubes([[(0.14, 0.72, s * 0.300, 0.175), (0.180, 0.460, s * 0.375, 0.140)], [(0.180, 0.460, s * 0.375, 0.135), (0.210, 0.140, s * 0.365, 0.145)]], 0.04)
        m.part(node, "Main", lambda p, f=limb: smax(f(p), 0.004 - p[:, 1], 0.010), crag, 420, slabs, 130)
        m.part(node, "Main", tubes([[(0.300 - 0.04 * abs(d), 0.070, s * 0.365 + 0.095 * d, 0.052), (0.405 - 0.05 * abs(d), 0.020, s * 0.365 + 0.115 * d, 0.014)] for d in (-1, 0, 1)]), talon, 130, lambda p: 0.004 * noise(p, 30, 2))
    for node, s in (("LegL", -1), ("LegR", 1)):
        m.node(node, (-0.34, 0.54, s * 0.20))
        limb = tubes([[(-0.34, 0.540, s * 0.200, 0.145), (-0.300, 0.320, s * 0.275, 0.110)], [(-0.300, 0.320, s * 0.275, 0.108), (-0.345, 0.110, s * 0.275, 0.108)]], 0.035)
        m.part(node, "Main", lambda p, f=limb: smax(f(p), 0.004 - p[:, 1], 0.010), crag, 300, slabs, 120)
        m.part(node, "Main", tubes([[(-0.270 - 0.03 * abs(d), 0.055, s * 0.275 + 0.070 * d, 0.040), (-0.185 - 0.04 * abs(d), 0.016, s * 0.275 + 0.085 * d, 0.011)] for d in (-1, 0, 1)]), talon, 110)


def carapace(colour, rim, light, amount=0.45):
    """Shell of any colour: darker plates, a worn rim, and light in some of the seams."""
    def paint(c):
        r = c.model.reach
        first, second, tone = cells(c.p * T(0.8, 1.2, 1), 10 / r)
        c.albedo = colour * (0.50 + 0.60 * tone + 0.45 * noise(c.p, 24 / r, 3))[:, None]
        c.albedo = mix(c.albedo, rim.expand(len(c.p), 3), step(0.30, 0.90, c.edge) * 0.30)
        c.albedo = c.albedo * (1 - 0.45 * step(0.045, 0.01, second - first))[:, None]
        c.rough = 0.25 + 0.25 * noise(c.p, 40 / r, 2)
        c.glow = light * (step(0.06, 0.01, second - first) * step(0.50, 0.62, noise(c.p, 5 / r, 2)) * amount)[:, None]
    return paint


def blade(m, node, points, paint, lit, squash=(1, 1, 2.0), tris=100, outer=(0, 1, 0)):
    """A flat curved blade through points of (x, y, z, half width); lit is the light along the side away from outer."""
    origin = T(*points[0][:3])
    wide = max(p[3] for p in points)
    scale = T(*squash)
    line = tubes([spline([(*(float(v) for v in origin + (T(*p[:3]) - origin) * scale), p[3]) for p in points], 6)])
    away = T(*outer)

    def cover(c):
        paint(c)
        if lit is not None:
            over(c, step(-0.15, -0.55, c.n @ away), lambda k: (shine(k, lit), setattr(k, "glow", k.glow * (0.45 + 0.55 * noise(k.p, 30, 3))[:, None])))
    m.part(node, "Main", lambda p: line(origin + (p - origin) * scale) / max(squash) * 1.1, cover, tris, lambda p: 0.06 * wide * noise(p, 40, 2), 120)


VIOLET = hexa("a04bff")


@sculpture
def alien_wraith(m):
    """The Nexus Wraith: shards of violet crystal hung round one burning eye, drifting on nothing."""
    m.scale = 1.42, 1.42, 1.42
    m.reach = 1.3
    dark = carapace(hexa("281c44"), hexa("c3a0ff"), VIOLET, 0.8)
    # The core is a tapering splinter with the eye in it
    core = lambda p: smax(tubes([spline([(-0.06, 1.080, 0, 0.115), (0.02, 0.950, 0, 0.165), (0.0, 0.760, 0, 0.120), (0.05, 0.560, 0, 0.012)], 6)], 0.02)(p), p[:, 2].abs() - 0.130, 0.02)
    m.part("Body", "Main", core, dark, 420, lambda p: 0.018 * cells(p, 10)[2] + 0.004 * noise(p, 30, 2), 130)
    eye = T(0.200, 0.955, 0)
    m.part("Body", "Main", lambda p: smax((length(torch.stack([p[:, 1] - eye[1], p[:, 2]], 1)) - 0.105).abs() - 0.026, (p[:, 0] - eye[0]).abs() - 0.034, 0.010), dark, 190)
    m.part("Body", "Main", lambda p: ellipsoid(p, (0.200, 0.955, 0), (0.046, 0.086, 0.086)), lambda c: (shine(c, VIOLET), setattr(c, "glow", mix(VIOLET.expand(len(c.p), 3), hexa("ffe6ff").expand(len(c.p), 3), step(0.070, 0.018, length(c.p[:, 1:] - eye[1:]))))), 130, density=1.4)
    # A crown of blades above and behind
    blade(m, "Body", [(-0.04, 1.120, 0, 0.060), (-0.10, 1.270, 0, 0.046), (-0.22, 1.400, 0, 0.002)], dark, VIOLET, tris=80, outer=(1, 0, 0))
    for s in (1, -1):
        blade(m, "Body", [(-0.05, 1.100, s * 0.070, 0.050), (-0.12, 1.210, s * 0.150, 0.040), (-0.26, 1.300, s * 0.210, 0.002)], dark, VIOLET, tris=70, outer=(1, 0, 0))
        blade(m, "Body", [(-0.09, 0.930, s * 0.080, 0.044), (-0.22, 0.860, s * 0.150, 0.036), (-0.36, 0.660, s * 0.190, 0.002)], dark, VIOLET, tris=70)
        blade(m, "Body", [(-0.02, 0.740, s * 0.110, 0.034), (-0.05, 0.580, s * 0.200, 0.030), (0.03, 0.360, s * 0.210, 0.002)], dark, VIOLET, (2.0, 1, 1), 70, (0, 0, s))
    # Loose splinters below, the longest almost touching the ground
    for x, y0, y1, z, r in ((0.04, 0.500, 0.010, 0.090, 0.066), (0.05, 0.440, 0.040, -0.095, 0.062), (-0.12, 0.480, 0.220, 0.010, 0.036)):
        shard = tubes([[(x, y0, z, 0.003), (x, y0 * 0.72 + y1 * 0.28, z, r)], [(x, y0 * 0.72 + y1 * 0.28, z, r), (x + 0.03, y1, z, 0.002)]])
        m.part("Body", "Main", shard, lambda c: (dark(c), over(c, step(0.55, 0.75, noise(c.p, 12, 2)) * 0.8, shine, VIOLET * 0.8)), 60, lambda p: 0.010 * cells(p, 16)[2])
    # Arms: a shoulder of crystal and three sickles curving down
    for node, s in (("ArmL", -1), ("ArmR", 1)):
        m.node(node, (0, 1.02, s * 0.15))
        m.part(node, "Main", tubes([[(0, 1.020, s * 0.150, 0.072), (-0.02, 1.090, s * 0.310, 0.054)]]), dark, 110, lambda p: 0.014 * cells(p, 12)[2])
        blade(m, node, [(0.0, 1.090, s * 0.270, 0.062), (0.03, 1.150, s * 0.450, 0.060), (0.09, 1.060, s * 0.620, 0.044), (0.16, 0.800, s * 0.760, 0.002)], dark, VIOLET, (2.0, 1, 1), 150, (0, 1, s * 0.6))
        # Blades that belong to it but touch nothing
        for path in (((0.05, 0.930, 0.480, 0.012), (0.08, 0.840, 0.590, 0.046), (0.14, 0.520, 0.660, 0.002)), ((0.07, 0.800, 0.330, 0.010), (0.10, 0.720, 0.400, 0.036), (0.15, 0.440, 0.430, 0.002)), ((-0.08, 0.620, 0.260, 0.008), (-0.07, 0.540, 0.300, 0.028), (-0.02, 0.300, 0.310, 0.002))):
            blade(m, node, [(x, y, s * z, w) for x, y, z, w in path], dark, VIOLET, (2.0, 1, 1), 70, (0, 1, s * 0.6))


AMBER = hexa("ffb41e")


def resin(c):
    """Glowing honey in a net of dark strands."""
    first, second, tone = cells(c.p, 9 / c.model.reach)
    shine(c, AMBER)
    c.glow = mix(hexa("b85a00").expand(len(c.p), 3), hexa("ffd23c").expand(len(c.p), 3), 0.55 * tone + 0.45 * noise(c.p, 20, 2)) * 0.85
    over(c, step(0.10, 0.05, second - first), lambda k: (setattr(k, "albedo", hexa("3a2412").expand(len(k.p), 3)), setattr(k, "glow", torch.zeros(len(k.p), 3)), setattr(k, "rough", torch.full((len(k.p),), 0.5))))


@sculpture
def alien_hive(m):
    """The Hive Swarm's mother: a hunched insect on blades, sacs of amber swelling out of her back."""
    m.scale = 1.40, 1.52, 1.40
    m.reach = 1.3
    brown = carapace(hexa("38231c"), hexa("e08a4a"), AMBER, 0.20)
    body = tubes([spline([(-0.36, 0.600, 0, 0.170), (-0.14, 0.740, 0, 0.190), (0.10, 0.800, 0, 0.165), (0.26, 0.760, 0, 0.115)])], 0.04)
    m.part("Body", "Main", body, brown, 420, plated, 130)
    for x, y, a, tilt in ((0.080, 0.850, (0.170, 0.150, 0.235), 16), (-0.110, 0.850, (0.170, 0.140, 0.245), -6), (-0.290, 0.760, (0.160, 0.130, 0.200), -30)):
        f = lambda p, x=x, y=y, t=tilt: turned(p, (x, y, 0), rz=t)
        m.part("Body", "Main", lambda p, f=f, a=a: smax(ellipsoid(f(p), (0, 0, 0), a), -0.010 - f(p)[:, 1], 0.010), brown, 200, plated, 120)
    for x, y, z, r in ((-0.180, 0.640, 0.215, 0.135), (-0.180, 0.640, -0.215, 0.135), (-0.400, 0.520, 0.110, 0.125), (-0.400, 0.520, -0.110, 0.125), (0.020, 0.620, 0.190, 0.085), (0.020, 0.620, -0.190, 0.085), (-0.200, 0.900, 0.150, 0.090), (-0.200, 0.900, -0.150, 0.090)):
        m.part("Body", "Main", lambda p, a=(x, y, z), r=r: ellipsoid(p, a, (r, r * 0.95, r)), resin, 110, lambda p: -0.010 * step(0.10, 0.02, cells(p, 9 / 1.3)[1] - cells(p, 9 / 1.3)[0]))
    # Ridge of thorns
    for x, y, high, back in ((0.120, 0.960, 0.200, 0.16), (-0.020, 0.975, 0.260, 0.20), (-0.170, 0.940, 0.240, 0.22), (-0.310, 0.850, 0.190, 0.20)):
        blade(m, "Body", [(x, y, 0, 0.042), (x - back * 0.4, y + high * 0.6, 0, 0.032), (x - back, y + high, 0, 0.002)], brown, None, tris=60)
        for s in (1, -1):
            blade(m, "Body", [(x, y - 0.030, s * 0.115, 0.034), (x - back * 0.5, y + high * 0.42, s * 0.180, 0.026), (x - back, y + high * 0.62, s * 0.225, 0.002)], brown, None, tris=50)
    # Head
    head = lambda p: turned(p, (0.350, 0.745, 0), rz=-26)
    skull = tubes([[(-0.06, 0.02, 0, 0.098), (0.090, 0.0, 0, 0.058)], [(-0.04, 0.055, 0.055, 0.045), (0.100, 0.030, 0.045, 0.024)], [(-0.04, 0.055, -0.055, 0.045), (0.100, 0.030, -0.045, 0.024)]], 0.015)
    m.part("Body", "Main", lambda p: skull(head(p)), brown, 280, lambda p: 0.004 * noise(p, 30, 3), 130, density=1.3)
    fangs = tubes([spline([(0.080, -0.030, s * 0.050, 0.026), (0.160, -0.070, s * 0.075, 0.020), (0.195, -0.135, s * 0.025, 0.002)]) for s in (1, -1)])
    m.part("Body", "Main", lambda p: fangs(head(p)), talon, 100)
    for s in (1, -1):
        look(m, head, (0.070, 0.020, s * 0.062), 0.030, (1, 0.05, s * 0.70), hexa("ffc21e"), brown, s, "8a4a08", slit=True, scowl=0.6)
    # Two great scythes in front, two pairs of bladed legs behind
    for node, s in (("ArmL", -1), ("ArmR", 1)):
        m.node(node, (0.18, 0.78, s * 0.13))
        m.part(node, "Main", tubes([[(0.18, 0.780, s * 0.130, 0.060), (0.280, 0.960, s * 0.330, 0.044)]]), brown, 80, plated)
        blade(m, node, [(0.270, 0.950, s * 0.330, 0.058), (0.440, 0.900, s * 0.390, 0.060), (0.545, 0.600, s * 0.370, 0.046), (0.520, 0.120, s * 0.320, 0.003)], brown, None, tris=170)
    for node, s in (("LegL", -1), ("LegR", 1)):
        m.node(node, (-0.10, 0.68, s * 0.15))
        for x0, x1, x2, z1, z2 in ((0.040, 0.100, 0.150, 0.440, 0.560), (-0.200, -0.340, -0.430, 0.420, 0.520)):
            m.part(node, "Main", tubes([[(x0, 0.680, s * 0.150, 0.056), (x1, 0.860, s * z1, 0.040)]]), brown, 70, plated)
            blade(m, node, [(x1, 0.855, s * z1, 0.050), ((x1 + x2) / 2, 0.640, s * z2, 0.046), (x2, 0.330, s * z2, 0.034), (x2 * 1.05, 0.004, s * (z2 - 0.030), 0.003)], brown, None, tris=120)


TEAL = hexa("38f0d8")


@sculpture
def alien_ray(m):
    """The Aether Ray: a violet mantle as wide as a ship, trailing lit ribbons."""
    m.scale = 1.75, 1.60, 1.75
    m.reach = 1.4
    wing = lambda z: (z.abs() / 0.74).clamp(0, 1)
    # Height of the mantle's middle, its half length and half thickness at a distance from the spine
    mid = lambda p: 1.060 + 0.020 * wing(p[:, 2]) - 0.330 * wing(p[:, 2]) ** 2.2 - 0.20 * (p[:, 0] - 0.05) ** 2
    front, back = lambda z: 0.430 - 0.500 * wing(z) ** 1.6, lambda z: -0.360 + 0.080 * wing(z) - 0.06 * torch.cos(wing(z) * 11)

    def mantle(p):
        a, b = back(p[:, 2]), front(p[:, 2])
        t = ((p[:, 0] - a) / (b - a).clamp(min=0.05)).clamp(0, 1)
        thick = 0.155 * (1 - wing(p[:, 2])) ** 0.9 * (4 * t * (1 - t)).clamp(min=0) ** 0.6 + 0.010
        flat = torch.maximum((p[:, 1] - mid(p)).abs() - thick, torch.maximum(torch.maximum(p[:, 0] - b, a - p[:, 0]), p[:, 2].abs() - 0.735))
        return flat * 0.45

    def skin(c):
        t = wing(c.p[:, 2])
        c.albedo = mix(hexa("5b46a8").expand(len(c.p), 3), hexa("b69cf0").expand(len(c.p), 3), noise(c.p * T(1, 1, 0.4), 9, 3))
        c.albedo = mix(c.albedo, hexa("2a2358").expand(len(c.p), 3), step(0.2, -0.4, c.n[:, 1]) * 0.8)
        c.rough = 0.15 + 0.2 * noise(c.p, 30, 2)
        veins = bump(noise(c.p * T(1, 0.2, 0.7), 5.5, 2) - 0.5, 0.012)
        rim = step(0.050, 0.010, torch.minimum(front(c.p[:, 2]) - c.p[:, 0], c.p[:, 0] - back(c.p[:, 2])))
        c.glow = TEAL * (0.55 * veins + 0.40 * rim * noise(c.p, 14, 2))[:, None] + hexa("6a3cff") * (0.10 * t)[:, None]
    m.part("Body", "Main", mantle, skin, 1300, lambda p: 0.004 * noise(p, 14, 2), 190)
    # The lit belly the ribbons grow from
    belly = tubes([spline([(0.240, 0.960, 0, 0.070), (0.06, 0.900, 0, 0.130), (-0.16, 0.900, 0, 0.085)])])
    m.part("Body", "Main", belly, lambda c: (shine(c, TEAL), setattr(c, "glow", mix(hexa("0c5a78").expand(len(c.p), 3), TEAL.expand(len(c.p), 3), noise(c.p, 10, 3)))), 260, lambda p: 0.014 * noise(p * T(1, 0.3, 1), 16, 3))
    # A dark head under the front edge
    face = tubes([[(0.180, 0.985, 0, 0.115), (0.330, 0.935, 0, 0.070)]])
    skull = carapace(hexa("2a2358"), hexa("8f7be0"), TEAL, 0.6)
    m.part("Body", "Main", face, skull, 160, lambda p: 0.006 * noise(p, 16, 3))
    for s in (1, -1):
        eye(m, (0.300, 0.960, s * 0.066), 0.027, (1, 0.1, s * 1.1), hexa("5affe6"), skull, s, white="1c5a66")
    for i, (x, z, tx, tz, low, r) in enumerate(((0.14, 0.08, -0.16, 0.22, 0.010, 0.029), (0.14, -0.08, -0.24, -0.20, 0.060, 0.029), (-0.02, 0.10, -0.44, 0.32, 0.200, 0.026), (-0.02, -0.10, -0.50, -0.30, 0.140, 0.026), (-0.12, 0.02, -0.54, 0.04, 0.320, 0.027), (0.05, 0.0, -0.34, 0.02, 0.100, 0.026))):
        ribbon = tubes([spline([(x, 0.860, z, r), (x + 0.05, 0.620, z * 1.5 + 0.3 * (tz - z), r * 0.8), (0.5 * x + 0.5 * tx - 0.04, 0.380 + 0.3 * low, 0.35 * z + 0.65 * tz, r * 0.6), (tx, low, tz, 0.003)], 7)])
        m.part("Body", "Main", ribbon, lambda c: (skin(c), setattr(c, "glow", TEAL * (0.20 + 0.65 * step(0.45, 0.65, noise(c.p, 16, 2)))[:, None])), 120)
