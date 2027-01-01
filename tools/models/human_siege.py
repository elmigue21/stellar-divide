"""The humans' siege vehicles and the garage that builds them: rotary guns against troops, a howitzer against buildings,
missiles against aircraft. The vehicles are laid out at half their size; m.scale makes them full size."""
from math import cos, pi, sin

import numpy as np
import torch

from .dwarf_works import belt, treads
from .human_strongholds import GREY, STEEL, YELLOW, ICE, Works, wires
from .human_vanguard import GUN, PLATE, TEAM, UNDER, at, slats
from .human_warband import AMBER, BLACK, BRASS, Trooper
from .sculpt import (Placed, T, along, bump, cylinder, hanging, hexa, length, metal, over, sculpture, shine, smax, spline, step, tubes, weathered)

SAND, WHITE, NAVY = hexa("a08f60"), hexa("d9dbdc"), hexa("2f3b52")
GLASS, LAMP, AZURE, RED, ORANGE = (hexa(c) for c in ("1f78d8", "5cc0ff", "2f6fc4", "ff4a1e", "e2701c"))
SIZE = 2.0


def ahead(x, y, z):
    """The frame of a gun barrel: y runs forwards from that place, x is up."""
    return along((x + 1, y, z), (x - 1, y, z), (0, 1, 0))


class Motor(Trooper):
    """Parts that the vehicles share."""

    def prism(self, node, outline, half, place=None, tumble=0.0, base=0.4, chamfer=0.03, colour=None, tris=120, seams=(), low=None, glass=None,
              slots=None, density=1.0):
        """Armour with a convex side view: outline is its (x, y) corners, anticlockwise. Its sides lean in by tumble for each
        unit above base. seams are x positions of joints between plates, low the height the dark underside starts at."""
        place = place or (lambda p: p)
        steel = self.steel if colour is None else colour
        edges = []
        for (x0, y0), (x1, y1) in zip(outline, outline[1:] + outline[:1]):
            long = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5
            edges.append(((y1 - y0) / long, -(x1 - x0) / long, x0, y0))
        lean = (1 + tumble * tumble) ** 0.5

        def sides(q):
            d = None
            for nx, ny, x0, y0 in edges:
                e = (q[:, 0] - x0) * nx + (q[:, 1] - y0) * ny
                d = e if d is None else smax(d, e, 0.005)
            return d, (q[:, 2].abs() + tumble * (q[:, 1] - base) - half) / lean

        def shape(p):
            d, side = sides(place(p))
            return smax(smax(d, side, 0.005), (d + side + chamfer) * 0.7071, 0.005)

        def lines(q):
            d, side = sides(q)
            out = bump(torch.minimum((d + 0.016).abs() + (side.abs() > 0.012) * 1.0, (side + 0.016).abs() + (d.abs() > 0.012) * 1.0), 0.0022)
            for x in seams:
                out = torch.maximum(out, bump(q[:, 0] - x, 0.0026))
            return out

        def paint(c):
            q = place(c.p)
            weathered(c, steel, 0.55)
            c.albedo = c.albedo * (1 - 0.5 * lines(q))[:, None]
            if low is not None:
                over(c, step(low, low - 0.005, q[:, 1]), weathered, UNDER * 1.6, 0.6)
            if slots:
                over(c, slots(q), weathered, GUN * 0.6, 0.5)
            if glass:
                over(c, glass(q), shine, GLASS, 0.85)
                c.glow = c.glow + (glass(q) * bump((q[:, 0] + 0.7 * q[:, 2]) % 0.15 - 0.07, 0.016) * 0.28)[:, None]
        self.m.part(node, "Main", shape, paint, tris, lambda p: -0.003 * lines(place(p)) - (0.005 * glass(place(p)) if glass else 0) - (0.005 * slots(place(p)) if slots else 0), 120, density)
        return shape

    def wheel(self, name, x, z, r, half, rim=AZURE, tris=(170, 90), spokes=6):
        """A fat tyre with chunky tread on a dark hub with coloured spokes."""
        s = 1 if z > 0 else -1
        self.m.node(name, (x, r, z))
        out = lambda p: length(p[:, :2] - T(x, r))
        turn = lambda p: torch.atan2(p[:, 1] - r, p[:, 0] - x)
        wide = lambda p: (p[:, 2] - z) * s
        lugs = lambda p: step(-0.25, 0.25, torch.sin(turn(p) * 16 + 3.1416 * (wide(p) > 0))) * step(0.74 * r, 0.79 * r, out(p))
        self.m.part(name, "Main", lambda p: smax(smax(out(p) - r, wide(p).abs() - half, 0.024), (0.56 * r - out(p)).minimum(wide(p) + half), 0.006),
                    lambda c: (metal(c, UNDER * 1.15, 0.05, 0.4), setattr(c, "albedo", c.albedo * (0.60 + 0.55 * lugs(c.p))[:, None])), tris[0], lambda p: 0.011 * (lugs(p) - 1), 110)
        arms = lambda p: step(0.45, 0.65, torch.cos(turn(p) * spokes)) * step(0.46 * r, 0.44 * r, out(p))

        def hub(c):
            weathered(c, UNDER * 1.5, 0.5)
            over(c, step(0.46 * r, 0.48 * r, out(c.p)), weathered, self.steel, 0.6)
            over(c, arms(c.p), weathered, rim, 0.5)
            over(c, step(0.18 * r, 0.16 * r, out(c.p)), weathered, self.steel, 0.5)
        self.m.part(name, "Main", lambda p: cylinder(p, (x, r, z + s * half * 0.16), (0, 0, 1), 0.58 * r, half * 0.64, 0.010), hub, tris[1],
                    lambda p: 0.007 * arms(p) + 0.008 * step(0.46 * r, 0.48 * r, out(p)))

    def lamps(self, x, y, z, colour=LAMP, half=(0.008, 0.016, 0.032)):
        """A pair of lights, one on each side."""
        for s in (1, -1):
            self.m.part("Body", "Main", lambda p, s=s: cylinder(p * T(1, 2.0, 1), (x, y * 2.0, s * z), (1, 0, 0), half[2], half[0], 0.003), lambda c: shine(c, colour), 30)

    def ring(self, x, y, r, high=0.018):
        """The ring that a turret turns on."""
        out = lambda p: length(p[:, [0, 2]] - T(x, 0))
        bolts = lambda p: step(0.5, 0.7, torch.cos(torch.atan2(p[:, 2], p[:, 0] - x) * 16)) * bump(out(p) - r * 0.90, 0.010)
        self.m.part("Turret", "Main", lambda p: cylinder(p, (x, y, 0), (0, 1, 0), r, high, 0.006), lambda c: (weathered(c, GUN, 0.6), over(c, bolts(c.p), weathered, STEEL, 0.5)), 90, lambda p: 0.003 * bolts(p))

    def whip(self, root, tip, node="Body"):
        """A thin aerial that sways."""
        line = [tuple(a + (b - a) * t for a, b in zip(root, tip)) + (0.0080 - 0.0040 * t,) for t in (0, 1 / 6, 2 / 6, 3 / 6, 4 / 6, 5 / 6, 1)]
        self.m.hang("Loose_Antenna_1", root, node)
        self.m.part("Loose_Antenna_1", "Main", tubes([line], 0.001), lambda c: weathered(c, UNDER * 1.6, 0.5), 0, sway=hanging(root, tip, wide=0.02), sheet=wires([line], 6), density=1.4)
        self.slab(node, at(*root), (0.020, 0.022, 0.020), 0.008, colour=GUN, tris=30, groove=0)


# --- against troops ---------------------------------------------------------------------------

def chassis(k, bare=False):
    """The Hailstorm without its turret. A bare one is still being built: a wheel is off and nothing is stowed on it."""
    m, r, track = k.m, 0.190, 0.395
    for name, x, s in (("Wheel_FL", 0.465, -1), ("Wheel_FR", 0.465, 1), ("Wheel_BL1", 0.0, -1), ("Wheel_BR1", 0.0, 1), ("Wheel_BL2", -0.465, -1), ("Wheel_BR2", -0.465, 1)):
        if not (bare and name == "Wheel_FR"):
            k.wheel(name, x, s * track, r, 0.080)
        m.part("Body", "Main", lambda p, x=x, s=s: cylinder(p, (x, r, s * 0.295), (0, 0, 1), 0.042, 0.055, 0.006), lambda c: metal(c, UNDER * 1.8, 0.4, 0.6), 30)
    k.prism("Body", [(-0.62, 0.17), (0.54, 0.17), (0.72, 0.31), (0.68, 0.43), (-0.68, 0.43), (-0.70, 0.27)], 0.290, colour=UNDER * 1.7, tris=70)
    window = lambda q: step(0.004, 0.0, torch.maximum((q[:, 0] - 0.475).abs() - 0.060, (q[:, 2].abs() - 0.105).abs() - 0.078)) * (q[:, 1] > 0.45)
    hatch = lambda q: step(0.004, 0.0, torch.maximum(((q[:, 0] + 0.050).abs() - 0.190).abs() - 0.130, (q[:, 1] - 0.490).abs() - 0.032)) * (q[:, 2].abs() > 0.37) * (0.35 + 0.65 * slats(q[:, 0], 0.040))
    hull = k.prism("Body", [(-0.71, 0.405), (0.75, 0.405), (0.775, 0.430), (0.340, 0.590), (-0.600, 0.600), (-0.725, 0.530)], 0.440, tumble=0.55, base=0.42, chamfer=0.022, tris=190,
                   seams=(-0.40, 0.33), glass=window, slots=hatch, density=1.2)
    for s in (1, -1):
        k.inlay("Body", hull, lambda p, s=s: torch.stack([(p[:, 0] - 0.255).abs() - 0.075, (p[:, 1] - 0.488).abs() - 0.040, 0.36 - p[:, 2] * s], 1).amax(1), 30)
        k.inlay("Body", hull, lambda p, s=s: torch.stack([(p[:, 0] + 0.490).abs() - 0.140, (p[:, 1] - 0.488).abs() - 0.040, 0.36 - p[:, 2] * s], 1).amax(1), 30)
        k.inlay("Body", hull, lambda p, s=s: torch.stack([(p[:, 0] + 0.085).abs() - 0.385, (p[:, 2] * s - 0.264).abs() - 0.068, 0.54 - p[:, 1]], 1).amax(1), 44)
        k.inlay("Body", hull, lambda p, s=s: torch.stack([(p[:, 0] - 0.635).abs() - 0.066, (p[:, 2] * s - 0.19).abs() - 0.16, 0.43 - p[:, 1]], 1).amax(1), 36)
        k.slab("Body", at(-0.535, 0.598, s * 0.110), (0.085, 0.016, 0.080), 0.010, colour=GUN, tris=40, groove=0, inset=lambda q: slats(q[:, 0], 0.030) * step(0.070, 0.066, q[:, 2].abs()))
    k.slab("Body", at(0.735, 0.345, 0), (0.030, 0.045, 0.230), 0.018, colour=GUN, tris=50)
    k.lamps(0.766, 0.352, 0.170)


@sculpture
def human_hailstorm(m):
    """A six-wheeled armoured car, all nose and tyres, with two rotary guns side by side."""
    m.scale = (SIZE,) * 3
    m.thrift = 1.25
    m.reach = 1.1
    k = Motor(m)
    k.steel = SAND
    m.nodes["Body"] = (0, 0.30, 0)
    chassis(k)
    for s in (1, -1):  # exhausts and stowed cans at the back
        k.pipe("Body", along((-0.80, 0.50, s * 0.250), (-0.60, 0.47, s * 0.250), (0, 1, 0)), 0, 0, -0.10, 0.10, 0.030, 0.65, UNDER * 1.8, 50)
        k.slab("Body", at(-0.738, 0.440, s * 0.085), (0.032, 0.062, 0.058), 0.012, colour=hexa("5d6238"), tris=44)
    k.lamps(-0.728, 0.445, 0.330, RED, (0.008, 0.012, 0.024))
    k.whip((-0.645, 0.590, -0.230), (-0.735, 1.050, -0.245))
    # Turret: a narrow housing between the guns, a wide one behind them
    x, y = -0.100, 0.755
    m.node("Turret", (x, 0.600, 0))
    k.ring(x, 0.612, 0.215)
    k.prism("Turret", [(-0.285, 0.625), (0.070, 0.625), (0.085, 0.690), (-0.010, 0.850), (-0.240, 0.855), (-0.300, 0.780)], 0.066, tumble=0.0, chamfer=0.016, tris=80)
    k.slab("Turret", at(-0.120, 0.860, 0), (0.090, 0.010, 0.046), 0.010, tris=40, team=True)
    k.slab("Turret", at(-0.215, 0.655, 0), (0.095, 0.030, 0.225), 0.018, colour=GUN, tris=50)
    for s in (1, -1):
        # The drum: a pale lid with ribs, held by a strap
        drum = (-0.265, 0.780, s * 0.168)
        out = lambda p, d=drum: length(p[:, :2] - T(d[0], d[1]))
        rays = lambda p, d=drum, out=out: step(0.5, 0.7, torch.cos(torch.atan2(p[:, 1] - d[1], p[:, 0] - d[0]) * 8)) * step(0.094, 0.090, out(p)) * step(0.040, 0.044, out(p)) * ((p[:, 2] - d[2]).abs() > 0.085)
        m.part("Turret", "Main", lambda p, d=drum: cylinder(p, d, (0, 0, 1), 0.128, 0.092, 0.014),
               lambda c, d=drum, rays=rays, out=out: (weathered(c, hexa("6c6a4a"), 0.6), over(c, rays(c.p), weathered, UNDER * 1.6, 0.5), over(c, step(0.034, 0.030, out(c.p)), weathered, BRASS, 0.5),
                                                      over(c, step(0.030, 0.026, ((c.p[:, 2] - d[2]).abs() - 0.048).abs() + 0.012) * (out(c.p) > 0.115), weathered, UNDER * 1.8, 0.5)), 130, lambda p, rays=rays: -0.005 * rays(p))
        feed = spline([(-0.290, 0.905, s * 0.168, 0.034), (-0.190, 0.930, s * 0.168, 0.034), (-0.085, 0.890, s * 0.168, 0.034), (-0.030, 0.810, s * 0.168, 0.034)], 3)
        chain = tubes([feed], 0.01)
        flat = lambda p, s=s, g=chain: smax(g(p), (p[:, 2] - s * 0.168).abs() - 0.030, 0.006)
        m.part("Turret", "Main", flat, lambda c: (metal(c, BRASS * 1.1, 0.9, 0.4), setattr(c, "albedo", c.albedo * (1 - 0.65 * slats(c.p[:, 0], 0.026))[:, None])), 80, lambda p: -0.006 * slats(p[:, 0], 0.026))
    # The guns, tilting together
    trunnion = (-0.040, y, 0)
    m.node("Barrel", trunnion, "Turret")
    m.part("Barrel", "Main", lambda p: cylinder(p, trunnion, (0, 0, 1), 0.036, 0.262, 0.006), lambda c: weathered(c, GUN, 0.6), 44)
    for n, s in ((1, -1), (2, 1)):
        z = s * 0.168
        f = ahead(0, y, z)
        k.pipe("Barrel", f, 0, 0, -0.105, 0.165, 0.084, 0, GUN, 90, rings=(0.02, 0.145), trim=SAND)
        k.slab("Barrel", at(0.040, y + 0.083, z), (0.082, 0.013, 0.056), 0.012, tris=40, team=True)
        rods = [[(0.150, y + 0.055 * sin(a), z + 0.055 * cos(a), 0.0245), (0.700, y + 0.055 * sin(a), z + 0.055 * cos(a), 0.0225)] for a in (pi / 3 * j + 0.3 for j in range(6))]
        bore = lambda p, z=z: torch.stack([length(p[:, 1:] - T(r[0][1], r[0][2])) for r in rods], 1).amin(1)
        bores = [(r[0][1], r[0][2]) for r in rods]
        m.part("Barrel", "Main", tubes(rods, 0.001), lambda c, bores=bores: (weathered(c, hexa("5c626b"), 0.5), over(c, step(0.56, 0.68, c.p[:, 0]) * 0.6, weathered, hexa("4a3b36"), 0.3),
               over(c, (c.p[:, 0] > 0.698) * step(0.016, 0.013, torch.stack([length(c.p[:, 1:] - T(*b)) for b in bores], 1).amin(1)), metal, UNDER * 0.3, 0, 0)), 0, sheet=wires(rods, 8))
        for x0, x1, r in ((0.330, 0.366, 0.086), (0.615, 0.665, 0.090)):
            k.pipe("Barrel", f, 0, 0, x0, x1, r, 0, UNDER * 2.0 if x0 < 0.5 else SAND, 64)
        m.part("Barrel", "Main", tubes([[(0.15, y, z, 0.020), (0.69, y, z, 0.020)]]), lambda c: metal(c, UNDER, 0.3, 0.3), 24)
        m.node(f"Muzzle_{n}", (0.710, y, z), "Barrel")


# --- against buildings ------------------------------------------------------------------------

@sculpture
def human_howitzer(m):
    """A low tracked carriage that is mostly gun."""
    m.scale = (SIZE,) * 3
    m.thrift = 1.4
    m.reach = 1.1
    m.bounds = (-0.95, -0.15, -0.9), (1.45, 1.3, 0.9)
    k = Motor(m)
    k.steel = WHITE
    m.nodes["Body"] = (0, 0.28, 0)
    front, rear, r, z = 0.500, -0.480, 0.165, 0.355
    treads(m)
    for name, s in (("TrackL", -1), ("TrackR", 1)):
        belt(m, name, s * z, 0.098, front, rear, r)
    # The belt's picture is one a metre of the finished model
    m.cards = [(node, mat, v, n, uv * T(1, SIZE).numpy(), f) for node, mat, v, n, uv, f in m.cards]
    for side, s in (("L", -1), ("R", 1)):
        for n, x in enumerate((front, (front + rear) / 2, rear), 1):
            name, rad = f"Wheel_B{side}{n}", r - 0.031
            m.node(name, (x, r, s * z))
            out = lambda p, x=x: length(p[:, :2] - T(x, r))
            holes = lambda p, x=x, out=out: step(0.35, 0.6, torch.cos(torch.atan2(p[:, 1] - r, p[:, 0] - x) * 6)) * step(0.100, 0.096, out(p)) * step(0.056, 0.060, out(p))
            m.part(name, "Main", lambda p, x=x, s=s: cylinder(p, (x, r, s * z), (0, 0, 1), rad, 0.088, 0.012),
                   lambda c, out=out, holes=holes: (weathered(c, WHITE * 0.85, 0.7), over(c, step(0.108, 0.112, out(c.p)), weathered, UNDER * 1.4, 0.5), over(c, holes(c.p), weathered, UNDER * 1.2, 0.4),
                                                    over(c, step(0.040, 0.037, out(c.p)), weathered, AZURE, 0.5)), 84, lambda p, holes=holes: -0.009 * holes(p))
    k.prism("Body", [(-0.60, 0.12), (0.46, 0.12), (0.68, 0.28), (0.64, 0.42), (-0.62, 0.42), (-0.64, 0.22)], 0.250, low=0.24, tris=80)
    deck = k.prism("Body", [(-0.665, 0.350), (0.660, 0.350), (0.690, 0.368), (0.610, 0.425), (-0.620, 0.440), (-0.680, 0.400)], 0.465, tumble=0.35, base=0.36, chamfer=0.018, tris=130, seams=(-0.36, 0.12))
    for s in (1, -1):
        k.inlay("Body", deck, lambda p, s=s: torch.stack([(p[:, 0] - 0.150).abs() - 0.390, (p[:, 2] * s - 0.350).abs() - 0.072, 0.40 - p[:, 1]], 1).amax(1), 50)
    slit = lambda q: step(0.004, 0.0, torch.maximum((q[:, 1] - 0.488).abs() - 0.016, (q[:, 2].abs() - 0.070).abs() - 0.056)) * (q[:, 0] > 0.3)
    k.prism("Body", [(0.140, 0.42), (0.640, 0.40), (0.650, 0.425), (0.400, 0.545), (0.160, 0.550)], 0.200, tumble=0.3, base=0.42, tris=90, glass=slit)
    k.lamps(0.664, 0.330, 0.180)
    k.lamps(-0.682, 0.385, 0.400, RED, (0.008, 0.012, 0.026))
    # Shells standing on the rear deck
    shells = [[(-0.580, 0.420, v, 0.034), (-0.580, 0.530, v, 0.034), (-0.580, 0.570, v, 0.026), (-0.580, 0.606, v, 0.005)] for v in (-0.315, -0.235, 0.235, 0.315)]
    m.part("Body", "Main", tubes(shells, 0.001), lambda c: (metal(c, BRASS * 1.1, 0.9, 0.4), over(c, step(0.528, 0.531, c.p[:, 1]), weathered, ORANGE, 0.4), over(c, step(0.006, 0.004, (c.p[:, 1] - 0.522).abs()), weathered, UNDER * 1.5)), 0, sheet=wires(shells, 9))
    for s in (1, -1):
        k.slab("Body", at(-0.580, 0.452, s * 0.275), (0.044, 0.012, 0.090), 0.008, colour=GUN, tris=30, groove=0)
    # Recoil spades, swung up off the ground for driving
    for s in (1, -1):
        arms = [[(-0.590, 0.330, s * 0.190 + d, 0.030), (-0.745, 0.215, s * 0.190 + d, 0.026)] for d in (-0.070, 0.070)]
        m.part("Body", "Main", tubes(arms, 0.002), lambda c: weathered(c, GUN, 0.6), 0, sheet=wires(arms, 8))
        m.part("Body", "Main", tubes([[(-0.620, 0.400, s * 0.190, 0.024), (-0.690, 0.335, s * 0.190, 0.024)], [(-0.690, 0.335, s * 0.190, 0.014), (-0.765, 0.265, s * 0.190, 0.014)]], 0.002), lambda c: metal(c, STEEL * 1.3, 0.9, 0.4), 50)
        blade = at(-0.772, 0.190, s * 0.190, rz=-24)
        teeth = lambda p, f=blade: f(p)[:, 1] + 0.118 - 0.032 * torch.sin(f(p)[:, 2] * 45).abs()
        k.slab("Body", blade, (0.018, 0.130, 0.140), 0.016, colour=STEEL, tris=90, carve=teeth)
        part = m.parts[-1]
        plain = part.paint
        part.paint = lambda c, plain=plain, f=blade: (plain(c), over(c, step(0.060, 0.063, f(c.p)[:, 1]), weathered, YELLOW, 0.7),
                                                      over(c, step(0.060, 0.063, f(c.p)[:, 1]) * step(-0.1, 0.1, torch.sin((f(c.p)[:, 2] + f(c.p)[:, 1]) * 90)), weathered, BLACK, 0.5))
    # The mount: a ring, two cheeks and a shield in two halves
    x, y = -0.170, 0.735
    m.node("Turret", (x, 0.445, 0))
    k.ring(x, 0.455, 0.235)
    k.slab("Turret", at(x, 0.490, 0), (0.200, 0.026, 0.175), 0.030, colour=GUN, tris=60)
    for s in (1, -1):
        cheek = at(0, 0, s * 0.152)
        k.prism("Turret", [(-0.380, 0.480), (0.060, 0.480), (0.060, 0.560), (-0.060, 0.830), (-0.200, 0.840), (-0.370, 0.620)], 0.032, place=cheek, chamfer=0.012, tris=70)
        m.part("Turret", "Main", lambda p, s=s: cylinder(p, (-0.120, y, s * 0.188), (0, 0, 1), 0.060, 0.016, 0.006), lambda c: (weathered(c, GUN, 0.6), over(c, step(0.034, 0.030, length(c.p[:, :2] - T(-0.120, y))), weathered, YELLOW, 0.5)), 50)
        shield = at(0.045, 0.690, s * 0.262, ry=s * 24, rz=22)
        k.slab("Turret", shield, (0.020, 0.185, 0.120), 0.024, tris=60)
        k.slab("Turret", lambda p, f=shield: f(p) - T(0.019, 0, 0), (0.008, 0.155, 0.092), 0.016, tris=44, team=True)
        k.slab("Turret", lambda p, f=shield: f(p) + T(0.019, 0, 0), (0.008, 0.155, 0.092), 0.016, tris=44, team=True)
    # The gun itself
    m.node("Barrel", (-0.120, y, 0), "Turret")
    f = ahead(0, y, 0)
    m.part("Barrel", "Main", lambda p: cylinder(p, (-0.120, y, 0), (0, 0, 1), 0.050, 0.175, 0.006), lambda c: weathered(c, GUN, 0.6), 40)
    k.slab("Barrel", at(-0.390, y, 0), (0.120, 0.110, 0.105), 0.034, colour=GUN, tris=90, inset=lambda q: step(0.05, 0.046, (q[:, 0] + 0.01).abs()) * step(0.055, 0.051, q[:, 1].abs()) * (q[:, 2].abs() > 0.09))
    k.slab("Barrel", at(-0.390, y + 0.110, 0), (0.080, 0.008, 0.060), 0.010, tris=36, team=True)
    k.pipe("Barrel", ahead(-0.53, y, 0), 0, 0, -0.03, 0.03, 0.062, 0, STEEL, 44)
    k.slab("Barrel", at(0.030, y - 0.082, 0), (0.270, 0.036, 0.062), 0.016, colour=GUN, tris=50)
    k.pipe("Barrel", f, 0, 0, -0.300, 0.330, 0.104, 0, WHITE, 120, rings=(-0.10, 0.31), trim=GUN)
    k.pipe("Barrel", f, 0, 0, 0.320, 0.760, 0.084, 0, WHITE * 0.97, 100, rings=(0.345, 0.740), trim=YELLOW)
    k.pipe("Barrel", f, 0, 0, 0.750, 1.160, 0.068, 0, WHITE, 90, rings=(0.98,), trim=GUN)
    for s in (1, -1):
        rams = [[(-0.270, y + 0.108, s * 0.052, 0.032), (0.160, y + 0.108, s * 0.052, 0.032)], [(0.160, y + 0.108, s * 0.052, 0.018), (0.390, y + 0.100, s * 0.052, 0.018)]]
        m.part("Barrel", "Main", tubes(rams, 0.002), lambda c: (metal(c, STEEL * 1.4, 0.9, 0.3), over(c, step(0.162, 0.158, c.p[:, 0]), weathered, GUN, 0.5)), 70)
    k.slab("Barrel", at(1.215, y, 0), (0.105, 0.088, 0.132), 0.034, colour=GUN * 0.9, tris=110, inset=lambda q: slats(q[:, 0] + 0.012, 0.062) * step(0.085, 0.081, q[:, 0].abs()) * (q[:, 1].abs() < 0.055) + slats(q[:, 0] + 0.012, 0.062) * step(0.085, 0.081, q[:, 0].abs()) * (q[:, 2].abs() < 0.085) * (q[:, 1].abs() > 0.08))
    k.pipe("Barrel", f, 0, 0, 1.200, 1.345, 0.078, 0.66, STEEL, 90)
    m.node("Muzzle_1", (1.350, y, 0), "Barrel")


# --- against aircraft -------------------------------------------------------------------------

@sculpture
def human_skyguard(m):
    """A dark truck with a square rack of missiles aimed at the sky and a dish that listens beside it."""
    m.scale = (SIZE,) * 3
    m.thrift = 1.35
    m.reach = 1.1
    k = Motor(m)
    k.steel = NAVY
    r = 0.205
    m.nodes["Body"] = (0, 0.32, 0)
    for name, x, s in (("Wheel_FL", 0.430, -1), ("Wheel_FR", 0.430, 1), ("Wheel_BL", -0.450, -1), ("Wheel_BR", -0.450, 1)):
        k.wheel(name, x, s * 0.385, r, 0.085, STEEL * 1.3, (200, 110), 5)
        m.part("Body", "Main", lambda p, x=x, s=s: cylinder(p, (x, r, s * 0.280), (0, 0, 1), 0.044, 0.055, 0.006), lambda c: metal(c, UNDER * 1.8, 0.4, 0.6), 30)
    k.prism("Body", [(-0.66, 0.20), (0.56, 0.20), (0.69, 0.30), (0.68, 0.43), (-0.69, 0.43), (-0.70, 0.27)], 0.275, colour=UNDER * 1.6, tris=70)
    # Cab
    window = lambda q: torch.maximum(step(0.004, 0.0, torch.maximum((q[:, 1] - 0.550).abs() - 0.040, (q[:, 2].abs() - 0.155).abs() - 0.140)) * (q[:, 0] > 0.53),
                                     step(0.004, 0.0, torch.maximum((q[:, 1] - 0.545).abs() - 0.034, (q[:, 0] - 0.370).abs() - 0.085)) * (q[:, 2].abs() > 0.33))
    cab = k.prism("Body", [(0.185, 0.425), (0.710, 0.425), (0.740, 0.455), (0.710, 0.505), (0.560, 0.607), (0.200, 0.615)], 0.425, tumble=0.30, base=0.43, chamfer=0.022, tris=170, glass=window, density=1.3)
    k.inlay("Body", cab, lambda p: torch.stack([(p[:, 0] - 0.355).abs() - 0.125, p[:, 2].abs() - 0.315, 0.59 - p[:, 1]], 1).amax(1), 50)
    k.slab("Body", at(0.715, 0.350, 0), (0.040, 0.055, 0.255), 0.020, tris=60, inset=lambda q: slats(q[:, 1], 0.026) * step(0.13, 0.126, q[:, 2].abs()) * (q[:, 0] > 0.03))
    k.lamps(0.757, 0.355, 0.195)
    # Bed with lockers over the rear wheels
    bed = k.prism("Body", [(-0.725, 0.425), (0.165, 0.425), (0.165, 0.475), (-0.700, 0.490), (-0.735, 0.465)], 0.425, chamfer=0.016, tris=90, seams=(-0.45, -0.10))
    for s in (1, -1):
        k.inlay("Body", bed, lambda p, s=s: torch.stack([(p[:, 0] + 0.580).abs() - 0.110, (p[:, 2] * s - 0.260).abs() - 0.140, 0.47 - p[:, 1]], 1).amax(1), 36)
        k.slab("Body", at(0.060, 0.505, s * 0.335), (0.075, 0.036, 0.070), 0.014, colour=STEEL * 0.8, tris=44)
        k.slab("Body", at(-0.010, 0.300, s * 0.345), (0.150, 0.085, 0.065), 0.024, tris=54)
    k.lamps(-0.738, 0.448, 0.350, RED, (0.008, 0.012, 0.026))
    k.slab("Body", at(-0.715, 0.350, 0), (0.022, 0.050, 0.200), 0.014, colour=GUN, tris=44, inset=lambda q: slats(q[:, 2], 0.045) * step(0.030, 0.026, q[:, 1].abs()))
    # Mount
    x, y, tilt = -0.235, 0.840, 42
    m.node("Turret", (x, 0.490, 0))
    k.ring(x, 0.500, 0.215)
    k.slab("Turret", at(x, 0.550, 0), (0.140, 0.055, 0.210), 0.030, (0.2, 0), colour=GUN, tris=70)
    for s in (1, -1):
        cheek = at(0, 0, s * 0.246)
        k.prism("Turret", [(x - 0.130, 0.500), (x + 0.130, 0.500), (x + 0.060, 0.880), (x - 0.060, 0.880)], 0.024, place=cheek, chamfer=0.010, colour=STEEL * 1.1, tris=54)
        m.part("Turret", "Main", lambda p, s=s: cylinder(p, (x, y, s * 0.272), (0, 0, 1), 0.050, 0.014, 0.005), lambda c: (weathered(c, GUN, 0.6), over(c, step(0.028, 0.024, length(c.p[:, :2] - T(x, y))), weathered, YELLOW, 0.5)), 44)
    # The rack. In its frame x runs towards where the missiles go
    m.node("Barrel", (x, y, 0), "Turret")
    rack = at(x, y, 0, rz=tilt)
    k.slab("Barrel", lambda p: rack(p) - T(0.035, 0, 0), (0.300, 0.190, 0.200), 0.030, tris=110)
    k.slab("Barrel", lambda p: rack(p) - T(-0.270, 0, 0), (0.016, 0.160, 0.170), 0.016, colour=GUN, tris=50, inset=lambda q: step(0.066, 0.062, length(torch.stack([q[:, 1].abs() - 0.085, q[:, 2].abs() - 0.090], 1))))
    k.slab("Barrel", lambda p: rack(p) - T(0.330, 0, 0), (0.014, 0.198, 0.208), 0.030, colour=STEEL * 1.2, tris=70)
    k.slab("Barrel", lambda p: rack(p) - T(0.030, 0.190, 0), (0.225, 0.010, 0.155), 0.014, tris=50, team=True)
    for s in (1, -1):
        k.slab("Barrel", lambda p, s=s: rack(p) - T(0.120, 0, s * 0.200), (0.150, 0.130, 0.010), 0.014, tris=44, team=True)
    long = lambda p: rack(p)[:, [1, 0, 2]]
    c_, s_ = cos(tilt * pi / 180), sin(tilt * pi / 180)
    for n, (up, side) in enumerate(((0.090, -0.097), (0.090, 0.097), (-0.090, -0.097), (-0.090, 0.097)), 1):
        k.pipe("Barrel", long, up, side, 0.200, 0.375, 0.084, 0.84, GUN, 90)
        nose = tubes([[(0.25, up, side, 0.058), (0.345, up, side, 0.056), (0.400, up, side, 0.036), (0.440, up, side, 0.006)]], 0.006)
        m.part("Barrel", "Main", lambda p, g=nose: g(rack(p)), lambda c: (weathered(c, WHITE, 0.3), over(c, step(0.362, 0.366, rack(c.p)[:, 0]), weathered, ORANGE * 1.1, 0.3),
                                                                        setattr(c, "glow", hexa("ff7a1c").expand(len(c.p), 3) * (0.3 * step(0.362, 0.366, rack(c.p)[:, 0]))[:, None])), 64)
        m.node(f"Muzzle_{n}", (x + 0.445 * c_ - up * s_, y + 0.445 * s_ + up * c_, side), "Barrel")
    # The dish
    mast = [[(x - 0.090, 0.540, -0.180, 0.026), (x - 0.120, 0.580, -0.385, 0.024)], [(x - 0.120, 0.580, -0.385, 0.022), (x - 0.090, 0.900, -0.400, 0.018)]]
    m.part("Turret", "Main", tubes(mast, 0.004), lambda c: weathered(c, STEEL, 0.6), 70)
    hub = at(x - 0.050, 0.935, -0.405, rz=-42)
    far = lambda q: length(q[:, [0, 2]])
    bowl = lambda q: q[:, 1] - 2.0 * far(q) ** 2
    m.part("Turret", "Main", lambda p: smax((bowl(hub(p)).abs() - 0.009) * 0.86, far(hub(p)) - 0.160, 0.004),
           lambda c: (weathered(c, WHITE, 0.3), over(c, step(0.0, 0.003, bowl(hub(c.p))) * step(0.118, 0.122, far(hub(c.p))) * step(0.146, 0.142, far(hub(c.p))), weathered, AZURE, 0.3)), 190, None, 130, 1.2)
    m.part("Turret", "Main", lambda p: torch.minimum(length(hub(p) - T(0, 0.105, 0)) - 0.024, cylinder(hub(p), (0, 0.050, 0), (0, 1, 0), 0.008, 0.055, 0.002)),
           lambda c: (weathered(c, GUN, 0.5), over(c, step(0.080, 0.085, hub(c.p)[:, 1]), shine, LAMP)), 54)
    k.whip((-0.660, 0.495, 0.380), (-0.745, 0.980, 0.390))


# --- the garage -------------------------------------------------------------------------------

def tyre(m, x, y, z, r=0.078, half=0.030, flat=True, tris=90):
    """A spare wheel, lying down or standing with its face forwards."""
    o = T(x, y, z)
    a = (lambda p: p - o) if flat else (lambda p: (p - o)[:, [1, 0, 2]])
    out = lambda p: length(a(p)[:, [0, 2]])
    lugs = lambda p: step(-0.2, 0.3, torch.sin(torch.atan2(a(p)[:, 2], a(p)[:, 0]) * 16 + 3.14 * (a(p)[:, 1] > 0))) * step(0.78 * r, 0.82 * r, out(p))

    def paint(c):
        metal(c, UNDER * 1.25, 0.05, 0.4)
        c.albedo = c.albedo * (0.65 + 0.55 * lugs(c.p))[:, None]
        over(c, step(0.56 * r, 0.53 * r, out(c.p)), weathered, UNDER * 2 if flat else AZURE, 0.5)
        over(c, step(0.22 * r, 0.20 * r, out(c.p)), weathered, STEEL, 0.5)
    hollow = lambda p: smax(out(p) - 0.54 * r, half * 0.35 - a(p)[:, 1].abs(), 0.003)
    m.part("Body", "Main", lambda p: smax(smax(out(p) - r, a(p)[:, 1].abs() - half, 0.011), -hollow(p), 0.003), paint, tris, lambda p: 0.004 * (lugs(p) - 1), 100)


@sculpture
def human_motor_pool(m):
    """A low garage with its door rolled up, a half-built armoured car in it and a crane with a gun barrel on its roof."""
    k = Works(m, 4.0, 0.475)
    m.thrift = 1.35
    k.ground(0.040, 0.12, 0.215, 0.040)
    hazard = lambda v: step(-0.1, 0.1, torch.sin(v * 100))
    # The garage: one long low hall, a store along one side and two piers at the gate
    k.hall(at(-0.145, 0.035, -0.020), (0.285, 0.320, 0.365), 0.085, "z", 0.060, door=(0.205, 0.235, 0.020), lamp=(0.110, 0.030, AMBER), tris=260)
    k.hall(at(-0.170, 0.035, -0.415), (0.220, 0.180, 0.050), 0.040, "x", 0.030, middle=2, lamp=(0.090, 0.026, AMBER), tris=130)
    k.lid(at(-0.170, 0.218, -0.412), (0.165, 0.006, 0.022))
    for s in (1, -1):
        k.hall(at(0.145, 0.035, s * 0.255), (0.040, 0.330, 0.045), 0.020, "z", 0.020, tris=90)
        k.banner(at(0.190, 0.335, s * 0.255), 0.032, 0.150)
    k.ramp(0.140, 0.205, 0.010, 0.300)
    # The door, wound up on its drum
    ribs = lambda p: slats(torch.atan2(p[:, 1] - 0.318, p[:, 0] - 0.165), 2 * pi / 14)
    m.part("Body", "Main", lambda p: cylinder(p, (0.165, 0.318, 0), (0, 0, 1), 0.044, 0.212, 0.005), lambda c: (weathered(c, STEEL * 1.25, 0.8), setattr(c, "albedo", c.albedo * (1 - 0.5 * ribs(c.p))[:, None])), 90, lambda p: -0.004 * ribs(p))
    sheet = at(0.178, 0.262, 0)
    k.slab("Body", sheet, (0.008, 0.030, 0.208), 0.004, colour=STEEL * 1.25, tris=40, groove=0, inset=lambda q: slats(q[:, 1], 0.020) * 0.7)
    k.slab("Body", at(0.178, 0.228, 0), (0.011, 0.010, 0.208), 0.004, colour=YELLOW, tris=36, groove=0)
    edge, plain = m.parts[-1], m.parts[-1].paint
    edge.paint = lambda c: (plain(c), over(c, hazard(c.p[:, 2] + c.p[:, 1]), weathered, BLACK, 0.5))
    # The car in the gate
    size = 0.335
    car = Motor(Placed(m, lambda p: (p - T(0.155, 0.042, 0)) / size, size, "Body", 0.45, 1.1))
    car.steel = SAND
    chassis(car, True)
    m.part("Body", "Main", lambda p: cylinder(p, (0.120, 0.243, 0), (0, 1, 0), 0.070, 0.006, 0.002), lambda c: (weathered(c, GUN, 0.6), over(c, step(0.050, 0.047, length(c.p[:, [0, 2]] - T(0.120, 0))), metal, UNDER * 0.5, 0.1, 0.2)), 60)
    k.slab("Body", at(0.311, 0.066, 0.112), (0.022, 0.028, 0.022), 0.008, colour=YELLOW, tris=40)  # a jack instead of its wheel
    # Roof: plates, an office, vents
    for s in (1, -1):
        k.lid(at(-0.165, 0.358, -0.020 + s * 0.168), (0.185, 0.008, 0.110), 70)
    k.hall(at(-0.365, 0.340, 0.190), (0.055, 0.110, 0.095), 0.026, "z", 0.020, lamp=(0.062, 0.020, ICE), tris=100)
    for z in (-0.250, -0.130):
        k.silo(-0.370, z, 0.340, 0.485, 0.042, tris=110)
    # The crane: splayed legs, a beam across and a gun barrel on two cables
    x, top = -0.110, 0.800
    for s in (1, -1):
        for d in (1, -1):
            leg = along((x + d * 0.022, top, -0.020 + s * 0.285), (x + d * 0.125, 0.355, -0.020 + s * 0.305))
            k.slab("Body", leg, (0.016, 0.225, 0.018), 0.007, colour=YELLOW, tris=44, groove=0.007)
            k.slab("Body", at(x + d * 0.125, 0.366, -0.020 + s * 0.305), (0.036, 0.016, 0.034), 0.010, colour=GUN, tris=36, groove=0)
        k.slab("Body", at(x, 0.560, -0.020 + s * 0.295), (0.074, 0.011, 0.012), 0.005, colour=YELLOW, tris=30, groove=0)
    k.slab("Body", at(x, top + 0.010, -0.020), (0.038, 0.034, 0.345), 0.014, colour=YELLOW, tris=70)
    beam, bare = m.parts[-1], m.parts[-1].paint
    beam.paint = lambda c: (bare(c), over(c, step(0.215, 0.218, (c.p[:, 2] + 0.020).abs()) * hazard(c.p[:, 2] + c.p[:, 1] + c.p[:, 0]), weathered, BLACK, 0.5))
    k.slab("Body", at(x, top - 0.010, 0), (0.060, 0.046, 0.060), 0.016, colour=GUN, tris=60)
    gun = 0.565
    lines = [[(x + d * 0.03, top - 0.04, 0, 0.006), (x + d * 0.17, gun + 0.03, 0, 0.006)] for d in (1, -1)]
    m.part("Body", "Main", tubes(lines, 0.001), lambda c: metal(c, UNDER * 1.5), 0, sheet=wires(lines))
    f = ahead(0, gun, 0)
    k.pipe("Body", f, 0, 0, -0.400, -0.060, 0.046, 0, WHITE, 90, rings=(-0.385, -0.280), trim=YELLOW)
    k.pipe("Body", f, 0, 0, -0.065, 0.270, 0.035, 0, WHITE, 80, rings=(0.060,), trim=YELLOW)
    k.slab("Body", at(0.305, gun, 0), (0.046, 0.042, 0.058), 0.015, colour=GUN, tris=70, inset=lambda q: slats(q[:, 0], 0.028) * step(0.038, 0.035, q[:, 0].abs()) * (q[:, 1].abs() < 0.026))
    # Outside: tyres in stacks, one against the wall, boxes, fuel
    for tx, tz, count in ((0.245, 0.380, 3), (0.388, 0.345, 2)):
        for n in range(count):
            tyre(m, tx + 0.006 * (n % 2), 0.070 + 0.060 * n, tz - 0.005 * n)
    tyre(m, 0.215, 0.118, -0.345, flat=False, tris=110)
    for cx, cz, yaw, big in ((0.385, -0.345, 15, 1.1), (0.290, -0.420, 80, 0.8), (-0.030, 0.415, 90, 0.9)):
        k.crate(cx, cz, yaw, big)
    k.silo(-0.340, 0.405, 0.035, 0.260, 0.056, tris=130)
    k.silo(-0.215, 0.405, 0.035, 0.220, 0.050, tris=120)
    k.aerials([(-0.365, 0.235, 0.450, 0.760), (-0.390, 0.150, 0.450, 0.640), (-0.370, -0.415, 0.210, 0.480), (0.145, 0.255, 0.360, 0.560)])


# --- the wall ---------------------------------------------------------------------------------

def strip(outline, round_=0.008):
    """A band with the same section all along x: outline is its (z, y) corners, anticlockwise, rounded off a little.
    Gives the endless shape and a ready mesh of it between two places, open at its ends where the next one goes on."""
    pts = [(z * 1.0, y * 1.0) for z, y in outline]
    pairs = list(zip(pts, pts[1:] + pts[:1]))

    def shape(p):
        q = p[:, [2, 1]]
        near, inside = None, torch.ones(len(p))
        for a, b in pairs:
            a, b = T(*a), T(*b)
            e, w = b - a, q - a
            d = length(w - e * ((w @ e) / (e @ e)).clamp(0, 1)[:, None])
            near = d if near is None else torch.minimum(near, d)
            up, down, left = q[:, 1] >= a[1], q[:, 1] < b[1], e[0] * w[:, 1] > e[1] * w[:, 0]
            flip = (up & down & left) | (~up & ~down & ~left)
            inside = torch.where(flip, -inside, inside)
        return near * inside - round_

    def sheet(x0, x1, caps=()):
        ring = []
        for (a, b), (_, c) in zip(pairs, pairs[1:] + pairs[:1]):
            (u, v), (w, h) = (((t[1] - s[1]) / np.hypot(t[0] - s[0], t[1] - s[1]), (s[0] - t[0]) / np.hypot(t[0] - s[0], t[1] - s[1])) for s, t in ((a, b), (b, c)))
            if u * h - v * w > 0:  # both ends of the little arc round a corner
                out = (u, v), (w, h)
            else:  # an inner corner stays sharp
                out = ((u + w) / (1 + u * w + v * h), (v + h) / (1 + u * w + v * h)),
            ring += [(b[0] + x * round_, max(0.0, b[1] + y * round_)) for x, y in out]
        n = len(ring)
        verts = np.array([(x, y, z) for x in (x0, x1) for z, y in ring], np.float32)
        faces = [f for k in range(n) for f in ((k, (k + 1) % n, n + (k + 1) % n), (k, n + (k + 1) % n, n + k))]
        side = np.cross(verts[faces[0][1]] - verts[faces[0][0]], verts[faces[0][2]] - verts[faces[0][0]])
        z, y = ring[1][0] - ring[0][0], ring[1][1] - ring[0][1]
        if side[2] * y - side[1] * z < 0:
            faces = [f[::-1] for f in faces]
        faces = [f for f in faces if verts[list(f), 1].max() > 1e-6]  # not the underside
        for end in caps:  # the two sides mirror each other, so strips between them fill it
            base, out = (0, -1) if end == x0 else (n, 1)
            order = sorted(range(n), key=lambda k: ring[k][1])
            left = sorted((k for k in range(n) if ring[k][0] < 0), key=lambda k: ring[k][1])
            right = sorted((k for k in range(n) if ring[k][0] > 0), key=lambda k: ring[k][1])
            for a, b, c, d in zip(left, right, right[1:], left[1:]):
                for f in ((a, b, c), (a, c, d)):
                    f = [base + v for v in f]
                    way = np.cross(verts[f[1]] - verts[f[0]], verts[f[2]] - verts[f[0]])[0]
                    if abs(way) > 1e-9:
                        faces.append(tuple(f) if way * out > 0 else tuple(f[::-1]))
        return verts, np.array(faces, np.int32)
    return shape, sheet


@sculpture
def human_wall(m):
    """White plates on sloping feet with a line of blue light, in pieces that join up: a post and four half walls."""
    m.nodes = {"Post": (0, 0, 0)}
    m.bounds = (-0.6, -0.1, -0.6), (0.6, 2.0, 0.6)
    m.small = "Main", "Team"
    m.reach = 1.5
    k = Motor(m)
    k.steel = WHITE
    mirror = lambda half: half + [(-z, y) for z, y in half[::-1]]
    wall, wall_sheet = strip(mirror([(0.200, 0.0), (0.200, 0.090), (0.135, 0.330), (0.120, 1.180), (0.155, 1.230), (0.155, 1.340), (0.105, 1.440)]))
    rib, rib_sheet = strip(mirror([(0.202, 0.0), (0.202, 0.110), (0.160, 0.350), (0.148, 1.170), (0.172, 1.215), (0.172, 1.350), (0.116, 1.442)]))
    line, line_sheet = strip(mirror([(0.050, 1.425), (0.050, 1.450)]), 0.004)
    lit = lambda p: step(0.020, 0.016, (p[:, 1] - 1.045).abs())
    bed = lambda p: step(0.046, 0.042, (p[:, 1] - 1.045).abs())
    vent = lambda p: step(0.004, 0.0, torch.maximum((p[:, 0] - 0.220).abs() - 0.110, (p[:, 1] - 0.500).abs() - 0.070))
    joint = lambda p: torch.maximum(bump(p[:, 0], 0.0045), torch.maximum(bump(p[:, 1] - 0.680, 0.0040), bump(p[:, 1] - 0.345, 0.0040)) * (p[:, 1] < 1.0))

    def plates(c):
        weathered(c, WHITE, 0.55)
        over(c, step(0.085, 0.080, c.p[:, 1]), weathered, GUN, 0.7)
        c.albedo = c.albedo * (1 - 0.55 * joint(c.p))[:, None]
        over(c, vent(c.p), weathered, GUN * (0.9 - 0.5 * slats(c.p[:, 1], 0.034))[:, None], 0.4)
        over(c, bed(c.p), weathered, UNDER * 1.5, 0.4)
        over(c, lit(c.p), shine, ICE)
    groove = lambda p: -0.006 * joint(p) - 0.008 * vent(p) * (0.4 + 0.6 * slats(p[:, 1], 0.034)) - 0.006 * bed(p)

    def steel(c):
        weathered(c, STEEL * 0.95, 0.6)
        over(c, step(0.014, 0.010, length(torch.stack([c.p[:, 0] - 0.5, (c.p[:, 1] - 0.55).abs() - 0.16], 1))), weathered, UNDER * 1.6, 0.4)
        over(c, bed(c.p), weathered, UNDER * 1.5, 0.4)
        over(c, lit(c.p), shine, ICE)
    ways = {"Side_E": lambda p: p, "Side_W": lambda p: p * T(-1, 1, -1), "Side_S": lambda p: torch.stack([p[:, 2], p[:, 1], -p[:, 0]], 1), "Side_N": lambda p: torch.stack([-p[:, 2], p[:, 1], p[:, 0]], 1)}
    backs = {"Side_E": lambda v: v, "Side_W": lambda v: v * (-1, 1, -1), "Side_S": lambda v: np.stack([-v[:, 2], v[:, 1], v[:, 0]], 1), "Side_N": lambda v: np.stack([v[:, 2], v[:, 1], -v[:, 0]], 1)}
    for name, way in ways.items():
        m.node(name, (0, 0, 0))

        def put(material, shape, paint, sheet, detail=None, name=name, way=way):
            def painted(c):
                outside, c.p = c.p, way(c.p)
                paint(c)
                c.p = outside

            def made():
                verts, faces = sheet()
                return np.ascontiguousarray(backs[name](verts)).astype(np.float32), faces
            m.part(name, material, lambda p: shape(way(p)), painted, 0, detail and (lambda p: detail(way(p))), sheet=made)
        put("Main", wall, plates, lambda: wall_sheet(0.0, 0.5), groove)
        put("Main", lambda p: smax(rib(p), 0.440 - p[:, 0], 0.003), steel, lambda: rib_sheet(0.440, 0.5, (0.440,)), lambda p: -0.006 * bed(p))
        put("Team", line, lambda c: weathered(c, TEAM, 0.4), lambda: line_sheet(0.0, 0.5))
    # The post
    k.slab("Post", at(0, 0.110, 0), (0.300, 0.110, 0.300), 0.060, (0.30, 0.30), colour=GUN, tris=80)
    glow = lambda q: step(0.016, 0.012, torch.minimum(q[:, 0].abs(), q[:, 2].abs())) * step(0.40, 0.395, (q[:, 1] - 0.10).abs())
    k.slab("Post", at(0, 0.820, 0), (0.240, 0.680, 0.240), 0.070, (0.02, 0.02), tris=110, light=glow)
    for y in (0.330, 1.390):
        k.slab("Post", at(0, y, 0), (0.262, 0.045, 0.262), 0.066, colour=STEEL, tris=70)
    k.slab("Post", at(0, 1.620, 0), (0.285, 0.170, 0.285), 0.085, tris=110, inset=lambda q: step(0.150, 0.146, torch.minimum(q[:, 0].abs(), q[:, 2].abs())) * step(0.045, 0.041, q[:, 1].abs()))
    k.slab("Post", at(0, 1.805, 0), (0.215, 0.030, 0.215), 0.050, colour=GUN, tris=60)
    k.slab("Post", at(0, 1.855, 0), (0.185, 0.040, 0.185), 0.050, tris=60, team=True)
    # Each piece is shaded as if the others weren't there, because any of them may be hidden
    groups = {"Post": ("Post",), "Side_E": ("Side_E", "Side_W"), "Side_S": ("Side_S", "Side_N")}
    spaces, measure, texels = {}, m._measure_space, m._texels

    def measured(lo, hi):
        everything = m.parts
        for names in groups.values():
            m.parts = [p for p in everything if p.node in names]
            measure(lo, hi)
            spaces.update({name: m.space for name in names})
        m.parts = everything

    def shaded(part, *args):
        m.space = spaces[part.node]
        return texels(part, *args)
    m._measure_space, m._texels = measured, shaded
