"""The dwarves' siege machines, and the yard that builds them: the Grapeshot Wagon, the Earthshaker and the Stormcaller.

All are laid out small; m.scale makes them full size."""
import json
import struct
from math import cos, pi, sin

import numpy as np
import torch

from .dwarf_expansion import Works, inside, pane, rings_at
from .dwarf_halls import SLATE, Hall, hewn
from .dwarf_ironguard import FIRE, TEAM, gilt, marks, rivets
from .dwarf_units import HOT, at
from .dwarf_warband import DARK, GUN, ICE, Engine, steel
from .dwarf_works import LUGS, belt, treads
from .sculpt import (Placed, T, along, block, bump, cylinder, hexa, length, mix, noise, over, sculpture, shine, smax, smin, spline, step, tubes, turned,
                     weathered)

BRASS, SOOT, SILVER, CHALK = hexa("c48c38"), hexa("303138"), hexa("c6d0da"), hexa("f6efe0") * 1.12
PALE = hexa("c8ecff")
OTHERS = torch.tensor([[1, 2], [0, 2], [0, 1]])


def signs(u, v, size):
    """Carved signs of any size in a row along u."""
    return marks(u / size * 0.034, v / size * 0.034, 0.034)


def icy(c, lines):
    """A field of deep blue light with pale signs cut in it."""
    shine(c, hexa("1550b4"))
    c.glow = c.glow * (0.50 + 0.30 * noise(c.p, 14, 2))[:, None]
    over(c, lines.clamp(0, 1), shine, PALE)


class Siege(Engine):
    """Slabs held with rows of rivets, bound in a metal of the machine's own."""
    edge = staticmethod(gilt)
    rock = Hall.rock

    def slab(self, *where, colour=None, **more):
        return super().slab(*where, colour=self.steel if colour is None else colour, **more)

    def plate(self, node, place, half, cut=0.03, taper=(0, 0), colour=None, trim=0.016, sides=None, tris=80, bevel=0.010, density=1.0, lamp=None, light=FIRE, studs=0.0065):
        shape = lambda p: block(place(p), half, cut, taper, 0.0, bevel)
        size = T(*half)

        def bound(q):
            x, y, z = q[:, 0].abs() + taper[0] * q[:, 1] - half[0], q[:, 1].abs() - half[1], q[:, 2].abs() + taper[1] * q[:, 1] - half[2]
            second = torch.stack([x, y, z], 1).topk(2, 1).values[:, 1]
            on = step(-trim - 0.003, -trim, second) if trim else torch.zeros(len(q))
            return on if sides is None else on * sides(q)

        def nails(q):
            pair = OTHERS[(q.abs() / size).argmax(1)]
            away, room = q.gather(1, pair), size[pair]
            inset = trim + studs * 2.0
            rows = [rivets(away[:, 1 - k], room[:, k] - away[:, k].abs() - inset, 0.062, studs) for k in (0, 1)]
            return torch.maximum(*rows) * (room.amin(1) > 0.040) * (away.abs() < room - inset * 0.8).all(1)

        def paint(c):
            q = place(c.p)
            weathered(c, self.steel if colour is None else colour, 0.6, "9aa0a6")
            c.albedo = c.albedo * (1 - 0.55 * bump(bound(q) - 0.5, 0.25))[:, None]
            over(c, bound(q), self.edge)
            if studs:
                n = nails(q)
                c.albedo = c.albedo * (1 - 0.45 * bump(n - 0.25, 0.2))[:, None]
                c.albedo = mix(c.albedo, c.albedo * 0.6 + 0.30, step(0.5, 0.9, n))
            if lamp:
                over(c, lamp(q), shine, light)
        self.m.part(node, "Main", shape, paint, tris, lambda p: 0.0045 * bound(place(p)) + (0.005 * nails(place(p)) if studs else 0), 90, density)
        return shape

    def runes(self, node, place, high, wide, size=0.05, tris=50):
        """A plate of blue light framed in the machine's binding, facing x of its place, signs in a row along z."""
        rim = lambda q: torch.maximum(q[:, 1].abs() - high, q[:, 2].abs() - wide)
        self.m.part(node, "Main", lambda p: smax(rim(place(p)), place(p)[:, 0].abs() - 0.014, 0.004),
                    lambda c: (icy(c, signs(place(c.p)[:, 2] + size / 2, place(c.p)[:, 1], size)), over(c, step(-0.012, -0.009, rim(place(c.p))), self.edge)), tris, lambda p: 0.004 * step(-0.012, -0.009, rim(place(p))))

    def lantern(self, node, x, y, z, r=0.034):
        """A round lamp facing forwards."""
        self.m.part(node, "Main", lambda p: cylinder(p, (x, y, z), (1, 0, 0), r, 0.026, 0.008), lambda c: (self.edge(c), over(c, step(r * 0.72, r * 0.64, length(c.p[:, 1:] - T(y, z))) * (c.p[:, 0] > x), shine, HOT)), 50)

    def guard(self, x, z, radius, half, reach=0.045, ends=35):
        """A mudguard of three flat plates over a wheel, in the team's colour."""
        y = radius * 2 + reach
        wide = radius * 0.62
        self.slab("Body", at(x, y, z), (wide, 0.018, half), 0.014, team=("+y",), tris=50, trim=0.012, studs=0)
        for s in (1, -1):
            lean = ends * pi / 180
            out = wide + 0.072 * cos(lean) - 0.006
            self.slab("Body", at(x + s * out, y - 0.072 * sin(lean), z, rz=-s * ends), (0.076, 0.017, half), 0.014, team=("+y",), tris=50, trim=0.012, studs=0)


def iron_wheel(m, name, x, z, radius, half, face, tyre, heart=ICE, tris=230, spokes=8):
    """A thick wheel shod with studded iron: a deep rim, spokes and a lit hub."""
    m.node(name, (x, radius, z))
    out = lambda p: length(p[:, :2] - T(x, radius)) / radius
    turn = lambda p: torch.atan2(p[:, 1] - radius, p[:, 0] - x)
    away = lambda p: (p[:, 2] - z).abs()
    tread = lambda p: step(-0.35, 0.0, torch.sin(turn(p) * 18)) * step(0.86, 0.89, out(p))
    m.part(name, "Main", lambda p: smax(smax(out(p) * radius - radius, away(p) - half, radius * 0.09), (radius * 0.72 - out(p) * radius).minimum(away(p) - half * 0.5), 0.005),
           lambda c: (tyre(c), setattr(c, "albedo", c.albedo * (1 - 0.45 * (1 - tread(c.p)) * step(0.86, 0.89, out(c.p)))[:, None]), over(c, step(0.045, 0.030, (out(c.p) - 0.775).abs()) * (away(c.p) > half * 0.8), face)), tris, lambda p: 0.045 * radius * (tread(p) - 1) * step(0.86, 0.89, out(p)), 120)
    bars = lambda p: step(radius * 0.105, radius * 0.085, (((turn(p) / (2 * pi) * spokes) % 1 - 0.5).abs() * 2 * pi / spokes * out(p) * radius)) * (out(p) < 0.74)
    solid = lambda p: torch.maximum(torch.maximum(bars(p), step(0.36, 0.33, out(p))), step(0.64, 0.67, out(p)))

    def paint(c):
        face(c)
        over(c, 1 - solid(c.p), weathered, hexa("17171b"), 0.3)
        over(c, step(0.030, 0.015, (out(c.p) - 0.30).abs()), steel(DARK))
        over(c, step(0.17, 0.15, out(c.p)), shine, heart)
    m.part(name, "Main", lambda p: cylinder(p, (x, radius, z), (0, 0, 1), radius * 0.75, half * 0.80, radius * 0.03) + 0.055 * radius * step(0.30, 0.36, out(p)), paint, round(tris * 0.5), lambda p: 0.060 * radius * (solid(p) - 1), 120, 1.1)


def mortar(d, node, f, size=1.0, tris=900, colour=SOOT, hot=True):
    """One giant wide-mouthed barrel in the frame f: y towards the mouth, 0 at the trunnion. Size 1 has a mouth 0.27 across from its middle."""
    g = lambda p: f(p) / size
    r = lambda v: length(v[:, [0, 2]])
    hoops = (0.035, 0.180)  # broad rings of runes
    mouth = 0.415
    wide = lambda y: 0.178 + 0.030 * step(0.10, 0.28, y) + 0.056 * step(0.285, 0.375, y)

    def shape(p):
        v = g(p)
        y = v[:, 1]
        tube = smax(r(v) - wide(y) - 0.020 * rings_at(y, hoops, 0.044) - 0.016 * step(0.030, 0.026, (y - mouth + 0.020).abs()), (y - mouth / 2).abs() - mouth / 2, 0.008)
        bulb = length(v - T(0, -0.030, 0)) - 0.186
        knob = smin(cylinder(v, (0, -0.215, 0), (0, 1, 0), 0.050, 0.035, 0.012), length(v - T(0, -0.245, 0)) - 0.046, 0.01)
        solid = smin(smin(tube, bulb, 0.012), knob, 0.012)
        return smax(solid, -smax(r(v) - 0.172 - 0.030 * step(0.330, 0.415, y), 0.170 - y, 0.006), 0.006) * size * 0.9

    def ember(c):
        """Fire at the bottom of the bore, dying away towards its sides."""
        heat = step(0.165, 0.020, r(g(c.p))) * (0.55 + 0.75 * noise(c.p, 22 / size, 3))
        shine(c, FIRE)
        c.glow = mix(hexa("4a0f04").expand(len(c.p), 3), HOT.expand(len(c.p), 3), heat.clamp(0, 1))

    def paint(c):
        v = g(c.p)
        y, turn = v[:, 1], torch.atan2(v[:, 2], v[:, 0])
        outer = (r(v) > 0.172 + 0.036 * step(0.330, 0.415, y)) | (y < 0.160)
        weathered(c, colour * 1.15, 0.8, "8a8f98")
        over(c, rings_at(y, hoops, 0.046) * outer, steel(GUN * 1.5))
        over(c, rings_at(y, hoops, 0.029) * outer * (r(v) > wide(y) + 0.010), lambda k: icy(k, signs(torch.atan2(g(k.p)[:, 2], g(k.p)[:, 0]) * 0.20, torch.where(g(k.p)[:, 1] < 0.11, g(k.p)[:, 1] - hoops[0], g(k.p)[:, 1] - hoops[1]), 0.0628)))
        over(c, step(0.032, 0.028, (y - mouth + 0.020).abs()) * outer + (y > mouth - 0.006) * 1.0, steel(GUN * 1.3))
        over(c, rivets(turn * 0.25, y - 0.300, 0.0785, 0.010) * outer, steel(GUN * 2.2))
        deep = (~outer) * step(mouth - 0.01, mouth - 0.04, y)
        over(c, deep, weathered, hexa("121214"), 0.3)
        if hot:
            over(c, (~outer) * step(0.235, 0.180, y), ember)
    d.m.part(node, "Main", shape, paint, tris, lambda p: 0.004 * noise(p, 40 / size, 2) * size, 150, 1.15)


# --- vehicles -----------------------------------------------------------------------------------

def machine(m, size):
    m.bounds = (-0.80, -0.08, -0.55), (0.80, 1.25, 0.55)
    m.scale = size, size, size
    m.reach = 1.7
    return Siege(m)


@sculpture
def dwarf_grapeshot_wagon(m):
    """An armoured brass wagon with an organ gun: two rows of short fat barrels across its front."""
    d = machine(m, 2.1)
    d.steel, d.edge = BRASS, steel(DARK * 1.35)
    radius, track, axles = 0.185, 0.385, (0.415, -0.415)
    m.node("Body", (0, 0.26, 0))
    for side, s in (("L", -1), ("R", 1)):
        for end, x in zip("FB", axles):
            iron_wheel(m, f"Wheel_{end}{side}", x, s * track, radius, 0.058, lambda c: weathered(c, BRASS * 1.1, 0.5, "7a4a1c"), steel(hexa("3b3d45")), FIRE, 205)
            m.part("Body", "Main", lambda p, x=x, s=s: cylinder(p, (x, radius, s * 0.26), (0, 0, 1), 0.040, 0.075, 0.006), steel(DARK * 1.2), 30)
            d.guard(x, s * 0.378, radius, 0.082)
        # Armour between the wheels
        d.slab("Body", at(0, 0.300, s * 0.290), (0.190, 0.105, 0.045), 0.030, (0.10, 0.10), tris=80)
    d.slab("Body", at(0, 0.215, 0), (0.560, 0.060, 0.200), 0.026, colour=DARK, trim=0, studs=0, tris=60)
    d.slab("Body", at(-0.040, 0.345, 0), (0.540, 0.090, 0.245), 0.036, (0.10, 0.08), tris=130)
    # The nose: a sloping plate with a grille and two lamps, and a bumper of iron
    d.slab("Body", at(0.520, 0.320, 0, rz=24), (0.075, 0.125, 0.235), 0.034, (0, 0.10), tris=110, lamp=lambda q: pane(q[:, 2], q[:, 1] + 0.005, 0.100, 0.052) * (q[:, 0] > 0.02) * step(-0.2, 0.1, torch.sin(q[:, 2] * 150)))
    d.slab("Body", at(0.615, 0.205, 0), (0.030, 0.042, 0.240), 0.018, colour=DARK * 1.5, trim=0, tris=60)
    for s in (1, -1):
        d.lantern("Body", 0.600, 0.290, s * 0.180)
    # Shot lockers behind, low enough for the gun to turn over them, and pipes out of the back
    d.slab("Body", at(-0.440, 0.470, 0), (0.150, 0.058, 0.225), 0.030, (0.35, 0.25), tris=90)
    d.slab("Body", at(-0.595, 0.340, 0), (0.030, 0.080, 0.200), 0.022, tris=80, lamp=lambda q: pane(q[:, 2], q[:, 1], 0.110, 0.034) * (q[:, 0] < 0) * step(-0.2, 0.1, torch.sin(q[:, 2] * 130)))
    for s in (1, -1):
        pipe = tubes([[(-0.560, 0.255, s * 0.150, 0.028), (-0.640, 0.262, s * 0.150, 0.028), (-0.655, 0.400, s * 0.150, 0.032)]], 0.01)
        m.part("Body", "Main", lambda p, f=pipe: smax(f(p), p[:, 1] - 0.375, 0.004), lambda c, s=s: (steel(DARK * 1.4)(c), over(c, step(0.014, 0.011, (c.p[:, 1] - 0.350).abs()), gilt), over(c, step(0.023, 0.019, length(c.p[:, [0, 2]] - T(-0.652, s * 0.150))) * (c.p[:, 1] > 0.371), shine, FIRE)), 80)
    # Turning ring and the cheeks that hold the gun
    pivot = 0, 0.685, 0
    m.node("Turret", (0, 0.440, 0))
    d.hub("Turret", (0, 0.448, 0), 0.205, 0.022, (0, 1, 0), 110)
    d.slab("Turret", at(0, 0.492, 0), (0.150, 0.026, 0.350), 0.018, tris=70)
    for s in (1, -1):
        d.slab("Turret", at(0, 0.615, s * 0.348), (0.120, 0.140, 0.024), 0.040, (0.28, 0), tris=90, team=("+z" if s > 0 else "-z",))
        d.hub("Turret", (0, pivot[1], s * 0.374), 0.048, 0.016, tris=60)
    # The organ gun
    m.node("Barrel", pivot, "Turret")
    d.slab("Barrel", at(-0.110, 0.685, 0), (0.095, 0.145, 0.312), 0.036, tris=120)
    for y in (0.745, 0.625):
        d.runes("Barrel", at(-0.206, y, 0, ry=180), 0.034, 0.240, 0.060)
    d.slab("Barrel", at(0.060, 0.685, 0), (0.090, 0.130, 0.300), 0.020, colour=BRASS * 0.8, trim=0, studs=0, tris=60)
    d.slab("Barrel", at(-0.020, 0.842, 0), (0.165, 0.018, 0.300), 0.014, team=("+y",), tris=70)
    d.runes("Barrel", at(0.162, 0.841, 0, rz=62), 0.030, 0.285, 0.057)
    strap = lambda p: block(p - T(0.290, 0.685, 0), (0.020, 0.148, 0.328), 0.040)
    m.part("Barrel", "Main", strap, steel(DARK * 1.5), 90)
    for row, y in enumerate((0.622, 0.748)):
        for k in range(5):
            z = (k - 2) * 0.124
            f = lambda p, y=y, z=z: torch.stack([p[:, 1] - y, p[:, 0], p[:, 2] - z], 1)
            d.pipe("Barrel", f, 0, 0, 0.080, 0.490, 0.053, 0.68, (0.190, 0.468), BRASS * 1.15, 145, flare=0.10, band=0.020)
    for n, (y, k) in enumerate(((0.748, -1), (0.748, 1), (0.622, -2), (0.622, 2)), 1):
        m.node(f"Muzzle_{n}", (0.495, y, k * 0.124), "Barrel")


def crawler(m, d, front, rear, radius, z, half, size):
    """Broad belts with three wheels in each. The belt's picture is stretched, for lugs twice as long as the Forge Crawler's."""
    treads(m)
    for kind, pixels in m.painted["Track"].items():
        m.painted["Track"][kind] = np.repeat(pixels[:len(pixels) // 2], 2, 0)
    m.painted["Track"]["albedo"] = (m.painted["Track"]["albedo"] * 1.7).clip(0, 1)
    for name, s in (("TrackL", -1), ("TrackR", 1)):
        belt(m, name, s * z, half, front, rear, radius, 0.036)
        *card, uvs, faces = m.cards[-1]
        lugs = LUGS // 2
        uvs[:, 1] *= round(float(uvs[:, 1].max()) * size * lugs) / lugs / float(uvs[:, 1].max())  # 1 a metre at full size
    for side, s in (("L", -1), ("R", 1)):
        for n, x in enumerate((front, (front + rear) / 2, rear), 1):  # none is called F: those would steer
            name, r = f"Wheel_B{side}{n}", radius - 0.040
            m.node(name, (x, radius, s * z))
            rim = lambda p, x=x: length(p[:, :2] - T(x, radius)) / r
            turn = lambda p, x=x: torch.atan2(p[:, 1] - radius, p[:, 0] - x)
            holes = lambda p, rim=rim, turn=turn: step(0.3, 0.5, torch.cos(turn(p) * 6)) * step(0.80, 0.76, rim(p)) * step(0.42, 0.46, rim(p))

            def paint(c, rim=rim, holes=holes):
                weathered(c, GUN * 1.25, 0.7, "9aa0a6")
                over(c, holes(c.p), weathered, hexa("121214"), 0.3)
                over(c, step(0.34, 0.31, rim(c.p)), steel(GUN * 1.9))
                over(c, step(0.17, 0.14, rim(c.p)), shine, ICE)
            m.part(name, "Main", lambda p, x=x, s=s: cylinder(p, (x, radius, s * z), (0, 0, 1), r, half * 0.90, 0.010), paint, 90, lambda p, holes=holes, rim=rim: 0.010 * step(0.34, 0.31, rim(p)) - 0.010 * holes(p))


@sculpture
def dwarf_earthshaker(m):
    """A squat black tracked carriage built round one giant mortar."""
    size = 2.05
    d = machine(m, size)
    d.steel, d.edge = SOOT * 1.15, steel(GUN * 1.7)
    front, rear, radius, z, half = 0.450, -0.450, 0.185, 0.345, 0.105
    m.node("Body", (0, 0.26, 0))
    crawler(m, d, front, rear, radius, z, half, size)
    d.slab("Body", at(0, 0.265, 0), (0.560, 0.125, 0.225), 0.040, tris=100, studs=0)
    for s in (1, -1):
        # Armour over the belts, in three plates and two sloping ends, and a skirt
        for x in (0.300, 0.0, -0.300):
            d.slab("Body", at(x, 0.412, s * z), (0.144, 0.024, 0.125), 0.016, team=("+y",), tris=60, trim=0.013, studs=0)
        for e in (1, -1):
            d.slab("Body", at(e * 0.528, 0.368, s * z, rz=-e * 32), (0.098, 0.022, 0.125), 0.016, team=("+y",), tris=60, trim=0.013, studs=0)
        for x in (0.225, -0.225):
            d.slab("Body", at(x, 0.330, s * 0.466), (0.120, 0.070, 0.013), 0.026, tris=60, team=("+z" if s > 0 else "-z",))
        d.lantern("Body", 0.600, 0.330, s * 0.160, 0.036)
    # Brow plate with a lit slit, and a rune plate below it
    d.slab("Body", at(0.540, 0.305, 0, rz=28), (0.050, 0.120, 0.215), 0.030, tris=100)
    d.runes("Body", at(0.594, 0.300, 0, rz=28), 0.042, 0.105, 0.070)
    d.slab("Body", at(0.420, 0.408, 0), (0.090, 0.034, 0.170), 0.022, (0.4, 0.2), tris=80, lamp=lambda q: pane(q[:, 2], q[:, 1] - 0.002, 0.120, 0.010) * (q[:, 0] > 0.04), studs=0)
    # Behind: the furnace's grate, two stubby stacks and a rack of bombs
    d.slab("Body", at(-0.555, 0.335, 0), (0.060, 0.125, 0.215), 0.030, tris=90, lamp=lambda q: pane(q[:, 2], q[:, 1] + 0.010, 0.130, 0.060) * (q[:, 0] < -0.02) * step(-0.2, 0.1, torch.sin(q[:, 2] * 120)))
    d.slab("Body", at(-0.440, 0.420, 0), (0.090, 0.030, 0.205), 0.018, tris=60, studs=0)
    for k in (-1, 0, 1):
        ball = -0.435, 0.508, k * 0.128
        m.part("Body", "Main", lambda p, b=ball: smin(length(p - T(*b)) - 0.066, cylinder(p, (b[0], b[1] + 0.066, b[2]), (0, 1, 0), 0.020, 0.018, 0.005), 0.006),
               lambda c, b=ball: (weathered(c, hexa("55585f"), 0.6, "9aa0a6"), over(c, step(0.012, 0.009, (c.p[:, 1] - b[1]).abs()), gilt), over(c, step(b[1] + 0.074, b[1] + 0.078, c.p[:, 1]), shine, HOT)), 110)
    for s in (1, -1):
        m.part("Body", "Main", lambda p, s=s: smax(cylinder(p, (-0.575, 0.540, s * 0.165), (0, 1, 0), 0.036, 0.100, 0.005), -cylinder(p, (-0.575, 0.650, s * 0.165), (0, 1, 0), 0.025, 0.060, 0.002), 0.002),
               lambda c, s=s: (steel(GUN)(c), over(c, step(0.016, 0.013, (c.p[:, 1] - 0.620).abs()), gilt), over(c, step(0.027, 0.024, length(c.p[:, [0, 2]] - T(-0.575, s * 0.165))) * (c.p[:, 1] > 0.58), shine, FIRE)), 80)
    # Turning ring, cheeks and the mortar
    pivot = -0.030, 0.615, 0
    m.node("Turret", (-0.030, 0.390, 0))
    d.hub("Turret", (-0.030, 0.400, 0), 0.215, 0.024, (0, 1, 0), 110)
    for s in (1, -1):
        cheek = at(-0.030, 0.530, s * 0.246)
        d.slab("Turret", cheek, (0.165, 0.130, 0.030), 0.050, (0.45, 0), tris=100, team=("+z" if s > 0 else "-z",))
        d.hub("Turret", (pivot[0], pivot[1], s * 0.262), 0.066, 0.034, tris=70)
    m.node("Barrel", pivot, "Turret")
    lean = 40 * pi / 180
    way = T(cos(lean), sin(lean), 0)
    frame = along(tuple((T(*pivot) + way).tolist()), tuple((T(*pivot) - way).tolist()), (-sin(lean), cos(lean), 0))
    mortar(d, "Barrel", frame, 1.0, 1050)
    m.node("Muzzle_1", tuple((T(*pivot) + way * 0.415).tolist()), "Barrel")


def jewel(m, node, centre, way, up, down, wide, tris=90):
    """A six-sided stone full of lightning, pointed at both ends along way."""
    a = T(*way) / length(T(*way))
    frame = along(tuple((T(*centre) + a).tolist()), tuple((T(*centre) - a).tolist()), (0, 0, 1))

    def shape(p):
        q = frame(p)
        side = torch.maximum(q[:, 0].abs(), q[:, 0].abs() * 0.5 + q[:, 2].abs() * 0.866)
        return torch.stack([side - wide, (side + (q[:, 1] - up) * wide / (up * 0.75)) * 0.85, (side - (q[:, 1] + down) * wide / (down * 0.75)) * 0.85], 1).amax(1)

    def paint(c):
        fork = bump(noise(c.p, 16, 3) - 0.5, 0.030)
        shine(c, ICE)
        c.glow = mix(hexa("2a8cf4").expand(len(c.p), 3), hexa("e6f7ff").expand(len(c.p), 3), (fork + 0.35 * c.edge.clamp(min=0)).clamp(0, 1))
        c.glow = c.glow * (0.70 + 0.45 * (c.n @ T(0.50, 0.66, 0.56)).clamp(0, 1))[:, None]
    m.part(node, "Main", shape, paint, tris, density=1.2)


@sculpture
def dwarf_stormcaller(m):
    """A carriage of pale stone with a tall anvil between two silver prongs, lightning in the stones at their tips."""
    d = machine(m, 2.1)
    d.steel, d.edge = SILVER, steel(hexa("6d7f94"))
    radius, track, axles = 0.175, 0.372, (0.385, -0.385)
    m.node("Body", (0, 0.26, 0))
    for side, s in (("L", -1), ("R", 1)):
        for end, x in zip("FB", axles):
            iron_wheel(m, f"Wheel_{end}{side}", x, s * track, radius, 0.056, lambda c: hewn(c, CHALK * 1.1), steel(SILVER * 0.80), ICE, spokes=6)
            m.part("Body", "Main", lambda p, x=x, s=s: cylinder(p, (x, radius, s * 0.26), (0, 0, 1), 0.038, 0.070, 0.006), steel(GUN * 1.3), 30)
            d.guard(x, s * 0.366, radius, 0.080)
        d.rock(at(0, 0.300, s * 0.285), (0.165, 0.100, 0.050), 0.034, (0.10, 0.12), 80, CHALK, "Body")
        d.runes("Body", lambda p, s=s: turned(turned(p, (0, 0.300, s * 0.336), ry=-s * 90), (0, 0, 0), rz=7), 0.042, 0.120, 0.072)
    d.slab("Body", at(0, 0.205, 0), (0.540, 0.050, 0.205), 0.024, colour=GUN * 1.3, trim=0, studs=0, tris=60)
    d.rock(at(0, 0.325, 0), (0.500, 0.095, 0.240), 0.050, (0.10, 0.08), 130, CHALK, "Body")
    for e in (1, -1):  # silver over both ends, painted decks
        d.slab("Body", at(e * 0.515, 0.300, 0, rz=e * 20), (0.048, 0.115, 0.225), 0.034, (0, 0.10), tris=100)
        d.slab("Body", at(e * 0.345, 0.428, 0), (0.125, 0.018, 0.190), 0.016, team=("+y",), tris=60, trim=0.012, studs=0)
    for s in (1, -1):
        d.lantern("Body", 0.580, 0.290, s * 0.145, 0.034)
    d.runes("Body", at(-0.566, 0.305, 0, ry=180, rz=20), 0.040, 0.110, 0.073)
    # The mast: a stepped foot, a runed waist and the anvil's head with its horn forwards
    pivot = 0, 0.690, 0
    m.node("Turret", (0, 0.430, 0))
    d.hub("Turret", (0, 0.436, 0), 0.205, 0.022, (0, 1, 0), 110)
    d.rock(at(0, 0.490, 0), (0.160, 0.042, 0.160), 0.050, (0.3, 0.3), 90, CHALK, "Turret")
    d.rock(at(0, 0.715, 0), (0.098, 0.215, 0.105), 0.036, (0.10, 0.10), 110, CHALK, "Turret")
    for turn in (0, 180):
        d.runes("Turret", lambda p, t=turn: turned(turned(turned(p, (0, 0.700, 0), ry=t), (0.100, 0, 0), rz=5), (0, 0, 0), rx=90), 0.040, 0.165, 0.082)
    d.slab("Turret", at(-0.010, 0.915, 0), (0.135, 0.030, 0.120), 0.024, (-0.5, -0.2), tris=70, studs=0)
    d.slab("Turret", at(-0.040, 1.000, 0), (0.205, 0.060, 0.135), 0.022, (-0.20, -0.08), tris=110, lamp=lambda q: signs(q[:, 0], q[:, 1], 0.070) * (q[:, 2].abs() > 0.10) * (q[:, 0].abs() < 0.14), light=ICE)
    horn = tubes([[(0.120, 1.000, 0, 0.066), (0.240, 1.012, 0, 0.052), (0.365, 1.046, 0, 0.010)]], 0.01)
    m.part("Turret", "Main", lambda p: smax(horn(p), p[:, 1] - 1.056, 0.005), lambda c: (weathered(c, SILVER, 0.6, "eef2f5"), over(c, rings_at(c.p[:, 0], (0.190,), 0.012), d.edge)), 130)
    # The prongs, on one axle through the mast
    m.node("Barrel", pivot, "Turret")
    m.part("Barrel", "Main", lambda p: cylinder(p, pivot, (0, 0, 1), 0.040, 0.290, 0.006), steel(GUN * 1.4), 60)
    lean = 45 * pi / 180
    place = lambda t, z: (pivot[0] + t * cos(lean), pivot[1] + t * sin(lean), z)
    run = lambda p: (p - T(*pivot)) @ T(cos(lean), sin(lean), 0)
    for n, s in ((1, -1), (2, 1)):
        d.hub("Barrel", (0, pivot[1], s * 0.262), 0.090, 0.044, tris=100)
        path = tubes([spline([(*place(-0.170, s * 0.262), 0.060), (*place(0.0, s * 0.275), 0.054), (*place(0.220, s * 0.300), 0.048), (*place(0.400, s * 0.275), 0.042), (*place(0.475, s * 0.235), 0.032)], 4)], 0.006)
        m.part("Barrel", "Main", path, lambda c: (weathered(c, SILVER * 1.02, 0.6, "eef2f5"), over(c, rings_at(run(c.p), (-0.145, 0.120, 0.445), 0.018), d.edge)), 230, lambda p: 0.007 * rings_at(run(p), (-0.145, 0.120, 0.445), 0.018))
        # Windings of light round the middle
        bands = lambda p: step(-0.1, 0.4, torch.cos((run(p) - 0.270) / 0.044 * 2 * pi))
        m.part("Barrel", "Main", lambda p, f=path, bands=bands: smax(f(p) - 0.006 - 0.014 * bands(p), (run(p) - 0.270).abs() - 0.098, 0.004) * 0.7, lambda c, bands=bands: (shine(c, hexa("2a8cf4")), over(c, bands(c.p), steel(SILVER * 0.85))), 260, None, 120)
        # Claws that hold the stone
        middle = place(0.540, s * 0.235)
        m.part("Barrel", "Main", tubes([[(*place(0.455, s * 0.235), 0.022), (*(np.array(place(0.520, s * 0.235)) + np.array(o) * 0.066), 0.016), (*(np.array(place(0.590, s * 0.235)) + np.array(o) * 0.048), 0.005)]
                                        for o in ((-sin(lean), cos(lean), 0), (sin(lean), -cos(lean), 0), (0, 0, 1), (0, 0, -1))], 0.006), steel(SILVER), 130)
        jewel(m, "Barrel", middle, (cos(lean), sin(lean), 0), 0.135, 0.080, 0.050)
        m.node(f"Muzzle_{n}", place(0.675, s * 0.235), "Barrel")


# --- the yard -----------------------------------------------------------------------------------

@sculpture
def dwarf_siegewright_yard(m):
    """A walled yard where an iron portal crane lowers a mortar's barrel onto a half-built Earthshaker."""
    m.thrift = 1.25
    k = Works(m, 4.0, 0.4744)
    m.bounds = (-0.52, -0.05, -0.52), (0.52, 1.15, 0.52)
    d = Siege(m)
    k.ground(0.040, 0.08)
    # Walls on three sides, capped with painted stone, towers at the corners
    k.rock(at(-0.418, 0.170, 0), (0.043, 0.140, 0.400), 0.024, (0.08, 0), 90)
    for z in (-0.060, 0.120, 0.285):
        k.painted(at(-0.420, 0.324, z), (0.044, 0.022, 0.078), 0.016, (0.3, 0.1), 50)
    for s in (1, -1):
        k.rock(at(-0.060, 0.140, s * 0.424), (0.330, 0.110, 0.042), 0.022, (0, 0.08), 90)
        for x in (-0.270, -0.080, 0.110):
            k.painted(at(x, 0.264, s * 0.424), (0.086, 0.022, 0.042), 0.016, (0.1, 0.3), 50)
            k.plaque(lambda p, x=x, s=s: turned(turned(p, (x, 0.150, s * 0.453), ry=-s * 90), (0, 0, 0), rz=5), 0.050, 0.026, 0.045)
        k.rock(at(0.330, 0.200, s * 0.406), (0.072, 0.170, 0.049), 0.030, (0.10, 0.10), 90)
        k.painted(at(0.330, 0.385, s * 0.408), (0.064, 0.024, 0.054), 0.018, (0.4, 0.4), 60)
        k.plaque(at(0.398, 0.215, s * 0.408, rz=6), 0.090, 0.026, 0.045)
        k.rock(at(0.330, 0.110, s * 0.300), (0.040, 0.080, 0.070), 0.022, (0.08, 0), 60)
        k.rock(at(-0.398, 0.200, s * 0.398), (0.053, 0.170, 0.053), 0.030, (0.12, 0.12), 80)
        # Wheels leaning on the walls beside the gate
        iron_wheel(Placed(m, lambda p, s=s: turned(p, (0.420, 0.138, s * 0.290), ry=90, rx=-12) + T(0, 0.098, 0), 1.0, "Body", 0.9), "Wheel", 0, 0, 0.098, 0.026, lambda c: weathered(c, BRASS, 0.5, "7a4a1c"), steel(hexa("3b3d45")), DARK)
    k.painted(at(-0.398, 0.390, 0.398), (0.046, 0.022, 0.046), 0.018, (0.4, 0.4), 50)
    iron_wheel(Placed(m, lambda p: turned(p, (-0.335, 0.145, 0.120), ry=90, rx=-14) + T(0, 0.105, 0), 1.0, "Body", 0.9), "Wheel", 0, 0, 0.105, 0.028, lambda c: weathered(c, BRASS, 0.5, "7a4a1c"), steel(hexa("3b3d45")), DARK)
    iron_wheel(Placed(m, lambda p: turned(p, (-0.300, 0.138, 0.215), ry=75, rx=-20) + T(0, 0.098, 0), 1.0, "Body", 0.8), "Wheel", 0, 0, 0.098, 0.026, lambda c: hewn(c, CHALK), steel(SILVER * 0.8), DARK)
    # Ramp out of the gate
    k.rock(at(0.405, 0.044, 0, rz=-9), (0.064, 0.016, 0.170), 0.008, tris=50)
    for s in (1, -1):
        k.painted(at(0.405, 0.055, s * 0.150, rz=-9), (0.060, 0.010, 0.016), 0.006, tris=40)
    # The furnace in the corner
    k.rock(at(-0.300, 0.190, -0.255), (0.105, 0.155, 0.115), 0.036, (0.14, 0.14), 110)
    k.gate(at(-0.200, 0.045, -0.255), 0.056, 0.165, 0.034, 0.030, 130)
    k.rock(at(-0.320, 0.370, -0.270), (0.074, 0.045, 0.074), 0.024, (0.3, 0.3), 70)
    pipe = lambda p: length(p[:, [0, 2]] - T(-0.325, -0.275))
    high = 1.000
    loops = lambda y: rings_at(y, (0.470, 0.640, 0.810), 0.015) + step(high - 0.050, high - 0.046, y)
    m.part("Body", "Main", lambda p: smax(smax(pipe(p) - 0.052 + 0.014 * (p[:, 1] - 0.4) - 0.008 * loops(p[:, 1]), (p[:, 1] - 0.690).abs() - 0.310, 0.005), -smax(pipe(p) - 0.036, high - 0.060 - p[:, 1], 0.003), 0.003),
           lambda c: (weathered(c, SOOT * 1.5, 0.9, "8a8f98"), over(c, loops(c.p[:, 1]), gilt), over(c, step(0.039, 0.036, pipe(c.p)) * (c.p[:, 1] > high - 0.07), shine, FIRE)), 210)
    # The crane: two riveted legs on each side, a double beam, and the crab that runs on it
    x0, top = 0.060, 0.880
    for s in (1, -1):
        for e in (1, -1):
            leg = along((x0 + e * 0.045, top - 0.030, s * 0.325), (x0 + e * 0.150, 0.060, s * 0.335))
            d.slab("Body", leg, (0.026, 0.400, 0.028), 0.010, colour=GUN * 1.5, tris=70, trim=0.008, studs=0.005)
            k.rock(at(x0 + e * 0.152, 0.062, s * 0.335), (0.048, 0.030, 0.046), 0.014, (0.2, 0.2), 44)
        d.slab("Body", at(x0, 0.400, s * 0.331), (0.110, 0.018, 0.018), 0.006, colour=GUN * 1.5, trim=0, studs=0, tris=36)
        d.slab("Body", at(x0, 0.640, s * 0.327), (0.078, 0.016, 0.016), 0.006, colour=GUN * 1.5, trim=0, studs=0, tris=36)
        d.slab("Body", at(x0, top + 0.004, s * 0.345), (0.110, 0.055, 0.040), 0.022, colour=GUN * 1.4, team=("+y", "+z" if s > 0 else "-z"), tris=70, trim=0.010, studs=0)
    for e in (1, -1):
        d.slab("Body", at(x0 + e * 0.066, top, 0), (0.022, 0.042, 0.390), 0.010, colour=GUN * 1.5, team=("+y", "+x" if e > 0 else "-x"), tris=80, trim=0.009, studs=0.005)
    d.slab("Body", at(x0, top + 0.062, 0.010), (0.108, 0.026, 0.085), 0.016, colour=BRASS, tris=60, trim=0.010, studs=0)
    m.part("Body", "Main", lambda p: torch.minimum(cylinder(p, (x0, top + 0.120, 0.010), (0, 0, 1), 0.036, 0.070, 0.004), torch.maximum(cylinder(p, (x0, top + 0.120, 0.010), (0, 0, 1), 0.054, 0.078, 0.004), 0.062 - (p[:, 2] - 0.010).abs())),
           lambda c: (steel(DARK * 1.5)(c), over(c, step(0.060, 0.064, (c.p[:, 2] - 0.010).abs()), gilt)), 130, lambda p: 0.004 * torch.sin(p[:, 2] * 420) * ((p[:, 2] - 0.010).abs() < 0.060))
    # What it is carrying
    lean = 14 * pi / 180
    way, heart = T(cos(lean), sin(lean), 0), T(x0 - 0.050, 0.560, 0.010)
    mortar(d, "Body", along(tuple((heart + way).tolist()), tuple((heart - way).tolist()), (-sin(lean), cos(lean), 0)), 0.50, 820, SOOT * 1.35, hot=False)
    for t, r in ((-0.030, 0.096), (0.150, 0.110)):
        spot = heart + way * t
        for z in (1, -1):
            k.chain((x0 + (t - 0.06) * 0.35, top + 0.020, 0.010 + z * 0.045), (float(spot[0]), float(spot[1]), 0.010 + z * r), 0.0065)
    # The hull that waits for it
    y, r = 0.040, 0.066
    for s in (1, -1):
        loop = lambda p, s=s: smax(length(torch.stack([(p[:, 0] - 0.080).abs().sub(0.150).clamp(min=0), p[:, 1] - y - r], 1)) - r, (p[:, 2] - s * 0.150).abs() - 0.044, 0.006)
        lugs = lambda p: step(-0.3, 0.1, torch.sin(p[:, 0] * 190)) * step(r * 0.80, r * 0.86, (p[:, 1] - y - r).abs())
        hubs = lambda p: length(torch.stack([((p[:, 0] - 0.080 + 0.225) % 0.150) - 0.075, p[:, 1] - y - r], 1))
        m.part("Body", "Main", loop, lambda c, lugs=lugs, hubs=hubs: (weathered(c, hexa("2c2d33"), 0.6, "70747c"), setattr(c, "albedo", c.albedo * (0.65 + 0.6 * lugs(c.p))[:, None]), over(c, step(0.046, 0.043, hubs(c.p)) * ((c.p[:, 1] - y - r).abs() < 0.05), steel(GUN * 1.6)), over(c, step(0.014, 0.011, hubs(c.p)), gilt)), 150, lambda p, lugs=lugs: 0.006 * lugs(p))
    d.slab("Body", at(0.080, 0.130, 0), (0.205, 0.040, 0.108), 0.016, colour=SOOT * 1.5, tris=70, trim=0.009, studs=0.004)
    d.slab("Body", at(0.165, 0.182, 0.150), (0.060, 0.010, 0.050), 0.008, colour=SOOT * 1.5, team=("+y",), tris=44, trim=0.007, studs=0)  # the first of its armour
    ring = lambda p: length(p[:, [0, 2]] - T(0.060, 0))
    m.part("Body", "Main", lambda p: smax(smax(ring(p) - 0.096, (p[:, 1] - 0.178).abs() - 0.014, 0.004), 0.066 - ring(p), 0.004), lambda c: (gilt(c), over(c, step(0.006, 0.004, (ring(c.p) - 0.080).abs()) * (c.p[:, 1] > 0.185), shine, ICE)), 150)
    m.part("Body", "Main", lambda p: cylinder(p, (0.060, 0.172, 0), (0, 1, 0), 0.070, 0.006, 0.002), lambda c: weathered(c, hexa("15151a"), 0.3), 36)
    # Work along the other wall: an anvil, stock and bombs
    k.rock(at(-0.110, 0.066, 0.340), (0.050, 0.030, 0.036), 0.012, (0.2, 0.2), 44)
    m.part("Body", "Main", lambda p: torch.minimum(block(p - T(-0.110, 0.118, 0.340), (0.050, 0.020, 0.026), 0.008, (-0.5, -0.3)), tubes([[(-0.070, 0.122, 0.340, 0.018), (-0.020, 0.130, 0.340, 0.004)]])(p)), steel(hexa("8a929c")), 70)
    k.crate(at(-0.215, 0.076, 0.345, ry=8), 0.036, True)
    for x, z in ((0.235, 0.300), (0.180, 0.315), (-0.155, -0.345), (-0.100, -0.335)):
        m.part("Body", "Main", lambda p, x=x, z=z: length(p - T(x, 0.072, z)) - 0.032, lambda c: (weathered(c, hexa("4a4d55"), 0.6, "9aa0a6"), over(c, step(0.006, 0.004, (c.p[:, 1] - 0.072).abs()), gilt)), 60)
    k.rubble([(0.440, 0.410, 0.018), (0.435, -0.420, 0.020)])


# --- the wall -----------------------------------------------------------------------------------

def outline(points):
    """Signed distance in the plane of z and y to a closed shape, and how far its corners go when it swells by 1."""
    pts = np.array(points, float)
    a, b = T(*pts.tolist()), T(*np.roll(pts, -1, 0).tolist())

    def f(p):
        q = p[:, [2, 1]][:, None]
        d, w = b - a, q - a
        off = w - d * ((w * d).sum(2) / (d * d).sum(1)).clamp(0, 1)[..., None]
        near = length(off).amin(1)
        up = a[:, 1] <= q[..., 1]
        crossing = (up & (b[:, 1] > q[..., 1]) & (d[:, 0] * w[..., 1] < d[:, 1] * w[..., 0])) | (~up & (b[:, 1] <= q[..., 1]) & (d[:, 0] * w[..., 1] > d[:, 1] * w[..., 0]))
        return torch.where(crossing.sum(1) % 2 == 1, -near, near)
    way = np.roll(pts, -1, 0) - pts
    out = np.c_[way[:, 1], -way[:, 0]] / np.linalg.norm(way, axis=1, keepdims=True)
    before = np.roll(out, 1, 0)
    return f, (out + before) / (1 + (out * before).sum(1))[:, None]


def length_of_wall(points, swell, stations):
    """An open mesh of half a metre of wall: the shape drawn along x, without ends or underside. swell(x) is how much it stands out."""
    _, corners = outline(points)
    pts = np.array(points)[1:-1]  # the first and last are under the ground
    rows = [pts + corners[1:-1] * swell(x) for x in stations]
    for row in rows:
        row[[0, -1], 1] = 0
    n = len(pts)
    verts = np.array([(x, y, z) for x, row in zip(stations, rows) for z, y in row], np.float32)
    faces = np.array([t for r in range(len(rows) - 1) for k in range(n - 1) for a in [r * n + k] for t in ((a, a + 1, a + n + 1), (a, a + n + 1, a + n))], np.int32)
    a, b, c = (verts[faces[:, k]] for k in range(3))
    middle = np.array([0, 0.3, 0])
    return verts, faces if (np.cross(b - a, c - a) * (a - middle) * (0, 1, 1)).sum() > 0 else faces[:, ::-1].copy()


def joined(m):
    """Turns the one side into all four, which share its picture, and brings the post back to the middle."""
    save = m.save

    def saved(path):
        save(path)
        data = path.read_bytes()
        size = struct.unpack("<I", data[12:16])[0]
        doc, blob = json.loads(data[20:20 + size]), bytearray(data[28 + size:])
        side = next(node for node in doc["nodes"] if node["name"] == "Side_E")
        for node in doc["nodes"]:
            node["translation"] = [0, 0, 0]
        for name, (c, s) in {"Side_W": (-1, 0), "Side_S": (0, 1), "Side_N": (0, -1)}.items():
            turn = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], np.float32)  # takes +x to (c, 0, -s)
            if c == 0:
                turn = turn.T
            mesh = json.loads(json.dumps(doc["meshes"][side["mesh"]]))
            mesh["name"] = name
            for primitive in mesh["primitives"]:
                for kind in ("POSITION", "NORMAL", "TANGENT"):
                    old = doc["accessors"][primitive["attributes"][kind]]
                    view = doc["bufferViews"][old["bufferView"]]
                    width = 4 if kind == "TANGENT" else 3
                    rows = np.frombuffer(bytes(blob[view["byteOffset"]:view["byteOffset"] + view["byteLength"]]), np.float32).reshape(-1, width).copy()
                    rows[:, :3] = rows[:, :3] @ turn.T
                    blob.extend(b"\0" * (-len(blob) % 4))
                    doc["bufferViews"].append({**view, "byteOffset": len(blob)})
                    blob.extend(rows.tobytes())
                    new = {**old, "bufferView": len(doc["bufferViews"]) - 1}
                    if kind == "POSITION":
                        new |= {"min": rows.min(0).tolist(), "max": rows.max(0).tolist()}
                    doc["accessors"].append(new)
                    primitive["attributes"][kind] = len(doc["accessors"]) - 1
            doc["meshes"].append(mesh)
            doc["nodes"].append({"name": name, "mesh": len(doc["meshes"]) - 1, "translation": [0, 0, 0]})
            doc["scenes"][0]["nodes"].append(len(doc["nodes"]) - 1)
        blob.extend(b"\0" * (-len(blob) % 4))
        doc["buffers"][0]["byteLength"] = len(blob)
        text = json.dumps(doc, separators=(",", ":")).encode()
        text += b" " * (-len(text) % 4)
        path.write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(blob)) + struct.pack("<I4s", len(text), b"JSON") + text
                         + struct.pack("<I4s", len(blob), b"BIN\0") + blob)
    m.save = saved


@sculpture
def dwarf_wall(m):
    """Dark blocks bound with riveted iron, light in the seams: a post, and half a metre of wall to each side.

    Laid out at half size. The post is made off to one side, so that it throws no shadow on a wall that stands without it."""
    m.scale = 2, 2, 2
    m.reach = 1.3
    m.small = "Main", "Team"
    far = 0.9
    m.bounds = (-0.40, -0.05, -0.20), (0.40, 1.05, far + 0.20)
    d = Siege(m)
    d.steel, d.edge = GUN * 1.5, steel(GUN * 2.1)
    del m.nodes["Body"]
    m.node("Side_E", (0, 0, 0))
    m.node("Post", (0, 0, far))
    joined(m)
    half = [(0.103, -0.10), (0.103, 0.0), (0.103, 0.105), (0.082, 0.140), (0.082, 0.590), (0.101, 0.612), (0.101, 0.682), (0.088, 0.700)]
    whole = half + [(-z, y) for z, y in half[::-1]]
    body, _ = outline(whole)
    strap = lambda x: step(0.0270, 0.0250, (((x + 0.125) % 0.25) - 0.125).abs())  # iron over every joint of the pieces, so that none shows
    stations = (0.0, 0.0250, 0.0270, 0.2230, 0.2250, 0.25)
    flat = lambda p: body(p) - 0.006 * strap(p[:, 0])
    band = lambda p: step(0.030, 0.028, (p[:, 1] - 0.475).abs())
    iron = lambda p: torch.maximum(strap(p[:, 0]), band(p))

    def seams(p):
        """Distance to the nearest gap between blocks: two courses under the band, one above, with the gaps staggered."""
        x, y = p[:, 0] % 0.25, p[:, 1]
        level = torch.stack([(y - 0.290).abs(), (y - 0.140).abs() + 0.004], 1).amin(1)
        upright = torch.where(y < 0.140, (x - 0.125).abs(), torch.where(y < 0.290, (x - 0.090).abs(), torch.where(y < 0.445, (x - 0.165).abs(), (x - 0.110).abs())))
        return torch.minimum(level, torch.where(y < 0.590, upright, (x - 0.125).abs()))

    def nails(p):
        x = ((p[:, 0] + 0.125) % 0.25) - 0.125
        upright = length(torch.stack([x, (p[:, 1] % 0.070) - 0.035], 1))
        return step(0.0085, 0.0055, upright) * strap(p[:, 0])

    def paint(c):
        gap = seams(c.p)
        hewn(c, SLATE * 1.10)
        c.albedo = c.albedo * (0.86 + 0.28 * torch.sin(torch.floor(c.p[:, 1] / 0.149) * 2.1 + torch.floor((c.p[:, 0] % 0.25) / 0.125) * 1.7).abs())[:, None]
        c.albedo = mix(c.albedo, SLATE * 0.7 + 0.33, step(0.014, 0.008, gap) * 0.35)
        c.albedo = c.albedo * (1 - 0.75 * step(0.008, 0.005, gap))[:, None]
        over(c, step(0.0065, 0.0045, gap) * (c.p[:, 1] > 0.150) * (c.p[:, 1] < 0.445), shine, hexa("2f93f5"), 0.85)
        over(c, iron(c.p), steel(GUN * 1.5))
        over(c, band(c.p) * (1 - strap(c.p[:, 0])) * step(0.018, 0.016, (c.p[:, 1] - 0.475).abs()), lambda v: icy(v, signs(v.p[:, 0], v.p[:, 1] - 0.475, 0.050)))
        over(c, nails(c.p), steel(GUN * 2.6))
    relief = lambda p: 0.003 * noise(p, 26, 3) * (1 - iron(p)) - 0.006 * step(0.009, 0.005, seams(p)) * (1 - iron(p)) + 0.005 * band(p) * (1 - strap(p[:, 0])) + 0.006 * nails(p)
    m.part("Side_E", "Main", flat, paint, 0, relief, sheet=lambda: length_of_wall(whole, lambda x: 0.006 if x < 0.026 or x > 0.224 else 0.0, stations))
    ridge = [(0.050, 0.600), (0.050, 0.690), (0.050, 0.716), (0.040, 0.725), (-0.040, 0.725), (-0.050, 0.716), (-0.050, 0.690), (-0.050, 0.600)]
    top, _ = outline(ridge)
    m.part("Side_E", "Team", top, lambda c: weathered(c, TEAM * 0.9, 0.7, "9aa0a6"), 0, density=0.8, sheet=lambda: ridge_mesh(ridge))
    # The post
    k = lambda y, **turns: at(0, y, far, **turns)
    d.rock(k(0.085), (0.155, 0.085, 0.155), 0.030, (0.06, 0.06), 90, SLATE * 1.1, "Post")
    d.rock(k(0.450), (0.130, 0.300, 0.130), 0.034, (0.02, 0.02), 110, SLATE * 1.1, "Post")
    for y in (0.215, 0.690):
        d.slab("Post", k(y), (0.140, 0.026, 0.140), 0.034, tris=90, trim=0.007, studs=0.0055)
    for turn in (0, 90, 180, 270):
        d.runes("Post", lambda p, t=turn: turned(turned(turned(p, (0, 0.450, far), ry=t), (0.128, 0, 0)), (0, 0, 0), rx=90), 0.036, 0.170, 0.085, 40)
    m.part("Post", "Main", lambda p: block(p - T(0, 0.735, far), (0.122, 0.024, 0.122), 0.030), lambda c: shine(c, hexa("2f93f5"), 0.9), 50)
    d.rock(k(0.790), (0.154, 0.036, 0.154), 0.030, tris=80, colour=SLATE * 1.2, node="Post")
    m.part("Post", "Team", lambda p: block(p - T(0, 0.853, far), (0.120, 0.034, 0.120), 0.022, (0.9, 0.9)), lambda c: weathered(c, TEAM * 0.9, 0.8, "9aa0a6"), 80)
    d.slab("Post", k(0.915), (0.052, 0.035, 0.052), 0.016, (0.5, 0.5), tris=60, trim=0.006, studs=0)


def ridge_mesh(points):
    verts, faces = length_of_wall(points, lambda x: 0.0, (0.0, 0.25))
    verts[:, 1] = np.where(verts[:, 1] == 0, 0.690, verts[:, 1])
    return verts, faces
