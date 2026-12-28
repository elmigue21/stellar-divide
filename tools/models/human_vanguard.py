"""Humans are machines: angular battle suits of riveted plates over dark frames, with vents,
thrusters and cyan lights."""
import torch

from .sculpt import (T, along, block, bump, cylinder, hanging, hexa, length, metal, over, panels, scatter, sculpture, shine, smax, step, tubes,
                     turned, weathered)

WHITE, GOLD, STEEL, FRAME, CYAN, TEAM = (hexa(c) for c in ("d6d3c9", "e0a02c", "7b838c", "2b3038", "4fe6ff", "f4f4f4"))


def frame_paint(c):
    metal(c, FRAME, 0.5, 0.8)


def slats(v, gap=0.02):
    """Louvres: 1 in the slots."""
    return step(0.35, 0.75, 0.5 + 0.5 * torch.sin(v * 6.2832 / gap))


def at(x, y, z, rx=0, ry=0, rz=0):
    """The frame of something placed there and rotated."""
    return lambda p: turned(p, (x, y, z), rx, ry, rz)


class Suit:
    """Adds armour blocks to a model, each with its own panel lines and wear."""

    uneven = False  # irregular panel lines

    def __init__(self, m):
        self.m = m
        self.count = 0
        self.light = CYAN

    def armour(self, node, colour, place, half, cut=0.02, taper=(0, 0), shear=0.0, tris=60, size=0.062, lamp=None, slots=None,
               stripes=None, fold=False, extra=None, slot_paint=None, density=1.0):
        self.count += 1
        seed, light = self.count * 1.37, self.light
        half_ = T(*half)

        def local(p):
            q = place(p)
            return q

        def seams(q):
            return panels(q * T(1, 1, 1) if not fold else torch.stack([q[:, 0], q[:, 1], q[:, 2].abs()], 1), half, size, seed, self.uneven)

        def shape(p):
            d = block(local(p), half, cut, taper, shear)
            return d if extra is None else smax(d, extra(local(p)), 0.004)

        def relief(p):
            q = local(p)
            seam, chance, rivet = seams(q)
            h = -0.004 * seam + 0.0022 * (chance > 0.6) + 0.0025 * rivet
            if slots:
                h = h * (1 - slots(q)) - 0.009 * slots(q)
            if lamp:
                h = h * (1 - lamp(q)) - 0.003 * lamp(q)
            return h

        def paint(c):
            q = local(c.p)
            seam, chance, rivet = seams(q)
            weathered(c, colour * (0.84 + 0.22 * chance)[:, None])
            if stripes:
                bar = step(-0.15, 0.15, torch.sin((q[:, 1] + q[:, 2] + q[:, 0]) * 150)) * stripes(q)
                over(c, stripes(q), weathered, GOLD if colour is not TEAM else TEAM * 0.95)
                over(c, bar, weathered, FRAME if colour is not TEAM else TEAM * 0.45)
            c.albedo = c.albedo * (1 - 0.72 * seam)[:, None]
            c.albedo = c.albedo * (1 + 0.25 * rivet)[:, None]
            if slots:
                over(c, slots(q), slot_paint or frame_paint)
            if lamp:
                over(c, lamp(q), shine, light)
        self.m.part(node, "Team" if colour is TEAM else "Main", shape, paint, tris, relief, 90, density)

    def frame(self, node, shape, tris, rib=None):
        self.m.part(node, "Main", shape, frame_paint, tris, rib)

    def joint(self, node, centre, radius, half, tris=70):
        def ring(p):
            return length(p[:, :2] - T(*centre[:2])) / radius

        def paint(c):
            r = ring(c.p)
            metal(c, STEEL, 0.7, 0.9)
            over(c, step(0.62, 0.55, r), frame_paint)
            over(c, step(0.28, 0.22, r), metal, GOLD, 0.8)
        self.m.part(node, "Main", lambda p: cylinder(p, centre, (0, 0, 1), radius, half, 0.008), paint, tris,
                    lambda p: -0.007 * step(0.62, 0.55, ring(p)) + 0.006 * step(0.28, 0.22, ring(p)))

    def nozzle(self, node, centre, axis, radius, tris=110):
        axis, base, light = T(*axis) / length(T(*axis)), T(*centre), self.light

        def parts(p):
            q = p - base
            a = q @ axis
            return a, length(q - a[:, None] * axis)

        def shape(p):
            a, r = parts(p)
            flare = radius + 0.45 * a
            shell = smax(r - flare, a.abs() - 0.04, 0.003)
            return smax(shell, -smax(r - flare + 0.009, 0.012 - a, 0.003), 0.002)

        def paint(c):
            a, r = parts(c.p)
            weathered(c, STEEL * 0.7)
            over(c, step(-0.007, -0.012, r - radius - 0.45 * a) * step(-0.01, 0.0, a), shine, light, 0.9)
        self.m.part(node, "Main", shape, paint, tris, lambda p: 0.002 * torch.sin(parts(p)[0] * 420))


@sculpture
def human_vanguard(m):
    suit = Suit(m)
    armour = suit.armour

    # Frame under the armour
    suit.frame("Body", lambda p: block(turned(p, (-0.01, 0.80, 0)), (0.075, 0.15, 0.085), 0.02), 60, lambda p: -0.007 * slats(p[:, 1], 0.028))
    suit.frame("Body", lambda p: block(turned(p, (0, 0.67, 0)), (0.075, 0.045, 0.165), 0.02), 50)
    suit.frame("Body", lambda p: cylinder(p, (0, 1.17, 0), (0, 1, 0), 0.05, 0.08), 50, lambda p: -0.005 * slats(p[:, 1], 0.02))

    # Torso: a wedge that widens to the shoulders, twin intakes and a lit core
    armour("Body", TEAM, at(-0.01, 1.015, 0), (0.125, 0.125, 0.165), 0.035, (-0.25, -0.30), tris=90, fold=True)
    armour("Body", WHITE, at(0.02, 0.835, 0), (0.095, 0.042, 0.105), 0.025, (-0.3, -0.4), tris=60, fold=True)
    armour("Body", GOLD, at(0.10, 0.775, 0, rz=8), (0.03, 0.05, 0.05), 0.02, (0, -0.35), tris=50, size=0.04)
    for s in (1, -1):
        armour("Body", TEAM, at(0.105, 1.055, s * 0.105, ry=-s * 14, rz=-14), (0.085, 0.072, 0.088), 0.028, (0, 0), 0.25, tris=90, size=0.058)
        armour("Body", GOLD, at(0.188, 1.045, s * 0.118, ry=-s * 14, rz=-14), (0.022, 0.040, 0.055), 0.012, tris=50, size=0.2,
               slots=lambda q: slats(q[:, 1], 0.021) * step(0.048, 0.044, q[:, 2].abs()) * step(0.034, 0.03, q[:, 1].abs()))
        armour("Body", WHITE, at(0.0, 1.165, s * 0.10, rx=s * 18), (0.115, 0.024, 0.052), 0.018, tris=50)
    armour("Body", WHITE, at(0.165, 0.985, 0, rz=6), (0.045, 0.098, 0.042), 0.022, (-0.15, -0.12), tris=70, size=0.05,
           lamp=lambda q: step(0.027, 0.023, q[:, 2].abs() + 0.55 * (q[:, 1] - 0.025).abs()) * (q[:, 0] > 0.02))

    # Head: brow plate, lit visor, jaw guard, side pods and swept antennae
    armour("Body", WHITE, at(-0.005, 1.295, 0), (0.088, 0.072, 0.072), 0.034, (0.30, 0.30), tris=90, size=0.05, fold=True, density=1.4)
    armour("Body", FRAME, at(0.062, 1.285, 0), (0.03, 0.03, 0.058), 0.012, tris=40, density=1.2)
    m.part("Body", "Main", lambda p: block(turned(p, (0.080, 1.292, 0)), (0.017, 0.0125, 0.052), 0.008),
           lambda c: (shine(c, CYAN), over(c, step(0.030, 0.012, (c.p[:, 2].abs() - 0.028).abs()) * 0.8, shine, T(1, 1, 1))), 40)
    armour("Body", TEAM, at(0.072, 1.325, 0, rz=-16), (0.045, 0.016, 0.062), 0.012, (0, 0), tris=50, fold=True, density=1.2)
    armour("Body", WHITE, at(0.068, 1.240, 0, rz=12), (0.036, 0.036, 0.040), 0.018, (0, -0.35), tris=60, size=0.2, density=1.4,
           slots=lambda q: slats(q[:, 1] + 0.3 * q[:, 2].abs(), 0.018) * step(0.008, 0.012, q[:, 2].abs()) * step(0.03, 0.026, q[:, 2].abs()) * (q[:, 0] > 0.01))
    armour("Body", TEAM, at(-0.012, 1.385, 0, rz=-6), (0.105, 0.030, 0.017), 0.022, tris=50, size=0.05, density=1.2)
    for s in (1, -1):
        armour("Body", STEEL, at(-0.012, 1.29, s * 0.082), (0.036, 0.040, 0.016), 0.016, tris=50, size=0.2, lamp=lambda q: step(0.016, 0.013, length(q[:, :2])))
        armour("Body", WHITE, at(-0.055, 1.405, s * 0.105, rx=s * 10, rz=24), (0.017, 0.105, 0.007), 0.012, (0.10, 0), tris=40, size=0.07)

    # Pack: thruster block, bells and stabiliser fins
    armour("Body", STEEL, at(-0.195, 1.03, 0), (0.065, 0.125, 0.125), 0.03, tris=80, fold=True,
           slots=lambda q: slats(q[:, 1], 0.026) * step(0.05, 0.045, q[:, 2].abs()) * (q[:, 0] < -0.05) * step(0.09, 0.085, q[:, 1].abs()))
    for s in (1, -1):
        armour("Body", WHITE, at(-0.225, 1.10, s * 0.105), (0.065, 0.080, 0.045), 0.022, tris=60, lamp=lambda q: step(0.006, 0.004, (q[:, 1] + 0.02).abs()) * (q[:, 0] < -0.05))
        suit.nozzle("Body", (-0.265, 0.915, s * 0.075), (-0.55, -0.83, 0), 0.036)
        armour("Body", TEAM, at(-0.315, 1.235, s * 0.185, rx=s * 28, rz=26), (0.052, 0.165, 0.012), 0.03, (0.17, 0), tris=60, size=0.07,
               stripes=lambda q: step(0.018, 0.015, (q[:, 1] - 0.10).abs()))

    # Whip aerial on the pack
    root, tip = (-0.235, 1.165, -0.125), (-0.330, 1.600, -0.145)
    m.part("Body", "Main", lambda p: cylinder(p, (-0.232, 1.170, -0.125), (-0.2, 1, 0), 0.020, 0.022, 0.006), lambda c: weathered(c, FRAME), 40)
    m.hang("Loose_Antenna_1", root)
    m.part("Loose_Antenna_1", "Main", tubes([[(*root, 0.0085), (*tip, 0.0050)]]), lambda c: (weathered(c, FRAME), over(c, step(0.02, 0.0, (c.p[:, 1] - 1.40).abs()), weathered, GOLD)), 60,
           sway=hanging(root, tip, wide=0.02), density=1.5)
    m.part("Loose_Antenna_1", "Main", lambda p: block(p - T(*tip), (0.011, 0.020, 0.011), 0.006), lambda c: shine(c, CYAN), 24, sway=hanging(root, tip, wide=0.02))

    # Skirt armour
    for s in (1, -1):
        armour("Body", TEAM, at(0.125, 0.635, s * 0.075, rz=16), (0.018, 0.090, 0.058), 0.022, (0, 0.10), tris=50, size=0.06)
        armour("Body", WHITE, at(0.0, 0.645, s * 0.215, rx=-s * 16), (0.082, 0.098, 0.022), 0.028, (0.10, 0), tris=60,
               slots=lambda q, s=s: slats(q[:, 0], 0.024) * step(0.05, 0.045, q[:, 0].abs()) * step(0.016, 0.013, (q[:, 1] + 0.045).abs()) * (q[:, 2] * s > 0))
        armour("Body", STEEL, at(-0.125, 0.645, s * 0.075, rz=-16), (0.018, 0.082, 0.062), 0.022, tris=50)

    # Shoulders: slab-sided, stepped, with side thrusters
    for s in (1, -1):
        armour("Body", TEAM, at(0, 1.115, s * 0.325, rx=-s * 8), (0.130, 0.100, 0.108), 0.042, (0.22, 0.12), tris=110, size=0.068,
               stripes=lambda q, s=s: step(0.015, 0.013, (q[:, 1] + 0.062).abs()))
        armour("Body", WHITE, at(0, 1.218, s * 0.310, rx=-s * 8), (0.088, 0.020, 0.074), 0.02, tris=50, lamp=lambda q: step(0.007, 0.005, q[:, 2].abs()) * step(0.05, 0.047, q[:, 0].abs()) * (q[:, 1] > 0.01))
        armour("Body", STEEL, at(0, 1.115, s * 0.442, rx=-s * 8), (0.072, 0.050, 0.022), 0.02, tris=50, size=0.2,
               slots=lambda q: slats(q[:, 0], 0.026) * step(0.055, 0.05, q[:, 0].abs()) * step(0.034, 0.03, q[:, 1].abs()), slot_paint=lambda c: shine(c, CYAN * 0.75))
        armour("Body", WHITE, at(0, 1.000, s * 0.345), (0.095, 0.032, 0.082), 0.024, (-0.3, -0.3), tris=50)

    # Arms
    m.node("ArmR", (0, 1.09, 0.32))
    for node, s, elbow, hand in (("Body", -1, (-0.01, 0.875, -0.375), (0.20, 0.79, -0.365)), ("ArmR", 1, (-0.03, 0.87, 0.385), (0.19, 0.79, 0.405))):
        upper, fore = along((0, 1.08, s * 0.34), elbow), along(elbow, hand)
        suit.frame(node, lambda p, f=upper: block(f(p), (0.045, 0.12, 0.045), 0.02), 50, lambda p: -0.006 * slats(p[:, 1], 0.024))
        suit.joint(node, elbow, 0.052, 0.062)
        armour(node, WHITE, fore, (0.062, 0.105, 0.062), 0.028, (0.10, 0.10), tris=80)
        armour(node, TEAM, lambda p, f=fore, s=s: f(p) - T(0.0, -0.01, s * 0.064), (0.044, 0.088, 0.018), 0.018, tris=50,
               lamp=lambda q: step(0.007, 0.005, q[:, 0].abs()) * step(0.05, 0.046, q[:, 1].abs()))
        suit.frame(node, lambda p, f=fore: block(f(p) + T(0, 0.135, 0), (0.044, 0.040, 0.046), 0.022), 60,
                   lambda p, f=fore: -0.006 * bump((f(p)[:, 2] + 0.046) % 0.023 - 0.0115, 0.003))

    # Shield: long, ridged down the middle
    face = at(0.305, 0.80, -0.425, ry=14, rz=8)

    def outline(q):
        z, y = q[:, 2].abs(), q[:, 1]
        sides = torch.stack([z - 0.150, y - 0.29, (z + 0.8 * (y - 0.29) - 0.075) * 0.78, (z - 0.42 * (y + 0.12) - 0.150) * 0.92, -y - 0.40], 1)
        return sides.amax(1)

    def shield(p):
        q = face(p)
        return smax((q[:, 0] + 0.30 * q[:, 2].abs()).abs() * 0.93 - 0.017, outline(q), 0.004)

    def front(q):
        return step(-0.004, 0.0, q[:, 0] + 0.30 * q[:, 2].abs())
    border = lambda q: step(-0.026, -0.024, outline(q)) * front(q)
    lit = lambda q: step(0.0065, 0.0045, (outline(q) + 0.036).abs()) * front(q) * step(0.03, 0.035, (q[:, 1] - 0.02).abs())
    sheet = lambda q: panels(torch.stack([q[:, 0] * 0 + 1, q[:, 1], q[:, 2].abs()], 1), (0.1, 9, 9), 0.082, 3.3)

    def shield_paint(c):
        q = face(c.p)
        seam, chance, rivet = sheet(q)
        weathered(c, TEAM * (0.80 + 0.26 * chance)[:, None])
        c.albedo = c.albedo * (1 - 0.7 * seam)[:, None]
        over(c, border(q), weathered, TEAM * 0.5)
        bar = step(0.05, 0.046, (q[:, 1] + 0.20 - 0.9 * q[:, 2].abs()).abs()) * step(-0.045, -0.05, outline(q))
        over(c, bar * step(0.2, 0.3, scatter(torch.floor((q[:, 1] + 0.20 - 0.9 * q[:, 2].abs()) / 0.033))) * front(q), weathered, TEAM * 0.42)
        over(c, lit(q), shine, CYAN)
    m.part("Body", "Team", shield, shield_paint, 130,
           lambda p: 0.006 * border(face(p)) - 0.004 * sheet(face(p))[0] * front(face(p)) + 0.002 * sheet(face(p))[2] - 0.003 * lit(face(p)))
    armour("Body", WHITE, lambda p: face(p) - T(0.015, 0.03, 0), (0.028, 0.095, 0.046), 0.03, tris=60, size=0.05,
           lamp=lambda q: step(0.022, 0.019, q[:, 2].abs() + 0.45 * q[:, 1].abs()) * (q[:, 0] > 0.01))

    # Energy sword: a steel spine throwing an edge of light
    hand, up = T(0.215, 0.800, 0.405), T(0.66, 0.73, 0.10) / length(T(0.66, 0.73, 0.10))
    wide = torch.linalg.cross(up, T(0, 0, 1))  # flat faces to the sides, so that it cuts forwards
    wide = wide / length(wide)
    axes = torch.stack([wide, up, torch.linalg.cross(wide, up)], 1)
    blade = lambda p: (p - hand) @ axes

    def energy(p):
        q = blade(p)
        x, y, z = q[:, 0].abs(), q[:, 1], q[:, 2].abs()
        edge = torch.maximum(x - 0.056 + 0.03 * (y - 0.1), x + 0.8 * (y - 0.86) - 0.02)
        return torch.stack([edge, (z * 2.6 + x - 0.056) * 0.36, 0.11 - y, y - 0.92], 1).amax(1)

    def energy_paint(c):
        q = blade(c.p)
        shine(c, CYAN)
        hot = step(0.050, 0.012, q[:, 0].abs())
        c.glow = CYAN * 0.8 + (1 - CYAN * 0.8) * hot[:, None]
    m.part("ArmR", "Main", energy, energy_paint, 60)
    armour("ArmR", STEEL, lambda p: blade(p) - T(0, 0.27, 0), (0.024, 0.20, 0.020), 0.012, (0.03, 0), tris=50, size=0.07,
           lamp=lambda q: step(0.006, 0.004, q[:, 0].abs()) * step(0.4, 0.6, torch.sin(q[:, 1] * 110)))
    armour("ArmR", GOLD, lambda p: blade(p) - T(0, 0.075, 0), (0.095, 0.022, 0.026), 0.018, tris=50, size=0.05)
    for s in (1, -1):
        armour("ArmR", WHITE, lambda p, s=s: turned(blade(p), (s * 0.092, 0.112, 0), rz=-s * 24), (0.014, 0.048, 0.018), 0.012, (0.12, 0), tris=40, size=0.1)
    suit.frame("ArmR", lambda p: block(blade(p) + T(0, 0.03, 0), (0.018, 0.115, 0.018), 0.01), 40, lambda p: -0.004 * slats(blade(p)[:, 1], 0.018))

    # Legs: flared shins, knee wedges, clawed feet
    for name, s in (("LegL", -1), ("LegR", 1)):
        m.node(name, (0, 0.67, s * 0.11))
        x, z = 0.045 * s, s * 0.15
        thigh = along((0, 0.67, s * 0.115), (0.03 + x, 0.40, z))
        suit.frame(name, lambda p, f=thigh: block(f(p), (0.052, 0.15, 0.052), 0.02), 50)
        armour(name, WHITE, lambda p, f=thigh: f(p) - T(0.004, 0.02, 0), (0.072, 0.080, 0.070), 0.028, (-0.12, -0.08), tris=60)
        suit.joint(name, (0.03 + x, 0.40, z), 0.054, 0.072)
        armour(name, GOLD, at(0.100 + x, 0.425, z, rz=8), (0.026, 0.062, 0.048), 0.026, (0, 0.28), tris=50, size=0.05)
        shin = along((0.012 + x, 0.37, z), (-0.020 + x, 0.10, z * 1.03))
        armour(name, TEAM, shin, (0.090, 0.135, 0.084), 0.036, (0.16, 0.14), tris=100, size=0.066,
               stripes=lambda q: step(0.012, 0.010, (q[:, 1] + 0.10).abs()))
        armour(name, WHITE, lambda p, f=shin: f(p) - T(0.084, 0.015, 0), (0.024, 0.112, 0.042), 0.022, (0, 0.10), tris=50, size=0.055,
               lamp=lambda q: step(0.006, 0.004, q[:, 2].abs()) * step(0.045, 0.042, (q[:, 1] - 0.02).abs()) * (q[:, 0] > 0.01))
        armour(name, STEEL, lambda p, f=shin: f(p) + T(0.088, 0.03, 0), (0.026, 0.062, 0.050), 0.02, tris=50, size=0.2,
               slots=lambda q: slats(q[:, 1], 0.025) * step(0.036, 0.032, q[:, 2].abs()) * step(0.048, 0.044, q[:, 1].abs()), slot_paint=lambda c: shine(c, CYAN * 0.75))
        suit.frame(name, lambda p, x=x, z=z: block(turned(p, (-0.015 + x, 0.075, z * 1.03)), (0.055, 0.06, 0.055), 0.02), 40)
        armour(name, WHITE, at(0.075 + x, 0.036, z * 1.05), (0.100, 0.038, 0.074), 0.024, (0.9, 0.35), tris=60, size=0.05)
        armour(name, TEAM, at(0.125 + x, 0.036, z * 1.05, rz=-20), (0.052, 0.030, 0.048), 0.018, tris=40, size=0.05)
        armour(name, STEEL, at(-0.090 + x, 0.032, z * 1.05), (0.048, 0.034, 0.052), 0.02, (0.5, 0.3), tris=40, size=0.05)
