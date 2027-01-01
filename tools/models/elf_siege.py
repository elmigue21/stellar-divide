"""The elves' siege beasts and the hollow they hatch in: great armoured roaches, flat and six-legged, each with a weapon of flesh and
fungus swelling out of its back. Modelled at half size (the hollow at a quarter), like the flyers of elf_expansion."""
from math import cos, pi, sin

import torch

from .elf_expansion import EMERALD, Verdant, around
from .elf_thornling import CLOTH, GREEN, IVORY, MOSS, brush, painted
from .elf_wildhalls import SUN, WOOD
from .elf_wildwood import DEEP, ORCHID, PALE, VIOLET
from .sculpt import T, bump, cells, ellipsoid, hexa, length, mix, noise, over, sculpture, shine, smax, smin, spline, step, tubes

TEAL, DUSK, TAN, SOOT, AMBER, CREAM, WHEAT = (hexa(c) for c in ("1f7f86", "123f4c", "a5622a", "3a1c0a", "f0981e", "fbf2d4", "e9bd58"))
AMBERS = hexa("c85a08"), hexa("ffe9a0"), hexa("ffd070")  # the deep, the heart and the edges of a seed


def facing(centre, out, up=(0, 1, 0)):
    """The frame of something at centre that looks along out: z outwards, y up."""
    z = T(*out) / length(T(*out))
    x = torch.linalg.cross(T(*up), z)
    x = x / length(x)
    axes = torch.stack([x, torch.linalg.cross(z, x), z], 1)
    return lambda p: (p - T(*centre)) @ axes


def about(root, lean):
    """Places along something that leans up by so many degrees from its root: how far along, how far from the axis, and the turn
    about it. Also gives which way is across for a leaf there, and the axis."""
    lean = lean * pi / 180
    hub, axis, high, side = T(*root), T(cos(lean), sin(lean), 0), T(-sin(lean), cos(lean), 0), T(0, 0, 1)
    return (lambda far, r, a: tuple((hub + axis * far + (high * cos(a) + side * sin(a)) * r).tolist()), lambda a: tuple((side * cos(a) - high * sin(a)).tolist()), axis)


def scales(p, centre, row, count):
    """How high up its scale each point is, and a tone for each: a thistle's bulb, its tips towards -x."""
    q = p - T(*centre)
    down = -q[:, 0] / row
    n = torch.floor(down)
    slide = torch.atan2(q[:, 2], q[:, 1]) * count / (2 * pi) + 0.5 * (n % 2)
    return down - n + 0.45 * ((slide % 1 - 0.5).abs() * 2) ** 2, torch.sin(n * 17.1 + torch.floor(slide) * 5.3)


class Crawling(Verdant):
    """What these beasts are made of."""

    def __init__(self, m, scale=None, half=0.46):
        super().__init__(m, scale, half)
        if not scale:
            m.scale, m.reach, m.bounds = (2.0, 2.0, 2.0), 1.6, ((-1.0, -0.12, -0.95), (1.05, 1.5, 0.95))

    def twist(self, node, paths, tris, colour=WOOD, k=0.010, mossy=0.0, low=hexa("2b1a0c"), high=hexa("e8c98c"), grid=130):
        """Roots wound together."""
        f = tubes(paths, k)
        ridge = lambda p: noise(f(p, True)[1], 54, 3)

        def paint(c):
            h = ridge(c.p)
            painted(c, colour, low, high)
            c.albedo = c.albedo * (0.42 + 1.05 * step(0.22, 0.72, h))[:, None]
            if mossy:
                over(c, step(0.45, 0.80, c.n[:, 1] + 0.7 * brush(c.p, 10)) * mossy, painted, GREEN * 0.7, MOSS, hexa("a5c04a"))
        self.m.part(node, "Main", f, paint, tris, lambda p: 0.010 * (ridge(p) - 0.5), grid)

    def scaly(self, node, shape, centre, row, count, tris):
        rise = lambda p: step(1.02, 0.86, scales(p, centre, row, count)[0]) * (0.25 + 0.75 * scales(p, centre, row, count)[0].clamp(0, 1))

        def paint(c):
            v, tone = scales(c.p, centre, row, count)
            painted(c, TEAL, DUSK, hexa("6fc9c0"), 0.45)
            c.albedo = c.albedo * (0.45 + 0.60 * step(0.0, 0.7, v) + 0.10 * tone)[:, None]
            over(c, step(0.66, 0.84, v) * step(1.02, 0.94, v), painted, VIOLET, DEEP, ORCHID)
            c.albedo = c.albedo * (1 - 0.6 * step(0.94, 1.06, v))[:, None]
        self.m.part(node, "Main", shape, paint, tris, lambda p: 0.014 * rise(p), 140)

    def plates(self, dome, rim, front, row, colours, tris=620, scaled=None):
        """The back: plates that overlap towards the tail, over a dome cut off at the height of its rim. colours are those of the
        plates: middle, dark, light and the edge. scaled adds small scales on them: (centre, row, count)."""
        colour, low, high, edge = colours
        at = lambda p: ((front - p[:, 0] - 0.55 * p[:, 2] ** 2) / row)
        lap = lambda p: (at(p) % 1) * step(1.0, 0.90, at(p) % 1)
        shape = lambda p: smax(dome(p) - 0.026 * lap(p), rim - 0.02 * lap(p) - p[:, 1], 0.012) * 0.85

        def paint(c):
            t = at(c.p) % 1
            painted(c, colour, low, high, 0.42)
            c.albedo = c.albedo * (0.68 + 0.42 * noise(c.p * T(0.35, 1, 1), 30, 3))[:, None]
            if scaled:
                v, tone = scales(c.p, *scaled)
                c.albedo = c.albedo * (0.62 + 0.45 * step(0.0, 0.7, v) + 0.10 * tone)[:, None]
                over(c, step(0.70, 0.86, v) * step(1.02, 0.94, v) * 0.8, painted, VIOLET, DEEP, ORCHID)
            c.albedo = c.albedo * (0.35 + 0.65 * step(0.0, 0.30, t))[:, None]  # the shadow of the plate before it
            over(c, step(0.74, 0.82, t) * step(0.97, 0.93, t), painted, edge)
        rise = (lambda p: 0.008 * step(1.02, 0.86, scales(p, *scaled)[0]) * scales(p, *scaled)[0].clamp(0, 1)) if scaled else (lambda p: 0.005 * noise(p * T(0.35, 1, 1), 30, 3))
        self.m.part("Body", "Main", shape, paint, tris, rise, 150)

    def belly(self, centre, radii, colour, low, tris=170):
        rings = lambda p: torch.sin(p[:, 0] * 46)
        self.m.part("Body", "Main", lambda p: ellipsoid(p, centre, radii), lambda c: (painted(c, colour, low), setattr(c, "albedo", c.albedo * (0.75 + 0.25 * rings(c.p))[:, None])), tris, lambda p: 0.008 * rings(p))

    def wings(self, dome, rim, middle, half, turn=8, tris=170, lift=0.045):
        """Two wing cases in the team's colour lying over the plates. middle is (x, z) of the right one, half its length and breadth."""
        for s in (1, -1):
            a = turn * pi / 180

            def local(p, s=s):
                x, z = p[:, 0] - middle[0], p[:, 2] * s - middle[1]
                return (x * cos(a) + z * sin(a)) / half[0], (z * cos(a) - x * sin(a)) / half[1]

            def egg(p, local=local):  # broad in front and drawn out behind
                x, z = local(p)
                return (x ** 2 + (z / (1.0 + 0.28 * x).clamp(min=0.4)) ** 2).sqrt()

            def shape(p, egg=egg):
                d = dome(p)
                shell = smax(smax(d - lift, 0.008 - d, 0.006), rim - 0.030 - p[:, 1], 0.006)
                return smax(shell, (egg(p) - 1) * half[1] * 0.8, 0.014) * 0.85

            def lines(p, local=local):
                x, z = local(p)
                return bump(torch.sin(z * 8.5 / (1.05 - x.abs().clamp(max=1) * 0.5)), 0.20)

            def paint(c, lines=lines, egg=egg):
                painted(c, CLOTH, CLOTH * 0.55, CLOTH, 0.35)
                c.albedo = c.albedo * (0.80 + 0.26 * noise(c.p, 22, 2) - 0.24 * lines(c.p) - 0.30 * step(0.86, 0.92, egg(c.p)))[:, None]
            self.m.part("Body", "Team", shape, paint, tris, lambda p, lines=lines: -0.004 * lines(p), 150)

    def shield(self, centre, radii, pitch, colours, tris=240, spot=None):
        """The round plate the head hides under."""
        colour, low, high, edge = colours
        place = lambda p: (lambda q: torch.stack([q[:, 0], q[:, 1] - pitch * q[:, 0] + 0.35 * q[:, 2] ** 2, q[:, 2]], 1))(p - T(*centre))
        out = lambda p: length(place(p)[:, [0, 2]] / T(radii[0], radii[2]))

        def paint(c):
            q = place(c.p)
            painted(c, colour, low, high, 0.38)
            c.albedo = c.albedo * (0.70 + 0.45 * noise(c.p, 24, 3))[:, None]
            mark = bump(out(c.p) - 0.52 - 0.14 * torch.cos(4 * torch.atan2(q[:, 2], q[:, 0])), 0.05)
            over(c, mark * 0.85, painted, spot if spot is not None else edge)
            over(c, step(0.84, 0.89, out(c.p)), painted, edge)
        self.m.part("Body", "Main", lambda p: smax(ellipsoid(place(p), (0, 0, 0), radii), -0.016 - place(p)[:, 1], 0.014) * 0.85, paint, tris, lambda p: 0.010 * step(0.82, 0.90, out(p)), 130)

    def face(self, at, size, colour, low, eyes, feeler, sweep):
        """A small head looking out from under the shield, with jaws of thorn and two long feelers swept over the back."""
        x, y, z = at
        self.m.part("Body", "Main", lambda p: ellipsoid(p, at, (0.090 * size, 0.062 * size, 0.100 * size)), lambda c: painted(c, colour, low, None, 0.4), 110)
        for n, s in ((1, -1), (2, 1)):
            self.m.part("Body", "Main", lambda p, s=s: ellipsoid(p, (x + 0.045 * size, y + 0.022 * size, s * 0.066 * size), (0.042 * size, 0.032 * size, 0.034 * size)), lambda c: shine(c, eyes), 44)
            self.horn([(x + 0.060 * size, y - 0.030 * size, s * 0.050 * size, 0.020 * size), (x + 0.140 * size, y - 0.055 * size, s * 0.065 * size, 0.014 * size), (x + 0.180 * size, y - 0.060 * size, s * 0.012 * size, 0.002)], IVORY, WOOD, None, 34)
            root = (x + 0.055 * size, y + 0.045 * size, s * 0.040 * size)
            way = spline([(*root, 0.0130)] + [(a, b, s * c, r) for (a, b, c), r in zip(sweep, (0.0110, 0.0095, 0.0080, 0.0055))], 6)
            line = T(*way)[:, :3]
            far = torch.cat([T(0.0), (line[1:] - line[:-1]).norm(dim=1).cumsum(0)])

            def sway(p, line=line, far=far):
                a, b = line[:-1], line[1:] - line[:-1]
                t = (((p[:, None] - a) * b).sum(2) / (b * b).sum(1)).clamp(0, 1)
                k = (p[:, None] - a - t[..., None] * b).norm(dim=2).argmin(1)
                run = far[k] + t[torch.arange(len(p)), k] * (far[k + 1] - far[k])
                return torch.full((len(p),), 0.5), ((run / far[-1] - 0.05) / 0.93).clamp(0, 1)
            name = f"Loose_Feeler_{n}"
            self.m.hang(name, root)
            self.m.part(name, "Main", tubes([way], 0.001), lambda c, sway=sway: (painted(c, feeler, low, None, 0.4), setattr(c, "albedo", c.albedo * (0.70 + 0.45 * step(-0.2, 0.2, torch.sin(sway(c.p)[1] * 90)))[:, None])), 110, None, 200, sway=sway)

    def legs(self, spots, thick, colours, tris=(104, 124)):
        """Six jointed legs, each given for the right side as (hip, knee, foot): a stout thigh, a thin shin set with thorns. Each
        turns at its hip, and the shin at the knee."""
        colour, low, high, band = colours
        for side, s in (("L", -1), ("R", 1)):
            for n, (hip, knee, foot) in enumerate(spots, 1):
                hip, knee, foot = (T(v[0], v[1], s * v[2]) for v in (hip, knee, foot))
                thigh, shin = knee - hip, foot - knee
                out = T(0, 0.25, s) - thigh * (T(0, 0.25, s) @ thigh) / (thigh @ thigh)
                back = torch.linalg.cross(shin, torch.linalg.cross(T(0, 0.3, s), shin))
                back = back / length(back)
                name = f"{side}{n}"
                self.m.node(f"Leg_{name}", tuple(hip.tolist()))
                self.m.node(f"Shin_{name}", tuple(knee.tolist()), f"Leg_{name}")
                self.m.node(f"Foot_{name}", (foot[0].item(), 0.0, foot[2].item()), f"Shin_{name}")
                on = lambda a, way, t, r, off=None: (*(a + way * t + (off if off is not None else 0)).tolist(), r)
                up = T(0, 1, 0) * thick * 0.25
                f = tubes([[on(hip, thigh, 0, thick * 0.80), on(hip, thigh, 0.28, thick * 1.10, up), on(hip, thigh, 0.62, thick * 0.92, up), on(hip, thigh, 1.0, thick * 0.66)]], 0.01)
                spur = tubes([[on(hip, thigh, 0.86, thick * 0.40), on(knee, out / length(out), thick * 1.3, 0.002)]], 0.001)

                def thigh_paint(c, hip=hip, thigh=thigh, spur=spur, f=f):
                    t = (c.p - hip) @ thigh / (thigh @ thigh)
                    painted(c, colour, low, high, 0.4)
                    c.albedo = c.albedo * (0.65 + 0.50 * noise(c.p, 34, 2))[:, None]
                    over(c, step(0.80, 0.86, t) * step(0.98, 0.94, t), painted, band)
                    over(c, step(0.004, 0.0, spur(c.p) - f(c.p)), painted, IVORY)
                self.m.part(f"Leg_{name}", "Main", lambda p, f=f, spur=spur: smin(f(p), spur(p), 0.006), thigh_paint, tris[0], None, 110)
                bow = back * 0.10 * length(shin)
                f = tubes([[on(knee, shin, 0, thick * 0.66), on(knee, shin, 0.30, thick * 0.56, bow * 0.6), on(knee, shin, 0.66, thick * 0.36, bow * 0.6), on(knee, shin, 0.90, thick * 0.24, bow * 0.2), (foot[0].item(), 0.009, foot[2].item(), 0.009)]], 0.008)
                sting = tubes([[on(knee, shin, t, thick * 0.26, bow * 0.6), (*(knee + shin * (t + 0.16) + bow * 0.6 + w * thick * 1.75).tolist(), 0.002)]
                               for t, w in ((0.20, back), (0.36, back * 0.6 + T(0.8, 0, 0)), (0.52, back), (0.52, back * 0.3 - T(0.9, 0, 0)), (0.70, back * 0.8))], 0.001)

                def shin_paint(c, knee=knee, shin=shin, sting=sting, f=f):
                    t = (c.p - knee) @ shin / (shin @ shin)
                    painted(c, mix(colour.expand(len(c.p), 3), low.expand(len(c.p), 3), step(0.3, 1.0, t)), low, high, 0.4)
                    over(c, step(0.02, 0.06, t) * step(0.16, 0.12, t), painted, band)
                    over(c, step(0.003, -0.002, sting(c.p) - f(c.p)), painted, IVORY, WOOD, hexa("fff4d2"))
                self.m.part(f"Shin_{name}", "Main", lambda p, f=f, sting=sting: torch.minimum(f(p), sting(p)), shin_paint, tris[1], None, 150)

    def mushrooms(self, node, spots, colour=VIOLET, low=DEEP, high=ORCHID, spot=PALE, tris=56):
        """Little mushrooms in a clump, each (x, y, z, radius of its cap, which way it leans)."""
        stems = tubes([[(x, y, z, r * 0.34), (x + lean[0] * r * 1.1, y + r * 1.15, z + lean[1] * r * 1.1, r * 0.26)] for x, y, z, r, lean in spots], 0.002)

        def caps(p):
            d = []
            for x, y, z, r, lean in spots:
                q = p - T(x + lean[0] * r * 1.1, y + r * 1.15, z + lean[1] * r * 1.1)
                q = torch.stack([q[:, 0], q[:, 1] + 0.6 * (q[:, 0] * lean[0] + q[:, 2] * lean[1]), q[:, 2]], 1)
                d.append(smax(ellipsoid(q, (0, 0, 0), (r, r * 0.72, r)), -0.10 * r - q[:, 1], 0.006) * 0.85)
            return torch.stack(d, 1).amin(1)

        def paint(c):
            painted(c, hexa("ead2f0"), low, hexa("fff4ff"))
            first, second, tone = cells(c.p, 30)
            cap = step(0.004, 0.0, caps(c.p) - stems(c.p))
            over(c, cap, painted, colour, low, high)
            over(c, cap * step(0.34, 0.26, first) * (tone > 0.3), painted, spot)
            c.glow = colour * (0.18 * cap)[:, None]
        self.m.part(node, "Main", lambda p: torch.minimum(caps(p), stems(p)), paint, tris * len(spots), None, 140)


# --- beasts -------------------------------------------------------------------------------------

@sculpture
def elf_thornsower(m):
    """The Thornsower: the widest and flattest. Teal scales with violet tips, a thistle and three pods full of thorns rooted in its back."""
    k = Crawling(m)
    m.thrift = 0.88
    m.nodes["Body"] = (0, 0.240, 0)
    look = TEAL, DUSK, hexa("6fc9c0"), VIOLET
    dome = lambda p: ellipsoid(p, (-0.090, 0.310, 0), (0.640, 0.150, 0.420))
    k.plates(dome, 0.290, 0.250, 0.150, look, 620, ((0.0, 0.200, 0), 0.075, 22))
    k.belly((-0.040, 0.265, 0), (0.600, 0.090, 0.290), hexa("4a3a5c"), hexa("1c1428"))
    k.wings(dome, 0.290, (-0.300, 0.215), (0.390, 0.185), 9, 190)
    k.shield((0.400, 0.335, 0), (0.270, 0.100, 0.375), -0.10, look, 260, ORCHID)
    k.face((0.665, 0.260, 0), 1.0, hexa("2b6a74"), DUSK, hexa("e070ff"), hexa("8d5fc0"), ((0.820, 0.400, 0.160), (0.830, 0.500, 0.360), (0.690, 0.560, 0.540), (0.450, 0.600, 0.660)))
    k.legs((((0.330, 0.235, 0.290), (0.460, 0.350, 0.560), (0.620, 0, 0.715)), ((0.020, 0.235, 0.310), (0.010, 0.360, 0.600), (-0.030, 0, 0.740)), ((-0.290, 0.235, 0.290), (-0.440, 0.360, 0.550), (-0.660, 0, 0.700))), 0.044, (TEAL * 0.9, DUSK, hexa("6fc9c0"), VIOLET))
    for s in (1, -1):
        for x, z, out in ((0.120, 0.400, 0.520), (-0.100, 0.410, 0.530), (-0.560, 0.260, 0.340)):  # thorns along the rim
            k.horn([(x, 0.315, s * (z - 0.050), 0.030), (x - 0.040, 0.330, s * (z + 0.020), 0.019), (x - 0.120, 0.375, s * out, 0.002)], IVORY, DUSK, None, 40)
        k.mushrooms("Body", [(0.130, 0.420, s * 0.235, 0.052, (0.2, 0.5 * s)), (0.045, 0.425, s * 0.290, 0.038, (-0.2, 0.6 * s))])
        k.mushrooms("Turret", [(-0.010, 0.575, s * 0.140, 0.060, (0.1, 0.8 * s))])
    # Turret: a thistle's head. The tuft stands up behind, the spines stand out beyond it
    m.node("Turret", (-0.020, 0.420, 0))
    k.scaly("Turret", lambda p: ellipsoid(p, (-0.030, 0.520, 0), (0.215, 0.125, 0.185)), (-0.030, 0.520, 0), 0.085, 11, 420)
    heart = T(-0.100, 0.540, 0)
    for ring, count, tilt, long, wide, tint in ((0, 9, 0.95, 0.300, 0.050, VIOLET), (1, 6, 0.50, 0.310, 0.048, ORCHID)):
        for n in range(count):
            a = (n + 0.5) / count * 2 * pi  # round an axis that leans back
            axis, u, w = T(-0.80, 0.60, 0), T(0.60, 0.80, 0), T(0, 0, 1)
            way = axis * cos(tilt) + (u * cos(a) + w * sin(a)) * sin(tilt)
            foot, tip = heart + way * 0.060, heart + way * long
            if tip[1] > 0.46:
                k.frond("Turret", tuple(foot.tolist()), tuple(tip.tolist()), wide, tint, tuple(axis.tolist()), 44, 0.6, 2.0, 0.009, ORCHID if ring == 0 else hexa("ffd6ff"), tip_=0.9)
    for n in range(13):
        a, tilt = 2 * pi * n / 13, 0.85 if n % 2 else 1.15
        way = T(-0.80, 0.60, 0) * cos(tilt) + (T(0.60, 0.80, 0) * cos(a) + T(0, 0, 1) * sin(a)) * sin(tilt)
        foot, tip = heart + way * 0.090, heart + way * 0.440
        if tip[1] > 0.50:
            bend = (foot + tip) / 2 + T(0.015, 0.0, 0)
            k.horn([(*foot.tolist(), 0.018), (*bend.tolist(), 0.013), (*tip.tolist(), 0.002)], IVORY * 1.05, VIOLET, None, 36, "Turret")
    for s in (1, -1):  # leaves of the team's colour close round its foot
        k.frond("Turret", (0.060, 0.440, s * 0.120), (-0.160, 0.470, s * 0.360), 0.085, CLOTH, (0, 1, 0.2 * s), 80, 0.6, 1.5, 0.009)
    # The pods: ripe and split at the mouth, thorns ready inside
    m.node("Barrel", (0.110, 0.540, 0), "Turret")
    m.part("Barrel", "Main", lambda p: ellipsoid(p, (0.130, 0.545, 0), (0.090, 0.075, 0.130)), lambda c: (painted(c, VIOLET, DEEP, ORCHID), setattr(c, "albedo", c.albedo * (0.6 + 0.6 * noise(c.p, 40, 2))[:, None])), 110)
    for n, (deg, long) in enumerate(((-27, 0.560), (0, 0.620), (27, 0.560)), 1):
        a = deg * pi / 180
        foot, tip = (0.140, 0.550, 0.110 * sin(a)), (0.140 + long * cos(a), 0.560, 0.110 * sin(a) + long * sin(a))
        frame = facing(foot, (cos(a), (tip[1] - foot[1]) / long, sin(a)))
        out = lambda q: length(q[:, :2])
        wide = lambda q, long=long: 0.086 * (0.34 + 0.74 * torch.sin(pi * (0.08 + 0.66 * (q[:, 2] / long).clamp(0, 1)))) * (1 + 0.045 * torch.cos(q[:, 2] * 75))
        turn = lambda q: torch.atan2(q[:, 1], q[:, 0])
        mouth = lambda q, long=long: q[:, 2] - long - 0.030 * torch.cos(4 * turn(q))

        def shape(p, frame=frame, wide=wide, mouth=mouth, long=long):
            q = frame(p)
            solid = smax(smax(out(q) - wide(q), mouth(q), 0.008), -q[:, 2], 0.01)
            return smax(solid, -torch.maximum(out(q) - 0.72 * wide(q), 0.80 * long - q[:, 2]), 0.006) * 0.8

        def skin(c, frame=frame, wide=wide, long=long):
            q = frame(c.p)
            t = q[:, 2] / long
            painted(c, mix(TEAL.expand(len(c.p), 3) * 1.15, VIOLET.expand(len(c.p), 3), step(0.55, 1.0, t)), DUSK, mix(hexa("8fe0cc").expand(len(c.p), 3), ORCHID.expand(len(c.p), 3), step(0.5, 0.9, t)), 0.4)
            c.albedo = c.albedo * (0.70 + 0.50 * noise(q * T(1, 1, 0.2), 44, 2))[:, None]
            seam = bump(torch.sin(2 * turn(q)) * out(q), 0.006)
            over(c, seam * 0.8, painted, IVORY)
            inside = step(0.84, 0.78, out(q) / wide(q)) * (t > 0.78)
            over(c, inside, shine, hexa("c03cff"))
        m.part("Barrel", "Main", shape, skin, 300, None, 130)
        quills = [[(r * cos(b), r * sin(b), 0.80 * long, 0.016), (r * 1.1 * cos(b), r * 1.1 * sin(b), long + 0.010, 0.014), (r * 1.2 * cos(b), r * 1.2 * sin(b), long + (0.110 if r == 0 else 0.070), 0.002)] for r, b in ((0, 0), (0.034, 0.5), (0.034, 2.6), (0.034, 4.7))]
        darts = tubes(quills, 0.001)
        m.part("Barrel", "Main", lambda p, f=darts, frame=frame: f(frame(p)), lambda c: painted(c, hexa("f6e6b4"), WOOD, hexa("fffbe6"), 0.35), 110)
        m.node(f"Muzzle_{n}", (foot[0] + (long + 0.05) * cos(a), 0.562, foot[2] + (long + 0.05) * sin(a)), "Barrel")


@sculpture
def elf_bloatback(m):
    """The Bloatback: the biggest, brown as bark, with one huge sac of glowing spores swelling out of its back to a puckered mouth."""
    k = Crawling(m)
    m.nodes["Body"] = (0, 0.300, 0)
    look = TAN, SOOT, hexa("f0bb74"), hexa("f2b24c")
    dome = lambda p: smin(ellipsoid(p, (-0.240, 0.350, 0), (0.580, 0.225, 0.370)), ellipsoid(p, (0.220, 0.340, 0), (0.480, 0.150, 0.310)), 0.08)
    k.plates(dome, 0.320, 0.330, 0.165, look, 720)
    k.belly((-0.060, 0.300, 0), (0.680, 0.110, 0.260), hexa("6a3a1a"), hexa("2a1208"))
    k.wings(dome, 0.320, (-0.420, 0.225), (0.400, 0.185), 9, 200)
    k.shield((0.500, 0.375, 0), (0.270, 0.110, 0.310), -0.20, look, 260, hexa("7a3c16"))
    k.face((0.755, 0.265, 0), 1.0, hexa("8a4a1e"), SOOT, hexa("ffc23c"), hexa("c9813a"), ((0.870, 0.420, 0.150), (0.850, 0.540, 0.340), (0.680, 0.620, 0.500), (0.420, 0.680, 0.600)))
    k.legs((((0.400, 0.275, 0.240), (0.540, 0.410, 0.510), (0.710, 0, 0.690)), ((0.020, 0.275, 0.270), (0.020, 0.430, 0.570), (0.000, 0, 0.735)), ((-0.380, 0.275, 0.250), (-0.540, 0.430, 0.520), (-0.760, 0, 0.690))), 0.052, (TAN * 0.95, SOOT, hexa("f0bb74"), hexa("f2b24c")))
    for x, y in ((-0.640, 0.510), (-0.745, 0.420)):  # thorns down the spine
        k.horn([(x + 0.030, y - 0.040, 0, 0.034), (x - 0.030, y + 0.040, 0, 0.024), (x - 0.110, y + 0.080, 0, 0.002)], IVORY, TAN, None, 44)
    blister = [(0.190, 0.460, s * z, r) for s in (1, -1) for z, r in ((0.160, 0.050),)] + [(0.110, 0.460, s * 0.245, 0.042) for s in (1, -1)] + [(0.265, 0.450, s * 0.085, 0.034) for s in (1, -1)]
    k.bulbs("Body", blister, AMBER, 34, hexa("c8308a"))  # small ones come up round the great one
    # Turret: the plates have burst open in a thick lip, leaves of the team's colour close round it
    base = (-0.280, 0.550, 0)
    m.node("Turret", base)
    k.twist("Turret", [[(base[0] + 0.030 + 0.215 * cos(a), 0.555 + 0.014 * cos(5 * a), 0.225 * sin(a), 0.046 + 0.010 * cos(5 * a)) for a, _ in around(30)] + [(base[0] + 0.245, 0.569, 0, 0.056)]], 300, TAN * 1.1, 0.03, 0.0, SOOT, hexa("ffcf94"))
    for a, n in around(8, pi / 8):
        k.vane("Turret", [(base[0] + 0.030 + r * cos(a), y, r * sin(a), w) for r, y, w in ((0.215, 0.555, 0.045), (0.300, 0.640, 0.086), (0.345, 0.735, 0.064), (0.350, 0.840, 0.002))], (-sin(a), 0, cos(a)), tris=70, team=True, web=5, fat=0.03, cup=1.6)
    # Barrel: the sac. It swells about its root
    m.node("Barrel", base, "Turret")
    at, across, axis = about(base, 45)
    frame = facing(base, axis.tolist())
    out = lambda q: length(q[:, :2])
    turn = lambda q: torch.atan2(q[:, 1], q[:, 0])
    fold = lambda q: torch.cos(11 * turn(q)) * step(0.36, 0.54, q[:, 2])

    def sac(p):
        q = frame(p)
        bag = ellipsoid(q, (0, 0.020, 0.215), (0.285, 0.265, 0.275))
        neck = smax(out(q) - 0.088 - 0.030 * step(0.52, 0.60, q[:, 2]) - 0.14 * (0.50 - q[:, 2]).clamp(min=0), smax(q[:, 2] - 0.600, 0.20 - q[:, 2], 0.01), 0.030)
        whole = smin(bag, neck, 0.090) - 0.012 * fold(q)
        return smax(whole, -(length((q - T(0, 0, 0.640)) * T(1, 1, 0.55)) - 0.066), 0.020) * 0.80

    def veins(q):
        first, second, tone = cells(q + 0.05 * torch.stack([noise(q, 7), noise(q + 5, 7), noise(q + 9, 7)], 1), 7.5)
        return step(0.16, 0.03, second - first)

    def skin(c):
        q = frame(c.p)
        cloud, net = noise(q, 6, 3), veins(q)
        fine = step(0.10, 0.02, (lambda f, s, _: s - f)(*cells(q, 20))) * 0.45
        shine(c, AMBER)
        c.glow = mix(hexa("d01f74").expand(len(c.p), 3), hexa("ff9a1e").expand(len(c.p), 3), step(0.30, 0.62, cloud + 0.25 * (q[:, 2] - 0.2)))
        c.glow = mix(c.glow, hexa("ffe79a").expand(len(c.p), 3), step(0.58, 0.85, cloud) * 0.9)
        first, _, tone = cells(q, 15)
        c.glow = mix(c.glow, hexa("fff2c0").expand(len(c.p), 3), step(0.30, 0.12, first) * (tone > 0.55) * 0.9)  # spores adrift inside
        c.glow = c.glow * (0.62 * (0.60 + 0.40 * step(-0.6, 0.6, c.n[:, 1])))[:, None]
        over(c, torch.maximum(net, fine), painted, hexa("5a1a34"), hexa("2a0a18"), hexa("a04a5c"), 0.3)
        lip = step(0.47, 0.56, q[:, 2])
        over(c, lip, painted, hexa("b0485c"), hexa("4a1426"), hexa("f0a890"), 0.35)
        over(c, step(0.055, 0.030, out(q)) * step(0.50, 0.54, q[:, 2]), shine, hexa("ffb030"))
        c.glow = c.glow * (1 - 0.35 * torch.maximum(net, fine))[:, None]
        c.rough = torch.full((len(c.p),), 0.18)
    m.part("Barrel", "Main", sac, skin, 1100, lambda p: 0.012 * veins(frame(p)), 160, 1.3)
    m.node("Muzzle_1", at(0.600, 0, 0), "Barrel")


@sculpture
def elf_skystalk(m):
    """The Skystalk: the slimmest, cream and gold, its front raised, a tall bending stalk on its back with an open blossom full of spores."""
    k = Crawling(m)
    m.thrift = 0.95
    m.nodes["Body"] = (0, 0.300, 0)
    look = CREAM * 0.96, hexa("a88a50"), hexa("fffdf0"), WHEAT
    lift = lambda f: (lambda p: f(torch.stack([p[:, 0], p[:, 1] - 0.16 * (p[:, 0] + 0.10), p[:, 2]], 1)))
    dome = lambda p: ellipsoid(p, (-0.100, 0.345, 0), (0.620, 0.150, 0.245))
    level, k.m = k.m, Lifted(m, lift)
    k.plates(dome, 0.325, 0.240, 0.125, look, 560)
    k.wings(dome, 0.325, (-0.300, 0.122), (0.400, 0.118), 5, 170)
    k.belly((-0.080, 0.300, 0), (0.600, 0.095, 0.180), hexa("b99a5c"), hexa("5c4824"))
    k.shield((0.370, 0.375, 0), (0.240, 0.090, 0.225), -0.10, look, 240, hexa("e0a030"))
    k.m = level
    k.face((0.600, 0.395, 0), 0.9, hexa("e8d4a0"), hexa("7a6238"), hexa("ffb020"), hexa("e0b45c"), ((0.740, 0.560, 0.130), (0.740, 0.690, 0.300), (0.580, 0.770, 0.440), (0.330, 0.800, 0.520)))
    k.legs((((0.300, 0.330, 0.160), (0.440, 0.480, 0.420), (0.610, 0, 0.590)), ((0.000, 0.285, 0.180), (0.000, 0.460, 0.470), (-0.030, 0, 0.640)), ((-0.300, 0.245, 0.160), (-0.460, 0.420, 0.420), (-0.680, 0, 0.590))), 0.036, (hexa("e6d3a0"), hexa("7a6238"), hexa("fffbe8"), WHEAT))
    # Turret: where the stalk breaks through the plates
    base = (-0.200, 0.520, 0)
    m.node("Turret", (base[0], 0.480, 0))
    sap = dict(colour=hexa("a9bf5a"), high=hexa("f4f2b0"), low=hexa("4c5a24"))
    k.twist("Turret", [spline([(base[0] + 0.155 * cos(a), 0.450 + 0.025 * cos(a), 0.140 * sin(a), 0.020), (base[0] + 0.095 * cos(a + 0.5), 0.500, 0.090 * sin(a + 0.5), 0.034), (base[0] + 0.050 * cos(a + 1.2), 0.545, 0.050 * sin(a + 1.2), 0.036)], 4) for a, _ in around(6)], 300, k=0.014, **sap)
    k.mushrooms("Turret", [(base[0] - 0.090, 0.500, 0.060, 0.044, (-0.6, 0.5)), (base[0] - 0.070, 0.500, -0.070, 0.036, (-0.5, -0.7))], WHEAT, hexa("a86a1c"), hexa("fff0b0"), CREAM)
    # Barrel: stalk and blossom
    m.node("Barrel", base, "Turret")
    at, across, axis = about(base, 55)
    hub = T(*base)
    far = lambda p: (p - hub) @ axis
    bend = lambda t: 0.060 * sin(pi * t)  # it sags a little and then looks up again
    stalk = tubes([spline([(*at(0.780 * t, bend(t), 0), r) for t, r in ((-0.04, 0.058), (0.10, 0.062), (0.35, 0.044), (0.65, 0.036), (0.90, 0.044), (1.0, 0.070))], 5)], 0.01)
    joints = lambda p: bump(torch.sin(far(p) * pi / 0.150 - 0.6), 0.22) * step(0.10, 0.14, far(p)) * step(0.70, 0.66, far(p))

    def reed(c):
        painted(c, mix(hexa("94b04a").expand(len(c.p), 3), hexa("dce08c").expand(len(c.p), 3), step(0.0, 0.70, far(c.p))), hexa("46581e"), hexa("fbfbc8"), 0.4)
        c.albedo = c.albedo * (0.55 + 0.75 * step(0.25, 0.75, noise(stalk(c.p, True)[1], 56, 2)))[:, None]
        over(c, joints(c.p), painted, WHEAT, hexa("a86a1c"))
    m.part("Barrel", "Main", stalk, reed, 300, lambda p: 0.014 * joints(p) + 0.005 * noise(stalk(p, True)[1], 56, 2), 150)
    for t, a, long in ((0.22, 1.9, 0.20), (0.40, -1.9, 0.19), (0.58, 1.6, 0.15)):  # leaves up the stalk
        k.frond("Barrel", at(0.780 * t, bend(t), 0), at(0.780 * t + long * 0.45, bend(t) + long * 0.35, a), 0.050, CLOTH if t < 0.5 else GREEN * 1.2, (0, 1, 0.3), 60, -0.8, 1.5, 0.009)
    top = 0.760

    def petal(a, points, colour, tip, **more):
        k.vane("Barrel", [(*at(top + along, r, a), w) for along, r, w in points], across(a), colour, tip=tip, **more)
        part, bare = m.parts[-1], m.parts[-1].paint

        def paint(c):  # the light of the heart lies on them
            bare(c)
            near = step(0.230, 0.050, length(c.p - hub - axis * (top + 0.05)))
            c.albedo = mix(c.albedo, hexa("ffb02c").expand(len(c.p), 3), near * 0.7)
            c.glow = c.albedo * (0.12 + 0.40 * near)[:, None]
        part.paint = paint
    for a, n in around(8, 0.0):
        petal(a, [(0.005, 0.045, 0.026), (0.050, 0.150, 0.066), (0.070, 0.255, 0.062), (0.035, 0.365, 0.002)], CREAM, hexa("f8cc62"), edge=WHEAT, tris=100, web=5, thick=0.007, fat=0.02, cup=1.2)
    for a, n in around(6, 0.26):
        petal(a, [(0.020, 0.045, 0.024), (0.090, 0.110, 0.046), (0.160, 0.150, 0.040), (0.215, 0.215, 0.002)], hexa("fde09a"), hexa("f2ac34"), edge=None, tris=70, web=4, thick=0.006, fat=0.02, cup=1.8)
    for a, n in around(8, pi / 8):  # sepals of the team's colour between them
        k.vane("Barrel", [(*at(top - 0.015, 0.045, a), 0.026), (*at(top + 0.020, 0.165, a), 0.064), (*at(top + 0.025, 0.265, a), 0.052), (*at(top - 0.010, 0.355, a), 0.002)], across(a), tris=60, team=True, web=4, thick=0.007, fat=0.03, cup=1.0)
    spores = [(*at(top + 0.060, 0, 0), 0.052)] + [(*at(top + 0.045, 0.058, a), 0.036) for a, _ in around(6, 0.3)] + [(*at(top + 0.100, 0.024, a), 0.030) for a in (pi / 2, -pi / 2)]
    k.bulbs("Barrel", spores, SUN, 30)
    for n, a in ((1, -pi / 2), (2, pi / 2)):
        m.node(f"Muzzle_{n}", at(top + 0.130, 0.024, a), "Barrel")


class Lifted:
    """A model whose parts are added as if it stood level, and are then raised in front with the rest of the body."""

    def __init__(self, m, lift):
        self.m, self.lift = m, lift

    def part(self, node, material, shape, paint, tris, detail=None, *more, **named):
        def raised(c):
            p = c.p
            c.p = self.lift(lambda q: q)(p)
            paint(c)
            c.p = p
        self.m.part(node, material, self.lift(shape), raised, tris, detail and self.lift(detail), *more, **named)


# --- the hollow ---------------------------------------------------------------------------------

@sculpture
def elf_brood_hollow(m):
    """The Brood Hollow: a hive of woven roots that gapes like a jaw, glowing cocoons inside and on its flanks, and a first hatchling."""
    k = Crawling(m, 4.0, 0.470)
    k.earth(wreath=0.055)
    hill = lambda p: smin(ellipsoid(p, (-0.090, 0.020, 0), (0.350, 0.600, 0.385)), ellipsoid(p, (-0.030, 0.000, 0), (0.435, 0.230, 0.440)), 0.10)
    cave = lambda p: smin(ellipsoid(p, (0.160, 0.120, 0), (0.330, 0.340, 0.235)), ellipsoid(p, (0.330, 0.060, 0), (0.280, 0.420, 0.270)), 0.05)
    weave = lambda p: noise(torch.stack([torch.atan2(p[:, 2], p[:, 0] + 0.1) * 0.9 + 1.4 * p[:, 1], p[:, 1] * 0.35, length(p[:, [0, 2]]) * 0.5], 1), 18, 3)

    def bark(c):
        h = weave(c.p)
        painted(c, WOOD * 0.62, hexa("20160a"), WOOD * 1.1)
        c.albedo = c.albedo * (0.40 + 1.2 * step(0.25, 0.75, h))[:, None]
        over(c, step(0.55, 0.85, c.n[:, 1] + 0.7 * brush(c.p, 9)) * 0.7, painted, GREEN * 0.6, MOSS, hexa("9fb846"))
        deep = step(0.022, 0.0, cave(c.p))
        over(c, deep, painted, hexa("2a1a30"), hexa("0c0710"), hexa("3c2644"))
        c.albedo = c.albedo * (1 - 0.45 * deep * step(0.25, 0.0, c.p[:, 0]))[:, None]
    m.part("Body", "Main", lambda p: smax(smax(smax(hill(p), -cave(p), 0.030), -p[:, 1], 0.01), p[:, 0] - 0.400, 0.02), bark, 1500, lambda p: 0.022 * (weave(p) - 0.5), 160)
    # Roots run over it from back to front and end as the teeth of the gape
    for s in (1, -1):
        k.roots([spline([(-0.380, 0.0, s * 0.130, 0.034), (-0.370, 0.330, s * 0.110, 0.040), (-0.180, 0.590, s * 0.090, 0.040), (0.020, 0.560, s * 0.150, 0.036), (0.150, 0.380, s * 0.260, 0.036), (0.230, 0.150, s * 0.325, 0.038), (0.290, 0.0, s * 0.340, 0.040)], 2),
                 spline([(-0.180, 0.0, s * 0.420, 0.034), (-0.160, 0.240, s * 0.400, 0.036), (-0.040, 0.420, s * 0.310, 0.032), (0.090, 0.470, s * 0.200, 0.028)], 2)], 620, mossy=0.5)
        for path in ([(0.000, 0.560, s * 0.120, 0.040), (0.130, 0.640, s * 0.140, 0.034), (0.290, 0.580, s * 0.110, 0.022), (0.350, 0.460, s * 0.070, 0.002)],
                     [(0.100, 0.440, s * 0.230, 0.036), (0.230, 0.500, s * 0.290, 0.030), (0.360, 0.420, s * 0.270, 0.018), (0.400, 0.310, s * 0.215, 0.002)],
                     [(0.200, 0.220, s * 0.310, 0.036), (0.330, 0.280, s * 0.380, 0.028), (0.420, 0.200, s * 0.350, 0.016), (0.440, 0.120, s * 0.290, 0.002)]):
            k.horn(path, IVORY, WOOD, None, 110)
        k.horn([(-0.180, 0.560, s * 0.100, 0.038), (-0.240, 0.720, s * 0.180, 0.030), (-0.230, 0.870, s * 0.200, 0.002)], IVORY, WOOD, None, 90)
    # Plates of the team's colour lie over its back like those of its brood
    for low, count, first, reach, drop, wide in ((0.560, 5, 1.55, 0.300, 0.370, 0.150), (0.400, 7, 1.15, 0.425, 0.160, 0.150)):
        for n in range(count):
            a = first + (2 * pi - 2 * first) * n / (count - 1)
            top = 0.150 if low > 0.5 else 0.310
            k.frond("Body", (-0.090 + top * cos(a), low + 0.035, top * sin(a)), (-0.060 + reach * cos(a), drop, reach * sin(a)), wide, CLOTH, (cos(a), 0.7, sin(a)), 110, -0.9, -1.4, 0.012)

    def cocoon(centre, way, size, skin, tris=130):
        """A spindle of light in a net of silk."""
        place = facing(centre, way, (1, 0, 0))
        k.seed("Body", place, (0.62 * size, 0.62 * size, size), tris, skin)
        net = tubes([[(0.64 * size * sin(t) * cos(b + 1.3 * t), 0.64 * size * sin(t) * sin(b + 1.3 * t), -1.02 * size * cos(t), 0.060 * size) for t in (0.15, 0.6, 1.1, 1.57, 2.1, 2.6, 3.0)] for b, _ in around(4)], 0.003)
        m.part("Body", "Main", lambda p: net(place(p)), lambda c: painted(c, hexa("f2e8cc"), WOOD, hexa("fffbe8"), 0.5), round(tris * 0.9), None, 120)
    amber, green, violet = AMBERS, EMERALD, (hexa("6a1fc0"), hexa("ffb0ff"), hexa("f0c8ff"))
    for centre, way, size, skin in (((0.030, 0.120, 0.120), (0.3, 1, 0.3), 0.105, amber), ((0.010, 0.120, -0.110), (0.2, 1, -0.4), 0.110, amber), ((-0.040, 0.170, 0.005), (0.3, 1, 0), 0.140, green),
                                    ((0.150, 0.085, -0.195), (0.3, 1, -0.3), 0.080, green), ((0.160, 0.080, 0.195), (0.3, 1, 0.3), 0.075, violet)):
        cocoon(centre, way, size, skin)
    for s in (1, -1):  # clusters on the flanks
        for centre, way, size, skin in (((0.030, 0.265, s * 0.395), (0.2, 1, 0.1 * s), 0.100, amber), ((0.120, 0.120, s * 0.400), (0.3, 1, 0.2 * s), 0.080, green)):
            cocoon(centre, way, size, skin, 110)
    # The first of the brood crawls out between broken shells
    x, y = 0.300, 0.085
    small = lambda p: ellipsoid(p, (x, y, 0.010), (0.095, 0.034, 0.058))
    ring = lambda p: ((x + 0.05 - p[:, 0]) / 0.024) % 1
    m.part("Body", "Main", lambda p: small(p) - 0.005 * ring(p), lambda c: (painted(c, TEAL, DUSK, hexa("6fc9c0"), 0.4), over(c, step(0.6, 0.8, ring(c.p)), painted, VIOLET)), 200, None, 130)
    m.part("Body", "Main", tubes([spline([(x + dx, y - 0.008, 0.010 + s * 0.040, 0.009), (x + dx * 1.5, y + 0.018, 0.010 + s * 0.085, 0.008), (x + dx * 2.0, 0.034, 0.010 + s * 0.115, 0.004)], 2) for dx in (0.055, 0.0, -0.055) for s in (1, -1)] +
                                 [spline([(x + 0.085, y + 0.005, 0.010 + s * 0.015, 0.006), (x + 0.130, y + 0.050, 0.010 + s * 0.050, 0.005), (x + 0.110, y + 0.075, 0.010 + s * 0.095, 0.003)], 3) for s in (1, -1)], 0.002), lambda c: painted(c, hexa("8d5fc0"), DUSK, ORCHID), 360, None, 150)
    k.bulbs("Body", [(x + 0.092, y + 0.002, 0.010 + s * 0.022, 0.010) for s in (1, -1)], hexa("ffb0ff"), 24, VIOLET)
    for cx, cz, turn in ((0.190, 0.080, 0.4), (0.215, -0.085, 2.2)):
        bowl = lambda p, cx=cx, cz=cz, turn=turn: smax((length(p - T(cx, 0.070, cz)) - 0.050).abs() - 0.006, (p[:, 1] - 0.085 - 0.3 * ((p[:, 0] - cx) * cos(turn) + (p[:, 2] - cz) * sin(turn)) - 0.010 * torch.sin(torch.atan2(p[:, 2] - cz, p[:, 0] - cx) * 7)), 0.003)
        m.part("Body", "Main", bowl, lambda c: painted(c, hexa("efe2b8"), hexa("8a6a34"), hexa("fffbe8"), 0.5), 130, None, 130)
    k.spikes([(0.455 * cos(a), 0.455 * sin(a), 0.090, 0.012) for a in (1.25, -1.25, 2.42, -2.42)], 40)
    k.tree(-0.350, 0.275, 0.120, 0.45, 90)
    k.tree(-0.300, -0.320, 0.100, 0.38, 80)


# --- the wall -----------------------------------------------------------------------------------

@sculpture
def elf_wall(m):
    """A metre of thorn hedge: dark roots wound round each other, in halves that go on in the next piece, and a post where they meet."""
    k = Crawling(m, 1.0)
    m.bounds, m.reach, m.small = ((-0.62, -0.1, -0.62), (0.62, 2.0, 0.62)), 1.2, ("Main", "Team")
    del m.nodes["Body"]
    plum, teal, pale = hexa("5b3a7c"), hexa("1f6f78"), hexa("a98fd0")
    low = hexa("150d22")
    # Everything winds once in a metre, so that the ends of a piece fit any other
    ways = [[(x / 16, 0.690 + 0.540 * sin(2 * pi * x / 16 + o), 0.115 * cos(2 * pi * x / 16 + o), 0.072) for x in range(-10, 11)] for o in (0.3, 0.3 + pi / 2, 0.3 + pi, 0.3 + 3 * pi / 2)]
    ways += [[(x / 16, 0.050 + 0.030 * cos(4 * pi * x / 16), s * 0.130, 0.072) for x in range(-10, 11)] for s in (1, -1)]
    ropes = tubes(ways, 0.03)
    core = lambda p: smax(p[:, 2].abs() - 0.095 - 0.030 * torch.cos(p[:, 1] * 9), p[:, 1] - 1.230, 0.06) * 0.9
    grain = lambda p: noise(torch.stack([p[:, 0].abs() * 0.40, p[:, 1], p[:, 2]], 1), 34, 3)  # the same at both ends

    def bark(c, p, h):
        painted(c, mix(plum.expand(len(p), 3), teal.expand(len(p), 3), step(0.35, 0.65, noise(torch.stack([p[:, 0].abs(), p[:, 1], p[:, 2]], 1), 4.5, 2))), low, pale)
        c.albedo = c.albedo * (0.45 + 1.0 * step(0.25, 0.72, h))[:, None]
    for node, turn, s in (("Side_E", 0, 1), ("Side_W", 0, -1), ("Side_S", 1, 1), ("Side_N", 1, -1)):
        m.node(node, (0, 0, 0))
        local = (lambda p: torch.stack([p[:, 2], p[:, 1], -p[:, 0]], 1)) if turn else (lambda p: p)
        back = (lambda x, y, z, r: (-z, y, x, r)) if turn else (lambda x, y, z, r: (x, y, z, r))
        cut = lambda q, s=s: torch.maximum(q[:, 0] * s - 0.500, -q[:, 0] * s)
        m.part(node, "Main", lambda p, f=local, cut=cut: torch.maximum(torch.maximum(smin(core(f(p)), ropes(f(p)), 0.03), -p[:, 1]), cut(f(p))),
               lambda c, f=local: bark(c, f(c.p), grain(f(c.p))), 250, lambda p, f=local: 0.012 * (grain(f(p)) - 0.5), 120)
        thorns = [[(0.110, 1.200, 0.020, 0.040), (0.130, 1.370, 0.050, 0.026), (0.170, 1.500, 0.030, 0.003)], [(0.370, 1.200, -0.020, 0.040), (0.360, 1.350, -0.060, 0.026), (0.310, 1.450, -0.050, 0.003)],
                  [(0.240, 0.760, 0.140, 0.034), (0.260, 0.840, 0.190, 0.022), (0.230, 0.960, 0.208, 0.003)], [(0.170, 0.420, -0.140, 0.034), (0.190, 0.500, -0.190, 0.022), (0.160, 0.620, -0.208, 0.003)]]
        spikes = tubes([[back(x * s, y, z * s, r) for x, y, z, r in way] for way in thorns], 0.001)
        m.part(node, "Main", spikes, lambda c: (painted(c, IVORY * 0.92, plum, hexa("fff4d2"), 0.45), setattr(c, "albedo", c.albedo * (0.6 + 0.5 * noise(c.p * T(1, 0.3, 1), 40, 2))[:, None])), 96, None, 110)
        k.bulbs(node, [back(0.360 * s, 0.700, -0.175 * s, 0.040), back(0.420 * s, 0.380, 0.185 * s, 0.034)], hexa("f4a0ff"), 20, hexa("b43cf0"))

        def ribbon(p, f=local, cut=cut):  # a run of leaves along the top
            q = f(p)
            wide = 0.075 + 0.020 * torch.cos(q[:, 0] * 8 * pi)
            return torch.stack([q[:, 2].abs() - wide, (q[:, 1] - 1.275 + 0.35 * q[:, 2].abs()).abs() - 0.022, cut(q)], 1).amax(1) * 0.85
        m.part(node, "Team", ribbon, lambda c, f=local: (painted(c, CLOTH, CLOTH * 0.55, CLOTH), setattr(c, "albedo", c.albedo * (0.90 - 0.30 * bump(f(c.p)[:, 2], 0.010))[:, None])), 56, None, 110)
    # The post: five roots risen out of the hedge and wound into a stem, with a crown of thorns
    m.node("Post", (0, 0, 0))
    stem = [spline([(0.260 * cos(a), 0.0, 0.260 * sin(a), 0.048), (0.190 * cos(a + 0.3), 0.300, 0.190 * sin(a + 0.3), 0.088), (0.165 * cos(a + 1.2), 0.850, 0.165 * sin(a + 1.2), 0.088), (0.150 * cos(a + 2.1), 1.300, 0.150 * sin(a + 2.1), 0.078),
                    (0.190 * cos(a + 2.5), 1.560, 0.190 * sin(a + 2.5), 0.050)], 4) for a, _ in around(5)]
    f = tubes(stem + [[(0, 0, 0, 0.14), (0, 1.450, 0, 0.13)]], 0.02)
    ridge = lambda p: noise(f(p, True)[1], 40, 3)
    m.part("Post", "Main", lambda p: torch.maximum(f(p), -p[:, 1]), lambda c: bark(c, c.p, ridge(c.p)), 330, lambda p: 0.014 * (ridge(p) - 0.5), 120)
    crown = tubes([spline([(0.185 * cos(a + 2.5), 1.500, 0.185 * sin(a + 2.5), 0.050), (0.235 * cos(a + 2.6), 1.700, 0.235 * sin(a + 2.6), 0.034), (0.150 * cos(a + 2.7), 1.890, 0.150 * sin(a + 2.7), 0.003)], 2) for a, _ in around(5)], 0.001)
    m.part("Post", "Main", crown, lambda c: (painted(c, IVORY, plum, hexa("fff4d2"), 0.45), setattr(c, "albedo", mix(plum.expand(len(c.p), 3), c.albedo, step(1.50, 1.66, c.p[:, 1])))), 130, None, 110)
    m.part("Post", "Main", lambda p: ellipsoid(p, (0, 1.560, 0), (0.105, 0.140, 0.105)), lambda c: (shine(c, hexa("b43cf0")), setattr(c, "glow", mix(c.glow, hexa("ffc4ff").expand(len(c.p), 3), step(0.2, 0.9, c.n[:, 1])))), 60)
    for a, _ in around(4, pi / 4):  # leaves of the team's colour under it
        k.frond("Post", (0.080 * cos(a), 1.500, 0.080 * sin(a)), (0.300 * cos(a), 1.330, 0.300 * sin(a)), 0.120, CLOTH, (cos(a) * 0.6, 1, sin(a) * 0.6), 44, -0.9, -1.0, 0.012)
