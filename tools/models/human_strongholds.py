"""The human base of the concept picture: halls with pale bevelled frames over dark walls, amber gates, navy banners and
thin aerials. Laid out about 0.94 wide; m.scale makes them full size."""
from math import cos, pi, sin

import numpy as np
import torch

from .human_vanguard import BLUE, GOLD, GUN, PLATE, TEAM, UNDER, at, slats
from .human_warband import AMBER, BLACK, FIRE, Trooper, wings
from .sculpt import (T, along, block, bump, cylinder, ellipsoid, hanging, hexa, length, metal, mix, noise, over, sculpture, shine, smax, smin, spline, step,
                     tubes, turned, weathered)

GREY, WALL, YELLOW, STEEL, ICE = (hexa(c) for c in ("a9acb0", "33373f", "d9971f", "6d747e", "3f9cff"))


def wires(paths, sides=6):
    """A ready mesh of thin rods: too thin to carve out of a grid."""
    def sheet():
        verts, faces = [], []
        for path in paths:
            pts, base = np.array([p[:3] for p in path], float), len(verts)
            way = np.gradient(pts, axis=0)
            way /= np.linalg.norm(way, axis=1, keepdims=True)
            up = np.array([0.0, 1, 0]) if abs(way[0][1]) < 0.8 else np.array([1.0, 0, 0])
            for p, w, r in zip(pts, way, [q[3] for q in path]):
                a = np.cross(w, up)
                a /= np.linalg.norm(a)
                b = np.cross(w, a)
                up = -np.cross(w, a) if np.dot(-b, up) > 0 else b
                verts += [p + r * (a * cos(t) + b * sin(t)) for t in (2 * pi * k / sides for k in range(sides))]
            for n in range(len(path) - 1):
                for k in range(sides):
                    i, j = base + n * sides + k, base + n * sides + (k + 1) % sides
                    faces += [(i, j, j + sides), (i, j + sides, i + sides)]
            for start, flip in ((base, 1), (base + (len(path) - 1) * sides, -1)):
                faces += [(start, start + k + 1, start + k)[::flip] for k in range(1, sides - 1)]
        verts, faces = np.array(verts, np.float32), np.array(faces, np.int32)
        a, b, c = (verts[faces[:, k]] for k in range(3))
        first = faces[:len(paths[0][:-1]) * sides * 2]  # which way round the first rod came out
        p, q, r = (verts[first[:, k]] for k in range(3))
        middle = np.repeat(np.array([[(np.array(u[:3]) + np.array(v[:3])) / 2] * (sides * 2) for u, v in zip(paths[0], paths[0][1:])]).reshape(-1, 3), 1, 0)
        out = (np.cross(q - p, r - p) * ((p + q + r) / 3 - middle)).sum()
        return verts, faces if out > 0 else faces[:, ::-1].copy()
    return sheet


class Works(Trooper):
    def __init__(self, m, scale, half):
        super().__init__(m)
        m.scale = scale, scale, scale
        m.reach = 1.2
        self.half = half

    # --- what stands on the ground

    def ground(self, high=0.040, corner=0.12, road=0.14, kerb=0.036):
        """Dark paving with worn plates, a pale road up to the gate and a kerb in the team's colour, open at the road."""
        h = self.half
        eight = lambda p: (p[:, 0].abs() + p[:, 2].abs() - 2 * h + corner) * 0.7071

        def lines(p):
            u, v = p[:, 0] / 0.155 % 1 - 0.5, (p[:, 2] / 0.155 + 0.5 * torch.floor(p[:, 0] / 0.155)) % 1 - 0.5
            return torch.maximum(bump(u.abs() - 0.5, 0.030), bump(v.abs() - 0.5, 0.030))

        def paint(c):
            weathered(c, hexa("565a61") * (0.80 + 0.4 * noise(c.p, 5, 3))[:, None], 1.0)
            if road:
                way = step(road, road - 0.004, c.p[:, 2].abs()) * (c.p[:, 0] > 0.10)
                over(c, way, weathered, GREY * 0.85, 0.9)
                over(c, bump(c.p[:, 2].abs() - road + 0.014, 0.005) * way, weathered, YELLOW, 0.8)
            c.albedo = c.albedo * (1 - 0.55 * lines(c.p) * (c.n[:, 1] > 0.7))[:, None]
        self.m.part("Body", "Main", lambda p: smax(block(p - T(0, high / 2, 0), (h, high / 2, h), 0.012), eight(p), 0.004), paint, 130, lambda p: -0.003 * lines(p))
        edge = lambda p: torch.maximum(torch.maximum(p[:, 0].abs(), p[:, 2].abs()) - h, eight(p))
        gate = lambda p: torch.minimum(p[:, 0], road + 0.012 - p[:, 2].abs()) if road else p[:, 0] * 0 - 1
        self.m.part("Body", "Team", lambda p: smax(torch.stack([edge(p) + 0.004, -kerb - 0.004 - edge(p), gate(p)], 1).amax(1), (p[:, 1] - high).abs() - 0.009, 0.003),
                    lambda c: weathered(c, TEAM, 0.7), 150)

    def hall(self, place, half, bevel=0.09, ribs="z", rib=0.045, door=None, lamp=None, colour=GREY, tris=170, node="Body", middle=0, base=0.03):
        """A block with its upper edges cut off: pale frames at its ends, a pale roof and foot, dark walls between them.

        Stands on y = 0 of its place. ribs is the axis the frames are lined up on, middle how many stand in between,
        door a lit gate in the +x face as (half width, height, z), and lamp a row of windows as (y, half height, colour)."""
        hx, high, hz = half
        axis = 0 if ribs == "x" else 2
        end = (hx, 0, hz)[axis]
        stands = [end * 2 * (k + 1) / (middle + 1) - end for k in range(middle)]

        def outer(q):
            x, y, z = q[:, 0].abs(), q[:, 1], q[:, 2].abs()
            faces = [x - hx, z - hz, y - high, -y, (x + y - hx - high + bevel) * 0.7071, (z + y - hz - high + bevel) * 0.7071, (x + z - hx - hz + bevel * 0.35) * 0.7071]
            out = faces[0]
            for f in faces[1:]:
                out = smax(out, f, 0.005)
            return out

        def bay(q):  # above 0 where the walls lie back
            a = q[:, axis]
            near = torch.stack([end - rib - a.abs()] + [(a - s).abs() - rib * 0.6 for s in stands], 1).amin(1)
            return torch.stack([near, high - bevel * 0.80 - q[:, 1], q[:, 1] - base], 1).amin(1)

        def hole(q):
            wide, tall, z = door
            w = (q[:, 2] - z).abs()
            return torch.stack([w - wide, q[:, 1] - tall, (w + q[:, 1] - wide - tall + 0.035) * 0.7071, hx - 0.13 - q[:, 0]], 1).amax(1)
        carve = (lambda d, q: smax(d, -hole(q), 0.003)) if door else (lambda d, q: d)
        seams = lambda q: torch.maximum(bump((q[:, 2 - axis] / 0.115) % 1 - 0.5, 0.035), bump(q[:, axis].abs() - end + rib + 0.05, 0.004))
        self.m.part(node, "Main", lambda p: carve(smax(outer(place(p)), bay(place(p)), 0.004), place(p)), self._frame(place, colour, seams, high), tris, lambda p: -0.004 * seams(place(p)), 120)

        def windows(q):
            if not lamp:
                return q[:, 0] * 0
            y, tall, _ = lamp
            along_ = q[:, axis] if axis == 2 else q[:, 0]
            row = step(tall, tall - 0.003, (q[:, 1] - y).abs())
            other = q[:, 2 - axis]
            return row * step(-0.2, 0.0, torch.sin(along_ * 58) + 0.35 * torch.sin(other * 58)) * (bay(q) > 0.012)

        def wall(c):
            q = place(c.p)
            weathered(c, WALL, 0.7)
            c.albedo = c.albedo * (1 - 0.45 * slats(q[:, axis], 0.036))[:, None]
            over(c, step(0.012, 0.009, (q[:, 1] - high + bevel * 0.80 + 0.024).abs()) * (torch.sin(q[:, axis] * 31 + 2) > 0.3), weathered, YELLOW, 0.8)
            if lamp:
                over(c, windows(q), shine, lamp[2])
            if door:
                inside = step(0.004, 0.0, hole(q))
                back = step(hx - 0.120, hx - 0.128, q[:, 0])
                glow = 0.38 + 0.35 * step(door[1], 0.02, q[:, 1]) + 0.25 * bump(torch.sin(q[:, 2] * 46), 0.35) * back - 0.25 * slats(q[:, 1], 0.045) * back
                over(c, inside, shine, AMBER)
                c.glow = mix(c.glow, mix(hexa("c8620c").expand(len(c.p), 3), hexa("ffd27a").expand(len(c.p), 3), glow.clamp(0, 1)) * glow.clamp(0.1, 1)[:, None], inside)
        self.m.part(node, "Main", lambda p: carve(outer(place(p)) + 0.016, place(p)), wall, round(tris * 0.8), lambda p: -0.004 * slats(place(p)[:, axis], 0.036) * (bay(place(p)) > 0) - 0.004 * windows(place(p)), 120)

    def _frame(self, place, colour, seams, high):
        def paint(c):
            q = place(c.p)
            weathered(c, colour * (0.90 + 0.25 * step(0.3 * high, high, q[:, 1]))[:, None], 0.8)
            c.albedo = c.albedo * (1 - 0.55 * seams(q))[:, None]
            c.albedo = mix(c.albedo, hexa("eceef0").expand(len(c.p), 3), step(0.25, 0.8, c.edge) * 0.5)
        return paint

    def lid(self, place, half, tris=60, node="Body", **more):
        """A panel of the team's colour let into a roof or wall."""
        self.slab(node, place, half, 0.018, tris=tris, team=True, **more)

    def banner(self, place, wide, long, node="Body"):
        """A pennant on a wall, facing x of its place and hanging down from it, with the winged arrow."""
        cut = lambda q: torch.stack([q[:, 2].abs() - wide, q[:, 1], (-q[:, 1] + 0.7 * q[:, 2].abs() - long) * 0.82], 1).amax(1)

        def paint(c):
            q = place(c.p)
            weathered(c, TEAM, 0.35)
            c.albedo = c.albedo * (0.82 + 0.30 * noise(c.p, 9, 2) - 0.35 * step(-0.010, -0.007, cut(q)))[:, None]
        self.m.part(node, "Team", lambda p: smax(cut(place(p)), place(p)[:, 0].abs() - 0.008, 0.002), paint, 60)
        sign = lambda q: wings(torch.stack([q[:, 1] + long * 0.42, q[:, 2]], 1), wide * 0.92)
        self.m.part(node, "Main", lambda p: smax((place(p)[:, 0] - 0.009).abs() - 0.005, sign(place(p)), 0.001), lambda c: weathered(c, hexa("f0f3f6"), 0.2), 130, None, 170, 1.4)
        self.slab(node, lambda p: place(p) - T(0.002, 0.004, 0), (0.014, 0.010, wide + 0.014), 0.004, colour=STEEL, tris=30, groove=0)

    def aerials(self, spots, node="Body"):
        """Thin masts, each (x, z, foot, tip), on little sockets."""
        paths = []
        for x, z, low, high in spots:
            paths.append([(x, low, z, 0.013), (x, low + 0.045, z, 0.012), (x, low + 0.050, z, 0.0065), (x, low + (high - low) * 0.6, z, 0.0055), (x, high, z, 0.002)])
        self.m.part(node, "Main", tubes(paths, 0.001), lambda c: metal(c, STEEL * 0.9, 0.7, 0.5), 0, sheet=wires(paths))

    def crate(self, x, z, yaw=0, size=1.0, y=0.040):
        s = size
        place = at(x, y + 0.036 * s, z, ry=yaw)
        self.slab("Body", place, (0.056 * s, 0.036 * s, 0.038 * s), 0.012, colour=hexa("4a4e55"), tris=60,
                  light=lambda q: step(0.005, 0.003, (q[:, 1] + 0.004).abs()) * step(0.022 * s, 0.018 * s, q[:, 0].abs()) * (q[:, 2].abs() > 0.02))
        self.slab("Body", lambda p: place(p) - T(0, 0.028 * s, 0), (0.060 * s, 0.009 * s, 0.042 * s), 0.008, colour=YELLOW * 0.9, tris=40, groove=0)

    def silo(self, x, z, low, high, r, node="Body", tris=190):
        """A round tank with a shoulder, a dark window band and a cap."""
        rim = lambda p: length(p[:, [0, 2]] - T(x, z))
        band = lambda p: step(0.055, 0.050, (p[:, 1] - high + r * 1.35).abs())

        def shape(p):
            d = smax(rim(p) - r, (p[:, 1] - (low + high) / 2).abs() - (high - low) / 2, r * 0.35)
            return torch.minimum(d, smax(rim(p) - r * 0.45, (p[:, 1] - high).abs() - 0.022, 0.006))

        def paint(c):
            weathered(c, GREY, 0.8)
            a = torch.atan2(c.p[:, 2] - z, c.p[:, 0] - x)
            over(c, band(c.p) * step(-0.4, -0.2, torch.sin(a * 6)), weathered, WALL, 0.6)
            over(c, step(0.010, 0.007, (c.p[:, 1] - high + r * 1.35 + 0.085).abs()), weathered, YELLOW, 0.7)
            c.albedo = c.albedo * (1 - 0.5 * bump(torch.sin(a * 6 + 0.8), 0.10))[:, None]
        self.m.part(node, "Main", shape, paint, tris, lambda p: -0.006 * band(p))

    def ramp(self, x, wide, high=0.030, run=0.10, z=0.0):
        """A pale ramp up to a gate at x."""
        def shape(p):
            q = p - T(x, 0.038, z)
            return smax(torch.stack([q[:, 2].abs() - wide, -q[:, 0], q[:, 0] - run, -q[:, 1]], 1).amax(1), (q[:, 1] + high * q[:, 0] / run - high) * 0.95, 0.003)
        self.m.part("Body", "Main", shape, lambda c: (weathered(c, GREY * 0.95, 0.9), over(c, bump((c.p[:, 2] - z).abs() - wide + 0.014, 0.006), weathered, YELLOW, 0.8)), 50, lambda p: -0.002 * slats(p[:, 0], 0.03))

    def screen(self, place, high, wide, colour=ICE, node="Body"):
        """A small lit screen in a steel frame, facing x."""
        self.slab(node, place, (0.012, high, wide), 0.010, colour=GUN, tris=44, groove=0)
        self.m.part(node, "Main", lambda p: block(place(p) - T(0.010, 0, 0), (0.005, high - 0.010, wide - 0.010), 0.003),
                    lambda c: (shine(c, colour), setattr(c, "glow", c.glow * (0.45 + 0.55 * slats(place(c.p)[:, 1], 0.016))[:, None])), 24)


@sculpture
def human_command_nexus(m):
    """A stepped fortress with a crown of thin spires, blue light running up them."""
    k = Works(m, 4.0, 0.475)
    k.ground(0.040, 0.14, 0.11)
    for sx in (1, -1):  # low corner blocks
        for sz in (1, -1):
            k.hall(at(sx * 0.265, 0.035, sz * 0.285), (0.150, 0.205, 0.140), 0.055, "x" if sx > 0 else "z", 0.040, lamp=(0.095, 0.036, ICE if sz > 0 else AMBER), tris=140)
            k.lid(at(sx * 0.265, 0.243, sz * 0.285), (0.090, 0.006, 0.050))
            k.hall(at(sx * 0.400, 0.035, sz * 0.410), (0.036, 0.150, 0.036), 0.020, "z", 0.014, tris=80)
        k.crate(sx * 0.10, 0.425, 20, 0.7)
    for s in (1, -1):
        k.hall(at(-0.02, 0.035, s * 0.260), (0.090, 0.255, 0.120), 0.050, "x", 0.030, lamp=(0.13, 0.030, AMBER), tris=120)
    # Upper steps
    k.hall(at(-0.030, 0.035, 0), (0.270, 0.330, 0.235), 0.080, "x", 0.050, middle=1, lamp=(0.255, 0.014, ICE), tris=170)
    k.hall(at(-0.045, 0.350, 0), (0.185, 0.105, 0.170), 0.060, "z", 0.045, lamp=(0.045, 0.014, AMBER), tris=140)
    # The gatehouse with its banner over the door
    k.hall(at(0.265, 0.035, 0), (0.130, 0.330, 0.125), 0.050, "z", 0.045, door=(0.055, 0.105, 0), tris=190)
    k.banner(at(0.398, 0.318, 0), 0.066, 0.140)
    k.ramp(0.392, 0.085, 0.022, 0.078)
    # The spires: round shafts, the tallest in the middle
    def spire(x, z, r, low, high, lit_from=0.0):
        rim = lambda p: length(p[:, [0, 2]] - T(x, z))
        taper = lambda p: r * (1 - 0.30 * ((p[:, 1] - low) / (high - low)).clamp(0, 1)) * (1 - 0.8 * step(high - 0.10, high, p[:, 1]))
        turn = lambda p: torch.atan2(p[:, 2] - z, p[:, 0] - x)
        light = lambda p: step(0.30, 0.22, (((turn(p) / (2 * pi / 3)) % 1) - 0.5).abs() * 2 * 1.0) * step(low + 0.06 + lit_from, low + 0.065 + lit_from, p[:, 1]) * step(low + 0.72 * (high - low), low + 0.71 * (high - low), p[:, 1])

        def paint(c):
            weathered(c, GREY * 0.95, 0.6)
            over(c, slats(c.p[:, 1], 0.075) * step(0.8, 1.0, slats(c.p[:, 1], 0.075)), weathered, STEEL, 0.6)
            over(c, light(c.p), shine, ICE)
            c.glow = c.glow * (0.75 + 0.45 * noise(c.p * T(1, 0.4, 1), 22, 2))[:, None]
        m.part("Body", "Main", lambda p: smax(rim(p) - taper(p), (p[:, 1] - (low + high) / 2).abs() - (high - low) / 2, 0.006), paint, 130, lambda p: -0.006 * light(p), 130, 1.2)
    for n, (x, z, r, low, high) in enumerate(((0.020, 0.052, 0.046, 0.43, 1.010), (-0.020, -0.050, 0.046, 0.43, 0.960), (-0.100, 0.020, 0.040, 0.43, 0.880), (0.095, -0.020, 0.036, 0.43, 0.800),
                                             (0.055, 0.130, 0.032, 0.36, 0.700), (0.050, -0.130, 0.032, 0.36, 0.680), (-0.110, 0.125, 0.032, 0.36, 0.660), (-0.115, -0.115, 0.032, 0.36, 0.700))):
        spire(x, z, r, low, high, 0.02 * (n % 3))
        k.slab("Body", at(x, low + 0.020, z), (r + 0.014, 0.036, r + 0.014), 0.022, (0.2, 0.2), colour=GUN, tris=50)
    k.aerials([(0.075, 0.075, 0.45, 0.900), (-0.070, -0.090, 0.45, 0.860), (-0.060, 0.090, 0.45, 0.820), (0.100, 0.060, 0.45, 0.760), (0.095, -0.080, 0.45, 0.780),
               (0.400, 0.410, 0.18, 0.480), (0.400, -0.410, 0.18, 0.440), (-0.400, 0.410, 0.18, 0.520), (-0.400, -0.410, 0.18, 0.460), (-0.265, 0.285, 0.23, 0.500)])
    for s in (1, -1):
        k.lid(at(0.110, 0.366, s * 0.150), (0.060, 0.006, 0.050))
        k.screen(at(0.418, 0.110, s * 0.285), 0.036, 0.040)


def garrison(k, half, high, gate, wide, bevel=0.11, tilt=0.0):
    """The long hall three of the buildings share: end wings, and a taller gate block between two banners."""
    k.hall(at(-0.120, 0.035, 0), (half, high, 0.420), bevel, "z", 0.055, middle=1, lamp=(0.105, 0.030, AMBER), tris=210)
    k.hall(at(0.010, 0.035, gate), (half + 0.030, high + 0.055, wide + 0.105), bevel * 0.85, "z", 0.075, door=(wide, high * 0.60, gate * 0), tris=230)
    front = 0.010 + half + 0.030
    for s in (1, -1):
        k.banner(at(front + 0.010, high * 0.86, gate + s * (wide + 0.066)), 0.034, high * 0.42)
    k.screen(at(front + 0.004, high * 0.70 + 0.035, gate), 0.012, wide * 0.45)
    k.ramp(front - 0.004, wide, 0.012, 0.46 - front)
    return front


@sculpture
def human_war_academy(m):
    """A broad barracks: one lit gate between two banners, blocky towers on the roof."""
    k = Works(m, 3.0, 0.4667)
    k.ground(road=0.16, kerb=0.040)
    front = garrison(k, 0.250, 0.315, 0.075, 0.130)
    k.hall(at(0.140, 0.035, -0.310), (0.130, 0.230, 0.095), 0.060, "z", 0.030, door=(0.034, 0.100, 0), tris=150)  # a porch with its own door
    k.lid(at(0.080, 0.396, 0.075), (0.130, 0.008, 0.120))
    k.lid(at(-0.230, 0.352, 0.230), (0.090, 0.007, 0.110))
    k.hall(at(-0.120, 0.330, -0.250), (0.105, 0.150, 0.095), 0.040, "z", 0.030, lamp=(0.075, 0.030, ICE), tris=130)
    k.lid(at(-0.120, 0.483, -0.250), (0.060, 0.007, 0.055))
    k.hall(at(-0.200, 0.370, 0.115), (0.090, 0.200, 0.100), 0.040, "x", 0.030, lamp=(0.100, 0.034, ICE), tris=130)
    k.hall(at(-0.115, 0.380, 0.185), (0.065, 0.110, 0.065), 0.026, "z", 0.022, lamp=(0.050, 0.020, AMBER), tris=100)
    k.hall(at(-0.200, 0.565, 0.115), (0.105, 0.040, 0.115), 0.030, "z", 0.120, tris=80)
    k.aerials([(-0.060, -0.200, 0.46, 0.760), (-0.180, -0.300, 0.46, 0.640), (-0.250, 0.160, 0.59, 0.800), (-0.300, -0.050, 0.34, 0.560), (-0.360, 0.360, 0.24, 0.470)])
    for x, z, yaw, size in ((0.385, -0.190, 12, 1.15), (0.395, 0.330, -8, 1.15), (0.300, 0.400, 80, 0.8), (0.390, -0.360, 40, 0.8), (-0.410, 0.340, 90, 0.8)):
        k.crate(x, z, yaw, size)


@sculpture
def human_ballistics_foundry(m):
    """A long low factory with sloping ends, a lit gate, and machinery in steps on its roof."""
    k = Works(m, 3.0, 0.4667)
    k.ground(road=0.17, kerb=0.054)
    garrison(k, 0.235, 0.255, 0.060, 0.150, 0.095)
    for s in (1, -1):  # sloping end walls
        k.slab("Body", at(-0.100, 0.130, s * 0.396, rx=-s * 24), (0.215, 0.115, 0.024), 0.030, colour=GREY, tris=70)
        k.slab("Body", at(-0.100, 0.062, s * 0.448), (0.230, 0.022, 0.014), 0.010, colour=YELLOW, tris=40)
    k.hall(at(0.115, 0.035, -0.320), (0.120, 0.190, 0.085), 0.050, "z", 0.026, door=(0.036, 0.090, 0), tris=140)
    k.lid(at(0.060, 0.336, 0.060), (0.160, 0.008, 0.170))
    k.lid(at(-0.120, 0.293, -0.320), (0.170, 0.007, 0.045))
    k.lid(at(-0.060, 0.293, 0.330), (0.050, 0.007, 0.060))
    # Machinery, higher towards one corner
    k.hall(at(-0.110, 0.300, -0.200), (0.090, 0.075, 0.085), 0.028, "z", 0.026, lamp=(0.036, 0.015, AMBER), tris=100)
    k.hall(at(-0.200, 0.290, 0.290), (0.110, 0.150, 0.100), 0.040, "z", 0.030, lamp=(0.070, 0.024, AMBER), tris=130)
    k.hall(at(-0.230, 0.290, 0.130), (0.100, 0.230, 0.070), 0.036, "x", 0.026, lamp=(0.140, 0.036, ICE), tris=130)
    k.silo(-0.210, 0.210, 0.40, 0.740, 0.062)
    k.silo(-0.300, 0.300, 0.36, 0.600, 0.046, tris=140)
    for z, y in ((0.02, 0.36), (-0.05, 0.33)):
        k.slab("Body", at(-0.260, y, z), (0.090, 0.050, 0.030), 0.018, colour=GUN, tris=50, inset=lambda q: slats(q[:, 0], 0.03) * (q[:, 1] > 0.02))
    pipe = tubes([spline([(-0.150, 0.36, -0.12, 0.018), (-0.150, 0.42, -0.04, 0.018), (-0.180, 0.44, 0.06, 0.018)], 4)], 0.004)
    m.part("Body", "Main", pipe, lambda c: weathered(c, YELLOW, 0.8), 70)
    k.aerials([(-0.210, 0.210, 0.74, 0.940), (-0.150, 0.330, 0.43, 0.760), (-0.140, 0.270, 0.43, 0.660), (-0.250, 0.350, 0.43, 0.700), (-0.110, -0.200, 0.37, 0.620), (-0.060, -0.250, 0.37, 0.520), (-0.150, -0.260, 0.37, 0.480), (-0.300, -0.350, 0.25, 0.460)])
    for x, z, yaw, size in ((0.385, -0.215, 6, 1.15), (0.375, 0.360, -14, 1.1), (0.250, 0.400, 85, 0.8), (0.395, -0.360, 50, 0.8), (-0.410, -0.320, 90, 0.8)):
        k.crate(x, z, yaw, size)


@sculpture
def human_armored_operations_center(m):
    """A thick-walled bunker: the emblem on the slope over its gate, three silos behind it."""
    k = Works(m, 3.0, 0.4667)
    k.ground(road=0.16, kerb=0.026)
    k.hall(at(-0.120, 0.035, -0.020), (0.290, 0.265, 0.410), 0.150, "z", 0.070, middle=1, lamp=(0.080, 0.028, AMBER), tris=220)
    # Gate block with a long slope above the gate
    k.hall(at(0.030, 0.035, 0.080), (0.290, 0.350, 0.235), 0.150, "z", 0.080, door=(0.145, 0.170, 0), tris=240)
    slope = at(0.262, 0.318, 0.080, rz=-45)
    k.lid(slope, (0.074, 0.010, 0.140))
    sign = lambda q: wings(torch.stack([-q[:, 0], q[:, 2]], 1), 0.075)
    m.part("Body", "Main", lambda p: smax((slope(p)[:, 1] - 0.012).abs() - 0.006, sign(slope(p)), 0.001), lambda c: weathered(c, hexa("f0f3f6"), 0.2), 150, None, 170, 1.3)
    k.screen(at(0.322, 0.232, 0.080), 0.012, 0.060)
    for s in (1, -1):
        k.banner(at(0.330, 0.215, 0.080 + s * 0.192), 0.026, 0.110)
    k.ramp(0.316, 0.145, 0.012, 0.145, 0.080)
    k.hall(at(0.125, 0.035, -0.310), (0.150, 0.185, 0.090), 0.085, "z", 0.030, door=(0.036, 0.095, 0), tris=150)
    # Tower block on the roof
    k.hall(at(-0.080, 0.285, -0.250), (0.120, 0.085, 0.115), 0.035, "x", 0.030, lamp=(0.040, 0.016, AMBER), tris=110)
    k.hall(at(-0.110, 0.360, -0.230), (0.085, 0.140, 0.085), 0.034, "z", 0.026, lamp=(0.070, 0.030, ICE), tris=120)
    k.lid(at(-0.110, 0.503, -0.230), (0.056, 0.008, 0.056))
    k.lid(at(-0.030, 0.388, 0.080), (0.110, 0.008, 0.120))
    # Silos
    k.hall(at(-0.330, 0.035, 0.250), (0.115, 0.330, 0.165), 0.040, "x", 0.040, lamp=(0.150, 0.030, ICE), tris=130)
    for x, z, y, r in ((-0.345, 0.250, 0.700, 0.072), (-0.300, 0.130, 0.620, 0.058), (-0.300, 0.365, 0.600, 0.056), (-0.400, 0.150, 0.560, 0.048)):
        k.silo(x, z, 0.30, y, r, tris=160)
    k.aerials([(-0.110, -0.230, 0.50, 0.740), (-0.030, -0.320, 0.36, 0.560), (-0.300, -0.350, 0.22, 0.480)])
    for x, z, yaw, size in ((0.390, -0.210, 8, 1.1), (0.390, 0.365, -10, 1.1), (0.200, 0.405, 85, 0.8), (0.400, -0.350, 40, 0.75), (-0.410, -0.300, 90, 0.8)):
        k.crate(x, z, yaw, size)


@sculpture
def human_military_research_complex(m):
    """A round laboratory under half a ball of glass with an atom of light inside."""
    k = Works(m, 3.0, 0.4667)
    k.ground(road=0.12, kerb=0.018)
    turn = lambda p: torch.atan2(p[:, 2], p[:, 0])
    rim = lambda p: length(p[:, [0, 2]])
    # Round body in two rings
    def ring(low, high, r, windows, colour=GREY, ribs=16, tris=260):
        rib = lambda p: step(0.80, 0.90, torch.cos(turn(p) * ribs))
        lamp = lambda p: step(0.014, 0.011, (p[:, 1] - windows).abs()) * (1 - rib(p)) * step(0.0, 0.2, torch.cos(turn(p) * ribs + pi) + 0.6)

        def paint(c):
            wall = (1 - rib(c.p)) * step(high - 0.040, high - 0.044, c.p[:, 1]) * (rim(c.p) > r - 0.02)
            weathered(c, colour, 0.8)
            over(c, wall, weathered, WALL, 0.7)
            over(c, lamp(c.p) * wall, shine, ICE)
        m.part("Body", "Main", lambda p: smax(rim(p) - r, (p[:, 1] - (low + high) / 2).abs() - (high - low) / 2, 0.012), paint, tris, lambda p: 0.012 * torch.maximum(rib(p), step(high - 0.044, high - 0.040, p[:, 1])), 130)
    ring(0.035, 0.255, 0.330, 0.150, ribs=14)
    ring(0.250, 0.320, 0.285, 0.283, GREY * 1.08, 20, 220)
    m.part("Body", "Team", lambda p: smax(smax(rim(p) - 0.322, 0.293 - rim(p), 0.003), (p[:, 1] - 0.258).abs() - 0.010, 0.003), lambda c: weathered(c, TEAM, 0.6), 200)
    # Glowing floor, the atom, and its orbits
    m.part("Body", "Main", lambda p: smax(rim(p) - 0.262, (p[:, 1] - 0.318).abs() - 0.008, 0.002), lambda c: (shine(c, ICE), setattr(c, "glow", mix(hexa("1450b0").expand(len(c.p), 3), hexa("8fd8ff").expand(len(c.p), 3), (step(0.26, 0.05, rim(c.p)) * 0.6 + 0.5 * bump(torch.sin(rim(c.p) * 75), 0.25)).clamp(0, 1)))), 110)
    middle = T(0, 0.445, 0)

    def atom(c):
        d = c.p - middle
        lat, lon = torch.asin((d[:, 1] / length(d)).clamp(-1, 1)), turn(d)
        net = torch.maximum(bump((lon * 8 / (2 * pi)) % 1 - 0.5, 0.045), bump((lat * 8 / pi) % 1 - 0.5, 0.050))
        shine(c, ICE)
        c.glow = mix((hexa("1f7ff0") * (0.55 + 0.45 * noise(c.p, 14, 2))[:, None]), hexa("dff6ff").expand(len(c.p), 3), net)
    m.part("Body", "Main", lambda p: length(p - middle) - 0.088, atom, 200, None, 130, 1.5)
    orbits = []
    for tilt, yaw in ((12, 0), (62, 40), (-58, 80)):
        way = [(0.205 * cos(2 * pi * n / 28), 0.0, 0.205 * sin(2 * pi * n / 28)) for n in range(29)]
        spun = turned(torch.tensor(way, dtype=torch.float32), (0, 0, 0), rx=tilt, ry=yaw)
        # keep them inside the glass and over the floor
        orbits.append([(x, max(0.345, 0.445 + y * 0.72), z, 0.0045) for x, y, z in spun.tolist()])
    m.part("Body", "Main", tubes(orbits, 0.001), lambda c: shine(c, hexa("8fd8ff")), 0, sheet=wires(orbits, 4))
    # The glass itself, told by its rim, its ribs and the light along them
    glass, cage = 0.268, []
    for n in range(10):
        a = 2 * pi * n / 10
        cage.append([(glass * cos(t) * cos(a), 0.322 + glass * sin(t), glass * cos(t) * sin(a), 0.0048) for t in (pi / 2 * j / 9 for j in range(10))])
    for t in (0.42, 0.90):
        cage.append([(glass * cos(t) * cos(2 * pi * j / 30), 0.322 + glass * sin(t), glass * cos(t) * sin(2 * pi * j / 30), 0.0040) for j in range(31)])
    m.part("Body", "Main", tubes(cage, 0.001), lambda c: (shine(c, hexa("5db4ff")), setattr(c, "glow", mix(hexa("2a7fe0").expand(len(c.p), 3), hexa("c8ecff").expand(len(c.p), 3), step(0.35, 0.58, c.p[:, 1])) * 0.9)), 0, sheet=wires(cage, 4))
    m.part("Body", "Main", lambda p: smax((rim(p) - glass).abs() - 0.012, (p[:, 1] - 0.328).abs() - 0.013, 0.004), lambda c: weathered(c, STEEL, 0.6), 200, None, 130)
    # Gate, banners and outbuildings
    k.hall(at(0.255, 0.035, 0), (0.120, 0.225, 0.170), 0.055, "z", 0.055, door=(0.100, 0.130, 0), tris=200)
    k.screen(at(0.380, 0.190, 0), 0.011, 0.045)
    k.ramp(0.370, 0.100, 0.012, 0.092)
    for s in (1, -1):
        k.hall(at(0.170, 0.035, s * 0.270), (0.080, 0.255, 0.050), 0.026, "x", 0.020, tris=90)
        k.banner(at(0.256, 0.262, s * 0.270), 0.034, 0.120)
        k.hall(at(0.050, 0.035, s * 0.370), (0.120, 0.165, 0.075), 0.040, "x", 0.030, lamp=(0.075, 0.026, AMBER), tris=120)
        k.lid(at(0.050, 0.203, s * 0.370), (0.080, 0.007, 0.036))
        k.hall(at(-0.260, 0.035, s * 0.280), (0.110, 0.200, 0.090), 0.045, "z", 0.030, lamp=(0.095, 0.026, ICE), tris=120)
        k.lid(at(-0.260, 0.238, s * 0.280), (0.070, 0.007, 0.050))
        k.crate(0.390, s * 0.215, s * 14, 1.0)
        k.crate(-0.090, s * 0.420, 90, 0.75)
        k.hall(at(-0.010, 0.200, s * 0.300), (0.040, 0.120, 0.034), 0.018, "x", 0.014, tris=80)
    k.hall(at(-0.340, 0.035, 0), (0.080, 0.220, 0.110), 0.045, "z", 0.030, lamp=(0.105, 0.030, AMBER), tris=120)
    k.lid(at(-0.340, 0.258, 0), (0.045, 0.007, 0.070))
    k.aerials([(-0.010, 0.300, 0.315, 0.560), (-0.010, -0.300, 0.315, 0.540), (-0.300, 0.320, 0.23, 0.480), (-0.340, -0.060, 0.25, 0.520), (0.390, 0.330, 0.03, 0.220)])


@sculpture
def human_mechanized_assembly_plant(m):
    """A yellow gantry as tall as a mech, and the mech in it."""
    k = Works(m, 3.88, 0.475)
    k.ground(0.040, 0.12, 0.17, 0.056)
    # Platform and steps
    k.slab("Body", at(0.030, 0.070, 0), (0.300, 0.036, 0.215), 0.022, colour=GREY, tris=80, light=lambda q: step(0.005, 0.003, q[:, 1].abs()) * step(0.17, 0.166, q[:, 2].abs()) * (q[:, 0] > 0.28))
    k.slab("Body", at(0.030, 0.108, 0), (0.270, 0.006, 0.185), 0.018, colour=YELLOW * 0.9, tris=50)
    for s in (1, -1):  # painted lanes along the platform
        k.lid(at(0.030, 0.116, s * 0.125), (0.225, 0.005, 0.024))
    k.slab("Body", at(0.030, 0.113, 0), (0.240, 0.005, 0.155), 0.016, colour=hexa("5b5f66"), tris=50)
    k.ramp(0.325, 0.120, 0.050, 0.140)
    hazard = lambda q: torch.sin((q[:, 1] + q[:, 2] + q[:, 0]) * 105)

    def beam(place, half, tris=70, stripes=True):
        """Yellow steel with black hazard stripes at its ends."""
        k.slab("Body", place, half, 0.018, colour=YELLOW, tris=tris)
        if stripes:
            part = m.parts[-1]
            plain = part.paint
            far = max(range(3), key=lambda i: half[i])

            def paint(c):
                plain(c)
                q = place(c.p)
                over(c, step(-0.1, 0.1, hazard(q)) * step(half[far] * 0.62, half[far] * 0.63, q[:, far].abs()), weathered, BLACK, 0.6)
            part.paint = paint
    for x in (-0.170, 0.170):
        for s in (1, -1):
            beam(at(x, 0.430, s * 0.265), (0.038, 0.385, 0.034), 80)
            k.slab("Body", at(x, 0.430, s * 0.228), (0.022, 0.300, 0.008), 0.006, colour=BLACK, tris=40, inset=lambda q: slats(q[:, 1], 0.05))
            k.slab("Body", at(x, 0.800, s * 0.265), (0.058, 0.052, 0.054), 0.026, colour=YELLOW * 1.05, tris=70)
            k.slab("Body", at(x, 0.170, s * 0.290, rx=-s * 20), (0.052, 0.150, 0.030), 0.024, colour=GREY, tris=70)
        beam(at(x, 0.815, 0), (0.034, 0.036, 0.260), 80)
        k.slab("Body", at(x + (0.036 if x > 0 else -0.036), 0.815, 0), (0.006, 0.020, 0.170), 0.006, colour=BLACK, tris=50, light=lambda q: step(0.007, 0.004, q[:, 1].abs()) * step(0.6, 0.8, torch.sin(q[:, 2] * 60)))
    for s in (1, -1):
        beam(at(0, 0.805, s * 0.265), (0.170, 0.026, 0.026), 60, False)
        beam(at(0, 0.480, s * 0.270), (0.170, 0.020, 0.018), 60, False)
    k.slab("Body", at(0, 0.850, 0), (0.060, 0.026, 0.080), 0.018, colour=GUN, tris=60)
    k.slab("Body", at(0, 0.815, 0), (0.200, 0.016, 0.022), 0.008, colour=BLACK, tris=50)
    lines = [[(0, 0.800, z, 0.006), (0, 0.690, z * 0.9, 0.006)] for z in (-0.045, 0.045)]
    m.part("Body", "Main", tubes(lines, 0.001), lambda c: metal(c, UNDER * 1.5), 0, sheet=wires(lines))
    # Halls to each side, a workshop at the back
    for s in (1, -1):
        k.hall(at(0.150, 0.035, s * 0.375), (0.180, 0.200, 0.095), 0.060, "x", 0.040, middle=1, lamp=(0.080, 0.030, AMBER), tris=160)
        k.hall(at(-0.200, 0.035, s * 0.370), (0.200, 0.265, 0.100), 0.070, "x", 0.045, middle=1, lamp=(0.110, 0.034, AMBER if s > 0 else ICE), tris=170)
        k.lid(at(0.150, 0.238, s * 0.375), (0.125, 0.007, 0.040))
        k.lid(at(-0.200, 0.303, s * 0.370), (0.140, 0.008, 0.040))
        k.screen(at(0.334, 0.105, s * 0.375), 0.046, 0.044, AMBER)
        k.crate(0.410, s * 0.250, s * 18, 1.0)
        k.slab("Body", at(-0.060, 0.330, s * 0.350), (0.050, 0.030, 0.036), 0.014, colour=GUN, tris=44)
    k.hall(at(-0.345, 0.035, 0), (0.110, 0.300, 0.265), 0.070, "z", 0.050, middle=2, lamp=(0.170, 0.034, ICE), tris=170)
    k.lid(at(-0.345, 0.339, 0), (0.055, 0.008, 0.190))
    k.aerials([(-0.170, 0.265, 0.850, 1.010), (-0.170, 0.225, 0.850, 0.960), (0.170, -0.265, 0.850, 0.990), (-0.300, -0.370, 0.30, 0.560), (0.260, 0.375, 0.23, 0.430), (0.260, -0.375, 0.23, 0.410), (-0.400, 0.150, 0.33, 0.620)])
    # The mech, dark, its lights already on
    dark = hexa("3a3e46")

    def bit(x, y, z, half, cut=0.018, colour=dark, tris=60, tilt=0.0, light=None):
        place = at(x, y, z, rz=tilt)
        k.slab("Body", place, half, cut, colour=colour, tris=tris, light=light)
        if light:
            part = m.parts[-1]
            plain = part.paint
            part.paint = lambda c: (plain(c), over(c, light(place(c.p)), shine, AMBER))
    for s in (1, -1):
        bit(0.045, 0.142, s * 0.085, (0.062, 0.024, 0.036), colour=YELLOW * 0.85)
        bit(0.010, 0.215, s * 0.082, (0.032, 0.056, 0.032), tilt=8, light=lambda q: step(0.018, 0.014, (q[:, 1] - 0.01).abs()) * step(0.008, 0.005, q[:, 2].abs()) * (q[:, 0] > 0))
        bit(0.030, 0.290, s * 0.078, (0.030, 0.030, 0.034), colour=YELLOW * 0.85, tris=50)
        bit(0.010, 0.355, s * 0.070, (0.034, 0.056, 0.032), tilt=-10)
        k.slab("Body", at(-0.005, 0.604, s * 0.152), (0.068, 0.054, 0.050), 0.028, tris=80, team=True)
        bit(0.0, 0.510, s * 0.160, (0.026, 0.050, 0.026))
        bit(0.030, 0.420, s * 0.160, (0.038, 0.056, 0.034), tilt=20, light=lambda q: step(0.007, 0.004, (q[:, 1] + 0.02).abs()))
        bit(0.060, 0.352, s * 0.160, (0.026, 0.026, 0.028), 0.012, UNDER * 1.6, 44)
    bit(0.0, 0.430, 0, (0.048, 0.038, 0.066), colour=GUN)
    bit(-0.005, 0.560, 0, (0.080, 0.080, 0.105), 0.040, tris=110)
    bit(0.070, 0.570, 0, (0.022, 0.044, 0.060), 0.018, tris=70, tilt=-10, light=lambda q: step(0.009, 0.006, q[:, 1].abs()) * step(0.044, 0.040, q[:, 2].abs()) * (q[:, 0] > 0.008))
    bit(0.020, 0.665, 0, (0.040, 0.030, 0.036), 0.018, tris=70, light=lambda q: step(0.006, 0.004, (q[:, 1] - 0.004).abs()) * step(0.026, 0.022, q[:, 2].abs()) * (q[:, 0] > 0.02))


def octagon(p, r):
    x, z = p[:, 0].abs(), p[:, 2].abs()
    return torch.maximum(torch.maximum(x, z) - r, (x + z) * 0.7071 - r * 1.02)


def emplacement(k, r, high, colour=GREY):
    """An eight-sided base with leaning walls, dark bays with lights in them and pale corners."""
    m = k.m
    lean = 0.35
    turn = lambda p: torch.atan2(p[:, 2], p[:, 0])
    side = lambda p: (((turn(p) / (pi / 4) + 0.5) % 1) - 0.5).abs() * 2  # 0 in the middle of a side, 1 at a corner
    bay = lambda p: step(0.62, 0.56, side(p)) * step(high - 0.036, high - 0.041, p[:, 1]) * step(0.062, 0.066, p[:, 1])
    lamp = lambda p: bay(p) * step(0.40, 0.36, side(p)) * step(0.012, 0.009, (p[:, 1] - 0.045 - high * 0.40).abs())

    def paint(c):
        weathered(c, colour, 0.8)
        over(c, bay(c.p), weathered, WALL, 0.7)
        over(c, lamp(c.p), shine, ICE)
        c.albedo = mix(c.albedo, hexa("eceef0").expand(len(c.p), 3), step(0.25, 0.8, c.edge) * 0.5)
    m.part("Body", "Main", lambda p: smax((octagon(p, r) + lean * (p[:, 1] - 0.04)) * 0.94, (p[:, 1] - (0.03 + high) / 2).abs() - (high - 0.03) / 2, 0.008), paint, 260, lambda p: -0.014 * bay(p), 130)


@sculpture
def human_bastion_turret(m):
    """One great gun in a boxy white house, on an eight-sided base with lit stairs."""
    k = Works(m, 2.1, 0.4286)
    k.ground(0.036, 0.16, 0, 0.028)
    emplacement(k, 0.375, 0.200)
    k.hall(at(0, 0.190, 0), (0.200, 0.115, 0.200), 0.060, "z", 0.055, lamp=(0.050, 0.020, ICE), tris=150)
    m.part("Body", "Main", lambda p: cylinder(p, (0, 0.318, 0), (0, 1, 0), 0.150, 0.022, 0.008), lambda c: weathered(c, STEEL, 0.6), 90, lambda p: -0.006 * slats(torch.atan2(p[:, 2], p[:, 0]), 2 * pi / 20))
    # Lit stairs at the front
    for n in range(6):
        k.slab("Body", at(0.398 - 0.022 * n, 0.048 + 0.026 * n, 0), (0.016, 0.014, 0.070), 0.005, colour=YELLOW, tris=30, groove=0)
        m.part("Body", "Main", lambda p, n=n: block(p - T(0.4145 - 0.022 * n, 0.050 + 0.026 * n, 0), (0.002, 0.007, 0.060), 0.001), lambda c: shine(c, AMBER), 12)
    for s in (1, -1):
        k.slab("Body", at(0.322, 0.115, s * 0.086, rz=-50), (0.022, 0.110, 0.014), 0.010, colour=GREY, tris=50)
        for sx in (1, -1):  # corner posts
            k.hall(at(sx * 0.345, 0.030, s * 0.345), (0.050, 0.215, 0.050), 0.024, "z", 0.018, lamp=(0.110, 0.018, AMBER), tris=90)
            k.lid(at(sx * 0.345, 0.248, s * 0.345), (0.034, 0.006, 0.034), 40)
        k.lid(at(0, 0.205, s * 0.270), (0.110, 0.007, 0.036))
        k.lid(at(-0.270, 0.205, s * 0.110), (0.036, 0.007, 0.050), 40)
    k.aerials([(sx * 0.345, sz * 0.345, 0.245, 0.460) for sx in (1, -1) for sz in (1, -1)])
    m.node("Turret", (0, 0.340, 0))
    k.slab("Turret", at(0, 0.375, 0), (0.110, 0.045, 0.100), 0.030, (0.3, 0.3), colour=GUN, tris=80)
    k.slab("Turret", at(-0.045, 0.560, 0), (0.250, 0.145, 0.150), 0.075, tris=170, colour=PLATE, groove=0.012)
    k.slab("Turret", at(0.155, 0.560, 0), (0.090, 0.160, 0.168), 0.070, tris=140, colour=PLATE)
    k.slab("Turret", at(-0.130, 0.560, 0), (0.050, 0.156, 0.162), 0.076, tris=110, colour=GREY * 0.8)
    for s in (1, -1):
        k.lid(at(0.020, 0.575, s * 0.150), (0.080, 0.050, 0.008), node="Turret")
    k.lid(at(0.010, 0.706, 0), (0.085, 0.008, 0.070), node="Turret")
    k.slab("Turret", at(-0.300, 0.560, 0), (0.030, 0.090, 0.095), 0.040, colour=BLACK, tris=80, light=lambda q: step(0.032, 0.028, length(q[:, 1:])) * (q[:, 0] < 0))
    f = along((0.860, 0.565, 0), (0.200, 0.560, 0), (0, 1, 0))
    k.pipe("Turret", f, 0, 0, -0.32, -0.16, 0.088, 0, BLACK * 1.3, 110, rings=(-0.300, -0.190), trim=YELLOW)
    k.pipe("Turret", f, 0, 0, -0.18, 0.24, 0.056, 0, BLACK * 1.5, 110, rings=(-0.08, 0.06, 0.20), trim=STEEL)
    k.pipe("Turret", f, 0, 0, 0.22, 0.335, 0.064, 0.66, BLACK * 1.5, 120, light=FIRE, rings=(0.310,), trim=FIRE)


@sculpture
def human_skywatch_battery(m):
    """Four white missiles with orange tips, tilted at the sky."""
    k = Works(m, 2.3, 0.391)
    k.ground(0.034, 0.12, 0, 0.024)
    emplacement(k, 0.330, 0.145)
    for sx in (1, -1):
        for s in (1, -1):
            k.hall(at(sx * 0.315, 0.030, s * 0.315), (0.048, 0.180, 0.048), 0.022, "z", 0.017, lamp=(0.100, 0.016, ICE), tris=90)
            k.lid(at(sx * 0.315, 0.213, s * 0.315), (0.033, 0.006, 0.033), 40)
        k.lid(at(sx * 0.245, 0.149, 0), (0.026, 0.007, 0.090), 50)
        k.lid(at(0, 0.149, sx * 0.245), (0.090, 0.007, 0.026), 50)
    k.aerials([(sx * 0.315, sz * 0.315, 0.210, 0.440 - 0.03 * (sx * sz)) for sx in (1, -1) for sz in (1, -1)])
    k.hall(at(0, 0.138, 0), (0.165, 0.070, 0.165), 0.036, "z", 0.045, lamp=(0.030, 0.012, ICE), tris=130)
    m.part("Body", "Main", lambda p: cylinder(p, (0, 0.218, 0), (0, 1, 0), 0.130, 0.018, 0.006), lambda c: weathered(c, STEEL, 0.6), 90, lambda p: -0.006 * slats(torch.atan2(p[:, 2], p[:, 0]), 2 * pi / 20))
    m.node("Turret", (0, 0.236, 0))
    k.slab("Turret", at(0, 0.265, 0), (0.100, 0.036, 0.100), 0.026, (0.3, 0.3), colour=GUN, tris=80)
    for s in (1, -1):
        k.slab("Turret", at(-0.020, 0.340, s * 0.062), (0.050, 0.085, 0.018), 0.022, (0.2, 0), colour=GUN * 1.2, tris=60)
    m.part("Turret", "Main", lambda p: cylinder(p, (-0.020, 0.390, 0), (0, 0, 1), 0.048, 0.095, 0.006), lambda c: (weathered(c, STEEL, 0.6), over(c, step(0.024, 0.020, length(c.p[:, :2] - T(-0.020, 0.390))), shine, ICE)), 80)
    tip = at(-0.010, 0.500, 0, rz=38)
    k.slab("Turret", lambda p: tip(p) - T(-0.060, 0.0, 0), (0.130, 0.040, 0.190), 0.024, colour=GUN, tris=80)
    for y in (0.088, -0.088):
        for z in (0.100, -0.100):
            here = lambda p, y=y, z=z: tip(p) - T(0, y, z)
            # Launch box round the tail
            k.slab("Turret", lambda p, f=here: f(p) - T(-0.110, 0, 0), (0.130, 0.078, 0.088), 0.030, tris=90, colour=GREY, inset=lambda q: step(0.054, 0.050, length(q[:, 1:])) * (q[:, 0].abs() > 0.12))
            if y > 0:
                k.lid(lambda p, f=here: f(p) - T(-0.110, 0.077, 0), (0.080, 0.008, 0.050), node="Turret")
            else:
                k.lid(lambda p, f=here, s=1 if z > 0 else -1: f(p) - T(-0.110, 0, s * 0.087), (0.080, 0.040, 0.008), node="Turret")
            r = lambda p, f=here: length(f(p)[:, 1:])
            body = lambda x: 0.054 * (1 - ((x - 0.215) / 0.165).clamp(0, 1) ** 1.5) + 0.002

            def paint(c, f=here):
                x = f(c.p)[:, 0]
                weathered(c, PLATE, 0.5)
                over(c, step(0.012, 0.009, (x - 0.080).abs()), weathered, STEEL, 0.5)
                over(c, step(0.250, 0.254, x), weathered, hexa("e2701c"), 0.5)
                over(c, step(0.008, 0.005, (x - 0.246).abs()), weathered, BLACK, 0.4)
            m.part("Turret", "Main", lambda p, f=here, r=r: smax((r(p) - body(f(p)[:, 0])) * 0.9, (f(p)[:, 0] - 0.170).abs() - 0.215, 0.003), paint, 130, None, 130)


@sculpture
def human_extraction_refinery(m):
    """A black and yellow digging arm, bent high, reaches from the refinery down into blue crystals."""
    k = Works(m, 3.0, 0.4667)
    k.ground(road=0)
    # Processing blocks behind, with the two tanks on top
    k.hall(at(-0.270, 0.035, -0.130), (0.160, 0.290, 0.290), 0.070, "z", 0.050, middle=1, lamp=(0.120, 0.040, ICE), tris=200)
    k.hall(at(-0.110, 0.035, -0.090), (0.100, 0.215, 0.120), 0.050, "z", 0.036, lamp=(0.105, 0.034, AMBER), tris=140)
    k.hall(at(-0.100, 0.035, -0.310), (0.110, 0.175, 0.090), 0.045, "z", 0.030, door=(0.034, 0.090, 0), tris=130)
    k.hall(at(-0.290, 0.035, 0.290), (0.120, 0.180, 0.110), 0.050, "z", 0.034, lamp=(0.085, 0.030, AMBER), tris=130)
    for z in (-0.300, -0.135):
        k.silo(-0.290, z, 0.300, 0.660, 0.080, tris=220)
    pipe = tubes([spline([(-0.215, 0.44, -0.135, 0.016), (-0.140, 0.44, -0.150, 0.016), (-0.110, 0.36, -0.160, 0.016), (-0.110, 0.24, -0.160, 0.016)], 4), spline([(-0.290, 0.52, -0.05, 0.016), (-0.290, 0.44, 0.02, 0.016), (-0.290, 0.30, 0.03, 0.016)], 4)], 0.004)
    m.part("Body", "Main", pipe, lambda c: weathered(c, YELLOW, 0.8), 110)
    k.lid(at(-0.110, 0.253, -0.060), (0.060, 0.007, 0.050))
    k.lid(at(-0.290, 0.218, 0.290), (0.080, 0.008, 0.070))
    k.lid(at(-0.170, 0.328, 0.080), (0.050, 0.008, 0.050))
    for z in (-0.140, -0.040):
        k.screen(at(-0.006, 0.125, z), 0.036, 0.034)
    # The arm: a boom up from the roof, a high elbow, and a mast down to a foot beside the crystals
    root, elbow, foot = (-0.180, 0.330, 0.070), (0.110, 0.860, 0.215), (0.250, 0.150, 0.300)
    k.slab("Body", at(-0.180, 0.300, 0.080, ry=-20), (0.080, 0.060, 0.070), 0.030, colour=GUN, tris=80)

    def girder(a, b, wide, deep):
        f, long = along(a, b, (1, 0, 0) if abs(b[0] - a[0]) < 0.2 else (0, 1, 0)), float(length(T(*a) - T(*b))) / 2
        k.slab("Body", f, (deep, long, wide), 0.020, colour=BLACK * 1.2, tris=90, inset=lambda q: slats(q[:, 1], 0.09) * step(0.020, 0.016, q[:, 0].abs()) * (q[:, 2].abs() > wide * 0.8))
        for s in (1, -1):
            k.slab("Body", lambda p, s=s: f(p) - T(s * deep, 0.02, 0), (0.012, long * 0.82, wide * 0.80), 0.008, colour=YELLOW, tris=60)
            part = m.parts[-1]
            plain = part.paint

            def paint(c, plain=plain):
                plain(c)
                q = f(c.p)
                over(c, step(-0.1, 0.1, torch.sin((q[:, 1] + q[:, 2]) * 110)) * step(long * 0.50, long * 0.51, q[:, 1].abs()), weathered, BLACK, 0.6)
            part.paint = paint
    girder(elbow, root, 0.040, 0.046)
    girder(elbow, foot, 0.034, 0.040)
    side = torch.linalg.cross(T(*elbow) - T(*root), T(*foot) - T(*elbow))
    side = tuple((side / length(side)).tolist())
    for spot, r, half in ((root, 0.066, 0.062), (elbow, 0.074, 0.060), ((0.245, 0.185, 0.297), 0.046, 0.050)):
        hub = lambda p, c=spot: length(p - T(*c) - ((p - T(*c)) @ T(*side))[:, None] * T(*side))
        m.part("Body", "Main", lambda p, c=spot, r=r, h=half: cylinder(p, c, side, r, h, 0.008), lambda c, r=r, hub=hub: (weathered(c, YELLOW * 1.05, 0.8), over(c, step(r * 0.70, r * 0.66, hub(c.p)), weathered, BLACK * 1.3, 0.6), over(c, step(r * 0.34, r * 0.28, hub(c.p)), shine, AMBER)), 100)
    rams = [[(-0.110, 0.360, 0.050, 0.015), (-0.020, 0.560, 0.100, 0.015)], [(-0.020, 0.560, 0.100, 0.009), (0.040, 0.690, 0.135, 0.009)]]
    m.part("Body", "Main", tubes(rams, 0.001), lambda c: metal(c, STEEL * 1.3, 0.8, 0.4), 0, sheet=wires(rams, 8))
    k.slab("Body", at(0.135, 0.915, 0.215), (0.050, 0.020, 0.030), 0.012, colour=GUN, tris=44, light=lambda q: step(0.007, 0.004, q[:, 1].abs()) * (q[:, 0] > 0.04))
    k.hall(at(0.290, 0.035, 0.335), (0.110, 0.115, 0.090), 0.035, "x", 0.030, lamp=(0.055, 0.018, AMBER), colour=GREY, tris=120)
    k.lid(at(0.330, 0.153, 0.345), (0.050, 0.007, 0.055))
    prongs = [[(0.245, 0.200, 0.290, 0.022), (0.215, 0.150, 0.215, 0.018), (0.190, 0.090, 0.165, 0.003)], [(0.225, 0.200, 0.300, 0.020), (0.150, 0.150, 0.265, 0.016), (0.120, 0.090, 0.215, 0.003)]]
    m.part("Body", "Main", tubes(prongs, 0.003), lambda c: weathered(c, YELLOW, 0.9), 90)
    # The crystals
    for n, (x, z, high, r, rx, rz) in enumerate(((0.200, 0.030, 0.400, 0.066, 4, -6), (0.120, 0.090, 0.260, 0.050, 14, 16), (0.285, -0.050, 0.250, 0.046, -14, -20), (0.170, -0.090, 0.215, 0.042, -24, 6), (0.310, 0.070, 0.190, 0.036, 10, -30),
                                                (0.095, -0.020, 0.150, 0.032, -6, 30), (0.250, -0.170, 0.120, 0.028, -30, -10), (0.350, -0.010, 0.100, 0.024, 0, -36))):
        gem = lambda p, x=x, z=z, rx=rx, rz=rz, n=n: turned(p, (x, 0.030, z), rx, 25 * n, rz)
        face = lambda q: torch.stack([q[:, 0].abs(), (q[:, 0] * 0.5 + q[:, 2] * 0.866).abs() * 1.07, (q[:, 0] * 0.5 - q[:, 2] * 0.866).abs() * 0.94], 1).amax(1)

        def shape(p, gem=gem, high=high, r=r):
            q = gem(p)
            s = face(q)
            return smax(smax(s - r * (0.80 + 0.22 * (q[:, 1] / high).clamp(0, 1)), (s + (q[:, 1] - high + 0.35 * q[:, 0]) * 0.55) * 0.86, 0.0015), -q[:, 1], 0.002)

        def paint(c, gem=gem, high=high):
            q = gem(c.p)
            t = (q[:, 1] / high).clamp(0, 1)
            streak = noise(q * T(1, 0.25, 1), 26, 2)
            c.albedo = mix(hexa("1648c8").expand(len(c.p), 3), hexa("8cc4ff").expand(len(c.p), 3), 0.5 * t + 0.4 * streak)
            c.albedo = mix(c.albedo, T(1, 1, 1).expand(len(c.p), 3), step(0.2, 0.6, c.edge) * 0.6)
            c.rough = 0.12 + 0.2 * streak
            c.glow = hexa("2a7dff") * (0.22 + 0.40 * (1 - t) ** 2 + 0.35 * step(0.55, 0.75, streak) + 0.6 * c.edge.clamp(min=0))[:, None]
        m.part("Body", "Main", shape, paint, 60, density=1.1)
    for n in range(9):
        a = 2 * pi * n / 9
        k.slab("Body", at(0.215 + 0.170 * cos(a), 0.045, -0.010 + 0.155 * sin(a), rx=31 * n % 40 - 20, ry=50 * n, rz=17 * n % 30 - 15), (0.034, 0.024, 0.030), 0.016, colour=hexa("3c4660"), tris=30, groove=0)
    for x, z, yaw, size in ((0.090, -0.380, 10, 1.0), (0.330, -0.340, -20, 1.1), (0.050, 0.390, 80, 0.9)):
        k.crate(x, z, yaw, size)
    k.aerials([(-0.390, 0.380, 0.03, 0.460), (-0.350, 0.250, 0.21, 0.480), (-0.180, -0.040, 0.32, 0.560), (0.370, 0.390, 0.14, 0.400), (-0.150, -0.350, 0.20, 0.380)])


@sculpture
def human_rally_flag(m):
    """A navy banner with the winged arrow, hung from the arm of a tall dark mast, as over the troops in the concept picture."""
    k = Works(m, 1.6, 0.2)
    # The foot: a spike driven into the ground, held by three claws round a blue beacon
    for turn in (0, 120, 240):
        arm = lambda p, t=turn: turned(p, (0, 0, 0), ry=t)
        k.slab("Body", lambda p, a=arm: turned(a(p), (0.105, 0.060, 0), rz=-24), (0.080, 0.022, 0.030), 0.014, colour=GREY, tris=60)
        k.slab("Body", lambda p, a=arm: a(p) - T(0.180, 0.024, 0), (0.026, 0.024, 0.040), 0.012, colour=WALL, tris=44, groove=0)
    m.part("Body", "Main", lambda p: cylinder(p, (0, 0.105, 0), (0, 1, 0), 0.056, 0.060, 0.010), lambda c: (weathered(c, WALL, 0.7), over(c, step(0.016, 0.013, (c.p[:, 1] - 0.115).abs()), shine, ICE)), 90)
    # The mast, bound with iron, and the arm the cloth hangs from
    rod = tubes([[(0, 0.10, 0, 0.026), (0, 0.90, 0, 0.021), (0, 1.640, 0, 0.016)]])
    m.part("Body", "Main", rod, lambda c: metal(c, hexa("3a3f49"), 0.6, 0.6), 110)
    for y in (0.36, 0.80, 1.50):
        m.part("Body", "Main", lambda p, y=y: cylinder(p, (0, y, 0), (0, 1, 0), 0.031, 0.022, 0.006), lambda c: weathered(c, GREY, 0.7), 40)
    m.part("Body", "Main", tubes([[(-0.085, 1.520, 0, 0.013), (0.300, 1.535, 0, 0.014), (0.620, 1.520, 0, 0.011)]]), lambda c: metal(c, hexa("3a3f49"), 0.6, 0.6), 70)
    m.part("Body", "Main", tubes([[(0.0, 1.380, 0, 0.009), (0.150, 1.525, 0, 0.009)]]), lambda c: metal(c, hexa("3a3f49"), 0.6, 0.6), 30)
    k.slab("Body", at(0, 1.700, 0), (0.016, 0.085, 0.034), 0.014, (0.10, 0.36), colour=GREY, tris=50, groove=0)
    for x in (0.080, 0.330, 0.575):  # rings
        m.part("Body", "Main", lambda p, x=x: cylinder(p, (x, 1.526, 0), (1, 0, 0), 0.024, 0.012, 0.004), lambda c: weathered(c, GREY, 0.6), 30)
    # The cloth: a slanted tail, a paler hem and the winged arrow on both faces
    top, middle = 1.505, 0.330
    m.hang("Loose_Banner_1", (middle, top, 0))
    swing = hanging((middle, top, 0), (middle, top - 0.720, 0), (1, 0, 0), 0.54)
    face = lambda p: torch.stack([p[:, 1] - top, p[:, 0] - middle], 1)
    cut = lambda q: torch.stack([q[:, 1].abs() - 0.262, q[:, 0], (-q[:, 0] - 0.700 - 0.28 * q[:, 1] + 0.10 * (q[:, 1] * 12).sin().abs() * 0.18) * 0.96], 1).amax(1)
    wave = lambda p: p[:, 2] - 0.022 * torch.sin(p[:, 0] * 13 + 2.2 * (p[:, 1] - top)) * step(0.02, -0.35, p[:, 1] - top)

    def woven(c):
        weathered(c, TEAM, 0.45)
        c.albedo = c.albedo * (0.78 + 0.34 * noise(c.p, 8, 3) - 0.30 * step(-0.030, -0.024, cut(face(c.p))) + 0.16 * torch.sin(c.p[:, 0] * 13))[:, None]
    m.part("Loose_Banner_1", "Team", lambda p: smax(wave(p).abs() - 0.009, cut(face(p)), 0.003) * 0.9, woven, 420, lambda p: 0.002 * torch.sin(p[:, 0] * 420) * torch.sin(p[:, 1] * 420), 130, sway=swing)
    sign = lambda p: wings(face(p) + T(0.335, 0), 0.215)
    m.part("Loose_Banner_1", "Main", lambda p: smax((wave(p).abs() - 0.010).abs() - 0.004, sign(p), 0.001), lambda c: weathered(c, hexa("eef2f6"), 0.25), 380, None, 170, 1.4, sway=swing)
