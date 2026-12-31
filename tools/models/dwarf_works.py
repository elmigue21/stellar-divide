"""The dwarves' worker: the Forge Crawler, a tracked cab behind a great clawed drill."""
from math import cos, pi, sin

import numpy as np
import torch

from .dwarf_warband import DARK, Engine, at, steel
from .dwarf_ironguard import FIRE, GILT, PLATE, gilt
from .sculpt import SIZE, SMOOTHING, T, cylinder, finish, hexa, length, over, sculpture, shine, smax, spline, step, tubes, weathered

LUGS = 14  # a metre of belt


def belt(m, name, z, half, front, rear, radius, thick=0.030):
    """A closed belt round two wheels. Its picture runs along V, 1 a metre, growing towards the front along the bottom."""
    m.node(name, ((front + rear) / 2, radius, z))
    turns = [k / 12 * pi for k in range(13)]
    path = [(front + radius * sin(a), radius - radius * cos(a)) for a in turns] + [(rear - radius * sin(a), radius + radius * cos(a)) for a in turns]
    path.append(path[0])
    path = np.array(path)
    run = np.concatenate([[0], np.linalg.norm(np.diff(path, axis=0), axis=1).cumsum()])
    run *= round(run[-1] * LUGS) / LUGS / run[-1]  # so that the pattern closes
    out = np.array([(sin(a), -cos(a)) for a in turns] + [(-sin(a), cos(a)) for a in turns] + [(0.0, -1.0)])
    inner = path - out * thick
    for (a, za, na), (b, zb, nb), u in (((path, -half, out), (path, half, out), (0.02, 0.60)), ((path, half, (0, 0, 1)), (inner, half, (0, 0, 1)), (0.64, 0.80)),
                                        ((inner, half, -out), (inner, -half, -out), (0.82, 0.98)), ((inner, -half, (0, 0, -1)), (path, -half, (0, 0, -1)), (0.80, 0.64))):
        n = len(path)
        verts = np.concatenate([np.c_[a, np.full(n, z + za)], np.c_[b, np.full(n, z + zb)]]).astype(np.float32)
        normals = np.concatenate([np.c_[v, np.zeros(n)] if isinstance(v, np.ndarray) else np.tile(v, (n, 1)) for v in (na, nb)]).astype(np.float32)
        uvs = np.concatenate([np.c_[np.full(n, side), run] for side in u]).astype(np.float32)
        faces = np.array([t for k in range(n - 1) for t in ((k, k + 1, n + k + 1), (k, n + k + 1, n + k))], np.int32)
        p, q, r = (verts[faces[:, k]] for k in range(3))
        if (np.cross(q - p, r - p) * normals[faces[:, 0]]).sum() < 0:
            faces = faces[:, ::-1].copy()
        m.cards.append((name, "Track", verts, normals, uvs, faces))


def treads(m):
    """The belt's picture: worn steel lugs over black links, and links alone along the sides."""
    size = SIZE * SMOOTHING
    v, u = np.meshgrid((np.arange(size) + 0.5) / size, (np.arange(size) + 0.5) / size, indexing="ij")
    rng = np.random.default_rng(4)
    grit = np.kron(rng.random((size // 8, size // 8)), np.ones((8, 8)))
    along = (v * LUGS) % 1
    ramp = lambda x: np.clip(x / 0.06, 0, 1)
    lug = ramp(0.30 - np.abs(along - 0.5)) * (u < 0.62) * ramp(0.95 - np.abs(u - 0.31) / 0.29) * (1 - 0.6 * ramp(0.05 - np.abs(u - 0.31) / 0.29))
    link = ramp(0.40 - np.abs(along - 0.5)) * (u >= 0.62)
    high = np.maximum(lug, link * 0.6)
    maps = np.zeros((size, size, 12), np.float32)
    worn = lug * (0.55 + 0.45 * grit)
    for k, (low, top) in enumerate(((0.045, 0.40), (0.045, 0.39), (0.052, 0.385))):
        maps[..., k] = low * (0.7 + 0.6 * grit) + (top - low) * worn * 0.75 + 0.10 * link
    slope = np.gradient(high, axis=0) * 6
    across = np.gradient(high, axis=1) * 6
    bump = np.stack([-across, slope, np.ones_like(slope)], -1)
    maps[..., 3:6] = bump / np.linalg.norm(bump, axis=-1, keepdims=True) * 0.5 + 0.5
    maps[..., 6] = 0.55 + 0.45 * high
    maps[..., 7] = 0.85 - 0.30 * worn
    maps[..., 8] = 0.30 * worn
    m.painted["Track"] = finish(maps, np.ones((size, size), bool))


@sculpture
def dwarf_worker(m):
    """The Forge Crawler: short and heavy, its windows bright with the furnace inside."""
    d = Engine(m)
    front, rear, radius, z = 0.215, -0.350, 0.165, 0.300
    m.nodes["Body"] = (-0.06, 0.24, 0)
    treads(m)
    for name, s in (("TrackL", -1), ("TrackR", 1)):
        belt(m, name, s * z, 0.082, front, rear, radius)
    for side, s in (("L", -1), ("R", 1)):
        for n, x in ((1, front), (2, rear)):  # none is called F: those would steer
            name, r = f"Wheel_B{side}{n}", radius - 0.032
            m.node(name, (x, radius, s * z))
            rim = lambda p, x=x: length(p[:, :2] - T(x, radius))
            turn = lambda p, x=x: torch.atan2(p[:, 1] - radius, p[:, 0] - x)

            def paint(c, rim=rim, turn=turn):
                weathered(c, DARK * 1.1, 0.7, "9aa0a6")
                over(c, step(0.086, 0.082, rim(c.p)), gilt)
                over(c, step(0.050, 0.047, rim(c.p)) * step(0.030, 0.034, rim(c.p)), weathered, DARK)
                over(c, step(0.4, 0.6, torch.cos(turn(c.p) * 6)) * step(0.112, 0.108, rim(c.p)) * step(0.092, 0.096, rim(c.p)), weathered, PLATE * 1.4)
            m.part(name, "Main", lambda p, x=x, s=s: cylinder(p, (x, radius, s * z), (0, 0, 1), r, 0.074, 0.010), paint, 110,
                   lambda p, rim=rim: 0.010 * step(0.086, 0.082, rim(p)) - 0.006 * step(0.050, 0.047, rim(p)) * step(0.030, 0.034, rim(p)))

    # Hull between the tracks, with a guard over each and a hanging plate between its wheels
    d.slab("Body", at(-0.065, 0.250, 0), (0.340, 0.100, 0.205), 0.030, colour=DARK, trim=0, tris=70)
    for s in (1, -1):
        d.slab("Body", at(-0.070, 0.372, s * 0.300), (0.420, 0.026, 0.108), 0.022, tris=90, team=("+y",))
        for x, tilt in ((0.375, -28), (-0.512, 28)):
            d.slab("Body", at(x, 0.335, s * 0.300, rz=tilt), (0.055, 0.020, 0.104), 0.014, tris=50)
        d.slab("Body", at(-0.068, 0.240, s * 0.392), (0.095, 0.105, 0.014), 0.026, (-0.28, 0), tris=60, colour=DARK * 1.2, team=("+z" if s > 0 else "-z",))
    # Hood, cab with lit windows all round, and a hatch on top
    d.slab("Body", at(0.165, 0.450, 0), (0.150, 0.090, 0.170), 0.034, (0.10, 0.10), tris=100)
    for s in (1, -1):
        m.part("Body", "Main", lambda p, s=s: cylinder(p, (0.180, 0.450, s * 0.172), (0, 0, 1), 0.030, 0.012, 0.004), lambda c: (gilt(c), over(c, step(0.019, 0.016, length(c.p[:, :2] - T(0.180, 0.450))), shine, FIRE)), 40)
    pane = lambda u, v, a, b: step(0.004, 0.0, torch.maximum(u.abs() - a, v.abs() - b))

    def windows(q):
        bars = 1 - 0.85 * step(0.006, 0.003, (q[:, 2].abs() - 0.045).abs()) * (q[:, 0].abs() > 0.09)
        ahead = pane(q[:, 2], q[:, 1] - 0.030, 0.105, 0.062) * (q[:, 0] > 0.085)
        sides = pane(q[:, 0] - 0.010, q[:, 1] - 0.030, 0.070, 0.060) * (q[:, 2].abs() > 0.115)
        back = pane(q[:, 2], q[:, 1] - 0.060, 0.080, 0.030) * (q[:, 0] < -0.085)
        return torch.stack([ahead, sides, back], 1).amax(1) * bars
    d.slab("Body", at(-0.045, 0.640, 0), (0.150, 0.155, 0.185), 0.036, (0.22, 0.16), tris=150, lamp=windows, density=1.2)
    d.slab("Body", at(-0.045, 0.802, 0), (0.128, 0.022, 0.158), 0.020, (0.4, 0.4), tris=60, team=("+y",))
    d.slab("Body", at(-0.045, 0.832, 0), (0.060, 0.016, 0.065), 0.014, tris=44, colour=GILT, trim=0)
    # The furnace at the back: a glowing grate on each side, stacks and a winch
    grate = lambda q: pane(q[:, 0], q[:, 1], 0.070, 0.038) * (q[:, 2].abs() > 0.13) * step(0.3, 0.5, torch.sin(q[:, 0] * 130) + 0.9)
    d.slab("Body", at(-0.345, 0.500, 0), (0.150, 0.115, 0.195), 0.030, tris=110, lamp=grate)
    d.slab("Body", at(-0.345, 0.620, 0), (0.115, 0.014, 0.150), 0.012, tris=44, team=("+y",))
    for s, high in ((1, 0.900), (-1, 0.820)):
        pipe = (-0.440, 0.0, s * 0.130)
        ring = lambda p, h=high: torch.stack([step(0.016, 0.012, (p[:, 1] - y).abs()) for y in (h - 0.020, 0.640)], 1).amax(1)
        m.part("Body", "Main", lambda p, h=high, c=pipe, f=ring: torch.maximum(cylinder(p, (c[0], (0.58 + h) / 2, c[2]), (0, 1, 0), 0.032, (h - 0.58) / 2, 0.004) - 0.006 * f(p), -cylinder(p, (c[0], h, c[2]), (0, 1, 0), 0.022, 0.05, 0.002)),
               lambda c, h=high, a=pipe, f=ring: (steel(DARK * 1.4)(c), over(c, f(c.p), gilt), over(c, step(0.024, 0.021, length(c.p[:, [0, 2]] - T(a[0], a[2]))) * (c.p[:, 1] > h - 0.055), shine, FIRE)), 80)
    m.node("Winch", (-0.555, 0.420, 0))
    m.part("Winch", "Main", lambda p: torch.minimum(cylinder(p, (-0.555, 0.420, 0), (0, 0, 1), 0.040, 0.090, 0.004), torch.maximum(cylinder(p, (-0.555, 0.420, 0), (0, 0, 1), 0.060, 0.100, 0.004), 0.080 - p[:, 2].abs())),
           lambda c: (steel(DARK * 1.3)(c), over(c, step(0.078, 0.082, c.p[:, 2].abs()), gilt)), 110, lambda p: 0.004 * torch.sin(p[:, 2] * 330) * (p[:, 2].abs() < 0.078))
    for s in (1, -1):
        d.slab("Body", at(-0.520, 0.410, s * 0.125), (0.055, 0.036, 0.013), 0.012, tris=36, trim=0)
    m.node("Bed", (-0.345, 0.640, 0))

    # Arm: a short boom out of the nose, a collar, then the drill
    shoulder, elbow, wrist = (0.270, 0.420, 0), (0.385, 0.415, 0), (0.480, 0.400, 0)
    m.node("Arm", shoulder)
    m.node("Fore", elbow, "Arm")
    m.node("Tool", wrist, "Fore")
    m.node("Drill", (0.520, 0.395, 0), "Tool")
    d.joint("Arm", (0.250, 0.420, 0), elbow, 0.082, 0.078, 80)
    d.hub("Arm", (0.315, 0.418, 0), 0.098, 0.022, (1, 0, 0), 80)
    d.joint("Fore", elbow, wrist, 0.074, 0.070, 70)
    d.hub("Fore", (0.420, 0.410, 0), 0.092, 0.018, (1, 0, 0), 80)
    d.hub("Tool", (0.485, 0.398, 0), 0.105, 0.030, (1, 0, 0), 90)
    middle, y = 0.520, 0.395
    core = lambda p: torch.stack([length(p[:, 1:] - T(y, 0)), torch.atan2(p[:, 2], p[:, 1] - y)], 1)

    def cone(p):
        far = (p[:, 0] - middle) / 0.330
        wide = 0.100 * (1 - far.clamp(0, 1) ** 1.6)
        return smax(smax(core(p)[:, 0] - wide, middle - p[:, 0], 0.004), p[:, 0] - middle - 0.318, 0.004) * 0.8
    screw = lambda p: step(0.2, 0.7, torch.sin(core(p)[:, 1] * 2 + (p[:, 0] - middle) * 75))
    m.part("Drill", "Main", cone, lambda c: (gilt(c), over(c, (1 - screw(c.p)) * 0.75, weathered, DARK)), 260, lambda p: 0.009 * screw(p), 130, 1.3)
    for k in range(5):  # claws that open wide and close on the tip
        a = 2 * pi * k / 5 + 0.3
        at_ = lambda x, r, turn=0.0, a=a: (x, y + r * cos(a + turn), r * sin(a + turn))
        claw = tubes([spline([(*at_(0.520, 0.075), 0.036), (*at_(0.575, 0.150, 0.06), 0.044), (*at_(0.665, 0.180, 0.18), 0.036), (*at_(0.745, 0.140, 0.32), 0.020), (*at_(0.800, 0.085, 0.42), 0.002)], 5)], 0.004)
        out = T(0, cos(a + 0.15), sin(a + 0.15))
        side = T(0, -sin(a + 0.15), cos(a + 0.15))
        flat = lambda p, s=side: p + ((p - T(0, y, 0)) @ s)[:, None] * s * 0.55
        m.part("Drill", "Main", lambda p, f=claw, g=flat: f(g(p)) * 0.7,
               lambda c, o=out: (weathered(c, PLATE * 1.35, 0.6, "c4ccd2"), over(c, step(0.140, 0.120, (c.p - T(0, y, 0)) @ o), gilt), over(c, step(0.70, 0.73, c.p[:, 0]), weathered, hexa("c9ced4"), 0.5)), 110, None, 130, 1.3)
