"""The other human suits, assembled from shared limbs, torsos, heads, packs and weapons.

All are laid out at a soldier's size; m.scale makes the bigger ones."""
import torch

from .human_vanguard import CYAN, FRAME, GOLD, STEEL, TEAM, WHITE, Suit, at, slats
from .sculpt import T, along, block, bump, cylinder, hexa, length, metal, over, sculpture, shine, smax, step, tubes, turned, weathered

FLAME = hexa("ff8a1e")


def vent(gap=0.024, wide=0.8, high=0.8, half=(0.05, 0.05)):
    """Slots across the front or back of a block with this half height and width."""
    return lambda q: slats(q[:, 1], gap) * step(half[0] * high, half[0] * high - 0.004, q[:, 1].abs()) * step(half[1] * wide, half[1] * wide - 0.004, q[:, 2].abs())


def strip(axis, across, half, width=0.006):
    """A line of light along an axis."""
    return lambda q: step(width, width - 0.002, q[:, across].abs()) * step(half, half - 0.004, q[:, axis].abs())


class Kit(Suit):
    uneven = True

    def armour(self, *args, size=0.062, **more):
        super().armour(*args, size=size * 1.35, **more)

    def torso(self, node="Body", bulk=1.0, chest=TEAM, intakes=GOLD, waist=True):
        a = self.armour
        if waist:
            self.frame("Body", lambda p: block(turned(p, (0, 0.67, 0)), (0.075, 0.045, 0.165 * bulk), 0.02), 50)
        self.frame(node, lambda p: block(turned(p, (-0.01, 0.83, 0)), (0.075, 0.12, 0.085), 0.02), 60, lambda p: -0.007 * slats(p[:, 1], 0.028))
        self.frame(node, lambda p: cylinder(p, (0, 1.17, 0), (0, 1, 0), 0.05, 0.08), 40, lambda p: -0.005 * slats(p[:, 1], 0.02))
        a(node, chest, at(-0.01, 1.015, 0), (0.125 * bulk, 0.125, 0.165 * bulk), 0.035, (-0.25, -0.30), tris=90, fold=True)
        a(node, WHITE, at(0.02, 0.845, 0), (0.095 * bulk, 0.042, 0.105 * bulk), 0.025, (-0.3, -0.4), tris=60, fold=True)
        for s in (1, -1):
            a(node, chest, at(0.105 * bulk, 1.055, s * 0.105 * bulk, ry=-s * 14, rz=-14), (0.085, 0.072, 0.088 * bulk), 0.028, shear=0.25, tris=90, size=0.058)
            a(node, intakes, at(0.105 * bulk + 0.083, 1.045, s * 0.118 * bulk, ry=-s * 14, rz=-14), (0.022, 0.040, 0.055), 0.012, tris=50, size=0.2, slots=vent(0.021, half=(0.040, 0.055)))
            a(node, WHITE, at(0.0, 1.165, s * 0.10 * bulk, rx=s * 18), (0.115, 0.024, 0.052), 0.018, tris=40)
        a(node, WHITE, at(0.065 + 0.10 * bulk, 0.985, 0, rz=6), (0.045, 0.098, 0.042), 0.022, (-0.15, -0.12), tris=60, size=0.05,
          lamp=lambda q: step(0.024, 0.020, q[:, 1:].abs().amax(1)) * (q[:, 0] > 0.02))

    def skirt(self, bulk=1.0, front=TEAM):
        a = self.armour
        a("Body", GOLD, at(0.10 * bulk, 0.765, 0, rz=8), (0.03, 0.05, 0.05), 0.02, (0, -0.35), tris=40, size=0.04)
        for s in (1, -1):
            a("Body", front, at(0.125 * bulk, 0.635, s * 0.075 * bulk, rz=16), (0.018, 0.090, 0.058 * bulk), 0.022, (0, 0.10), tris=50, size=0.06)
            a("Body", WHITE, at(0.0, 0.645, s * 0.215 * bulk, rx=-s * 16), (0.082, 0.098, 0.022), 0.028, (0.10, 0), tris=50)
            a("Body", STEEL, at(-0.125 * bulk, 0.645, s * 0.075 * bulk, rz=-16), (0.018, 0.082, 0.062 * bulk), 0.022, tris=40)

    def legs(self, bulk=1.0, spread=1.0, shin=TEAM, thigh=WHITE, knee=GOLD, foot=WHITE):
        a = self.armour
        for name, s in (("LegL", -1), ("LegR", 1)):
            self.m.node(name, (0, 0.67, s * 0.11 * spread))
            x, z = 0.045 * s, s * 0.15 * spread
            upper = along((0, 0.67, s * 0.115 * spread), (0.03 + x, 0.40, z))
            lower = along((0.012 + x, 0.37, z), (-0.020 + x, 0.10, z * 1.03))
            self.frame(name, lambda p, f=upper: block(f(p), (0.052, 0.15, 0.052), 0.02), 40)
            a(name, thigh, lambda p, f=upper: f(p) - T(0.004, 0.02, 0), (0.072 * bulk, 0.080, 0.070 * bulk), 0.028, (-0.12, -0.08), tris=60)
            self.joint(name, (0.03 + x, 0.40, z), 0.054, 0.072 * bulk, 60)
            a(name, knee, at(0.100 * bulk + x, 0.425, z, rz=8), (0.026, 0.062, 0.048 * bulk), 0.026, (0, 0.28), tris=40, size=0.05)
            a(name, shin, lower, (0.090 * bulk, 0.135, 0.084 * bulk), 0.036, (0.16, 0.14), tris=90, size=0.066, stripes=lambda q: step(0.012, 0.010, (q[:, 1] + 0.10).abs()))
            a(name, WHITE, lambda p, f=lower: f(p) - T(0.084 * bulk, 0.015, 0), (0.024, 0.112, 0.042 * bulk), 0.022, (0, 0.10), tris=50, size=0.055, lamp=lambda q: strip(1, 2, 0.045)(q) * (q[:, 0] > 0.01))
            a(name, STEEL, lambda p, f=lower: f(p) + T(0.088 * bulk, 0.03, 0), (0.026, 0.062, 0.050), 0.02, tris=40, size=0.2, slots=vent(0.025, half=(0.062, 0.050)))
            self.frame(name, lambda p, x=x, z=z: block(turned(p, (-0.015 + x, 0.075, z * 1.03)), (0.055, 0.06, 0.055), 0.02), 40)
            a(name, foot, at(0.075 + x, 0.036, z * 1.05), (0.100, 0.038, 0.074 * bulk), 0.024, (0.9, 0.35), tris=50, size=0.05)
            a(name, STEEL, at(-0.090 + x, 0.032, z * 1.05), (0.048, 0.034, 0.052 * bulk), 0.02, (0.5, 0.3), tris=40, size=0.05)

    def visor(self, node, centre, half):
        light = self.light
        self.m.part(node, "Main", lambda p: block(turned(p, centre), half, 0.008), lambda c: shine(c, light), 40)

    def head(self, kind, node="Body", y=0.0, x=0.0):
        """visor: a trooper's helmet; lens: one big eye; slot: flat, with a slit; cage: sunk between the shoulders; crown: a knight."""
        a = self.armour
        if kind in ("visor", "crown"):
            a(node, WHITE, at(x - 0.005, y + 1.295, 0), (0.088, 0.072, 0.072), 0.034, (0.30, 0.30), tris=80, size=0.05, fold=True, density=1.3)
            a(node, FRAME, at(x + 0.062, y + 1.285, 0), (0.03, 0.03, 0.058), 0.012, tris=40)
            self.visor(node, (x + 0.080, y + 1.292, 0), (0.017, 0.0125, 0.052))
            a(node, TEAM, at(x + 0.072, y + 1.325, 0, rz=-16), (0.045, 0.016, 0.062), 0.012, tris=40, fold=True)
            a(node, WHITE, at(x + 0.068, y + 1.240, 0, rz=12), (0.036, 0.036, 0.040), 0.018, (0, -0.35), tris=50, size=0.2)
            for s in (1, -1):
                a(node, STEEL, at(x - 0.012, y + 1.29, s * 0.082), (0.036, 0.040, 0.016), 0.016, tris=40, size=0.2)
            if kind == "crown":
                a(node, TEAM, at(x - 0.02, y + 1.405, 0, rz=-10), (0.125, 0.050, 0.016), 0.014, shear=-0.5, tris=50, size=0.05)
                for s in (1, -1):
                    a(node, GOLD, at(x - 0.045, y + 1.42, s * 0.115, rx=s * 16, rz=22), (0.028, 0.120, 0.010), 0.010, (0.20, 0), tris=40, size=0.07)
        elif kind == "lens":
            a(node, TEAM, at(x - 0.015, y + 1.30, 0), (0.095, 0.060, 0.066), 0.034, (0.35, 0.3), tris=80, size=0.05, fold=True)
            a(node, WHITE, at(x - 0.10, y + 1.33, 0, rz=-14), (0.085, 0.018, 0.045), 0.016, tris=40, size=0.05)
            light = self.light
            self.m.part(node, "Main", lambda p: cylinder(p, (x + 0.085, y + 1.292, 0.012), (1, 0, 0), 0.040, 0.040, 0.008),
                        lambda c: (metal(c, FRAME, 0.7), over(c, step(0.027, 0.023, length(c.p[:, 1:] - T(y + 1.292, 0.012))) * (c.n[:, 0] > 0.4), shine, light)), 90,
                        lambda p: -0.008 * step(0.028, 0.024, length(p[:, 1:] - T(y + 1.292, 0.012))))
            a(node, STEEL, at(x + 0.02, y + 1.30, -0.078), (0.030, 0.026, 0.018), 0.012, tris=40, size=0.2)
        elif kind == "slot":
            a(node, TEAM, at(x, y + 1.285, 0), (0.095, 0.080, 0.085), 0.030, (0.12, 0.12), tris=80, size=0.06, fold=True)
            a(node, WHITE, at(x + 0.085, y + 1.262, 0, rz=6), (0.026, 0.070, 0.066), 0.024, tris=60, size=0.05, lamp=lambda q: step(0.010, 0.008, (q[:, 1] - 0.028).abs()) * step(0.052, 0.049, q[:, 2].abs()) * (q[:, 0] > 0.01),
              slots=lambda q: slats(q[:, 2], 0.016) * step(0.018, 0.015, (q[:, 1] + 0.026).abs()) * step(0.036, 0.033, q[:, 2].abs()) * (q[:, 0] > 0.01))
        elif kind == "cage":
            a(node, FRAME, at(x + 0.03, y + 1.215, 0), (0.075, 0.055, 0.072), 0.026, tris=60)
            self.visor(node, (x + 0.095, y + 1.222, 0), (0.017, 0.015, 0.056))
            a(node, TEAM, at(x + 0.045, y + 1.268, 0, rz=-8), (0.095, 0.022, 0.088), 0.02, tris=60, fold=True)
            a(node, WHITE, at(x + 0.100, y + 1.175, 0, rz=16), (0.026, 0.036, 0.080), 0.018, tris=40, size=0.05)

    def shoulders(self, kind="slab", node="Body", bulk=1.0, colour=TEAM):
        a = self.armour
        for s in (1, -1):
            z = 0.325 + 0.09 * (bulk - 1)
            if kind == "slab":
                a(node, colour, at(0, 1.115, s * z, rx=-s * 8), (0.130 * bulk, 0.100 * bulk, 0.108 * bulk), 0.042, (0.22, 0.12), tris=100, size=0.068, stripes=lambda q: step(0.015, 0.013, (q[:, 1] + 0.062 * bulk).abs()))
                a(node, WHITE, at(0, 1.115 + 0.103 * bulk, s * (z - 0.015), rx=-s * 8), (0.088 * bulk, 0.020, 0.074 * bulk), 0.02, tris=40)
                a(node, WHITE, at(0, 1.115 - 0.115 * bulk, s * (z + 0.02)), (0.095 * bulk, 0.032, 0.082 * bulk), 0.024, (-0.3, -0.3), tris=40)
            elif kind == "small":
                a(node, colour, at(0, 1.115, s * 0.285, rx=-s * 20), (0.092 * bulk, 0.066 * bulk, 0.070 * bulk), 0.034, (0.25, 0.2), tris=70, size=0.06)
                a(node, WHITE, at(0, 1.055, s * 0.310, rx=-s * 20), (0.070, 0.022, 0.055), 0.018, tris=40)
            elif kind == "sheet":
                a(node, colour, at(0, 1.13, s * 0.33, rx=-s * 32), (0.125 * bulk, 0.024, 0.115 * bulk), 0.022, tris=60, size=0.06)
                a(node, WHITE, at(0, 1.045, s * 0.375, rx=-s * 48), (0.105 * bulk, 0.020, 0.085 * bulk), 0.020, tris=50, size=0.06)

    def arm(self, node, s, elbow, hand, bulk=1.0, fore=TEAM, front=(1, 0, 0)):
        upper, lower = along((0, 1.08, s * (0.34 if bulk >= 1 else 0.28)), elbow), along(elbow, hand, front)
        self.frame(node, lambda p: block(upper(p), (0.045 * bulk, 0.12, 0.045 * bulk), 0.02), 50, lambda p: -0.006 * slats(p[:, 1], 0.024))
        self.joint(node, elbow, 0.052 * bulk, 0.062 * bulk, 60)
        self.armour(node, WHITE, lower, (0.062 * bulk, 0.105, 0.062 * bulk), 0.028, (0.10, 0.10), tris=70)
        self.armour(node, fore, lambda p: lower(p) - T(0.0, -0.01, s * 0.064 * bulk), (0.044 * bulk, 0.088, 0.018), 0.018, tris=40, lamp=strip(1, 0, 0.05))
        self.frame(node, lambda p: block(lower(p) + T(0, 0.135, 0), (0.044 * bulk, 0.040, 0.046 * bulk), 0.022), 50,
                   lambda p: -0.006 * bump((lower(p)[:, 2] + 0.046) % 0.023 - 0.0115, 0.003))

    def pack(self, kind, node="Body"):
        a = self.armour
        a(node, STEEL, at(-0.195, 1.03, 0), (0.065, 0.125, 0.125), 0.03, tris=70, fold=True, slots=lambda q: vent(0.026, 0.4, 0.75, (0.125, 0.125))(q) * (q[:, 0] < -0.05))
        for s in (1, -1):
            if kind == "jets":
                a(node, WHITE, at(-0.225, 1.10, s * 0.105), (0.065, 0.080, 0.045), 0.022, tris=50)
                self.nozzle(node, (-0.265, 0.915, s * 0.075), (-0.55, -0.83, 0), 0.036, 90)
            elif kind == "stacks":
                a(node, TEAM, at(-0.235, 1.07, s * 0.115), (0.080, 0.120, 0.062), 0.030, tris=60, stripes=lambda q: step(0.016, 0.014, q[:, 1].abs()))
                self.m.part(node, "Main", lambda p, s=s: cylinder(p, (-0.255, 1.29, s * 0.115), (-0.15, 1, 0), 0.036, 0.12, 0.006),
                            lambda c: (weathered(c, STEEL * 0.8), over(c, step(1.385, 1.392, c.p[:, 1]) * (c.n[:, 1] > 0.5), shine, FLAME)), 60, lambda p: -0.005 * slats(p[:, 1], 0.03))
            elif kind == "tanks":
                light = self.light
                self.m.part(node, "Main", lambda p, s=s: cylinder(p, (-0.315, 1.05, s * 0.095), (0, 1, 0), 0.078, 0.175, 0.03),
                            lambda c: (weathered(c, GOLD), over(c, step(0.030, 0.026, (c.p[:, 1] - 1.10).abs()), weathered, FRAME), over(c, step(0.012, 0.009, (c.p[:, 1] - 1.10).abs()), shine, light)), 110,
                            lambda p: 0.005 * step(0.012, 0.009, ((p[:, 1] - 1.05).abs() - 0.12).abs()))

    def gun(self, node, muzzle, butt, kind):
        """A long arm from butt to muzzle; y runs towards the muzzle."""
        a, f = self.armour, along(muzzle, butt, (0, 1, 0))
        half = float(length(T(*muzzle) - T(*butt))) / 2
        shift = lambda x, y, z=0.0: lambda p: f(p) - T(x, y, z)
        light = self.light
        if kind == "rifle":
            a(node, STEEL, shift(0, -0.15 * half), (0.042, half * 0.50, 0.030), 0.016, tris=60, size=0.05)
            a(node, WHITE, shift(0.034, 0.10 * half), (0.020, half * 0.40, 0.034), 0.014, tris=50, size=0.06, lamp=strip(1, 2, half * 0.25))
            a(node, TEAM, shift(0.0, -0.78 * half), (0.048, half * 0.22, 0.026), 0.018, tris=50, size=0.05)
            self.m.part(node, "Main", lambda p: cylinder(f(p), (0.008, half * 0.62, 0), (0, 1, 0), 0.018, half * 0.36, 0.004), lambda c: (metal(c, FRAME, 0.8), over(c, step(0.93, 0.95, f(c.p)[:, 1] / half), shine, light)), 60, lambda p: -0.004 * slats(f(p)[:, 1], 0.03))
            a(node, FRAME, shift(-0.070, -0.10 * half), (0.045, 0.032, 0.020), 0.01, shear=0.3, tris=40)
            a(node, STEEL, shift(0.068, -0.25 * half), (0.018, 0.055, 0.016), 0.01, tris=40, size=0.2)
        elif kind == "rail":
            for x in (0.024, -0.024):
                a(node, WHITE, shift(x, 0.32 * half), (0.013, half * 0.67, 0.024), 0.010, tris=50, size=0.09)
            self.m.part(node, "Main", lambda p: block(f(p) - T(0, 0.34 * half, 0), (0.012, half * 0.62, 0.008), 0.004), lambda c: (shine(c, light), over(c, step(0.5, 0.9, torch.sin(f(c.p)[:, 1] * 120)) * 0.7, shine, T(1, 1, 1))), 40)
            a(node, STEEL, shift(0, -0.42 * half), (0.050, half * 0.26, 0.034), 0.018, tris=60, size=0.05, slots=lambda q: slats(q[:, 1], 0.03) * step(0.022, 0.018, q[:, 0].abs()))
            a(node, TEAM, shift(-0.005, -0.82 * half), (0.055, half * 0.17, 0.028), 0.02, tris=50, size=0.05)
            self.m.part(node, "Main", lambda p: cylinder(f(p), (0.085, -0.38 * half, 0), (0, 1, 0), 0.024, 0.11, 0.006), lambda c: (metal(c, FRAME, 0.8), over(c, (f(c.p)[:, 1] > -0.38 * half + 0.105) * 1.0, shine, light)), 60)
            for z in (1, -1):
                a(node, STEEL, lambda p, z=z: turned(f(p), (-0.075, 0.42 * half, z * 0.045), rx=z * 20, rz=16), (0.085, 0.010, 0.010), 0.006, tris=30, size=0.2)
        elif kind == "rotary":
            def drum(p):
                q = f(p)
                a_ = torch.atan2(q[:, 2], q[:, 0])
                turn = (a_ / 1.0472 + 0.5) % 1 - 0.5
                r = length(q[:, [0, 2]])
                return torch.stack([r * torch.sin(turn * 1.0472), r * torch.cos(turn * 1.0472) - 0.047, q[:, 1]], 1)
            self.m.part(node, "Main", lambda p: smax(length(drum(p)[:, :2]) - 0.0215, (f(p)[:, 1] - 0.45 * half).abs() - 0.50 * half, 0.004), lambda c: (metal(c, FRAME * 1.3, 0.9, 0.9), over(c, step(0.90, 0.93, f(c.p)[:, 1] / half), shine, FLAME * 0.8)), 330, grid=130)
            for y in (0.12, 0.72):
                self.m.part(node, "Main", lambda p, y=y: cylinder(f(p), (0, y * half, 0), (0, 1, 0), 0.080, 0.020, 0.006), lambda c: weathered(c, STEEL), 70)
            a(node, TEAM, shift(0, -0.42 * half), (0.085, half * 0.42, 0.080), 0.034, tris=80, size=0.06, stripes=lambda q: step(0.018, 0.015, (q[:, 1] - half * 0.30).abs()))
            a(node, WHITE, shift(0.095, -0.35 * half), (0.018, half * 0.28, 0.050), 0.014, tris=40)
        elif kind == "cannon":
            self.m.part(node, "Main", lambda p: smax(cylinder(f(p), (0, 0.40 * half, 0), (0, 1, 0), 0.066, 0.58 * half, 0.006), -(length(f(p)[:, [0, 2]]) - 0.045 + (f(p)[:, 1] < 0.7 * half)), 0.004),
                        lambda c: (weathered(c, STEEL * 0.9), over(c, (f(c.p)[:, 1] < 0.92 * half) * (length(f(c.p)[:, [0, 2]]) < 0.050), shine, light)), 180, lambda p: -0.005 * slats(f(p)[:, 1], 0.06))
            a(node, WHITE, shift(0, 0.88 * half), (0.090, half * 0.085, 0.090), 0.034, tris=80, size=0.2, extra=lambda q: 0.050 - length(q[:, [0, 2]]))
            a(node, TEAM, shift(0, -0.45 * half), (0.110, half * 0.45, 0.105), 0.042, tris=90, stripes=lambda q: step(0.018, 0.015, (q[:, 1] - half * 0.32).abs()))
            a(node, STEEL, shift(0.0, -0.92 * half), (0.080, half * 0.08, 0.075), 0.024, tris=50, size=0.2, slots=lambda q: slats(q[:, 2], 0.03) * step(0.05, 0.046, q[:, 0].abs()))
        elif kind == "flamer":
            self.m.part(node, "Main", lambda p: cylinder(f(p), (0, 0.45 * half, 0), (0, 1, 0), 0.030, 0.45 * half, 0.006), lambda c: weathered(c, STEEL * 0.7), 70, lambda p: -0.005 * slats(f(p)[:, 1], 0.026))
            self.m.part(node, "Main", lambda p: smax(cylinder(f(p), (0, 0.90 * half, 0), (0, 1, 0), 0.058, 0.10 * half, 0.006), -(length(f(p)[:, [0, 2]]) - 0.042 + (f(p)[:, 1] < 0.86 * half)), 0.004),
                        lambda c: (weathered(c, FRAME * 1.2), over(c, step(0.050, 0.044, length(f(c.p)[:, [0, 2]])), shine, FLAME)), 130)
            a(node, TEAM, shift(0, -0.40 * half), (0.060, half * 0.40, 0.055), 0.026, tris=70, size=0.05)
            self.m.part(node, "Main", lambda p: cylinder(f(p), (-0.075, 0.05 * half, 0), (0, 1, 0), 0.030, 0.30 * half, 0.012), lambda c: (weathered(c, GOLD), over(c, step(0.012, 0.009, (f(c.p)[:, 1] - 0.05 * half).abs()), shine, FLAME)), 70)

    def sword(self, node, hand, up, long, wide=0.056, flat=(-0.7, 0.7, 0)):
        """The Vanguard's energy blade, at any size. Its flat faces look along flat: z in a hand, to cut forwards."""
        light = self.light
        hand, up = T(*hand), T(*up) / length(T(*up))
        side = torch.linalg.cross(up, T(*flat))
        side = side / length(side)
        axes = torch.stack([side, up, torch.linalg.cross(side, up)], 1)
        f = lambda p: (p - hand) @ axes

        def energy(p):
            q = f(p)
            x, y, z = q[:, 0].abs(), q[:, 1], q[:, 2].abs()
            return torch.stack([torch.maximum(x - wide + 0.03 * (y - 0.1), x + 0.8 * (y - long + 0.06) - 0.02), (z * 2.6 + x - wide) * 0.36, 0.11 - y, y - long], 1).amax(1)

        def paint(c):
            shine(c, light)
            hot = step(wide * 0.9, wide * 0.2, f(c.p)[:, 0].abs())
            c.glow = light * 0.8 + (1 - light * 0.8) * hot[:, None]
        self.m.part(node, "Main", energy, paint, 60)
        self.armour(node, STEEL, lambda p: f(p) - T(0, 0.07 + long * 0.22, 0), (wide * 0.43, long * 0.22, 0.020), 0.012, (0.03, 0), tris=50, size=0.07)
        self.armour(node, GOLD, lambda p: f(p) - T(0, 0.075, 0), (wide * 1.7, 0.022, 0.026), 0.018, tris=50, size=0.05)
        self.frame(node, lambda p: block(f(p) + T(0, 0.03, 0), (0.018, 0.115, 0.018), 0.01), 40, lambda p: -0.004 * slats(f(p)[:, 1], 0.018))

    def shield(self, node, face, wide, high, point=0.0, tris=130, energy=False):
        """A ridged shield facing +x of its frame; with energy, a lattice of light inside a frame."""
        light = self.light

        def outline(q):
            z, y = q[:, 2].abs(), q[:, 1]
            return torch.stack([z - wide, y - high, (z + 0.8 * (y - high) - wide * 0.5) * 0.78, -y - high - point, (z - (wide / max(point, 0.12)) * 0.75 * (y + high + point) - wide * 0.32) * 0.8], 1).amax(1)
        ridge = lambda q: q[:, 0] + 0.30 * q[:, 2].abs()
        front = lambda q: step(-0.004, 0.0, ridge(q))
        border = lambda q: step(-0.026, -0.024, outline(q))

        def lattice(q):
            u, v = q[:, 1] / 0.07, q[:, 2] / 0.0606
            return torch.maximum(torch.maximum(bump((v % 1) - 0.5, 0.10), bump(((u + v / 2) % 1) - 0.5, 0.10)), bump(((u - v / 2) % 1) - 0.5, 0.10))

        def paint(c):
            q = face(c.p)
            weathered(c, TEAM)
            if energy:
                shine(c, light)
                c.glow = light * (0.30 + 0.70 * lattice(q))[:, None]
            else:
                over(c, step(0.0065, 0.0045, (outline(q) + 0.036).abs()) * front(q), shine, light)
                bar = step(0.035, 0.031, (q[:, 1] + 0.05 - 0.9 * q[:, 2].abs()).abs()) * step(-0.045, -0.05, outline(q))
                over(c, bar * front(q), weathered, TEAM * 0.42)
                over(c, border(q), weathered, TEAM * 0.5)
        shape = lambda p: smax(ridge(face(p)).abs() * 0.93 - 0.017, outline(face(p)), 0.004)
        if energy:
            self.m.part(node, "Main", lambda p: shape(p) + 0.006, paint, tris)
            self.m.part(node, "Team", lambda p: smax(shape(p) - 0.006, -0.040 - outline(face(p)), 0.004), lambda c: weathered(c, TEAM), 260, grid=130)
        else:
            self.m.part(node, "Team", shape, paint, tris, lambda p: 0.006 * border(face(p)))
        self.armour(node, WHITE, lambda p: face(p) - T(0.015, 0.03, 0), (0.028, 0.095, 0.046), 0.03, tris=60, size=0.05, lamp=lambda q: step(0.022, 0.019, q[:, 2].abs() + 0.45 * q[:, 1].abs()) * (q[:, 0] > 0.01))


@sculpture
def human_worker(m):
    """A squat loader with a claw, a cutting torch and a hazard-striped cage."""
    m.scale = 0.80, 0.76, 0.80
    k = Kit(m)
    a = k.armour
    k.legs(1.15, 1.15, shin=GOLD, thigh=FRAME, knee=TEAM, foot=STEEL)
    k.torso(bulk=1.05, chest=GOLD, intakes=FRAME)
    a("Body", FRAME, at(0.05, 1.23, 0), (0.075, 0.055, 0.075), 0.026, tris=60)
    k.visor("Body", (0.115, 1.235, 0), (0.017, 0.022, 0.055))
    a("Body", TEAM, at(0.00, 1.335, 0), (0.165, 0.024, 0.175), 0.022, tris=70, stripes=lambda q: step(0.018, 0.014, (q[:, 0] - 0.125).abs()))
    cage = [[(s * 0.13, 1.33, z * 0.155, 0.014), (s * 0.13 - 0.02, 1.10, z * 0.165, 0.014)] for s in (1, -1) for z in (1, -1)]
    m.part("Body", "Main", tubes(cage), lambda c: weathered(c, GOLD), 110)
    for s in (1, -1):
        a("Body", TEAM, at(0, 1.08, s * 0.29, rx=-s * 10), (0.10, 0.062, 0.070), 0.03, tris=70, stripes=lambda q: step(0.016, 0.013, (q[:, 1] + 0.035).abs()))
        m.part("Body", "Main", lambda p, s=s: cylinder(p, (0.13, 1.385, s * 0.11), (1, 0, 0), 0.032, 0.028, 0.006), lambda c: (weathered(c, STEEL), over(c, (c.n[:, 0] > 0.5) * 1.0, shine, hexa("fff2b8"))), 60)
    a("Body", TEAM, at(-0.225, 1.05, 0), (0.095, 0.145, 0.150), 0.040, tris=80)
    a("Body", STEEL, at(-0.30, 1.24, 0.09), (0.030, 0.090, 0.030), 0.014, tris=40)
    # Claw
    k.arm("Body", -1, (0.0, 0.86, -0.38), (0.20, 0.76, -0.37), 1.15, fore=GOLD)
    for turn in (90, 210, 330):
        a("Body", STEEL, lambda p, t=turn: turned(turned(p, (0.265, 0.735, -0.365), rx=t, rz=-20), (0.055, 0.052, 0), rz=-28), (0.085, 0.017, 0.024), 0.012, tris=40, size=0.2)
    # Torch
    m.node("ArmR", (0, 1.08, 0.32))
    k.arm("ArmR", 1, (0.0, 0.86, 0.38), (0.19, 0.78, 0.39), 1.05, fore=GOLD)
    k.light = FLAME
    k.nozzle("ArmR", (0.38, 0.72, 0.39), (0.95, -0.28, 0), 0.026, 90)
    a("ArmR", FRAME, along((0.36, 0.725, 0.39), (0.22, 0.77, 0.39)), (0.030, 0.085, 0.030), 0.014, tris=40)
    a("ArmR", TEAM, at(0.17, 0.90, 0.39, rz=-20), (0.080, 0.030, 0.045), 0.02, tris=50)


@sculpture
def human_breacher(m):
    """Door-breaker: a wall of a shield and a piston hammer."""
    k = Kit(m)
    a = k.armour
    k.legs(1.12, 1.10)
    k.skirt(1.08)
    k.torso(bulk=1.1)
    k.head("slot")
    k.shoulders("slab", bulk=0.95)
    k.pack("stacks")
    m.node("ArmL", (0, 1.09, -0.32))
    k.arm("ArmL", -1, (0.02, 0.88, -0.385), (0.22, 0.82, -0.33), 1.1)
    face = at(0.36, 0.80, -0.27, ry=8, rz=4)
    a("ArmL", TEAM, face, (0.026, 0.42, 0.225), 0.05, tris=110, size=0.095, stripes=lambda q: step(0.040, 0.036, (q[:, 1] + 0.30).abs()),
      lamp=lambda q: step(0.012, 0.009, (q[:, 1] - 0.28).abs()) * step(0.12, 0.116, q[:, 2].abs()) * (q[:, 0] > 0))
    for y in (0.17, -0.12):
        a("ArmL", WHITE, lambda p, y=y: face(p) - T(0.032, y, 0), (0.020, 0.040, 0.20), 0.018, tris=60, size=0.06)
    for z in (-0.15, 0.0, 0.15):
        a("ArmL", STEEL, lambda p, z=z: face(p) - T(0.055, -0.36, z), (0.045, 0.030, 0.030), 0.016, (0, 0), tris=40, size=0.2)
    m.node("ArmR", (0, 1.09, 0.32))
    k.arm("ArmR", 1, (-0.03, 0.87, 0.40), (0.18, 0.80, 0.42), 1.1)
    haft = along((0.42, 1.18, 0.44), (0.06, 0.52, 0.42), (0.9, -0.4, 0))
    k.frame("ArmR", lambda p: cylinder(haft(p), (0, 0, 0), (0, 1, 0), 0.022, 0.37), 60, lambda p: -0.004 * slats(haft(p)[:, 1], 0.03))
    top = lambda p: haft(p) - T(0, 0.33, 0)
    a("ArmR", STEEL, top, (0.150, 0.075, 0.075), 0.030, tris=90, slots=lambda q: slats(q[:, 0], 0.026) * step(0.05, 0.046, q[:, 0].abs()) * step(0.035, 0.031, q[:, 1].abs()), slot_paint=lambda c: shine(c, CYAN * 0.8))
    a("ArmR", GOLD, lambda p: top(p) - T(0.165, 0, 0), (0.030, 0.090, 0.090), 0.026, tris=60, size=0.2)
    a("ArmR", WHITE, lambda p: top(p) + T(0.17, 0, 0), (0.045, 0.050, 0.050), 0.022, tris=50)


@sculpture
def human_juggernaut(m):
    """A walking bunker: no neck, huge shoulders, two hydraulic fists."""
    m.scale = 1.12, 1.18, 1.12
    m.thrift = 0.95
    k = Kit(m)
    a = k.armour
    k.legs(1.35, 1.35)
    k.skirt(1.25)
    k.torso(bulk=1.35)
    k.head("cage", x=0.09)
    k.shoulders("slab", bulk=1.32)
    k.pack("stacks")
    a("Body", WHITE, at(0.0, 1.235, 0), (0.10, 0.03, 0.17), 0.026, tris=50)
    m.node("ArmR", (0, 1.05, 0.36))
    for node, s in (("Body", -1), ("ArmR", 1)):
        elbow, hand = (-0.02, 0.83, s * 0.42), (0.17, 0.70, s * 0.42)
        k.arm(node, s, elbow, hand, 1.3)
        fist = along(hand, (0.33, 0.60, s * 0.42), (0.6, 0.8, 0))
        a(node, TEAM, fist, (0.105, 0.090, 0.100), 0.040, tris=90, stripes=lambda q: step(0.016, 0.013, (q[:, 1] - 0.055).abs()))
        for j in range(3):
            a(node, STEEL, lambda p, f=fist, j=j: f(p) - T(0.015, -0.115, (j - 1) * 0.062), (0.070, 0.040, 0.026), 0.018, tris=40, size=0.2, lamp=lambda q: step(0.008, 0.005, q[:, 2].abs()) * (q[:, 1] < -0.02))
        m.part(node, "Main", tubes([[(-0.075, 0.96, s * 0.42, 0.022), (0.02, 0.78, s * 0.50, 0.022)], [(0.02, 0.78, s * 0.50, 0.012), (0.17, 0.72, s * 0.50, 0.012)]], 0.001), lambda c: metal(c, STEEL, 0.9, 0.8), 70)


def rifle_arms(k, muzzle, butt, kind, grip, fore, bulk=1.0):
    """Both arms and the gun they hold swing together."""
    k.arm("ArmR", 1, (-0.05, 0.87, 0.335), grip, bulk)
    k.arm("ArmR", -1, (0.05, 0.86, -0.315), fore, bulk)
    k.gun("ArmR", muzzle, butt, kind)


@sculpture
def human_rifleman(m):
    k = Kit(m)
    k.legs(0.95)
    k.skirt(0.95)
    k.torso(bulk=0.95)
    k.head("visor")
    k.shoulders("small", bulk=1.12)
    k.pack("jets")
    k.armour("Body", STEEL, at(-0.20, 1.30, -0.10), (0.008, 0.16, 0.008), 0.004, tris=30, size=0.3)
    m.node("ArmR", (0, 1.05, 0))
    rifle_arms(k, (0.72, 0.98, 0.02), (-0.03, 0.96, 0.20), "rifle", (0.14, 0.90, 0.17), (0.36, 0.91, 0.06), 0.92)


@sculpture
def human_marksman(m):
    """Slim, one-eyed, with cooling sails and a rail gun longer than itself."""
    m.scale = 1.0, 1.04, 1.0
    k = Kit(m)
    a = k.armour
    k.legs(0.82, 0.9, thigh=FRAME)
    k.skirt(0.85)
    k.torso(bulk=0.82, intakes=STEEL)
    k.head("lens")
    k.shoulders("sheet", bulk=0.85)
    a("Body", STEEL, at(-0.165, 1.03, 0), (0.045, 0.115, 0.095), 0.028, tris=60)
    for s in (1, -1):
        for j, (ang, high) in enumerate(((10, 0.27), (30, 0.22))):
            a("Body", TEAM if j == 0 else WHITE, at(-0.24 - 0.02 * j, 0.90 - 0.05 * j, s * (0.105 + 0.075 * j), rx=-s * ang, rz=-14), (0.010, high, 0.052), 0.012, tris=50, size=0.07, slots=lambda q: slats(q[:, 1], 0.034) * step(0.030, 0.026, q[:, 2].abs()))
    m.node("ArmR", (0, 1.05, 0))
    rifle_arms(k, (1.02, 1.05, -0.02), (-0.12, 0.99, 0.21), "rail", (0.12, 0.91, 0.17), (0.38, 0.93, 0.05), 0.85)


@sculpture
def human_suppressor(m):
    """Broad gunner with a rotary cannon at the hip, fed from a drum on the back."""
    k = Kit(m)
    a = k.armour
    k.legs(1.15, 1.2)
    k.skirt(1.1)
    k.torso(bulk=1.12)
    k.head("slot")
    k.shoulders("sheet", bulk=1.12)
    m.part("Body", "Main", lambda p: cylinder(p, (-0.27, 1.05, 0), (0, 0, 1), 0.155, 0.125, 0.02),
           lambda c: (weathered(c, STEEL), over(c, step(0.030, 0.026, (length(c.p[:, :2] - T(-0.27, 1.05)) - 0.10).abs()) * (c.n[:, 2].abs() > 0.5), weathered, GOLD)), 150, lambda p: -0.006 * slats(p[:, 2], 0.05) * step(0.13, 0.14, length(p[:, :2] - T(-0.27, 1.05))))
    a("Body", TEAM, at(-0.27, 1.05, 0), (0.115, 0.180, 0.055), 0.040, tris=70, stripes=lambda q: step(0.02, 0.016, q[:, 1].abs()))
    m.node("ArmR", (0, 1.05, 0.1))
    rifle_arms(k, (0.66, 0.74, 0.20), (-0.05, 0.80, 0.31), "rotary", (0.10, 0.80, 0.30), (0.30, 0.86, 0.13), 1.08)
    belt = tubes([[(-0.25, 1.12, 0.13, 0.026), (-0.16, 1.02, 0.36, 0.028), (-0.03, 0.88, 0.40, 0.028), (0.07, 0.80, 0.31, 0.026)]], 0.02)
    m.part("ArmR", "Main", belt, lambda c: (weathered(c, GOLD), over(c, step(0.2, 0.5, torch.sin((c.p[:, 0] - c.p[:, 1]) * 190)), weathered, FRAME)), 110, lambda p: 0.006 * torch.sin((p[:, 0] - p[:, 1]) * 190))


@sculpture
def human_aegis(m):
    """Shield bearer: two lattices of light on its forearms and a projector ring on its back."""
    m.scale = 1.33, 1.36, 1.33
    m.reach = 1.3
    k = Kit(m)
    a = k.armour
    k.legs(1.2, 1.2)
    k.skirt(1.15)
    k.torso(bulk=1.18)
    k.head("visor")
    k.shoulders("slab", bulk=0.98)
    a("Body", STEEL, at(-0.20, 1.03, 0), (0.075, 0.13, 0.13), 0.03, tris=70)
    ring = lambda p: torch.sqrt((length((p - T(-0.30, 1.13, 0))[:, 1:]) - 0.215) ** 2 + (p[:, 0] + 0.30) ** 2)
    m.part("Body", "Team", lambda p: block(torch.stack([(p[:, 0] + 0.30), length((p - T(-0.30, 1.13, 0))[:, 1:]) - 0.215, 0 * p[:, 0]], 1), (0.030, 0.030, 1), 0.016), lambda c: weathered(c, TEAM), 260,
           lambda p: -0.005 * bump((torch.atan2(p[:, 1] - 1.13, p[:, 2]) * 8 / 3.1416) % 1 - 0.5, 0.05), 130)
    m.part("Body", "Main", lambda p: smax(length((p - T(-0.30, 1.13, 0))[:, 1:]) - 0.180, (p[:, 0] + 0.30).abs() - 0.012, 0.004),
           lambda c: (shine(c, CYAN), setattr(c, "glow", CYAN * (0.35 + 0.65 * step(0.3, 0.8, torch.sin(length((c.p - T(-0.30, 1.13, 0))[:, 1:]) * 150)))[:, None])), 90)
    for node, s in (("ArmL", -1), ("ArmR", 1)):
        m.node(node, (0, 1.09, s * 0.36))
        k.arm(node, s, (0.0, 0.87, s * 0.395), (0.21, 0.80, s * 0.36), 1.15)
        k.shield(node, at(0.345, 0.80, s * 0.36, ry=-s * 16, rz=4), 0.175, 0.30, 0.06, 130, energy=True)


@sculpture
def human_demolisher(m):
    """Siege suit: one great cannon over the right shoulder, a missile rack over the left."""
    m.scale = 1.33, 1.38, 1.33
    m.reach = 1.3
    k = Kit(m)
    a = k.armour
    k.legs(1.32, 1.3)
    k.skirt(1.2)
    k.torso(bulk=1.2)
    k.head("cage", x=0.07)
    k.pack("stacks")
    for s in (1, -1):
        a("Body", TEAM, at(0, 1.06, s * 0.34, rx=-s * 8), (0.120, 0.080, 0.100), 0.04, (0.2, 0.1), tris=80)
        k.arm("Body", s, (0.0, 0.84, s * 0.40), (0.19, 0.72, s * 0.40), 1.2)
    rack = at(0.0, 1.30, -0.33, rz=14)
    a("Body", WHITE, rack, (0.150, 0.095, 0.115), 0.026, tris=80, size=0.075)

    def tubes_(q):
        cell = torch.stack([(q[:, 1] + 0.095) % 0.063 - 0.0315, (q[:, 2] + 0.095) % 0.063 - 0.0315], 1)
        return step(0.024, 0.021, length(cell)) * (q[:, 1].abs() < 0.09) * (q[:, 2].abs() < 0.092) * (q[:, 0] > 0.13)
    a("Body", STEEL, lambda p: rack(p) - T(0.03, 0, 0), (0.140, 0.085, 0.100), 0.018, tris=60, size=0.3, slots=tubes_, slot_paint=lambda c: shine(c, FLAME * 0.8))
    m.node("Turret", (0, 1.17, 0.36))
    k.gun("Turret", (0.62, 1.34, 0.36), (-0.34, 1.24, 0.36), "cannon")
    k.joint("Turret", (0, 1.20, 0.36), 0.065, 0.13)


@sculpture
def human_incinerator(m):
    """Fuel tanks, a hood and twin burners: the one human that glows orange."""
    m.scale = 1.33, 1.36, 1.33
    m.reach = 1.3
    k = Kit(m)
    a = k.armour
    k.light = FLAME
    k.legs(1.15, 1.2, thigh=GOLD)
    k.skirt(1.12)
    k.torso(bulk=1.15, intakes=FRAME)
    k.head("lens")
    k.shoulders("slab", bulk=0.92)
    k.pack("tanks")
    m.node("ArmR", (0, 1.05, 0.08))
    for s in (1, -1):
        k.arm("ArmR", s, (0.0, 0.86, s * 0.385), (0.18, 0.78, s * 0.34), 1.1)
        k.gun("ArmR", (0.74, 0.74, s * 0.30), (0.06, 0.80, s * 0.345), "flamer")
        m.part("ArmR", "Main", tubes([[(-0.27, 0.92, s * 0.12, 0.020), (-0.18, 0.76, s * 0.36, 0.020), (-0.02, 0.72, s * 0.43, 0.020), (0.12, 0.76, s * 0.36, 0.020)]], 0.015), lambda c: metal(c, FRAME * 1.2, 0.5), 90, lambda p: 0.004 * torch.sin(p[:, 0] * 260))


@sculpture
def human_atlas(m):
    """War machine: the whole upper body turns, with cannons for arms and missiles on its shoulders."""
    m.scale = 2.45, 2.52, 2.45
    m.reach = 2.2
    k = Kit(m)
    a = k.armour
    k.legs(1.3, 1.45)
    k.skirt(1.25)
    k.frame("Body", lambda p: block(turned(p, (0, 0.67, 0)), (0.085, 0.055, 0.20), 0.02), 50)
    m.node("Turret", (0, 0.774, 0))
    k.torso("Turret", 1.3, waist=False)
    k.head("cage", "Turret", x=0.10, y=-0.02)
    k.pack("stacks", "Turret")
    for s in (1, -1):
        a("Turret", TEAM, at(0, 1.08, s * 0.37), (0.125, 0.095, 0.085), 0.04, (0.2, 0), tris=80, size=0.05)
        rack = at(-0.02, 1.275, s * 0.35, rz=10)
        a("Turret", WHITE, rack, (0.135, 0.080, 0.105), 0.024, tris=70, size=0.05)

        def pods(q):
            cell = torch.stack([(q[:, 1] + 0.0735) % 0.049 - 0.0245, (q[:, 2] + 0.098) % 0.049 - 0.0245], 1)
            return step(0.019, 0.016, length(cell)) * (q[:, 1].abs() < 0.072) * (q[:, 2].abs() < 0.096) * (q[:, 0] > 0.13)
        a("Turret", STEEL, lambda p, f=rack: f(p) - T(0.03, 0, 0), (0.135, 0.074, 0.098), 0.014, tris=60, size=0.3, slots=pods, slot_paint=lambda c: shine(c, FLAME * 0.8))
        k.joint("Turret", (0.0, 0.93, s * 0.39), 0.060, 0.075)
        k.gun("Turret", (0.60, 0.80, s * 0.39), (-0.16, 0.90, s * 0.39), "cannon")


@sculpture
def human_paladin(m):
    """The knight of the machines: gilded crest, great sword, tall shield and folded wings."""
    m.scale = 2.45, 2.55, 2.45
    m.reach = 2.2
    k = Kit(m)
    a = k.armour
    k.legs(1.08, 1.1)
    k.skirt(1.1)
    k.torso(bulk=1.1)
    k.head("crown")
    k.shoulders("slab", bulk=1.05)
    k.pack("jets")
    for s in (1, -1):
        for j, (lean, high) in enumerate(((34, 0.27), (58, 0.23), (84, 0.18))):
            a("Body", (TEAM, WHITE, GOLD)[j], lambda p, s=s, t=lean, h=high: turned(p, (-0.30, 1.12, s * 0.12), rx=s * t, rz=18) - T(0, h, 0), (0.050 - 0.008 * j, high, 0.011), 0.012, (0.14, 0), tris=50, size=0.05)
        a("Body", GOLD, at(0, 1.245, s * 0.335, rx=-s * 8), (0.110, 0.012, 0.024), 0.010, tris=40, size=0.05)
    m.node("ArmL", (0, 1.157, -0.335))
    k.arm("ArmL", -1, (-0.01, 0.875, -0.375), (0.20, 0.79, -0.365), 1.05)
    k.shield("ArmL", at(0.305, 0.80, -0.425, ry=14, rz=8), 0.165, 0.30, 0.16)
    m.node("ArmR", (0, 1.157, 0.335))
    k.arm("ArmR", 1, (-0.03, 0.87, 0.385), (0.19, 0.79, 0.405), 1.05)
    k.sword("ArmR", (0.215, 0.800, 0.405), (0.62, 0.76, 0.12), 0.92, 0.068, (0, 0, 1))
