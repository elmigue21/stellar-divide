"""The horde's newer things: the core rig, the store and the airfield, three machines that work, and two that fly.

Buildings are laid out about 0.94 wide and scaled up like the others in orc_strongholds; workers are laid out at their real size.
The mouths of the exhaust pipes are where src/ui/blaze.gd should put flames: docs/new-models-orc.md lists them."""
import json
import struct
from math import cos, pi, sin

import torch

from .dwarf_works import belt, treads
from .orc_strongholds import CRATE, Hold, gems, ivory, ring, sail, timber
from .orc_units import EMBER, IRON, at, hot
from .orc_warband import AMBERED, BARE, RUSTY, TEAM, WARRED, skullmark
from .sculpt import (Placed, T, along, block, bump, cylinder, ellipsoid, hexa, length, metal, mix, noise, over, scatter, sculpture, shine, smax,
                     spline, step, tubes, turned, weathered)

VIOLET = hexa("b43cff")
STEEL, SUNNY, RUBBER, GREY = hexa("b9b2a4"), hexa("c98a1c"), hexa("2b2724"), hexa("77716a")


def outline(corners):
    """The distance to a flat shape with these (u, v) corners, less than 0 inside."""
    def f(u, v):
        d, sign = torch.full((len(u),), 9.0), torch.ones(len(u))
        for (u0, v0), (u1, v1) in zip(corners, corners[1:] + corners[:1]):
            eu, ev = u1 - u0, v1 - v0
            t = (((u - u0) * eu + (v - v0) * ev) / (eu * eu + ev * ev)).clamp(0, 1)
            d = torch.minimum(d, ((u - u0 - t * eu) ** 2 + (v - v0 - t * ev) ** 2).sqrt())
            cross = (v0 > v) != (v1 > v)
            sign = torch.where(cross & (u < (u1 - u0) * (v - v0) / (v1 - v0 + 1e-9) + u0), -sign, sign)
        return d * sign
    return f


class Junk(Hold):
    """Parts that several of these share."""

    def sign(self, surface, uv, size, near=None, tris=230, node="Body", proud=0.005):
        """The horde's white skull on a surface; uv gives (right, up) on it, and near is below 0 where it may be."""
        def shape(p):
            u, v = uv(p)
            skin = torch.maximum(surface(p) - proud, -surface(p) - 2 * proud)
            skin = torch.maximum(skin, length(torch.stack([u, v], 1)) - 1.25 * size)
            if near:
                skin = torch.maximum(skin, near(p))
            return smax(skin, (0.5 - skullmark(u / size, v / size)) * 0.010, 0.001) * 0.7
        self.m.part(node, "Main", shape, lambda c: sail(c, hexa("e8e0cc"), 0.5), tris, grid=190)

    def chain(self, points, r=0.011, node="Body", tris=60, link=150, colour=RUSTY * 1.7):
        """A chain seen from afar: a rope with the links worked into it."""
        f = tubes([[(*p, r) for p in spline(points, 5)]])
        knots = lambda p: torch.sin((p[:, 0].abs() + p[:, 1] + p[:, 2].abs()) * link)
        self.m.part(node, "Main", f, lambda c: (self.w.iron(c, colour, step(0.3, 0.8, knots(c.p)) * 0.7), setattr(c, "albedo", c.albedo * (0.5 + 0.5 * step(-0.6, 0.2, knots(c.p)))[:, None])), tris, lambda p: 0.35 * r * knots(p))

    def pipe(self, mouth, base, radius, tris=100, colour=RUSTY * 1.3, node="Body", rings=1):
        """An exhaust, open and glowing at its mouth. The flame in it is the game's."""
        long = float(length(T(*mouth) - T(*base)))
        front = (0, 1, 0) if abs(mouth[1] - base[1]) < 0.8 * long else (1, 0, 0)
        self.w.barrel(node, along(mouth, base, front), -long / 2, long / 2, radius, rings=[long * (0.1 - 0.35 * k) for k in range(rings)], light=EMBER, tris=tris, colour=colour)

    def keg(self, x, z, r=0.030, high=0.080, y=0.045, tris=60, colour=CRATE, lying=None):
        """A barrel with iron hoops, standing, or lying along an axis."""
        axis = T(*(lying or (0, 1, 0)))
        middle = T(x, y + (r if lying else high / 2), z)
        run = lambda p: (p - middle) @ axis
        out = lambda p: length((p - middle) - run(p)[:, None] * axis)
        hoop = lambda p: step(0.10, 0.07, ((run(p) / high).abs() - 0.30).abs())

        def paint(c):
            timber(c, colour)
            over(c, torch.maximum(hoop(c.p), step(0.46, 0.48, (run(c.p) / high).abs()) * step(0.80 * r, 0.86 * r, out(c.p))), lambda s: self.w.iron(s, RUSTY * 1.6, 0 * s.edge))
        self.m.part("Body", "Main", lambda p: smax(out(p) - r * (1 - 0.55 * (run(p) / high) ** 2), run(p).abs() - high / 2, 0.004) * 0.9, paint, tris, lambda p: 0.08 * r * hoop(p))

    def striped(self, node, place, half, cut=0.02, taper=(0, 0), tris=70, wide=0.075, way=1.0):
        """Yellow paint with black slanting stripes, as chipped as the rest."""
        def paint(c):
            q = place(c.p)
            stripes = step(-0.25, 0.25, torch.sin((q[:, 1] + way * (q[:, 0] + q[:, 2])) * pi / wide))
            self.w.iron(c, SUNNY * 1.1, 0 * c.edge)
            over(c, stripes, lambda s: self.w.iron(s, hexa("1f1b18"), 0 * s.edge, 1.0))
        self.m.part(node, "Main", lambda p: block(place(p), half, cut, taper, 0, 0.007), paint, tris, lambda p: 0.004 * noise(p, 18, 3))

    def wheel(self, name, x, z, r, half, tris=(170, 90)):
        """A fat, muddy tyre with chunky lugs on a rusty bronze hub, turning about its own centre."""
        s = 1 if z > 0 else -1
        self.m.node(name, (x, r, z))
        out = lambda p: length(p[:, :2] - T(x, r))
        turn = lambda p: torch.atan2(p[:, 1] - r, p[:, 0] - x)
        wide = lambda p: (p[:, 2] - z) * s
        lugs = lambda p: step(-0.25, 0.25, torch.sin(turn(p) * 13 + pi * (wide(p) > 0))) * step(0.76 * r, 0.81 * r, out(p))

        def tread(c):
            metal(c, RUBBER * 1.2, 0.05, 0.4)
            c.albedo = c.albedo * (0.55 + 0.65 * lugs(c.p))[:, None]
            c.albedo = mix(c.albedo, hexa("5a4632").expand(len(c.p), 3), step(0.48, 0.66, noise(c.p, 14, 3)) * 0.55)
        self.m.part(name, "Main", lambda p: smax(smax(out(p) - r, wide(p).abs() - half, 0.022), (0.58 * r - out(p)).minimum(wide(p) + half), 0.006), tread, tris[0], lambda p: 0.013 * (lugs(p) - 1), 120)
        bolts = lambda p: step(0.055 * r, 0.035 * r, length(torch.stack([out(p) - 0.42 * r, ((turn(p) * 6 / (2 * pi)) % 1 - 0.5) * 0.44 * r], 1)))

        def hub(c):
            self.w.iron(c, hexa("9a5a24"), torch.maximum(bolts(c.p), step(0.52 * r, 0.55 * r, out(c.p))))
            over(c, step(0.36 * r, 0.33 * r, out(c.p)) * step(0.18 * r, 0.21 * r, out(c.p)), weathered, IRON * 0.6)
        self.m.part(name, "Main", lambda p: cylinder(p, (x, r, z + s * 0.10 * half), (0, 0, 1), 0.61 * r, 0.70 * half, 0.010), hub, tris[1],
                    lambda p: 0.007 * bolts(p) - 0.010 * step(0.36 * r, 0.33 * r, out(p)) * step(0.18 * r, 0.21 * r, out(p)) + 0.008 * step(0.17 * r, 0.14 * r, out(p)))

    def steel(self, node, paths, tris, dark=None, k=0.001, density=1.2):
        """Worn bare steel: claws, jaws and tusks beaten out of plate. dark(p) is 1 where it is rusty."""
        def paint(c):
            weathered(c, hexa("a9a39a"), 1.0, "6b4a34")
            c.albedo = c.albedo * (0.70 + 0.45 * noise(c.p, 17, 3))[:, None]
            c.albedo = mix(c.albedo, hexa("e6e1d6").expand(len(c.p), 3), step(0.1, 0.6, c.edge) * 0.6)
            if dark:
                over(c, dark(c.p), lambda s: self.w.iron(s, RUSTY * 1.5, 0 * s.edge))
        self.m.part(node, "Main", tubes(paths, k), paint, tris, lambda p: 0.004 * noise(p, 24, 3), 130, density)

    def sickle(self, node, hinge, way, outer, inner, down, tris=220, thick=0.030):
        """A flat steel claw with a ground inner edge. outer and inner run from the hinge to the point, as (out along way, down)."""
        cut = outline(spline(outer, 4)[:-1] + spline(inner, 4)[::-1])
        root, way, down = T(*hinge), T(*way) / length(T(*way)), T(*down) / length(T(*down))
        front = torch.linalg.cross(down, way)

        def frame(p):
            q = p - root
            d = cut(q @ way, q @ down)
            return q, d, (q @ front).abs()

        def paint(c):
            q, d, w = frame(c.p)
            weathered(c, hexa("a9a39a"), 1.0, "6b4a34")
            c.albedo = c.albedo * (0.70 + 0.45 * noise(c.p, 17, 3))[:, None]
            over(c, step(-0.016, -0.010, d), metal, hexa("ece6da"), 0.8, 0.6)
            over(c, step(0.095, 0.075, length(q)), lambda k: self.w.iron(k, RUSTY * 1.5, 0 * k.edge))
        self.m.part(node, "Main", lambda p: smax(frame(p)[1], frame(p)[2] - 0.006 + 0.85 * frame(p)[1].clamp(min=-thick, max=0), 0.004) * 0.75, paint, tris,
                    lambda p: 0.003 * noise(p, 24, 3), 150, 1.3)

    def spikes(self, paths, tris=36, node="Body", colour="b9b2a4"):
        for root, tip, r in paths:
            self.w.spike(node, root, tip, r, tris, colour)

    def saw(self, node, place, radius, teeth=16, thick=0.014, tris=230):
        """A toothed disc lying in its frame's x and z."""
        far = lambda q: length(q[:, [0, 2]])
        edge = lambda q: far(q) - radius * (0.78 + 0.22 * ((torch.atan2(q[:, 2], q[:, 0]) * teeth / (2 * pi)) % 1))

        def paint(c):
            r = far(place(c.p)) / radius
            self.w.iron(c, RUSTY * 1.5, bump(r - 0.62, 0.03))
            over(c, step(0.68, 0.74, r), metal, hexa("cfc6b8"), 0.8, 0.9)
            over(c, step(0.36, 0.33, r), weathered, hexa("a8501c"), 1.3)
            over(c, step(0.15, 0.12, r), weathered, BARE, 1.0)
        self.m.part(node, "Main", lambda p: smax(edge(place(p)), place(p)[:, 1].abs() - thick * (1.3 - 0.8 * far(place(p)) / radius), 0.003) * 0.8, paint, tris, lambda p: 0.006 * step(0.36, 0.33, far(place(p)) / radius), 150)

    def sheet_of(self, node, corners, frame, thick, team=False, colour=RUSTY, tris=120, seams=0.12):
        """A flat piece of scrap cut to any outline in its frame's x and y."""
        cut = outline(corners)
        edge = lambda p: cut(frame(p)[:, 0], frame(p)[:, 1])
        rim = lambda p: step(-0.016, -0.011, edge(p))
        lines = lambda q: bump((q[:, 0] + 0.35 * q[:, 1]) % seams - seams / 2, 0.004)

        def paint(c):
            self.w.iron(c, TEAM if team else colour, rim(c.p))
            c.albedo = c.albedo * (1 - 0.6 * lines(frame(c.p)))[:, None]
        self.m.part(node, "Team" if team else "Main", lambda p: smax(edge(p), frame(p)[:, 2].abs() - thick, 0.004) * 0.9, paint, tris, lambda p: 0.005 * rim(p) - 0.003 * lines(frame(p)) + 0.004 * noise(p, 20, 2), 150)

    def bomb(self, x, y, z, r, long, tris=110):
        """A fat bomb with a red nose, its nose towards +x."""
        body = tubes([[(-0.50 * long, 0, 0, 0.45 * r), (-0.25 * long, 0, 0, 0.92 * r), (0.10 * long, 0, 0, r), (0.34 * long, 0, 0, 0.72 * r), (0.48 * long, 0, 0, 0.10 * r)]], 0.01)
        far = lambda q: length(q[:, 1:])
        fins = lambda q: torch.maximum(torch.minimum(q[:, 1].abs(), q[:, 2].abs()) - 0.10 * r, torch.maximum(far(q) - 1.15 * r, (q[:, 0] + 0.46 * long).abs() - 0.14 * long))
        f = lambda p: p - T(x, y, z)
        self.m.part("Body", "Main", lambda p: torch.minimum(body(f(p)), fins(f(p))) * 0.9, lambda c: (self.w.iron(c, hexa("4d5248"), step(0.05, 0.03, ((c.p[:, 0] - x) / long - 0.12).abs())), over(c, step(0.17, 0.19, (c.p[:, 0] - x) / long), lambda s: self.w.iron(s, hexa("c4231a"), 0 * s.edge))), tris)


# --- buildings ----------------------------------------------------------------------------------

@sculpture
def orc_corebreaker_rig(m):
    """A derrick over a hole full of violet light, chained down between two tusks."""
    k = Junk(m, 2.94, 0.4667)
    k.ground(0.045)
    k.palisade((0.335, 0.300), 0.03, 0.190, 26, 0.045, 0.55, tris=460, plates=0.50, tall=0.03)
    k.palisade((0.235, 0.215), 0.15, 0.275, 18, 0.025, 0.7, tris=260, plates=0.65, tall=0.02)
    # The hole: an iron collar full of light, with crystals round it
    far = lambda p: length(p[:, [0, 2]])
    m.part("Body", "Main", lambda p: smax((far(p) - 0.172).abs() - 0.020, (p[:, 1] - 0.285).abs() - 0.028, 0.006), lambda c: k.w.iron(c, RUSTY * 1.7, step(0.4, 0.8, torch.sin(torch.atan2(c.p[:, 2], c.p[:, 0]) * 16))), 150)

    def pool(c):
        shine(c, VIOLET)
        swirl = noise(torch.stack([far(c.p) * 3, torch.atan2(c.p[:, 2], c.p[:, 0]) * 0.35 + far(c.p) * 6, c.p[:, 1]], 1), 7, 3)
        c.glow = mix(hexa("7a14d8").expand(len(c.p), 3), hexa("f3a8ff").expand(len(c.p), 3), (step(0.40, 0.72, swirl) + step(0.10, 0.03, far(c.p))).clamp(0, 1))
    m.part("Body", "Main", lambda p: smax(far(p) - 0.162, (p[:, 1] - 0.284).abs() - 0.016, 0.004), pool, 70)
    # The bore: light in a cage of twisted iron, thickest under the head
    wide = lambda p: 0.062 + 0.048 * ((p[:, 1] - 0.27) / 0.45).clamp(0, 1)
    twist = lambda p: torch.cos(torch.atan2(p[:, 2], p[:, 0]) * 3 + p[:, 1] * 30)

    def bore(c):
        shine(c, VIOLET)
        lick = noise(c.p * T(1, 0.35, 1), 34, 3)
        c.glow = mix(hexa("8f1cf0").expand(len(c.p), 3), hexa("ffc8ff").expand(len(c.p), 3), step(0.42, 0.70, lick + 0.25 * step(0.50, 0.28, c.p[:, 1])))
        over(c, step(0.80, 0.88, twist(c.p)), lambda s: k.w.iron(s, RUSTY * 1.6, 0 * s.edge))
    m.part("Body", "Main", lambda p: smax((far(p) - wide(p) - 0.010 * step(0.75, 0.90, twist(p))) * 0.75, (p[:, 1] - 0.490).abs() - 0.230, 0.004), bore, 420, None, 140, 1.3)
    # Four leaning legs with braces, lit from within
    lit = lambda q: step(0.012, 0.016, q[:, 0]) * step(0.7, 0.9, torch.sin(q[:, 1] * 70))
    for sx in (1, -1):
        for sz in (1, -1):
            foot, top = (sx * 0.215, 0.230, sz * 0.195), (sx * 0.092, 0.740, sz * 0.085)
            k.sheet(along(top, foot, (sx, 0, sz)), (0.026, 0.275, 0.030), RUSTY * 1.35, 0.010, tris=70)
            k.sheet(at(foot[0], 0.255, foot[2]), (0.050, 0.038, 0.050), RUSTY * 1.8, 0.016, tris=50)
    for y, w in ((0.420, 0.158), (0.590, 0.118)):
        paths = [[(sx * w, y, -w * 0.92, 0.010), (sx * w, y, w * 0.92, 0.010)] for sx in (1, -1)] + [[(-w, y, sz * w * 0.92, 0.010), (w, y, sz * w * 0.92, 0.010)] for sz in (1, -1)]
        m.part("Body", "Main", tubes(paths, 0.002), lambda c: k.w.iron(c, RUSTY * 1.8, 0 * c.edge), 110)
    # The head: a drum of plates, a hood in the clan's colour and a crown of spikes
    eight = lambda p: far(p) * torch.cos((torch.atan2(p[:, 2], p[:, 0]) + pi / 8) % (pi / 4) - pi / 8)
    seam = lambda p: step(0.012, 0.008, (((torch.atan2(p[:, 2], p[:, 0]) + pi / 8) / (pi / 4)) % 1 - 0.5).abs().sub(0.5).abs() * far(p) * 0.78)
    m.part("Body", "Main", lambda p: smax(eight(p) - 0.150, (p[:, 1] - 0.755).abs() - 0.055, 0.016), lambda c: k.w.iron(c, hexa("4a4c54"), torch.maximum(seam(c.p), step(0.040, 0.046, (c.p[:, 1] - 0.755).abs()))), 170, lambda p: 0.006 * seam(p))
    m.part("Body", "Team", lambda p: smax(eight(p) - 0.172 + 0.95 * (p[:, 1] - 0.800).clamp(min=0), (p[:, 1] - 0.843).abs() - 0.040, 0.006) * 0.75, lambda c: k.w.iron(c, TEAM, torch.maximum(seam(c.p), step(0.812, 0.808, c.p[:, 1]))), 170, lambda p: 0.006 * seam(p))
    k.sheet(at(0, 0.905, 0), (0.060, 0.045, 0.060), RUSTY * 1.5, 0.020, (0.25, 0.25), 70)
    k.horns([((0, 0.930, 0), (-0.004, 1.120, 0), 0.036)] + [((0.075 * cos(a), 0.860, 0.075 * sin(a)), (0.105 * cos(a), 1.010, 0.105 * sin(a)), 0.024) for a in (pi / 4 + i * pi / 2 for i in range(4))], 44)
    k.horns([((0.140 * cos(a), 0.755, 0.140 * sin(a)), (0.235 * cos(a), 0.790, 0.235 * sin(a)), 0.022) for a in (i * pi / 2 for i in range(4))], 34)
    # Tusks and chains
    for s in (1, -1):
        k.tusk([(0.020, 0.050, s * 0.345, 0.068), (0.030, 0.200, s * 0.396, 0.066), (0.030, 0.380, s * 0.416, 0.050), (0.020, 0.550, s * 0.395, 0.030), (0.000, 0.690, s * 0.320, 0.004)], 190)
        for x in (0.300, -0.300):
            k.logs([[(x * 1.02, 0.03, s * 0.270, 0.026), (x, 0.340, s * 0.250, 0.022)]], 40)
            k.horns([((x, 0.325, s * 0.250), (x * 1.05, 0.440, s * 0.268), 0.022)], 30)
            k.chain([(x * 0.40, 0.745, s * 0.105), (x * 0.62, 0.540, s * 0.165), (x * 0.85, 0.385, s * 0.222), (x, 0.330, s * 0.250)], 0.015, colour=GREY * 1.5)
        k.chain([(0.020, 0.750, s * 0.140), (0.022, 0.560, s * 0.215), (0.024, 0.480, s * 0.300), (0.026, 0.500, s * 0.385)], 0.015, colour=GREY * 1.5)
        # Sloping plates in the clan's colour over the lower wall
        k.sheet(at(0.010, 0.212, s * 0.232, rx=s * 20), (0.190, 0.012, 0.046), WARRED, 0.012, tris=60, team=True)
    k.sheet(at(-0.268, 0.212, 0, rz=20), (0.046, 0.012, 0.170), WARRED, 0.012, tris=60, team=True)
    k.sheet(at(0.262, 0.212, 0.070, rz=-20), (0.046, 0.012, 0.130), WARRED, 0.012, tris=60, team=True)
    k.gate(0.330, -0.130, 0.050, 0.120, 0.045, frame=0.020, tris=110)
    k.crate(0.395, 0.030, 0.040, 10)
    k.crate(0.390, 0.135, 0.032, -14)
    k.crate(0.392, 0.034, 0.024, 32, y=0.110)
    k.keg(0.400, -0.245)
    k.keg(-0.390, 0.150, 0.034, 0.090)
    k.crate(-0.385, -0.120, 0.038, 20)
    for x, z in ((0.420, 0.330), (0.405, -0.375), (-0.400, 0.360), (-0.405, -0.340)):
        gems(k, x, z, 0.105, VIOLET, 4)


@sculpture
def orc_supply_yard(m):
    """Shacks two storeys high under torn cloth, and everything the horde has carried off in front of them."""
    k = Junk(m, 1.94, 0.4536)
    m.reach = 1.0
    k.ground(0.045)
    # The tall shack behind and the low one beside it
    k.palisade((0.165, 0.235), 0.03, 0.500, 18, 0.010, 0.85, (-0.230, -0.080), tris=360, plates=0.45, tall=0.02)
    k.palisade((0.150, 0.110), 0.03, 0.300, 14, 0.008, 0.85, (-0.230, 0.300), tris=240, plates=0.55, tall=0.02)
    k.sheet(at(-0.225, 0.312, 0.300), (0.175, 0.014, 0.135), hexa("5a4632"), 0.010, tris=60)
    k.logs([[(-0.085, 0.03, z, 0.020), (-0.090, 0.560, z, 0.016)] for z in (-0.300, 0.130)] + [[(-0.390, 0.03, z, 0.020), (-0.390, 0.660, z, 0.016)] for z in (-0.300, 0.130)], 160)
    # Two roofs of cloth
    torn_sail(k, (-0.430, 0.100), (-0.405, 0.245), (0.705, 0.565, 0.715, 0.575), 0.055, ((0.66, 0.28, 0.034), (0.42, 0.80, 0.022)), 420)
    torn_sail(k, (-0.070, 0.235), (-0.325, 0.125), (0.425, 0.300, 0.425, 0.310), 0.035, ((0.60, 0.66, 0.026),), 300)
    k.logs([[(0.205, 0.03, z, 0.015), (0.203, 0.345, z, 0.011)] for z in (-0.305, 0.105)], 60)
    k.logs([[(-0.420, 0.690, -0.420, 0.015), (-0.420, 0.700, 0.260, 0.015)], [(0.045, 0.545, -0.400, 0.014), (0.045, 0.555, 0.240, 0.014)]] + [[(0.035, 0.03, z, 0.016), (0.040, 0.600, z, 0.012)] for z in (-0.350, 0.195)], 150)
    k.gate(-0.070, -0.090, 0.070, 0.170, 0.040, frame=0.020, tris=110)
    k.horns([((-0.420, 0.690, z), (-0.450, 0.810, z * 1.12), 0.022) for z in (-0.400, 0.240)] + [((-0.340, 0.320, 0.400), (-0.370, 0.460, 0.430), 0.022), ((-0.100, 0.320, 0.400), (-0.080, 0.440, 0.430), 0.020)], 34)
    # Goods: on the low roof, in the yard, stacked
    k.crate(-0.270, 0.310, 0.060, 8, y=0.326)
    k.crate(-0.135, 0.270, 0.042, -18, y=0.326)
    k.keg(-0.130, 0.375, 0.032, 0.085, y=0.326)
    k.crate(0.310, 0.215, 0.088, 6)
    k.crate(0.300, 0.220, 0.056, 28, y=0.186)
    k.crate(0.110, 0.330, 0.066, -8)
    k.crate(0.115, 0.335, 0.042, 20, y=0.150)
    k.crate(0.340, -0.320, 0.064, -12)
    k.crate(0.390, -0.130, 0.040, 24)
    for x, z in ((0.130, -0.385), (0.205, -0.375), (0.165, -0.320), (0.395, 0.030), (-0.020, 0.390)):
        k.keg(x, z, 0.037, 0.105)
    k.keg(0.310, 0.385, 0.036, 0.105, lying=(1.0, 0, 0))
    # Banner at the corner, and the chimney
    k.logs([[(0.030, 0.03, 0.260, 0.018), (0.030, 0.660, 0.260, 0.012)]], 44)
    k.flag(0.056, 0.610, 0.260, 0.085, 0.270)
    k.sheet(at(-0.300, 0.560, -0.080), (0.060, 0.050, 0.060), RUSTY * 1.3, 0.014, tris=44)
    k.pipe((-0.300, 0.880, -0.080), (-0.300, 0.560, -0.080), 0.036)


def torn_sail(k, x, z, heights, sag=0.05, holes=((0.62, 0.30, 0.030), (0.80, 0.72, 0.038), (0.30, 0.80, 0.020)), tris=520):
    """One big piece of cloth between four corners at different heights: (back left, front left, back right, front right),
    left being -z. Its front edge is in rags and there are holes in it."""
    (x0, x1), (z0, z1) = x, z
    a, b, c_, d = heights

    def frame(p):
        u, v = (p[:, 0] - x0) / (x1 - x0), (p[:, 2] - z0) / (z1 - z0)
        s, t = u.clamp(0, 1), v.clamp(0, 1)
        level = (a * (1 - s) + b * s) * (1 - t) + (c_ * (1 - s) + d * s) * t - 16 * sag * s * (1 - s) * t * (1 - t) + 0.010 * torch.sin(v * 21 + 2 * u)
        return u, v, p[:, 1] - level

    def shape(p):
        u, v, high = frame(p)
        rags = 0.13 * torch.sin(v * 13).abs() + 0.05 * torch.sin(v * 37 + 1).abs()
        side = 0.035 * torch.sin(u * 17).abs()
        gap = torch.stack([r * (1 + 0.35 * torch.sin(torch.atan2(v - hv, u - hu) * 5)) - length(torch.stack([(u - hu) * (x1 - x0), (v - hv) * (z1 - z0)], 1)) for hu, hv, r in holes], 1).amax(1)
        return torch.stack([high.abs() * 0.80 - 0.0065, -u * (x1 - x0), (u - 1 + rags) * (x1 - x0) * 0.6, (side - v) * (z1 - z0), (v - 1 + side) * (z1 - z0), gap * 0.8], 1).amax(1) * 0.75

    def paint(c):
        u, v, _ = frame(c.p)
        sail(c, TEAM, 1.2)
        c.albedo = c.albedo * (0.72 + 0.42 * noise(c.p, 12, 3))[:, None]
        c.albedo = c.albedo * (1 - 0.45 * torch.maximum(bump((v * 3) % 1 - 0.5, 0.02), bump((u * 2) % 1 - 0.5, 0.02)))[:, None]
    k.m.part("Body", "Team", shape, paint, tris, lambda p: 0.006 * noise(p, 14, 2), 170)


@sculpture
def orc_flight_pit(m):
    """An aircraft on a tilted rail, half of it out from under a sail as big as the yard."""
    k = Junk(m, 3.94, 0.475)
    k.ground(0.045)
    # Scaffold: tall posts, beams, and the mast that holds up the high corner
    posts = [(-0.420, -0.330, 0.640), (-0.050, -0.350, 0.660), (-0.420, 0.330, 0.800), (0.000, 0.360, 0.600)]
    k.logs([[(x, 0.03, z, 0.026), (x, h, z, 0.018)] for x, z, h in posts], 200)
    k.logs([[(-0.420, 0.540, -0.360, 0.015), (-0.420, 0.560, 0.360, 0.015)], [(-0.450, 0.450, -0.340, 0.014), (0.000, 0.455, -0.350, 0.014)], [(-0.450, 0.520, 0.340, 0.014), (0.030, 0.500, 0.360, 0.014)],
            [(-0.410, 0.080, 0.330, 0.012), (-0.020, 0.480, 0.355, 0.012)], [(-0.410, 0.080, -0.330, 0.012), (-0.060, 0.440, -0.350, 0.012)]], 200)
    k.tusk([(-0.415, 0.740, 0.330, 0.034), (-0.440, 0.830, 0.360, 0.030), (-0.440, 0.930, 0.395, 0.018), (-0.415, 1.000, 0.420, 0.003)], 110)
    torn_sail(k, (-0.445, 0.050), (-0.350, 0.400), (0.640, 0.650, 0.930, 0.600), 0.045)
    # Lookout on a scaffold of its own
    k.logs([[(0.075 + dx, 0.03, -0.375 + dz, 0.020), (0.075 + dx * 0.8, 0.620, -0.375 + dz * 0.8, 0.016)] for dx in (0.085, -0.085) for dz in (0.065, -0.065)], 200)
    k.sheet(at(0.075, 0.600, -0.375), (0.120, 0.014, 0.092), hexa("5a4632"), 0.010, tris=60)
    k.sheet(at(0.070, 0.670, -0.375), (0.072, 0.060, 0.062), RUSTY * 1.4, 0.014, (0.1, 0.1), 80, lamp=lambda q: step(0.018, 0.014, (q[:, 1] - 0.012).abs()) * step(0.050, 0.046, torch.minimum(q[:, 0].abs(), q[:, 2].abs())))
    k.sheet(at(0.070, 0.742, -0.375, rz=-6), (0.105, 0.012, 0.088), WARRED, 0.012, tris=60, team=True)
    k.horns([((0.150, 0.610, z), (0.190, 0.700, z * 1.05), 0.018) for z in (-0.310, -0.440)] + [((0.030, 0.750, -0.375), (0.000, 0.870, -0.380), 0.020)], 34)
    k.flag(0.200, 0.590, -0.375, 0.058, 0.210)
    k.logs([[(0.130, 0.590, -0.375, 0.010), (0.205, 0.596, -0.375, 0.010)]], 24)
    # The rail on its trestles, and what is about to leave it
    rail = lambda p: turned(p, (0.030, 0.145, 0), rz=9)
    for s in (1, -1):
        k.sheet(lambda p, s=s: rail(p) - T(0, 0, s * 0.052), (0.430, 0.014, 0.014), RUSTY * 1.8, 0.005, tris=60)
    for x in (-0.300, -0.160, -0.020, 0.120, 0.260, 0.390):
        k.sheet(lambda p, x=x: rail(p) - T(x, -0.012, 0), (0.014, 0.012, 0.085), hexa("5a4632"), 0.005, tris=30)
    k.logs([[(x, 0.03, s * 0.105, 0.016), (x, 0.130 + 0.158 * x, s * 0.050, 0.013)] for x in (-0.120, 0.120, 0.380) for s in (1, -1)] + [[(x, 0.07, -0.100, 0.009), (x, 0.110 + 0.158 * x, 0.060, 0.009)] for x in (0.120, 0.380)], 200)
    size = 0.460
    skyrippa(Junk(Placed(m, lambda p: (rail(p) - T(0.080, 0.012, 0)) / size, size, "Body", 0.36, 1.1), 1, 1))
    # Workshop at the back with a fire in it
    k.palisade((0.090, 0.190), 0.03, 0.260, 14, 0.008, 0.85, (-0.370, 0.000), tris=230, plates=0.60)
    k.sheet(at(-0.365, 0.275, 0, rz=-7), (0.115, 0.013, 0.215), hexa("6a4a30"), 0.010, tris=60)
    k.sheet(at(0.190, 0.125, 0.375), (0.095, 0.085, 0.070), hexa("6a4a30"), 0.014, tris=60)
    k.sheet(at(0.190, 0.222, 0.375, rx=8), (0.120, 0.013, 0.092), WARRED, 0.010, tris=60, team=True)
    k.gate(0.275, 0.375, 0.040, 0.110, 0.030, frame=0.016, tris=100)
    # Stores
    for x, z in ((0.360, -0.250), (0.300, -0.250), (0.330, -0.300), (-0.230, -0.400), (-0.290, -0.410)):
        k.keg(x, z, 0.026, 0.075, colour=hexa("8a2a1a"))
    for n, z in enumerate((-0.345, -0.390, -0.435)):
        k.bomb(0.340, 0.070, z, 0.022, 0.120, 70)
    k.crate(0.400, 0.300, 0.034, 12)
    k.crate(0.350, 0.250, 0.026, -20)
    k.crate(-0.150, 0.400, 0.040, 10)
    k.crate(-0.150, 0.400, 0.026, 40, y=0.109)
    k.horns([((x, 0.04, z), (x * 1.04, 0.180, z * 1.04), 0.020) for x, z in ((0.440, 0.430), (0.440, -0.430), (-0.440, 0.430), (-0.440, -0.430), (0.445, 0.200))], 30)


# --- machines that work -------------------------------------------------------------------------

def crew(m):
    k = Junk(m, 1, 0.8)
    m.reach = 1.0
    return k


@sculpture
def orc_worker(m):
    """The Scrap Runner: a buggy with the back of a beetle and the claws of a mantis."""
    k = crew(m)
    r, front, rear, z = 0.200, 0.250, -0.400, 0.345
    m.nodes["Body"] = (0, r, 0)
    for name, x, s in (("Wheel_FL", front, -1), ("Wheel_FR", front, 1), ("Wheel_BL", rear, -1), ("Wheel_BR", rear, 1)):
        k.wheel(name, x, s * z, r, 0.085)
    m.part("Body", "Main", tubes([[(x, r, -0.270, 0.036), (x, r, 0.270, 0.036)] for x in (front, rear)]), lambda c: k.w.iron(c, IRON, 0 * c.edge), 60)
    k.sheet(at(-0.075, 0.275, 0), (0.440, 0.070, 0.185), IRON * 1.1, 0.030, tris=80)
    k.sheet(at(0.330, 0.375, 0, rz=16), (0.050, 0.085, 0.165), RUSTY * 1.6, 0.026, tris=70, lamp=lambda q: step(0.018, 0.014, (q[:, 1] + 0.010).abs()) * step(0.035, 0.030, (q[:, 2].abs() - 0.095).abs()) * (q[:, 0] > 0.02))
    # The hump, and a round shell with the skull over each flank
    k.sheet(at(-0.035, 0.545, 0), (0.270, 0.195, 0.180), RUSTY * 1.15, 0.075, (0.25, 0.25), 130)
    for s in (1, -1):
        place = at(-0.045, 0.505, s * 0.195, rx=-s * 24)
        k.w.shell(place, (0.285, 0.205, 0.130), lambda q, s=s: torch.stack([0.012 - s * q[:, 2], q[:, 0].abs() - 0.250, -q[:, 1] - 0.150], 1).amax(1), team=True, tris=230, thick=0.014)
        k.sign(lambda p, f=place: ellipsoid(f(p), (0, 0, 0), (0.285, 0.205, 0.130)) - 0.014, lambda p, f=place: (f(p)[:, 0], f(p)[:, 1]), 0.120, lambda p, f=place, s=s: 0.05 - s * f(p)[:, 2])
        k.sheet(at(0.260, 0.435, s * 0.300, rx=s * 8), (0.130, 0.016, 0.085), RUSTY * 1.5, 0.020, tris=50)
        k.sheet(at(0.375, 0.400, s * 0.300, rz=-38), (0.060, 0.014, 0.080), RUSTY * 1.5, 0.014, tris=40)
    # Plates along the spine, every other one in the clan's colour, each with a spike
    back = [(-0.300, 0.700, 26), (-0.165, 0.765, 14), (-0.020, 0.785, 0), (0.110, 0.760, -14)]
    for n, (x, y, tilt) in enumerate(back):
        k.sheet(at(x, y, 0, rz=tilt), (0.092, 0.026, 0.125 - 0.012 * (n == 0)), WARRED if n % 2 else RUSTY * 1.7, 0.018, (0.1, 0.5), 60, team=n % 2 == 1)
        k.spikes([((x, y + 0.010, 0), (x - 0.045, y + 0.225 + 0.02 * (n == 1), 0), 0.046)], 44)
    # The tray at the back, left empty for the load
    k.sheet(at(-0.500, 0.440, 0), (0.175, 0.024, 0.195), hexa("5a4632"), 0.012, tris=54)
    for s in (1, -1):
        k.sheet(at(-0.500, 0.490, s * 0.195), (0.175, 0.052, 0.016), RUSTY * 1.5, 0.014, tris=44)
        k.spikes([((-0.655, 0.490, s * 0.195), (-0.745, 0.660, s * 0.230), 0.036)], 40)
    k.sheet(at(-0.668, 0.480, 0), (0.016, 0.055, 0.195), WARRED, 0.014, tris=44, team=True)
    m.node("Bed", (-0.505, 0.490, 0))
    for s in (1, -1):
        k.pipe((-0.365, 0.950, s * 0.145), (-0.265, 0.560, s * 0.145), 0.034, 90)
    # The neck: armour to the elbow, a bare strut to the wrist
    shoulder, elbow, wrist = (0.165, 0.660, 0), (0.500, 0.700, 0), (0.730, 0.520, 0)
    m.node("Arm", shoulder)
    m.node("Fore", elbow, "Arm")
    m.node("Tool", wrist, "Fore")
    upper, fore = along(elbow, shoulder, (0, 1, 0)), along(elbow, wrist, (0, 1, 0))
    drum = lambda node, spot, rad, half: m.part(node, "Main", lambda p: cylinder(p, spot, (0, 0, 1), rad, half, 0.008), lambda c: (k.w.iron(c, RUSTY * 1.7, 0 * c.edge), over(c, step(0.60 * rad, 0.54 * rad, length((c.p - T(*spot))[:, :2])), weathered, hexa("9a5a24"), 1.2)), 80)
    drum("Arm", shoulder, 0.082, 0.098)
    k.sheet(upper, (0.062, 0.185, 0.078), RUSTY * 1.3, 0.026, (0.06, 0.08), 90, "Arm")
    k.sheet(lambda p: upper(p) - T(0.062, 0.0, 0), (0.016, 0.135, 0.070), WARRED, 0.014, tris=54, node="Arm", team=True)
    k.spikes([((0.270, 0.740, 0), (0.245, 0.925, 0), 0.040), ((0.410, 0.755, 0), (0.395, 0.915, 0), 0.036)], 44, "Arm")
    drum("Fore", elbow, 0.072, 0.084)
    k.w.piston("Fore", [[(*elbow, 0.040), (*wrist, 0.036)]], 50)
    k.sheet(lambda p: fore(p) - T(0.012, 0.020, 0), (0.050, 0.075, 0.056), RUSTY * 1.6, 0.018, tris=60, node="Fore")
    head = at(0.755, 0.505, 0, rz=-34)
    k.sheet(head, (0.075, 0.058, 0.098), RUSTY * 1.5, 0.026, (0, 0), 90, "Tool", lamp=lambda q: step(0.017, 0.013, length(torch.stack([q[:, 0] - 0.025, q[:, 2].abs() - 0.045], 1))) * (q[:, 1] > 0.03))
    for name, s in (("ClawL", -1), ("ClawR", 1)):
        hinge = (0.785, 0.475, s * 0.090)
        m.node(name, hinge, "Tool")
        m.part(name, "Main", lambda p, h=hinge: ellipsoid(p, h, (0.052, 0.052, 0.046)), lambda c: k.w.iron(c, RUSTY * 1.7, 0 * c.edge), 50)
        k.sickle(name, hinge, (0.0, 0, s), [(-0.045, -0.020), (0.060, -0.055), (0.150, -0.010), (0.200, 0.100), (0.195, 0.230), (0.140, 0.350), (0.050, 0.425), (-0.050, 0.450)],
                 [(-0.045, 0.045), (0.030, 0.060), (0.080, 0.110), (0.098, 0.200), (0.078, 0.290), (0.025, 0.375), (-0.050, 0.450)], (0.32, -0.95, 0), 230, 0.034)


@sculpture
def orc_grot_hauler(m):
    """The Grot Hauler: some great beast's head in iron, dragging a cart as long as itself."""
    k = crew(m)
    r, z = 0.175, 0.330
    m.nodes["Body"] = (0, r, 0)
    for name, x, s in (("Wheel_FL", 0.360, -1), ("Wheel_FR", 0.360, 1), ("Wheel_BL", -0.170, -1), ("Wheel_BR", -0.170, 1), ("Wheel_BL2", -0.550, -1), ("Wheel_BR2", -0.550, 1)):
        k.wheel(name, x, s * z, r, 0.075, (130, 70))
    m.part("Body", "Main", tubes([[(x, r, -0.260, 0.032), (x, r, 0.260, 0.032)] for x in (0.360, -0.170, -0.550)]), lambda c: k.w.iron(c, IRON, 0 * c.edge), 70)
    k.sheet(at(-0.150, 0.285, 0), (0.610, 0.055, 0.170), IRON * 1.1, 0.024, tris=70)
    # The bed: planks between ribbed grey boards, open for the load
    k.sheet(at(-0.330, 0.390, 0), (0.420, 0.022, 0.320), hexa("5a4632"), 0.010, tris=60)
    for s in (1, -1):
        k.sheet(at(-0.330, 0.465, s * 0.325), (0.425, 0.080, 0.018), GREY, 0.014, tris=60)
        k.sheet(at(-0.330, 0.552, s * 0.325), (0.435, 0.014, 0.030), GREY * 1.3, 0.008, tris=50)
        for x in (-0.700, -0.330, 0.050):
            k.sheet(at(x, 0.468, s * 0.340), (0.024, 0.092, 0.022), RUSTY * 1.8, 0.008, tris=36)
        for x in (-0.515, -0.140):
            k.sheet(at(x, 0.462, s * 0.348), (0.120, 0.056, 0.010), WARRED, 0.016, tris=44, team=True)
    k.sheet(at(-0.745, 0.465, 0), (0.016, 0.085, 0.310), GREY * 0.9, 0.014, tris=54)
    k.sheet(at(-0.768, 0.465, 0), (0.010, 0.055, 0.170), WARRED, 0.014, tris=44, team=True)
    k.sheet(at(0.080, 0.520, 0), (0.020, 0.140, 0.300), GREY * 0.9, 0.026, tris=54)
    for x, sz, size, y, yaw in ((-0.020, 0.170, 0.078, 0.408, 4), (-0.020, -0.165, 0.074, 0.408, -6), (-0.015, 0.020, 0.064, 0.530, 12)):
        k.crate(x, sz, size, yaw, y=y)
    m.node("Bed", (-0.430, 0.500, 0))
    # Cab: the neck of the beast, with a hatch in the clan's colour and a smoke stack on each side
    k.sheet(at(0.215, 0.510, 0), (0.130, 0.190, 0.205), RUSTY * 1.35, 0.055, (0.12, 0.14), 110)
    k.sheet(at(0.205, 0.712, 0), (0.112, 0.022, 0.160), WARRED, 0.022, (0.4, 0.4), 60, team=True)
    for s in (1, -1):
        k.sheet(at(0.360, 0.385, s * 0.325), (0.165, 0.016, 0.088), WARRED, 0.022, tris=54, team=True)
        k.pipe((0.125, 1.000, s * 0.235), (0.125, 0.480, s * 0.235), 0.036, 90, rings=2)
    # The head: a hooked snout, scowling plates, a toothed jaw that all but scrapes the ground
    snout = tubes([spline([(0.270, 0.600, 0, 0.170), (0.430, 0.615, 0, 0.165), (0.590, 0.560, 0, 0.120), (0.710, 0.470, 0, 0.066), (0.775, 0.365, 0, 0.006)], 5)], 0.01)
    face = lambda p: smax(smax(snout(p), p[:, 2].abs() - 0.140, 0.03), 0.425 + 0.10 * (p[:, 0] - 0.3) - p[:, 1] - 0.30 * (p[:, 0] - 0.62).clamp(min=0) * 4, 0.010)
    glare = lambda p: step(0.004, -0.004, torch.maximum((p[:, 1] - 0.590 - 0.38 * (0.470 - p[:, 0])).abs() - 0.020, (p[:, 0] - 0.465).abs() - 0.052)) * (p[:, 2].abs() > 0.05)
    plates = lambda p: torch.maximum(bump(p[:, 0] - 0.545 - 0.25 * (p[:, 1] - 0.55), 0.006), bump(p[:, 0] - 0.365, 0.006))

    def hide(c):
        weathered(c, hexa("8d8880"), 1.1, "6b3f22")
        c.albedo = c.albedo * ((0.62 + 0.50 * noise(c.p, 12, 3)) * (1 - 0.7 * plates(c.p)))[:, None]
        over(c, step(0.60, 0.68, noise(c.p, 9, 3)) * 0.9, lambda s: k.w.iron(s, hexa("8a3a1c"), 0 * s.edge))
        over(c, glare(c.p), hot, hexa("ff5a14"))
    m.part("Body", "Main", face, hide, 460, lambda p: -0.010 * glare(p) - 0.006 * plates(p) + 0.005 * noise(p, 15, 3), 140, 1.3)
    k.sheet(at(0.425, 0.782, 0, rz=-8), (0.110, 0.022, 0.088), WARRED, 0.022, (0.2, 0.3), 70, team=True)
    for s in (1, -1):
        k.sheet(at(0.470, 0.690, s * 0.120, rz=-20, rx=s * 40), (0.088, 0.015, 0.040), GREY * 1.2, 0.012, tris=44)
    horns = [spline([(0.430, 0.770, 0, 0.062), (0.450, 0.930, 0, 0.044), (0.500, 1.110, 0, 0.003)], 3), spline([(0.610, 0.650, 0, 0.044), (0.655, 0.740, 0, 0.030), (0.735, 0.830, 0, 0.003)], 3)]
    horns += [spline([(0.340, 0.700, s * 0.140, 0.056), (0.330, 0.800, s * 0.255, 0.044), (0.400, 0.960, s * 0.330, 0.003)], 3) for s in (1, -1)]
    k.steel("Body", horns, 300, lambda p: step(0.80, 0.76, p[:, 1]) * step(0.17, 0.15, p[:, 2].abs()) * (p[:, 0] < 0.56))
    jaw = [spline([(0.300, 0.330, s * 0.115, 0.062), (0.480, 0.250, s * 0.125, 0.060), (0.640, 0.235, s * 0.095, 0.052), (0.715, 0.250, 0, 0.046)], 4) for s in (1, -1)]
    k.steel("Body", jaw, 220, lambda p: step(0.44, 0.40, p[:, 0]))
    fangs = [[(x, 0.270, s * z, 0.026), (x + 0.020, 0.270 + h, s * z * 0.97, 0.002)] for x, z, h in ((0.500, 0.125, 0.115), (0.580, 0.112, 0.135), (0.655, 0.085, 0.120), (0.712, 0.030, 0.090)) for s in (1, -1)]
    fangs += [[(x, y, s * z, 0.024), (x + 0.012, y - 0.100, s * z * 0.95, 0.002)] for x, y, z in ((0.540, 0.470, 0.100), (0.620, 0.455, 0.075)) for s in (1, -1)]
    m.part("Body", "Main", tubes(fangs, 0.002), ivory, 260)
    # War flag, clear of the load
    k.logs([[(-0.650, 0.400, -0.348, 0.020), (-0.650, 1.420, -0.348, 0.014)]], 50)
    k.flag(-0.630, 1.345, -0.360, 0.165, 0.520, 35)


@sculpture
def orc_boma_rig(m):
    """The Boma Rig: a crane somebody painted yellow once, its grab as big as its cab."""
    k = crew(m)
    front, rear, radius, z = 0.275, -0.395, 0.145, 0.300
    m.nodes["Body"] = (-0.060, 0.260, 0)
    treads(m)
    for name, s in (("TrackL", -1), ("TrackR", 1)):
        belt(m, name, s * z, 0.088, front, rear, radius)
    for side, s in (("L", -1), ("R", 1)):
        for n, x in ((1, front), (2, rear)):
            name, w = f"Wheel_B{side}{n}", radius - 0.032
            m.node(name, (x, radius, s * z))
            rim = lambda p, x=x: length(p[:, :2] - T(x, radius))
            turn = lambda p, x=x: torch.atan2(p[:, 1] - radius, p[:, 0] - x)
            spoke = lambda p, f=rim, g=turn: step(0.45, 0.65, torch.cos(g(p) * 5)) * step(0.092, 0.088, f(p)) * step(0.040, 0.044, f(p))
            m.part(name, "Main", lambda p, x=x, s=s, w=w: cylinder(p, (x, radius, s * z), (0, 0, 1), w, 0.080, 0.010), lambda c, f=rim, h=spoke: (k.w.iron(c, hexa("9a5a24"), step(0.094, 0.098, f(c.p))), over(c, h(c.p), weathered, IRON * 0.5)), 100, lambda p, h=spoke: -0.010 * h(p))
        m.part("Body", "Main", lambda p, s=s: cylinder(p, (-0.060, 0.105, s * z), (0, 0, 1), 0.070, 0.070, 0.008), lambda c: k.w.iron(c, hexa("9a5a24"), 0 * c.edge), 50)
        k.sheet(at(-0.060, 0.155, s * 0.340), (0.200, 0.040, 0.030), IRON, 0.012, tris=44)
    k.sheet(at(-0.060, 0.205, 0), (0.250, 0.070, 0.205), IRON * 1.1, 0.024, tris=60)
    m.part("Body", "Main", lambda p: cylinder(p, (-0.060, 0.300, 0), (0, 1, 0), 0.190, 0.034, 0.008), lambda c: k.w.iron(c, RUSTY * 1.6, step(0.4, 0.8, torch.sin(torch.atan2(c.p[:, 2], c.p[:, 0] + 0.06) * 18))), 90)
    # Deck, engine house, cab
    k.striped("Body", at(-0.090, 0.355, 0), (0.440, 0.034, 0.315), 0.030, tris=90, wide=0.050)
    k.sheet(at(-0.340, 0.525, 0), (0.175, 0.145, 0.275), SUNNY, 0.034, (0.08, 0.05), 120, lamp=lambda q: step(0.045, 0.041, q[:, 1].abs()) * step(0.090, 0.086, q[:, 0].abs()) * (q[:, 2].abs() > 0.2) * step(0.2, 0.5, torch.sin(q[:, 0] * 150)))
    k.sheet(at(-0.340, 0.682, 0), (0.135, 0.018, 0.225), WARRED, 0.018, (0.4, 0.4), 60, team=True)
    k.sheet(at(0.165, 0.515, -0.165), (0.150, 0.150, 0.140), WARRED, 0.045, (0.42, 0.18), 120, team=True)
    pane = at(0.255, 0.545, -0.165, rz=24)
    k.sheet(pane, (0.020, 0.072, 0.088), IRON * 0.8, 0.012, tris=50, lamp=lambda q: step(0.050, 0.046, q[:, 1].abs()) * step(0.068, 0.064, q[:, 2].abs()) * step(0.006, 0.009, (q[:, 2].abs() - 0.024).abs()) * (q[:, 0] > 0))
    k.sheet(at(0.165, 0.680, -0.165), (0.105, 0.016, 0.125), RUSTY * 1.7, 0.014, tris=44)
    k.sheet(at(0.190, 0.450, 0.185), (0.150, 0.075, 0.115), WARRED, 0.040, (0.45, 0.2), 90, team=True)
    k.keg(-0.060, 0.235, 0.050, 0.130, y=0.388)
    k.pipe((-0.420, 1.060, 0.150), (-0.420, 0.600, 0.150), 0.044, 110, rings=2)
    k.spikes([((x, 0.680, s * 0.200), (x - 0.050, 0.830, s * 0.240), 0.034) for x, s in ((-0.440, -1), (-0.250, -1), (-0.250, 1))] + [((0.120, 0.690, -0.240), (0.095, 0.820, -0.270), 0.030), ((0.330, 0.375, 0.250), (0.440, 0.400, 0.270), 0.030), ((0.330, 0.375, -0.250), (0.440, 0.400, -0.270), 0.030)], 36)
    # Mast, boom and grab
    shoulder, elbow, wrist = (-0.030, 0.480, 0), (0.030, 1.430, 0), (0.760, 1.500, 0)
    m.node("Arm", shoulder)
    m.node("Fore", elbow, "Arm")
    m.node("Tool", wrist, "Fore")

    def drum(node, spot, rad, half):
        out = lambda p: length((p - T(*spot))[:, :2])
        m.part(node, "Main", lambda p: cylinder(p, spot, (0, 0, 1), rad, half, 0.010), lambda c: (k.w.iron(c, SUNNY * 1.1, step(0.84 * rad, 0.90 * rad, out(c.p))), over(c, step(0.52 * rad, 0.47 * rad, out(c.p)), weathered, IRON * 0.7)), 90, lambda p: -0.008 * step(0.52 * rad, 0.47 * rad, out(p)))
    drum("Arm", shoulder, 0.105, 0.110)
    mast = along(elbow, shoulder)
    k.sheet(mast, (0.066, 0.440, 0.064), GREY * 0.75, 0.022, (0.05, 0.03), 90, "Arm")
    k.sheet(lambda p: mast(p) + T(0, 0.200, 0), (0.090, 0.150, 0.082), SUNNY, 0.024, (0.05, 0.05), 70, "Arm")
    k.w.piston("Arm", [[(0.100, 0.620, 0, 0.032), (0.150, 1.020, 0, 0.032)], [(0.150, 1.020, 0, 0.018), (0.080, 1.300, 0, 0.018)]], 60)
    drum("Fore", elbow, 0.122, 0.095)
    boom = along(wrist, elbow, (0, 1, 0))
    k.striped("Fore", lambda p: boom(p) - T(0, -0.010, 0), (0.066, 0.300, 0.062), 0.020, (0.09, 0.04), 100, 0.095)
    k.sheet(lambda p: boom(p) - T(0.076, -0.030, 0), (0.014, 0.190, 0.046), WARRED, 0.010, tris=44, node="Fore", team=True)
    k.spikes([((0.030, 1.520, 0), (-0.015, 1.690, 0), 0.042)], 40, "Fore")
    drum("Tool", wrist, 0.078, 0.076)
    loops = []
    for n in range(4):  # links, every other one turned
        y, a, b = 1.385 - 0.088 * n, 0.030, 0.052
        loops.append([(0.760 + (a * cos(t) if n % 2 else 0), y + b * sin(t), 0 if n % 2 else a * cos(t), 0.0125) for t in (i * pi / 4 for i in range(9))])
    m.part("Tool", "Main", tubes(loops, 0.001), lambda c: k.w.iron(c, RUSTY * 1.9, 0 * c.edge), 300, None, 150)
    m.part("Tool", "Main", lambda p: cylinder(p, (0.760, 1.010, 0), (0, 1, 0), 0.115, 0.055, 0.020), lambda c: (k.w.iron(c, SUNNY * 1.1, 0 * c.edge), over(c, step(0.018, 0.014, (c.p[:, 1] - 1.000).abs()), lambda s: k.w.iron(s, hexa("1f1b18"), 0 * s.edge))), 110)
    for name, s in (("ClawL", -1), ("ClawR", 1)):
        m.node(name, (0.760, 0.980, s * 0.060), "Tool")
        for d in (1, -1):
            k.sickle(name, (0.760 + 0.050 * d, 0.980, s * 0.050), (0.7 * d, 0, 0.7 * s), [(-0.040, -0.040), (0.100, -0.030), (0.200, 0.070), (0.240, 0.230), (0.205, 0.400), (0.110, 0.525), (-0.045, 0.590)],
                     [(-0.040, 0.050), (0.050, 0.075), (0.115, 0.145), (0.140, 0.255), (0.110, 0.375), (0.035, 0.485), (-0.045, 0.590)], (0, -1.0, 0), 200, 0.050)


# --- aircraft -----------------------------------------------------------------------------------

def jet_width(m, name, wide):
    """Scales an empty node in the finished file, which the writer has no way to: the game's flame is as wide as that, in metres."""
    save = m.save

    def after(path):
        save(path)
        data = path.read_bytes()
        long = struct.unpack("<I", data[12:16])[0]
        doc = json.loads(data[20:20 + long])
        for node in doc["nodes"]:
            if node["name"] == name:
                node["scale"] = [wide] * 3
        text = json.dumps(doc, separators=(",", ":")).encode()
        text += b" " * (-len(text) % 4)
        rest = data[20 + long:]
        path.write_bytes(struct.pack("<4sII", b"glTF", 2, 20 + len(text) + len(rest)) + struct.pack("<I4s", len(text), b"JSON") + text + rest)
    m.save = after


def skyrippa(k):
    """The Skyrippa in its own small measure; the Flight Pit has one on its rail."""
    m = k.m
    axis = 0.285
    # Fuselage: a fat shark with its mouth open
    whole = tubes([spline([(-0.560, axis + 0.040, 0, 0.110), (-0.250, axis + 0.010, 0, 0.150), (0.150, axis, 0, 0.165), (0.420, axis + 0.005, 0, 0.158), (0.620, axis + 0.020, 0, 0.115), (0.790, axis + 0.030, 0, 0.030)], 5)], 0.01)
    bite = lambda p: (p[:, 1] - axis + 0.045 - 0.10 * (p[:, 0] - 0.40)).abs() - 0.36 * (p[:, 0] - 0.375)
    seams = lambda p: torch.stack([bump(p[:, 0] - x, 0.005) for x in (-0.300, -0.050, 0.200)], 1).amax(1)
    gaze = lambda p: step(0.004, -0.003, torch.maximum((p[:, 1] - axis - 0.062 + 0.45 * (p[:, 0] - 0.500)).abs() - 0.019, (p[:, 0] - 0.500).abs() - 0.045)) * (p[:, 2].abs() > 0.05)

    def hull(c):
        k.w.iron(c, hexa("6d5f50"), seams(c.p))
        over(c, step(0.300, 0.306, c.p[:, 0] + 0.10 * torch.sin((c.p[:, 1] + c.p[:, 2].abs()) * 26).abs()), lambda s: k.w.iron(s, hexa("9c9488"), 0 * s.edge))
        socket = step(0.085, 0.060, length(torch.stack([(c.p[:, 0] - 0.500) * 0.9, (c.p[:, 1] - axis - 0.062 + 0.45 * (c.p[:, 0] - 0.500)) * 1.7], 1))) * (c.p[:, 2].abs() > 0.05)
        c.albedo = mix(c.albedo, hexa("1a1210").expand(len(c.p), 3), socket * 0.85)
        over(c, gaze(c.p), hot, hexa("ff5a14"))
        gums = step(0.022, 0.004, bite(c.p)) * (c.p[:, 0] > 0.36)
        over(c, gums, weathered, hexa("a01c14"), 0.8)
        c.albedo = mix(c.albedo, hexa("240806").expand(len(c.p), 3), step(-0.002, -0.012, whole(c.p)) * step(0.012, 0.002, bite(c.p)))
    m.part("Body", "Main", lambda p: smax(whole(p), -bite(p) * 0.9, 0.004), hull, 520, lambda p: 0.006 * seams(p) + 0.004 * noise(p, 18, 3), 150, 1.2)
    teeth = []
    for n, x in enumerate((0.440, 0.495, 0.550, 0.605, 0.660)):
        half, mid = 0.36 * (x - 0.375), axis - 0.045 + 0.10 * (x - 0.40)
        body = 0.158 - 0.043 * max(0, (x - 0.42) / 0.2) - (0.05 * max(0, (x - 0.62) / 0.05))
        for up in (1, -1):
            y = mid + up * half
            if abs(y - axis - 0.012) > body - 0.015:
                continue  # the jaw ends before this
            wide = max(0.02, max(0.0, body ** 2 - (y - axis - 0.012) ** 2) ** 0.5 - 0.016)
            for s in (1, -1):
                teeth.append([(x, y + up * 0.010, s * wide, 0.019), (x + 0.006, y - up * min(0.058, 0.95 * half + 0.012), s * wide * 0.98, 0.002)])
    m.part("Body", "Main", tubes(teeth, 0.001), ivory, 420, None, 150)
    # The engine, from somebody else's bomber
    barrel = along((-0.790, 0.440, 0), (-0.060, 0.440, 0), (0, 1, 0))
    k.w.barrel("Body", barrel, -0.365, 0.300, 0.172, rings=(-0.340, -0.240, -0.060, 0.100), tris=300, colour=hexa("5b5652"))
    k.w.barrel("Body", barrel, 0.230, 0.365, 0.200, bore=0.74, rings=(0.250,), light=EMBER, tris=220, colour=RUSTY * 1.7)
    blades = lambda p: torch.cos(torch.atan2(p[:, 1] - 0.440, p[:, 2]) * 9 + length(p[:, 1:] - T(0.440, 0)) * 14)
    m.part("Body", "Main", lambda p: cylinder(p, (-0.070, 0.440, 0), (1, 0, 0), 0.150, 0.018, 0.004), lambda c: (weathered(c, IRON * 0.35, 0.5), over(c, step(0.0, 0.3, blades(c.p)) * step(0.040, 0.045, length(c.p[:, 1:] - T(0.440, 0))), weathered, BARE, 0.8)), 60, lambda p: 0.012 * step(0.0, 0.3, blades(p)))
    m.part("Body", "Main", tubes([[(-0.060, 0.440, 0, 0.050), (0.020, 0.440, 0, 0.006)]]), lambda c: k.w.iron(c, RUSTY * 1.8, 0 * c.edge), 40)
    for s in (1, -1):  # straps and fuel lines
        m.part("Body", "Main", tubes([spline([(-0.180, 0.540, s * 0.150, 0.018), (-0.060, 0.480, s * 0.205, 0.018), (0.080, 0.360, s * 0.165, 0.016)])]), lambda c: k.w.iron(c, hexa("8a4a1e"), 0 * c.edge), 60)
    # An orc in the open, behind a plate with a slit in it
    k.w.head((0.115, 0.510, 0), 0.72)
    k.sheet(at(0.225, 0.475, 0, rz=28), (0.012, 0.055, 0.092), RUSTY * 1.8, 0.016, tris=44)
    k.sheet(at(0.080, 0.440, 0), (0.095, 0.034, 0.110), IRON, 0.024, tris=50)
    # Tail fin with the sign on both sides
    tail = [(-0.420, 0.590), (-0.560, 0.840), (-0.610, 0.800), (-0.660, 0.900), (-0.790, 0.940), (-0.740, 0.780), (-0.790, 0.720), (-0.720, 0.600)]
    k.sheet_of("Body", tail, lambda p: p, 0.013, True, tris=100)
    for s in (1, -1):
        k.sign(lambda p, s=s: s * p[:, 2] - 0.013, lambda p: (p[:, 0] + 0.655, p[:, 1] - 0.735), 0.082, lambda p, s=s: -s * p[:, 2], 150, proud=0.004)
    # Wings like torn-off sheets, each with a sawblade let into its front
    edge = [(0.150, 0.080), (0.060, 0.330), (0.100, 0.350), (-0.070, 0.610), (-0.040, 0.640), (-0.250, 0.830), (-0.270, 0.690), (-0.370, 0.700), (-0.340, 0.560), (-0.460, 0.560), (-0.400, 0.390), (-0.520, 0.360), (-0.440, 0.080)]
    panel = [(0.090, 0.150), (0.020, 0.310), (-0.110, 0.560), (-0.240, 0.640), (-0.300, 0.540), (-0.340, 0.360), (-0.390, 0.180)]
    for name, s in (("WingL", -1), ("WingR", 1)):
        m.node(name, (-0.140, 0.270, s * 0.130))
        flat = lambda p, s=s: torch.stack([p[:, 0], p[:, 2] * s, p[:, 1] - 0.250 - 0.16 * (p[:, 2] * s - 0.1)], 1)
        k.sheet_of(name, edge, flat, 0.018, colour=RUSTY * 1.5, tris=190)
        for up in (1, -1):
            k.sheet_of(name, panel, lambda p, f=flat, up=up: f(p) - T(0, 0, up * 0.016), 0.010, True, tris=80)
        k.saw(name, lambda p, s=s: p - T(0.030, 0.335, s * 0.480), 0.150, tris=210)
    # Guns bolted under the front, on the skids it lands on
    for n, s in ((1, -1), (2, 1)):
        gun = along((0.640, 0.130, s * 0.185), (0.040, 0.130, s * 0.185), (0, 1, 0))
        k.w.barrel("Body", gun, -0.140, 0.300, 0.036, rings=(0.060, 0.180), tris=110, colour=IRON * 1.3)
        k.sheet(lambda p, f=gun: f(p) - T(0.005, -0.170, 0), (0.050, 0.130, 0.046), RUSTY * 1.6, 0.014, tris=54)
        k.sheet(at(0.100, 0.175, s * 0.150), (0.080, 0.035, 0.050), IRON, 0.012, tris=36)
        m.node("Muzzle_%d" % n, (0.645, 0.130, s * 0.185))
        k.sheet(at(-0.080, 0.016, s * 0.120), (0.300, 0.016, 0.026), RUSTY * 1.6, 0.010, tris=40)
        m.part("Body", "Main", tubes([[(x, 0.020, s * 0.120, 0.016), (x, 0.200, s * 0.090, 0.018)] for x in (0.080, -0.260)]), lambda c: k.w.iron(c, IRON, 0 * c.edge), 50)


@sculpture
def orc_skyrippa(m):
    """An engine with a shark's grin in front and an orc on top."""
    k = Junk(m, 2.1, 0.8)
    m.reach = 2.0
    m.nodes["Body"] = (-0.050, 0.300, 0)
    m.node("Jet_1", (-0.780, 0.440, 0))
    jet_width(m, "Jet_1", 0.62)
    skyrippa(k)


@sculpture
def orc_dreadzepplin(m):
    """A balloon of stolen hides behind the skull of something horned, and a boat full of bombs."""
    m.bounds = (-1.25, -0.1, -0.85), (1.25, 1.5, 0.85)
    k = Junk(m, 2.55, 0.8)
    m.reach = 2.2
    m.nodes["Body"] = (0, 0.620, 0)
    axis = 0.840
    skin = tubes([spline([(-1.020, axis + 0.030, 0, 0.050), (-0.820, axis + 0.020, 0, 0.180), (-0.450, axis, 0, 0.305), (0.000, axis, 0, 0.345), (0.420, axis, 0, 0.320), (0.700, axis - 0.010, 0, 0.240), (0.860, axis - 0.020, 0, 0.150)], 6)], 0.02)
    turn = lambda p: torch.atan2(p[:, 2], p[:, 1] - axis)
    ropes = lambda p: torch.stack([step(0.016, 0.011, (p[:, 0] - x).abs()) for x in (-0.740, -0.480, 0.300, 0.560)], 1).amax(1)
    gore = lambda p: (turn(p) / (2 * pi) * 10) % 1
    stitched = lambda p: torch.maximum(bump(gore(p) - 0.5, 0.035), bump((p[:, 0] + 0.13 * torch.floor(turn(p) / (2 * pi) * 10 + 0.5) % 0.26) % 0.26 - 0.13, 0.006))
    puffed = lambda p: skin(p) - 0.014 * torch.cos((gore(p) - 0.0) * 2 * pi) + 0.012 * bump(ropes(p) - 1, 0.6)

    def patches(c):
        strip = torch.floor(turn(c.p) / (2 * pi) * 10 + 0.5)
        cell = torch.floor((c.p[:, 0] + 0.13 * strip % 0.26) / 0.26)
        tone = scatter(strip % 10, cell)
        sail(c, hexa("8f7450"), 1.0)
        for low, colour in ((0.55, "6b4c30"), (0.72, "b09a74"), (0.88, "5a5348")):
            over(c, (tone > low) * 1.0, sail, hexa(colour), 1.0)
        c.albedo = c.albedo * (1 - 0.62 * stitched(c.p))[:, None]
        over(c, ropes(c.p), lambda s: timber(s, hexa("4a3826")))
    m.part("Body", "Main", puffed, patches, 900, lambda p: 0.008 * ropes(p) - 0.007 * stitched(p) + 0.005 * noise(p, 11, 3), 170, 0.9)
    # The band round its middle, in the clan's colour, with the sign on each side
    ragged = lambda p: (p[:, 0] + 0.090).abs() - 0.250 - 0.016 * torch.sin(turn(p) * 9)
    m.part("Body", "Team", lambda p: smax(puffed(p) - 0.010, ragged(p), 0.004), lambda c: (sail(c, TEAM, 1.2), setattr(c, "albedo", c.albedo * (1 - 0.5 * torch.maximum(stitched(c.p), step(-0.030, -0.022, ragged(c.p)) * step(-0.012, -0.018, ragged(c.p))))[:, None])), 620, lambda p: 0.006 * noise(p, 11, 3), 150)
    for s in (1, -1):
        up = 38 * pi / 180  # tipped up, so that it reads from above
        k.sign(lambda p: puffed(p) - 0.010, lambda p, s=s: (p[:, 0] + 0.090, (p[:, 1] - axis) * cos(up) - s * p[:, 2] * sin(up)), 0.190, lambda p, s=s: 0.10 - ((p[:, 1] - axis) * sin(up) + s * p[:, 2] * cos(up)), 300, proud=0.007)
    # Skull for a prow
    f = lambda p: (p - T(0.800, 0.625, 0)) / 0.70
    bone = tubes([[(-0.05, 0.36, 0, 0.260), (0.10, 0.34, 0, 0.250)], [(0.12, 0.12, 0.12, 0.120), (0.33, 0.00, 0.075, 0.070)], [(0.12, 0.12, -0.12, 0.120), (0.33, 0.00, -0.075, 0.070)], [(0.25, 0.10, 0, 0.09), (0.36, -0.02, 0, 0.065)],
                  [(0.06, 0.42, 0.235, 0.060), (0.26, 0.35, 0.12, 0.068), (0.31, 0.26, 0.03, 0.050)], [(0.06, 0.42, -0.235, 0.060), (0.26, 0.35, -0.12, 0.068), (0.31, 0.26, -0.03, 0.050)],
                  [(0.00, 0.12, 0.230, 0.055), (0.18, 0.08, 0.205, 0.060)], [(0.00, 0.12, -0.230, 0.055), (0.18, 0.08, -0.205, 0.060)]], 0.045)
    sockets = lambda q: length(torch.stack([(q[:, 0] - 0.28) * 0.7, (q[:, 1] - 0.225 - 0.30 * (q[:, 2].abs() - 0.130)) * 1.15, q[:, 2].abs() - 0.132], 1)) - 0.088
    nose = lambda q: length(torch.stack([(q[:, 0] - 0.36) * 0.5, (q[:, 1] - 0.085) * 0.75, (q[:, 2].abs() - 0.024) * 1.6], 1)) - 0.032

    def skull(c):
        q = f(c.p)
        ivory(c)
        dark = step(0.012, -0.010, torch.minimum(sockets(q), nose(q)))
        c.albedo = mix(c.albedo, hexa("1c0f08").expand(len(c.p), 3), dark)
        over(c, step(0.050, 0.036, length(torch.stack([q[:, 1] - 0.225, q[:, 2].abs() - 0.132], 1))) * step(0.3, 0.9, dark), hot, hexa("ff5a14"))
    m.part("Body", "Main", lambda p: smax(smax(smax(bone(f(p)), -sockets(f(p)), 0.02), -nose(f(p)), 0.01), -0.060 - f(p)[:, 1], 0.02) * 0.70, skull, 640, lambda p: 0.006 * noise(p, 22, 3), 160, 1.2)
    fangs = tubes([[(x, 0.00, z, w), (x + 0.03, -low, z * 0.97, 0.003)] for x, z, w, low in ((0.360, 0.028, 0.026, 0.12), (0.340, 0.080, 0.030, 0.20), (0.270, 0.120, 0.034, 0.15), (0.190, 0.160, 0.030, 0.15)) for z in (z, -z)])
    m.part("Body", "Main", lambda p: fangs(f(p)) * 0.70, ivory, 200)
    horns = tubes([spline([(0.02, 0.48, s * 0.190, 0.080), (0.02, 0.62, s * 0.360, 0.066), (0.14, 0.72, s * 0.470, 0.042), (0.32, 0.74, s * 0.480, 0.004)], 4) for s in (1, -1)])
    m.part("Body", "Main", lambda p: horns(f(p)) * 0.70, ivory, 180, lambda p: 0.004 * torch.sin(p[:, 2] * 110))
    # Spikes on its back, and fins cut from doors
    k.spikes([((x, axis + h - 0.020, 0), (x - 0.045, axis + h + 0.125, 0), 0.036) for x, h in ((0.560, 0.285), (0.330, 0.335), (-0.450, 0.310), (-0.640, 0.245))], 40)
    k.spikes([((x, axis + 0.190, s * 0.265), (x - 0.030, axis + 0.290, s * 0.370), 0.032) for x in (0.420, -0.480) for s in (1, -1)], 36)
    fin = [(-0.600, 0.200), (-0.800, 0.420), (-0.850, 0.380), (-0.920, 0.470), (-1.090, 0.450), (-1.020, 0.320), (-1.090, 0.230), (-1.000, 0.030), (-0.800, 0.080)]
    for roll in (0, 105, -105):
        k.sheet_of("Body", fin, lambda p, a=roll: turned(p, (0, axis + 0.020, 0), rx=a), 0.016, True, tris=100, seams=0.16)
    # The boat: planks, iron, a wheelhouse with lit slits
    boat = tubes([spline([(-0.460, 0.330, 0, 0.070), (-0.200, 0.300, 0, 0.115), (0.150, 0.300, 0, 0.120), (0.390, 0.325, 0, 0.070), (0.500, 0.350, 0, 0.012)], 4)], 0.01)
    planks = lambda p: bump(p[:, 1] % 0.050 - 0.025, 0.004)
    bands = lambda p: torch.stack([step(0.020, 0.016, (p[:, 0] - x).abs()) for x in (-0.330, -0.060, 0.210)], 1).amax(1)
    m.part("Body", "Main", lambda p: smax(boat(p * T(1, 1, 0.80)), p[:, 1] - 0.355, 0.006), lambda c: (timber(c, hexa("7a5030")), setattr(c, "albedo", c.albedo * (1 - 0.6 * planks(c.p))[:, None]), over(c, bands(c.p), lambda s: k.w.iron(s, RUSTY * 1.6, 0 * s.edge))), 320, lambda p: 0.008 * bands(p) - 0.005 * planks(p), 140)
    k.sheet(at(0.090, 0.410, 0), (0.150, 0.070, 0.100), RUSTY * 1.4, 0.022, (0.1, 0.1), 80, lamp=lambda q: step(0.020, 0.016, q[:, 1].abs()) * torch.maximum(step(0.075, 0.070, q[:, 2].abs()) * (q[:, 0] > 0.1), step(0.100, 0.095, q[:, 0].abs()) * (q[:, 2].abs() > 0.06)) * step(0.008, 0.012, (torch.minimum(q[:, 0].abs(), q[:, 2].abs()) - 0.030).abs()))
    k.spikes([((0.460, 0.345, 0), (0.640, 0.395, 0), 0.036)], 40)
    k.chain([(0.380, 0.350, 0.060), (0.460, 0.480, 0.110), (0.560, 0.640, 0.150)], 0.012, link=110, tris=36)
    k.chain([(0.380, 0.350, -0.060), (0.460, 0.480, -0.110), (0.560, 0.640, -0.150)], 0.012, link=110, tris=36)
    for s in (1, -1):
        m.part("Body", "Main", tubes([[(x, 0.330, s * 0.130, 0.011), (x * 1.12, 0.640, s * 0.255, 0.011)] for x in (-0.340, -0.060, 0.220)]), lambda c: timber(c, hexa("4a3826")), 60)
    # Bombs in their rack
    for x in (-0.240, 0.220):
        k.sheet(at(x, 0.165, 0), (0.016, 0.040, 0.165), RUSTY * 1.7, 0.008, tris=36)
    for s in (1, -1):
        k.sheet(at(-0.010, 0.175, s * 0.160), (0.270, 0.012, 0.012), RUSTY * 1.6, 0.005, tris=30)
    for x, z in ((0.110, 0.110), (0.110, 0.0), (0.110, -0.110), (-0.140, 0.110), (-0.140, 0.0), (-0.140, -0.110)):
        k.bomb(x, 0.075, z, 0.052, 0.230, 84)
    m.node("Muzzle_1", (0, 0.010, 0))
    # An engine out on each side: a drum, a pipe, a propeller behind it
    for n, s in ((1, -1), (2, 1)):
        x, y, z = -0.300, 0.500, s * 0.500
        m.part("Body", "Main", tubes([[(-0.260, 0.350, s * 0.100, 0.024), (x, y, z, 0.024)], [(-0.360, 0.660, s * 0.230, 0.018), (x, y, z, 0.018)]]), lambda c: k.w.iron(c, IRON * 1.2, 0 * c.edge), 60)
        m.part("Body", "Main", lambda p, y=y, z=z: cylinder(p, (-0.300, y, z), (1, 0, 0), 0.082, 0.120, 0.022), lambda c, y=y, z=z: k.w.iron(c, AMBERED * 1.2, step(0.4, 0.8, torch.sin(c.p[:, 0] * 95)) * 0.8), 100, lambda p: 0.006 * step(0.4, 0.8, torch.sin(p[:, 0] * 95)))
        k.pipe((-0.330, 0.930, z), (-0.260, 0.540, z), 0.042, 100, rings=2)
        name, hub = "Prop_%d" % n, T(-0.460, y, z)
        m.node(name, (-0.460, y, z))
        long = 0.185

        def screw(p, hub=hub):
            q = p - hub
            d = cylinder(q, (0, 0, 0), (1, 0, 0), 0.036, 0.034, 0.010)
            for a in (0, 120, 240):
                b = turned(q, (0, 0, 0), rx=a)
                b = turned(b, (0, 0, 0), ry=32)
                d = torch.minimum(d, block(b - T(0, long / 2 + 0.010, 0), (0.007, long / 2, 0.036), 0.010, (0, -0.10), 0, 0.003))
            return d
        m.part(name, "Main", screw, lambda c, hub=hub: (weathered(c, hexa("a9a39a"), 1.2, "6b4a34"), over(c, step(0.145, 0.150, length(c.p - hub)), weathered, SUNNY, 1.0), over(c, step(0.046, 0.042, length(c.p - hub)), lambda s_: k.w.iron(s_, RUSTY * 1.6, 0 * s_.edge))), 170, None, 130, 1.3)
        m.part("Body", "Main", lambda p, y=y, z=z: cylinder(p, (-0.430, y, z), (1, 0, 0), 0.018, 0.030, 0.004), lambda c: k.w.iron(c, IRON, 0 * c.edge), 24)
