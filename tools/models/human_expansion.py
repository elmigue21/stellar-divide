"""The human expansion: the works round a planet's core, the supply relay and the airfield, two more workers and two aircraft."""
import json
import struct
from math import cos, pi, sin

import numpy as np
import torch

from .human_strongholds import GREY, ICE, STEEL, WALL, YELLOW, Works, wires
from .human_vanguard import BLUE, GUN, PLATE, TEAM, UNDER, at, slats
from .human_warband import AMBER, BLACK, FIRE, Trooper, wings
from .sculpt import (Placed, T, along, block, bump, cells, cylinder, ellipsoid, hanging, hexa, length, metal, mix, noise, over, sculpture, shine, smax, smin,
                     spline, step, tubes, turned, weathered)

GLASS, LAMP, AZURE = hexa("1f78d8"), hexa("5cc0ff"), hexa("2f6fc4")
VIOLET, MAGENTA, HOT = hexa("7a1cff"), hexa("e04bff"), hexa("fff0ff")
DUSK = hexa("596068")


# --- shapes the machines share ----------------------------------------------------------------

def curve(points):
    """A smooth line through (x, value) points, as a function of x."""
    pts = np.array(sorted(spline(points, 8)))
    xs, ys = (torch.tensor(pts[:, k].copy(), dtype=torch.float32) for k in (0, 1))

    def f(x):
        k = torch.searchsorted(xs, x.contiguous()).clamp(1, len(xs) - 1)
        t = ((x - xs[k - 1]) / (xs[k] - xs[k - 1]).clamp(min=1e-6)).clamp(0, 1)
        return ys[k - 1] + (ys[k] - ys[k - 1]) * t
    return f


def hull(stations, power=2.6):
    """A smooth body along x through stations of (x, half width, middle height, height above it, height below it).
    A higher power makes its section boxier."""
    wide, mid, up, down = (curve([(s[0], s[k]) for s in stations]) for k in (1, 2, 3, 4))
    back, front = stations[0][0], stations[-1][0]

    def shape(p):
        x = p[:, 0].clamp(back, front)
        w, y = wide(x).clamp(min=0.003), p[:, 1] - mid(x)
        h = torch.where(y > 0, up(x), down(x)).clamp(min=0.003)
        r = ((p[:, 2].abs() / w) ** power + (y.abs() / h) ** power).clamp(min=1e-9) ** (1 / power)
        return smax((r - 1) * torch.minimum(w, h), torch.maximum(p[:, 0] - front, back - p[:, 0]), 0.006) * 0.8
    return shape


def vane(origin, s, tilt, outline, thick):
    """A thin wing or fin. It grows from origin to the side s, tilt degrees up; outline is its convex edge in (x, out) and
    thick its half thickness at the root and the tip. Gives its shape and its frame (x, up, out, distance to the edge)."""
    a = tilt * pi / 180
    out_, up_, o = T(0, sin(a), s * cos(a)), T(0, cos(a), -s * sin(a)), T(*origin)
    area = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(outline, outline[1:] + outline[:1]))
    pts = outline if area > 0 else outline[::-1]
    edges = []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        long = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5
        edges.append(((y1 - y0) / long, -(x1 - x0) / long, x0, y0))
    far = max(y for _, y in outline)

    def frame(p):
        q = p - o
        x, up, out = p[:, 0], q @ up_, q @ out_
        return x, up, out, torch.stack([(x - x0) * nx + (out - y0) * ny for nx, ny, x0, y0 in edges], 1).amax(1)

    def shape(p):
        _, up, out, edge = frame(p)
        t = thick[0] + (thick[1] - thick[0]) * (out / far).clamp(0, 1)
        return smax(up.abs() - t, (edge + 1.6 * up.abs()) / 1.9, 0.004)
    return shape, frame


def glazed(line, colour=GLASS):
    """Blue canopy glass with a dark frame where line is 1, and the sky's gleam across it."""
    def paint(c):
        shine(c, colour, 0.55)
        gleam = bump((c.p[:, 1] * 1.4 + 0.5 * c.p[:, 0] + 0.6 * c.p[:, 2]) % 0.11 - 0.05, 0.012)
        c.glow = c.glow * (0.55 + 0.6 * step(0.0, 0.9, c.n[:, 1]))[:, None] + (0.22 * gleam)[:, None]
        over(c, line(c.p), weathered, UNDER * 1.6, 0.5)
    return paint


def fan(m, k, name, centre, inner, outer, high, shell=PLATE, blades=5, light=ICE, glow=1.0, band=0.30):
    """A lift fan: blades that turn, in a round guard over a lit well. Team colour runs round the top of the guard."""
    o = T(*centre)
    rad = lambda p: length((p - o)[:, [0, 2]])
    turn = lambda p: torch.atan2(p[:, 2] - centre[2], p[:, 0] - centre[0])
    guard = lambda p: smax((rad(p) - (inner + outer) / 2).abs() - (outer - inner) / 2, (p[:, 1] - centre[1]).abs() - high, high * 0.55)
    joints = lambda p: bump(torch.sin(turn(p) * 3 + 0.5), 0.045)

    def shell_paint(c):
        weathered(c, shell, 0.55)
        c.albedo = c.albedo * (1 - 0.6 * joints(c.p))[:, None]
        over(c, step(inner + 0.010, inner + 0.004, rad(c.p)), weathered, UNDER * 1.3, 0.4)
        over(c, step(inner + 0.012, inner + 0.006, rad(c.p)) * step(high * 0.45, high * 0.30, (c.p[:, 1] - centre[1]).abs()), shine, light)
    mid, cut = (inner + outer) / 2, high * 0.45
    place = lambda x, y, z: (centre[0] + x, centre[1] + y, centre[2] + z)
    m.part("Body", "Main", guard, shell_paint, 0, lambda p: -0.003 * joints(p), 120,
           sheet=lathe([(inner, -high), (inner, high - cut * 0.6), (inner + cut * 0.6, high), (outer - cut, high), (outer, high - cut), (outer, cut - high), (outer - cut, -high)], 30, place))
    half = (outer - inner) * band
    m.part("Body", "Team", lambda p: smax((rad(p) - mid - cut * 0.2).abs() - half, (p[:, 1] - centre[1] - high).abs() - 0.0045, 0.001),
           lambda c: (weathered(c, TEAM, 0.45), setattr(c, "albedo", c.albedo * (1 - 0.5 * joints(c.p))[:, None])), 0, density=0.9,
           sheet=lathe([(mid + cut * 0.2 - half, high + 0.004), (mid + cut * 0.2 + half, high + 0.004), (mid + cut * 0.2, high - 0.004)], 30, place))

    def well(c):  # brightest round the hub, dark towards the guard, behind a turbine's fine vanes
        weathered(c, UNDER * 0.9, 0.3)
        r = rad(c.p) / inner
        rays = 0.55 + 0.45 * slats(turn(c.p) + 1.2 * r, 2 * pi / 22)
        c.glow = light * (glow * rays * (1.05 * step(1.0, 0.15, r) + 0.45 * bump(r - 0.86, 0.06)))[:, None]
        c.albedo = c.albedo + c.glow * 0.4
    m.part("Body", "Main", lambda p: smax(rad(p) - inner - 0.004, (p[:, 1] - centre[1] + high * 0.60).abs() - 0.006, 0.002), well, 64)
    m.node(name, centre)

    def rotor(p):
        d = cylinder(p, centre, (0, 1, 0), inner * 0.22, high * 0.42, 0.006)
        for n in range(blades):
            q = turned(p, centre, 0, 360 / blades * n, 0)
            pitch = 0.42
            up, side = q[:, 1] * cos(pitch) - q[:, 2] * sin(pitch), q[:, 2] * cos(pitch) + q[:, 1] * sin(pitch)
            x = q[:, 0] / inner
            half = inner * (0.10 + 0.13 * (x.clamp(0, 1) * pi * 0.75).sin())
            d = torch.minimum(d, smax(smax(up.abs() - 0.006, side.abs() - half, 0.004), (x - 0.53).abs() * inner - 0.40 * inner, 0.004))
        return d

    def rotor_paint(c):
        r = rad(c.p) / inner
        weathered(c, STEEL * 1.25, 0.5)
        over(c, step(0.80, 0.82, r), weathered, YELLOW, 0.4)
        over(c, step(0.13, 0.11, r), shine, LAMP)
    m.part(name, "Main", rotor, rotor_paint, 170 if inner > 0.18 else 140, None, 130)


def lathe(profile, around=40, place=lambda *v: v):
    """A ready mesh for thin round things: a closed outline of (radius, height) turned about the y axis, then put in its place."""
    def sheet():
        n = len(profile)
        verts = np.array([place(r * cos(a), y, r * sin(a)) for a in (2 * pi * k / around for k in range(around)) for r, y in profile], np.float32)
        faces = []
        for k in range(around):
            for j in range(n):
                a, b, c, d = k * n + j, k * n + (j + 1) % n, (k + 1) % around * n + (j + 1) % n, (k + 1) % around * n + j
                faces += [(a, b, c), (a, c, d)]
        faces = np.array(faces, np.int32)
        a, b, c = (verts[faces[:, k]] - verts.mean(0) for k in range(3))
        return verts, faces if (np.cross(a, b) * c).sum() > 0 else faces[:, ::-1].copy()
    return sheet


def sized(m, sizes):
    """Gives empty nodes a scale in the finished file, which the writer has no way to: how wide the flames of the jets are, in metres."""
    save = m.save

    def after(path):
        save(path)
        data = path.read_bytes()
        long = struct.unpack("<I", data[12:16])[0]
        doc = json.loads(data[20:20 + long])
        for node in doc["nodes"]:
            if node["name"] in sizes:
                node["scale"] = [sizes[node["name"]]] * 3
        text = json.dumps(doc, separators=(",", ":")).encode()
        text += b" " * (-len(text) % 4)
        rest = data[20 + long:]
        path.write_bytes(struct.pack("<4sII", b"glTF", 2, 20 + len(text) + len(rest)) + struct.pack("<I4s", len(text), b"JSON") + text + rest)
    m.save = after


def gem(m, x, z, high, r, rx, rz, turn, base=0.03, tris=54):
    """A short violet crystal of hardened Corepower."""
    local = lambda p: turned(p, (x, base, z), rx, turn, rz)
    side = lambda q: torch.stack([q[:, 0].abs(), (q[:, 0] * 0.5 + q[:, 2] * 0.866).abs() * 1.07, (q[:, 0] * 0.5 - q[:, 2] * 0.866).abs() * 0.94], 1).amax(1)

    def shape(p):
        q = local(p)
        s = side(q)
        return smax(smax(s - r * (0.80 + 0.22 * (q[:, 1] / high).clamp(0, 1)), (s + (q[:, 1] - high + 0.35 * q[:, 0]) * 0.55) * 0.86, 0.0015), -q[:, 1], 0.002)

    def paint(c):
        q = local(c.p)
        t = (q[:, 1] / high).clamp(0, 1)
        streak = noise(q * T(1, 0.25, 1), 26, 2)
        c.albedo = mix(hexa("3a0c86").expand(len(c.p), 3), hexa("d79cff").expand(len(c.p), 3), 0.5 * t + 0.4 * streak)
        c.albedo = mix(c.albedo, T(1, 0.94, 1).expand(len(c.p), 3), step(0.2, 0.6, c.edge) * 0.6)
        c.rough = 0.12 + 0.2 * streak
        c.glow = MAGENTA * (0.20 + 0.40 * (1 - t) ** 2 + 0.35 * step(0.55, 0.75, streak) + 0.5 * c.edge.clamp(min=0))[:, None]
    m.part("Body", "Main", shape, paint, tris, density=1.1)


# --- buildings --------------------------------------------------------------------------------

rim = lambda p: length(p[:, [0, 2]])
bearing = lambda p: torch.atan2(p[:, 2], p[:, 0])


def drum(m, low, high, r, ribs, windows=None, light=ICE, colour=GREY, tris=260, depth=0.012, lip=0.034, bevel=0.012, foot=0.0):
    """A round storey: a pale lip and ribs before dark walls, with a row of lit windows."""
    rib = lambda p: torch.maximum(step(0.76, 0.88, torch.cos(bearing(p) * ribs)), step(low + foot, low + foot - 0.004, p[:, 1]))
    wall = lambda p: (1 - rib(p)) * step(high - lip, high - lip - 0.004, p[:, 1]) * (rim(p) > r - 0.03)
    lamp = lambda p: wall(p) * step(windows[1], windows[1] - 0.003, (p[:, 1] - windows[0]).abs()) * step(-0.2, 0.0, torch.cos(bearing(p) * ribs + pi) - 0.1) if windows else p[:, 0] * 0

    def paint(c):
        weathered(c, colour * (0.92 + 0.12 * step(low, high, c.p[:, 1]))[:, None], 0.8)
        c.albedo = c.albedo * (1 - 0.5 * bump(torch.sin(bearing(c.p) * ribs / 2), 0.03) * step(high - lip, high - lip + 0.004, c.p[:, 1]))[:, None]
        over(c, wall(c.p), weathered, WALL, 0.7)
        over(c, lamp(c.p), shine, light)
        c.albedo = mix(c.albedo, hexa("eceef0").expand(len(c.p), 3), step(0.25, 0.8, c.edge) * 0.4)
    m.part("Body", "Main", lambda p: smax(rim(p) - r, (p[:, 1] - (low + high) / 2).abs() - (high - low) / 2, bevel), paint, tris, lambda p: -depth * wall(p), 130)


def hoop(m, inner, outer, y, thick=0.007, tris=160):
    """A flat ring in the team's colour."""
    m.part("Body", "Team", lambda p: smax((rim(p) - (inner + outer) / 2).abs() - (outer - inner) / 2, (p[:, 1] - y).abs() - thick, 0.003),
           lambda c: (weathered(c, TEAM, 0.6), setattr(c, "albedo", c.albedo * (1 - 0.5 * bump(torch.sin(bearing(c.p) * 6), 0.03))[:, None])), tris)


@sculpture
def human_core_extractor(m):
    """A dome of pale ribs over a burning violet core, under the heavy round head of the drill."""
    k = Works(m, 3.0, 0.4667)
    k.ground(0.040, 0.14, 0.12, 0.030)
    drum(m, 0.035, 0.150, 0.340, 14, (0.085, 0.018), AMBER, tris=300)
    hoop(m, 0.312, 0.338, 0.152)
    # The core: plasma pressing against the glass, hottest low in the middle of each bay
    bays = 8
    slot = lambda p: ((bearing(p) / (2 * pi / bays) + 0.5) % 1 - 0.5) * 2 * pi / bays  # 0 in the middle of a bay

    def core(c):
        up = ((c.p[:, 1] - 0.14) / 0.34).clamp(0, 1)
        swirl = noise(torch.stack([bearing(c.p) * 3 + 5 * up, up * 5, rim(c.p) * 3], 1), 1.3, 4)
        bolts = bump(noise(c.p * T(1, 0.35, 1), 13, 2) - 0.5, 0.018)
        heat = (bump(slot(c.p), 0.26) * step(0.95, 0.10, up) * 1.05 + 0.55 * (swirl - 0.35) + 0.45 * bolts).clamp(0, 1)
        shine(c, VIOLET)
        c.glow = mix(mix(hexa("3a0a9a").expand(len(c.p), 3), hexa("b52cff").expand(len(c.p), 3), step(0.05, 0.45, heat)), hexa("ffd9ff").expand(len(c.p), 3), step(0.45, 0.95, heat))
    m.part("Body", "Main", lambda p: smax(ellipsoid(p, (0, 0.14, 0), (0.285, 0.350, 0.285)), 0.13 - p[:, 1], 0.004), core, 330, None, 130, 1.2)

    def shell(p, r, high):  # 0 on a dome a bit bigger than the core
        return ellipsoid(p, (0, 0.14, 0), (r, high, r))
    fold = lambda p: ((bearing(p) / (2 * pi / bays)) % 1 - 0.5) * 2 * pi / bays  # 0 on a rib
    across = lambda p: rim(p) * torch.sin(fold(p))

    def rib_paint(c):
        weathered(c, GREY * 1.15, 0.7)
        c.albedo = (c.albedo * 1.45).clamp(0, 1)
        lit = step(0.0065, 0.004, across(c.p).abs()) * step(0.0, 0.3, (c.n * c.p * T(1, 0, 1)).sum(1) / rim(c.p).clamp(min=0.01) + c.n[:, 1]) * step(0.20, 0.205, c.p[:, 1]) * step(0.44, 0.435, c.p[:, 1])
        over(c, lit, shine, MAGENTA)
        over(c, step(0.012, 0.009, (c.p[:, 1] - 0.185).abs()), weathered, YELLOW, 0.8)
    m.part("Body", "Main", lambda p: smax(smax(smax(shell(p, 0.332, 0.405), -shell(p, 0.278, 0.340), 0.004), across(p).abs() - 0.031, 0.008), 0.135 - p[:, 1], 0.004), rib_paint, 760,
           lambda p: -0.004 * step(0.0065, 0.004, across(p).abs()), 170)
    m.part("Body", "Main", lambda p: smax((shell(p, 0.300, 0.366)).abs() - 0.010, (p[:, 1] - 0.315).abs() - 0.011, 0.003), lambda c: weathered(c, STEEL, 0.6), 200, None, 130)
    # The head of the drill
    drum(m, 0.415, 0.475, 0.175, 16, None, colour=STEEL, tris=150)
    drum(m, 0.468, 0.575, 0.232, 12, (0.500, 0.013), ICE, tris=300, lip=0.052, depth=0.020, bevel=0.016)
    hoop(m, 0.140, 0.205, 0.577, 0.008)
    drum(m, 0.570, 0.640, 0.115, 10, (0.605, 0.010), ICE, tris=170, lip=0.020)
    m.part("Body", "Main", lambda p: smax(ellipsoid(p, (0, 0.625, 0), (0.090, 0.075, 0.090)), 0.62 - p[:, 1], 0.004), lambda c: (weathered(c, PLATE, 0.6), over(c, step(0.008, 0.005, (c.p[:, 1] - 0.655).abs()), weathered, YELLOW, 0.7)), 110)
    for x, z, r, y in ((-0.080, 0.110, 0.034, 0.690), (-0.135, 0.050, 0.030, 0.660), (-0.020, 0.140, 0.026, 0.650)):
        k.silo(x, z, 0.560, y, r, tris=90)
    # Blocks round the foot; the tall one stands behind
    for sx, sz, high in ((1, 1, 0.165), (1, -1, 0.150), (-1, 1, 0.190)):
        k.hall(at(sx * 0.335, 0.035, sz * 0.335), (0.100, high, 0.095), 0.045, "z", 0.028, door=(0.030, 0.085, 0) if sx > 0 else None, lamp=(0.090, 0.024, AMBER), tris=130)
        k.lid(at(sx * 0.335, high + 0.038, sz * 0.335), (0.056, 0.006, 0.048))
    k.hall(at(-0.340, 0.035, -0.335), (0.085, 0.430, 0.090), 0.036, "z", 0.024, lamp=(0.270, 0.080, ICE), tris=140)
    k.lid(at(-0.340, 0.468, -0.335), (0.050, 0.006, 0.055))
    k.hall(at(-0.400, 0.035, 0.0), (0.055, 0.170, 0.110), 0.030, "z", 0.026, lamp=(0.090, 0.024, AMBER), tris=110)
    k.hall(at(0.345, 0.035, 0), (0.070, 0.140, 0.080), 0.030, "z", 0.026, door=(0.042, 0.085, 0), tris=130)
    m.part("Body", "Main", lambda p: block(p - T(0.362, 0.078, 0), (0.005, 0.044, 0.044), 0.002), lambda c: (shine(c, AMBER), setattr(c, "glow", c.glow * (0.55 + 0.45 * slats(c.p[:, 1], 0.020))[:, None])), 16)
    k.ramp(0.408, 0.052, 0.010, 0.056)
    pipes = [spline([(s * 0.10, 0.10, 0.330, 0.017), (s * 0.12, 0.20, 0.345, 0.017), (s * 0.09, 0.32, 0.300, 0.017), (s * 0.05, 0.45, 0.170, 0.017)], 4) for s in (-1,)]
    m.part("Body", "Main", tubes(pipes, 0.003), lambda c: weathered(c, YELLOW, 0.8), 90)
    # What it brings up
    for n, (x, z, high, r, rx, rz) in enumerate(((0.415, 0.180, 0.120, 0.024, 8, -14), (0.385, 0.215, 0.080, 0.018, 24, 6), (0.430, -0.185, 0.105, 0.022, -10, -16), (0.050, -0.420, 0.125, 0.025, -14, 4), (0.105, -0.430, 0.085, 0.019, -18, -22), (0.000, -0.415, 0.070, 0.016, -10, 26))):
        gem(m, x, z, high, r, rx, rz, 25 * n)
    for x, z, yaw, size in ((0.110, 0.408, 85, 0.8), (-0.080, 0.408, 95, 0.8), (-0.120, -0.412, 80, 0.75)):
        k.crate(x, z, yaw, size)
    k.aerials([(-0.340, -0.300, 0.46, 0.720), (-0.370, -0.370, 0.46, 0.620), (0.160, -0.100, 0.57, 0.760), (0.110, -0.165, 0.57, 0.700), (-0.390, 0.390, 0.21, 0.470), (0.390, 0.390, 0.18, 0.360), (-0.400, 0.070, 0.20, 0.440)])


@sculpture
def human_supply_relay(m):
    """A tower on a round platform with a great tilted dish, and a ring of blue light hanging round it."""
    k = Works(m, 2.1, 0.4286)
    k.ground(0.034, 0.16, 0, 0.022)
    drum(m, 0.030, 0.118, 0.335, 18, (0.072, 0.014), AMBER, tris=300)
    drum(m, 0.110, 0.150, 0.245, 12, None, colour=GREY * 1.05, tris=200, lip=0.030)
    hoop(m, 0.262, 0.322, 0.120)
    # Buttresses, each with a lit door
    for n in range(6):
        place = at(0, 0, 0, ry=60 * n + 30)
        here = lambda p, f=place: f(p) - T(0.345, 0.030, 0)

        def shape(p, f=here):
            q = f(p)
            x, y, z = q[:, 0], q[:, 1], q[:, 2].abs()
            faces = [x - 0.062, -0.075 - x, z - 0.046, -y, y - 0.125, (x * 0.80 + y * 0.60 - 0.066), (z + y - 0.046 - 0.125 + 0.018) * 0.7071]
            out = faces[0]
            for face in faces[1:]:
                out = smax(out, face, 0.004)
            return out
        door = lambda q: step(0.017, 0.015, q[:, 2].abs()) * step(0.050, 0.047, q[:, 1]) * (q[:, 0] > 0.045)

        def paint(c, f=here):
            q = f(c.p)
            weathered(c, GREY * 1.05, 0.8)
            over(c, step(0.030, 0.027, q[:, 2].abs()) * step(0.4, 0.6, c.n[:, 1]) * step(0.030, 0.027, (q[:, 0] - 0.010).abs()), weathered, WALL * 1.3, 0.6)
            over(c, door(q), shine, AMBER)
        m.part("Body", "Main", shape, paint, 90, lambda p, f=here: -0.004 * door(f(p)))
    # The tower
    drum(m, 0.145, 0.450, 0.122, 8, (0.285, 0.105), ICE, tris=280, depth=0.014, lip=0.020, foot=0.024)
    drum(m, 0.425, 0.510, 0.170, 10, (0.445, 0.008), AMBER, tris=260, lip=0.056, bevel=0.014)
    hoop(m, 0.108, 0.150, 0.512)
    # The ring of light: a pale band between two bright lines
    band = lambda p: smax((rim(p) - 0.272).abs() - 0.0065, (p[:, 1] - 0.335).abs() - 0.024, 0.002)

    def light(c):
        line = step(0.013, 0.017, (c.p[:, 1] - 0.335).abs())
        flow = 0.5 + 0.5 * torch.sin(bearing(c.p) * 9 + 2 * torch.sin(bearing(c.p) * 4))
        shine(c, ICE)
        c.glow = mix(mix(hexa("1257c8").expand(len(c.p), 3), hexa("2f93ff").expand(len(c.p), 3), flow), hexa("c4ecff").expand(len(c.p), 3), line)
    m.part("Body", "Main", band, light, 0, None, 170, sheet=lathe([(0.2655, 0.311), (0.2785, 0.311), (0.2785, 0.359), (0.2655, 0.359)], 48))
    # Gear housing and the dish
    k.hall(at(-0.055, 0.500, 0), (0.092, 0.120, 0.082), 0.040, "z", 0.026, lamp=(0.055, 0.020, ICE), tris=120)
    k.lid(at(-0.055, 0.622, 0), (0.050, 0.006, 0.045))
    hub = at(0.075, 0.665, 0, rz=-44)
    k.slab("Body", at(0.010, 0.590, 0, rz=-44), (0.040, 0.075, 0.034), 0.016, colour=GUN, tris=60)
    wide, bend = 0.248, 1.55
    bowl = lambda q: q[:, 1] - bend * (q[:, 0] ** 2 + q[:, 2] ** 2)
    out = lambda q: length(q[:, [0, 2]])

    def dish(p):
        q = hub(p)
        lip = 0.006 * step(wide - 0.018, wide - 0.010, out(q))
        return smax((bowl(q).abs() - 0.008 - lip) / (1 + (2 * bend * out(q).clamp(max=wide)) ** 2) ** 0.5, out(q) - wide, 0.004)

    def dish_paint(c):
        q = hub(c.p)
        weathered(c, hexa("d9dcdf"), 0.45)
        a = torch.atan2(q[:, 2], q[:, 0])
        seams = torch.maximum(bump(torch.sin(a * 6) * out(q), 0.0035), bump(out(q) - 0.135, 0.0025))
        c.albedo = c.albedo * (1 - 0.45 * seams)[:, None]
        over(c, step(0.0, -0.004, bowl(q)) * step(0.10, 0.09, out(q)), weathered, GUN, 0.6)
        c.albedo = (c.albedo * 1.35).clamp(0, 1)
        c.glow = c.albedo * (0.16 * step(0, 0.004, bowl(q)))[:, None]
    centre = hub(torch.zeros(1, 3))
    axes = hub(torch.eye(3)) - centre
    world = lambda *v: tuple(((T(*v) - centre[0]) @ axes.T).tolist())
    skin = lambda r, up: (r, bend * r * r + up)
    radii = (0.0005, 0.06, 0.12, 0.18, 0.226)
    m.part("Body", "Main", dish, dish_paint, 0, None, 170, 1.2, sheet=lathe([skin(r, 0.008) for r in radii] + [skin(0.236, 0.014), skin(wide, 0.014), skin(wide, -0.012), skin(0.232, -0.012)] + [skin(r, -0.008) for r in radii[::-1]], 40, world))
    team = lambda p: smax(smax((bowl(hub(p)) - 0.010).abs() - 0.0035, (out(hub(p)) - 0.196).abs() - 0.024, 0.001), -bowl(hub(p)), 0.001) * 0.8
    m.part("Body", "Team", team, lambda c: weathered(c, TEAM, 0.45), 0, None, 170, sheet=lathe([skin(0.172, 0.0065), skin(0.172, 0.0135), skin(0.196, 0.0135), skin(0.220, 0.0135), skin(0.220, 0.0065), skin(0.196, 0.0065)], 40, world))
    m.part("Body", "Main", lambda p: cylinder(hub(p), (0, 0.010, 0), (0, 1, 0), 0.040, 0.012, 0.005), lambda c: weathered(c, STEEL, 0.5), 60)
    struts = [[(*world(0.165 * cos(a), 0.044, 0.165 * sin(a)), 0.0055), (*world(0, 0.185, 0), 0.0045)] for a in (0.5, 0.5 + 2 * pi / 3, 0.5 + 4 * pi / 3)] + [[(*world(0, 0, 0), 0.008), (*world(0, 0.150, 0), 0.006)]]
    m.part("Body", "Main", tubes(struts, 0.001), lambda c: metal(c, UNDER * 1.8, 0.6, 0.4), 0, sheet=wires(struts))
    m.part("Body", "Main", lambda p: length(p - T(*world(0, 0.185, 0))) - 0.018, lambda c: shine(c, LAMP), 50)
    # Corner posts
    for sx in (1, -1):
        for sz in (1, -1):
            k.hall(at(sx * 0.352, 0.028, sz * 0.352), (0.044, 0.130, 0.044), 0.020, "z", 0.015, lamp=(0.070, 0.016, ICE), tris=70)
    k.aerials([(0.352, 0.352, 0.150, 0.420), (0.352, -0.352, 0.150, 0.380), (-0.352, 0.352, 0.150, 0.470), (-0.352, -0.352, 0.150, 0.520), (-0.110, -0.060, 0.61, 0.840)])


@sculpture
def human_aerospace_command(m):
    """A long hangar with a roof that climbs to a wide gate, and a fighter on the pad before it."""
    k = Works(m, 4.0, 0.475)
    k.ground(0.036, 0.12, 0, 0.020)
    side, angle = -0.170, 23.0  # the middle of the hangar, and the slope of its roof
    slope = lambda x: 0.250 + 0.4245 * (x + 0.440)
    w = lambda p: (p[:, 2] - side).abs()
    under = lambda p: p[:, 1] - slope(p[:, 0])  # above 0 over the roof
    gate = lambda p: torch.stack([w(p) - 0.150, p[:, 1] - 0.345, (w(p) + p[:, 1] - 0.150 - 0.345 + 0.05) * 0.7071, -0.140 - p[:, 0]], 1).amax(1)

    def planes(*faces):
        out = faces[0]
        for f in faces[1:]:
            out = smax(out, f, 0.005)
        return out

    def walls(p):
        d = planes(p[:, 0] - 0.150, -0.430 - p[:, 0], w(p) - 0.226, (under(p) + 0.035) * 0.92, 0.030 - p[:, 1])
        return smax(d, -gate(p), 0.003)

    def wall_paint(c):
        weathered(c, WALL, 0.7)
        c.albedo = c.albedo * (1 - 0.45 * slats(c.p[:, 0], 0.040) * (w(c.p) > 0.215))[:, None]
        outside = step(0.215, 0.220, w(c.p))
        row = step(0.018, 0.015, (c.p[:, 1] - 0.130).abs()) * step(-0.1, 0.1, torch.sin(c.p[:, 0] * 52))
        over(c, outside * row, shine, AMBER)
        inside = step(0.004, 0.0, gate(c.p)) * (c.p[:, 0] < 0.145)
        deep = step(-0.02, -0.12, c.p[:, 0])
        rows = torch.maximum(step(0.55, 0.75, torch.sin((c.p[:, 2] - side) * 84 + pi / 2)) * step(-0.132, -0.136, c.p[:, 0]), step(0.7, 0.85, torch.sin(c.p[:, 0] * 74)) * step(0.144, 0.147, w(c.p)))
        strips = rows * step(0.060, 0.065, c.p[:, 1]) * step(0.290, 0.285, c.p[:, 1])
        over(c, strips * inside, shine, ICE)
        c.glow = c.glow + ICE * (0.10 * inside * (0.4 + 0.6 * deep))[:, None]
    m.part("Body", "Main", walls, wall_paint, 260, lambda p: -0.004 * slats(p[:, 0], 0.040) * (w(p) > 0.215), 140)

    # The roof: one long plate with cut edges, folded down over the gate as a visor
    lines = lambda p: torch.maximum(bump((p[:, 0] / 0.115) % 1 - 0.5, 0.030), bump(w(p) - 0.165, 0.004))

    def roof(p):
        top = under(p) * 0.92
        return planes(top, (torch.minimum(slope(p[:, 0]) - 0.067, T(0.378)) - p[:, 1]) * 0.92, w(p) - 0.255, (top + w(p) - 0.255 + 0.050) * 0.7071, -0.450 - p[:, 0], p[:, 0] - 0.255, (p[:, 0] - 0.255) * 0.55 + (p[:, 1] - 0.415) * 0.835)
    m.part("Body", "Main", roof, lambda c: (weathered(c, GREY * 1.08, 0.8), setattr(c, "albedo", c.albedo * (1 - 0.5 * lines(c.p))[:, None]),
                                            over(c, step(0.0, 0.2, -c.n[:, 1] - 0.4), weathered, WALL, 0.6)), 300, lambda p: -0.004 * lines(p), 150)
    k.slab("Body", at(0.258, 0.393, side), (0.010, 0.012, 0.200), 0.005, colour=GUN, tris=40, light=lambda q: step(0.006, 0.004, q[:, 1].abs()) * step(0.0, 0.2, torch.sin(q[:, 2] * 60)))
    for s in (1, -1):  # panels up the roof, and the pale piers of the gate
        for x in (-0.300, -0.060):
            k.lid(at(x, slope(x) + 0.002, side + s * 0.105, rz=angle), (0.100, 0.007, 0.048), 60)
        k.hall(at(0.118, 0.030, side + s * 0.200), (0.062, 0.400, 0.050), 0.018, "x", 0.020, tris=130)
        k.slab("Body", at(-0.170, 0.095, side + s * 0.236, rx=-s * 16), (0.230, 0.070, 0.020), 0.020, colour=GREY, tris=70)
    visor = at(0.196, 0.455, side, rz=-33.4)
    k.lid(visor, (0.050, 0.008, 0.150), 60)
    m.part("Body", "Main", lambda p: smax((visor(p)[:, 1] - 0.010).abs() - 0.005, wings(torch.stack([-visor(p)[:, 0], visor(p)[:, 2]], 1), 0.052), 0.001), lambda c: weathered(c, hexa("f0f3f6"), 0.2), 130, None, 170, 1.3)
    k.banner(at(0.186, 0.330, side + 0.200), 0.036, 0.170)
    k.banner(at(0.186, 0.330, side - 0.200), 0.036, 0.170)
    k.ramp(0.150, 0.140, 0.020, 0.230, side)
    # Machinery along the ridge
    for x, high in ((-0.350, 0.070), (-0.190, 0.085)):
        k.hall(at(x, slope(x) - 0.030, side), (0.052, high + 0.020, 0.050), 0.022, "z", 0.018, lamp=(0.060, 0.014, ICE), tris=90)
    # The pad and the fighter
    spot, size = (0.235, 0.040, 0.268), 0.250
    far = lambda p: length(p[:, [0, 2]] - T(0.235, 0.268))

    def pad(c):
        weathered(c, hexa("4a4f57"), 0.9)
        over(c, bump(far(c.p) - 0.180, 0.006), weathered, hexa("e8ecef"), 0.6)
        over(c, bump(c.p[:, 2] - 0.268, 0.005) * step(0.02, 0.04, far(c.p)), weathered, YELLOW, 0.8)
        over(c, step(0.0, 0.006, far(c.p) - 0.190) * step(0.2, 0.4, torch.sin(torch.atan2(c.p[:, 2] - 0.268, c.p[:, 0] - 0.235) * 12)), shine, ICE)
    m.part("Body", "Main", lambda p: smax(far(p) - 0.202, (p[:, 1] - 0.030).abs() - 0.013, 0.003), pad, 110, None, 130, 1.2)
    lift = 0.034
    fighter(Placed(m, lambda p: (p - T(spot[0], spot[1] + lift, spot[2])) / size, size, "Body", 0.42, 1.2))
    for x, z in ((0.345, 0), (0.175, 0.050), (0.175, -0.050)):
        k.slab("Body", at(x, 0.055, spot[2] + z), (0.007, 0.024, 0.006), 0.003, colour=GUN, tris=30, groove=0)
    # Tower and stores behind it
    k.hall(at(-0.320, 0.030, 0.320), (0.085, 0.330, 0.085), 0.030, "z", 0.026, lamp=(0.170, 0.060, ICE), tris=130)
    k.hall(at(-0.320, 0.345, 0.320), (0.105, 0.085, 0.105), 0.030, "z", 0.016, lamp=(0.040, 0.020, ICE), tris=120)
    k.lid(at(-0.320, 0.432, 0.320), (0.070, 0.006, 0.070))
    k.hall(at(-0.120, 0.030, 0.355), (0.085, 0.140, 0.080), 0.040, "x", 0.028, lamp=(0.075, 0.022, AMBER), tris=120)
    k.lid(at(-0.120, 0.173, 0.355), (0.055, 0.006, 0.036))
    k.hall(at(-0.350, 0.030, 0.150), (0.075, 0.150, 0.060), 0.030, "x", 0.024, lamp=(0.080, 0.022, AMBER), tris=110)
    k.silo(-0.140, 0.165, 0.030, 0.200, 0.050, tris=120)
    for x, z, yaw, size_ in ((0.020, 0.420, 10, 0.75), (-0.020, 0.130, 60, 0.70), (0.402, -0.415, 20, 0.9), (0.330, -0.425, 80, 0.7)):
        k.crate(x, z, yaw, size_)
    k.aerials([(-0.350, 0.350, 0.43, 0.660), (-0.280, 0.280, 0.43, 0.580), (-0.350, side + 0.02, 0.34, 0.600), (-0.200, side - 0.03, 0.42, 0.680), (-0.170, side + 0.03, 0.42, 0.600), (-0.410, 0.120, 0.18, 0.420), (0.060, side - 0.230, 0.40, 0.560)])


# --- aircraft ---------------------------------------------------------------------------------

def fighter(m):
    """The Interceptor, nose towards +x, about 1.6 long. Also stands on the pad of the Aerospace Command."""
    k = Trooper(m)
    body = hull([(-0.70, 0.052, 0.128, 0.050, 0.045), (-0.45, 0.098, 0.125, 0.078, 0.070), (-0.10, 0.122, 0.122, 0.088, 0.085), (0.18, 0.106, 0.118, 0.076, 0.078), (0.42, 0.072, 0.108, 0.052, 0.056), (0.64, 0.036, 0.096, 0.030, 0.034), (0.80, 0.004, 0.086, 0.005, 0.007)], 2.4)
    seams = lambda p: torch.maximum(bump((p[:, 0] / 0.17) % 1 - 0.5, 0.016), bump(p[:, 1] - 0.112, 0.0022))

    def skin(c):
        weathered(c, PLATE * 1.08, 0.45)
        c.albedo = c.albedo * (1 - 0.45 * seams(c.p))[:, None]
        over(c, step(0.085, 0.078, c.p[:, 1]) * step(0.62, 0.60, c.p[:, 0]), weathered, STEEL, 0.6)
        over(c, step(0.690, 0.694, c.p[:, 0]), weathered, GUN, 0.4)
    m.part("Body", "Main", body, skin, 760, lambda p: -0.0025 * seams(p), 170, 1.2)
    spine = lambda p: torch.stack([p[:, 2].abs() - 0.028 - 0.05 * step(0.0, -0.45, p[:, 0]), 0.16 - p[:, 1], p[:, 0] + 0.02, -0.60 - p[:, 0]], 1).amax(1)
    k.inlay("Body", body, spine, 90)
    # Shoulders that blend the wings into the hull
    for s in (1, -1):
        shape, _ = vane((0, 0.128, s * 0.055), s, -3, [(0.52, 0.0), (0.08, 0.125), (-0.52, 0.125), (-0.56, 0.0)], (0.036, 0.024))
        m.part("Body", "Main", shape, lambda c: weathered(c, PLATE * 0.96, 0.5), 110)
    # Canopy
    dome = lambda p: ellipsoid(p, (0.195, 0.172, 0), (0.185, 0.068, 0.056))
    m.part("Body", "Main", dome, glazed(lambda p: torch.maximum(step(0.010, 0.007, (p[:, 0] - 0.215).abs()), torch.maximum(step(0.008, 0.005, (p[:, 0] - 0.080).abs()), step(0.010, 0.006, dome(p + T(0, 0.012, 0)).abs() * 0 + (p[:, 1] - 0.176).abs())))), 170, None, 130, 1.4)
    k.slab("Body", at(-0.085, 0.206, 0, rz=8), (0.110, 0.022, 0.034), 0.016, (0.0, 0.5), tris=60, colour=PLATE)
    # Jets: a scoop in front, a lit nozzle behind
    for n, s in ((1, 1), (2, -1)):
        f = along((-0.770, 0.112, s * 0.158), (0.040, 0.112, s * 0.158), (0, 1, 0))
        nacelle = hull([(-0.60, 0.066, 0.112, 0.066, 0.066), (-0.30, 0.080, 0.112, 0.078, 0.078), (0.02, 0.066, 0.112, 0.060, 0.066), (0.060, 0.056, 0.112, 0.050, 0.056)], 3.0)
        off = T(0, 0, s * 0.158)
        mouth = lambda p, o=off: step(0.052, 0.058, p[:, 0]) * step(0.044, 0.040, length((p - o)[:, 1:] - T(0.112, 0)))
        m.part("Body", "Main", lambda p, g=nacelle, o=off: g(p - o), lambda c, mo=mouth: (weathered(c, PLATE * 0.92, 0.6), over(c, step(0.030, 0.034, c.p[:, 0]), weathered, GUN, 0.6), over(c, mo(c.p), metal, UNDER * 0.5, 0.1, 0.1),
                                                                       over(c, step(0.012, 0.009, (c.p[:, 0] + 0.42).abs()), weathered, STEEL, 0.6)), 170, lambda p, mo=mouth: -0.012 * mo(p), 120)
        k.pipe("Body", f, 0, 0, 0.205, 0.405, 0.060, 0.76, GUN, 130, light=hexa("8fdcff"), rings=(0.24, 0.30, 0.39), trim=STEEL, flare=-0.12)
        m.node(f"Jet_{n}", (-0.775, 0.112, s * 0.158))
    # Wings, swept and drooping a little
    for node, s in (("WingL", -1), ("WingR", 1)):
        m.node(node, (-0.16, 0.122, s * 0.165))
        shape, frame = vane((0, 0.122, s * 0.165), s, -4, [(0.120, 0.0), (-0.415, 0.585), (-0.560, 0.585), (-0.455, 0.0)], (0.024, 0.008))

        def cover(c, frame=frame):
            x, up, out, edge = frame(c.p)
            weathered(c, PLATE * 1.04, 0.5)
            groove = torch.maximum(bump(x + 0.395 + 0.13 * out, 0.0030), torch.maximum(bump(out - 0.130, 0.0026), bump(out - 0.440, 0.0026)))
            c.albedo = c.albedo * (1 - 0.5 * groove)[:, None]
            lead = step(-0.030, -0.026, edge) * (x > -0.44 + 0.2 * (0.585 - out))
            over(c, lead, weathered, GUN, 0.6)
        m.part(node, "Main", shape, cover, 170, None, 130, 1.2)
        panel = lambda p, frame=frame: torch.stack([frame(p)[3] + 0.044, 0.155 - frame(p)[2], frame(p)[2] - 0.520, -frame(p)[1]], 1).amax(1)
        k.inlay(node, shape, panel, 80)
        tip = [[(-0.360, 0.080, s * 0.752, 0.004), (-0.420, 0.080, s * 0.752, 0.013), (-0.590, 0.080, s * 0.752, 0.011), (-0.640, 0.080, s * 0.752, 0.004)]]
        m.part(node, "Main", tubes(tip), lambda c: (weathered(c, GUN, 0.5), over(c, step(-0.402, -0.398, c.p[:, 0]), shine, LAMP)), 70)
        # Fins leaning outwards
        fin, frame = vane((0, 0.160, s * 0.150), s, 62, [(-0.330, 0.0), (-0.590, 0.255), (-0.700, 0.255), (-0.660, 0.0)], (0.013, 0.006))
        m.part("Body", "Main", fin, lambda c: weathered(c, PLATE, 0.5), 90, None, 120)
        k.inlay("Body", fin, lambda p, frame=frame: torch.maximum(frame(p)[3] + 0.020, 0.060 - frame(p)[2]), 70, 0.004)
    # Guns under the nose
    for n, s in ((1, -1), (2, 1)):
        gun = [[(0.300, 0.066, s * 0.050, 0.020), (0.500, 0.062, s * 0.048, 0.017)], [(0.500, 0.062, s * 0.048, 0.010), (0.690, 0.060, s * 0.046, 0.009)]]
        m.part("Body", "Main", tubes(gun, 0.002), lambda c: (weathered(c, GUN * 0.8, 0.6), over(c, step(0.668, 0.671, c.p[:, 0]), shine, AMBER)), 80, None, 130)
        m.node(f"Muzzle_{n}", (0.700, 0.060, s * 0.046))


@sculpture
def human_interceptor(m):
    """A white arrowhead with swept wings and two jets."""
    m.scale = 1.95, 1.95, 1.95
    m.reach = 1.15
    fighter(m)
    sized(m, {"Jet_1": 0.20, "Jet_2": 0.20})


@sculpture
def human_thunderhawk(m):
    """A dark gunship as broad as it is long, carried by a fan at each corner."""
    m.scale = 2.3, 2.3, 2.3
    m.thrift = 0.80
    m.reach = 1.2
    k = Trooper(m)
    body = hull([(-0.80, 0.125, 0.305, 0.062, 0.055), (-0.58, 0.185, 0.290, 0.105, 0.110), (-0.25, 0.232, 0.275, 0.145, 0.165), (0.15, 0.236, 0.275, 0.148, 0.168), (0.45, 0.212, 0.255, 0.120, 0.145), (0.68, 0.158, 0.222, 0.074, 0.100), (0.80, 0.112, 0.205, 0.040, 0.062)], 4.0)
    seams = lambda p: torch.maximum(bump((p[:, 0] / 0.20) % 1 - 0.5, 0.014), torch.maximum(bump(p[:, 1] - 0.250, 0.0026), bump(p[:, 2].abs() - 0.105, 0.0026)))

    def skin(c):
        weathered(c, DUSK, 0.7)
        c.albedo = c.albedo * (1 - 0.5 * seams(c.p))[:, None]
        over(c, step(0.170, 0.166, c.p[:, 1]), weathered, UNDER * 1.5, 0.6)
    m.part("Body", "Main", body, skin, 700, lambda p: -0.003 * seams(p), 150, 1.1)
    # Pale armour laid over it, and the colour of its side down the back
    k.slab("Body", at(-0.060, 0.424, 0, rz=1), (0.190, 0.022, 0.160), 0.020, tris=70)
    k.slab("Body", at(-0.060, 0.447, 0, rz=1), (0.150, 0.008, 0.115), 0.012, tris=60, team=True)
    k.slab("Body", at(-0.470, 0.392, 0, rz=9), (0.160, 0.024, 0.125), 0.020, tris=60, colour=GUN, inset=lambda q: slats(q[:, 0], 0.040) * step(0.088, 0.084, q[:, 2].abs()))
    k.slab("Body", at(0.690, 0.215, 0, rz=-24), (0.105, 0.030, 0.125), 0.028, (0.0, 0.0), tris=80, colour=PLATE)
    for s in (1, -1):
        k.slab("Body", at(0.330, 0.250, s * 0.222, ry=s * 8), (0.180, 0.070, 0.016), 0.022, tris=60, colour=PLATE)
        k.slab("Body", at(0.330, 0.250, s * 0.239, ry=s * 8), (0.130, 0.036, 0.007), 0.012, tris=50, team=True)
        k.slab("Body", at(-0.400, 0.260, s * 0.215, ry=-s * 7), (0.150, 0.060, 0.014), 0.020, tris=50, colour=GUN)
    # Stepped cockpit: gunner in front, pilot above
    for x, y, a in ((0.520, 0.315, (0.135, 0.062, 0.082)), (0.305, 0.390, (0.150, 0.080, 0.095))):
        glass = lambda p, x=x, y=y, a=a: ellipsoid(p, (x, y, 0), a)
        m.part("Body", "Main", glass, glazed(lambda p, x=x, y=y: torch.maximum(step(0.009, 0.006, (p[:, 0] - x - 0.030).abs()), torch.maximum(step(0.008, 0.005, p[:, 2].abs()), step(0.010, 0.007, (p[:, 1] - y - 0.012).abs())))), 150, None, 120, 1.3)
    # Fans on stub wings
    for n, (sx, s) in enumerate(((1, -1), (1, 1), (-1, -1), (-1, 1)), 1):
        spot = (sx * 0.475, 0.300, s * 0.500)
        fan(m, k, f"Rotor_{n}", spot, 0.186, 0.252, 0.050, shell=DUSK * 1.15, blades=6, light=ICE, glow=0.55)
        k.slab("Body", at(sx * 0.420, 0.300, s * 0.235), (0.085, 0.036, 0.075), 0.022, tris=50, colour=GUN)
        k.slab("Body", at(sx * 0.420, 0.335, s * 0.225), (0.056, 0.010, 0.060), 0.008, tris=40, colour=YELLOW)
    # Rocket pods between them
    for n, s in ((1, -1), (2, 1)):
        k.slab("Body", at(0, 0.305, s * 0.250), (0.110, 0.022, 0.110), 0.014, tris=50, colour=GUN)
        pod = at(-0.035, 0.265, s * 0.385)
        tube = lambda q: length(torch.stack([(q[:, 1] / 0.050).round().clamp(-1, 1) * 0.050 - q[:, 1], ((q[:, 2] / 0.050).round().clamp(-1, 1)) * 0.050 - q[:, 2]], 1))
        k.slab("Body", pod, (0.190, 0.084, 0.086), 0.026, tris=90, colour=PLATE, inset=lambda q: step(0.021, 0.018, tube(q)) * (q[:, 0].abs() > 0.18))
        k.slab("Body", lambda p, f=pod: f(p) - T(-0.02, 0.084, 0), (0.120, 0.008, 0.052), 0.010, tris=50, team=True)
        cones = [[(0.110, 0.265 + y, s * 0.385 + z, 0.017), (0.162, 0.265 + y, s * 0.385 + z, 0.015), (0.194, 0.265 + y, s * 0.385 + z, 0.002)] for y in (-0.050, 0, 0.050) for z in (-0.050, 0, 0.050)]
        m.part("Body", "Main", tubes(cones, 0.001), lambda c: (weathered(c, hexa("e2701c"), 0.3), setattr(c, "glow", hexa("ff7a1c").expand(len(c.p), 3) * 0.25)), 0, sheet=wires(cones, 6))
        m.node(f"Muzzle_{n}", (0.200, 0.265, s * 0.385))
        # Twin tail and exhausts
        fin, frame = vane((0, 0.330, s * 0.140), s, 74, [(-0.480, 0.0), (-0.690, 0.255), (-0.830, 0.255), (-0.800, 0.0)], (0.018, 0.010))
        m.part("Body", "Main", fin, lambda c: weathered(c, DUSK * 1.1, 0.6), 80, None, 120)
        k.inlay("Body", fin, lambda p, frame=frame: torch.maximum(frame(p)[3] + 0.022, 0.085 - frame(p)[2]), 60, 0.005)
        f = along((-0.875, 0.300, s * 0.140), (-0.600, 0.290, s * 0.140), (0, 1, 0))
        k.pipe("Body", f, 0, 0, -0.10, 0.137, 0.066, 0.74, GUN, 120, light=hexa("8fdcff"), rings=(0.02, 0.08, 0.125), trim=STEEL)
        m.node(f"Jet_{n}", (-0.880, 0.300, s * 0.140))
        k.slab("Body", at(0.05, 0.095, s * 0.140), (0.300, 0.016, 0.022), 0.010, tris=40, colour=GUN)  # skids
    # Chin turret
    m.node("Turret", (0.560, 0.100, 0))
    m.part("Turret", "Main", lambda p: ellipsoid(p, (0.560, 0.080, 0), (0.078, 0.070, 0.078)), lambda c: (weathered(c, GUN, 0.6), over(c, step(0.010, 0.007, (c.p[:, 1] - 0.085).abs()), weathered, YELLOW, 0.6)), 110)
    for s in (1, -1):
        gun = [[(0.580, 0.068, s * 0.032, 0.022), (0.700, 0.066, s * 0.032, 0.020)], [(0.700, 0.066, s * 0.032, 0.013), (0.880, 0.064, s * 0.032, 0.012)], [(0.850, 0.064, s * 0.032, 0.017), (0.885, 0.064, s * 0.032, 0.017)]]
        m.part("Turret", "Main", tubes(gun, 0.001), lambda c: weathered(c, UNDER * 1.6, 0.6), 80, None, 130)
    sized(m, {"Jet_1": 0.28, "Jet_2": 0.28})


# --- workers ----------------------------------------------------------------------------------

@sculpture
def human_engineer_drone(m):
    """A small white hull hung under four ringed rotors, with one long arm in front and three claws dangling."""
    k = Trooper(m)
    body = hull([(-0.270, 0.075, 0.745, 0.060, 0.060), (-0.16, 0.130, 0.745, 0.105, 0.105), (0.04, 0.155, 0.735, 0.130, 0.120), (0.20, 0.130, 0.715, 0.110, 0.110), (0.285, 0.088, 0.700, 0.070, 0.080)], 3.4)
    face = lambda p: torch.stack([p[:, 2].abs() - 0.074, (p[:, 1] - 0.705).abs() - 0.046, 0.225 - p[:, 0]], 1).amax(1)

    def skin(c):
        weathered(c, PLATE * 1.05, 0.5)
        lines = torch.maximum(bump(c.p[:, 0] - 0.110, 0.0028), bump(c.p[:, 0] + 0.120, 0.0028))
        c.albedo = c.albedo * (1 - 0.5 * lines)[:, None]
        over(c, step(0.672, 0.668, c.p[:, 1] + 0.10 * c.p[:, 0].clamp(min=0)), weathered, GUN, 0.6)
        over(c, step(0.016, 0.012, face(c.p)), weathered, UNDER * 1.4, 0.4)
        over(c, step(0.002, -0.002, face(c.p)), shine, GLASS)
        c.glow = c.glow * (0.7 + 0.8 * bump((c.p[:, 1] + 0.7 * c.p[:, 2]) % 0.09 - 0.045, 0.012))[:, None]
    m.part("Body", "Main", body, skin, 420, lambda p: -0.005 * step(0.002, -0.002, face(p)), 120, 1.3)
    k.inlay("Body", body, lambda p: torch.stack([p[:, 2].abs() - 0.072, 0.78 - p[:, 1], (p[:, 0] + 0.005).abs() - 0.095], 1).amax(1), 60)
    for s in (1, -1):
        cap = lambda p, s=s: ellipsoid(p, (0.010, 0.715, s * 0.160), (0.088, 0.078, 0.050))
        m.part("Body", "Main", cap, lambda c, s=s: (weathered(c, PLATE, 0.5), over(c, step(0.036, 0.032, length(c.p[:, :2] - T(0.010, 0.710))), shine, GLASS)), 110)
        k.inlay("Body", cap, lambda p: torch.maximum(0.728 - p[:, 1], (p[:, 0] - 0.010).abs() - 0.050), 44)
    for n, (sx, s) in enumerate(((1, -1), (1, 1), (-1, -1), (-1, 1)), 1):
        spot = (sx * 0.350, 0.935, s * 0.385)
        fan(m, k, f"Rotor_{n}", spot, 0.162, 0.208, 0.026, shell=PLATE * 1.08, blades=4, band=0.15)
        strut = [[(sx * 0.090, 0.780, s * 0.080, 0.032), (sx * 0.160, 0.870, s * 0.190, 0.024)], [(sx * 0.160, 0.870, s * 0.190, 0.024), (sx * 0.232, 0.920, s * 0.268, 0.020)]]
        m.part("Body", "Main", tubes(strut, 0.004), lambda c: weathered(c, GUN, 0.6), 60)
    # The long arm, like the Rover's: shoulder, elbow, wrist, and a claw of two fingers
    shoulder, elbow, wrist = (0.200, 0.625, 0), (0.440, 0.600, 0), (0.590, 0.375, 0)
    m.node("Arm", shoulder)
    m.node("Fore", elbow, "Arm")
    m.node("Tool", wrist, "Fore")

    def joint(node, spot, r, w, lit):
        m.part(node, "Main", lambda p: cylinder(p, spot, (0, 0, 1), r, w, 0.007), lambda c: (weathered(c, GUN, 0.6), over(c, step(0.60 * r, 0.54 * r, length(c.p[:, :2] - T(*spot[:2]))), weathered, AZURE if lit else YELLOW)), 70)
    joint("Arm", shoulder, 0.046, 0.050, True)
    joint("Fore", elbow, 0.042, 0.046, True)
    joint("Tool", wrist, 0.034, 0.040, False)
    upper, fore = along(elbow, shoulder, (0, 1, 0)), along(elbow, wrist)
    k.slab("Arm", upper, (0.030, 0.085, 0.032), 0.014, colour=GUN, tris=50)
    sleeve = k.slab("Fore", fore, (0.042, 0.092, 0.044), 0.020, (0.06, 0.06), tris=70)
    k.inlay("Fore", sleeve, lambda p: torch.maximum(fore(p)[:, 1].abs() - 0.056, 0.026 - fore(p)[:, 0].abs()), 60)
    m.part("Arm", "Main", tubes([[(0.250, 0.672, 0, 0.014), (0.340, 0.668, 0, 0.014)], [(0.340, 0.668, 0, 0.008), (0.430, 0.650, 0, 0.008)]], 0.002), lambda c: metal(c, YELLOW, 0.6, 0.5), 50)
    palm = at(0.605, 0.330, 0, rz=16)
    k.slab("Tool", palm, (0.038, 0.038, 0.066), 0.020, tris=50)
    for name, s in (("ClawL", -1), ("ClawR", 1)):
        hinge = (0.612, 0.300, s * 0.056)
        m.node(name, hinge, "Tool")
        prong = tubes([[(*hinge, 0.027), (0.628, 0.240, s * 0.104, 0.032), (0.652, 0.165, s * 0.098, 0.027), (0.674, 0.100, s * 0.056, 0.016), (0.682, 0.060, s * 0.006, 0.003)]], 0.012)
        m.part(name, "Main", prong, lambda c: (weathered(c, PLATE * 1.05, 0.7), over(c, step(0.280, 0.285, c.p[:, 1]), weathered, GUN, 0.6),
                                               over(c, step(0.170, 0.174, c.p[:, 1]) * step(0.240, 0.236, c.p[:, 1]) * step(0.088, 0.092, c.p[:, 2].abs()), weathered, AZURE, 0.6)), 110, density=1.2)
    # Three small claws that hang under the hull
    for a, b, e, way in (((0.030, 0.640, 0.115), (0.070, 0.500, 0.215), (0.090, 0.400, 0.225), (0.25, 1)), ((0.030, 0.640, -0.115), (0.070, 0.500, -0.215), (0.090, 0.400, -0.225), (0.25, -1)), ((-0.150, 0.655, 0), (-0.270, 0.520, 0), (-0.300, 0.415, 0), (-1, 0))):
        m.part("Body", "Main", tubes([[(*a, 0.028), (*b, 0.024)], [(*b, 0.030), (*b, 0.0301)] if False else [(*b, 0.026), (*e, 0.020)]], 0.004), lambda c: weathered(c, GUN, 0.6), 60)
        fx, fz = way
        size = (fx * fx + fz * fz) ** 0.5
        fx, fz = fx / size, fz / size
        fingers = []
        for t, out in ((0, 0.050), (2.5, 0.046), (-2.5, 0.046)):
            dx, dz = fx * cos(t) - fz * sin(t), fz * cos(t) + fx * sin(t)
            fingers.append([(*e, 0.020), (e[0] + dx * out, e[1] - 0.060, e[2] + dz * out, 0.020), (e[0] + dx * out * 0.9, e[1] - 0.115, e[2] + dz * out * 0.9, 0.013), (e[0] + dx * out * 0.2, e[1] - 0.160, e[2] + dz * out * 0.2, 0.002)])
        m.part("Body", "Main", tubes(fingers, 0.008), lambda c, y=e[1]: (weathered(c, PLATE * 1.05, 0.6), over(c, step(y - 0.018, y - 0.012, c.p[:, 1]), weathered, AZURE, 0.5)), 110, None, 120)


@sculpture
def human_survey_scout(m):
    """A slim buggy, all windscreen and nose, with a tall aerial and a dish that listens."""
    k = Trooper(m)
    axle, tyre, track = 0.165, 0.165, 0.300
    m.nodes["Body"] = (0, axle, 0)
    for name, x, s in (("Wheel_FL", 0.375, -1), ("Wheel_FR", 0.375, 1), ("Wheel_BL", -0.345, -1), ("Wheel_BR", -0.345, 1)):
        z = s * track
        m.node(name, (x, axle, z))
        out = lambda p, x=x: length(p[:, :2] - T(x, axle))
        turn = lambda p, x=x: torch.atan2(p[:, 1] - axle, p[:, 0] - x)
        lugs = lambda p, z=z, out=out, turn=turn: step(-0.2, 0.3, torch.sin(turn(p) * 18 + 2.4 * ((p[:, 2] - z) / 0.05).abs())) * step(0.128, 0.136, out(p))
        wide = lambda p, z=z, s=s: (p[:, 2] - z) * s
        m.part(name, "Main", lambda p, out=out, wide=wide: smax(smax(out(p) - tyre, wide(p).abs() - 0.052, 0.024), (0.098 - out(p)).minimum(wide(p) + 0.052), 0.005),
               lambda c, lugs=lugs: (metal(c, UNDER * 1.15, 0.05, 0.4), setattr(c, "albedo", c.albedo * (0.62 + 0.55 * lugs(c.p))[:, None])), 210, lambda p, lugs=lugs: 0.009 * (lugs(p) - 1), 120)
        spokes = lambda p, out=out, turn=turn: step(0.45, 0.65, torch.cos(turn(p) * 6)) * step(0.086, 0.083, out(p))
        m.part(name, "Main", lambda p, x=x, z=z, s=s: cylinder(p, (x, axle, z + s * 0.004), (0, 0, 1), 0.102, 0.036, 0.008),
               lambda c, out=out, spokes=spokes: (weathered(c, UNDER * 1.5, 0.5), over(c, spokes(c.p), weathered, AZURE * 1.15, 0.5), over(c, step(0.086, 0.089, out(c.p)), weathered, PLATE, 0.6), over(c, step(0.026, 0.023, out(c.p)), shine, LAMP)), 90,
               lambda p, spokes=spokes, out=out: 0.007 * spokes(p) + 0.007 * step(0.086, 0.089, out(p)))
        arms = [[(x - 0.055, 0.260, s * 0.110, 0.015), (x, axle + 0.012, s * 0.262, 0.017)], [(x + 0.055, 0.225, s * 0.110, 0.015), (x, axle - 0.010, s * 0.262, 0.017)]]
        m.part("Body", "Main", tubes(arms, 0.003), lambda c: weathered(c, UNDER * 1.7, 0.5), 50)
        spring = [[(x - 0.030, 0.350, s * 0.130, 0.020), (x - 0.005, 0.200, s * 0.232, 0.020)]]
        m.part("Body", "Main", tubes(spring), lambda c: (weathered(c, AZURE, 0.4), setattr(c, "albedo", c.albedo * (1 - 0.6 * slats(c.p[:, 1], 0.022))[:, None])), 36)

        def guard(p, x=x, s=s, out=out):  # a thin mudguard hugging the wheel
            return smax(smax((out(p) - 0.206).abs() - 0.011, (p[:, 2] * s - track).abs() - 0.062, 0.006), axle + 0.085 - p[:, 1] - 0.12 * (p[:, 0] - x).abs(), 0.004)
        m.part("Body", "Main", guard, lambda c: weathered(c, PLATE, 0.6), 200)
        k.inlay("Body", guard, lambda p, x=x, s=s, out=out: torch.stack([(p[:, 2] * s - track).abs() - 0.034, 0.206 - out(p), axle + 0.110 - p[:, 1]], 1).amax(1), 100, 0.008)
        m.part("Body", "Main", tubes([[(x, 0.355, s * 0.130, 0.013), (x, 0.366, s * 0.262, 0.012)]]), lambda c: weathered(c, UNDER * 1.6, 0.5), 24)
    # Hull: low in front, rising to the back
    body = hull([(-0.520, 0.105, 0.340, 0.060, 0.070), (-0.36, 0.150, 0.345, 0.085, 0.095), (-0.08, 0.172, 0.345, 0.115, 0.105), (0.16, 0.165, 0.310, 0.095, 0.085), (0.38, 0.142, 0.262, 0.052, 0.062), (0.545, 0.110, 0.225, 0.016, 0.040)], 4.0)
    pane = lambda p: torch.stack([p[:, 2].abs() - 0.118 + 0.10 * (p[:, 0] - 0.05).clamp(min=0), 0.045 - p[:, 0], p[:, 0] - 0.415, 0.270 - p[:, 1]], 1).amax(1)

    def skin(c):
        weathered(c, PLATE * 1.05, 0.55)
        lines = torch.maximum(bump(c.p[:, 0] + 0.225, 0.0028), bump(c.p[:, 0] - 0.460, 0.0024))
        c.albedo = c.albedo * (1 - 0.5 * lines)[:, None]
        over(c, step(0.285, 0.280, c.p[:, 1] + 0.16 * c.p[:, 0]), weathered, GUN, 0.6)
        over(c, step(0.014, 0.010, pane(c.p)), weathered, UNDER * 1.4, 0.4)
        over(c, step(0.002, -0.002, pane(c.p)), shine, GLASS, 0.85)
        gleam = bump((c.p[:, 0] + 0.6 * c.p[:, 2]) % 0.17 - 0.08, 0.018)
        c.glow = c.glow * (0.70 + 0.35 * step(0.40, 0.05, c.p[:, 0]))[:, None] + (step(0.002, -0.002, pane(c.p)) * gleam * 0.28)[:, None]
    m.part("Body", "Main", body, skin, 520, lambda p: -0.004 * step(0.002, -0.002, pane(p)), 130, 1.3)
    k.slab("Body", at(0.525, 0.205, 0), (0.026, 0.026, 0.125), 0.012, colour=GUN, tris=50)
    for s in (1, -1):
        m.part("Body", "Main", lambda p, s=s: block(p - T(0.549, 0.212, s * 0.082), (0.006, 0.011, 0.028), 0.004), lambda c: shine(c, LAMP), 24)
        k.inlay("Body", body, lambda p, s=s: torch.stack([(p[:, 0] + 0.05).abs() - 0.130, (p[:, 1] - 0.365).abs() - 0.026, 0.12 - p[:, 2] * s], 1).amax(1), 40)
        m.part("Body", "Main", lambda p, s=s: block(p - T(-0.522, 0.345, s * 0.070), (0.006, 0.012, 0.022), 0.004), lambda c: shine(c, hexa("ff4a1e"), 0.8), 20)
    # A small cabin far back under a jutting roof
    cab = at(-0.130, 0.500, 0)
    window = lambda q: torch.maximum(step(0.004, 0.0, torch.maximum(q[:, 2].abs() - 0.082, (q[:, 1] - 0.010).abs() - 0.034)) * (q[:, 0].abs() > 0.06),
                                     step(0.004, 0.0, torch.maximum(q[:, 0].abs() - 0.056, (q[:, 1] - 0.010).abs() - 0.034)) * (q[:, 2].abs() > 0.08))
    m.part("Body", "Main", lambda p: block(cab(p), (0.100, 0.070, 0.122), 0.026, (0.30, 0.22), bevel=0.004), lambda c: (weathered(c, PLATE, 0.6), over(c, window(cab(c.p)), shine, GLASS, 0.9)), 110, lambda p: -0.005 * window(cab(p)), 110, 1.3)
    lid = at(-0.115, 0.578, 0, rz=3)
    roof = k.slab("Body", lid, (0.135, 0.015, 0.118), 0.018, tris=60)
    k.inlay("Body", roof, lambda p: torch.stack([lid(p)[:, 0].abs() - 0.095, lid(p)[:, 2].abs() - 0.076, -lid(p)[:, 1]], 1).amax(1), 44)
    # The dish on its mast
    m.part("Body", "Main", tubes([[(-0.390, 0.400, 0.085, 0.022), (-0.390, 0.470, 0.085, 0.020)], [(-0.390, 0.470, 0.085, 0.012), (-0.375, 0.640, 0.085, 0.012)]], 0.003), lambda c: weathered(c, GUN, 0.6), 60)
    hub = at(-0.350, 0.665, 0.085, rz=-52)
    q_out = lambda q: length(q[:, [0, 2]])
    bowl = lambda q: q[:, 1] - 2.6 * q_out(q) ** 2
    m.part("Body", "Main", lambda p: smax((bowl(hub(p)).abs() - 0.007) * 0.86, q_out(hub(p)) - 0.112, 0.004), lambda c: (weathered(c, hexa("dfe2e5"), 0.4), over(c, step(0.0, 0.003, bowl(hub(c.p))) * step(0.078, 0.082, q_out(hub(c.p))), weathered, AZURE, 0.4)), 170, None, 130, 1.2)
    m.part("Body", "Main", lambda p: torch.minimum(length(hub(p) - T(0, 0.075, 0)) - 0.016, cylinder(hub(p), (0, 0.035, 0), (0, 1, 0), 0.006, 0.038, 0.002)), lambda c: (weathered(c, GUN, 0.5), over(c, step(0.055, 0.060, hub(c.p)[:, 1]), shine, LAMP)), 50)
    # A tall aerial that whips about
    root, tip = (-0.440, 0.395, -0.105), (-0.520, 1.480, -0.115)
    line = [tuple(a + (b - a) * t for a, b in zip(root, tip)) + (0.0085 - 0.0045 * t,) for t in np.linspace(0, 1, 9)]
    m.hang("Loose_Antenna_1", root)
    m.part("Loose_Antenna_1", "Main", tubes([line], 0.001), lambda c: (weathered(c, UNDER * 1.6, 0.5), over(c, step(1.420, 1.424, c.p[:, 1]), shine, hexa("ff5a2e"))), 0, sway=hanging(root, tip, wide=0.02), sheet=wires([line], 6), density=1.4)
    k.slab("Body", at(-0.440, 0.395, -0.105), (0.022, 0.024, 0.022), 0.008, colour=GUN, tris=40, groove=0)
    # A small tool arm, folded up behind the cabin
    shoulder, elbow, wrist = (-0.300, 0.440, -0.030), (-0.400, 0.585, -0.030), (-0.270, 0.655, -0.030)
    m.node("Arm", shoulder)
    m.node("Fore", elbow, "Arm")
    m.node("Tool", wrist, "Fore")
    for node, spot, r in (("Arm", shoulder, 0.030), ("Fore", elbow, 0.026), ("Tool", wrist, 0.022)):
        m.part(node, "Main", lambda p, a=spot, r=r: cylinder(p, a, (0, 0, 1), r, 0.028, 0.005), lambda c: weathered(c, GUN, 0.6), 50)
    k.slab("Arm", along(elbow, shoulder), (0.018, 0.064, 0.018), 0.008, colour=YELLOW, tris=44, groove=0.007)
    k.slab("Fore", along(elbow, wrist), (0.015, 0.052, 0.015), 0.007, colour=PLATE, tris=44, groove=0.007)
    m.part("Tool", "Main", tubes([[(-0.270, 0.655, -0.030, 0.017), (-0.215, 0.665, -0.030, 0.017)], [(-0.215, 0.665, -0.030, 0.011), (-0.175, 0.668, -0.030, 0.006)]], 0.002), lambda c: (weathered(c, GUN, 0.5), over(c, step(-0.200, -0.197, c.p[:, 0]), shine, AMBER)), 60)
