"""The other orcs: more meat, more scrap. Weapons are bolted into the flesh that uses them.

Laid out at the Gorefang's size; m.scale makes the bigger ones."""
from math import cos, pi, sin

import torch

from .orc_gorefang import HIDE, RED, TEAM, Orc, flesh, meat, muscle, old_bone, rag, trunk
from .sculpt import (T, along, block, bloody, bone, bump, cloth, cylinder, drape, ellipsoid, hanging, hexa, leather, length, metal, mix, noise, over, rust,
                     sculpture, shine, skin, smax, smin, spline, step, tubes, turned, weathered)

EMBER = hexa("ff7a1e")
IRON = hexa("4c4540")


def at(x, y, z, rx=0, ry=0, rz=0):
    return lambda p: turned(p, (x, y, z), rx, ry, rz)


def scrap_iron(c, colour=IRON, amount=1.4):
    """Black iron going to rust, welded from pieces."""
    weathered(c, colour, amount, "6e3516")
    c.albedo = mix(c.albedo, hexa("7d4320").expand(len(c.p), 3), step(0.52, 0.70, noise(c.p, 11, 4)) * 0.75)


class Horde(Orc):
    """Adds scrap plates, guns, blades and beasts."""

    def plate(self, node, place, half, cut=0.02, taper=(0, 0), team=False, gore=0.26, tris=80, lamp=None, light=EMBER, torn=0.012, density=1.0):
        """A sheet of scrap: dented, patched, bolted at the rim. lamp burns through it."""
        hx, hy, hz = half
        flat = hx if hx < hz else hz

        def face(q):
            return (q[:, 2], q[:, 1], hz, hy) if hx < hz else (q[:, 0], q[:, 1], hx, hy)

        def bolts(q):
            u, v, a, b = face(q)
            rim = torch.minimum((a - u.abs() - 0.022).abs(), (b - v.abs() - 0.022).abs())
            return step(0.012, 0.008, length(torch.stack([(u + v) % 0.075 - 0.0375, rim], 1)))

        def weld(q):
            u, v, a, b = face(q)
            return bump(u - 0.25 * a + 0.35 * v + 0.01 * torch.sin(v * 60), 0.007)

        def shape(p):
            q = place(p)
            wavy = torch.stack([q[:, 0], q[:, 1] + torn * torch.sin((q[:, 0] + q[:, 2]) * 31 + hy * 90), q[:, 2]], 1)
            return block(wavy, half, cut, taper)

        def paint(c):
            q = place(c.p)
            if team:
                weathered(c, TEAM, 1.3, "5b2d14")
                c.albedo = mix(c.albedo, hexa("8a5a3c").expand(len(c.p), 3), step(0.62, 0.70, noise(c.p, 13, 4)) * 0.8)
            else:
                scrap_iron(c)
            c.albedo = mix(c.albedo, hexa("3a2a20").expand(len(c.p), 3), weld(q) * 0.7)
            bloody(c, torch.full((len(c.p),), gore))
            if lamp:
                over(c, lamp(q), hot, light)
        self.m.part(node, "Team" if team else "Main", shape, paint, tris,
                    lambda p: 0.006 * noise(p, 22, 3) + 0.006 * bolts(place(p)) + 0.005 * weld(place(p)) - (0.010 * lamp(place(p)) if lamp else 0), density=density)

    def pipe(self, node, a, b, radius, bore=0.7, light=EMBER, rings=(0.95, 0.5), tris=130, colour=IRON, mouth=0.9):
        """A gun barrel or a chimney, open and glowing at a."""
        f = along(a, b, (0, 1, 0) if abs(a[1] - b[1]) < 0.9 * float(length(T(*a) - T(*b))) else (1, 0, 0))
        long = float(length(T(*a) - T(*b)))

        def run(p):
            q = f(p)
            return q[:, 1] / long + 0.5, length(q[:, [0, 2]]), q[:, 1]

        def hoop(t):
            return torch.stack([step(0.050, 0.042, (t - r).abs()) for r in rings], 1).amax(1)

        def shape(p):
            t, r, y = run(p)
            return smax(smax(r - radius, y.abs() - long / 2, 0.004), -smax(r - radius * bore, long * (mouth - 0.5) - y, 0.003), 0.003)

        def paint(c):
            t, r, y = run(c.p)
            scrap_iron(c, colour)
            over(c, hoop(t), rust)
            over(c, step(radius * bore * 1.02, radius * bore * 0.95, r) * (t > mouth - 0.05), hot, light)
        self.m.part(node, "Main", shape, paint, tris, lambda p: 0.10 * radius * hoop(run(p)[0]) + 0.005 * noise(p, 30, 2))

    def spikes(self, node, paths, tris=60, material=None, gore=0.3):
        """Each path: base, tip, radius."""
        f = tubes([[(*a, r), (*b, 0.002)] for a, b, r in paths])
        self.m.part(node, "Main", f, material or old_bone(gore), tris, lambda p: 0.004 * noise(p * T(1, 0.4, 1), 70, 2))

    def saw(self, node, place, radius, thick=0.016, teeth=14, tris=230):
        """A toothed disc; it turns about its frame's z axis."""
        def outline(q):
            a = torch.atan2(q[:, 1], q[:, 0]) * teeth / (2 * pi)
            return length(q[:, :2]) - radius * (0.86 + 0.16 * (a % 1))

        def paint(c):
            q = place(c.p)
            r = length(q[:, :2])
            rust(c)
            over(c, step(radius * 0.70, radius * 0.80, r) * step(0.35, 0.5, noise(c.p, 50, 3)), metal, hexa("a7a39a"), 0.8, 1.0)
            over(c, step(radius * 0.32, radius * 0.30, r), scrap_iron)
            bloody(c, 0.28 + 0.4 * step(radius * 0.6, radius, r))
        self.m.part(node, "Main", lambda p: smax(outline(place(p)), place(p)[:, 2].abs() - thick * (1.6 - 1.2 * length(place(p)[:, :2]) / radius), 0.003) * 0.8, paint, tris,
                    lambda p: 0.008 * step(radius * 0.32, radius * 0.29, length(place(p)[:, :2])) + 0.004 * noise(p, 40, 2), 130)

    def goggles(self, single=False):
        """Lenses screwed into the face."""
        for z, r in (((0.046, 0.046), (-0.046, 0.030)) if single else ((0.046, 0.036), (-0.046, 0.036))):
            self.m.part("Body", "Main", lambda p, z=z, r=r: cylinder(p, (0.345, 1.208, z), (1, 0.05, 0), r, 0.034, 0.005), lambda c, z=z, r=r: (rust(c), over(c, step(r * 0.78, r * 0.68, length(c.p[:, 1:] - T(1.210, z))) * (c.p[:, 0] > 0.365), shine, RED)), 70, density=1.3)

    def helmet(self, horns=True):
        """An iron pot in the clan's colour, with horns."""
        pot = lambda p: smax(ellipsoid(p, (0.215, 1.225, 0), (0.150, 0.125, 0.122)), 1.232 - p[:, 1] + 0.10 * p[:, 0], 0.008)
        self.m.part("Body", "Team", pot, lambda c: (weathered(c, TEAM, 1.4, "5a3018"), over(c, step(0.013, 0.010, c.p[:, 2].abs()), weathered, TEAM * 0.45), bloody(c, torch.full((len(c.p),), 0.26))), 170, lambda p: 0.005 * noise(p, 30, 3) + 0.007 * step(0.013, 0.010, p[:, 2].abs()))
        if horns:
            self.m.part("Body", "Main", tubes([spline([(0.20, 1.27, s * 0.095, 0.038), (0.20, 1.315, s * 0.185, 0.032), (0.24, 1.40, s * 0.225, 0.018), (0.29, 1.455, s * 0.205, 0.002)]) for s in (1, -1)]), old_bone(0.26), 150, lambda p: 0.005 * torch.sin(p[:, 2] * 150))

    def shoulder(self, s, team=True):
        """Three torn plates and spikes."""
        for k, (y, z, w) in enumerate(((1.225, 0.330, 0.165), (1.150, 0.420, 0.150), (1.060, 0.470, 0.125))):
            self.plate("Body", at(-0.01, y, s * z, rx=-s * (18 + 20 * k)), (w, 0.048, w * 0.75), 0.03, (0.5, 0.4), team and k < 2, tris=80)
        self.spikes("Body", [((x, 1.25, s * 0.36), (x * 1.5, 1.42, s * 0.44), 0.032) for x in (-0.09, 0.03, 0.13)], 80, lambda c: (rust(c), bloody(c, 0.3 + (c.p[:, 1] - 1.3))))

    def gut(self, size=1.0):
        """A great belly, stitched shut, over the trunk."""
        belly = lambda p: smin(ellipsoid(p, (0.085, 0.765, 0), (0.235 * size, 0.205, 0.255 * size)), trunk(p), 0.05)
        cut = lambda p: bump(p[:, 2] - 0.05 - 0.10 * (p[:, 1] - 0.75) - 0.008 * torch.sin(p[:, 1] * 60), 0.009) * step(0.60, 0.63, p[:, 1]) * step(0.93, 0.90, p[:, 1]) * (p[:, 0] > 0.1)
        laces = lambda p: bump(p[:, 1] % 0.045 - 0.0225, 0.006) * step(0.045, 0.040, (p[:, 2] - 0.05).abs()) * step(0.60, 0.63, p[:, 1]) * step(0.93, 0.90, p[:, 1]) * (p[:, 0] > 0.1)
        self.m.part("Body", "Main", belly, lambda c: (flesh(c, 0.28), over(c, cut(c.p), meat), over(c, laces(c.p), leather, HIDE * 0.5)), 460, lambda p: muscle(p) - 0.010 * cut(p) + 0.006 * laces(p), 130)

    def gun(self, node, muzzle, breech, radius, barrels=1, tris=150):
        """A gun of welded pipes with a drum, held or grafted."""
        a, b = T(*muzzle), T(*breech)
        f = along(muzzle, breech, (0, 1, 0))
        out = (a - b) / length(a - b)
        across = torch.linalg.cross(out, T(0, 1.0, 0))
        across, long = across / length(across), float(length(a - b))
        up = torch.linalg.cross(across, out)
        for k in range(barrels):
            turn = 2 * pi * k / barrels + 0.5
            off = (across * cos(turn) + up * sin(turn)) * (radius * 1.25 if barrels > 1 else 0)
            self.pipe(node, tuple((a + off).tolist()), tuple((b + out * long * 0.35 + off).tolist()), radius, tris=tris)
        wide = radius * (2.6 if barrels > 1 else 1.7)
        self.plate(node, lambda p: f(p) - T(0, -long * 0.27, 0), (wide, long * 0.23, wide * 0.8), 0.018, tris=90)
        if barrels > 1:
            self.plate(node, lambda p: f(p) - T(0, long * 0.16, 0), (wide * 0.95, long * 0.035, wide * 0.95), 0.02, team=True, tris=50)

    def iron_legs(self, high=0.46, spread=0.20, size=1.0, team=True):
        """Piston legs on spiked iron feet."""
        for name, s in (("LegL", -1), ("LegR", 1)):
            self.m.node(name, (0, high, s * spread * 0.85))
            z = s * spread
            self.m.part(name, "Main", tubes([[(0, high, z * 0.85, 0.085 * size), (0.05, high * 0.58, z, 0.070 * size), (-0.02, 0.10, z, 0.070 * size)]]), lambda c: (rust(c), bloody(c, torch.full((len(c.p),), 0.25))), 100, lambda p: -0.007 * step(0.3, 0.7, torch.sin(p[:, 1] * 170)))
            self.plate(name, at(0.05, high * 0.74, z, rz=8), (0.110 * size, high * 0.20, 0.110 * size), 0.03, (0.15, 0.1), team, tris=80)
            self.plate(name, at(0.03, high * 0.36, z, rz=-6), (0.100 * size, high * 0.20, 0.105 * size), 0.026, (-0.15, -0.1), tris=80, gore=0.34)
            self.plate(name, at(0.03, 0.050, z), (0.175 * size, 0.050, 0.130 * size), 0.03, (0.6, 0.3), tris=80, gore=0.42, torn=0)
            self.spikes(name, [((0.16 * size, 0.045, z + 0.075 * k * size), (0.275 * size, 0.018, z + 0.095 * k * size), 0.030) for k in (-1, 0, 1)], 70, gore=0.45)
            self.spikes(name, [((0.13, high * 0.62, z), (0.25, high * 0.70, z), 0.032)], 36)


def hot(c, light=EMBER):
    """Fire seen through a hole."""
    shine(c, light)
    c.glow = c.glow * (0.55 + 0.6 * noise(c.p, 24 / c.model.reach, 2))[:, None]


HIDEGREEN, WARRED, WOODEN = hexa("64801f"), hexa("9c2118"), hexa("7a5030")


def greenskin(c):
    """Thick green hide, yellower on top, dark and cool in the creases. No blood or open wounds."""
    skin(c, HIDEGREEN, hexa("465c1a"), 190)
    low = step(0.75, 0.25, c.light)
    c.albedo = c.albedo * (0.80 + 0.45 * noise(c.p, 15, 3))[:, None]
    c.albedo = mix(c.albedo, hexa("26340f").expand(len(c.p), 3), (low * 0.75).clamp(0, 1))
    c.albedo = mix(c.albedo, hexa("9fb23c").expand(len(c.p), 3), step(0.45, 1.0, c.n[:, 1]) * 0.35)


class Raider:
    """Broad, hunched orcs with their heads hung forwards, in plates of scrap painted red and studded with spikes."""

    def __init__(self, m):
        self.m = m

    def flesh(self, node, shape, tris, grid=120, density=1.0):
        self.m.part(node, "Main", shape, greenskin, tris, lambda p: 0.004 * noise(p, 14, 2) + 0.0012 * noise(p, 90, 2), grid, density)

    def scrap(self, node, place, half, cut=0.02, taper=(0, 0), colour=IRON, rim=0.014, tris=60, team=False, density=1.0):
        """A bent plate, painted in the middle and bare along its rim, with a few big rivets."""
        def bare(q):
            sizes = torch.stack([q[:, 0].abs() + taper[0] * q[:, 1] - half[0], q[:, 1].abs() - half[1], q[:, 2].abs() + taper[1] * q[:, 1] - half[2]], 1)
            return step(-rim - 0.004, -rim, sizes.topk(2, 1).values[:, 1] + 0.006 * (noise(q, 45, 2) - 0.5))

        def paint(c):
            q = place(c.p)
            weathered(c, TEAM if team else colour, 1.3, "5a5450")
            over(c, bare(q), weathered, TEAM * 0.45 if team else IRON * 0.9, 1.2)
        self.m.part(node, "Team" if team else "Main", lambda p: block(place(p), half, cut, taper, 0, 0.008), paint, tris, lambda p: 0.004 * bare(place(p)) + 0.004 * noise(p, 26, 3), 90, density)

    def spike(self, node, root, tip, radius, tris=34, colour="b9b2a4"):
        mid = [(a + b) / 2 for a, b in zip(root, tip)]
        self.m.part(node, "Main", tubes([[(*root, radius), (*mid, radius * 0.58), (*tip, 0.002)]]),
                    lambda c: (weathered(c, hexa(colour), 0.9, "6a625a"), over(c, step(0.045, 0.020, length(c.p - T(*root))) * 0.8, weathered, IRON * 0.7)), tris)

    def pad(self, centre, rx, radii, spikes, team=False, tris=230):
        """A dome of scrap over the shoulder: painted panels, a rolled steel rim, spikes on top."""
        place = lambda p: turned(p, centre, rx=rx)
        way = 1 if centre[2] > 0 else -1

        def shape(p):
            q = place(p)
            turn = torch.atan2(q[:, 2], q[:, 0])
            return smax(ellipsoid(q, (0, 0, 0), radii), -q[:, 1] - 0.030 + 0.012 * torch.sin(turn * 5), 0.012)
        rim = lambda q: step(0.012, 0.006, q[:, 1] + 0.012 * torch.sin(torch.atan2(q[:, 2], q[:, 0]) * 5) * -1)
        seams = lambda q: torch.maximum(bump(q[:, 0] - 0.055 + 0.15 * q[:, 2], 0.005), bump(q[:, 0] + 0.060 + 0.1 * q[:, 2], 0.005)) * (1 - rim(q))

        def paint(c):
            q = place(c.p)
            weathered(c, TEAM if team else WARRED, 1.3, "6a625a")
            bare = step(0.60, 0.66, noise(q, 17, 4))
            over(c, torch.maximum(bare, rim(q)), weathered, TEAM * 0.42 if team else IRON * 1.1, 1.1)
            c.albedo = c.albedo * (1 - 0.65 * seams(q))[:, None]
        self.m.part("Body", "Team" if team else "Main", shape, paint, tris, lambda p: 0.010 * rim(place(p)) - 0.004 * seams(place(p)) + 0.004 * noise(p, 22, 3), 120)
        for x, z, long in spikes:  # they stand on the dome, leaning outwards
            y = radii[1] * (1 - (x / radii[0]) ** 2 - (z / radii[2]) ** 2) ** 0.5
            out = T(x / radii[0] ** 2, y / radii[1] ** 2, z / radii[2] ** 2)
            out = out / length(out)
            back = turned(torch.eye(3), (0, 0, 0), rx=rx)  # rows: the local axes of the world's
            root, tip = T(x, y, z) - out * 0.02, T(x, y, z) + out * long
            self.spike("Body", tuple((back @ root + T(*centre)).tolist()), tuple((back @ tip + T(*centre)).tolist()), 0.030)

    def head(self, centre):
        """Bald, all brow and jaw, with big tusks and long ears."""
        up = lambda p: (p - T(*centre)) / 1.12
        skull = lambda q: ellipsoid(q, (-0.020, 0.030, 0), (0.118, 0.112, 0.098))
        jaw = tubes([[(0.000, -0.055, 0.074, 0.040), (0.088, -0.088, 0.054, 0.040)], [(0.000, -0.055, -0.074, 0.040), (0.088, -0.088, -0.054, 0.040)], [(0.090, -0.088, 0.050, 0.040), (0.090, -0.088, -0.050, 0.040)],
                     [(0.075, 0.000, 0.052, 0.036), (0.075, 0.000, -0.052, 0.036)]], 0.02)
        brow = tubes([[(0.040, 0.066, 0.088, 0.022), (0.098, 0.050, 0.050, 0.027), (0.118, 0.022, 0.010, 0.022), (0.118, 0.022, -0.010, 0.022), (0.098, 0.050, -0.050, 0.027), (0.040, 0.066, -0.088, 0.022)]], 0.01)
        nose = tubes([[(0.098, 0.020, 0, 0.014), (0.122, -0.008, 0, 0.021)], [(0.112, -0.012, 0.018, 0.014), (0.112, -0.012, -0.018, 0.014)]], 0.012)
        mouth = lambda q: smax(torch.maximum((q[:, 1] + 0.046 - 1.2 * q[:, 2] ** 2).abs() - 0.019, q[:, 2].abs() - 0.058), 0.070 - q[:, 0], 0.004)
        whole = lambda q: smin(smin(smin(skull(q), jaw(q), 0.03), brow(q), 0.012), nose(q), 0.010)

        def paint(c):
            greenskin(c)
            q = up(c.p)
            hole = step(0.006, 0.0, mouth(q))
            socket = bump(length(torch.stack([(q[:, 1] - 0.018) * 1.3, q[:, 2].abs() - 0.044], 1)), 0.020) * (q[:, 0] > 0.05)
            c.albedo = mix(c.albedo, hexa("141808").expand(len(c.p), 3), socket * 0.85)
            c.albedo = mix(c.albedo, hexa("30100c").expand(len(c.p), 3), hole)
        self.m.part("Body", "Main", lambda p: smax(whole(up(p)), -mouth(up(p)), 0.005) * 1.12, paint, 480, lambda p: 0.003 * noise(p, 26, 2) - 0.004 * bump((up(p)[:, 1] - 0.070 - 0.02 * torch.sin(up(p)[:, 2] * 40)).abs() % 0.022 - 0.011, 0.003) * step(0.03, 0.06, up(p)[:, 0]) * step(0.055, 0.065, up(p)[:, 1]), 140, 1.6)
        eye = lambda p: torch.minimum(ellipsoid(up(p), (0.100, 0.013, 0.046), (0.019, 0.0130, 0.021)), ellipsoid(up(p), (0.100, 0.013, -0.046), (0.019, 0.0130, 0.021))) * 1.12
        self.m.part("Body", "Main", eye, lambda c: (shine(c, hexa("ffb52e")), over(c, step(0.006, 0.004, (up(c.p)[:, 2].abs() - 0.044).abs()), shine, hexa("5a1200"))), 60, density=1.6)
        teeth = []
        for k in range(-3, 4):
            teeth.append([(0.112 - 0.0035 * k * k, -0.072, k * 0.0150, 0.0085), (0.116 - 0.0035 * k * k, -0.046, k * 0.0150, 0.0050)])
        for k in (-2, -1, 1, 2):
            teeth.append([(0.100 - 0.0035 * k * k, -0.022, k * 0.0150, 0.0085), (0.104 - 0.0035 * k * k, -0.044, k * 0.0150, 0.0050)])
        ivory = lambda c: painted_bone(c)
        self.m.part("Body", "Main", lambda p, f=tubes(teeth, 0.002): f(up(p)) * 1.12, ivory, 170, density=1.2)
        tusks = [spline([(0.098, -0.080, s * 0.066, 0.021), (0.134, -0.066, s * 0.084, 0.019), (0.148, -0.030, s * 0.090, 0.012), (0.142, 0.012, s * 0.086, 0.002)]) for s in (1, -1)]
        self.m.part("Body", "Main", lambda p, f=tubes(tusks, 0.002): f(up(p)) * 1.12, ivory, 130, density=1.3)
        for s in (1, -1):
            ear = grown_ear(s)
            self.m.part("Body", "Main", lambda p, f=ear: f(up(p)) * 1.12, greenskin, 80)


def ellipsoid_of(centre, radii):
    return lambda p: ellipsoid(p, centre, radii)


def grown_ear(s):
    out = tubes([spline([(-0.010, 0.020, s * 0.085, 0.026), (-0.040, 0.050, s * 0.140, 0.026), (-0.085, 0.080, s * 0.200, 0.003)])], 0.01)
    dip = tubes([spline([(0.018, 0.026, s * 0.100, 0.014), (-0.014, 0.055, s * 0.146, 0.015), (-0.060, 0.080, s * 0.190, 0.003)])], 0.01)
    return lambda q: smax(out(q), -dip(q), 0.004)


def painted_bone(c):
    bone(c)
    c.albedo = mix(c.albedo, hexa("efe2bd").expand(len(c.p), 3), step(0.2, 0.8, c.light) * 0.5)


@sculpture
def orc_gretchin_raider(m):
    """The horde's common fighter: a stooping green brute in red scrap with a cleaver on a long haft."""
    m.thrift = 0.95
    k = Raider(m)
    m.node("ArmL", (0.02, 1.03, -0.29))
    m.node("ArmR", (0.02, 1.03, 0.29))
    m.node("LegL", (-0.04, 0.56, -0.12))
    m.node("LegR", (-0.04, 0.56, 0.12))

    # A slab of a back, the neck thrust forwards
    frame = tubes([spline([(-0.05, 0.56, 0, 0.140), (-0.045, 0.72, 0, 0.145), (0.00, 0.89, 0, 0.165), (0.08, 1.03, 0, 0.130), (0.20, 1.09, 0, 0.095)]),
                   [(-0.02, 0.99, 0.06, 0.145), (0.02, 1.03, 0.24, 0.115)], [(-0.02, 0.99, -0.06, 0.145), (0.02, 1.03, -0.24, 0.115)]], 0.04)
    brawn = [ellipsoid_of((0.140, 0.955, s * 0.098), (0.085, 0.088, 0.112)) for s in (1, -1)] + [
        ellipsoid_of((0.095, 0.715, 0), (0.135, 0.130, 0.160)), ellipsoid_of((0.115, 0.835, 0.062), (0.080, 0.045, 0.072)), ellipsoid_of((0.115, 0.835, -0.062), (0.080, 0.045, 0.072)),
        ellipsoid_of((0.000, 0.830, 0.150), (0.100, 0.130, 0.075)), ellipsoid_of((0.000, 0.830, -0.150), (0.100, 0.130, 0.075))]

    def torso(p):
        d = frame(p)
        for lump in brawn:
            d = smin(d, lump(p), 0.012)
        return d
    k.flesh("Body", torso, 460, 140)
    k.head((0.295, 1.135, 0))

    # Red scrap: a great spiked pad on the right, a smaller one in the team's colour on the left, a plate over the back
    k.pad((0.000, 1.105, 0.330), 16, (0.185, 0.150, 0.170), ((0.075, 0.02, 0.13), (-0.065, 0.045, 0.15), (0.015, 0.110, 0.13), (0.000, -0.060, 0.17)))
    k.pad((0.010, 1.095, -0.325), -18, (0.160, 0.120, 0.145), ((0.055, -0.03, 0.10), (-0.055, -0.035, 0.12)), True, 190)
    k.scrap("Body", at(-0.150, 1.080, 0, rz=38), (0.055, 0.135, 0.165), 0.050, (0, 0.15), WARRED, 0.018, 90)
    for x, y, z, tx, ty in ((-0.150, 1.205, 0.085, -0.230, 1.400), (-0.150, 1.205, -0.085, -0.230, 1.390), (-0.215, 1.080, 0.0, -0.375, 1.200)):
        k.spike("Body", (x, y, z), (tx, ty, z * 1.3), 0.032)

    # Straps across the chest, a wide belt, a buckle and hip plates
    m.part("Body", "Main", tubes([spline([(0.075, 1.080, 0.200, 0.022), (0.185, 0.960, 0.080, 0.022), (0.205, 0.820, -0.055, 0.022), (0.130, 0.700, -0.160, 0.022)])]), lambda c: leather(c, HIDE), 90)
    k.scrap("Body", at(0.205, 0.895, 0.015, rx=-48), (0.018, 0.034, 0.034), 0.010, colour=IRON * 1.2, tris=36)
    hips = lambda p: ellipsoid(p, (0.005, 0.620, 0), (0.205, 0.260, 0.205))
    m.part("Body", "Main", lambda p: smax(hips(p), (p[:, 1] - 0.610).abs() - 0.050, 0.012), lambda c: leather(c, HIDE * 0.75), 150, lambda p: 0.005 * noise(p, 40, 2) + 0.004 * bump((p[:, 1] - 0.610).abs() - 0.040, 0.004))
    k.scrap("Body", at(0.208, 0.610, 0), (0.018, 0.052, 0.058), 0.016, colour=IRON * 1.3, tris=50)
    for s in (1, -1):
        k.scrap("Body", at(0.020, 0.500, s * 0.262, rx=-s * 16), (0.115, 0.110, 0.024), 0.030, (-0.15, 0), WARRED if s > 0 else IRON, tris=60)
        k.scrap("Body", at(-0.215, 0.520, s * 0.085, rz=-14), (0.024, 0.095, 0.078), 0.024, colour=IRON * 0.9, tris=44)

    # Ragged cloth in the team's colour, before and behind
    for name, sheet in (("Loose_Loincloth_1", drape(0.575, 0.235, (0.085, 0.105), (-0.205, -0.245), 0.05, 6, 0.012, lambda u: 0.07 * torch.sin(u * 8 + 1).abs(), True, 8, 7)),
                        ("Loose_Cape_1", drape(1.040, 0.330, (0.150, 0.235), (-0.205, -0.360), 0.10, 9, 0.024, lambda u: 0.12 * torch.sin(u * 7).abs() + 0.03 * torch.sin(u * 23), rows=8, cols=12))):
        m.hang(name, sheet.pivot)
        m.part(name, "Team", sheet.shape, lambda c: (cloth(c, TEAM, 1.0), setattr(c, "albedo", c.albedo * (1 - 0.45 * bump(noise(c.p * T(1, 0.3, 1), 24) - 0.5, 0.03))[:, None])), 0, sway=sheet.sway, sheet=sheet.sheet)

    # Arms like hams, banded bracers, fists
    for node, s, elbow, hand in (("ArmL", -1, (-0.010, 0.800, -0.420), (0.190, 0.700, -0.335)), ("ArmR", 1, (-0.050, 0.790, 0.430), (0.165, 0.690, 0.375))):
        k.flesh(node, tubes([[(0.02, 1.03, s * 0.290, 0.105), (0.030, 0.915, s * 0.372, 0.106), (*elbow, 0.066)], [(-0.045, 0.930, s * 0.375, 0.082), (*elbow, 0.070)], [(*elbow, 0.078), (*hand, 0.060)]], 0.012), 210)
        fore = along(elbow, hand)
        band = lambda q: step(0.046, 0.050, q[:, 1].abs())
        m.part(node, "Main", lambda p, f=fore: smax(length(f(p)[:, [0, 2]]) - 0.096 - 0.18 * f(p)[:, 1], f(p)[:, 1].abs() - 0.074, 0.010) * 0.92,
               lambda c, f=fore: (weathered(c, IRON * 0.9, 1.3), over(c, band(f(c.p)), weathered, IRON * 1.35, 1.0)), 120, lambda p, f=fore: 0.006 * band(f(p)) + 0.004 * noise(p, 28, 3))
        root = T(*elbow) * 0.75 + T(*hand) * 0.25
        k.spike(node, tuple((root + T(-0.045, -0.04, s * 0.055)).tolist()), tuple((root + T(-0.115, -0.085, s * 0.150)).tolist()), 0.026)
        fingers = [[(hand[0] + 0.015, hand[1], hand[2] - 0.022, 0.052), (hand[0] + 0.015, hand[1], hand[2] + 0.022, 0.052)]] + [
            [(hand[0] + 0.040, hand[1] + 0.040, hand[2] + z, 0.023), (hand[0] + 0.080, hand[1] + 0.012, hand[2] + z, 0.023), (hand[0] + 0.062, hand[1] - 0.034, hand[2] + z, 0.021)] for z in (-0.050, -0.017, 0.017, 0.050)]
        k.flesh(node, tubes(fingers, 0.007), 170)

    # The cleaver: a notched slab on a wooden haft, flat to the sides, its edge down and forwards
    a, b = (-0.115, 0.560, 0.375), (0.560, 0.955, 0.375)
    haft = along(b, a, (0.5, -0.85, 0))  # x towards the edge, y towards the head
    m.part("ArmR", "Main", lambda p: cylinder(haft(p), (0, 0, 0), (0, 1, 0), 0.027, 0.390, 0.008), lambda c: (leather(c, WOODEN), over(c, step(0.0, 0.3, torch.sin(haft(c.p)[:, 1] * 75)) * (haft(c.p)[:, 1].abs() < 0.17), leather, HIDE * 0.8)), 90,
           lambda p: 0.005 * torch.sin(haft(p)[:, 1] * 150))
    head = lambda p: (haft(p) - T(0.090, 0.345, 0)) / 1.22

    def outline(q):
        y = q[:, 1] + 0.175
        teeth = 0.030 * ((y % 0.070) / 0.070)
        flat = torch.stack([q[:, 0] - 0.140 - 0.20 * q[:, 1] - teeth + 0.015, -q[:, 0] - 0.110, q[:, 1].abs() - 0.170, (q[:, 1] - q[:, 0] - 0.235) * 0.7], 1).amax(1)
        return smax(flat, 0.022 - length(q[:, :2] - T(-0.055, 0.110)), 0.003)
    slab = lambda q: smax(outline(q) * 0.85, q[:, 2].abs() - 0.021 + 0.16 * (q[:, 0] - 0.050).clamp(min=0), 0.003) * 0.9

    def steel(c):
        q = head(c.p)
        weathered(c, IRON * 1.35, 1.4, "5a4a40")
        over(c, step(0.048, 0.056, q[:, 0]), metal, hexa("c9c6bf"), 0.8, 0.9)
        over(c, step(0.60, 0.66, noise(c.p, 15, 4)) * step(0.075, 0.055, q[:, 0]), weathered, WARRED * 0.9, 1.2)
    m.part("ArmR", "Main", lambda p: slab(head(p)) * 1.22, steel, 260, lambda p: 0.004 * noise(p, 24, 3) * step(0.06, 0.04, head(p)[:, 0]), 170)
    for y in (0.190, 0.395):
        k.scrap("ArmR", lambda p, y=y: haft(p) - T(0.004, y - 0.03, 0), (0.044, 0.018, 0.038), 0.012, colour=IRON * 0.8, rim=0, tris=36)

    # Short bowed legs in hide and iron
    for name, s in (("LegL", -1), ("LegR", 1)):
        x, z = 0.055 * s, s * 0.235
        m.part(name, "Main", tubes([[(-0.04, 0.55, s * 0.12, 0.118), (0.090 + x, 0.340, z, 0.086), (-0.030 + x, 0.130, z, 0.072)]], 0.02), lambda c: leather(c, hexa("3a302b")), 150, lambda p: 0.006 * noise(p * T(1, 2.5, 1), 20, 2))
        k.scrap(name, at(0.160 + x, 0.350, z, rz=-8), (0.034, 0.080, 0.080), 0.030, (0, 0.12), WARRED, 0.014, 70)
        k.spike(name, (0.180 + x, 0.365, z), (0.275 + x, 0.410, z), 0.022, 30)
        k.scrap(name, at(0.050 + x, 0.180, z, rz=-14), (0.052, 0.090, 0.086), 0.030, (0, -0.05), IRON * 0.95, 0.012, 70)
        foot = lambda p, x=x, z=z: smax(ellipsoid(p, (0.060 + x, 0.020, z), (0.180, 0.105, 0.105)), -p[:, 1], 0.008)
        m.part(name, "Main", foot, lambda c, x=x: (leather(c, HIDE * 0.55), over(c, step(0.180 + x, 0.186 + x, c.p[:, 0]), weathered, IRON, 1.3)), 150, lambda p, x=x: 0.006 * step(0.180 + x, 0.186 + x, p[:, 0]))


@sculpture
def orc_warbrute(m):
    """A wall of fat and iron that swings an engine block on a girder."""
    m.thrift = 0.9
    m.scale = 1.22, 1.16, 1.24
    o = Horde(m)
    o.gut(1.1)
    o.head()
    o.helmet()
    o.belt()
    o.banner(0.30, 0.26, -0.34)
    for s in (1, -1):
        o.shoulder(s)
    o.plate("Body", at(0.215, 0.985, 0.0, rz=-16), (0.026, 0.085, 0.215), 0.02, (0, 0.1), tris=80)
    o.skull((0.250, 0.985, 0.0), 0, 0, 1.1)
    o.fist()
    m.node("ArmR", (0, 1.06, 0.34))
    m.part("ArmR", "Main", tubes([[(0, 1.05, 0.34, 0.130), (0.0, 0.92, 0.44, 0.120)], [(0.0, 0.92, 0.44, 0.115), (0.03, 0.76, 0.48, 0.098)], [(0.03, 0.75, 0.48, 0.110), (0.20, 0.64, 0.46, 0.090)], [(0.22, 0.625, 0.455, 0.085), (0.26, 0.61, 0.45, 0.080)]], 0.03), lambda c: flesh(c, 0.34), 280, muscle)
    girder = along((0.62, 1.10, 0.30), (0.17, 0.46, 0.50), (1, 0, 0))
    m.part("ArmR", "Main", lambda p: smin(block(girder(p), (0.036, 0.40, 0.012), 0.003), torch.minimum(block(girder(p) - T(0.034, 0, 0), (0.010, 0.40, 0.036), 0.003), block(girder(p) + T(0.034, 0, 0), (0.010, 0.40, 0.036), 0.003)), 0.004), lambda c: (rust(c), bloody(c, torch.full((len(c.p),), 0.35))), 110, lambda p: 0.004 * noise(p, 40, 2))
    top = lambda p: girder(p) - T(0, 0.38, 0)
    o.plate("ArmR", top, (0.150, 0.110, 0.110), 0.03, gore=0.55, tris=110)
    o.plate("ArmR", lambda p: top(p) - T(0, 0.115, 0), (0.115, 0.022, 0.085), 0.012, team=True, gore=0.5, tris=50)
    for s in (1, -1):
        for v in (-0.055, 0.055):
            m.part("ArmR", "Main", lambda p, s=s, v=v: tubes([[(s * 0.14, v, 0, 0.036), (s * 0.25, v * 1.3, 0, 0.002)]])(top(p)), lambda c: (rust(c), bloody(c, torch.full((len(c.p),), 0.6))), 36)
    o.legs()


@sculpture
def orc_scrapshot(m):
    """Three pipes and a drum of nails, grafted on at the elbow."""
    m.thrift = 0.9
    m.scale = 1.14, 1.14, 1.18
    o = Horde(m)
    o.torso()
    o.head()
    o.goggles()
    o.crown()
    o.shoulder(1)
    o.belt()
    o.banner(0.28, 0.26, -0.33)
    o.stump(pivot=True)
    o.gun("ArmR", (0.72, 0.700, 0.440), (0.16, 0.690, 0.475), 0.032, 3, 90)
    drum = at(0.30, 0.600, 0.475)
    m.part("ArmR", "Team", lambda p: cylinder(drum(p), (0, 0, 0), (0, 0, 1), 0.092, 0.050, 0.010), lambda c: (weathered(c, TEAM, 1.4, "5b2d14"), over(c, step(0.030, 0.026, length(drum(c.p)[:, :2])), weathered, TEAM * 0.4)), 90, lambda p: 0.005 * noise(p, 30, 2) - 0.007 * step(0.4, 0.8, torch.sin(torch.atan2(drum(p)[:, 1], drum(p)[:, 0]) * 9)))
    o.fist()
    o.legs()


@sculpture
def orc_boomshoota(m):
    """A rack of rockets strapped across the hump."""
    m.thrift = 0.9
    m.scale = 1.14, 1.10, 1.16
    o = Horde(m)
    o.torso()
    o.head()
    o.goggles(True)
    o.belt()
    o.banner(0.24, 0.27, -0.35)
    o.plate("Body", at(0.0, 1.13, 0.40, rx=-28), (0.145, 0.042, 0.105), 0.03, (0.5, 0.4), tris=60)
    m.node("Turret", (-0.05, 1.20, -0.16))
    o.plate("Turret", at(-0.05, 1.335, -0.21, rz=8), (0.235, 0.115, 0.165), 0.02, team=True, tris=110)
    face = at(-0.05, 1.335, -0.21, rz=8)
    for y in (0.055, -0.055):
        for z in (-0.082, 0.082):
            o_mid = lambda p, y=y, z=z: face(p) - T(0.0, y, z)
            m.part("Turret", "Main", lambda p, f=o_mid: cylinder(f(p), (0.235, 0, 0), (1, 0, 0), 0.049, 0.045, 0.006), lambda c: scrap_iron(c), 56)
            m.part("Turret", "Main", lambda p, f=o_mid: tubes([[(0.25, 0, 0, 0.036), (0.30, 0, 0, 0.034), (0.375, 0, 0, 0.003)]])(f(p)), lambda c, f=o_mid: (rust(c), over(c, step(0.285, 0.292, f(c.p)[:, 0]), shine, RED * 0.9), over(c, step(0.33, 0.335, f(c.p)[:, 0]), rust)), 60, density=1.2)
    o.spikes("Turret", [((x, 1.43, -0.21 + z), (x - 0.03, 1.55, -0.21 + z * 1.5), 0.024) for x in (-0.18, 0.05) for z in (-0.13, 0.13)], 80, rust)
    o.fist()
    o.stump()
    o.gun("ArmR", (0.52, 0.640, 0.450), (0.15, 0.690, 0.475), 0.060, 1, 110)
    o.legs()


@sculpture
def orc_deadeye(m):
    """One huge lens for an eye and a harpoon gun as long as he is."""
    m.thrift = 0.9
    m.scale = 1.10, 1.12, 1.12
    o = Horde(m)
    o.torso()
    o.head()
    o.goggles(True)
    m.part("Body", "Main", tubes([spline([(0.33, 1.25, 0.05, 0.016), (0.25, 1.33, 0.07, 0.016), (0.10, 1.30, 0.09, 0.016), (0.0, 1.20, 0.10, 0.016)])]), lambda c: scrap_iron(c), 80, lambda p: 0.005 * torch.sin(p[:, 0] * 200))
    hood = lambda p: smax(ellipsoid(p, (0.185, 1.225, 0), (0.158, 0.135, 0.132)), p[:, 0] - 0.265 + 0.8 * (1.24 - p[:, 1]), 0.01)
    m.part("Body", "Team", hood, lambda c: rag(c, 0.26), 180, lambda p: 0.006 * noise(p, 28, 2))
    o.belt()
    o.banner(0.12, 0.33, -0.40)
    o.plate("Body", at(0.0, 1.13, -0.39, rx=28), (0.140, 0.040, 0.100), 0.03, (0.5, 0.4), tris=60)
    o.stump()
    o.gun("ArmR", (0.88, 0.755, 0.330), (0.10, 0.690, 0.475), 0.036, 1, 150)
    tip = along((1.13, 0.776, 0.284), (0.80, 0.749, 0.345), (0, 1, 0))
    m.part("ArmR", "Main", lambda p: torch.minimum(length(tip(p)[:, [0, 2]]) - 0.014 + 0.3 * (tip(p)[:, 1] - 0.14).clamp(min=0) + (tip(p)[:, 1].abs() - 0.17).clamp(min=0), torch.stack([tip(p)[:, 2].abs() - 0.010, tip(p)[:, 0].abs() - 0.42 * (0.165 - tip(p)[:, 1]), 0.045 - tip(p)[:, 1] + 0.3 * tip(p)[:, 0].abs()], 1).amax(1)) * 0.8, lambda c: (metal(c, hexa("a7a39a"), 0.8, 1.0), bloody(c, torch.full((len(c.p),), 0.55))), 110)
    o.plate("ArmR", at(0.34, 0.815, 0.430, ry=10), (0.095, 0.026, 0.026), 0.010, tris=40, torn=0)
    m.part("ArmR", "Main", tubes([spline([(0.40, 0.70, 0.43, 0.014), (0.50, 0.58, 0.42, 0.014), (0.66, 0.60, 0.39, 0.014), (0.78, 0.72, 0.35, 0.012)])]), lambda c: leather(c, HIDE * 1.4), 80, lambda p: 0.006 * torch.sin(p[:, 0] * 260))
    o.fist()
    o.legs()


@sculpture
def orc_crusher(m):
    """Two iron claws, big enough to fold a vehicle, on arms that never stopped growing."""
    m.thrift = 0.95
    m.scale = 1.48, 1.52, 1.50
    m.reach = 1.35
    o = Horde(m)
    o.gut(0.95)
    o.head()
    o.crown()
    o.belt()
    o.banner(0.30, 0.26, -0.34)
    for s in (1, -1):
        o.shoulder(s)
    o.pipe("Body", (-0.25, 1.42, 0.09), (-0.16, 1.02, 0.08), 0.045, tris=90)
    o.pipe("Body", (-0.25, 1.36, -0.09), (-0.16, 1.02, -0.08), 0.045, tris=90)
    for node, s in (("ArmL", -1), ("ArmR", 1)):
        m.node(node, (0, 1.05, s * 0.34))
        m.part(node, "Main", tubes([[(0, 1.05, s * 0.34, 0.128), (0.02, 0.82, s * 0.46, 0.120)], [(0.02, 0.82, s * 0.46, 0.110), (0.14, 0.66, s * 0.45, 0.100)]], 0.03), lambda c: (flesh(c, 0.34), over(c, step(0.10, 0.13, c.p[:, 0]), meat)), 220, muscle)
        wrist = at(0.215, 0.590, s * 0.440, rz=-36)
        o.plate(node, wrist, (0.115, 0.095, 0.115), 0.03, team=True, tris=90, gore=0.36)
        for up in (1, -1):
            jaw = lambda p, up=up: (wrist(p) - T(0.10, 0, 0)) * T(1, up, 1)
            hook = tubes([spline([(0.0, 0.055, 0, 0.052), (0.115, 0.125, 0, 0.050), (0.235, 0.100, 0, 0.038), (0.315, 0.020, 0, 0.006)])])
            m.part(node, "Main", lambda p, j=jaw: smax(hook(j(p)), j(p)[:, 2].abs() - 0.036, 0.006), lambda c, j=jaw: (rust(c), over(c, step(0.02, 0.0, j(c.p)[:, 1] - 0.09 + 0.8 * (j(c.p)[:, 0] - 0.10).abs()), metal, hexa("a7a39a"), 0.8, 1.0), bloody(c, 0.35 + 0.8 * j(c.p)[:, 0].clamp(0, 0.3))), 140, lambda p: 0.005 * noise(p, 36, 2))
            m.part(node, "Main", lambda p, j=jaw: tubes([[(x, 0.085, 0, 0.022), (x + 0.012, 0.028, 0, 0.002)] for x in (0.09, 0.15, 0.21)])(j(p)), old_bone(0.5), 60)
    o.legs()


@sculpture
def orc_bombardier(m):
    """Carries the gun, the crew and the shells: all three are him."""
    m.thrift = 0.95
    m.scale = 1.46, 1.33, 1.46
    m.reach = 1.35
    o = Horde(m)
    o.gut(1.0)
    o.head()
    o.goggles()
    o.belt()
    o.shoulder(1)
    o.plate("Body", at(-0.205, 0.90, 0, rz=8), (0.045, 0.165, 0.200), 0.02, tris=70)
    m.node("Turret", (-0.10, 1.20, 0))
    o.plate("Turret", at(-0.12, 1.250, 0), (0.150, 0.060, 0.170), 0.024, tris=70)
    for s in (1, -1):
        o.plate("Turret", at(-0.09, 1.370, s * 0.165), (0.125, 0.120, 0.024), 0.02, (0.4, 0), True, tris=70)
    o.pipe("Turret", (0.44, 1.62, 0), (-0.30, 1.31, 0), 0.132, 0.72, rings=(0.95, 0.60, 0.25), tris=300)
    o.spikes("Turret", [((0.34, 1.60 + 0.125 * sin(a), 0.135 * cos(a)), (0.40, 1.68 + 0.22 * sin(a), 0.23 * cos(a)), 0.028) for a in (0, pi / 3, 2 * pi / 3, pi, 4 * pi / 3, 5 * pi / 3)], 130)
    o.fist()
    m.node("ArmR", (0, 1.06, 0.34))
    m.part("ArmR", "Main", tubes([[(0, 1.05, 0.34, 0.120), (0.0, 0.90, 0.44, 0.110)], [(0.0, 0.90, 0.44, 0.100), (0.05, 0.74, 0.46, 0.095)], [(0.05, 0.74, 0.46, 0.095), (0.24, 0.68, 0.40, 0.078)]], 0.03), lambda c: flesh(c, 0.32), 220, muscle)
    shell = along((0.30, 0.98, 0.37), (0.30, 0.68, 0.37), (1, 0, 0))
    m.part("ArmR", "Main", lambda p: tubes([[(0, -0.13, 0, 0.078), (0, 0.05, 0, 0.078), (0, 0.17, 0, 0.004)]])(shell(p)), lambda c: (rust(c), over(c, step(0.012, 0.009, (shell(c.p)[:, 1] - 0.035).abs()), shine, RED)), 90)
    o.legs()


@sculpture
def orc_dreadnought(m):
    """What is left of a champion, riveted into a can with a tar gun over a saw for each arm."""
    m.scale = 1.44, 1.42, 1.42
    m.reach = 1.35
    o = Horde(m)
    o.plate("Body", at(-0.02, 0.800, 0), (0.220, 0.270, 0.255), 0.09, (0.05, 0.05), True, tris=170, gore=0.30)
    # The tank with the champion in it
    window = lambda p: length((p - T(0.20, 0.930, 0)) * T(1, 1, 0.80)) - 0.115
    m.part("Body", "Main", lambda p: smax(window(p), 0.13 - p[:, 0], 0.01), lambda c: (flesh(c, 0.55), over(c, step(0.026, 0.020, length(torch.stack([c.p[:, 1] - 0.955, c.p[:, 2].abs() - 0.050], 1))), shine, RED), over(c, bump(c.p[:, 1] - 0.895 - 0.012 * torch.sin(c.p[:, 2] * 200), 0.008) * step(0.075, 0.07, c.p[:, 2].abs()), lambda k: setattr(k, "albedo", hexa("1a0c08").expand(len(k.p), 3)))), 130, muscle, density=1.3)
    m.part("Body", "Main", tubes([[(0.225, 0.80, z, 0.018), (0.315 - 0.5 * abs(z), 0.93, z, 0.018), (0.225, 1.05, z, 0.018)] for z in (-0.095, 0.0, 0.095)] + [[(0.235, y, -0.13, 0.018), (0.285, y, 0, 0.018), (0.235, y, 0.13, 0.018)] for y in (0.815, 1.04)]), lambda c: (rust(c), bloody(c, torch.full((len(c.p),), 0.3))), 220)
    o.plate("Body", at(0.215, 0.645, 0, rz=8), (0.030, 0.085, 0.165), 0.02, tris=70, lamp=lambda q: step(0.055, 0.050, q[:, 1].abs()) * step(0.125, 0.12, q[:, 2].abs()) * step(-0.2, 0.2, torch.sin(q[:, 2] * 125)) * (q[:, 0] > 0))
    o.plate("Body", at(-0.02, 1.090, 0), (0.180, 0.040, 0.205), 0.04, (0.8, 0.8), tris=80)
    for s in (1, -1):
        o.pipe("Body", (-0.24, 1.34, s * 0.12), (-0.17, 0.75, s * 0.12), 0.050, tris=100)
        o.plate("Body", at(-0.01, 1.030, s * 0.335, rx=-s * 14), (0.145, 0.070, 0.105), 0.03, (0.4, 0.3), s < 0, tris=80)
        o.spikes("Body", [((x, 1.08, s * 0.35), (x * 1.4, 1.24, s * 0.41), 0.030) for x in (-0.08, 0.06)], 50, rust)
    o.skull((0.02, 1.155, 0.0), 0, 0, 1.3)
    for node, s in (("ArmL", -1), ("ArmR", 1)):
        m.node(node, (0, 0.98, s * 0.33))
        m.part(node, "Main", tubes([[(0, 0.98, s * 0.33, 0.070), (0.0, 0.76, s * 0.40, 0.062), (0.17, 0.66, s * 0.40, 0.058)]]), lambda c: (rust(c), bloody(c, torch.full((len(c.p),), 0.3))), 120, lambda p: -0.007 * step(0.3, 0.7, torch.sin((p[:, 1] - p[:, 0]) * 170)))
        o.plate(node, at(0.06, 0.740, s * 0.405, rz=-28), (0.105, 0.065, 0.075), 0.02, team=True, tris=70)
        o.pipe(node, (0.56, 0.640, s * 0.40), (0.16, 0.665, s * 0.40), 0.080, 0.74, RED, tris=170)
        o.saw(node, at(0.315, 0.535, s * 0.40), 0.165, tris=200)
    m.part("ArmR", "Main", tubes([spline([(0.30, 0.73, 0.42, 0.024), (0.18, 0.86, 0.46, 0.024), (0.0, 0.88, 0.42, 0.024), (-0.14, 0.80, 0.30, 0.024)])]), lambda c: leather(c, HIDE * 0.8), 90, lambda p: 0.007 * torch.sin(p[:, 0] * 170))
    o.iron_legs(0.50, 0.190, 1.0)


@sculpture
def orc_stomper(m):
    """An idol of scrap: a furnace with a jaw, fists and an opinion."""
    m.scale = 2.62, 2.50, 2.62
    m.reach = 2.3
    o = Horde(m)
    o.plate("Body", at(0, 0.635, 0), (0.175, 0.080, 0.205), 0.03, tris=80)
    o.plate("Body", at(-0.02, 0.890, 0), (0.220, 0.190, 0.265), 0.07, (-0.12, -0.10), True, tris=170)
    # The jaw: the whole front of the belly
    o.plate("Body", at(0.215, 0.800, 0, rz=-6), (0.060, 0.090, 0.200), 0.03, (0, 0.2), tris=100, gore=0.5, lamp=lambda q: step(0.035, 0.040, q[:, 1]) * step(0.175, 0.17, q[:, 2].abs()))
    o.spikes("Body", [((0.265, 0.865, z), (0.290, 0.965 - 0.25 * abs(z), z), 0.024) for z in (-0.15, -0.09, -0.03, 0.03, 0.09, 0.15)], 130, gore=0.45)
    o.spikes("Body", [((0.255, 0.86, s * 0.185), (0.330, 1.06, s * 0.215), 0.038) for s in (1, -1)], 70, gore=0.4)
    eyes = lambda q: step(0.022, 0.018, (q[:, 1] - 0.35 * (q[:, 2].abs() - 0.10)).abs()) * step(0.050, 0.045, (q[:, 2].abs() - 0.095).abs()) * (q[:, 0] > 0.0)
    o.plate("Body", at(0.175, 1.030, 0, rz=-4), (0.055, 0.065, 0.185), 0.024, tris=90, lamp=eyes, light=RED)
    o.plate("Body", at(0.165, 1.115, 0, rz=-14), (0.095, 0.030, 0.205), 0.02, (0.2, 0.2), tris=70)
    o.plate("Body", at(-0.04, 1.150, 0), (0.165, 0.055, 0.180), 0.04, (0.7, 0.7), True, tris=90)
    o.skull((0.10, 1.215, 0.0), 0, 0, 1.25)
    for x, z, h, r in ((-0.20, 0.13, 1.46, 0.050), (-0.22, 0.0, 1.38, 0.042), (-0.20, -0.13, 1.42, 0.050)):
        o.pipe("Body", (x - 0.03, h, z), (x, 0.85, z), r, tris=100)
    for node, s in (("ArmL", -1), ("ArmR", 1)):
        m.node(node, (0, 1.02, s * 0.34))
        o.plate(node, at(0, 1.090, s * 0.370, rx=-s * 14), (0.160, 0.080, 0.110), 0.03, (0.4, 0.3), True, tris=90)
        o.spikes(node, [((x, 1.14, s * 0.39), (x * 1.5, 1.31, s * 0.45), 0.034) for x in (-0.09, 0.0, 0.09)], 70, rust)
        m.part(node, "Main", tubes([[(0, 1.02, s * 0.36, 0.078), (0.0, 0.80, s * 0.42, 0.066), (0.14, 0.64, s * 0.42, 0.066)]]), lambda c: (rust(c), bloody(c, torch.full((len(c.p),), 0.3))), 120, lambda p: -0.007 * step(0.3, 0.7, torch.sin((p[:, 1] - p[:, 0]) * 170)))
    o.plate("ArmL", at(0.11, 0.655, -0.42, rz=-40), (0.125, 0.105, 0.105), 0.03, tris=90)
    fist = at(0.215, 0.535, -0.42, rz=-40)
    o.plate("ArmL", fist, (0.105, 0.115, 0.125), 0.03, team=True, tris=90, gore=0.5)
    for k in range(4):
        o.plate("ArmL", lambda p, k=k: fist(p) - T(0.105, 0.0, (k - 1.5) * 0.062), (0.040, 0.095, 0.026), 0.014, tris=40, gore=0.6, torn=0)
    o.plate("ArmR", at(0.13, 0.680, 0.42, rz=-14), (0.140, 0.095, 0.095), 0.03, tris=90)
    o.saw("ArmR", at(0.385, 0.615, 0.42), 0.235, 0.022, 13, 260)
    o.iron_legs(0.58, 0.200, 1.12)


@sculpture
def orc_dreadmaw(m):
    """A war beast: a mouth on legs with a cannon nailed to its back."""
    m.scale = 2.55, 2.55, 2.55
    m.reach = 2.3
    o = Horde(m)
    beast = tubes([spline([(-0.36, 0.60, 0, 0.060), (-0.20, 0.66, 0, 0.175), (0.0, 0.72, 0, 0.225), (0.16, 0.76, 0, 0.185), (0.27, 0.80, 0, 0.140)]), [(0.02, 0.66, 0.13, 0.13), (0.02, 0.66, -0.13, 0.13)], [(0.05, 0.86, 0.10, 0.10), (0.05, 0.86, -0.10, 0.10)]], 0.06)
    wound = lambda p: ellipsoid(p, (-0.03, 0.70, 0.255), (0.115, 0.080, 0.070))
    m.part("Body", "Main", lambda p: smax(beast(p), -wound(p), 0.02), lambda c: (flesh(c, 0.30 + 0.4 * step(0.10, 0.0, wound(c.p))), over(c, step(0.010, 0.0, wound(c.p)), meat)), 620, muscle, 140)
    m.part("Body", "Main", tubes([spline([(-0.10 + 0.055 * k, 0.775, 0.215, 0.012), (-0.10 + 0.058 * k, 0.70, 0.262, 0.014), (-0.09 + 0.055 * k, 0.625, 0.222, 0.012)]) for k in range(4)]), old_bone(0.5), 170)
    tail = tubes([spline([(-0.30, 0.61, 0, 0.085), (-0.40, 0.56, 0.02, 0.055), (-0.475, 0.58, 0.05, 0.026), (-0.52, 0.65, 0.07, 0.003)])])
    m.hang("Loose_Tail_1", (-0.31, 0.61, 0))
    m.part("Loose_Tail_1", "Main", tail, lambda c: flesh(c, 0.26), 160, muscle, sway=hanging((-0.31, 0.61, 0), (-0.52, 0.63, 0.05), wide=0.17))
    # Head: two thirds of it is jaw
    upper = tubes([spline([(0.24, 0.90, 0, 0.120), (0.36, 0.935, 0, 0.115), (0.50, 0.905, 0, 0.085)]), [(0.34, 0.90, 0.075, 0.070), (0.50, 0.880, 0.050, 0.055)], [(0.34, 0.90, -0.075, 0.070), (0.50, 0.880, -0.050, 0.055)]], 0.03)
    lower = tubes([spline([(0.24, 0.76, 0, 0.095), (0.36, 0.665, 0, 0.080), (0.505, 0.655, 0, 0.060)]), [(0.34, 0.680, 0.075, 0.055), (0.49, 0.670, 0.050, 0.045)], [(0.34, 0.680, -0.075, 0.055), (0.49, 0.670, -0.050, 0.045)]], 0.03)
    eyes = lambda p: step(0.022, 0.017, length(torch.stack([p[:, 0] - 0.385, p[:, 1] - 0.965], 1))) * (p[:, 2].abs() > 0.06)
    m.part("Body", "Main", upper, lambda c: (flesh(c, 0.34 + 0.4 * step(0.88, 0.82, c.p[:, 1])), over(c, eyes(c.p), shine, RED)), 330, muscle, 130, density=1.3)
    m.part("Body", "Main", lower, lambda c: (flesh(c, 0.38), over(c, step(0.4, 0.8, c.n[:, 1]), meat)), 250, muscle, 120, density=1.2)
    teeth = [((0.30 + 0.055 * k, 0.860, s * (0.125 - 0.012 * k)), (0.315 + 0.055 * k, 0.765 + 0.012 * (k % 2), s * (0.120 - 0.012 * k)), 0.021) for k in range(4) for s in (1, -1)] + [((0.545, 0.860, z), (0.560, 0.765, z), 0.020) for z in (-0.04, 0.0, 0.04)]
    o.spikes("Body", teeth, 240, gore=0.48)
    low = [((0.33 + 0.06 * k, 0.700, s * (0.115 - 0.012 * k)), (0.345 + 0.06 * k, 0.785, s * (0.125 - 0.012 * k)), 0.020) for k in range(3) for s in (1, -1)] + [((0.525, 0.68, s * 0.045), (0.590, 0.83, s * 0.065), 0.028) for s in (1, -1)]
    o.spikes("Body", low, 200, gore=0.5)
    o.plate("Body", at(0.375, 1.020, 0, rz=-8), (0.115, 0.026, 0.095), 0.02, (0.4, 0.4), True, tris=80)
    o.spikes("Body", [((0.28, 0.98, s * 0.09), (0.20, 1.13, s * 0.17), 0.038) for s in (1, -1)], 70)
    # Saddle armour, spikes down the spine
    for s in (1, -1):
        o.plate("Body", at(-0.02, 0.860, s * 0.190, rx=-s * 48), (0.190, 0.024, 0.115), 0.02, (0, 0), True, tris=90)
        o.plate("Body", at(0.14, 0.72, s * 0.225, rx=-s * 72), (0.095, 0.022, 0.100), 0.02, (0, 0), True, tris=70)
    o.spikes("Body", [((-0.27, 0.78, 0), (-0.38, 0.93, 0), 0.040), ((-0.34, 0.67, 0), (-0.45, 0.78, 0), 0.032), ((0.17, 0.93, 0.0), (0.12, 1.06, 0), 0.034)], 100)
    m.node("Turret", (-0.05, 0.96, 0))
    o.plate("Turret", at(-0.05, 1.020, 0), (0.130, 0.060, 0.125), 0.024, tris=80)
    o.plate("Turret", at(-0.09, 1.130, 0), (0.125, 0.075, 0.110), 0.03, (0.3, 0.2), True, tris=90)
    o.pipe("Turret", (0.44, 1.215, 0), (-0.10, 1.125, 0), 0.075, 0.72, tris=220)
    o.skull((0.085, 1.075, 0.0), 0, 0, 0.95, "Turret")
    o.spikes("Turret", [((-0.13, 1.18, s * 0.07), (-0.22, 1.34, s * 0.12), 0.026) for s in (1, -1)], 50, rust)
    for name, s in (("LegL", -1), ("LegR", 1)):
        z = s * 0.235
        m.node(name, (-0.02, 0.62, s * 0.16))
        leg = tubes([[(-0.02, 0.62, s * 0.17, 0.150), (0.10, 0.40, z, 0.105)], [(0.10, 0.38, z, 0.092), (-0.09, 0.20, z, 0.066)], [(-0.09, 0.20, z, 0.066), (-0.02, 0.06, z, 0.058)], [(-0.03, 0.045, z, 0.058), (0.11, 0.04, z, 0.068)]], 0.035)
        m.part(name, "Main", lambda p, f=leg: smax(f(p), -p[:, 1], 0.008), lambda c: flesh(c, 0.30), 320, muscle, 120)
        o.spikes(name, [((0.13, 0.045, z + 0.050 * k), (0.255 - 0.02 * abs(k), 0.008, z + 0.085 * k), 0.034) for k in (-1, 0, 1)], 90, gore=0.45)
        o.plate(name, at(0.130, 0.420, z, rz=14), (0.050, 0.095, 0.095), 0.024, (0, 0.2), team=True, tris=60)
        m.part(name, "Main", lambda p, f=leg: smax(f(p) - 0.016, (p[:, 1] - 0.165).abs() - 0.030, 0.006), lambda c: (rust(c), bloody(c, torch.full((len(c.p),), 0.35))), 80)
