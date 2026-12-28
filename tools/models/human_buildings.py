"""Human buildings: the suits' armour plates, vents and lights grown into bunkers and machinery.

Laid out small, with a footprint about 0.94 wide, so the plates keep the suits' proportions; m.scale
makes them full size."""
import torch

from .human_units import FLAME, Kit, strip, vent
from .human_vanguard import FRAME, GOLD, STEEL, TEAM, WHITE, at, slats
from .sculpt import Placed, T, along, block, bump, cylinder, hanging, hexa, length, metal, over, sculpture, shine, smax, step, tubes, turned, weathered

STONE = hexa("8b8c86")
SKY = hexa("fff2b8")


class Base(Kit):
    def __init__(self, m, scale, half):
        super().__init__(m)
        m.scale = scale, scale, scale
        m.reach = 1.2
        self.half = half

    def armour(self, *args, size=0.062, **more):
        super().armour(*args, size=size * 1.5, **more)

    def slab(self, high=0.045, corner=0.10, stripe=0.17):
        """The paved ground plate, with hazard stripes at the front gate."""
        h = self.half
        eight = lambda grow: lambda q: (q[:, 0].abs() + q[:, 2].abs() - 2 * h + corner + grow) * 0.7071
        self.armour("Body", STONE, at(0, high / 2, 0), (h, high / 2, h), 0.012, tris=110, size=0.115, extra=eight(0),
                    stripes=lambda q: step(h - 0.050, h - 0.046, q[:, 0]) * step(stripe, stripe - 0.004, q[:, 2].abs()))
        self.armour("Body", FRAME, at(0, high + 0.008, 0), (h - 0.035, 0.012, h - 0.035), 0.006, tris=70, size=0.085, extra=eight(-0.01))
        for s in (1, -1):
            for t in (1, -1):
                self.armour("Body", STEEL, at(s * (h - 0.062), high + 0.02, t * (h - 0.062), ry=45), (0.030, 0.030, 0.052), 0.014, tris=40, lamp=lambda q: strip(2, 0, 0.032)(q) * (q[:, 1] > 0.02))

    def stack(self, x, z, low, high, radius, node="Body", fire=FLAME):
        mid, half = (low + high) / 2, (high - low) / 2
        r = lambda p: length(p[:, [0, 2]] - T(x, z))
        collar = lambda p: step(0.020, 0.017, (p[:, 1] - high + 0.03).abs()) + step(0.014, 0.011, (p[:, 1] - mid).abs())

        def paint(c):
            weathered(c, STEEL * 0.85)
            over(c, collar(c.p), weathered, GOLD)
            over(c, step(high - 0.10, high, c.p[:, 1]) * 0.7, weathered, FRAME)
            over(c, step(radius * 0.72, radius * 0.66, r(c.p)) * (c.p[:, 1] > high - 0.035), shine, fire)
        self.m.part(node, "Main", lambda p: smax(cylinder(p, (x, mid, z), (0, 1, 0), radius, half, 0.006), -smax(r(p) - radius * 0.74, high - 0.02 - p[:, 1], 0.003), 0.003), paint, 130,
                    lambda p: 0.010 * collar(p) - 0.004 * slats(p[:, 1], 0.05))

    def pipe(self, path, radius, colour=STEEL, node="Body", tris=90):
        self.m.part(node, "Main", tubes([[(*v, radius) for v in path]], radius * 0.4), lambda c: weathered(c, colour), tris, lambda p: 0.004 * step(0.6, 0.9, torch.sin((p[:, 0] + p[:, 1] + p[:, 2]) * 75)))

    def dish(self, centre, axis, radius, node="Body"):
        axis, base, light = T(*axis) / length(T(*axis)), T(*centre), self.light
        bend = radius * 1.3

        def polar(p):
            q = p - base
            a = q @ axis
            return a, length(q - a[:, None] * axis)

        def shape(p):
            a, r = polar(p)
            return smax(smax((torch.sqrt((a - bend) ** 2 + r ** 2) - bend).abs() - 0.008, r - radius, 0.004), a - bend * 0.8, 0.004)

        def paint(c):
            a, r = polar(c.p)
            weathered(c, WHITE)
            over(c, step(0.0035, 0.002, (r - radius * 0.62).abs()) + step(0.0035, 0.002, (r - radius * 0.32).abs()), weathered, FRAME)
            over(c, step(radius * 0.90, radius * 0.93, r), weathered, GOLD)
        self.m.part(node, "Main", shape, paint, 170)
        tip = [float(v) for v in base + axis * radius * 0.9]
        self.m.part(node, "Main", tubes([[(*centre, 0.010), (*tip, 0.007)]]), lambda c: metal(c, STEEL), 40)
        self.m.part(node, "Main", lambda p: block(p - T(*tip), (0.018, 0.018, 0.018), 0.008), lambda c: shine(c, light), 30)

    def wedge(self, node, colour, place, half, rise, **more):
        """A block whose top slopes down towards +x."""
        self.armour(node, colour, place, half, extra=lambda q: (q[:, 1] - half[1] + rise * (q[:, 0] + half[0])) / (1 + rise * rise) ** 0.5, **more)

    def door(self, x, y, z, half, turn=0, colour=FRAME):
        """A blast door in a striped frame, facing +x of its frame."""
        place = at(x, y, z, ry=turn)
        self.armour("Body", STEEL, place, (0.030, half[0] + 0.030, half[1] + 0.035), 0.018, tris=50, stripes=lambda q: step(half[0], half[0] + 0.004, q[:, 1]))
        self.armour("Body", colour, lambda p: place(p) - T(0.014, -0.012, 0), (0.028, half[0], half[1]), 0.008, tris=40, size=0.2,
                    slots=lambda q: slats(q[:, 1], 0.045) * step(half[1] - 0.012, half[1] - 0.016, q[:, 2].abs()), lamp=lambda q: step(0.007, 0.005, q[:, 2].abs()) * (q[:, 0] > 0.01))


def windows(gap, row=0.0, high=0.010, width=0.8):
    """A row of lit windows along z of a block with this half width."""
    return lambda q: step(high, high - 0.003, (q[:, 1] - row).abs()) * step(0.15, 0.35, torch.sin(q[:, 2] * 6.2832 / gap)) * step(width, width - 0.004, q[:, 2].abs())


@sculpture
def human_command_nexus(m):
    """A stepped citadel: four bastions, a gate and an armoured command bridge on a tower."""
    k = Base(m, 4.0, 0.475)
    a = k.armour
    k.slab(0.05, 0.13)
    a("Body", STEEL, at(0, 0.17, 0), (0.340, 0.125, 0.340), 0.05, (0.20, 0.20), tris=100, size=0.075, slots=lambda q: slats(q[:, 1], 0.030) * step(0.030, 0.026, (q[:, 1] + 0.03).abs()) * step(0.30, 0.296, q[:, [0, 2]].abs().amax(1)) * (torch.sin((q[:, 0] + q[:, 2]) * 24) > 0.2))
    a("Body", TEAM, at(0, 0.305, 0), (0.300, 0.028, 0.300), 0.020, (0.5, 0.5), tris=90, size=0.10, stripes=lambda q: step(0.255, 0.259, q[:, [0, 2]].abs().amax(1)) * step(0.285, 0.281, q[:, [0, 2]].abs().amax(1)))
    for sx in (1, -1):
        for sz in (1, -1):
            x, z = sx * 0.325, sz * 0.325
            a("Body", WHITE, at(x, 0.205, z), (0.105, 0.160, 0.105), 0.04, (0.12, 0.12), tris=70, size=0.07, lamp=lambda q: step(0.055, 0.052, (q[:, 1] - 0.02).abs()) * (step(0.007, 0.005, q[:, 0].abs()) + step(0.007, 0.005, q[:, 2].abs())).clamp(max=1))
            a("Body", TEAM, at(x, 0.385, z), (0.118, 0.040, 0.118), 0.034, (0.7, 0.7), tris=80, size=0.06, stripes=lambda q: step(0.016, 0.012, q[:, 1] + 0.036))
            a("Body", GOLD, at(x, 0.430, z), (0.050, 0.014, 0.050), 0.010, tris=40)
            a("Body", STEEL, at(sx * 0.415, 0.13, sz * 0.415, ry=-sx * sz * 45), (0.045, 0.085, 0.040), 0.026, (0.2, 0.1), tris=50, size=0.05)
    for s in (1, -1):
        a("Body", TEAM, at(0, 0.225, s * 0.365, rx=s * 24), (0.165, 0.085, 0.022), 0.02, tris=60, size=0.06)
        a("Body", STEEL, at(0, 0.13, s * 0.385), (0.120, 0.080, 0.030), 0.02, tris=40, slots=lambda q: slats(q[:, 1], 0.028) * step(0.06, 0.056, q[:, 1].abs()) * step(0.10, 0.096, q[:, 0].abs()))
    k.stack(-0.375, 0.10, 0.05, 0.50, 0.040)
    k.stack(-0.375, -0.10, 0.05, 0.44, 0.040)
    # Gate
    a("Body", WHITE, at(0.350, 0.185, 0), (0.070, 0.135, 0.150), 0.035, (0.25, 0.1), tris=80, size=0.06)
    k.door(0.410, 0.135, 0, (0.085, 0.085))
    a("Body", TEAM, at(0.375, 0.320, 0, rz=-22), (0.080, 0.020, 0.165), 0.016, tris=50, size=0.06)
    k.wedge("Body", STONE, at(0.440, 0.065, 0), (0.032, 0.022, 0.105), 0.55, cut=0.008, tris=40, stripes=lambda q: step(0.085, 0.089, q[:, 2].abs()))
    # Tower and bridge
    a("Body", STEEL, at(0, 0.45, 0), (0.150, 0.140, 0.150), 0.06, (0.18, 0.18), tris=80, size=0.06, slots=lambda q: slats(q[:, 1], 0.03) * step(0.05, 0.046, q[:, 0].abs()) * (q[:, 1].abs() < 0.09))
    for turn in (45, 135, 225, 315):
        a("Body", WHITE, lambda p, t=turn: turned(turned(p, (0, 0.45, 0), ry=t), (0.170, 0, 0), rz=8), (0.028, 0.150, 0.036), 0.018, tris=50, lamp=strip(1, 2, 0.07))
    a("Body", STEEL, at(0.015, 0.590, 0), (0.210, 0.030, 0.230), 0.022, (-0.5, -0.5), tris=70, size=0.06)
    glass = lambda q: step(0.017, 0.014, q[:, 1].abs()) * step(-0.80, -0.70, torch.sin(q[:, 2] * 75) * torch.sin(q[:, 0] * 75 + 1.5))
    a("Body", FRAME, at(0.015, 0.645, 0), (0.205, 0.032, 0.225), 0.030, tris=70, size=0.2, lamp=glass)
    a("Body", TEAM, at(0.0, 0.705, 0), (0.235, 0.036, 0.250), 0.028, (1.1, 1.1), tris=100, size=0.075, fold=True, stripes=lambda q: step(0.010, 0.007, q[:, 1] + 0.030))
    a("Body", WHITE, at(-0.045, 0.765, 0), (0.115, 0.034, 0.115), 0.026, (0.4, 0.4), tris=70, size=0.05, slots=vent(0.022, 0.6, 0.6, (0.034, 0.115)))
    for s in (1, -1):
        a("Body", TEAM, at(-0.09, 0.80, s * 0.150, rx=s * 28, rz=-16), (0.055, 0.115, 0.010), 0.009, (0.25, 0), tris=50, size=0.05)
    k.dish((0.030, 0.840, 0.055), (0.6, 0.75, 0.35), 0.085)
    a("Body", STEEL, at(0.03, 0.81, 0.055), (0.018, 0.035, 0.018), 0.01, tris=30)
    a("Body", STEEL, at(-0.09, 0.90, -0.045), (0.012, 0.125, 0.012), 0.008, (0.04, 0.04), tris=40, lamp=lambda q: step(0.108, 0.111, q[:, 1]))


@sculpture
def human_extraction_refinery(m):
    """A drilling rig over an open pit, tanks behind."""
    k = Base(m, 3.0, 0.4667)
    a = k.armour
    h = k.half
    hole = lambda q: 0.285 - q[:, [0, 2]].abs().amax(1)
    a("Body", STONE, at(0, 0.035, 0), (h, 0.035, h), 0.014, tris=150, size=0.10, extra=lambda q: smax((q[:, 0].abs() + q[:, 2].abs() - 2 * h + 0.12) * 0.7071, hole(q), 0.004),
      stripes=lambda q: step(0.040, 0.036, q[:, [0, 2]].abs().amax(1) - 0.285))
    a("Body", FRAME, at(0, 0.008, 0), (0.30, 0.012, 0.30), 0.005, tris=40)
    # What lies in the pit
    for x, z, high, r, rx, rz in ((0.17, 0.15, 0.20, 0.050, 14, -14), (0.18, -0.12, 0.17, 0.045, -16, -12), (-0.08, 0.20, 0.15, 0.042, 20, 6), (0.03, -0.21, 0.18, 0.040, -12, 8), (-0.20, -0.05, 0.13, 0.038, 0, 20)):
        def shard(p, gem=at(x, 0, z, rx, 0, rz), high=high, r=r):
            q = gem(p)
            side = torch.maximum(q[:, 0].abs(), q[:, 0].abs() * 0.5 + q[:, 2].abs() * 0.866)
            return smax(side - r, (side + (q[:, 1] - high) * 0.45) * 0.91, 0.002)

        def lit(c, gem=at(x, 0, z, rx, 0, rz), high=high):
            shine(c, k.light)
            y = gem(c.p)[:, 1]
            c.glow = k.light * (0.25 + 0.5 * step(0, high, y) + 0.2 * torch.sin(y * 90))[:, None].clamp(0, 1)
        m.part("Body", "Main", shard, lit, 50)
    # Derrick
    for sx in (1, -1):
        for sz in (1, -1):
            a("Body", GOLD, along((sx * 0.105, 0.70, sz * 0.105), (sx * 0.335, 0.06, sz * 0.335)), (0.030, 0.345, 0.030), 0.016, tris=60, size=0.07, stripes=lambda q: step(0.06, 0.055, (q[:, 1] + 0.24).abs()))
            a("Body", STEEL, at(sx * 0.345, 0.10, sz * 0.345), (0.055, 0.045, 0.055), 0.022, (0.3, 0.3), tris=40)
        for turn in (0, 90):
            a("Body", STEEL, lambda p, t=turn, s=sx: turned(turned(p, (0, 0, 0), ry=t), (s * 0.225, 0.36, 0)), (0.014, 0.018, 0.225), 0.010, tris=40, size=0.05)
    a("Body", TEAM, at(0, 0.745, 0), (0.200, 0.070, 0.200), 0.045, (0.35, 0.35), tris=100, size=0.07, stripes=lambda q: step(0.014, 0.010, (q[:, 1] + 0.045).abs()))
    a("Body", WHITE, at(0, 0.835, 0), (0.115, 0.030, 0.115), 0.022, (0.4, 0.4), tris=60, slots=vent(0.02, 0.6, 0.6, (0.03, 0.115)))
    k.stack(0, 0, 0.84, 0.96, 0.045, fire=k.light)
    m.part("Body", "Main", lambda p: cylinder(p, (0, 0.50, 0), (0, 1, 0), 0.040, 0.20, 0.004), lambda c: weathered(c, STEEL), 70, lambda p: -0.005 * slats(p[:, 1], 0.03))
    twist = lambda p: torch.sin(torch.atan2(p[:, 2], p[:, 0]) * 2 + p[:, 1] * 95)
    m.part("Body", "Main", lambda p: smax(length(p[:, [0, 2]]) - (0.02 + 0.40 * (p[:, 1] - 0.06)).clamp(max=0.105), p[:, 1] - 0.33, 0.004) * 0.85,
           lambda c: (weathered(c, STEEL), over(c, step(0.2, 0.6, twist(c.p)), metal, GOLD, 0.8)), 260, lambda p: 0.012 * twist(p), 120)
    # Tanks, pipes and hopper
    for s in (1, -1):
        def tank(c):
            weathered(c, TEAM)
            over(c, step(0.030, 0.026, (c.p[:, 1] - 0.22).abs()), weathered, TEAM * 0.45)
            over(c, step(0.010, 0.007, (c.p[:, 1] - 0.22).abs()), shine, k.light)
        m.part("Body", "Team", lambda p, s=s: cylinder(p, (-0.350, 0.28, s * 0.345), (0, 1, 0), 0.105, 0.225, 0.045), tank, 150, lambda p: 0.007 * step(0.010, 0.007, ((p[:, 1] - 0.28).abs() - 0.13).abs()), density=0.9)
        a("Body", STEEL, at(-0.350, 0.515, s * 0.345), (0.045, 0.020, 0.045), 0.014, tris=40)
        k.pipe([(-0.35, 0.53, s * 0.345), (-0.30, 0.62, s * 0.25), (-0.16, 0.74, s * 0.12)], 0.020, GOLD)
    a("Body", TEAM, at(0.365, 0.155, 0.350), (0.075, 0.085, 0.085), 0.03, (-0.2, -0.2), tris=70, size=0.055, slots=lambda q: (q[:, 1] > 0.07) * step(0.075, 0.070, q[:, [0, 2]].abs().amax(1)), slot_paint=lambda c: shine(c, k.light))
    a("Body", TEAM, at(0.365, 0.145, -0.350), (0.085, 0.075, 0.095), 0.03, tris=70, size=0.055, fold=True)
    a("Body", WHITE, at(0.365, 0.225, -0.350), (0.055, 0.018, 0.065), 0.012, tris=40, slots=lambda q: slats(q[:, 0], 0.024) * (q[:, 2].abs() < 0.045))


@sculpture
def human_war_academy(m):
    """A drill hall behind two giant crossed blades, with a sparring ring in the yard."""
    k = Base(m, 3.0, 0.4667)
    a = k.armour
    k.slab()
    a("Body", WHITE, at(-0.215, 0.22, 0), (0.205, 0.180, 0.400), 0.04, tris=100, size=0.085, lamp=windows(0.105, 0.06, 0.022, 0.34))
    for s in (1, -1):
        a("Body", TEAM, at(-0.215 + s * 0.105, 0.455, 0, rz=-s * 34), (0.150, 0.026, 0.440), 0.020, tris=90, size=0.085, stripes=lambda q: step(0.40, 0.404, q[:, 2].abs()))
        for x in (-0.40, -0.02):
            a("Body", STEEL, at(x, 0.19, s * 0.360), (0.050, 0.155, 0.055), 0.026, (0.12, 0.1), tris=50, size=0.06)
        a("Body", TEAM, at(-0.215, 0.375, s * 0.405), (0.135, 0.070, 0.018), 0.016, (0.9, 0), tris=50, size=0.05, lamp=lambda q: step(0.024, 0.020, q[:, 0].abs() + q[:, 1].abs()))
        # Crossed blades above the gate
        k.sword("Body", (0.115 + s * 0.02, 0.105, s * 0.245), (0, 0.80, -s * 0.60), 0.74, 0.046)
        a("Body", STEEL, at(0.115, 0.085, s * 0.245), (0.055, 0.045, 0.065), 0.022, (0.4, 0.4), tris=50)
        # Practice dummies
        a("Body", FRAME, at(0.335, 0.14, s * 0.350), (0.012, 0.09, 0.012), 0.006, tris=30)
        a("Body", GOLD, at(0.335, 0.185, s * 0.350), (0.028, 0.052, 0.050), 0.018, (-0.1, -0.35), tris=50, size=0.05, stripes=lambda q: step(0.014, 0.011, q[:, 1].abs()))
        a("Body", STEEL, at(0.335, 0.262, s * 0.350), (0.024, 0.022, 0.024), 0.012, tris=30)
    a("Body", GOLD, at(-0.215, 0.545, 0), (0.038, 0.024, 0.445), 0.016, tris=50, size=0.08)
    k.door(0.015, 0.155, 0, (0.095, 0.105))
    a("Body", WHITE, at(0.035, 0.295, 0), (0.045, 0.030, 0.185), 0.022, tris=50, size=0.05)
    r = lambda p: length(p[:, [0, 2]] - T(0.265, 0))

    def ring(c):
        weathered(c, TEAM)
        over(c, step(0.012, 0.009, (r(c.p) - 0.120).abs()), weathered, TEAM * 0.4)
        over(c, step(0.006, 0.004, (r(c.p) - 0.078).abs()), shine, k.light)
        over(c, step(0.038, 0.034, r(c.p)), weathered, TEAM * 0.4)
    m.part("Body", "Team", lambda p: cylinder(p, (0.265, 0.065, 0), (0, 1, 0), 0.155, 0.020, 0.008), ring, 110)


@sculpture
def human_ballistics_foundry(m):
    """Saw-tooth furnace roof, two stacks, a finished barrel on its cradle and rows of shells."""
    k = Base(m, 3.0, 0.4667)
    a = k.armour
    k.light = FLAME
    k.slab()
    a("Body", STEEL, at(-0.115, 0.195, -0.095), (0.325, 0.150, 0.340), 0.04, tris=100, size=0.085, slots=lambda q: slats(q[:, 1], 0.03) * step(0.035, 0.031, (q[:, 1] - 0.06).abs()) * (torch.sin(q[:, 2] * 30) > 0))
    for i in range(3):
        k.wedge("Body", TEAM, at(-0.330 + i * 0.215, 0.435, -0.095, ry=180), (0.108, 0.105, 0.345), 0.85, cut=0.014, tris=90, size=0.075, lamp=lambda q: step(-0.100, -0.104, q[:, 0]) * step(0.045, 0.041, (q[:, 1] - 0.025).abs()) * step(-0.6, -0.4, torch.sin(q[:, 2] * 72)))
    k.door(0.215, 0.145, -0.095, (0.085, 0.140))
    for x in (-0.36, -0.19):
        k.stack(x, 0.345, 0.05, 0.93, 0.062)
        a("Body", STEEL, at(x, 0.11, 0.345), (0.080, 0.070, 0.080), 0.03, (0.2, 0.2), tris=50, slots=vent(0.025, 0.6, 0.6, (0.07, 0.08)))
    k.pipe([(-0.36, 0.52, 0.345), (-0.36, 0.52, 0.22)], 0.026, GOLD)
    k.gun("Body", (0.460, 0.235, 0.345), (-0.060, 0.235, 0.345), "cannon")
    for x in (0.06, 0.31):
        a("Body", GOLD, at(x, 0.115, 0.345), (0.030, 0.070, 0.090), 0.022, (0, 0.4), tris=50, size=0.05)
    for z in (-0.375, -0.250, -0.125, 0.0):
        def shell(c):
            y = c.p[:, 1]
            weathered(c, GOLD)
            over(c, step(0.205, 0.210, y), weathered, STEEL)
            over(c, step(0.010, 0.007, (y - 0.207).abs()), weathered, FRAME)
            over(c, step(0.010, 0.007, (y - 0.255).abs()), shine, FLAME)
        m.part("Body", "Main", lambda p, z=z: smax(cylinder(p, (0.370, 0.18, z), (0, 1, 0), 0.046, 0.150, 0.006), length(p[:, [0, 2]] - T(0.370, z)) + 0.42 * (p[:, 1] - 0.32), 0.01), shell, 90)


@sculpture
def human_military_research_complex(m):
    """A glowing reactor clasped by armoured petals, containment rings above it and lab pods round it."""
    k = Base(m, 3.0, 0.4667)
    a = k.armour
    k.slab(0.045, 0.14)
    around = lambda p: torch.atan2(p[:, 2], p[:, 0])
    m.part("Body", "Main", lambda p: cylinder(p, (0, 0.115, 0), (0, 1, 0), 0.350, 0.080, 0.025), lambda c: (weathered(c, WHITE), over(c, step(0.012, 0.009, (c.p[:, 1] - 0.12).abs()) * (torch.sin(around(c.p) * 30) > -0.4), shine, k.light)), 200,
           lambda p: -0.005 * bump((around(p) * 20 / 6.2832) % 1 - 0.5, 0.05), density=0.8)

    def core(c):
        d = c.p - T(0, 0.24, 0)
        lon, lat = around(d) * 15 / 6.2832, torch.asin((d[:, 1] / length(d)).clamp(-1, 1)) * 7
        shine(c, k.light)
        c.glow = k.light * (0.42 + 0.35 * d[:, 1] / 0.25 + 0.2 * torch.sin(lon * 9) * torch.sin(lat * 9))[:, None].clamp(0.1, 1)
        over(c, torch.maximum(bump(lon % 1 - 0.5, 0.09), bump(lat % 1 - 0.5, 0.09)), weathered, STEEL)
    m.part("Body", "Main", lambda p: smax(length(p - T(0, 0.24, 0)) - 0.255, 0.17 - p[:, 1], 0.01), core, 300)
    for turn in range(36, 360, 72):
        def petal(x, y, lean, turn=turn):
            return lambda p: turned(turned(p, (0, 0, 0), ry=turn), (x, y, 0), rz=lean)
        a("Body", TEAM, petal(0.330, 0.265, 10), (0.032, 0.150, 0.105), 0.026, (0, 0.12), tris=70, size=0.07, lamp=strip(1, 2, 0.07))
        a("Body", TEAM, petal(0.225, 0.480, 52), (0.028, 0.120, 0.082), 0.024, (0, 0.28), tris=70, size=0.065)
        a("Body", STEEL, petal(0.355, 0.115, 8), (0.045, 0.080, 0.055), 0.024, (0.3, 0.1), tris=50)
        a("Body", GOLD, petal(0.302, 0.405, 30), (0.036, 0.026, 0.050), 0.016, tris=40)
    a("Body", STEEL, at(0, 0.565, 0), (0.105, 0.045, 0.105), 0.032, (0.4, 0.4), tris=70, slots=vent(0.024, 0.6, 0.6, (0.045, 0.105)))
    a("Body", WHITE, at(0, 0.765, 0), (0.026, 0.180, 0.026), 0.012, (0.06, 0.06), tris=50, size=0.05)
    for y, r in ((0.665, 0.115), (0.755, 0.088), (0.835, 0.062)):
        m.part("Body", "Main", lambda p, y=y, r=r: block(torch.stack([length(p[:, [0, 2]]) - r, p[:, 1] - y, 0 * p[:, 0]], 1), (0.013, 0.013, 1), 0.007),
               lambda c, r=r: (weathered(c, GOLD), over(c, step(r - 0.004, r - 0.008, length(c.p[:, [0, 2]])), shine, k.light)), 130, grid=100)
        a("Body", STEEL, at(0, y, 0, ry=45), (r, 0.006, 0.008), 0.004, tris=30, size=0.2)
    m.part("Body", "Main", lambda p: block(p - T(0, 0.965, 0), (0.026, 0.032, 0.026), 0.018), lambda c: shine(c, k.light), 40)
    for x, z in ((0.375, 0.375), (0.375, -0.375), (-0.375, -0.375)):
        a("Body", WHITE, at(x, 0.105, z, ry=45), (0.068, 0.060, 0.068), 0.030, (0.2, 0.2), tris=60, size=0.05, lamp=lambda q: step(0.010, 0.007, (q[:, 1] - 0.01).abs()) * step(0.045, 0.042, q[:, [0, 2]].abs().amin(1)))
    a("Body", STEEL, at(-0.375, 0.13, 0.375), (0.034, 0.085, 0.034), 0.016, (0.15, 0.15), tris=40)
    k.dish((-0.365, 0.235, 0.370), (0.6, 0.8, -0.3), 0.100)


def rockets(half, cell):
    """Tubes in rows on the front of a block with this half height and width."""
    def mask(q):
        spot = torch.stack([(q[:, i] + half[i - 1]) % cell - cell / 2 for i in (1, 2)], 1)
        return step(cell * 0.39, cell * 0.32, length(spot)) * (q[:, 1].abs() < half[0]) * (q[:, 2].abs() < half[1]) * (q[:, 0] > 0.10)
    return mask


@sculpture
def human_armored_operations_center(m):
    """A low, thick bunker under two great shoulder plates, with rocket boxes on its cupola."""
    k = Base(m, 3.0, 0.4667)
    a = k.armour
    k.light = FLAME
    k.slab()
    a("Body", STEEL, at(-0.03, 0.185, 0), (0.400, 0.145, 0.375), 0.07, (0.45, 0.45), tris=120, size=0.09)
    for s in (1, -1):
        a("Body", TEAM, at(-0.055, 0.350, s * 0.250, rx=s * 24), (0.300, 0.048, 0.175), 0.036, (0.35, 0.35), tris=150, size=0.095, stripes=lambda q: step(0.262, 0.266, q[:, 0]))
        a("Body", GOLD, at(-0.055, 0.302, s * 0.268, rx=s * 24), (0.320, 0.018, 0.188), 0.014, tris=60, size=0.08)
        for x in (-0.28, -0.08, 0.12):
            a("Body", WHITE, at(x, 0.145, s * 0.385, rx=-s * 18), (0.050, 0.115, 0.050), 0.026, tris=50, size=0.055, slots=lambda q: slats(q[:, 1], 0.026) * step(0.06, 0.056, q[:, 1].abs()) * step(0.034, 0.030, q[:, 0].abs()))
        # Tower shields flank the door
        a("Body", TEAM, at(0.395, 0.205, s * 0.255), (0.030, 0.165, 0.115), 0.028, (0, 0.10), tris=70, size=0.06, lamp=lambda q: step(0.030, 0.026, q[:, 2].abs() + 0.5 * q[:, 1].abs()) * (q[:, 0] > 0))
        a("Body", STEEL, at(0.365, 0.095, s * 0.255), (0.045, 0.060, 0.080), 0.022, tris=40)
        rack = at(-0.055, 0.590, s * 0.092, rz=20)
        a("Body", WHITE, rack, (0.120, 0.060, 0.068), 0.020, tris=60, size=0.05)
        a("Body", FRAME, lambda p, f=rack: f(p) - T(0.02, 0, 0), (0.115, 0.054, 0.061), 0.012, tris=50, size=0.3, slots=rockets((0.057, 0.057), 0.038), slot_paint=lambda c: shine(c, FLAME))
    a("Body", WHITE, at(0.330, 0.205, 0), (0.060, 0.150, 0.150), 0.036, (0.2, 0.1), tris=70, size=0.06)
    k.door(0.385, 0.155, 0, (0.085, 0.095))
    a("Body", STEEL, at(-0.055, 0.430, 0), (0.200, 0.065, 0.125), 0.035, (0.3, 0.3), tris=70, size=0.06, lamp=lambda q: step(0.013, 0.010, (q[:, 1] - 0.015).abs()) * step(0.085, 0.081, q[:, 2].abs()) * (q[:, 0] > 0.1))
    a("Body", TEAM, at(-0.055, 0.505, 0), (0.165, 0.022, 0.105), 0.018, tris=60, size=0.06)
    k.stack(-0.365, 0.0, 0.05, 0.62, 0.050)


@sculpture
def human_mechanized_assembly_plant(m):
    """An open assembly floor between two halls, a travelling gantry and a half-built war machine."""
    k = Base(m, 3.88, 0.475)
    a = k.armour
    k.slab(0.05)
    for s in (1, -1):
        a("Body", STEEL, at(-0.02, 0.265, s * 0.365), (0.390, 0.215, 0.095), 0.034, tris=110, size=0.085, lamp=lambda q: step(0.016, 0.013, (q[:, 1] - 0.07).abs()) * step(0.1, 0.3, torch.sin(q[:, 0] * 62)) * (q[:, 0].abs() < 0.33))
        a("Body", TEAM, at(-0.02, 0.510, s * 0.365), (0.405, 0.038, 0.108), 0.030, (0.2, 0.8), tris=100, size=0.085, stripes=lambda q: step(0.36, 0.364, q[:, 0].abs()))
        for x in (-0.28, 0.02, 0.32):
            a("Body", WHITE, at(x, 0.235, s * 0.440, rx=-s * 7), (0.036, 0.180, 0.030), 0.018, tris=40, size=0.05)
        a("Body", WHITE, at(0.400, 0.290, s * 0.355), (0.058, 0.245, 0.080), 0.030, (0.08, 0.08), tris=70, size=0.06, lamp=lambda q: strip(1, 2, 0.13)(q) * (q[:, 0] > 0))
        a("Body", TEAM, at(0.400, 0.555, s * 0.355), (0.066, 0.026, 0.088), 0.022, (0.6, 0.6), tris=50, size=0.05)
        k.stack(-0.375, s * 0.150, 0.58, 0.82, 0.050)
        a("Body", GOLD, at(0.10, 0.072, s * 0.225), (0.330, 0.012, 0.018), 0.008, tris=40, stripes=lambda q: q[:, 1] * 0 + 1)
        a("Body", GOLD, at(0.190, 0.615, s * 0.360), (0.050, 0.095, 0.040), 0.022, (0.2, 0.1), tris=50, size=0.05)
        # Welding arms
        k.pipe([(-0.08, 0.54, s * 0.29), (-0.05, 0.64, s * 0.20), (0.04, 0.47, s * 0.155)], 0.017, GOLD)
        m.part("Body", "Main", lambda p, s=s: length(p - T(0.045, 0.460, s * 0.150)) - 0.016, lambda c: shine(c, SKY), 30)
    a("Body", STEEL, at(-0.365, 0.300, 0), (0.095, 0.250, 0.285), 0.034, tris=80, size=0.085, slots=vent(0.034, 0.5, 0.8, (0.25, 0.285)))
    a("Body", TEAM, at(-0.365, 0.580, 0), (0.108, 0.036, 0.280), 0.028, (0.8, 0.2), tris=80, size=0.08)
    # Gantry
    a("Body", GOLD, at(0.190, 0.720, 0), (0.044, 0.036, 0.410), 0.018, tris=60, size=0.07, stripes=lambda q: step(0.10, 0.096, (q[:, 2].abs() - 0.25).abs()))
    a("Body", STEEL, at(0.190, 0.665, 0), (0.060, 0.034, 0.075), 0.018, tris=50, lamp=lambda q: step(0.012, 0.009, q[:, 1].abs()) * (q[:, 0].abs() > 0.05))
    a("Body", FRAME, at(0.190, 0.600, 0), (0.007, 0.060, 0.007), 0.003, tris=30)
    # The machine on the floor, still without its arms
    machine = Kit(Placed(m, lambda p: (p - T(0.10, 0.065, 0)) / 0.36, 0.36, "Body", 0.55, 1.3))
    machine.legs(1.3, 1.45)
    machine.torso(bulk=1.3)
    machine.head("cage", x=0.10)


@sculpture
def human_bastion_turret(m):
    """A pillbox with armour skirts under a twin-gunned turret."""
    k = Base(m, 2.1, 0.4286)
    a = k.armour
    k.light = FLAME
    a("Body", STONE, at(0, 0.03, 0), (0.425, 0.030, 0.425), 0.012, tris=70, size=0.10, extra=lambda q: (q[:, 0].abs() + q[:, 2].abs() - 0.60) * 0.7071)
    m.part("Body", "Main", lambda p: cylinder(p, (0, 0.22, 0), (0, 1, 0), 0.270, 0.180, 0.03), lambda c: weathered(c, STEEL), 100, lambda p: -0.006 * slats(p[:, 1], 0.05))
    for i in range(6):
        skirt = lambda p, t=i * 60: turned(turned(p, (0, 0, 0), ry=t), (0.310, 0.205, 0), rz=22)
        a("Body", TEAM if i % 2 == 0 else WHITE, skirt, (0.034, 0.175, 0.155), 0.028, (0, 0.28), tris=60, size=0.07, lamp=(lambda q: strip(1, 2, 0.07, 0.009)(q) * (q[:, 0] > 0)) if i % 2 else None)
    ribs = lambda p: -0.006 * slats(torch.atan2(p[:, 2], p[:, 0]), 6.2832 / 24)
    m.part("Body", "Main", lambda p: cylinder(p, (0, 0.425, 0), (0, 1, 0), 0.215, 0.030, 0.008), lambda c: weathered(c, GOLD), 90, ribs)
    m.node("Turret", (0, 0.452, 0))
    a("Turret", TEAM, at(-0.035, 0.560, 0), (0.235, 0.095, 0.195), 0.055, (0.35, 0.25), tris=120, size=0.07, fold=True, stripes=lambda q: step(0.014, 0.010, (q[:, 1] + 0.055).abs()))
    a("Turret", FRAME, at(0.185, 0.545, 0), (0.060, 0.062, 0.150), 0.024, tris=50)
    a("Turret", STEEL, at(-0.285, 0.555, 0), (0.055, 0.070, 0.135), 0.024, tris=50, slots=vent(0.026, 0.7, 0.8, (0.07, 0.135)))
    for s in (1, -1):
        k.gun("Turret", (0.620, 0.550, s * 0.095), (0.120, 0.550, s * 0.095), "cannon")
    a("Turret", WHITE, at(-0.075, 0.665, 0.070), (0.065, 0.024, 0.065), 0.022, tris=50)
    a("Turret", STEEL, at(0.020, 0.670, -0.080), (0.040, 0.030, 0.036), 0.014, tris=40, lamp=lambda q: step(0.018, 0.014, q[:, 1:].abs().amax(1)) * (q[:, 0] > 0.02))


@sculpture
def human_skywatch_battery(m):
    """Quad guns pitched at the sky and a tracking radar on a slim mount."""
    k = Base(m, 2.3, 0.391)
    a = k.armour
    k.slab(0.05, 0.12, 0.10)
    for sx in (1, -1):
        for sz in (1, -1):
            a("Body", STEEL, at(sx * 0.270, 0.110, sz * 0.270, ry=-sx * sz * 45), (0.080, 0.060, 0.045), 0.024, (0.6, 0.1), tris=40)
    for turn in range(0, 360, 90):
        a("Body", TEAM, lambda p, t=turn: turned(turned(p, (0, 0, 0), ry=t), (0.255, 0.125, 0), rz=50), (0.024, 0.105, 0.160), 0.020, tris=60, size=0.06, stripes=lambda q: step(-0.085, -0.089, q[:, 1]))
    a("Body", WHITE, at(0, 0.230, 0), (0.150, 0.170, 0.150), 0.060, (0.30, 0.30), tris=80, size=0.06, lamp=strip(1, 2, 0.09, 0.008))
    m.part("Body", "Main", lambda p: cylinder(p, (0, 0.400, 0), (0, 1, 0), 0.165, 0.022, 0.008), lambda c: weathered(c, GOLD), 80, lambda p: -0.006 * slats(torch.atan2(p[:, 2], p[:, 0]), 6.2832 / 20))
    m.node("Turret", (0, 0.422, 0))
    a("Turret", STEEL, at(-0.02, 0.500, 0), (0.125, 0.085, 0.105), 0.034, (0.2, 0), tris=70, size=0.05, slots=vent(0.024, 0.6, 0.6, (0.085, 0.105)))
    k.joint("Turret", (0, 0.580, 0), 0.050, 0.150)
    tip = at(0, 0.590, 0, rz=52)
    for s in (1, -1):
        a("Turret", TEAM, lambda p, s=s: tip(p) - T(0.015, 0, s * 0.215), (0.165, 0.115, 0.090), 0.034, tris=90, size=0.06, fold=True, stripes=lambda q: step(0.018, 0.014, (q[:, 0] - 0.115).abs()))
        a("Turret", FRAME, lambda p, s=s: tip(p) - T(0.180, 0, s * 0.215), (0.020, 0.095, 0.072), 0.012, tris=40)
        for y in (0.050, -0.050):
            hub = lambda p, y=y, s=s: length((tip(p) - T(0, y, s * 0.215))[:, 1:])

            def barrel(c, hub=hub):
                x = tip(c.p)[:, 0]
                weathered(c, STEEL * 0.8)
                over(c, step(0.415, 0.420, x), weathered, GOLD)
                over(c, step(0.017, 0.013, hub(c.p)) * (x > 0.46), shine, k.light)
            m.part("Turret", "Main", lambda p, hub=hub: smax(hub(p) - 0.024 - 0.010 * step(0.410, 0.420, tip(p)[:, 0]), (tip(p)[:, 0] - 0.33).abs() - 0.155, 0.004), barrel, 80, lambda p: -0.004 * slats(tip(p)[:, 0], 0.035))
    a("Turret", STEEL, at(-0.135, 0.665, 0, rz=12), (0.016, 0.110, 0.016), 0.008, tris=30)
    a("Turret", TEAM, at(-0.155, 0.810, 0, rz=16), (0.014, 0.060, 0.200), 0.010, (0, -0.25), tris=60, size=0.05, slots=lambda q: slats(q[:, 2], 0.030) * (q[:, 1].abs() < 0.04) * (q[:, 0] > 0))
    m.part("Turret", "Main", lambda p: block(p - T(-0.095, 0.815, 0), (0.026, 0.016, 0.016), 0.010), lambda c: shine(c, k.light), 30)


@sculpture
def human_rally_flag(m):
    """A beacon with a waving banner."""
    m.scale = 1.6, 1.6, 1.6
    k = Kit(m)
    a = k.armour
    a("Body", STEEL, at(0, 0.05, 0), (0.150, 0.050, 0.150), 0.035, (0.5, 0.5), tris=70, extra=lambda q: (q[:, 0].abs() + q[:, 2].abs() - 0.22) * 0.7071, stripes=lambda q: step(-0.015, -0.019, q[:, 1]))
    for turn in (60, 180, 300):
        a("Body", WHITE, lambda p, t=turn: turned(turned(p, (0, 0, 0), ry=t), (0.185, 0.045, 0), rz=-18), (0.075, 0.028, 0.036), 0.016, tris=40)
    m.part("Body", "Main", lambda p: cylinder(p, (0, 0.125, 0), (0, 1, 0), 0.075, 0.022, 0.006), lambda c: shine(c, k.light), 60)
    a("Body", STEEL, at(0, 0.85, 0), (0.020, 0.72, 0.020), 0.010, tris=60, size=0.12, lamp=lambda q: step(0.004, 0.003, q[:, 0].abs()) * (torch.sin(q[:, 1] * 40) > 0.3))
    a("Body", GOLD, at(0, 1.62, 0), (0.030, 0.070, 0.030), 0.022, (0.35, 0.35), tris=40)
    a("Body", GOLD, at(0.10, 1.50, 0), (0.125, 0.012, 0.012), 0.006, tris=30)

    def banner(p):
        x, y = p[:, 0], p[:, 1] - 1.21 + 0.06 * p[:, 0]
        wave = 0.030 * torch.sin(x * 7.5) * step(0.0, 0.25, x)
        edge = torch.stack([0.02 - x, y.abs() - 0.27, x - 0.80 + 0.5 * (0.27 - y.abs())], 1).amax(1)
        return smax(((p[:, 2] - wave).abs() - 0.009) * 0.85, edge, 0.004)

    def woven(c):
        x, y = c.p[:, 0], (c.p[:, 1] - 1.21 + 0.06 * c.p[:, 0]).abs()
        weathered(c, TEAM, 0.7)
        c.albedo = c.albedo * (0.90 + 0.10 * torch.sin(c.p[:, 1] * 900) * torch.sin(x * 900))[:, None]
        chevron = (x - 0.20 - 0.8 * y) % 0.11 - 0.055
        marks = step(0.028, 0.024, chevron.abs()) * step(0.16, 0.156, y) * step(0.24, 0.0, (x - 0.31 - 0.8 * y).abs() - 0.0) * ((x - 0.31 - 0.8 * y).abs() < 0.11)
        over(c, (step(0.215, 0.219, y) * step(0.25, 0.246, y) + step(0.1, 0.3, marks)).clamp(max=1), weathered, TEAM * 0.4)
    m.hang("Loose_Banner_1", (0.02, 1.21, 0))
    m.part("Loose_Banner_1", "Team", banner, woven, 360, lambda p: 0.003 * torch.sin(p[:, 0] * 60 + p[:, 1] * 8), 130,
           sway=hanging((0.026, 1.21, 0), (0.80, 1.16, 0), (0, 1, 0), 0.60))
