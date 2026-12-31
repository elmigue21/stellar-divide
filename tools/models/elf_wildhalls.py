"""The elven base of the concept picture: halls grown from horns, roots and thorns with golden light inside, violet blossom
beside them. Laid out about 0.94 wide; m.scale makes them full size."""
from math import cos, pi, sin

import torch

from .elf_thornling import BARK, CLOTH, GOLD, GREEN, IVORY, LIME, MOSS, brush, gilded, painted
from .elf_wildwood import DEEP, ORCHID, PALE, VIOLET, Grown, mid
from .sculpt import (T, bump, cells, ellipsoid, hexa, length, mix, noise, over, sculpture, shine, smax, smin, spline, step, tubes, turned)

HONEY, SUN, WOOD, ASH, TEAL = (hexa(c) for c in ("ff9d1c", "ffe9a0", "8a6536", "91857c", "2c9c94"))


class Hall(Grown):
    def __init__(self, m, scale, half):
        super().__init__(m)
        m.scale = scale, scale, scale
        m.reach = 1.2
        self.half = half

    def earth(self, high=0.030, wreath=0.0):
        """A round of mossy ground with a few worn flagstones towards the front, and a wreath of leaves in the team's colour as wide as told."""
        h = self.half
        rim = lambda p: length(p[:, [0, 2]]) - h * (0.985 - 0.025 * (0.5 + 0.5 * torch.sin(torch.atan2(p[:, 2], p[:, 0]) * 9 + 1)))

        def flags(p):
            first, second, tone = cells(p * T(1, 0, 1), 9)
            return step(0.03, 0.09, second - first) * step(0.17, 0.12, p[:, 2].abs() + 0.05 * tone) * (p[:, 0] > 0.18)

        def paint(c):
            painted(c, hexa("4c5a24"), hexa("1f2a12"), hexa("86a03c"))
            c.albedo = c.albedo * (0.55 + 0.80 * noise(c.p, 30, 3))[:, None]
            over(c, flags(c.p) * 0.9, painted, hexa("8d8a72"), hexa("4a4a3c"), hexa("c9c4a4"))
        self.m.part("Body", "Main", lambda p: smax(rim(p), p[:, 1] - high * (1 + 0.5 * noise(p * T(1, 0, 1), 6, 2)) + 0.5 * high * step(-0.05, 0.0, rim(p)), 0.012), paint, 260, lambda p: 0.007 * noise(p, 30, 2) + 0.004 * flags(p), 120)

        if wreath:
            turn = lambda p: torch.atan2(p[:, 2], p[:, 0]) * 34 / (2 * pi) % 1 - 0.5
            inner = lambda p: -rim(p) - wreath * (1.15 - 0.9 * (2 * turn(p).abs()) ** 2)
            vein = lambda p: bump(turn(p), 0.07)
            path = lambda p: torch.minimum(p[:, 0], 0.120 - p[:, 2].abs())

            def leaf(c):
                painted(c, CLOTH, CLOTH * 0.45, CLOTH * 0.6 + 0.35)
                c.albedo = c.albedo * (0.75 + 0.45 * noise(c.p, 34, 2) + 0.35 * vein(c.p) - 0.35 * step(0.40, 0.49, turn(c.p).abs()))[:, None]
            self.m.part("Body", "Team", lambda p: smax(torch.stack([rim(p) + 0.004, inner(p), path(p), p[:, 1] - high * 1.30 - 0.010 * (1 - 2 * turn(p).abs()), -p[:, 1]], 1).amax(1), rim(p), 0.003) * 0.8,
                        leaf, 300, lambda p: 0.004 * vein(p))

    def horn(self, path, colour=IVORY, foot=WOOD, inlay=None, tris=130, node="Body", flat=None, grain=0.007):
        """A great curved thorn: wood at the root, pale at the tip, streaked along its length. inlay lets a band of colour
        into its face; flat is the direction it is pressed thin in."""
        f = tubes([spline(path, 5)], 0.0012)
        squeeze, first, last = 1.0, T(*path[0][:3]), T(*path[-1][:3])
        if flat:
            side = T(*flat) / length(T(*flat))
            spots = torch.tensor([q[:3] for q in spline(path, 5)], dtype=torch.float32)

            def local(p):
                centre = torch.softmax(-((p[:, None] - spots[None]) ** 2).sum(2) * 500, 1) @ spots
                return p + ((p - centre) @ side)[:, None] * side * 1.1
            shape, squeeze = (lambda p: f(local(p)) * 0.5), 0.5
        else:
            local, shape = (lambda p: p), f
        way = last - first
        far = lambda p: ((p - first) @ way / (way @ way)).clamp(0, 1)
        streak = lambda p: noise(f(local(p), True)[1] * T(1, 1, 1), 46, 3)

        def paint(c):
            t, h = far(c.p), streak(c.p)
            painted(c, mix(foot.expand(len(c.p), 3), colour.expand(len(c.p), 3), step(0.05, 0.75, t + 0.3 * (h - 0.5))), None, None, 0.5)
            c.albedo = c.albedo * (0.52 + 0.90 * step(0.2, 0.75, h))[:, None]
            c.albedo = mix(c.albedo, hexa("fff4d2").expand(len(c.p), 3), step(0.15, 0.6, c.edge) * 0.55)
            if inlay is not None:
                band = step(0.45, 0.65, c.n[:, 0]) * step(0.06, 0.12, t) * step(0.86, 0.78, t)
                line = bump(c.n[:, 0] - 0.50, 0.09) * step(0.04, 0.08, t) * step(0.92, 0.86, t)
                over(c, band, painted, inlay, inlay * 0.4, inlay * 0.6 + 0.35, 0.3)
                c.glow = inlay * (0.25 * band * noise(c.p, 26, 2))[:, None]
                over(c, line, gilded)
            grown = step(0.5, 0.8, c.n[:, 1] + 0.6 * brush(c.p, 12)) * step(0.45, 0.15, t) * (inlay is None)
            over(c, grown * 0.8, painted, GREEN * 0.7, MOSS, hexa("a5c04a"))
        self.m.part(node, "Main", shape, paint, tris, lambda p: grain * (streak(p) - 0.5), 130)

    def roots(self, paths, tris=300, node="Body", colour=WOOD, k=0.02, mossy=0.5):
        """Twisted wood, moss on top of it."""
        f = tubes([spline(p, 4) for p in paths], k * 0.45)
        ridge = lambda p: noise(f(p, True)[1], 40, 3)

        def paint(c):
            h = ridge(c.p)
            painted(c, colour, hexa("33230f"), hexa("d9b878"))
            c.albedo = c.albedo * (0.40 + 1.05 * step(0.22, 0.72, h))[:, None]
            over(c, step(0.45, 0.80, c.n[:, 1] + 0.7 * brush(c.p, 10)) * mossy, painted, GREEN * 0.7, MOSS, hexa("a5c04a"))
        self.m.part(node, "Main", f, paint, tris, lambda p: 0.012 * (ridge(p) - 0.5), 140)

    def mound(self, spots, tris=360, colour=WOOD, k=0.05, dark=0.55):
        """The body of a hall: woven roots seen as one rounded mass."""
        def shape(p):
            d = None
            for centre, radii in spots:
                e = ellipsoid(p, centre, radii)
                d = e if d is None else smin(d, e, k)
            return smax(d, -p[:, 1], 0.01)
        weave = lambda p: noise(torch.stack([torch.atan2(p[:, 2], p[:, 0]) * 0.9 + 1.2 * p[:, 1], p[:, 1] * 0.35, length(p[:, [0, 2]]) * 0.5], 1), 16, 3)

        def paint(c):
            h = weave(c.p)
            painted(c, colour * dark, hexa("20160a"), colour)
            c.albedo = c.albedo * (0.40 + 1.2 * step(0.25, 0.75, h))[:, None]
            over(c, step(0.55, 0.85, c.n[:, 1] + 0.7 * brush(c.p, 9)) * 0.7, painted, GREEN * 0.6, MOSS, hexa("9fb846"))
        self.m.part("Body", "Main", shape, paint, tris, lambda p: 0.024 * (weave(p) - 0.5), 130)

    def light(self, c, at_, reach):
        """Golden light, hottest at a point."""
        shine(c, HONEY)
        near = step(reach, 0.0, length(c.p - T(*at_)))
        c.glow = mix(hexa("b8560a").expand(len(c.p), 3), HONEY.expand(len(c.p), 3), step(0.0, 0.5, near))
        c.glow = mix(c.glow, SUN.expand(len(c.p), 3), step(0.55, 0.95, near + 0.15 * brush(c.p, 20)))

    def door(self, place, wide, high, frame=0.026, colour=IVORY, tris=150):
        """A pointed golden door between two gilded ribs, facing x of its place and standing on y = 0."""
        def outline(q):
            t = (q[:, 1] / high).clamp(0, 1)
            half = wide * (1 - t ** 2.2).clamp(min=0) ** 0.8 * (0.86 + 0.5 * t * (1 - t))
            return torch.stack([q[:, 2].abs() - half, -q[:, 1], q[:, 1] - high + 0.8 * q[:, 2].abs()], 1).amax(1) * 0.7

        def lit(c):
            q = place(c.p)
            shine(c, HONEY)
            low = step(high, 0.0, q[:, 1]) * step(wide * 1.3, 0.0, q[:, 2].abs())
            c.glow = mix(hexa("a8480a").expand(len(c.p), 3), HONEY.expand(len(c.p), 3), step(0.10, 0.45, low))
            c.glow = mix(c.glow, SUN.expand(len(c.p), 3), step(0.45, 0.85, low))
            trace = torch.maximum(bump(q[:, 2].abs() - wide * 0.45 * (1 - (q[:, 1] / high) ** 2), 0.005), bump(q[:, 2].abs() - (q[:, 1] - high * 0.52).abs() * 0.55, 0.004) * step(0.30, 0.25, ((q[:, 1] / high) - 0.55).abs()))
            c.glow = c.glow * (1 - 0.70 * trace)[:, None]
        self.m.part("Body", "Main", lambda p: smax(outline(place(p)), place(p)[:, 0].abs() - 0.018, 0.003), lit, 60, None, 120, 1.3)
        rim = lambda p: smax(smax(outline(place(p)) - frame, -outline(place(p)) - 0.002, 0.004), place(p)[:, 0].abs() - 0.034 + 0.4 * (outline(place(p)) - frame * 0.5).abs(), 0.004)

        def paint(c):
            q = place(c.p)
            painted(c, colour, WOOD * 0.7, hexa("fff4d2"), 0.5)
            c.albedo = c.albedo * (0.65 + 0.55 * noise(q * T(1, 0.25, 1), 40, 2))[:, None]
            over(c, bump(outline(q) - 0.004, 0.005), gilded)
        self.m.part("Body", "Main", rim, paint, tris, lambda p: 0.004 * noise(place(p) * T(1, 0.25, 1), 40, 2), 150)

    def leaves(self, spots, low=DEEP, colour=VIOLET, high=ORCHID, tris=300, node="Body", team=False, size=15):
        """Clouds of blossom or leaf, each (x, y, z, radius)."""
        heap = lambda p: torch.stack([ellipsoid(p, (x, y, z), (r, r * 0.66, r)) for x, y, z, r in spots], 1).amin(1)
        big = min(1.0, max(s[3] for s in spots) / 0.13)
        clumps = lambda p: cells(p, size * 0.75)[0]  # tufts big enough to be seen from afar
        cloud = lambda p: (heap(p) - 0.052 * big * (0.72 - clumps(p)).clamp(min=0)) * 0.62

        def paint(c):
            first, second, tone = cells(c.p, size)
            if team:
                painted(c, CLOTH, CLOTH * 0.45, CLOTH)
                c.albedo = c.albedo * (0.70 + 0.35 * tone)[:, None]
            else:
                painted(c, mix(colour.expand(len(c.p), 3), high.expand(len(c.p), 3), tone), low, high * 0.5 + 0.5)
            c.albedo = c.albedo * ((1.45 - 0.6 * first.clamp(max=0.75)) * (1.15 - 0.45 * step(0.35, 0.95, clumps(c.p))))[:, None]
        self.m.part(node, "Team" if team else "Main", cloud, paint, tris, lambda p: 0.034 * (0.6 - cells(p, size)[0]).clamp(min=0) + 0.010 * noise(p, 40, 2), 140)

    def tree(self, x, z, high, size, tris=170, lean=0.0):
        """A small tree in violet blossom."""
        self.roots([[(x, 0.01, z, 0.022 * size), (x + 0.02 * size + lean * 0.4, high * 0.45, z - 0.01, 0.014 * size), (x + lean, high * 0.85, z, 0.012 * size)],
                    [(x + 0.015 * size + lean * 0.4, high * 0.45, z, 0.012 * size), (x + lean + 0.05 * size, high * 0.85, z + 0.06 * size, 0.008 * size)],
                    [(x + 0.015 * size + lean * 0.4, high * 0.45, z, 0.012 * size), (x + lean - 0.02 * size, high * 0.85, z - 0.07 * size, 0.008 * size)]], 70, mossy=0.0)
        self.leaves([(x + lean, high, z, 0.075 * size), (x + lean + 0.045 * size, high - 0.022 * size, z + 0.060 * size, 0.055 * size), (x + lean - 0.020 * size, high - 0.020 * size, z - 0.070 * size, 0.056 * size), (x + lean + 0.030 * size, high + 0.030 * size, z - 0.015 * size, 0.050 * size)], tris=tris, size=22)

    def globe(self, centre, r, tris=170, node="Body"):
        """A ball of amber full of light, in a gilded ring."""
        def paint(c):
            q = (c.p - T(*centre)) / r
            shine(c, HONEY)
            swirl = noise(q * T(1, 0.6, 1), 3.2, 3)
            hot = step(0.95, 0.10, length(q[:, 1:] * T(1.0, 1.0) + T(0.15, 0)) + 0.5 * (swirl - 0.5))
            c.glow = mix(hexa("b8560a").expand(len(c.p), 3), HONEY.expand(len(c.p), 3), step(0.05, 0.45, hot + 0.6 * (swirl - 0.4)))
            c.glow = mix(c.glow, SUN.expand(len(c.p), 3), step(0.50, 0.95, hot))
            c.glow = mix(c.glow, T(1, 1, 1).expand(len(c.p), 3), step(0.17, 0.11, length(q - T(0.52, 0.66, 0.42) * 1.06)))
        self.m.part(node, "Main", lambda p: length(p - T(*centre)) - r, paint, tris, None, 120, 1.3)

    def spikes(self, items, tris=44, colour=IVORY):
        """Short thorns round the foot: (x, z, height, lean outwards)."""
        for n in range(0, len(items), 5):
            paths = []
            for x, z, high, lean in items[n:n + 5]:
                r = (x * x + z * z) ** 0.5
                ox, oz = x / r * lean, z / r * lean
                paths.append(spline([(x, 0.0, z, 0.026), (x + ox * 0.75, high * 0.5, z + oz * 0.75, 0.019), (x + ox * 0.7, high, z + oz * 0.7, 0.002)], 3))
            f = tubes(paths, 0.0008)
            self.m.part("Body", "Main", f, lambda c, h=max(i[2] for i in items): (painted(c, colour, WOOD * 0.6, hexa("fff4d2"), 0.5), setattr(c, "albedo", mix(c.albedo * 0.5, c.albedo, step(0.02, h * 0.6, c.p[:, 1])))), tris * len(paths))

    def pennant(self, place, wide, long):
        """A leaf-shaped banner in the team's colour with the elves' sign."""
        cut = lambda q: torch.stack([q[:, 2].abs() - wide * (1 - 0.55 * (-q[:, 1] / long).clamp(0, 1) ** 2), q[:, 1] - 0.35 * q[:, 2].abs(), (-q[:, 1] + 1.1 * q[:, 2].abs() - long) * 0.7], 1).amax(1)

        def paint(c):
            q = place(c.p)
            painted(c, CLOTH, CLOTH * 0.6, CLOTH)
            c.albedo = c.albedo * (0.82 + 0.28 * noise(c.p, 12, 2) - 0.35 * step(-0.012, -0.009, cut(q)))[:, None]
        self.m.part("Body", "Team", lambda p: smax(cut(place(p)), place(p)[:, 0].abs() - 0.008, 0.002), paint, 90)
        w = wide
        sign = tubes([[(0.010, -0.30 * long, 0, 0.007), (0.010, -0.72 * long, 0, 0.003)]] + [spline([(0.010, -0.62 * long, 0, 0.004), (0.010, -0.45 * long, s * w * 0.40, 0.007), (0.010, -0.24 * long, s * w * 0.52, 0.002)], 4) for s in (1, -1)], 0.002)
        self.m.part("Body", "Main", lambda p: sign(place(p)), gilded, 110, None, 160)


@sculpture
def elf_elderheart(m):
    """A cathedral of horns: two tall ones side by side over a golden door, lower ones fanning out."""
    k = Hall(m, 4.0, 0.470)
    k.earth(wreath=0.034)
    k.mound([((-0.040, 0.060, 0), (0.220, 0.280, 0.230)), ((-0.050, 0.030, 0.230), (0.160, 0.170, 0.160)), ((-0.050, 0.030, -0.230), (0.160, 0.170, 0.160))], 420, IVORY * 0.75, dark=0.45)
    ivory = hexa("efe6cc")
    for s in (1, -1):
        # The two great spires, curved towards each other
        k.horn([(0.040, 0.020, s * 0.250, 0.052), (0.045, 0.260, s * 0.190, 0.066), (0.030, 0.560, s * 0.120, 0.056), (0.010, 0.840, s * 0.066, 0.030), (0.0, 1.030, s * 0.046, 0.002)], ivory, IVORY * 0.85, TEAL, 260, flat=(0, 0.2, 1))
        k.horn([(-0.080, 0.050, s * 0.190, 0.050), (-0.090, 0.330, s * 0.150, 0.052), (-0.080, 0.600, s * 0.100, 0.032), (-0.070, 0.780, s * 0.070, 0.002)], ivory, IVORY * 0.8, None, 140)
        # Lower horns, each further out
        for x, z, high, r, out in ((0.060, 0.245, 0.520, 0.040, 0.030), (0.060, 0.330, 0.380, 0.034, 0.045), (0.050, 0.400, 0.255, 0.028, 0.045)):
            k.horn([(x + 0.030, 0.120, s * (z - 0.050), r), (x + 0.020, 0.120 + 0.45 * (high - 0.12), s * (z - 0.005), r * 0.85), (x, high, s * (z + out * 0.4), 0.002)], ivory, IVORY * 0.85, TEAL if z < 0.35 else None, 110, flat=(0, 0.2, 1))
        # Arches at the sides, with cool light behind them
        for x, r in ((0.190, 0.030), (0.130, 0.024)):
            k.horn([(x + 0.050, 0.010, s * 0.105, r), (x + 0.030, 0.170, s * 0.150, r), (x, 0.215, s * 0.245, r), (x - 0.020, 0.150, s * 0.360, r * 0.9), (x - 0.040, 0.010, s * 0.430, r * 0.5)], ivory, IVORY * 0.8, None, 150)
        m.part("Body", "Main", lambda p, s=s: smax(ellipsoid(p, (0.080, 0.060, s * 0.250), (0.055, 0.135, 0.110)), -p[:, 1], 0.01), lambda c: (painted(c, TEAL * 0.6, hexa("0c2a2c"), TEAL), setattr(c, "glow", TEAL * (0.45 * noise(c.p * T(1, 0.3, 1), 20, 2))[:, None])), 110)
        k.frond("Body", (0.150, 0.215, s * 0.170), (0.020, 0.330, s * 0.360), 0.090, CLOTH, (0.6, 0.8, s * 0.1), 90, 0.0, -1.5, 0.010)
        k.frond("Body", (-0.110, 0.240, s * 0.140), (-0.240, 0.060, s * 0.300), 0.130, CLOTH, (-0.7, 0.6, s * 0.4), 100, -0.4, -1.5, 0.010)
        k.frond("Body", (-0.180, 0.260, s * 0.040), (-0.330, 0.040, s * 0.100), 0.110, CLOTH, (-0.7, 0.6, 0), 90, -0.4, -1.5, 0.010)
    # Front: a tall leaf of an arch round the door
    from_ = lambda p: turned(p, (0.270, 0.020, 0))
    k.door(from_, 0.070, 0.300, 0.030, ivory, 200)
    k.horn([(0.235, 0.300, 0, 0.046), (0.200, 0.420, 0, 0.034), (0.150, 0.560, 0, 0.002)], ivory, ivory, TEAL, 120)
    m.part("Body", "Main", lambda p: ellipsoid(p, (0.268, 0.355, 0), (0.016, 0.040, 0.018)), lambda c: shine(c, hexa("8fe8ff")), 44)
    for x, z, high, size, lean in ((-0.270, -0.290, 0.440, 1.35, 0.0), (-0.300, 0.290, 0.350, 1.05, 0.0), (0.190, -0.390, 0.190, 0.62, 0.0), (0.190, 0.395, 0.170, 0.58, 0.0)):
        k.tree(x, z, high, size, 200 if size > 1 else 110, lean)
    k.spikes([(0.330, s * 0.150, 0.090, 0.03) for s in (1, -1)] + [(0.290, s * 0.270, 0.100, 0.03) for s in (1, -1)])


@sculpture
def elf_nectar_well(m):
    """A twisted tree with amber globes caught in its roots, under a roof of violet blossom."""
    k = Hall(m, 3.0, 0.460)
    k.earth(wreath=0.060)
    k.mound([((-0.040, 0.060, 0), (0.200, 0.200, 0.210)), ((-0.050, 0.300, 0), (0.120, 0.280, 0.130))], 340)
    around = []
    for n in range(11):
        a = 2 * pi * n / 11 + 0.25
        if abs(sin(a / 2)) < 0.22:
            continue
        around.append([(-0.030 + 0.07 * cos(a), 0.420, 0.07 * sin(a), 0.036), (0.180 * cos(a + 0.3), 0.250, 0.180 * sin(a + 0.3), 0.036), (0.320 * cos(a + 0.45), 0.110, 0.320 * sin(a + 0.45), 0.028), (0.430 * cos(a + 0.5), 0.015, 0.430 * sin(a + 0.5), 0.010)])
    k.roots(around, 900)
    for centre, r in (((0.235, 0.130, 0.045), 0.092), ((0.110, 0.385, -0.030), 0.094), ((0.105, 0.265, 0.205), 0.064), ((0.150, 0.110, -0.220), 0.062), ((-0.170, 0.260, -0.150), 0.070)):
        k.globe(centre, r)
        x, y, z = centre
        out = T(x, 0.02, z) / length(T(x, 0.02, z))
        side = T(-float(out[2]), 0, float(out[0]))
        ring = [tuple((T(x, y, z) + out * r * 0.42 + side * r * 1.00 * cos(t) + T(0, r * 1.00 * sin(t), 0)).tolist()) + (0.015 + 0.005 * sin(3 * t),) for t in (2 * pi * n / 12 for n in range(13))]
        k.roots([ring], 130, colour=GOLD * 0.75, mossy=0.3)
    # Branches, the blossom and hanging leaves
    k.roots([[(-0.040, 0.420, 0, 0.060), (-0.050 + 0.10 * cos(a), 0.530, 0.12 * sin(a), 0.034), (0.250 * cos(a), 0.590, 0.270 * sin(a), 0.012)] for a in (0.3, 1.4, 2.5, 3.6, 4.7, 5.7)], 330)
    crown = [(0.0, 0.690, 0.0, 0.170), (0.170, 0.620, 0.110, 0.130), (0.170, 0.615, -0.130, 0.130), (-0.010, 0.620, 0.250, 0.130), (-0.010, 0.615, -0.260, 0.125), (-0.190, 0.630, 0.120, 0.140), (-0.190, 0.620, -0.130, 0.130), (0.090, 0.570, 0.300, 0.085), (0.080, 0.565, -0.330, 0.085)]
    k.leaves(crown, tris=2200)
    for n, (x, y, z, r) in enumerate(crown[1:7]):  # leaves in the team's colour under the blossom
        a = torch.atan2(torch.tensor(z), torch.tensor(x)).item()
        k.frond("Body", (x * 0.75, y - 0.040, z * 0.75), (x * 0.75 + 0.170 * cos(a), y - 0.200, z * 0.75 + 0.170 * sin(a)), 0.090, CLOTH, (cos(a), 0.8, sin(a)), 80, -0.6, -1.5, 0.010)
    for s in (1, -1):
        k.frond("Body", (0.120, 0.225, s * 0.090), (0.330, 0.050, s * 0.170), 0.060, CLOTH, (0.6, 0.8, 0), 70, -0.5, -1.5, 0.010)
    k.frond("Body", (-0.130, 0.330, 0), (-0.340, 0.050, 0), 0.120, CLOTH, (-0.8, 0.6, 0), 90, -0.4, -1.5, 0.010)
    k.tree(0.060, 0.395, 0.120, 0.45, 90)
    k.tree(-0.340, -0.270, 0.150, 0.55, 90)
    k.spikes([(0.330, -0.230, 0.120, 0.03), (0.100, -0.400, 0.150, 0.02), (-0.330, 0.230, 0.140, 0.03), (0.330, 0.240, 0.100, 0.03)])


@sculpture
def elf_thorn_sanctuary(m):
    """A hall of giant thorns that lean together like sails, a green banner between them."""
    k = Hall(m, 3.0, 0.460)
    k.earth()
    k.mound([((-0.040, 0.030, 0), (0.270, 0.240, 0.330))], 360)
    pale = hexa("dcc49a")
    # Sails: all sweep towards -z at the top, the tallest in the middle
    for x, z, high, r, sweep, inlay in ((0.120, 0.330, 0.460, 0.044, 0.130, None), (0.130, 0.215, 0.620, 0.054, 0.160, None), (0.120, 0.080, 0.900, 0.064, 0.120, None), (0.060, -0.070, 0.800, 0.058, 0.020, None), (0.110, -0.215, 0.520, 0.048, -0.050, None), (0.080, -0.330, 0.330, 0.040, -0.050, None),
                                        (-0.180, 0.260, 0.480, 0.050, 0.130, None), (-0.200, 0.100, 0.660, 0.056, 0.120, None), (-0.200, -0.080, 0.600, 0.054, 0.040, None), (-0.170, -0.260, 0.420, 0.046, -0.040, None)):
        k.horn([(x * 1.35, 0.0, z * 1.18, r * 0.8), (x * 1.20, high * 0.26, z * 1.10, r * 1.15), (x * 0.70, high * 0.58, z * 0.78 - sweep * 0.25, r), (x * 0.45, high * 0.84, z * 0.62 - sweep * 0.45, r * 0.55), (x * 0.40, high, z * 0.60 - sweep * 0.30, 0.002)], pale, WOOD, inlay, 170, flat=(1, 0.3, 0))
    # Ribs of the roof between them
    k.roots([[(0.280, 0.010, s * 0.135, 0.026), (0.250, 0.190, s * 0.120, 0.026), (0.190, 0.330, s * 0.030, 0.020), (0.120, 0.420, 0, 0.010)] for s in (1, -1)] + [[(0.200, 0.010, s * 0.360, 0.024), (0.190, 0.140, s * 0.320, 0.024), (0.130, 0.240, s * 0.190, 0.016), (0.080, 0.300, s * 0.080, 0.008)] for s in (1, -1)], 360)
    k.door(lambda p: turned(p, (0.275, 0.018, 0)), 0.085, 0.255, 0.028, pale, 180)
    for s in (1, -1):
        k.door(lambda p, s=s: turned(p, (0.225, 0.018, s * 0.215), ry=-s * 28), 0.034, 0.140, 0.018, pale, 110)
    k.pennant(lambda p: turned(turned(p, (0.150, 0.390, -0.195), ry=8), (0, 0, 0), rz=15), 0.066, 0.230)
    k.pennant(lambda p: turned(turned(p, (0.180, 0.380, 0.210), ry=-14), (0, 0, 0), rz=17), 0.046, 0.160)
    for z, long in ((0.170, 0.30), (0.0, 0.34), (-0.170, 0.30)):
        k.frond("Body", (-0.150, 0.300, z), (-0.390, 0.040, z * 1.4), 0.125, CLOTH, (-0.7, 0.6, 0), 100, -0.4, -1.5, 0.011)
    k.tree(-0.330, -0.260, 0.330, 0.85, 150)
    k.tree(0.240, 0.355, 0.110, 0.50, 90)
    k.tree(0.280, -0.330, 0.090, 0.42, 80)
    k.spikes([(0.370, 0.190, 0.090, 0.03), (0.360, -0.190, 0.100, 0.03), (0.020, 0.420, 0.170, 0.02), (0.020, -0.420, 0.180, 0.02), (-0.340, 0.230, 0.140, 0.02)], colour=pale)


@sculpture
def elf_spore_enclave(m):
    """A low dome of woven roots with glowing violet mushrooms on top."""
    k = Hall(m, 3.0, 0.460)
    k.earth()
    k.mound([((-0.020, 0.020, 0), (0.330, 0.300, 0.370))], 420)
    woven = []
    for n in range(14):
        a = 2 * pi * n / 14 + 0.22
        turn = 0.7 if n % 2 else -0.7
        if min(abs(a), abs(a - 2 * pi)) < 0.35:
            continue
        woven.append([(0.400 * cos(a), 0.010, 0.425 * sin(a), 0.026), (0.340 * cos(a + turn * 0.3), 0.180, 0.370 * sin(a + turn * 0.3), 0.027), (0.200 * cos(a + turn * 0.6), 0.310, 0.215 * sin(a + turn * 0.6), 0.022), (0.060 * cos(a + turn), 0.360, 0.060 * sin(a + turn), 0.012)])
    k.roots(woven, 900)
    k.stalk("Body", (-0.020, 0.300, 0), (-0.020, 0.560, 0), 0.075, 0.060, 130)
    k.dome("Body", lambda p: turned(p, (-0.020, 0.560, 0), rz=-3), 0.260, 0.190, tris=560, spots=8)
    for x, z, foot, y, r, high, seed in ((0.010, 0.290, 0.180, 0.420, 0.135, 0.095, 1.5), (-0.030, -0.295, 0.180, 0.390, 0.130, 0.090, 3.0), (-0.270, 0.130, 0.180, 0.345, 0.095, 0.070, 4.0)):
        k.stalk("Body", (x * 0.85, foot, z * 0.85), (x, y, z), 0.036, 0.026, 80)
        k.dome("Body", lambda p, c=(x, y, z), t=z: turned(p, c, rx=14 * (1 if t > 0 else -1)), r, high, tris=260, spots=7, seed=seed)
    # Horned hoods over the doors
    k.door(lambda p: turned(p, (0.325, 0.018, 0)), 0.078, 0.215, 0.026, hexa("c9a86c"), 180)
    for s in (1, -1):
        k.door(lambda p, s=s: turned(p, (0.270, 0.018, s * 0.215), ry=-s * 36), 0.048, 0.150, 0.020, hexa("c9a86c"), 130)
        k.horn([(0.300, 0.190, s * 0.090, 0.030), (0.240, 0.300, s * 0.110, 0.026), (0.210, 0.420, s * 0.130, 0.002)], hexa("c9a86c"), WOOD, None, 80)
        k.horn([(0.200, 0.200, s * 0.250, 0.028), (0.160, 0.290, s * 0.290, 0.022), (0.170, 0.370, s * 0.330, 0.002)], hexa("c9a86c"), WOOD, None, 80)
        k.frond("Body", (0.180, 0.325, s * 0.040), (0.300, 0.170, s * 0.160), 0.062, CLOTH, (0.7, 0.7, s * 0.2), 80, -0.5, -1.5, 0.011)
        k.frond("Body", (-0.050, 0.330, s * 0.080), (-0.080, 0.120, s * 0.370), 0.120, CLOTH, (0, 0.8, s * 0.7), 100, -0.5, -1.5, 0.011)
        k.frond("Body", (-0.170, 0.310, s * 0.050), (-0.360, 0.080, s * 0.170), 0.110, CLOTH, (-0.7, 0.7, s * 0.2), 100, -0.5, -1.5, 0.011)
    k.spikes([(0.400, s * 0.130, 0.110, 0.02) for s in (1, -1)] + [(0.300, s * 0.330, 0.130, 0.03) for s in (1, -1)] + [(0.080, s * 0.425, 0.160, 0.0) for s in (1, -1)] + [(-0.250, s * 0.350, 0.150, 0.02) for s in (1, -1)] + [(-0.410, 0.030, 0.150, 0.0)], colour=hexa("c9a86c"))
    for x, z in ((0.375, 0.215), (0.375, -0.215), (0.190, 0.400), (0.180, -0.405)):  # flowers on the ground
        for n in range(4):
            a = 2 * pi * n / 4 + x * 9
            k.frond("Body", (x, 0.030, z), (x + 0.036 * cos(a), 0.090, z + 0.036 * sin(a)), 0.020, ORCHID, (-cos(a), 0.6, -sin(a)), 24, 0, 0, 0.006, PALE)
        m.part("Body", "Main", lambda p, x=x, z=z: length(p - T(x, 0.055, z)) - 0.013, lambda c: shine(c, PALE), 20)


@sculpture
def elf_briar_cathedral(m):
    """A closed mountain of bark plates that overlap like scales, with tall golden doors."""
    k = Hall(m, 3.0, 0.460)
    k.earth()
    k.mound([((-0.030, 0.020, 0), (0.310, 0.380, 0.340)), ((-0.030, 0.200, 0), (0.190, 0.420, 0.200))], 380, ASH, 0.08, 0.45)
    grain = hexa("d6c6b4")
    # Plates in rings, each hung over the one below
    for ring, (count, r0, y0, r1, y1, wide, shift) in enumerate(((11, 0.300, 0.290, 0.415, 0.010, 0.135, 0.29), (9, 0.215, 0.440, 0.345, 0.170, 0.135, 0.0), (7, 0.130, 0.590, 0.250, 0.320, 0.125, 0.45), (5, 0.040, 0.740, 0.150, 0.480, 0.110, 0.0))):
        for n in range(count):
            a = 2 * pi * n / count + shift
            near = min(abs(a), abs(a - 2 * pi), abs(a + 2 * pi))
            if (ring == 0 and (near < 0.34 or 0.55 < near < 1.05)) or (ring == 1 and near < 0.30):
                continue
            root, tip = (-0.030 + r1 * cos(a), y1, r1 * sin(a)), (-0.030 + r0 * cos(a), y0 + 0.030, r0 * sin(a))
            colour = CLOTH if (ring == 1 and n % 3 == 1) or (ring == 0 and near > 1.2 and n % 2) or (ring == 2 and n in (2, 5)) else ASH * (1.0 + 0.10 * ((n * 7 + ring) % 3 - 1))
            k.frond("Body", root, tip, wide, colour, (cos(a), 0.45, sin(a)), 80, -0.5, -1.7, 0.015, *(() if colour is CLOTH else (grain,)), tip_=0.80)
    k.horn([(-0.030, 0.560, 0, 0.100), (-0.030, 0.720, 0, 0.066), (-0.040, 0.860, 0.010, 0.002)], grain, ASH, None, 160)
    # Buttresses with thorns standing off them
    for a, r, high in ((0.95, 0.36, 0.440), (-0.95, 0.36, 0.440), (2.0, 0.36, 0.420), (-2.0, 0.36, 0.420), (3.1, 0.35, 0.460)):
        c_, s_ = cos(a), sin(a)
        k.horn([(-0.030 + r * 1.12 * c_, 0.0, r * 1.12 * s_, 0.032), (-0.030 + r * 0.92 * c_, high * 0.50, r * 0.92 * s_, 0.036), (-0.030 + r * 0.70 * c_, high * 0.88, r * 0.70 * s_, 0.026), (-0.030 + r * 0.76 * c_, high * 1.20, r * 0.76 * s_, 0.002)], grain, ASH * 0.8, None, 110)
    # Nested pointed arches over the doors
    k.door(lambda p: turned(p, (0.345, 0.018, 0)), 0.088, 0.330, 0.034, grain, 220)
    for n, (x, wide, high) in enumerate(((0.300, 0.150, 0.440), (0.245, 0.185, 0.560))):
        k.horn([(x + 0.030, 0.0, wide, 0.030), (x + 0.020, high * 0.45, wide * 0.92, 0.032), (x, high * 0.80, wide * 0.42, 0.028), (x - 0.010, high, 0, 0.018)], grain, ASH, None, 130)
        k.horn([(x + 0.030, 0.0, -wide, 0.030), (x + 0.020, high * 0.45, -wide * 0.92, 0.032), (x, high * 0.80, -wide * 0.42, 0.028), (x - 0.010, high, 0, 0.018)], grain, ASH, None, 130)
    for s in (1, -1):
        k.door(lambda p, s=s: turned(p, (0.268, 0.018, s * 0.262), ry=-s * 30), 0.054, 0.165, 0.026, grain, 130)
    k.spikes([(0.395, s * 0.165, 0.120, 0.02) for s in (1, -1)] + [(0.240, s * 0.375, 0.140, 0.02) for s in (1, -1)] + [(-0.020, s * 0.435, 0.150, 0.0) for s in (1, -1)] + [(-0.320, s * 0.300, 0.150, 0.02) for s in (1, -1)], colour=grain)
    k.tree(-0.290, -0.330, 0.170, 0.55, 90)
    k.tree(0.110, 0.415, 0.090, 0.36, 80)


@sculpture
def elf_colossus_grove(m):
    """A great old tree with a golden seed alight in its crown and roots that spread as arches."""
    k = Hall(m, 3.95, 0.465)
    k.earth(wreath=0.056)
    k.roots([[(0.0, 0.010, 0, 0.140), (-0.010, 0.200, 0, 0.105), (0.0, 0.400, 0, 0.090), (0.010, 0.520, 0, 0.085)]] + [[(0.075 * cos(a), 0.130, 0.075 * sin(a), 0.050), (0.075 * cos(a + 0.5), 0.300, 0.075 * sin(a + 0.5), 0.040), (0.070 * cos(a + 1.0), 0.480, 0.070 * sin(a + 1.0), 0.036)] for a in (2 * pi * n / 6 for n in range(6))], 640, k=0.03, mossy=0.3)
    # Roots: out and down, some with a gap beneath them
    arches = []
    for n in range(10):
        a = 2 * pi * n / 10 + 0.31
        arch = n % 2 == 0
        arches.append([(0.060 * cos(a), 0.230, 0.060 * sin(a), 0.052), (0.180 * cos(a + 0.12), 0.165 if arch else 0.095, 0.180 * sin(a + 0.12), 0.040), (0.310 * cos(a + 0.05), 0.110 if arch else 0.045, 0.310 * sin(a + 0.05), 0.030), (0.420 * cos(a + 0.18), 0.010, 0.420 * sin(a + 0.18), 0.018)])
        if arch:
            arches.append([(0.290 * cos(a + 0.05), 0.110, 0.290 * sin(a + 0.05), 0.022), (0.350 * cos(a - 0.12), 0.060, 0.350 * sin(a - 0.12), 0.018), (0.400 * cos(a - 0.20), 0.010, 0.400 * sin(a - 0.20), 0.012)])
    k.roots(arches, 1300, mossy=0.45)
    # Light under the roots and in the trunk
    for a, r in ((0.0, 0.175), (0.72, 0.200), (-0.62, 0.200), (2.2, 0.190), (3.5, 0.190)):
        spot = (r * cos(a), 0.045, r * sin(a))
        m.part("Body", "Main", lambda p, c=spot: ellipsoid(p, c, (0.050, 0.055, 0.050)), lambda c, s=spot: k.light(c, (s[0], 0.03, s[2]), 0.075), 60)
    k.door(lambda p: turned(p, (0.120, 0.170, 0.0), rz=6), 0.028, 0.150, 0.016, IVORY, 100)
    # Branches cradling the seed
    k.roots([[(0.050 * cos(a), 0.470, 0.050 * sin(a), 0.050), (0.120 * cos(a), 0.600, 0.120 * sin(a), 0.036), (0.230 * cos(a), 0.690, 0.230 * sin(a), 0.024), (0.340 * cos(a), 0.740, 0.340 * sin(a), 0.010)] for a in (0.75, 1.9, 2.9, 3.9, 5.2)], 560, mossy=0.3)
    seed = (0.090, 0.650, 0.0)
    k.globe(seed, 0.088, 220)
    for a in (0.9, -0.9, 2.6, -2.6):
        k.horn([(0.050 + 0.030 * cos(a), 0.520, 0.045 * sin(a), 0.024), (seed[0] + 0.098 * cos(a), 0.640, 0.098 * sin(a), 0.018), (seed[0] + 0.030 * cos(a), 0.765, 0.030 * sin(a), 0.002)], GOLD, WOOD, None, 80)
    # A wide canopy with an opening in front of the seed
    leaf, dark, bright = hexa("4f8f24"), hexa("16300f"), hexa("a9cf3e")
    k.leaves([(-0.060, 0.900, 0.0, 0.170), (-0.200, 0.840, 0.110, 0.150), (-0.200, 0.835, -0.120, 0.150), (0.080, 0.870, 0.150, 0.130), (0.080, 0.865, -0.150, 0.130), (-0.320, 0.770, 0.0, 0.120), (0.0, 0.800, 0.330, 0.110), (0.0, 0.795, -0.330, 0.110)], dark, leaf, bright, 2000, size=17)
    k.leaves([(0.190, 0.800, 0.240, 0.110), (0.190, 0.795, -0.240, 0.110), (-0.130, 0.780, 0.270, 0.125), (-0.130, 0.775, -0.280, 0.125), (0.060, 0.950, 0.0, 0.105), (-0.260, 0.900, 0.0, 0.105)], dark, leaf * 0.9, bright, 1400, size=17)
    for n in range(14):  # long leaves of the team's colour hang from its rim
        a, y = 2 * pi * (n + 0.5) / 14, 0.800 - 0.03 * (n % 2)
        if cos(a) > 0.80:
            continue  # the seed shows through here
        k.frond("Body", (0.270 * cos(a) - 0.03, y, 0.300 * sin(a)), (0.400 * cos(a) - 0.03, y - 0.190, 0.420 * sin(a)), 0.105, CLOTH, (cos(a), 0.8, sin(a)), 80, -0.6, -1.5, 0.012)
    vines = [spline([(x, 0.760, z, 0.006), (x * 1.02, 0.660, z * 1.02, 0.007), (x, 0.660 - long, z, 0.002)], 3) for x, z, long in ((0.200, 0.270, 0.10), (0.170, -0.290, 0.12), (-0.120, 0.330, 0.14), (-0.140, -0.330, 0.10), (-0.330, 0.060, 0.12), (0.260, 0.200, 0.06))]
    m.part("Body", "Main", tubes(vines, 0.002), lambda c: painted(c, leaf, dark, bright), 170, None, 150)
    k.spikes([(0.400, s * 0.140, 0.140, 0.02) for s in (1, -1)] + [(0.300, s * 0.310, 0.170, 0.02) for s in (1, -1)] + [(0.080, s * 0.425, 0.150, 0.0) for s in (1, -1)] + [(-0.250, s * 0.350, 0.160, 0.02) for s in (1, -1)] + [(-0.420, 0.040, 0.140, 0.0)], 40)


@sculpture
def elf_genesis_bloom(m):
    """A great globe of glass, green life inside it, held by curling golden vines."""
    k = Hall(m, 3.0, 0.460)
    k.earth(wreath=0.042)
    middle, r = (0.0, 0.470, 0.0), 0.285

    def glass(c):
        q = (c.p - T(*middle)) / r
        shine(c, TEAL)
        up = q[:, 1]
        side = torch.atan2(q[:, 2], q[:, 0])
        c.glow = mix(hexa("7fd92e").expand(len(c.p), 3) * 0.85, hexa("1b6f9c").expand(len(c.p), 3) * 0.75, step(-0.65, 0.35, up + 0.35 * (noise(q, 2.5, 2) - 0.5)))
        # A plant inside: stems that rise from the bottom and split into leaves
        stem = torch.zeros(len(c.p))
        for n in range(5):
            a = 2 * pi * n / 5
            for d, lean in ((0.0, 0.5), (0.35, -0.5)):
                off = torch.remainder(side - a - d - lean * (up + 0.7).clamp(min=0) ** 1.6 + pi, 2 * pi) - pi
                wide = 0.05 + 0.20 * bump(up - 0.05 - 0.25 * (d > 0), 0.18)
                stem = torch.maximum(stem, step(wide, wide * 0.55, off.abs()) * step(0.60, 0.35, up))
        c.glow = mix(c.glow, hexa("c9ff6a").expand(len(c.p), 3), stem * 0.75)
        c.glow = mix(c.glow, hexa("fff6b0").expand(len(c.p), 3), step(-0.50, -0.95, up) * 0.9)
        c.glow = c.glow + hexa("bfeaff") * (0.35 * step(0.5, 0.98, up) + 0.25 * bump(noise(q, 5, 2) - 0.5, 0.025))[:, None]
        c.glow = mix(c.glow, T(1, 1, 1).expand(len(c.p), 3), step(0.20, 0.10, length(q - T(0.50, 0.74, 0.45)))).clamp(0, 1)
        c.rough = torch.full((len(c.p),), 0.08)
    m.part("Body", "Main", lambda p: length(p - T(*middle)) - r, glass, 620, None, 130, 1.3)
    # The nest: thick roots from the ground that spread to hold it, then curl up round it
    k.roots([[(0.0, 0.020, 0, 0.110), (0.0, 0.130, 0, 0.090), (0.0, 0.200, 0, 0.100)]], 160)
    gold = hexa("c99a3a")
    holds = []
    for n in range(9):
        a = 2 * pi * n / 9 + 0.2
        turn = 0.8 if n % 2 else 0.35
        holds.append([(0.060 * cos(a), 0.100, 0.060 * sin(a), 0.036), (0.200 * cos(a + 0.2), 0.215, 0.200 * sin(a + 0.2), 0.032), (0.322 * cos(a + turn * 0.7), 0.400, 0.322 * sin(a + turn * 0.7), 0.024), (0.300 * cos(a + turn), 0.590, 0.300 * sin(a + turn), 0.016),
                      ((0.235 if n % 2 else 0.370) * cos(a + turn * 1.3), 0.720, (0.235 if n % 2 else 0.370) * sin(a + turn * 1.3), 0.002)])
    k.roots(holds, 1100, colour=gold, mossy=0.15, k=0.012)
    curls = []
    for n in range(6):
        a = 2 * pi * n / 6 + 0.55
        x = lambda rr, t: (rr * cos(a + t), rr * sin(a + t))
        pts = [(0.250, 0.230, 0.0, 0.017), (0.360, 0.340, 0.10, 0.013), (0.405, 0.470, 0.22, 0.010), (0.385, 0.560, 0.34, 0.008), (0.345, 0.545, 0.38, 0.006), (0.355, 0.500, 0.34, 0.002)]
        curls.append([(x(rr, t)[0], y, x(rr, t)[1], w) for rr, y, t, w in pts])
    k.roots(curls, 420, colour=gold, mossy=0.0, k=0.004)
    k.roots([[(0.070 * cos(a), 0.140, 0.070 * sin(a), 0.040), (0.220 * cos(a + 0.2), 0.125, 0.220 * sin(a + 0.2), 0.030), (0.340 * cos(a + 0.1), 0.060, 0.340 * sin(a + 0.1), 0.022), (0.425 * cos(a + 0.25), 0.010, 0.425 * sin(a + 0.25), 0.012)] for a in (2 * pi * n / 8 for n in range(8))], 800)
    for n in range(8):  # big leaves of the team's colour under the globe
        a = 2 * pi * n / 8 + 0.35
        k.frond("Body", (0.120 * cos(a), 0.165, 0.120 * sin(a)), (0.375 * cos(a), 0.230 - 0.06 * (n % 2), 0.375 * sin(a)), 0.105, CLOTH, (-cos(a) * 0.4, 1, -sin(a) * 0.4), 90, 0.9, 1.2, 0.011)
    m.part("Body", "Main", lambda p: ellipsoid(p, (0.105, 0.150, 0), (0.050, 0.075, 0.050)), lambda c: k.light(c, (0.155, 0.140, 0), 0.080), 80)
    k.tree(0.260, 0.310, 0.120, 0.50, 100)
    k.tree(0.290, -0.290, 0.100, 0.45, 90)
    k.tree(-0.350, -0.190, 0.170, 0.60, 110)
    k.tree(-0.300, 0.290, 0.110, 0.45, 90)


@sculpture
def elf_thornspire(m):
    """A twisted trunk with an amber hollow, crowned by a fan of long thorns."""
    k = Hall(m, 2.15, 0.410)
    k.earth(0.026)
    twist = [[(0.075 * cos(a), 0.020, 0.075 * sin(a), 0.050), (0.055 * cos(a + 0.8), 0.260, 0.055 * sin(a + 0.8), 0.044), (0.050 * cos(a + 1.6), 0.500, 0.050 * sin(a + 1.6), 0.042), (0.080 * cos(a + 2.2), 0.680, 0.080 * sin(a + 2.2), 0.030)] for a in (2 * pi * n / 5 for n in range(5))]
    k.roots([[(0, 0.010, 0, 0.110), (0, 0.300, 0, 0.070), (0, 0.660, 0, 0.070)]] + twist, 760, k=0.012, mossy=0.35)
    k.roots([[(0.070 * cos(a), 0.170, 0.070 * sin(a), 0.044), (0.180 * cos(a + 0.1), 0.090, 0.180 * sin(a + 0.1), 0.034), (0.280 * cos(a), 0.045, 0.280 * sin(a), 0.024), (0.375 * cos(a + 0.15), 0.008, 0.375 * sin(a + 0.15), 0.010)] for a in (0.65, 1.7, 2.7, 3.6, 4.6, 5.6)], 620)
    k.door(lambda p: turned(p, (0.135, 0.030, 0), rz=8), 0.050, 0.250, 0.022, GOLD, 150)
    for n in range(6):  # none before the door
        a = 0.95 + (2 * pi - 1.90) * n / 5
        k.frond("Body", (0.080 * cos(a), 0.240, 0.080 * sin(a)), (0.280 * cos(a), 0.060, 0.280 * sin(a)), 0.086, CLOTH, (cos(a), 1.0, sin(a)), 80, -0.8, -1.5, 0.011)
    k.spikes([(0.300 * cos(a), 0.300 * sin(a), 0.180, 0.03) for a in (0.95, 2.2, 3.15, 4.1, 5.35)], colour=hexa("b8d468"))
    # The fan: seven spikes upwards and two horns to the sides
    m.node("Turret", (0, 0.660, 0))
    k.roots([[(0, 0.640, 0, 0.085), (0.0, 0.740, 0, 0.080), (0, 0.800, 0, 0.040)], [(0, 0.720, 0, 0.060), (0, 0.730, 0.150, 0.040)], [(0, 0.720, 0, 0.060), (0, 0.730, -0.150, 0.040)]], 300, "Turret", mossy=0.3)
    pale = hexa("eddcb4")
    for angle, long, r in ((0, 0.500, 0.036), (17, 0.480, 0.034), (-17, 0.480, 0.034), (35, 0.440, 0.034), (-35, 0.440, 0.034), (54, 0.400, 0.032), (-54, 0.400, 0.032)):
        a = angle * pi / 180
        way = (0.10, cos(a), sin(a))
        k.horn([(0.02 + 0.050 * way[0], 0.720 + 0.05 * way[1], 0.070 * way[2] * 1.5, r * 0.8), (0.03 + way[0] * long * 0.4, 0.720 + way[1] * long * 0.40, way[2] * long * 0.45, r), (0.03 + way[0] * long, 0.720 + way[1] * long, way[2] * long, 0.002)], pale, WOOD, LIME * 0.8 if abs(angle) in (17, 54) else None, 110, "Turret")
    for s in (1, -1):
        k.horn([(0.0, 0.725, s * 0.080, 0.050), (0.010, 0.715, s * 0.240, 0.044), (0.020, 0.800, s * 0.380, 0.030), (0.020, 0.950, s * 0.440, 0.002)], pale, WOOD, None, 130, "Turret")
        k.horn([(-0.060, 0.720, s * 0.040, 0.036), (-0.160, 0.850, s * 0.110, 0.026), (-0.190, 1.020, s * 0.150, 0.002)], pale, WOOD, None, 90, "Turret")
        k.frond("Turret", (0.060, 0.700, s * 0.030), (0.110, 0.850, s * 0.190), 0.052, CLOTH, (1, 0.3, 0), 70, -0.4, -2.0, 0.010)
        k.frond("Turret", (-0.060, 0.690, s * 0.030), (-0.130, 0.840, s * 0.200), 0.060, CLOTH, (-1, 0.3, 0), 70, -0.4, -2.0, 0.010)
    m.part("Turret", "Main", lambda p: ellipsoid(p, (0.075, 0.800, 0), (0.034, 0.080, 0.036)), lambda c: (shine(c, LIME), over(c, step(0.06, 0.01, length((c.p - T(0.105, 0.790, 0)) * T(1, 0.6, 1))), shine, hexa("fbffd0"))), 100, density=1.4)
    k.horn([(0.110, 0.700, 0.030, 0.020), (0.125, 0.790, 0.046, 0.014), (0.085, 0.900, 0.004, 0.002)], GOLD, WOOD, None, 60, "Turret")
    k.horn([(0.110, 0.700, -0.030, 0.020), (0.125, 0.790, -0.046, 0.014), (0.085, 0.900, -0.004, 0.002)], GOLD, WOOD, None, 60, "Turret")


@sculpture
def elf_sporewatch(m):
    """A stem of wood that opens into a great violet lotus with a golden heart, turned to the sky."""
    k = Hall(m, 2.15, 0.410)
    k.earth(0.026)
    twist = [[(0.080 * cos(a), 0.020, 0.080 * sin(a), 0.046), (0.050 * cos(a + 0.7), 0.230, 0.050 * sin(a + 0.7), 0.038), (0.045 * cos(a + 1.4), 0.430, 0.045 * sin(a + 1.4), 0.036), (0.085 * cos(a + 1.8), 0.560, 0.085 * sin(a + 1.8), 0.022)] for a in (2 * pi * n / 5 for n in range(5))]
    k.roots([[(0, 0.010, 0, 0.105), (0, 0.260, 0, 0.062), (0, 0.560, 0, 0.060)]] + twist, 700, k=0.012, mossy=0.35)
    k.roots([[(0.070 * cos(a), 0.150, 0.070 * sin(a), 0.040), (0.180 * cos(a + 0.1), 0.080, 0.180 * sin(a + 0.1), 0.032), (0.280 * cos(a), 0.040, 0.280 * sin(a), 0.022), (0.375 * cos(a + 0.15), 0.008, 0.375 * sin(a + 0.15), 0.010)] for a in (0.65, 1.7, 2.7, 3.6, 4.6, 5.6)], 600)
    k.door(lambda p: turned(p, (0.130, 0.030, 0), rz=8), 0.048, 0.220, 0.020, GOLD, 150)
    for s in (1, -1):  # lamp buds on side stems
        k.roots([[(0.010, 0.330, s * 0.040, 0.022), (0.030, 0.350, s * 0.160, 0.016), (0.040, 0.300, s * 0.260, 0.014), (0.045, 0.370, s * 0.290, 0.013)]], 130, mossy=0.2)
        k.globe((0.045, 0.420, s * 0.290), 0.034, 80)
        for n in range(4):
            a = 2 * pi * n / 4 + 0.6
            k.horn([(0.045 + 0.010 * cos(a), 0.370, s * 0.290 + 0.010 * sin(a), 0.010), (0.045 + 0.052 * cos(a), 0.400, s * 0.290 + 0.052 * sin(a), 0.010), (0.045 + 0.070 * cos(a), 0.475, s * 0.290 + 0.070 * sin(a), 0.002)], GOLD, WOOD, None, 40)
    for n in range(6):  # none before the door
        a = 0.95 + (2 * pi - 1.90) * n / 5
        k.frond("Body", (0.080 * cos(a), 0.220, 0.080 * sin(a)), (0.290 * cos(a), 0.055, 0.290 * sin(a)), 0.090, CLOTH, (cos(a), 1.0, sin(a)), 80, -0.8, -1.5, 0.011)
    k.tree(0.250, 0.260, 0.110, 0.42, 80)
    k.tree(-0.240, -0.280, 0.120, 0.45, 80)
    m.node("Turret", (0, 0.560, 0))
    k.roots([[(0, 0.540, 0, 0.070), (0, 0.620, 0, 0.090), (0, 0.680, 0, 0.050)]], 120, "Turret", mossy=0.2)

    def petal(a, out, high, wide, tris, low=0.640):
        root = (0.050 * cos(a), low, 0.050 * sin(a))
        tip = (out * cos(a), low + high, out * sin(a))
        k.frond("Turret", root, tip, wide, VIOLET * 1.1, (-cos(a), 0.55 + out, -sin(a)), tris, 0.6, 2.2, 0.010, PALE, tip_=0.72)
        part = m.parts[-1]
        plain = part.paint

        def paint(c):
            plain(c)
            t = (length(c.p[:, [0, 2]]) / out).clamp(0, 1)
            c.albedo = mix(c.albedo, hexa("f4e4ff").expand(len(c.p), 3), step(0.45, 0.95, t) * 0.55)
            c.glow = mix(hexa("ffc46a").expand(len(c.p), 3) * 0.45, VIOLET.expand(len(c.p), 3) * 0.22, step(0.10, 0.45, t))
        part.paint = paint
    for n in range(8):
        petal(2 * pi * n / 8, 0.420, 0.230, 0.092, 130)
    for n in range(6):
        petal(2 * pi * n / 6 + 0.26, 0.250, 0.390, 0.088, 110, 0.650)
    for n in range(8):  # sepals in the team's colour
        a = 2 * pi * (n + 0.5) / 8
        k.frond("Turret", (0.040 * cos(a), 0.590, 0.040 * sin(a)), (0.250 * cos(a), 0.665, 0.250 * sin(a)), 0.062, CLOTH, (-cos(a) * 0.4, 1, -sin(a) * 0.4), 60, 0.8, 1.8, 0.010)
    k.globe((0, 0.775, 0), 0.074, 190, "Turret")
    for n in range(4):
        a = 2 * pi * n / 4 + 0.78
        k.horn([(0.050 * cos(a), 0.650, 0.050 * sin(a), 0.018), (0.098 * cos(a), 0.770, 0.098 * sin(a), 0.014), (0.030 * cos(a), 0.920, 0.030 * sin(a), 0.002)], GOLD, WOOD, None, 60, "Turret")


@sculpture
def elf_lifebloom(m):
    """The Verdant Spreader of the concept picture as a sapling: a pale lily with a heart of light, on a stem that glows green
    and roots that run out over the ground."""
    k = Hall(m, 1.0, 0.300)
    ring = lambda n, start=0.0: [(2 * pi * i / n + start, i) for i in range(n)]
    # Roots: they come down from the stem and wander off
    k.roots([[(0.034 * cos(a), 0.235, 0.034 * sin(a), 0.018), (0.055 * cos(a + 0.5), 0.150, 0.055 * sin(a + 0.5), 0.028), (0.140 * cos(a + 0.7), 0.075, 0.140 * sin(a + 0.7), 0.030),
              (0.235 * cos(a + 0.55), 0.034, 0.235 * sin(a + 0.55), 0.021), ((0.330 - 0.04 * (i % 2)) * cos(a + 0.85), 0.008, (0.330 - 0.04 * (i % 2)) * sin(a + 0.85), 0.006)] for a, i in ring(7)], 760, colour=WOOD * 1.1, mossy=0.7)
    k.roots([[(0.110 * cos(a), 0.070, 0.110 * sin(a), 0.016), (0.200 * cos(a - 0.4), 0.040, 0.200 * sin(a - 0.4), 0.012), (0.290 * cos(a - 0.25), 0.006, 0.290 * sin(a - 0.25), 0.004)] for a, i in ring(6, 0.9)], 300, colour=hexa("8fae3c"), mossy=0.2)
    # The stem opens under the flower, with light running up between its strands
    m.part("Body", "Main", tubes([[(0, 0.140, 0, 0.040), (0, 0.320, 0, 0.034), (0, 0.480, 0, 0.052)]]), lambda c: (shine(c, hexa("3fe08a")), setattr(c, "glow", mix(hexa("17a06a").expand(len(c.p), 3), hexa("a8ff7a").expand(len(c.p), 3), step(0.15, 0.48, c.p[:, 1])))), 90)
    k.roots([[(0.050 * cos(a), 0.200, 0.050 * sin(a), 0.017), (0.040 * cos(a + 0.7), 0.340, 0.040 * sin(a + 0.7), 0.013), (0.074 * cos(a + 1.2), 0.480, 0.074 * sin(a + 1.2), 0.012), (0.110 * cos(a + 1.4), 0.545, 0.110 * sin(a + 1.4), 0.004)] for a, i in ring(5, 0.3)], 360, colour=hexa("7d9a3a"), mossy=0.3, k=0.008)
    # The flower: a wide ring, a steeper one and a few that still close round the heart
    pearl, blush = hexa("f1e6fb"), hexa("c99bea")

    def petal(a, foot, out, high, wide, curl, colour, tris):
        k.frond("Body", (foot * cos(a), 0.500, foot * sin(a)), (out * cos(a), high, out * sin(a)), wide, colour, (-cos(a) * 0.7, 1, -sin(a) * 0.7), tris, curl, 2.6, 0.007, PALE)
        part, plain = m.parts[-1], m.parts[-1].paint

        def paint(c):
            plain(c)
            r = length(c.p[:, [0, 2]])
            c.albedo = c.albedo * 0.38 + colour * 0.62
            c.albedo = mix(c.albedo, hexa("8a45c8").expand(len(c.p), 3), step(0.120, 0.030, r) * 0.75)
            c.glow = mix(hexa("b070f0").expand(len(c.p), 3), hexa("f0e2ff").expand(len(c.p), 3), step(0.05, out, r)) * 0.42
        part.paint = paint
    for a, i in ring(7, 0.2):
        petal(a, 0.035, 0.345, 0.590 + 0.030 * (i % 2), 0.076, -0.55, blush, 84)
    for a, i in ring(6, 0.65):
        petal(a, 0.030, 0.270, 0.720, 0.074, -0.35, pearl, 84)
    for a, i in ring(4, 0.1):
        petal(a, 0.024, 0.140, 0.860, 0.048, -0.1, pearl, 60)
    m.part("Body", "Main", lambda p: ellipsoid(p, (0, 0.640, 0), (0.060, 0.120, 0.060)), lambda c: k.light(c, (0.0, 0.600, 0), 0.130), 110)
    for a, i in ring(6, 0.5):  # stamens with drops of light
        tip = (0.135 * cos(a), 0.735 + 0.03 * (i % 2), 0.135 * sin(a))
        m.part("Body", "Main", tubes([spline([(0.02 * cos(a), 0.540, 0.02 * sin(a), 0.005), (0.075 * cos(a), 0.680, 0.075 * sin(a), 0.004), (*tip, 0.003)], 3)]), gilded, 24)
        m.part("Body", "Main", lambda p, t=tip: length(p - T(*t)) - 0.013, lambda c: shine(c, SUN), 20)
    for a, i in ring(6, 0.45):  # leaves of the team's colour round its foot
        k.frond("Body", (0.060 * cos(a), 0.150, 0.060 * sin(a)), (0.325 * cos(a), 0.215 - 0.05 * (i % 2), 0.325 * sin(a)), 0.105, CLOTH, (-cos(a) * 0.3, 1, -sin(a) * 0.3), 80, -0.9, 2.0, 0.008)
