"""What the elves grow after their first base: the Worldroot Conduit over a Corepower deposit, the Verdant Spreader, the Skybloom,
the Bio-seed, two more workers that hover, and the living things that fly for them. Made of the same wood, ivory, gold and
light as the halls of elf_wildhalls and the harvester of elf_wildwood."""
from math import cos, pi, sin

import numba
import numpy as np
import torch
from scipy.interpolate import PchipInterpolator

from .elf_thornling import BARK, CLOTH, GOLD, GREEN, IVORY, LIME, MOSS, brush, gilded, grow, painted
from .elf_wildhalls import HONEY, SUN, WOOD, Hall
from .elf_wildwood import DEEP, ORCHID, PALE, VIOLET, Grown
from .sculpt import T, bump, cells, ellipsoid, hexa, length, made_of, mix, noise, over, sculpture, shine, smax, smin, spline, step, tubes, turned

PEARL, LILAC, JADE, FOREST = (hexa(c) for c in ("f1ece0", "c396ea", "9ad68e", "2f6a3c"))
EMERALD = hexa("0f8a2c"), hexa("d8ff6a"), hexa("9cffb4")  # the deep, the heart and the edges of a crystal
CORE = hexa("6a1fc0"), hexa("ff9cff"), hexa("f0c8ff")


@numba.njit(parallel=True, fastmath=True, cache=True)
def _band(p, line, side):
    """For each point: height over the band, place across it, half its width there, how far along it, and how far past its ends."""
    out = np.empty((len(p), 5), np.float32)
    n = len(line) - 1
    total = line[n, 5]
    for i in numba.prange(len(p)):
        c = p[i, 0] * side[0] + p[i, 1] * side[1] + p[i, 2] * side[2]
        x, y, z = p[i, 0] - c * side[0], p[i, 1] - c * side[1], p[i, 2] - c * side[2]
        best = 1e9
        for j in range(n):
            a, b = line[j], line[j + 1]
            dx, dy, dz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
            ll = dx * dx + dy * dy + dz * dz + 1e-12
            raw = ((x - a[0]) * dx + (y - a[1]) * dy + (z - a[2]) * dz) / ll
            t = min(1.0, max(0.0, raw))
            ox, oy, oz = x - a[0] - t * dx, y - a[1] - t * dy, z - a[2] - t * dz
            d = ox * ox + oy * oy + oz * oz
            if d < best:
                best = d
                span = np.sqrt(ll)
                up = (ox * (side[1] * dz - side[2] * dy) + oy * (side[2] * dx - side[0] * dz) + oz * (side[0] * dy - side[1] * dx)) / span
                past = 0.0
                if j == 0 and raw < 0:
                    past = -raw * span
                elif j == n - 1 and raw > 1:
                    past = (raw - 1) * span
                out[i, 0] = up if past > 0 else (np.sqrt(d) if up >= 0 else -np.sqrt(d))
                out[i, 1] = c - (a[4] + t * (b[4] - a[4]))
                out[i, 2] = a[3] + t * (b[3] - a[3])
                out[i, 3] = (a[5] + t * (b[5] - a[5])) / total
                run = a[5] + t * (b[5] - a[5])
                out[i, 4] = past if past > 0 else -min(run, total - run)
    return out


def band(path, side, steps=5):
    """The frame of a long blade that bends along a path of (x, y, z, half its width), its breadth lying along side."""
    line = np.array(spline(path, steps), np.float64)
    side = np.array(side, np.float64) / np.linalg.norm(side)
    level = line[:, :3] @ side
    flat = line[:, :3] - level[:, None] * side
    run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(flat, axis=0), axis=1))]
    table = np.c_[flat, np.maximum(line[:, 3], 0.001), level, run].astype(np.float32)
    side = side.astype(np.float32)
    return lambda p: torch.from_numpy(_band(p.contiguous().numpy(), table, side)).unbind(1)


def around(count, start=0.0):
    return [(2 * pi * n / count + start, n) for n in range(count)]


class Verdant(Hall):
    """The parts these are made of, on top of those of the halls. Without a scale it makes units."""

    def __init__(self, m, scale=None, half=0.46):
        if scale:
            super().__init__(m, scale, half)
        else:
            Grown.__init__(self, m)

    def vane(self, node, path, side, colour=PEARL, edge=GOLD, inlay=None, tris=150, thick=0.007, fat=0.10, cup=0.0, glow=0.0, web=0.0, low=None, tip=None, team=False, density=1.1):
        """A long blade bent along a path: ivory with a gilded rim, a petal or a wing. inlay is a leaf of colour let into it, web how
        many veins branch off its middle, tip its colour at the far end, and glow how much light it gives."""
        frame = band(path, side)

        def shape(p):
            n, w, half, s, past = frame(p)
            swell = thick * (1.15 - 0.5 * s) + fat * half * (1 - (w / half) ** 2).clamp(min=0)
            return smax(smax((n - cup * w * w).abs() - swell, w.abs() - half, 0.005), past, 0.004) * 0.72

        def lines(p):
            n, w, half, s, past = frame(p)
            rib = bump(w, 0.006)
            if web:
                rib = torch.maximum(rib, 0.8 * step(0.86, 1.0, torch.sin((s * web - 0.9 * w.abs() / half) * 2 * pi)))
            return rib

        def paint(c):
            n, w, half, s, past = frame(c.p)
            u = w.abs() / half
            rim, sheet = step(0.74, 0.88, u), CLOTH if team else colour.expand(len(c.p), 3)
            if tip is not None:
                sheet = mix(sheet, tip.expand(len(c.p), 3), step(0.25, 0.95, s))
            painted(c, sheet, sheet * T(0.50, 0.48, 0.62) if low is None else low, sheet * 0.85 + 0.15, 0.4)
            c.albedo = c.albedo * (0.72 + 0.50 * noise(torch.stack([s * 2.5, w * 45, n], 1), 2.0, 2))[:, None]
            c.glow = c.albedo * glow
            if inlay is not None:
                leaf = step(0.46, 0.34, u) * step(0.10, 0.18, s) * step(0.90, 0.78, s)
                over(c, leaf, painted, inlay, inlay * 0.45, inlay * 0.6 + 0.35, 0.3)
                c.glow = c.glow + inlay * (0.30 * leaf)[:, None]
            c.albedo = c.albedo * (1 - (0.30 if web else 0.18) * lines(c.p))[:, None]
            if web and not team:
                over(c, lines(c.p) * 0.55, gilded)
            if team:
                c.albedo = c.albedo * (1 - 0.30 * rim)[:, None]
            elif edge is not None:
                over(c, rim, gilded) if edge is GOLD else over(c, rim * 0.9, painted, edge)
            made_of(c, None)  # smooth as a petal: the veins and strokes above are all it needs
        self.m.part(node, "Team" if team else "Main", shape, paint, tris, lambda p: 0.003 * lines(p), 150, density)

    def shard(self, node, foot, tip, r, kind=CORE, tris=60, density=1.2):
        """A six-sided crystal lit from inside, widest above its middle."""
        frame, long = grow(foot, tip, (0.9, 0.1, 0.43)), length(T(*tip) - T(*foot)).item()

        def cut(p):
            q = frame(p)
            t = (q[:, 1] / long).clamp(0, 1)
            wide = r * torch.minimum(0.70 + 0.50 * t, (1 - t) / 0.40)
            a = torch.stack([(q[:, 0] * cos(v) + q[:, 2] * sin(v)).abs() for v in (0.3, 0.3 + pi / 3, 0.3 + 2 * pi / 3)], 1).amax(1)
            return smax((a - wide) * 0.85, torch.maximum(-q[:, 1], q[:, 1] - long), 0.002)

        def gem(c):
            q = frame(c.p)
            deep, heart, rim = kind
            shine(c, deep)
            t = q[:, 1] / long
            streak = noise(q * T(1, 0.2, 1), 5 / r / 2, 2)
            facet = torch.round((torch.atan2(q[:, 2], q[:, 0]) - 0.3) / (pi / 3)) + 2.5 * (t > 0.6)  # each has its own depth
            face = 0.5 + 0.5 * torch.sin(facet * 2.4 + 1)
            c.glow = deep * (0.15 + 0.45 * streak + 0.75 * face)[:, None]
            c.glow = mix(c.glow, heart.expand(len(c.p), 3), step(0.75, 0.15, t + 0.5 * (streak - 0.5)) * 0.50)
            c.glow = (c.glow + rim * (0.8 * c.edge.clamp(min=0))[:, None]).clamp(0, 1)
            c.albedo = deep * 0.6 + c.glow * 0.3
            c.rough = torch.full((len(c.p),), 0.12)
        self.m.part(node, "Main", cut, gem, tris, None, 100, density)

    def seed(self, node, place, radii, tris=300, skin=EMERALD, density=1.3):
        """A round seed full of green light, with a life curled up inside it."""
        deep, heart, rim = skin

        def paint(c):
            q = place(c.p) / T(*radii)
            shine(c, deep)
            swirl = noise(q * T(1, 0.6, 1), 3.0, 3)
            veins = bump(noise(q * T(1, 0.5, 1), 4.0, 2) - 0.5, 0.030)
            c.glow = deep * (0.45 + 0.9 * swirl)[:, None]
            bean = step(0.85, 0.20, length((q - T(0.55, 0.05, 0.0)) * T(0.7, 0.8, 1.1)) + 0.4 * (swirl - 0.5))
            c.glow = mix(c.glow, heart.expand(len(c.p), 3), bean * 0.75)
            c.glow = c.glow + rim * (0.22 * veins)[:, None]
            c.glow = mix(c.glow, T(1, 1, 1).expand(len(c.p), 3), step(0.17, 0.08, length(q - T(0.42, 0.80, 0.38)))).clamp(0, 1)
            c.albedo = deep * 0.7 + c.glow * 0.2
            c.rough = torch.full((len(c.p),), 0.08)
        self.m.part(node, "Main", lambda p: ellipsoid(place(p), (0, 0, 0), radii), paint, tris, None, 130, density)

    def bulbs(self, node, spots, colour=SUN, tris=20, deep=HONEY):
        """Small lights, each (x, y, z, radius)."""
        heap = lambda p: torch.stack([length(p - T(*s[:3])) - s[3] for s in spots], 1).amin(1)
        self.m.part(node, "Main", heap, lambda c: (shine(c, deep), over(c, step(0.2, 0.9, c.n[:, 1]), shine, colour)), tris * len(spots), None, 170)

    def grid_of(self, grid):
        self.m.parts[-1].grid = grid


# --- buildings ----------------------------------------------------------------------------------

@sculpture
def elf_worldroot_conduit(m):
    """Living roots arched like a tent over a heart of violet Corepower crystal."""
    k = Verdant(m, 3.0, 0.460)
    k.earth(wreath=0.070)
    # The great roots rise from the rim and wind together over the crystal; the front stays open
    arch = []
    for a, r in ((0.80, 0.054), (1.50, 0.040), (2.25, 0.046), (2.95, 0.040), (3.70, 0.046), (4.78, 0.040), (5.48, 0.054)):
        t = 0.45 if a < 3.3 else -0.45
        arch.append([(0.432 * cos(a), 0.0, 0.432 * sin(a), r * 0.75), (0.375 * cos(a), 0.130, 0.375 * sin(a), r), (0.325 * cos(a + t * 0.1), 0.300, 0.325 * sin(a + t * 0.1), r), (0.170 * cos(a + t * 0.4), 0.500, 0.170 * sin(a + t * 0.4), r * 0.95),
                     (0.060 * cos(a + t), 0.640, 0.060 * sin(a + t), r * 0.9), (0.040 * cos(a + t * 2.6), 0.780, 0.040 * sin(a + t * 2.6), r * 0.7)])
    k.roots(arch, 1700, k=0.024, mossy=0.45)
    # Side roots that cross from one to the next, and branches that end in thorns
    k.roots([[(0.350 * cos(a), 0.200, 0.350 * sin(a), 0.020), (0.335 * cos(a + d * 0.4), 0.330, 0.335 * sin(a + d * 0.4), 0.017), (0.200 * cos(a + d * 0.8), 0.470, 0.200 * sin(a + d * 0.8), 0.012)] for a, d in ((1.50, 1), (2.25, 1), (2.95, 1), (3.70, -1), (4.78, -1), (1.50, -1), (4.78, 1))], 520, mossy=0.3)
    for a, high, out in ((0.55, 1.000, 0.130), (1.75, 0.930, 0.170), (2.95, 1.040, 0.120), (4.20, 0.920, 0.170), (5.60, 0.960, 0.140)):
        k.horn([(0.030 * cos(a), 0.740, 0.030 * sin(a), 0.032), (out * 0.8 * cos(a), 0.810, out * 0.8 * sin(a), 0.024), (out * 1.15 * cos(a), 0.880, out * 1.15 * sin(a), 0.014), (out * cos(a), high, out * sin(a), 0.002)], WOOD * 1.35, WOOD, None, 90)
    for a in (0.92, 2.45, 3.80, 5.36):
        k.horn([(0.335 * cos(a), 0.260, 0.335 * sin(a), 0.028), (0.425 * cos(a), 0.350, 0.425 * sin(a), 0.020), (0.420 * cos(a), 0.500, 0.420 * sin(a), 0.002)], WOOD * 1.35, WOOD, None, 80)
    # Roots rolling over the ground at both sides of the opening
    for s in (1, -1):
        k.roots([[(0.250, 0.010, s * 0.170, 0.022), (0.330, 0.110, s * 0.185, 0.028), (0.400, 0.120, s * 0.110, 0.022), (0.430, 0.010, s * 0.085, 0.014)], [(0.330, 0.010, s * 0.270, 0.022), (0.390, 0.080, s * 0.190, 0.022), (0.440, 0.010, s * 0.130, 0.012)]], 260, mossy=0.6)
    # The well the crystal grows in: a gilded rim round a pool of light
    pool = (0.040, 0, 0)
    out = lambda p: length((p - T(*pool))[:, [0, 2]])
    m.part("Body", "Main", tubes([[(0.040 + 0.238 * cos(a), 0.072, 0.238 * sin(a), 0.024) for a, _ in around(25)][:25] + [(0.278, 0.072, 0.0, 0.024)]], 0.004), lambda c: (painted(c, WOOD * 1.1, hexa("33230f"), hexa("d9b878")), over(c, step(0.0, 0.5, c.n[:, 1]), gilded), setattr(c, "glow", CORE[0] * (0.45 * step(0.250, 0.215, out(c.p)))[:, None])), 260, None, 130)

    def light(c):
        shine(c, CORE[0])
        c.glow = mix(CORE[0].expand(len(c.p), 3), CORE[1].expand(len(c.p), 3), step(0.235, 0.05, out(c.p) + 0.10 * (noise(c.p, 24, 2) - 0.5)))
    m.part("Body", "Main", lambda p: torch.maximum(out(p) - 0.232, p[:, 1] - 0.066) * 0.9, light, 60)
    k.shard("Body", (0.040, 0.030, 0), (0.050, 0.440, 0), 0.090, tris=110, density=1.4)
    for a, n in around(7, 0.35):
        r, high = 0.105, 0.285 - 0.045 * (n % 3)
        k.shard("Body", (0.040 + r * 0.8 * cos(a), 0.040, r * 0.8 * sin(a)), (0.040 + (r + 0.105) * cos(a), high, (r + 0.105) * sin(a)), 0.052, tris=66)
    for a, n in around(8, 0.0):
        k.shard("Body", (0.040 + 0.175 * cos(a), 0.045, 0.175 * sin(a)), (0.040 + 0.225 * cos(a), 0.135 + 0.03 * (n % 2), 0.225 * sin(a)), 0.026, tris=36)
    # An amber drop hangs in the point of the arch
    m.part("Body", "Main", lambda p: ellipsoid(p, (0.195, 0.500, 0), (0.034, 0.072, 0.034)), lambda c: k.light(c, (0.225, 0.490, 0), 0.075), 90, density=1.5)
    for s in (1, -1):
        k.horn([(0.110, 0.590, s * 0.040, 0.020), (0.200, 0.560, s * 0.048, 0.014), (0.215, 0.470, s * 0.044, 0.011), (0.215, 0.405, 0, 0.002)], GOLD, WOOD, None, 70)
    for a, long in ((1.15, 0.36), (1.85, 0.37), (2.60, 0.37), (3.35, 0.37), (4.25, 0.37), (5.13, 0.36)):  # leaves of the team's colour over the shoulders
        k.frond("Body", (0.165 * cos(a), 0.575, 0.165 * sin(a)), ((long + 0.03) * cos(a), 0.330, (long + 0.03) * sin(a)), 0.096, CLOTH, (cos(a) * 0.7, 1, sin(a) * 0.7), 80, -0.9, -1.5, 0.010)
    k.tree(-0.330, 0.255, 0.170, 0.55, 90)
    k.tree(0.215, -0.385, 0.110, 0.42, 80)


@sculpture
def elf_verdant_spreader(m):
    """One great lilac flower, lying wide open on a short stem over roots that run out in all directions."""
    k = Verdant(m, 2.15, 0.410)
    k.earth(0.022, wreath=0.055)
    sap = hexa("9aa838")
    k.roots([[(0.045 * cos(a), 0.165, 0.045 * sin(a), 0.022), (0.090 * cos(a + 0.3), 0.115, 0.080 * sin(a + 0.3), 0.032), (0.200 * cos(a + 0.35), 0.090, 0.200 * sin(a + 0.35), 0.024), (0.320 * cos(a + 0.15), 0.050, 0.320 * sin(a + 0.15), 0.017), (0.400 * cos(a + 0.35), 0.010, 0.400 * sin(a + 0.35), 0.008)] for a, _ in around(9)], 1300, colour=sap, mossy=0.35)
    k.roots([[(0.200 * cos(a + 0.35), 0.085, 0.200 * sin(a + 0.35), 0.015), (0.290 * cos(a + 0.62), 0.070, 0.290 * sin(a + 0.62), 0.012), (0.390 * cos(a + 0.60), 0.010, 0.390 * sin(a + 0.60), 0.005)] for a, _ in around(9)], 420, colour=sap, mossy=0.1)
    # Light runs up the stem between its strands
    m.part("Body", "Main", tubes([[(0, 0.080, 0, 0.070), (0, 0.200, 0, 0.056), (0, 0.300, 0, 0.050), (0, 0.390, 0, 0.060)]]), lambda c: (shine(c, hexa("3fe08a")), setattr(c, "glow", mix(hexa("a8ff7a").expand(len(c.p), 3), hexa("17a06a").expand(len(c.p), 3), step(0.10, 0.36, c.p[:, 1])))), 100)
    k.roots([[(0.070 * cos(a), 0.130, 0.070 * sin(a), 0.016), (0.052 * cos(a + 0.6), 0.260, 0.052 * sin(a + 0.6), 0.011), (0.080 * cos(a + 1.1), 0.380, 0.080 * sin(a + 1.1), 0.010)] for a, _ in around(5, 0.3)], 360, colour=sap, mossy=0.4, k=0.008)
    for a, _ in around(4, 0.5):
        k.horn([(0.055 * cos(a), 0.250, 0.055 * sin(a), 0.012), (0.130 * cos(a), 0.270, 0.130 * sin(a), 0.008), (0.140 * cos(a), 0.330, 0.140 * sin(a), 0.002)], sap, sap, None, 40)

    def petal(a, points, colour, tip, **more):
        k.vane("Body", [(r * cos(a), y, r * sin(a), w) for r, y, w in points], (-sin(a), 0, cos(a)), colour, None, tip=tip, web=6, thick=0.006, fat=0.02, **more)
        part, plain = m.parts[-1], m.parts[-1].paint

        def paint(c):
            plain(c)
            r = length(c.p[:, [0, 2]])
            c.albedo = mix(c.albedo, hexa("fff2d8").expand(len(c.p), 3), step(0.170, 0.050, r) * 0.7)
            c.glow = c.albedo * 0.30 + hexa("ffc870") * (0.35 * step(0.150, 0.050, r))[:, None]
        part.paint = paint
    white, violet = hexa("f0e2fd"), hexa("b482e8")
    for a, n in around(7, 0.0):  # the wide ring bows down at the tips
        petal(a, [(0.040, 0.390, 0.028), (0.140, 0.468, 0.074), (0.270, 0.486 + 0.02 * (n % 2), 0.080), (0.375, 0.430, 0.036), (0.402, 0.395, 0.002)], white, violet, tris=190, cup=1.6)
    for a, n in around(6, 0.26):
        petal(a, [(0.030, 0.400, 0.024), (0.100, 0.500, 0.056), (0.175, 0.600, 0.056), (0.245, 0.665, 0.002)], white * 1.02, violet, tris=130, cup=2.4)
    for a, n in around(7, pi / 7):  # sepals of the team's colour between them
        k.frond("Body", (0.040 * cos(a), 0.375, 0.040 * sin(a)), (0.350 * cos(a), 0.400, 0.350 * sin(a)), 0.078, CLOTH, (-cos(a) * 0.3, 1, -sin(a) * 0.3), 80, -0.9, 1.0, 0.009)
    # The heart: a bud of golden light in a cup of green
    m.part("Body", "Main", lambda p: ellipsoid(p, (0, 0.500, 0), (0.058, 0.125, 0.058)), lambda c: k.light(c, (0.040, 0.500, 0), 0.130), 130, density=1.4)
    for a, _ in around(5, 0.5):
        k.horn([(0.040 * cos(a), 0.400, 0.040 * sin(a), 0.018), (0.076 * cos(a), 0.490, 0.076 * sin(a), 0.016), (0.052 * cos(a), 0.575, 0.052 * sin(a), 0.010), (0.010 * cos(a), 0.650, 0.010 * sin(a), 0.002)], GOLD * 1.15, GOLD, None, 60)
    for x, z in ((0.330, 0.170), (0.130, -0.350), (-0.330, 0.130)):
        k.tree(x, z, 0.085, 0.36, 80)


@sculpture
def elf_skybloom(m):
    """The nest of the flyers: a stalk with the wings of a dragonfly over a violet pod, on a round leaf to land on."""
    k = Verdant(m, 4.0, 0.470)
    out = lambda p: length(p[:, [0, 2]])
    turn = lambda p: torch.atan2(p[:, 2], p[:, 0])
    top = 0.090
    # A foot of roots carries a leaf as round as a shield, its rim turned up
    k.roots([[(0.080 * cos(a), 0.050, 0.080 * sin(a), 0.045), (0.300 * cos(a + 0.2), 0.060, 0.300 * sin(a + 0.2), 0.030), (0.430 * cos(a + 0.3), 0.050, 0.430 * sin(a + 0.3), 0.022), (0.462 * cos(a + 0.35), 0.0, 0.462 * sin(a + 0.35), 0.008)] for a, _ in around(9, 0.2)], 700, mossy=0.5)
    veins = lambda p: torch.maximum(bump((turn(p) * 14 / (2 * pi) % 1 - 0.5) * out(p) * 0.45, 0.0045), bump(torch.sin(out(p) * 44 - 5.0 * (turn(p) * 14 / (2 * pi) % 1 - 0.5).abs()) * 0.03, 0.004) * 0.6) * step(0.10, 0.14, out(p))

    def pad(c):
        painted(c, GREEN * 0.62, MOSS, hexa("8fb648"))
        c.albedo = c.albedo * (0.65 + 0.60 * noise(c.p, 16, 3))[:, None]
        over(c, veins(c.p), painted, hexa("d9e07a"), GREEN, hexa("f6f0b0"))
        c.glow = LIME * (0.20 * veins(c.p) * step(0.4, 0.8, c.n[:, 1]))[:, None]
        over(c, step(0.418, 0.424, out(c.p)), gilded)
    m.part("Body", "Main", lambda p: smax(out(p) - 0.440, (p[:, 1] - top + 0.012 - 0.034 * step(0.36, 0.44, out(p))).abs() - 0.014, 0.010) * 0.8, pad, 620, lambda p: 0.004 * veins(p), 150)
    # Tongues in the team's colour mark the edge of the landing place, with a lamp between each two
    slot = lambda p: turn(p) * 14 / (2 * pi) % 1 - 0.5

    def tongue(p):
        across = (slot(p).abs() - 0.40 * step(0.255, 0.350, out(p)) - 0.03) * 0.42 * out(p)
        return torch.stack([across, out(p) - 0.408, 0.255 - out(p), (p[:, 1] - top - 0.006 - 0.034 * step(0.36, 0.44, out(p))).abs() - 0.010], 1).amax(1) * 0.8

    def leaf(c):
        painted(c, CLOTH, CLOTH * 0.5, CLOTH)
        c.albedo = c.albedo * (0.80 + 0.25 * noise(c.p, 24, 2) - 0.35 * bump(slot(c.p), 0.035))[:, None]
    m.part("Body", "Team", tongue, leaf, 620, None, 170)
    k.bulbs("Body", [(0.430 * cos(a), top + 0.034, 0.430 * sin(a), 0.013) for a, _ in around(14)], tris=22)
    # The stalk stands towards the back and bows its head over the pod
    k.roots([[(-0.150 + 0.200 * cos(a), top, 0.200 * sin(a), 0.012), (-0.150 + 0.120 * cos(a), top + 0.040, 0.120 * sin(a), 0.024), (-0.155 + 0.045 * cos(a + 0.4), 0.260, 0.045 * sin(a + 0.4), 0.026), (-0.150 + 0.034 * cos(a + 1.3), 0.440, 0.034 * sin(a + 1.3), 0.024), (-0.130 + 0.030 * cos(a + 2.0), 0.600, 0.030 * sin(a + 2.0), 0.022)] for a, _ in around(6, 0.3)], 900, k=0.014, mossy=0.25, colour=WOOD * 1.1)
    k.roots([[(-0.140, 0.560, 0, 0.050), (-0.115, 0.680, 0, 0.062), (-0.070, 0.745, 0, 0.048), (0.000, 0.765, 0, 0.046), (0.070, 0.725, 0, 0.004)]], 260, mossy=0.0, colour=GOLD * 0.8)
    for s in (1, -1):
        m.part("Body", "Main", lambda p, s=s: ellipsoid(p, (0.012, 0.778, s * 0.038), (0.032, 0.024, 0.018)), lambda c: shine(c, LIME), 50, density=1.5)
        k.horn([(-0.010, 0.795, s * 0.018, 0.009), (0.050, 0.850, s * 0.050, 0.006), (0.130, 0.845, s * 0.090, 0.002)], GOLD, WOOD, None, 40)
        for path, wide, tris in (([(-0.120, 0.690, 0.030), (-0.200, 0.850, 0.150), (-0.270, 0.920, 0.290), (-0.310, 0.880, 0.400)], 0.080, 230),
                                 ([(-0.110, 0.670, 0.030), (-0.095, 0.780, 0.180), (-0.090, 0.770, 0.340), (-0.080, 0.620, 0.448)], 0.082, 240),
                                 ([(-0.100, 0.640, 0.030), (0.010, 0.680, 0.160), (0.085, 0.610, 0.295), (0.120, 0.400, 0.390)], 0.076, 220)):
            points = [(x, y, s * z, w * wide) for (x, y, z), w in zip(path, (0.30, 0.95, 0.90, 0.02))]
            k.vane("Body", points, (1, 0, -0.45 * s if path[1][0] < -0.15 else 0.35 * s if path[1][0] > 0 else 0), LILAC, GOLD, tip=hexa("8a48cc"), tris=tris, thick=0.006, fat=0.03, web=7, glow=0.16)
        for x, y, z, tx, ty, tz in ((-0.110, 0.610, 0.030, -0.060, 0.400, 0.150), (-0.170, 0.600, 0.030, -0.300, 0.430, 0.110)):
            k.frond("Body", (x, y, s * z), (tx, ty, s * tz), 0.036, GREEN, (0.4, 0.6, s), 50, -0.4, -2.0, 0.007, GOLD)
    k.horn([(-0.150, 0.620, 0, 0.034), (-0.260, 0.600, 0, 0.026), (-0.350, 0.480, 0, 0.016), (-0.380, 0.330, 0, 0.002)], GOLD, WOOD, None, 90)

    def pod(x, z, size, petals):
        """A bud of violet light, half open."""
        def lit(c):
            q = (c.p - T(x, top, z)) / size
            shine(c, CORE[0])
            c.glow = mix(CORE[0].expand(len(c.p), 3), CORE[1].expand(len(c.p), 3), step(1.0, 0.2, q[:, 1] + 0.3 * brush(c.p, 24)))
        m.part("Body", "Main", lambda p: ellipsoid(p, (x, top + 0.42 * size, z), (0.40 * size, 0.60 * size, 0.40 * size)), lit, round(500 * size) + 40, density=1.3)
        for a, n in around(petals, 0.0):
            for r, y, wide, o in ((0.62, 0.95, 0.27, 0.0), (0.95, 0.55, 0.23, pi / petals)):
                path = [(0.16, 0.0, 0.5), (0.52, 0.32, 1.0), (r * 0.95, y * 0.72, 0.75), (r * 0.92, y * 1.12, 0.02)]
                k.vane("Body", [(x + e * size * cos(a + o), top + h * size, z + e * size * sin(a + o), w * wide * size) for e, h, w in path], (-sin(a + o), 0, cos(a + o)), hexa("9a48e0"), None, tip=hexa("f0b4ff"), tris=64, thick=0.005, fat=0.04, cup=0.6 / size, glow=0.65)
    pod(0.125, 0.0, 0.200, 6)
    for s in (1, -1):
        pod(-0.090, s * 0.265, 0.085, 5)


@sculpture
def elf_bio_seed(m):
    """A great green seed, half sunk in the ground, that has begun to sprout."""
    k = Verdant(m, 2.15, 0.410)
    k.earth(0.024)
    m.part("Body", "Main", lambda p: smax(ellipsoid(p, (0, 0.0, 0), (0.250, 0.085, 0.250)), -p[:, 1], 0.008), lambda c: (painted(c, hexa("5a4326"), hexa("2a1c0e"), hexa("8f7040")), setattr(c, "albedo", c.albedo * (0.6 + 0.7 * noise(c.p, 36, 3))[:, None])), 160, lambda p: 0.014 * noise(p, 30, 2))  # the soil it threw up
    lean = lambda p: turned(p, (0, 0.150, 0), rz=-10)
    k.seed("Body", lean, (0.182, 0.225, 0.182), 520)
    # The husk has split into ribs that still hold it
    back = lambda q: tuple((T(*q) @ (lean(torch.eye(3)) - lean(torch.zeros(1, 3))).T + T(0, 0.150, 0)).tolist())
    for a, n in around(6, pi / 6):
        path = [(0.192 * sin(t), -0.234 * cos(t)) for t in (0.9, 1.4, 1.95, 2.35 + 0.15 * (n % 2))]
        way = [(*back((r * cos(a), y, r * sin(a))), w) for (r, y), w in zip(path, (0.050, 0.046, 0.030, 0.002))]
        k.vane("Body", way, (-sin(a), 0, cos(a)), IVORY, GOLD, tris=100, thick=0.010, fat=0.20, cup=-2.6)
    # Roots run off over the ground, their tips still alight
    ways = [[(0.140 * cos(a), 0.085, 0.140 * sin(a), 0.032), (0.225 * cos(a + 0.15), 0.072, 0.225 * sin(a + 0.15), 0.026), (0.310 * cos(a - 0.05), 0.040, 0.310 * sin(a - 0.05), 0.018), (0.380 * cos(a + 0.15), 0.022, 0.380 * sin(a + 0.15), 0.011)] for a, _ in around(9, 0.35)]
    k.roots(ways, 900, colour=hexa("a08a48"), mossy=0.45)
    m.part("Body", "Main", tubes([[(0.350 * cos(a + 0.05), 0.034, 0.350 * sin(a + 0.05), 0.012), (0.378 * cos(a + 0.15), 0.028, 0.378 * sin(a + 0.15), 0.014), (0.396 * cos(a + 0.24), 0.034, 0.396 * sin(a + 0.24), 0.004)] for a, _ in around(9, 0.35)], 0.003), lambda c: shine(c, LIME), 420, None, 170)
    for a, n in around(7, 0.0):  # leaves of the team's colour lie open round it
        k.frond("Body", (0.155 * cos(a), 0.070, 0.155 * sin(a)), (0.375 * cos(a), 0.125 - 0.02 * (n % 2), 0.375 * sin(a)), 0.092, CLOTH, (-cos(a) * 0.3, 1, -sin(a) * 0.3), 90, -1.2, 1.6, 0.010)
    # The first shoot
    x, y, _z = back((0, 0.215, 0))
    k.roots([[(x, y - 0.02, 0, 0.024), (x + 0.010, y + 0.070, 0.006, 0.015), (x + 0.035, y + 0.135, 0, 0.011)]], 80, colour=hexa("8fce3c"), mossy=0.0)
    for a, long, tint in ((0.5, 0.170, GREEN * 1.25), (2.7, 0.160, GREEN * 1.25), (4.4, 0.130, hexa("a8d84a"))):
        k.vane("Body", [(x + 0.030 + r * long * cos(a), y + 0.120 + h * long, r * long * sin(a), w) for r, h, w in ((0.0, 0, 0.010), (0.35, 0.36, 0.042), (0.75, 0.42, 0.036), (1.05, 0.20, 0.002))], (-sin(a), 0, cos(a)), tint, IVORY, tris=90, web=5, fat=0.03, cup=2.0)


# --- workers that hover -------------------------------------------------------------------------

@sculpture
def elf_grove_tender(m):
    """The Grove Tender: a spider-lily, eight long ribs bowing out all round from a tall green crystal."""
    m.scale = 1.15, 1.13, 1.15
    k = Verdant(m)
    m.nodes["Body"] = (0, 0.600, 0)
    k.shard("Body", (0, 0.560, 0), (0, 1.180, 0), 0.118, EMERALD, 170, 1.5)
    m.part("Body", "Main", tubes([[(0, 0.400, 0, 0.004), (0, 0.480, 0, 0.040), (0, 0.570, 0, 0.092), (0, 0.620, 0, 0.080)]]), lambda c: (painted(c, FOREST, MOSS, GREEN), over(c, bump(torch.sin(c.p[:, 1] * 70) * 0.02, 0.006), gilded)), 200, density=1.2)
    for a, n in around(4, pi / 4):  # a cup of ivory claws holds the crystal, leaves of the team's colour stand open round it
        k.vane("Body", [(r * cos(a), y, r * sin(a), w) for r, y, w in ((0.050, 0.530, 0.030), (0.135, 0.630, 0.060), (0.140, 0.760, 0.046), (0.090, 0.900, 0.002))], (-sin(a), 0, cos(a)), PEARL, GOLD, FOREST, 130, cup=-1.5)
    for a, n in around(8, 0.0):
        k.frond("Body", (0.070 * cos(a), 0.600, 0.070 * sin(a)), (0.365 * cos(a), 0.745, 0.365 * sin(a)), 0.092, CLOTH, (-cos(a) * 0.4, 1, -sin(a) * 0.4), 90, -0.8, 1.2, 0.009)
    for a, n in around(4, 0.0):  # short feelers below
        k.vane("Body", [(r * cos(a), y, r * sin(a), w) for r, y, w in ((0.040, 0.520, 0.018), (0.130, 0.480, 0.030), (0.180, 0.360, 0.022), (0.170, 0.240, 0.002))], (-sin(a), 0, cos(a)), JADE, GOLD, None, 80)
    m.node("Siphon", (0.150, 0.420, 0))
    # The ribs: up and over like the legs of a spider, the middle ones longest
    for i, (deg, long) in enumerate(((24, 0.94), (66, 1.0), (114, 1.0), (156, 0.94)), 1):
        for side, s in (("L", -1), ("R", 1)):
            a = s * deg * pi / 180
            node = f"Fin_{side}{i}"
            m.node(node, (0.075 * cos(a), 0.590, 0.075 * sin(a)))
            k.vane(node, [(long * r * cos(a), y, long * r * sin(a), w) for r, y, w in ((0.070, 0.580, 0.026), (0.240, 0.790, 0.048), (0.440, 0.850, 0.056), (0.620, 0.680, 0.042), (0.710, 0.360, 0.002))], (-sin(a), 0, cos(a)), PEARL, GOLD, hexa("3fae5c"), 250, 0.008, 0.28)


@sculpture
def elf_seed_carrier(m):
    """The Seed Carrier: a great green seed borne ahead of long leaves, all swept back like the tail of a comet."""
    m.scale = 1.08, 1.08, 1.08
    k = Verdant(m)
    middle = (0.230, 0.640, 0)
    m.nodes["Body"] = (0.050, 0.640, 0)
    k.seed("Body", lambda p: turned(p, middle, rz=0), (0.215, 0.205, 0.205), 420, density=1.4)
    # A gilded collar behind the seed, claws that reach round it, and a slim body running out into a tail
    ring = [(0.120 - 0.030 * cos(2 * a), 0.640 + 0.205 * sin(a), 0.205 * cos(a), 0.028) for a, _ in around(24)]
    m.part("Body", "Main", tubes([ring + ring[:1]], 0.004), gilded, 260)
    m.part("Body", "Main", tubes([spline([(0.110, 0.640, 0, 0.165), (-0.060, 0.660, 0, 0.115), (-0.260, 0.670, 0, 0.060), (-0.480, 0.630, 0, 0.004)], 4)]), lambda c: (painted(c, FOREST, MOSS, GREEN), over(c, bump(torch.sin((c.p[:, 0] + 0.5 * c.p[:, 1]) * 34) * 0.03, 0.007), gilded)), 300, lambda p: 0.006 * noise(p * T(0.3, 1, 1), 40, 2))
    for a, n in around(5, pi / 2):
        path = [(0.100, 0.225, 0.036), (0.220, 0.232, 0.034), (0.330, 0.190, 0.022), (0.410, 0.120, 0.002)]
        k.vane("Body", [(x, 0.640 + r * 0.98 * sin(a), r * cos(a), w * (1.1 if n == 0 else 1)) for x, r, w in path], (0, cos(a), -sin(a)), PEARL, GOLD, None, 90, 0.009, 0.20)
    k.vane("Body", [(0.080, 0.845, 0, 0.035), (-0.100, 0.960, 0, 0.085), (-0.330, 0.960, 0, 0.080), (-0.600, 0.830, 0, 0.002)], (0, 0, 1), tris=170, cup=-1.2, team=True, web=6)
    for s in (1, -1):
        k.vane("Body", [(0.070, 0.560, s * 0.150, 0.030), (-0.060, 0.480, s * 0.230, 0.060), (-0.230, 0.440, s * 0.270, 0.050), (-0.420, 0.480, s * 0.260, 0.002)], (0, 0.7, s * 0.7), tris=120, team=True, web=5)
        k.vane("Body", [(0.170, 0.450, s * 0.080, 0.020), (0.170, 0.350, s * 0.120, 0.030), (0.090, 0.240, s * 0.140, 0.002)], (0.8, 0, s * 0.6), JADE, GOLD, None, 60)
    m.node("Siphon", (0.330, 0.430, 0))
    m.node("Bed", (-0.050, 0.800, 0))
    for i, path, across, inlay, tris in ((1, [(0.080, 0.780, 0.110, 0.030), (-0.060, 0.980, 0.230, 0.080), (-0.330, 1.080, 0.350, 0.086), (-0.590, 0.990, 0.440, 0.050), (-0.780, 0.830, 0.480, 0.002)], (0.15, -0.45, 1), hexa("4fc06a"), 380),
                                         (2, [(0.060, 0.660, 0.180, 0.030), (-0.040, 0.720, 0.380, 0.082), (-0.270, 0.700, 0.560, 0.084), (-0.500, 0.560, 0.660, 0.046), (-0.650, 0.390, 0.690, 0.002)], (0.45, -0.25, 1), hexa("4fc06a"), 360),
                                         (3, [(0.090, 0.530, 0.140, 0.022), (0.020, 0.440, 0.290, 0.050), (-0.130, 0.330, 0.390, 0.042), (-0.270, 0.200, 0.420, 0.002)], (0.6, 0.2, 1), JADE, 180)):
        for side, s in (("L", -1), ("R", 1)):
            node = f"Fin_{side}{i}"
            points = [(x, y, s * z, w) for x, y, z, w in path]
            m.node(node, points[0][:3])
            k.vane(node, points, (across[0], across[1], s * across[2]), PEARL, GOLD, inlay, tris, 0.008, 0.16, web=0)


# --- what flies ---------------------------------------------------------------------------------

@sculpture
def elf_skyreaver(m):
    """The Skyreaver: a mantis with the body and wings of a dragonfly, thorns laid ready along its arms."""
    m.scale, m.reach, m.bounds = (1.75, 1.75, 1.75), 1.5, ((-1.05, -0.15, -1.05), (1.05, 1.1, 1.05))
    k = Verdant(m)
    m.nodes["Body"] = (0.060, 0.400, 0)
    dark = hexa("3f7a34")

    def shell(c, rings):
        painted(c, dark, MOSS, hexa("a5c85a"), 0.35)
        c.albedo = c.albedo * (0.70 + 0.55 * noise(c.p * T(0.3, 1, 1), 34, 2))[:, None]
        over(c, rings, gilded)
    # Chest, neck and the long jointed tail
    segment = lambda p: torch.cos((p[:, 0] + 0.12) * 2 * pi / 0.105)
    tail = tubes([spline([(-0.040, 0.420, 0, 0.075), (-0.200, 0.455, 0, 0.050), (-0.450, 0.470, 0, 0.044), (-0.680, 0.430, 0, 0.040), (-0.840, 0.350, 0, 0.022)], 5)], 0.02)

    def jointed(c):
        shell(c, step(0.80, 0.93, segment(c.p)))
        gap = step(0.52, 0.72, segment(c.p)) * step(0.80, 0.74, segment(c.p)) * step(0.3, -0.3, c.n[:, 1])
        over(c, gap, shine, LIME)
    m.part("Body", "Main", lambda p: tail(p) + 0.007 * (1 - segment(p)) * 0.5 * step(-0.10, -0.16, p[:, 0]), jointed, 640, lambda p: 0.004 * segment(p), 170)
    chest = lambda p: smin(ellipsoid(p, (0.080, 0.410, 0), (0.200, 0.095, 0.105)), tubes([[(0.200, 0.420, 0, 0.066), (0.370, 0.450, 0, 0.034)]])(p), 0.040)
    m.part("Body", "Main", chest, lambda c: shell(c, bump(c.p[:, 2].abs() - 0.055 - 0.05 * torch.sin(c.p[:, 0] * 14), 0.005)), 340, lambda p: 0.005 * noise(p * T(0.3, 1, 1), 34, 2))
    k.vane("Body", [(0.330, 0.470, 0, 0.016), (0.200, 0.530, 0, 0.052), (0.040, 0.540, 0, 0.060), (-0.160, 0.500, 0, 0.002)], (0, 0, 1), tris=130, cup=-3.0, team=True)
    # A wedge of a head, wide at the eyes and drawn to a beak
    skull = lambda p: smin(ellipsoid(p, (0.400, 0.468, 0), (0.060, 0.044, 0.080)), tubes([[(0.420, 0.455, 0, 0.036), (0.510, 0.385, 0, 0.004)]])(p), 0.030)
    m.part("Body", "Main", skull, lambda c: (painted(c, PEARL, BARK, T(1, 1, 1), 0.35), over(c, step(0.030, 0.022, c.p[:, 2].abs()) * step(0.48, 0.50, c.p[:, 1]), painted, dark), over(c, bump(c.p[:, 2].abs() - 0.028, 0.004), gilded)), 220, density=1.5)
    for s in (1, -1):
        m.part("Body", "Main", lambda p, s=s: ellipsoid(turned(p, (0.412, 0.488, s * 0.072), ry=-s * 25), (0, 0, 0), (0.056, 0.040, 0.034)), lambda c: (shine(c, hexa("6fd020")), over(c, step(0.35, 0.05, cells(c.p, 90)[0]) * 0.8, shine, hexa("eaffa0"))), 110, density=1.6)
        k.thorns("Body", [[(0.420, 0.510, s * 0.030, 0.009), (0.470, 0.620, s * 0.080, 0.006), (0.400, 0.720, s * 0.150, 0.002)]], 50)
        # Arms folded for the strike: upper arm down, forearm forward with a quiver of thorns on it
        k.sinew("Body", [[(0.200, 0.390, s * 0.070, 0.036), (0.230, 0.270, s * 0.180, 0.030), (0.240, 0.215, s * 0.200, 0.030)], [(0.240, 0.215, s * 0.200, 0.032), (0.400, 0.270, s * 0.190, 0.044), (0.540, 0.290, s * 0.170, 0.030)]], 260, 0.012, 0.6)
        k.vane("Body", [(0.250, 0.250, s * 0.215, 0.020), (0.340, 0.335, s * 0.205, 0.048), (0.460, 0.355, s * 0.190, 0.042), (0.580, 0.310, s * 0.170, 0.002)], (0, 0.35, s * 1.0), tris=80, cup=-3.0, team=True)
        k.vane("Body", [(0.530, 0.295, s * 0.170, 0.026), (0.610, 0.240, s * 0.170, 0.034), (0.600, 0.130, s * 0.165, 0.026), (0.480, 0.040, s * 0.160, 0.002)], (0, 0, 1), PEARL, GOLD, LIME * 0.8, 120, 0.010, 0.35)  # the scythe
        quills = [[(0.470, 0.300 + y, s * (0.180 + z), 0.013), (0.600, 0.312 + y, s * (0.178 + z), 0.011), (0.740 - 6 * abs(z) * 0.3, 0.318 + y, s * (0.176 + z), 0.002)] for y, z in ((0.020, 0.0), (0.0, 0.026), (0.0, -0.026))]
        m.part("Body", "Main", tubes(quills, 0.001), lambda c: (painted(c, IVORY, WOOD, hexa("fff4d2"), 0.4), over(c, step(0.52, 0.49, c.p[:, 0]), shine, LIME)), 130)
        m.node(f"Muzzle_{1 if s < 0 else 2}", (0.745, 0.325, s * 0.177))
        for x, tx in ((0.060, -0.060), (-0.030, -0.240)):  # the other legs are drawn up
            k.sinew("Body", [[(x, 0.360, s * 0.060, 0.020), (x + 0.030, 0.260, s * 0.170, 0.014), (tx, 0.170, s * 0.150, 0.010), (tx - 0.090, 0.150, s * 0.120, 0.002)]], 90, 0.006, 0.5)
        # Two blades to a wing: the front one lilac with golden veins, the back one in the team's colour
        node = "WingL" if s < 0 else "WingR"
        m.node(node, (0.060, 0.480, s * 0.060))
        side = (1, 0, 0)
        k.vane(node, [(0.120, 0.475, s * 0.060, 0.024), (0.210, 0.560, s * 0.300, 0.070), (0.200, 0.610, s * 0.620, 0.092), (0.080, 0.590, s * 0.900, 0.056), (-0.010, 0.560, s * 1.000, 0.002)], side, LILAC, GOLD, tip=hexa("8a48cc"), tris=330, thick=0.005, fat=0.015, web=9, glow=0.18)
        k.vane(node, [(0.020, 0.470, s * 0.060, 0.024), (-0.080, 0.530, s * 0.260, 0.072), (-0.220, 0.560, s * 0.500, 0.088), (-0.390, 0.530, s * 0.700, 0.050), (-0.480, 0.500, s * 0.780, 0.002)], side, tris=300, thick=0.005, fat=0.015, web=8, team=True)
    m.hang("Loose_Leaf_1", (-0.830, 0.355, 0))
    for s in (1, -1):
        k.frond("Loose_Leaf_1", (-0.830, 0.355, 0), (-1.000, 0.250, s * 0.150), 0.040, LILAC, (0.4, 1, 0), 60, 0.0, -2.0, 0.008, GOLD, sway=True)


@sculpture
def elf_sporewing(m):
    """The Sporewing: a great soft moth, half a manta, green as the moon, with a belly of glowing spores."""
    m.scale, m.reach, m.bounds = (2.05, 2.05, 2.05), 1.8, ((-1.15, -0.15, -1.15), (1.15, 1.2, 1.15))
    k = Verdant(m)
    m.nodes["Body"] = (0.0, 0.420, 0)
    # Fur in bands on a thick body
    fur = lambda p: noise(p * T(0.22, 1, 1), 46, 2)
    trunk = lambda p: smin(ellipsoid(p, (0.130, 0.440, 0), (0.230, 0.125, 0.150)), tubes([spline([(-0.020, 0.430, 0, 0.115), (-0.250, 0.420, 0, 0.095), (-0.450, 0.390, 0, 0.060), (-0.600, 0.340, 0, 0.006)], 4)])(p), 0.050)

    def pelt(c):
        painted(c, hexa("efe6c8"), hexa("8a7350"), hexa("fffbe6"))
        stripes = step(-0.1, 0.4, torch.sin((c.p[:, 0] + 0.10) * 52)) * step(0.0, -0.06, c.p[:, 0])
        over(c, stripes * 0.85, painted, VIOLET, DEEP, ORCHID)
        c.albedo = c.albedo * (0.55 + 0.85 * fur(c.p))[:, None]
    m.part("Body", "Main", trunk, pelt, 620, lambda p: 0.016 * (fur(p) - 0.5), 140)
    # Head: small and round, with dark eyes full of violet and two feathers for feelers
    m.part("Body", "Main", lambda p: ellipsoid(p, (0.385, 0.430, 0), (0.075, 0.066, 0.078)), pelt, 130, lambda p: 0.010 * (fur(p) - 0.5))
    for s in (1, -1):
        m.part("Body", "Main", lambda p, s=s: length(p - T(0.420, 0.445, s * 0.058)) - 0.036, lambda c: (painted(c, DEEP, hexa("140a20"), VIOLET, 0.15), setattr(c, "glow", ORCHID * (0.8 * step(0.40, 0.15, cells(c.p, 60)[0]))[:, None])), 90, density=1.6)
        k.vane("Body", [(0.430, 0.490, s * 0.030, 0.012), (0.560, 0.570, s * 0.130, 0.046), (0.680, 0.560, s * 0.260, 0.040), (0.740, 0.500, s * 0.370, 0.002)], (0.8, 0, -s * 0.7), IVORY, GOLD, tris=130, web=11, thick=0.005, fat=0.03)
        for a, long in ((0.5, 0.17), (1.15, 0.20), (1.8, 0.20)):  # a ruff behind the head
            k.frond("Body", (0.300, 0.440 + 0.080 * sin(a), s * 0.080 * cos(a)), (0.300 - long, 0.450 + 0.190 * sin(a), s * 0.230 * cos(a)), 0.056, hexa("f4ecd2"), (0.3, sin(a), s * cos(a)), 50, 0.0, -2.0, 0.008, hexa("cbb27a"))
        k.sinew("Body", [[(0.250, 0.350, s * 0.080, 0.024), (0.330, 0.250, s * 0.170, 0.017), (0.250, 0.150, s * 0.160, 0.012), (0.290, 0.090, s * 0.150, 0.003)]], 90, 0.006, 0.3)
    # Sacs of spores, packed under the belly and bulging out behind the wings
    sacs = ((0.130, 0.255, 0.085, 0.098), (0.130, 0.255, -0.085, 0.098), (-0.060, 0.215, 0.0, 0.120), (-0.110, 0.285, 0.140, 0.098), (-0.110, 0.285, -0.140, 0.098), (-0.270, 0.245, 0.060, 0.105), (-0.270, 0.245, -0.075, 0.100), (-0.340, 0.335, 0.145, 0.082), (-0.350, 0.335, -0.145, 0.082), (-0.465, 0.290, 0.030, 0.088), (-0.510, 0.350, -0.075, 0.056), (-0.500, 0.355, 0.095, 0.052), (0.020, 0.120, 0.050, 0.070), (-0.170, 0.110, -0.030, 0.068))
    ball = lambda p: torch.stack([length(p - T(*s[:3])) - s[3] for s in sacs], 1)

    def spores(c):
        shine(c, CORE[0])
        which = ball(c.p).argmin(1)
        rel = (c.p - T(*sacs)[which][:, :3]) / T(*sacs)[which][:, 3:]
        first, second, tone = cells(c.p, 34)
        c.glow = mix(CORE[0].expand(len(c.p), 3), hexa("e264f4").expand(len(c.p), 3), step(0.5, -0.8, rel[:, 1] + 0.7 * brush(c.p, 16)))
        c.glow = mix(c.glow, hexa("ffd0ff").expand(len(c.p), 3), step(0.32, 0.12, first) * (tone > 0.35) * 0.9)
        c.glow = c.glow * (0.70 + 0.30 * step(0.0, 0.10, second - first))[:, None]
        two = ball(c.p).topk(2, dim=1, largest=False).values
        c.glow = c.glow * (0.25 + 0.75 * step(0.0, 0.030, two[:, 1] - two[:, 0]))[:, None]
        c.albedo = c.glow * 0.5
    m.part("Body", "Main", lambda p: ball(p).amin(1), spores, 1150, None, 170, 1.2)
    m.node("Muzzle_1", (0.020, 0.040, 0))
    m.node("Muzzle_2", (-0.250, 0.040, 0))
    # Wings: one sheet each, a pointed front lobe and a round one behind it
    root, span = 0.070, 0.980
    at_ = lambda xs, ys: (lambda u, f=PchipInterpolator(xs, ys): torch.from_numpy(f(u.numpy()).astype(np.float32)))
    front = at_((0, 0.15, 0.40, 0.65, 0.85, 1.0), (0.240, 0.350, 0.470, 0.470, 0.350, 0.130))
    back_ = at_((0, 0.15, 0.32, 0.47, 0.60, 0.72, 0.88, 1.0), (-0.060, -0.260, -0.390, -0.380, -0.190, -0.150, -0.080, 0.100))
    for node, s in (("WingL", -1), ("WingR", 1)):
        m.node(node, (0.080, 0.480, s * 0.090))
        far = lambda p, s=s: ((p[:, 2] * s - root) / span).clamp(0, 1)
        level = lambda p, f=far: 0.480 + 0.230 * f(p) - 0.300 * f(p) ** 2 - 0.22 * (p[:, 0] - 0.12) ** 2 + 0.010 * torch.sin(f(p) * 22 + 5 * p[:, 0])
        rear = lambda p, f=far: p[:, 0] - back_(f(p)) - 0.008 * torch.cos(f(p) * 44)
        ahead = lambda p, f=far: front(f(p)) - p[:, 0]

        def sheet(p, s=s, f=far, level=level, rear=rear, ahead=ahead):
            thick = 0.007 + 0.030 * (1 - f(p)) ** 2 * (4 * rear(p) * ahead(p) / 0.35).clamp(0, 1) + 0.010 * bump(ahead(p) - 0.02, 0.025)
            rim = torch.maximum(torch.maximum(-rear(p), -ahead(p)) * 0.7, torch.maximum(root - p[:, 2] * s, p[:, 2] * s - root - span))
            return smax((p[:, 1] - level(p)).abs() - thick, rim, 0.006) * 0.75

        def veins(p, f=far):
            fan = torch.atan2(p[:, 0] - 0.080, f(p) + 0.12)
            return bump(torch.sin(fan * 15) * 0.05 * (f(p) + 0.1), 0.0055)
        spot = lambda p, s=s: length((p - T(0.180, 0, s * 0.640))[:, [0, 2]] * T(1.0, 0.85))
        small = lambda p, s=s: length((p - T(-0.180, 0, s * 0.400))[:, [0, 2]])

        def dust(c, f=far, veins=veins, spot=spot, small=small, rear=rear, ahead=ahead):
            painted(c, mix(hexa("e4ecb4").expand(len(c.p), 3), JADE.expand(len(c.p), 3), step(0.05, 0.45, f(c.p))), hexa("4f8a58"), hexa("c4eeb0"))
            c.albedo = c.albedo * (0.78 + 0.35 * noise(c.p * T(1, 1, 1), 22, 3))[:, None]
            over(c, veins(c.p) * 0.7, painted, hexa("f8f6d8"))
            over(c, step(0.050, 0.030, ahead(c.p)), painted, VIOLET, DEEP, ORCHID)
            over(c, bump(rear(c.p) - 0.150, 0.012) * 0.8, painted, hexa("5c9a50"))
            for ring_, r in ((spot, 0.120), (small, 0.070)):
                d = ring_(c.p) / r
                over(c, step(1.05, 0.95, d), painted, hexa("fdf3c0"))
                over(c, step(0.86, 0.78, d), painted, DEEP)
                over(c, step(0.62, 0.50, d), shine, hexa("c050ff"))
                over(c, step(0.28, 0.16, d), shine, PALE)
            made_of(c, None)
        m.part(node, "Main", sheet, dust, 800, lambda p, v=veins: 0.004 * v(p), 200)

        def hem(c, veins=veins, rear=rear):
            painted(c, CLOTH, CLOTH * 0.55, CLOTH)
            c.albedo = c.albedo * (0.78 + 0.28 * noise(c.p, 24, 2) - 0.22 * veins(c.p) - 0.25 * step(0.020, 0.010, rear(c.p)))[:, None]
        m.part(node, "Team", lambda p, f=far, sheet=sheet, rear=rear: smax(sheet(p) - 0.004, (rear(p) - 0.115 - 0.010 * torch.cos(f(p) * 40)) * 0.7, 0.004), hem, 480, None, 200)
        # Long tails to the back lobe, like a moon moth's
        name, a = f"Loose_Leaf_{1 if s < 0 else 2}", (-0.360, 0.500, s * 0.450)
        a = (a[0], float(level(T(a))), a[2])
        m.hang(name, a, node)
        k.frond(name, a, (-0.900, 0.330, s * 0.520), 0.070, CLOTH, (0.3, 1, 0), 110, 0.15, -1.5, 0.008, sway=True, tip_=1.0)
