"""Humans are machines: angular battle suits of riveted plates over dark frames, with vents,
thrusters and cyan lights."""
import torch

from .sculpt import (T, along, block, bump, cylinder, ellipsoid, hexa, length, metal, mix, over, panels, sculpture, shine, smax, smin, step, tubes,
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


PLATE, UNDER, GUN, BLUE = (hexa(c) for c in ("bcbfc2", "1d2026", "4c535d", "3aa0ff"))


class Power:
    """Powered armour for people: large rounded plates over a dark ribbed suit, few seams, blue lights."""

    def __init__(self, m):
        self.m = m

    def plate(self, node, place, half, cut=0.03, taper=(0, 0), shear=0.0, colour=PLATE, tris=70, bevel=0.005, inset=None, light=None,
              groove=0.013, density=1.0, carve=None):
        """One slab of armour with a fine groove round each face. inset is a darker sunken area, light a lamp in it.
        Gives its shape back, for inlays."""
        def shape(p):
            d = block(place(p), half, cut, taper, shear, bevel)
            return d if carve is None else smax(d, -carve(p), 0.004)

        def rim(q):
            x = (q[:, 0] - shear * q[:, 1]).abs() + taper[0] * q[:, 1] - half[0]
            top = torch.stack([x, q[:, 1].abs() - half[1], q[:, 2].abs() + taper[1] * q[:, 1] - half[2]], 1).topk(2, 1).values
            return bump(top[:, 0] - top[:, 1] - groove, 0.0016) if groove else torch.zeros(len(q))

        def relief(p):
            q = place(p)
            return -0.0022 * rim(q) - (0.004 * inset(q) if inset else 0) - (0.002 * light(q) if light else 0)

        def paint(c):
            q = place(c.p)
            weathered(c, colour, 0.55)
            c.albedo = c.albedo * (1 - 0.45 * rim(q))[:, None]
            if inset:
                over(c, inset(q), weathered, GUN * 0.75, 0.5)
            if light:
                over(c, light(q), shine, BLUE)
        self.m.part(node, "Main", shape, paint, tris, relief, 90, density)
        return shape

    def inlay(self, node, shape, region, tris=40, thick=0.005):
        """Team colour laid over part of a plate; region is negative where it goes."""
        self.m.part(node, "Team", lambda p: smax(shape(p) - thick, region(p), 0.003), lambda c: weathered(c, TEAM, 0.5), tris, density=0.9)

    def suit(self, node, paths, tris, k=0.03, rib=0.026):
        """The dark flexible suit between the plates."""
        f = tubes(paths, k)
        self.m.part(node, "Main", f, lambda c: (metal(c, UNDER, 0.3, 0.4), setattr(c, "albedo", c.albedo * (1 - 0.22 * slats(c.p[:, 1], rib))[:, None])), tris,
                    lambda p: -0.0015 * slats(p[:, 1], rib))

    def helmet(self, node="Body", y=0.0, size=0.90, visor=BLUE):
        """A faceted steel helmet: swept crown, brow ledge over a lit visor, cut cheeks and a grilled chin."""
        near = lambda p: (p - T(0.006, 1.268 + y, 0)) / size + T(0, 1.300, 0)

        def dome(q):
            crown = smax(ellipsoid(q, (-0.006, 1.405, 0), (0.120, 0.118, 0.096)), block(q - T(-0.006, 1.415, 0), (0.108, 0.100, 0.084), 0.052, (0.10, 0.12), bevel=0.006), 0.006)
            brow = block(turned(q, (0.060, 1.446, 0), rz=-12), (0.058, 0.017, 0.074), 0.024, bevel=0.004)
            cheek = block(turned(q, (0.030, 1.362, 0), rz=0), (0.076, 0.052, 0.078), 0.034, (-0.12, -0.35), bevel=0.004)
            chin = block(turned(q, (0.078, 1.345, 0), rz=12), (0.040, 0.044, 0.040), 0.018, (0, -0.35), bevel=0.004)
            return smin(torch.minimum(torch.minimum(smax(crown, 1.335 - q[:, 1], 0.006), brow), cheek), chin, 0.004)
        slot = lambda q: block(turned(q, (0.108, 1.412, 0)), (0.052, 0.0185, 0.098), 0.010, (0, 0.5), bevel=0.003)
        grill = lambda q: slats(q[:, 1], 0.015) * step(0.030, 0.026, q[:, 2].abs()) * step(0.028, 0.024, (q[:, 1] - 1.346).abs()) * (q[:, 0] > 0.085)

        def painted(c):
            q = near(c.p)
            weathered(c, PLATE, 0.5)
            over(c, step(1.392, 1.388, q[:, 1]) * step(0.046, 0.043, q[:, 2].abs()) * (q[:, 0] > 0.05), weathered, GUN, 0.5)
            over(c, grill(q), metal, UNDER, 0.2, 0.2)
            over(c, step(0.007, 0.003, slot(q)), metal, UNDER, 0.2, 0.2)
        self.m.part(node, "Main", lambda p: smax(dome(near(p)), -slot(near(p)), 0.003) * size, painted, 330, lambda p: -0.003 * grill(near(p)), 140, 1.6)
        self.m.part(node, "Main", lambda p: ellipsoid(near(p), (-0.004, 1.412, 0), (0.096, 0.050, 0.083)) * size,
                    lambda c: (shine(c, visor), over(c, step(1.418, 1.424, near(c.p)[:, 1]) * 0.75, shine, visor * 0.35 + 0.62)), 80, density=1.4)
        ridge = lambda q: torch.maximum(q[:, 2].abs() - 0.030 - 0.10 * (0.05 - q[:, 0]).clamp(min=0), torch.maximum(1.466 - q[:, 1], q[:, 0] - 0.085))
        self.inlay(node, lambda p: dome(near(p)) * size, lambda p: ridge(near(p)) * size, 90)
        for s in (1, -1):
            self.plate(node, lambda p, s=s: turned(near(p), (-0.022, 1.398, s * 0.088), rx=s * 4) * size, (0.036, 0.030, 0.012), 0.014, colour=GUN, tris=44, groove=0.006)

    def torso(self):
        self.suit("Body", [[(-0.01, 0.80, 0, 0.120), (-0.01, 0.92, 0, 0.112), (-0.015, 1.06, 0, 0.130), (-0.02, 1.16, 0, 0.115)],
                           [(-0.02, 1.15, 0.12, 0.095), (-0.02, 1.15, -0.12, 0.095)], [(-0.01, 1.18, 0, 0.075), (0.0, 1.30, 0, 0.062)],
                           [(0.0, 0.80, 0.085, 0.095), (0.0, 0.80, -0.085, 0.095)]], 240)
        for s in (1, -1):
            # Breastplate halves meeting at a dark sternum, trapezius plates, flank plates
            place = at(0.072, 1.108, s * 0.108, ry=-s * 20, rz=-10)
            half = self.plate("Body", place, (0.082, 0.112, 0.112), 0.052, (-0.10, -0.24), tris=130,
                              light=lambda q, s=s: step(0.0, -0.002, (q[:, 1] + 0.028).abs() - 0.015 + 0.4 * (q[:, 2] - s * 0.016).abs()) * (q[:, 0] > 0.04))
            self.inlay("Body", half, at_region(place, (0.06, 0.055, s * 0.004), (0.06, 0.016, 0.052)), 44)
            self.plate("Body", at(-0.020, 1.232, s * 0.108, rx=s * 24), (0.100, 0.026, 0.074), 0.024, tris=56)
            self.plate("Body", at(0.040, 0.965, s * 0.100, ry=-s * 32, rz=6), (0.058, 0.044, 0.050), 0.024, (0, -0.25), tris=60, colour=GUN)
        self.plate("Body", at(0.140, 1.100, 0, rz=-8), (0.022, 0.100, 0.030), 0.014, colour=GUN, tris=50, groove=0.007)
        for y, wide in ((0.975, 0.050), (0.918, 0.046)):
            self.plate("Body", at(0.104, y, 0), (0.024, 0.025, wide), 0.016, colour=GUN, tris=40, groove=0.008)
        # Back plate and a slim power pack
        self.plate("Body", at(-0.120, 1.100, 0, rz=4), (0.055, 0.130, 0.160), 0.045, (0, -0.25), tris=80)
        pack = at(-0.185, 1.110, 0)
        case = self.plate("Body", pack, (0.050, 0.100, 0.088), 0.030, colour=GUN, tris=60,
                          light=lambda q: step(0.006, 0.004, (q[:, 2].abs() - 0.056).abs()) * step(0.060, 0.055, q[:, 1].abs()) * (q[:, 0] < -0.02))
        self.inlay("Body", case, at_region(pack, (-0.02, 0.06, 0), (0.06, 0.06, 0.034)), 44)
        # Belt, buckle, pouches, and plates over the hips
        belt = lambda p: smax(length(p[:, [0, 2]] / T(0.134, 0.172)) - 1, ((p[:, 1] - 0.850).abs() - 0.027) * 8, 0.06) * 0.12
        self.m.part("Body", "Main", belt, lambda c: weathered(c, UNDER * 1.7, 0.5), 80)
        self.plate("Body", at(0.132, 0.850, 0), (0.018, 0.032, 0.040), 0.014, colour=PLATE * 0.8, tris=40, groove=0.008)
        self.plate("Body", at(0.088, 0.765, 0, rz=10), (0.034, 0.062, 0.048), 0.026, (0, -0.35), colour=GUN, tris=50)
        for s in (1, -1):
            self.plate("Body", at(0.092, 0.834, s * 0.128, ry=-s * 45), (0.024, 0.036, 0.030), 0.012, colour=UNDER * 1.9, tris=36, groove=0.007)
            self.plate("Body", at(-0.030, 0.800, s * 0.180, rx=-s * 10), (0.076, 0.072, 0.024), 0.028, tris=56, colour=GUN)

    def shoulder(self, node, s):
        """A big angular pad with a panel in the team's colour, over a dark upper-arm plate."""
        place = at(-0.005, 1.180, s * 0.300, rx=-s * 16)
        pad = self.plate(node, place, (0.124, 0.090, 0.104), 0.062, (0.26, 0.16), tris=150, bevel=0.024, groove=0.018)
        self.inlay(node, pad, lambda p: torch.stack([place(p)[:, 0].abs() - 0.070, (place(p)[:, 1] - 0.035).abs() - 0.066, -s * place(p)[:, 2] - 0.030], 1).amax(1), 90)
        self.plate(node, at(-0.005, 1.070, s * 0.330, rx=-s * 6), (0.086, 0.046, 0.062), 0.032, (-0.15, -0.1), tris=60, colour=GUN)

    def arm(self, node, s, elbow, hand):
        shoulder = (-0.01, 1.15, s * 0.300)
        self.suit(node, [[(*shoulder, 0.075), (*elbow, 0.058), (*hand, 0.040)]], 120, 0.02, 0.022)
        upper, fore = along(shoulder, elbow), along(elbow, hand)
        self.plate(node, lambda p: upper(p) + T(0, 0.045, 0), (0.070, 0.052, 0.066), 0.032, tris=64, colour=PLATE)
        self.plate(node, lambda p: fore(p) - T(-0.004, 0.0, s * 0.006), (0.072, 0.098, 0.070), 0.036, (0.20, 0.20), tris=90)
        self.plate(node, lambda p: fore(p) - T(-0.004, -0.012, s * 0.070), (0.032, 0.070, 0.014), 0.014, tris=44, colour=GUN, groove=0.007)
        self.plate(node, lambda p: fore(p) - T(-0.044, 0.112, 0), (0.036, 0.042, 0.046), 0.022, tris=50, colour=GUN, groove=0.008)
        # A gloved fist: knuckle plate and four fingers
        grip = [[(-0.022, -0.012, 0, 0.034), (0.0, -0.036, 0, 0.032)]] + [[(0.026, -0.022, z, 0.0145), (0.034, -0.052, z, 0.0135), (0.006, -0.064, z, 0.013)] for z in (-0.030, -0.010, 0.010, 0.030)]
        fist, ends = tubes(grip, 0.006), T(*hand)
        frame = lambda p: fore(p) + T(0, length(T(*elbow) - ends).item() / 2, 0)
        self.m.part(node, "Main", lambda p: fist(frame(p)), lambda c: metal(c, UNDER * 1.35, 0.35, 0.5), 150, density=1.2)
        self.plate(node, lambda p: frame(p) - T(-0.040, -0.026, 0), (0.014, 0.030, 0.038), 0.014, tris=36, colour=GUN, groove=0)

    def leg(self, name, s, knee, foot, pivot=(0, 0.80)):
        hip = (0.0, 0.79, s * 0.105)
        ankle = (foot[0], 0.095, foot[1])
        self.m.node(name, (pivot[0], pivot[1], s * 0.105))
        self.suit(name, [[(*hip, 0.098), (*knee, 0.072), (*ankle, 0.058)]], 130, 0.03, 0.024)
        thigh, shin = along(hip, knee), along(knee, ankle)
        self.plate(name, lambda p: thigh(p) - T(0.018, -0.008, s * 0.016), (0.090, 0.150, 0.088), 0.046, (-0.14, -0.14), tris=110)
        self.plate(name, lambda p: thigh(p) - T(0.010, 0.010, s * 0.100), (0.048, 0.080, 0.016), 0.020, tris=44, colour=GUN, groove=0.008)
        self.plate(name, at(knee[0] + 0.058, knee[1] + 0.004, knee[2], rz=6), (0.050, 0.080, 0.070), 0.040, (0, 0.10), tris=80,
                   inset=lambda q: step(0.028, 0.025, q[:, 2].abs()) * step(0.034, 0.031, (q[:, 1] - 0.004).abs()) * (q[:, 0] > 0.01))
        self.plate(name, lambda p: shin(p) - T(0.004, -0.014, 0), (0.078, 0.162, 0.074), 0.040, (0.05, 0.03), tris=120)
        self.plate(name, lambda p: shin(p) - T(0.074, 0.015, 0), (0.022, 0.092, 0.036), 0.016, (0.05, 0.05), tris=50, colour=GUN, groove=0.008)
        x, z = ankle[0], ankle[2]
        sole = lambda p: smax(block(turned(p, (x + 0.040, 0.052, z)), (0.140, 0.056, 0.080), 0.036, (0.55, 0.20), bevel=0.006), -p[:, 1], 0.004)
        self.m.part(name, "Main", sole, lambda c: (weathered(c, GUN, 0.7), over(c, step(0.024, 0.020, c.p[:, 1]), weathered, UNDER * 1.4, 0.6), over(c, step(x + 0.100, x + 0.103, c.p[:, 0]) * step(0.020, 0.024, c.p[:, 1]), weathered, PLATE * 0.72, 0.8)), 100)

    def blade(self, node, hand, up, long, wide=0.034):
        """A long tapering blade of blue light from a slim hilt, its flat faces to the sides."""
        hand, up = T(*hand), T(*up) / length(T(*up))
        side = torch.linalg.cross(up, T(0, 0, 1))
        side = side / length(side)
        axes = torch.stack([side, up, torch.linalg.cross(side, up)], 1)
        f = lambda p: (p - hand) @ axes

        def light(p):
            q = f(p)
            x, y, z = q[:, 0].abs(), q[:, 1], q[:, 2].abs()
            half = wide * (1 - ((y - 0.10) / (long - 0.10)).clamp(0, 1) ** 1.6) + 0.0015
            return torch.stack([x - half, (z * 2.4 + x - half) * 0.38, 0.085 - y, y - long], 1).amax(1) * 0.9

        def glow(c):
            q = f(c.p)
            shine(c, BLUE)
            half = wide * (1 - ((q[:, 1] - 0.10) / (long - 0.10)).clamp(0, 1) ** 1.6)
            hot = torch.maximum(step(0.30, 0.10, q[:, 0].abs() / half.clamp(min=0.002)), bump(q[:, 0].abs() / half.clamp(min=0.002) - 0.62, 0.07) * 0.8)
            c.glow = mix(BLUE.expand(len(c.p), 3) * 0.85, hexa("e4f5ff").expand(len(c.p), 3), hot)
        self.m.part(node, "Main", light, glow, 80, grid=130)
        self.suit(node, [[tuple((hand - up * 0.105).tolist()) + (0.0145,), tuple((hand + up * 0.060).tolist()) + (0.0145,)]], 40, rib=0.014)
        self.plate(node, lambda p: f(p) - T(0, 0.072, 0), (0.058, 0.016, 0.020), 0.012, tris=50, colour=GUN, groove=0)
        for s in (1, -1):
            self.plate(node, lambda p, s=s: turned(f(p), (s * 0.044, 0.100, 0), rz=-s * 14), (0.010, 0.034, 0.013), 0.008, (0.10, 0), tris=30, colour=PLATE, groove=0)
        self.plate(node, lambda p: f(p) + T(0, 0.112, 0), (0.019, 0.013, 0.019), 0.010, tris=26, colour=GUN, groove=0)


def at_region(place, centre, half):
    """Negative inside a box in the frame of a plate."""
    return lambda p: ((place(p) - T(*centre)).abs() - T(*half)).amax(1)


@sculpture
def human_vanguard(m):
    """The line soldier: grey-white power armour, a blue visor and a long blade of blue light."""
    m.scale = 0.96, 1.05, 0.88  # tall and lean
    k = Power(m)
    k.torso()
    k.helmet()
    m.node("ArmL", (0, 1.15, -0.30))
    m.node("ArmR", (0, 1.15, 0.30))
    for node, s, elbow, hand in (("ArmL", -1, (-0.050, 0.910, -0.390), (0.060, 0.715, -0.385)), ("ArmR", 1, (-0.045, 0.910, 0.395), (0.170, 0.780, 0.400))):
        k.shoulder("Body", s)
        k.arm(node, s, elbow, hand)
    k.blade("ArmR", (0.212, 0.756, 0.400), (0.62, -0.66, 0.30), 1.00, 0.042)
    k.leg("LegL", -1, (0.075, 0.450, -0.155), (0.030, -0.185))
    k.leg("LegR", 1, (0.020, 0.450, 0.160), (-0.065, 0.195))
