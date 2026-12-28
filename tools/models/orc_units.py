"""The other orcs: more meat, more scrap. Weapons are bolted into the flesh that uses them.

Laid out at the Gorefang's size; m.scale makes the bigger ones."""
from math import cos, pi, sin

import torch

from .orc_gorefang import HIDE, RED, TEAM, Orc, flesh, meat, muscle, old_bone, rag, trunk
from .sculpt import (T, along, block, bloody, bump, cylinder, ellipsoid, hanging, hexa, leather, length, metal, mix, noise, over, rust,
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
