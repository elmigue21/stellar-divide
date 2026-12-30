"""Orc buildings of the concept picture: stockades of dark logs and nailed iron, tusks, skulls, fire and torn banners.

Laid out small, with a footprint about 0.94 wide; m.scale makes them full size."""
from math import cos, pi, sin

import torch

from .orc_buildings import Camp
from .orc_gorefang import TEAM
from .orc_units import EMBER, IRON, at, hot
from .orc_warband import AMBERED, BARE, HORN, RUSTY, WARRED, Walker, orc_dreadmaw, painted_bone, skullmark
from .sculpt import (Placed, T, along, block, bump, cloth, cylinder, ellipsoid, hanging, hexa, length, made_of, mix, noise, over, scatter, sculpture, shine,
                     smax, smin, spline, step, tubes, turned, weathered)

LOG, HIDE, IVORY, CRATE = hexa("3f2d20"), hexa("a98a5e"), hexa("e6d3a8"), hexa("9a6a34")
BLAZE = hexa("ffc04a")


def grain(p, fine=60):
    return noise(p * T(1, 0.10, 1), fine, 3)


def timber(c, colour=LOG):
    """Old split logs: long dark cracks, pale worn ridges, mud at the foot."""
    g = grain(c.p)
    c.albedo = colour * (0.40 + 1.05 * g)[:, None]
    c.albedo = c.albedo * (1 - 0.60 * step(0.62, 0.70, grain(c.p, 34)))[:, None]
    c.albedo = mix(c.albedo, hexa("9c8468").expand(len(c.p), 3), step(0.25, 0.8, c.edge) * 0.55)
    c.albedo = mix(c.albedo, hexa("2a1e14").expand(len(c.p), 3), step(0.10, 0.03, c.p[:, 1]) * 0.6)
    c.rough = torch.full((len(c.p),), 0.92)


def sail(c, colour, wear):
    """Cloth seen from a distance: folds, fading and dirt, with no weave to shimmer."""
    cloth(c, colour, 0)
    made_of(c, None)
    fade = noise(c.p, 8, 3)
    c.albedo = colour * (0.62 + 0.45 * fade + 0.16 * (noise(c.p * T(1, 0.15, 1), 60, 2) - 0.5) + 0.12 * c.n[:, 1])[:, None]
    c.albedo = mix(c.albedo, hexa("3a2c1e").expand(len(c.p), 3), step(0.62, 0.80, noise(c.p, 13, 3)) * 0.35 * wear)


def ivory(c):
    painted_bone(c)
    c.albedo = mix(c.albedo, hexa("d9b47c").expand(len(c.p), 3), torch.full((len(c.p),), 0.50))
    c.albedo = c.albedo * (0.80 + 0.35 * noise(c.p * T(1, 0.3, 1), 30, 3))[:, None]
    c.albedo = c.albedo * (1 - 0.22 * bump(noise(c.p, 11, 2) - 0.5, 0.010))[:, None]


def blaze(c):
    """A room full of fire: white-gold low down, red and sooty above."""
    low = c.p[:, 1] - 0.05
    lick = noise(c.p * T(1, 0.45, 1), 22, 3)
    shine(c, EMBER)
    heat = (1.05 - low / 0.22 + 0.9 * (lick - 0.5)).clamp(0, 1)
    c.glow = mix(hexa("a02a04").expand(len(c.p), 3), hexa("ff8a1c").expand(len(c.p), 3), step(0.15, 0.55, heat))
    c.glow = mix(c.glow, BLAZE.expand(len(c.p), 3) * 1.1, step(0.60, 0.95, heat))


class Hold(Camp):
    def __init__(self, m, scale, half):
        super().__init__(m, scale, half)
        self.w = Walker(m)

    def sheet(self, place, half, colour=RUSTY, cut=0.012, taper=(0, 0), tris=54, node="Body", team=False, **more):
        self.w.scrap(node, place, half, cut, taper, colour, 0.010, tris, team, **more)

    def logs(self, paths, tris, colour=LOG, node="Body"):
        """Rough logs, each a path of (x, y, z, radius)."""
        f = tubes(paths)
        self.m.part(node, "Main", lambda p: f(p) * 0.95, lambda c: timber(c, colour), tris, lambda p: 0.006 * (1 - step(0.55, 0.70, grain(p, 34))))

    def horns(self, spots, tris=40, colour=HORN, node="Body"):
        """Curved iron-collared spikes: (root, tip, radius)."""
        for root, tip, r in spots:
            self.w.horn(node, root, tip, r, tris)

    def tusk(self, points, tris=190):
        self.m.part("Body", "Main", tubes([spline(points, 5)]), ivory, tris, lambda p: 0.006 * noise(p * T(1, 0.3, 1), 30, 3), 130)
        x, y, z, r = points[0]
        self.m.part("Body", "Main", lambda p: cylinder(p, (x, y + 0.035, z), (points[1][0] - x, points[1][1] - y, points[1][2] - z), r * 1.14, 0.030, 0.010), lambda c: self.w.iron(c, RUSTY * 1.4, 0 * c.edge), 70)

    def palisade(self, radius, low, high, count, lean=0.0, square=0.0, centre=(0, 0), gap=None, tris=520, plates=0.42, tall=0.05):
        """A closed wall of upright logs, with iron sheets nailed over some of them.
        radius is a pair for x and z; square runs from 0, round, to 1, nearly square; gap(angle) is where no wall stands."""
        cx, cz = centre
        rx, rz = radius
        power = 2 + 6 * square

        def frame(p):
            up = ((p[:, 1] - low) / (high - low)).clamp(0, 1)
            x, z = (p[:, 0] - cx) / (rx - lean * up), (p[:, 2] - cz) / (rz - lean * up)
            far = (x.abs() ** power + z.abs() ** power + 1e-9) ** (1 / power)
            turn = torch.atan2(z, x) / (2 * pi) * count
            which = torch.floor(turn)
            return far, turn - which - 0.5, which, up

        def shape(p):
            far, side, which, up = frame(p)
            d = (far - 1) * min(rx, rz) + 0.20 * min(rx, rz) * (2 * pi / count) * (4 * side * side)
            top = high + tall * (scatter(which, which * 0 + 2) - 0.5) - 0.35 * (side.abs() * (2 * pi / count) * min(rx, rz))
            return smax(d, torch.maximum(p[:, 1] - top, low - p[:, 1]), 0.006) * 0.72

        def nailed(p):
            far, side, which, up = frame(p)
            row = torch.floor(up * 3.2 + scatter(torch.floor(which / 2), which * 0 + 7))
            on = scatter(torch.floor(which / 2), row + 11) < plates
            tone = scatter(torch.floor(which / 2), row + 23)
            v = (up * 3.2 + scatter(torch.floor(which / 2), which * 0 + 7)) % 1
            u = ((which % 2) + side + 0.5) / 2
            return on * step(0.02, 0.05, v) * step(0.98, 0.95, v), tone, u, v

        def paint(c):
            far, side, which, up = frame(c.p)
            timber(c)
            c.albedo = c.albedo * (0.70 + 0.55 * scatter(which, which * 0 + 5))[:, None]
            c.albedo = c.albedo * (1 - 0.75 * step(0.40, 0.49, side.abs()))[:, None]
            on, tone, u, v = nailed(c.p)
            for k, colour in enumerate((RUSTY * 1.5, hexa("8a4a1e"), hexa("5c5650"))):
                over(c, on * (tone >= k / 3) * (tone < (k + 1) / 3), lambda s, colour=colour: self.w.iron(s, colour, 0 * s.edge))
            nails = step(0.05, 0.03, length(torch.stack([(u - 0.5).abs() - 0.38, ((v - 0.5).abs() - 0.36) * 1.2], 1)))
            c.albedo = c.albedo * (1 + 0.9 * on * nails)[:, None]
            band = step(0.045, 0.035, (up - 0.80).abs())
            over(c, band, lambda s: self.w.iron(s, RUSTY * 1.2, 0 * s.edge))
        self.m.part("Body", "Main", shape, paint, tris, lambda p: 0.006 * nailed(p)[0] + 0.004 * grain(p, 34) + 0.007 * step(0.045, 0.035, (frame(p)[3] - 0.80).abs()), 160)

    def dome(self, centre, radii, ribs, bottom, tris=420, colour=hexa("5a514a"), team=None):
        """A roof of riveted plates between thick ribs. team(angle) says which of them are painted in the team's colour."""
        angle = lambda p: torch.atan2(p[:, 2] - centre[2], p[:, 0] - centre[0]) / (2 * pi) * ribs
        side = lambda p: ((angle(p) % 1) - 0.5).abs()
        ring = lambda p: (p[:, 1] - bottom) / (centre[1] + radii[1] - bottom)
        lap = lambda p: (ring(p) * 3.2 + 0.5 * (torch.floor(angle(p)) % 2)) % 1
        far = lambda p: length(p[:, [0, 2]] - T(centre[0], centre[2]))
        rib = lambda p: step(0.032, 0.026, (0.5 - side(p)) * far(p) * 2 * pi / ribs)
        shape = lambda p: smax(ellipsoid(p, centre, radii) + 0.016 * (1 - 4 * side(p) ** 2) * 0, bottom - p[:, 1], 0.008)

        def paint(c):
            tone = scatter(torch.floor(angle(c.p)), torch.floor(ring(c.p) * 3.2 + 0.5 * (torch.floor(angle(c.p)) % 2)))
            self.w.iron(c, colour, 0 * c.edge)
            over(c, (tone > 0.72) * 1.0, lambda s: self.w.iron(s, hexa("8a4a1e"), 0 * s.edge))
            c.albedo = c.albedo * ((0.70 + 0.5 * tone) * (0.45 + 0.55 * step(0.0, 0.10, lap(c.p))))[:, None]
            over(c, rib(c.p), lambda s: self.w.iron(s, RUSTY * 1.8, step(0.3, 0.7, torch.sin(ring(s.p) * 90)) * 0.5))
        self.m.part("Body", "Main", shape, paint, tris, lambda p: 0.012 * rib(p) + 0.006 * step(0.0, 0.10, lap(p)), 150)
        if team:
            self.m.part("Body", "Team", lambda p: smax(smax(shape(p) - 0.008, 0.034 - (0.5 - side(p)) * far(p) * 2 * pi / ribs, 0.003), torch.where(team(torch.floor(angle(p))), ring(p) - 0.80, ring(p) * 0 + 0.1), 0.003),
                        lambda c: (self.w.iron(c, TEAM, 0 * c.edge), setattr(c, "albedo", c.albedo * (0.55 + 0.45 * step(0.0, 0.10, lap(c.p)))[:, None])), round(tris * 0.7), lambda p: 0.005 * step(0.0, 0.10, lap(p)), 140)

    def gate(self, x, z, wide, high, deep=0.05, y=0.045, frame=0.030, yaw=0.0, colour=RUSTY, tris=150, arch=0.6):
        """An iron doorway full of fire. arch is how round its head is."""
        place = lambda p: turned(p, (x, y, z), ry=yaw)

        def hole(q, w, h):
            round_ = arch * w
            return smax(q[:, 2].abs() - w, torch.maximum(length(torch.stack([(q[:, 2].abs() - w + round_).clamp(min=0), (q[:, 1] - h + round_).clamp(min=0)], 1)) - round_, -q[:, 1]), 0.002)
        inner = lambda q: hole(q, wide, high)
        rivet = lambda q: step(0.40, 0.7, torch.sin((q[:, 1] + q[:, 2]) * 130)) * step(0.008, 0.005, (inner(q) - frame * 0.5).abs()) * (q[:, 0] > deep * 0.8)
        self.m.part("Body", "Main", lambda p: smax(smax(hole(place(p), wide + frame, high + frame), place(p)[:, 0].abs() - deep, 0.010), -smax(inner(place(p)), -place(p)[:, 0], 0.003), 0.004),
                    lambda c: self.w.iron(c, colour * 1.3, torch.maximum(rivet(place(c.p)), step(0.008, 0.005, inner(place(c.p)).abs()))), tris, lambda p: 0.006 * rivet(place(p)))
        self.m.part("Body", "Main", lambda p: smax(hole(place(p), wide + 0.008, high + 0.008), (place(p)[:, 0] - deep * 0.18).abs() - 0.012, 0.002), blaze, 90)
        # Flames on the threshold
        tongues = tubes([[(deep * 0.62, 0.0, d * wide, 0.030 * wide / 0.07), (deep * 0.55, h * high, d * wide * 0.9 + 0.01, 0.002)] for d, h in ((-0.62, 0.35), (-0.25, 0.52), (0.18, 0.42), (0.58, 0.30))], 0.008)
        self.m.part("Body", "Main", lambda p: smax(tongues(place(p)), -place(p)[:, 1], 0.002), lambda c: (shine(c, BLAZE), setattr(c, "glow", mix(hexa("ff7a14").expand(len(c.p), 3), BLAZE.expand(len(c.p), 3), step(0.09, 0.0, c.p[:, 1] - y)))), 70)

    def flag(self, x, y, z, wide, long, yaw=0.0, post=False):
        """A torn banner in the team's colour with the horde's white skull, hung from a bone and free to swing."""
        f = lambda p: turned(p, (x, y, z), ry=yaw)
        number = 1 + sum(1 for name in self.m.parents if name.startswith("Loose_Banner"))
        name = "Loose_Banner_%d" % number
        self.logs_like(f, wide)
        if post:
            poles = tubes([[(-0.012, -y + 0.03, s * wide * 1.05, 0.013), (-0.012, 0.045, s * wide * 1.05, 0.010)] for s in (1, -1)])
            self.m.part("Body", "Main", lambda p: poles(f(p)), timber, 60)
        self.m.hang(name, (x, y, z))
        swing = hanging((0, -0.012, 0), (0, -long, 0), wide=2 * wide)
        wave = lambda q: q[:, 0] - 0.014 - 0.006 * torch.sin(q[:, 1] * 26 + q[:, 2] * 22)
        torn = lambda q: -long + 0.16 * long * (1 - torch.cos(q[:, 2] / wide * pi * 2.5).abs()) + 0.10 * long * (q[:, 2] / wide).abs() - q[:, 1]
        self.m.part(name, "Team", lambda p: torch.stack([wave(f(p)).abs() - 0.006, f(p)[:, 2].abs() - wide * (1 - 0.10 * torch.sin(f(p)[:, 1] * 40).abs()), f(p)[:, 1], torn(f(p))], 1).amax(1) * 0.8, lambda c: sail(c, TEAM * 0.95, 1.2), 90, grid=130, sway=lambda p: swing(f(p)))
        mark = lambda p: skullmark(f(p)[:, 2] / (wide * 0.72), (f(p)[:, 1] + long * 0.42) / (wide * 0.72))
        # A second, slightly thicker sheet carries the sign, cut to its shape
        self.m.part(name, "Main", lambda p: smax(torch.maximum((wave(f(p)) - 0.004).abs() - 0.0055, (length((f(p)[:, 1:] + T(long * 0.42, 0)) / T(0.98, 0.92)) - wide * 0.86)), (0.5 - mark(p)) * 0.010, 0.001) * 0.7,
                    lambda c: sail(c, hexa("e8e0cc"), 0.5), 300, grid=190, sway=lambda p: swing(f(p)))

    def logs_like(self, f, wide):
        bar = tubes([[(0.0, 0.006, -wide * 1.20, 0.011), (0.0, 0.006, wide * 1.20, 0.011)], [(0, 0.006, -wide * 1.20, 0.016), (0, 0.030, -wide * 1.40, 0.003)], [(0, 0.006, wide * 1.20, 0.016), (0, 0.030, wide * 1.40, 0.003)]])
        self.m.part("Body", "Main", lambda p: bar(f(p)), ivory, 60)

    def awning(self, a, b, wide, sag=0.016, posts=True, team=True):
        """Cloth stretched from a high edge at a to a low one at b, both (x, y, z) at its middle; wide is half its width."""
        a, b = T(*a), T(*b)
        run = b - a
        flat = T(float(run[0]), 0, float(run[2]))
        ahead = flat / length(flat)
        side = T(-float(ahead[2]), 0, float(ahead[0]))
        far = float(length(flat))

        def frame(p):
            q = p - a
            t = (q @ ahead) / far
            u = (q @ side) / wide
            level = a[1] + run[1] * t - sag * 4 * t.clamp(0, 1) * (1 - t.clamp(0, 1)) - 0.45 * sag * (1 - u.clamp(-1, 1) ** 2) + 0.006 * torch.sin(u * 9)
            return t, u, p[:, 1] - level

        def paint(c):
            t, u, _ = frame(c.p)
            sail(c, TEAM if team else HIDE, 1.2)
            c.albedo = c.albedo * (0.70 + 0.45 * noise(c.p, 14, 3))[:, None]
            seam = bump((u * 1.5 + 0.5) % 1 - 0.5, 0.03)
            c.albedo = c.albedo * (1 - 0.45 * seam)[:, None]
        self.m.part("Body", "Team" if team else "Main", lambda p: torch.stack([(frame(p)[2]).abs() - 0.0075, (frame(p)[1].abs() - 1) * wide, (-frame(p)[0]) * far, (frame(p)[0] - 1 + 0.05 * (torch.sin(frame(p)[1] * 11).abs())) * far], 1).amax(1) * 0.75, paint, 150, lambda p: 0.005 * noise(p, 16, 2), 130)
        if posts:
            ends = [(b + side * s * wide * 0.94) for s in (1, -1)]
            self.logs([[(float(e[0]), 0.03, float(e[2]), 0.015), (float(e[0]), float(e[1]) + 0.045, float(e[2]), 0.010)] for e in ends], 60)

    def crate(self, x, z, size, yaw=0, y=0.045, colour=CRATE):
        place = at(x, y + size * 0.8, z, ry=yaw)
        rim = lambda q: step(-size * 0.26, -size * 0.22, (q.abs() / T(size, size * 0.8, size * 1.15) - 1).topk(2, 1).values[:, 1] * size)
        slats = lambda q: bump(q[:, 1] % (size * 0.40) - size * 0.20, 0.004)

        def paint(c):
            q = place(c.p)
            timber(c, colour)
            c.albedo = c.albedo * (1 - 0.6 * slats(q) * (1 - rim(q)))[:, None]
            over(c, rim(q) * (scatter(torch.zeros(len(q)) + x * 99, q[:, 0] * 0) > 0.4), lambda s: self.w.iron(s, RUSTY * 1.5, 0 * s.edge))
        self.m.part("Body", "Main", lambda p: block(place(p), (size, size * 0.8, size * 1.15), size * 0.10, bevel=0.005), paint, 44, lambda p: 0.005 * rim(place(p)) - 0.003 * slats(place(p)))

    def rail(self, points, high, tris=90):
        """Posts with a sharpened pole laid along them."""
        paths = [[(x, 0.03, z, 0.016), (x * 1.01, high * (0.92 + 0.16 * (k % 2)), z * 1.01, 0.013), (x * 1.02, high * (1.18 + 0.16 * (k % 2)), z * 1.02, 0.002)] for k, (x, z) in enumerate(points)]
        paths += [[(x0, high * 0.78, z0, 0.012), (x1, high * 0.74, z1, 0.011)] for (x0, z0), (x1, z1) in zip(points, points[1:])]
        self.logs(paths, tris)


def ring(count, rx, rz, centre=(0, 0), start=0.0, skip=lambda a: False):
    for k in range(count):
        a = start + 2 * pi * k / count
        if not skip((a + pi) % (2 * pi) - pi):
            yield k, a, centre[0] + rx * cos(a), centre[1] + rz * sin(a)


@sculpture
def orc_warlords_landing(m):
    """A stockade with the horned skull of some giant beast over a gate full of fire."""
    k = Hold(m, 3.94, 0.475)
    k.ground(0.045)
    front = lambda a: abs(a) < 0.62
    k.palisade((0.385, 0.405), 0.03, 0.500, 30, 0.085, 0.55, (-0.050, 0), tris=760, plates=0.38, tall=0.06)
    # Roof of hides and iron inside the wall
    k.dome((-0.050, 0.440, 0), (0.300, 0.150, 0.325), 12, 0.440, 330, team=lambda n: n % 6 > 0.5)
    k.logs([[(x + 0.03 * cos(a), 0.02, z + 0.03 * sin(a), 0.030), (x - 0.085 * cos(a), 0.560, z - 0.085 * sin(a), 0.024)] for i, a, x, z in ring(12, 0.385, 0.400, (-0.050, 0), 0.26, front)], 420)
    k.horns([((x - 0.080 * cos(a), 0.530, z - 0.080 * sin(a)), (x + 0.015 * cos(a), 0.690 + 0.05 * (i % 2), z + 0.015 * sin(a)), 0.030) for i, a, x, z in ring(12, 0.385, 0.400, (-0.050, 0), 0.26, front)], 34)
    # Gatehouse and the skull on it
    k.sheet(at(0.270, 0.260, 0), (0.110, 0.230, 0.165), RUSTY, 0.030, (0.10, 0.12), 80)
    k.logs([[(0.400, 0.02, s * 0.165, 0.036), (0.345, 0.480, s * 0.125, 0.030)] for s in (1, -1)] + [[(0.350, 0.02, s * 0.215, 0.030), (0.300, 0.500, s * 0.165, 0.024)] for s in (1, -1)], 180)
    k.gate(0.372, 0, 0.082, 0.245, 0.050, frame=0.020, arch=0.9)
    q_ = lambda p: turned(p, (0.300, 0.455, 0), rz=-6) / 0.42
    dome = tubes([[(0.02, 0.35, 0, 0.275), (0.12, 0.33, 0, 0.260)], [(0.14, 0.12, 0.13, 0.130), (0.30, 0.02, 0.105, 0.085)], [(0.14, 0.12, -0.13, 0.130), (0.30, 0.02, -0.105, 0.085)],
                  [(0.27, 0.10, 0, 0.09), (0.34, 0.00, 0, 0.075)], [(0.10, 0.40, 0.255, 0.060), (0.29, 0.33, 0.12, 0.068), (0.33, 0.26, 0.03, 0.050)], [(0.10, 0.40, -0.255, 0.060), (0.29, 0.33, -0.12, 0.068), (0.33, 0.26, -0.03, 0.050)],
                  [(0.02, 0.12, 0.250, 0.060), (0.20, 0.09, 0.225, 0.065)], [(0.02, 0.12, -0.250, 0.060), (0.20, 0.09, -0.225, 0.065)]], 0.045)
    sockets = lambda q: length(torch.stack([(q[:, 0] - 0.30) * 0.7, (q[:, 1] - 0.225 - 0.30 * (q[:, 2].abs() - 0.135)) * 1.15, q[:, 2].abs() - 0.140], 1)) - 0.094
    nostril = lambda q: smax(length(torch.stack([(q[:, 0] - 0.37) * 0.5, (q[:, 1] - 0.085) * 0.75, (q[:, 2].abs() - 0.024) * 1.6], 1)) - 0.034, q[:, 0] * 0 - 1, 0.001)

    def skull(c):
        q = q_(c.p)
        ivory(c)
        dark = step(0.012, -0.010, torch.minimum(sockets(q), nostril(q)))
        c.albedo = mix(c.albedo, hexa("1c0f08").expand(len(c.p), 3), dark)
        over(c, step(0.030, 0.020, length(torch.stack([q[:, 1] - 0.225, q[:, 2].abs() - 0.140], 1))) * step(0.3, 0.9, dark), hot, hexa("ff5a14"))
    m.part("Body", "Main", lambda p: smax(smax(smax(dome(q_(p)), -sockets(q_(p)), 0.02), -nostril(q_(p)), 0.01), -0.055 - q_(p)[:, 1], 0.02) * 0.42, skull, 760, lambda p: 0.005 * noise(p, 26, 3), 160, 1.2)
    teeth = tubes([[(x, 0.00, z, r), (x + 0.03, -low, z * 0.97, 0.003)] for x, z, r, low in ((0.360, 0.028, 0.026, 0.13), (0.345, 0.082, 0.028, 0.16), (0.290, 0.135, 0.042, 0.33), (0.220, 0.180, 0.030, 0.17), (0.150, 0.205, 0.028, 0.14)) for z in (z, -z)])
    m.part("Body", "Main", lambda p: teeth(q_(p)) * 0.42, ivory, 300)
    horns = tubes([spline([(0.00, 0.56, s * 0.170, 0.072), (0.02, 0.76, s * 0.235, 0.060), (0.05, 0.96, s * 0.200, 0.004)], 4) for s in (1, -1)])
    m.part("Body", "Main", lambda p: horns(q_(p)) * 0.42, ivory, 150)
    for s in (1, -1):
        k.flag(0.400, 0.360, s * 0.290, 0.076, 0.260, -s * 18, True)
    # Tents of hide at the sides, crates and stakes
    k.awning((0.060, 0.270, 0.345), (0.060, 0.190, 0.462), 0.120)
    k.awning((-0.080, 0.290, -0.345), (-0.080, 0.200, -0.462), 0.140)
    k.crate(0.270, 0.400, 0.034, 12)
    k.crate(0.235, -0.410, 0.030, -20)
    k.crate(-0.330, 0.405, 0.032, 30)
    k.horns([((0.420, 0.040, s * 0.420), (0.440, 0.180, s * 0.440), 0.022) for s in (1, -1)] + [((0.445, 0.04, s * 0.215), (0.462, 0.150, s * 0.225), 0.020) for s in (1, -1)], 30)


@sculpture
def orc_scrap_harvester(m):
    """A rusty pump jack nodding over blue crystals."""
    k = Hold(m, 2.94, 0.4667)
    k.ground(0.045)
    # The beam, on a leaning frame
    beam = lambda p: turned(p, (-0.020, 0.690, 0), rz=7)
    k.sheet(beam, (0.330, 0.040, 0.046), AMBERED * 1.05, 0.012, tris=90)
    for x in (-0.180, 0.0, 0.180):
        k.sheet(lambda p, x=x: beam(p) - T(x, 0, 0), (0.022, 0.050, 0.056), RUSTY * 1.8, 0.010, tris=44)
    k.sheet(lambda p: beam(p) - T(0.060, 0.045, 0), (0.200, 0.010, 0.034), WARRED, 0.006, tris=50, team=True)
    hammer = [(0.300, 0.735), (0.390, 0.790), (0.440, 0.740), (0.452, 0.640), (0.420, 0.545), (0.375, 0.560), (0.370, 0.660), (0.300, 0.680)]

    def inside(p):
        x, y = p[:, 0], p[:, 1]
        d = torch.full((len(p),), 9.0)
        sign = torch.ones(len(p))
        for (x0, y0), (x1, y1) in zip(hammer, hammer[1:] + hammer[:1]):
            ex, ey = x1 - x0, y1 - y0
            t = (((x - x0) * ex + (y - y0) * ey) / (ex * ex + ey * ey)).clamp(0, 1)
            d = torch.minimum(d, ((x - x0 - t * ex) ** 2 + (y - y0 - t * ey) ** 2).sqrt())
            cross = (y0 > y) != (y1 > y)
            sign = torch.where(cross & (x < (x1 - x0) * (y - y0) / (y1 - y0 + 1e-9) + x0), -sign, sign)
        return d * sign
    m.part("Body", "Main", lambda p: smax(inside(p) - 0.010, p[:, 2].abs() - 0.054, 0.010) * 0.9, lambda c: k.w.iron(c, AMBERED * 1.1, 0 * c.edge), 200, lambda p: 0.006 * step(-0.012, -0.007, inside(p)))
    for x, y, r in ((0.385, 0.735, 0.030), (-0.345, 0.650, 0.034), (0.0, 0.690, 0.036)):
        m.part("Body", "Main", lambda p, x=x, y=y, r=r: cylinder(p, (x, y, 0), (0, 0, 1), r, 0.068, 0.008), lambda c: k.w.iron(c, RUSTY * 1.8, 0 * c.edge), 60)
    k.sheet(at(-0.345, 0.650, 0, rz=7), (0.060, 0.070, 0.062), RUSTY * 1.4, 0.026, tris=70)
    for s in (1, -1):
        k.sheet(along((0.0, 0.680, s * 0.062), (0.190, 0.050, s * 0.115)), (0.030, 0.320, 0.022), AMBERED, 0.010, tris=70)
        k.sheet(along((-0.010, 0.680, s * 0.062), (-0.130, 0.050, s * 0.115)), (0.024, 0.320, 0.020), RUSTY * 1.5, 0.010, tris=60)
        k.sheet(along((0.100, 0.330, s * 0.090), (-0.075, 0.330, s * 0.090), (0, 1, 0)), (0.018, 0.090, 0.016), RUSTY * 1.7, 0.008, tris=36)
    # Connecting rods and the cable
    m.part("Body", "Main", tubes([[(-0.340, 0.630, s * 0.074, 0.013), (-0.255, 0.250, s * 0.074, 0.013)] for s in (1, -1)] + [[(0.436, 0.560, 0, 0.009), (0.418, 0.100, 0, 0.009)], [(0.418, 0.250, 0, 0.022), (0.418, 0.190, 0, 0.022)]]), lambda c: k.w.iron(c, RUSTY * 1.6, 0 * c.edge), 130)
    # Engine house behind, with a fire in it
    k.sheet(at(-0.290, 0.170, 0.0), (0.130, 0.125, 0.150), RUSTY * 1.2, 0.020, tris=90)
    k.sheet(at(-0.290, 0.310, 0.0, rz=6), (0.145, 0.018, 0.170), hexa("7a3d1c"), 0.012, tris=70)
    m.part("Body", "Main", lambda p: cylinder(p, (-0.245, 0.245, 0), (0, 0, 1), 0.100, 0.094, 0.012), lambda c: k.w.iron(c, RUSTY * 1.7, step(0.012, 0.008, (length(c.p[:, :2] - T(-0.245, 0.245)) - 0.070).abs())), 110)
    k.gate(-0.150, 0.300, 0.050, 0.120, 0.044, frame=0.018, tris=100)
    k.sheet(at(-0.240, 0.150, 0.300), (0.090, 0.105, 0.090), hexa("6a4a30"), 0.016, tris=70)
    k.sheet(at(-0.230, 0.268, 0.300, rz=-10), (0.120, 0.014, 0.115), WARRED, 0.010, tris=70, team=True)
    k.sheet(at(-0.250, 0.145, -0.300), (0.110, 0.100, 0.080), hexa("4c5560"), 0.016, tris=70)
    k.sheet(at(-0.245, 0.258, -0.300, rz=-8), (0.130, 0.014, 0.100), WARRED, 0.010, tris=70, team=True)
    m.part("Body", "Main", lambda p: cylinder(p, (-0.375, 0.340, 0.090), (0, 1, 0), 0.030, 0.140, 0.008), lambda c: (k.w.iron(c, RUSTY * 1.5, step(0.45, 0.455, c.p[:, 1])), over(c, step(0.024, 0.020, length(c.p[:, [0, 2]] - T(-0.375, 0.090))) * (c.p[:, 1] > 0.474), hot, EMBER)), 80)
    k.crate(0.050, 0.260, 0.044, 14)
    k.crate(0.010, 0.370, 0.034, -24)
    k.crate(-0.050, -0.280, 0.040, 8)
    k.crate(0.060, -0.360, 0.032, 40)
    k.flag(0.036, 0.445, 0.365, 0.055, 0.200, 0)
    k.logs([[(0.014, 0.03, 0.365, 0.015), (0.014, 0.480, 0.365, 0.011)]], 40)
    k.horns([((-0.400, 0.040, s * 0.410), (-0.425, 0.280, s * 0.430), 0.024) for s in (1, -1)] + [((-0.330, 0.330, -0.130), (-0.360, 0.470, -0.150), 0.022), ((-0.300, 0.330, 0.150), (-0.310, 0.440, 0.170), 0.020), ((0.120, 0.04, -0.430), (0.130, 0.200, -0.448), 0.020)], 34)
    gems(k, 0.320, 0.0, 0.205)


def gems(k, x, z, size, colour=hexa("3f8dff"), count=8):
    """A cluster of lit crystals: six-sided, bright inside, pale along the edges."""
    for i in range(count):
        a = i * 2.4 + 0.4
        tall = size * (1.0 if i == 0 else 0.70 - 0.08 * (i % 4))
        r = tall * 0.21
        off = 0 if i == 0 else size * (0.26 + 0.10 * (i % 3))
        lean = 0 if i == 0 else 20 + 7 * (i % 3)
        gem = at(x + off * cos(a) * 0.8, 0.030, z + off * sin(a), rx=lean * sin(a), rz=-lean * cos(a))

        def facets(q):
            return torch.stack([(q[:, 0] * cos(b) + q[:, 2] * sin(b)) for b in (pi / 6 + pi / 3 * n for n in range(6))], 1)

        def shard(p, gem=gem, tall=tall, r=r):
            q = gem(p)
            side = facets(q).amax(1)
            return torch.stack([side - r, (side + (q[:, 1] - tall) * 0.55) * 0.876, -q[:, 1] - 0.02], 1).amax(1)

        def paint(c, gem=gem, tall=tall):
            q = gem(c.p)
            two = facets(q).topk(2, 1).values
            shine(c, colour)
            c.glow = colour * (0.35 + 0.55 * step(tall, 0, q[:, 1]) + 0.35 * noise(c.p, 22, 2))[:, None]
            c.glow = c.glow * (0.55 + 0.6 * (c.n @ T(0.45, 0.75, 0.5)).clamp(0, 1))[:, None]
            c.glow = c.glow + hexa("cfe4ff") * (step(0.006, 0.001, two[:, 0] - two[:, 1]) * 0.35)[:, None]
        k.m.part("Body", "Main", shard, paint, 60 if i == 0 else 40)


@sculpture
def orc_bloodpit(m):
    """A round spiked hut between two tusks as tall as itself, the clan's banner over its burning door."""
    k = Hold(m, 2.94, 0.4667)
    k.ground(0.045)
    k.palisade((0.335, 0.350), 0.03, 0.330, 26, 0.040, 0.0, (-0.080, 0), tris=560, plates=0.30)
    k.dome((-0.080, 0.300, 0), (0.375, 0.250, 0.390), 12, 0.310, 460, team=lambda n: n % 2 < 0.5)
    k.logs([[(x + 0.012 * cos(a), 0.02, z + 0.012 * sin(a), 0.028), (x, 0.370, z, 0.024)] for i, a, x, z in ring(11, 0.350, 0.365, (-0.080, 0), 0.285, lambda a: abs(a) < 0.5)], 300)
    k.horns([((x * 0.98 - 0.002, 0.350, z * 0.98), (x + 0.050 * cos(a), 0.500, z + 0.050 * sin(a)), 0.026) for i, a, x, z in ring(11, 0.345, 0.360, (-0.080, 0), 0.285, lambda a: abs(a) < 0.7)], 34)
    k.horns([((-0.080 + dx, 0.530, dz), (-0.080 + dx * 1.5, 0.530 + h, dz * 1.5), r) for dx, dz, h, r in ((0, 0, 0.250, 0.040), (0.070, 0.045, 0.150, 0.026), (0.020, -0.085, 0.160, 0.026), (-0.070, 0.050, 0.140, 0.026))], 44)
    # Porch: thick iron arch, posts, fire within
    k.sheet(at(0.235, 0.165, 0), (0.105, 0.125, 0.150), RUSTY, 0.030, (0.05, 0.05), 70)
    for s in (1, -1):
        k.sheet(at(0.262, 0.312, s * 0.095, rx=s * 24), (0.120, 0.018, 0.112), RUSTY * 1.6, 0.012, tris=70)
        k.logs([[(0.352, 0.02, s * 0.172, 0.027), (0.348, 0.300, s * 0.166, 0.023)]], 50)
        k.crate(0.330, s * 0.250, 0.036, s * 12)
        # The tusks
        k.tusk([(0.130, 0.060, s * 0.375, 0.062), (0.165, 0.220, s * 0.398, 0.064), (0.165, 0.420, s * 0.392, 0.050), (0.140, 0.610, s * 0.335, 0.030), (0.110, 0.755, s * 0.235, 0.004)])
    k.gate(0.336, 0, 0.115, 0.190, 0.040, frame=0.026, arch=0.7)
    k.flag(0.385, 0.440, 0, 0.078, 0.245)
    k.logs([[(0.290, 0.350, s * 0.060, 0.012), (0.380, 0.448, s * 0.060, 0.012)] for s in (1, -1)], 40)
    k.awning((-0.120, 0.250, -0.375), (-0.120, 0.180, -0.455), 0.110)
    k.crate(-0.300, 0.390, 0.036, 20)
    k.crate(0.100, -0.425, 0.026, 6)
    k.rail([(0.420, 0.300), (0.430, 0.380), (0.350, 0.430)], 0.130, 80)
    k.rail([(0.420, -0.300), (0.430, -0.380), (0.350, -0.430)], 0.130, 80)


@sculpture
def orc_ravagers_den(m):
    """A rickety tower of logs and scrap with a pair of cannons on top."""
    k = Hold(m, 2.94, 0.4667)
    k.ground(0.045)
    k.palisade((0.340, 0.355), 0.03, 0.255, 26, 0.020, 0.8, (-0.070, 0), tris=440, plates=0.45)
    k.sheet(at(-0.070, 0.262, 0), (0.310, 0.014, 0.325), hexa("5a4632"), 0.012, tris=70)
    k.palisade((0.185, 0.185), 0.240, 0.550, 16, 0.020, 0.8, (-0.040, 0), tris=360, plates=0.50, tall=0.02)
    k.logs([[(-0.040 + sx * 0.205, 0.03, sz * 0.205, 0.026), (-0.040 + sx * 0.180, 0.590, sz * 0.180, 0.022)] for sx in (1, -1) for sz in (1, -1)], 180)
    k.sheet(at(-0.040, 0.575, 0), (0.230, 0.020, 0.230), AMBERED * 0.8, 0.014, tris=80)
    k.rail([(0.170, 0.170)], 0.1, 20)
    # Two cannons on a cradle
    k.sheet(at(-0.090, 0.665, 0), (0.130, 0.070, 0.135), RUSTY * 1.5, 0.026, tris=90)
    k.sheet(at(-0.090, 0.742, 0), (0.105, 0.010, 0.110), WARRED, 0.010, tris=60, team=True)
    for s in (1, -1):
        gun = along((0.400, 0.815, s * 0.068), (-0.120, 0.690, s * 0.068), (0, 1, 0))
        k.w.barrel("Body", gun, -0.260, 0.265, 0.050, rings=(-0.08, 0.06, 0.20), light=EMBER, tris=190, colour=RUSTY * 1.9)
        k.sheet(at(-0.090, 0.665, s * 0.146), (0.090, 0.050, 0.012), WARRED, 0.018, tris=54, team=True)
    # Banner, awnings, and fires within
    k.flag(0.172, 0.560, 0, 0.082, 0.270)
    k.awning((0.080, 0.300, 0.290), (0.360, 0.170, 0.290), 0.145)
    k.awning((-0.080, 0.310, -0.300), (-0.080, 0.180, -0.452), 0.150)
    k.sheet(at(0.265, 0.180, -0.270, rz=-22), (0.095, 0.010, 0.110), HIDE, 0.006, tris=60)
    k.gate(0.272, -0.160, 0.050, 0.130, 0.036, frame=0.016, tris=100)
    k.gate(0.272, 0.130, 0.044, 0.120, 0.036, frame=0.016, tris=100)
    k.crate(0.360, -0.020, 0.044, 10)
    k.crate(0.390, -0.170, 0.036, -16)
    k.crate(0.330, -0.360, 0.044, 24)
    k.crate(0.400, 0.180, 0.030, 5)
    k.crate(-0.360, 0.400, 0.030, 5)
    k.horns([((-0.070 + 0.290 * sx, 0.255, 0.305 * sz), (-0.070 + 0.320 * sx, 0.440, 0.340 * sz), 0.024) for sx in (1, -1) for sz in (1, -1)] + [((-0.240, 0.590, s * 0.200), (-0.270, 0.740, s * 0.220), 0.022) for s in (1, -1)] + [((-0.180, 0.735, 0), (-0.215, 0.880, 0), 0.028), ((0.155, 0.590, 0.205), (0.175, 0.690, 0.225), 0.018), ((0.155, 0.590, -0.205), (0.175, 0.690, -0.225), 0.018)], 36)


@sculpture
def orc_warboss_foundry(m):
    """A shack full of violet flasks, ringed with spikes, a dish on its roof listening to nobody knows what."""
    k = Hold(m, 2.94, 0.4667)
    k.ground(0.045)
    k.palisade((0.300, 0.335), 0.03, 0.290, 24, 0.015, 0.8, (-0.130, 0), tris=420, plates=0.40)
    k.logs([[(0.255, 0.03, z, 0.024), (0.250, 0.330, z, 0.020)] for z in (-0.330, -0.120, 0.120, 0.330)] + [[(0.250, 0.310, -0.350, 0.018), (0.250, 0.310, 0.350, 0.018)]], 180)
    # Cloth roof in two slopes over a ridge
    k.awning((-0.080, 0.470, 0), (0.330, 0.290, 0), 0.370, 0.040, posts=False)
    k.awning((-0.080, 0.470, 0), (-0.450, 0.290, 0), 0.370, 0.040, posts=False)
    k.logs([[(-0.080, 0.470, -0.400, 0.020), (-0.080, 0.480, 0.400, 0.020)]], 60)
    # Flasks in the open front
    violet = hexa("b04aff")
    k.sheet(at(0.255, 0.085, 0.225), (0.085, 0.040, 0.115), hexa("5a4632"), 0.012, tris=54)
    for x, z, r, h in ((0.270, 0.270, 0.040, 0.090), (0.250, 0.180, 0.030, 0.060), (0.310, 0.215, 0.022, 0.045)):
        flask = tubes([[(x, 0.125 + r, z, r), (x, 0.125 + 1.5 * r, z, r * 0.85), (x, 0.125 + r + h, z, r * 0.36)]], 0.006)
        m.part("Body", "Main", flask, lambda c, x=x, z=z, r=r, h=h: (shine(c, violet), setattr(c, "glow", violet * (0.40 + 0.75 * step(0.35, 0.65, noise(c.p, 40, 2)))[:, None]), over(c, step(0.125 + r + h * 0.75, 0.130 + r + h * 0.75, c.p[:, 1]), lambda s: k.w.iron(s, RUSTY * 1.8, 0 * s.edge))), 90)
    m.part("Body", "Main", lambda p: block(p - T(0.175, 0.180, 0.225), (0.010, 0.110, 0.095), 0.006), lambda c: (shine(c, violet * 0.5), setattr(c, "glow", violet * (0.10 + 0.35 * noise(c.p, 18, 3))[:, None])), 30)
    k.gate(0.235, -0.225, 0.070, 0.170, 0.040, frame=0.020, tris=110)
    k.flag(0.345, 0.345, 0, 0.105, 0.285)
    k.logs([[(0.250, 0.320, s * 0.085, 0.012), (0.340, 0.350, s * 0.085, 0.012)] for s in (1, -1)], 40)
    # Dish
    k.logs([[(-0.080, 0.440, 0, 0.028), (-0.080, 0.640, 0, 0.022)]], 40)
    k.sheet(at(-0.080, 0.560, 0), (0.040, 0.030, 0.040), RUSTY * 1.8, 0.010, tris=44)
    dish = lambda p: turned(p, (-0.030, 0.760, 0), rz=-52)
    bowl = lambda q: length(q[:, [0, 2]])
    spokes = lambda q: step(0.007, 0.004, ((torch.atan2(q[:, 2], q[:, 0]) / (2 * pi) * 8) % 1 - 0.5).abs() * bowl(q) * 0.78) + step(0.006, 0.003, (bowl(q) - 0.100).abs()) + step(0.176, 0.180, bowl(q))
    m.part("Body", "Main", lambda p: smax((dish(p)[:, 1] + 0.040 - 1.9 * bowl(dish(p)) ** 2).abs() * 0.8 - 0.008, bowl(dish(p)) - 0.190, 0.004), lambda c: (k.w.iron(c, hexa("a08c70"), 0 * c.edge), over(c, spokes(dish(c.p)).clamp(max=1), lambda s: k.w.iron(s, RUSTY, 0 * s.edge))), 360, lambda p: 0.004 * spokes(dish(p)).clamp(max=1), 140)
    m.part("Body", "Main", lambda p: tubes([[(0, -0.04, 0, 0.012), (0, 0.120, 0, 0.007)], [(0, 0.120, 0, 0.018), (0, 0.140, 0, 0.014)]])(dish(p)), lambda c: (k.w.iron(c, RUSTY * 1.6, 0 * c.edge), over(c, (dish(c.p)[:, 1] > 0.105) * 1.0, shine, hexa("ff6a24"))), 50)
    # Spikes all round
    k.horns([((x, 0.250, z), (x + 0.045 * cos(a), 0.480 + 0.06 * (i % 2), z + 0.045 * sin(a)), 0.030) for i, a, x, z in ring(10, 0.305, 0.345, (-0.130, 0), 0.314, lambda a: abs(a) < 0.9)] + [((0.250, 0.320, s * 0.345), (0.285, 0.520, s * 0.385), 0.030) for s in (1, -1)], 36)
    k.crate(0.385, -0.360, 0.040, 14)
    k.crate(0.370, 0.390, 0.034, -18)
    k.crate(0.410, 0.290, 0.026, 8)
    k.rail([(0.440, -0.130), (0.445, -0.240)], 0.110, 40)


@sculpture
def orc_warcrusher_depot(m):
    """A domed arena of nailed iron, ringed with tall spikes, with a gate like the mouth of a furnace."""
    k = Hold(m, 2.94, 0.4667)
    k.ground(0.045)
    k.palisade((0.375, 0.395), 0.03, 0.370, 32, 0.030, 0.15, (-0.055, 0), tris=640, plates=0.55)
    k.dome((-0.055, 0.350, 0), (0.365, 0.175, 0.385), 14, 0.355, 460, team=lambda n: n % 3 > 0.5)
    k.dome((-0.055, 0.480, 0), (0.130, 0.080, 0.140), 8, 0.480, 130, colour=RUSTY * 1.5)
    skip = lambda a: abs(a) < 0.45
    k.logs([[(x + 0.014 * cos(a), 0.02, z + 0.014 * sin(a), 0.030), (x - 0.015 * cos(a), 0.385, z - 0.015 * sin(a), 0.025)] for i, a, x, z in ring(12, 0.378, 0.398, (-0.055, 0), 0.262, skip)], 330)
    k.horns([((x - 0.014 * cos(a), 0.360, z - 0.014 * sin(a)), (x + 0.018 * cos(a), 0.600 + 0.06 * (i % 2), z + 0.018 * sin(a)), 0.034) for i, a, x, z in ring(12, 0.378, 0.398, (-0.055, 0), 0.262, skip)], 40)
    # The gate
    k.sheet(at(0.290, 0.180, 0), (0.090, 0.140, 0.190), RUSTY, 0.050, (0.05, 0.08), 80)
    k.gate(0.372, 0, 0.130, 0.200, 0.050, frame=0.040, colour=hexa("5c5148"), tris=220, arch=0.75)
    k.sheet(at(0.345, 0.312, 0), (0.090, 0.022, 0.120), hexa("6a5c50"), 0.018, tris=70)
    for s in (1, -1):
        k.sheet(at(0.345, 0.270, s * 0.165, rx=s * 42), (0.090, 0.020, 0.062), hexa("6a5c50"), 0.014, tris=54)
    k.flag(0.335, 0.380, 0.245, 0.060, 0.215, -22, True)
    k.flag(0.335, 0.380, -0.245, 0.060, 0.215, 22, True)
    k.crate(0.350, 0.330, 0.040, -28)
    k.crate(0.290, 0.400, 0.030, 10)
    k.crate(0.375, -0.320, 0.034, 20)
    k.rail([(0.430, 0.235), (0.435, 0.330)], 0.110, 40)


@sculpture
def orc_scrapworks(m):
    """A gantry of rusty yellow iron over a half-built war machine, a forge burning beside it."""
    k = Hold(m, 3.94, 0.475)
    k.ground(0.045)
    for s in (1, -1):
        for x in (0.120, -0.200):
            k.sheet(at(x, 0.340, s * 0.345), (0.042, 0.300, 0.040), AMBERED * 1.05, 0.012, tris=70)
            k.sheet(at(x, 0.085, s * 0.345), (0.065, 0.045, 0.062), RUSTY * 1.5, 0.016, tris=50)
            k.sheet(at(x, 0.660, s * 0.345), (0.062, 0.050, 0.060), RUSTY * 1.8, 0.016, tris=60)
        k.sheet(at(-0.040, 0.655, s * 0.345), (0.110, 0.030, 0.030), AMBERED * 0.9, 0.010, tris=50)
        k.sheet(along((0.110, 0.600, s * 0.345), (-0.190, 0.330, s * 0.345)), (0.016, 0.190, 0.014), RUSTY * 1.6, 0.006, tris=40)
        k.sheet(at(0.120, 0.690, s * 0.215), (0.060, 0.062, 0.050), AMBERED * 1.1, 0.018, tris=70)
        k.sheet(at(0.120, 0.756, s * 0.215), (0.050, 0.008, 0.042), WARRED, 0.006, tris=44, team=True)
        # Chains with hooks
        m.part("Body", "Main", tubes([[(0.050, 0.660, s * 0.110, 0.009), (0.040, 0.520, s * 0.115, 0.009)], spline([(0.040, 0.520, s * 0.115, 0.012), (0.060, 0.490, s * 0.115, 0.012), (0.040, 0.465, s * 0.115, 0.010), (0.015, 0.480, s * 0.115, 0.004)])]), lambda c: k.w.iron(c, RUSTY * 1.7, 0 * c.edge), 70, lambda p: 0.004 * torch.sin(p[:, 1] * 260))
    k.sheet(at(0.120, 0.690, 0), (0.034, 0.034, 0.300), AMBERED * 1.05, 0.010, tris=90)
    k.sheet(at(-0.200, 0.690, 0), (0.030, 0.030, 0.300), RUSTY * 1.6, 0.010, tris=70)
    k.sheet(at(0.120, 0.730, 0), (0.028, 0.008, 0.130), WARRED, 0.005, tris=50, team=True)
    # The machine, and what it stands on
    k.sheet(at(0.010, 0.052, 0), (0.200, 0.012, 0.230), hexa("5a5048"), 0.010, tris=60)
    orc_dreadmaw(Placed(m, lambda p: (p - T(0.030, 0.062, 0)) / 0.385, 0.385, "Body", 0.42, 1.2))
    # Workshops at both sides: one with a forge in it
    k.palisade((0.110, 0.085), 0.03, 0.300, 12, 0.008, 0.8, (-0.330, 0.340), tris=200, plates=0.6)
    k.palisade((0.110, 0.085), 0.03, 0.300, 12, 0.008, 0.8, (-0.330, -0.340), tris=200, plates=0.6)
    k.sheet(at(-0.320, 0.315, 0.340, rz=-8), (0.130, 0.014, 0.108), WARRED, 0.010, tris=60, team=True)
    k.sheet(at(-0.320, 0.315, -0.340, rz=-8), (0.130, 0.014, 0.108), WARRED, 0.010, tris=60, team=True)
    k.sheet(at(0.310, 0.130, -0.375), (0.085, 0.090, 0.078), hexa("6a4a30"), 0.014, tris=60)
    k.sheet(at(0.310, 0.232, -0.375, rz=-10), (0.110, 0.014, 0.090), WARRED, 0.010, tris=60, team=True)
    k.gate(0.385, -0.375, 0.046, 0.115, 0.032, frame=0.018, tris=100)
    k.sheet(at(-0.365, 0.180, 0), (0.030, 0.140, 0.240), RUSTY * 1.2, 0.012, tris=70)
    k.awning((-0.080, 0.330, 0.385), (0.080, 0.230, 0.385), 0.070, posts=False, team=False)
    k.flag(0.180, 0.560, 0.345, 0.052, 0.210)
    k.crate(0.330, 0.370, 0.040, 16)
    k.crate(0.400, 0.300, 0.028, -10)
    k.crate(0.270, 0.420, 0.026, 30)
    k.sheet(at(0.385, 0.115, 0.415, rz=14), (0.008, 0.070, 0.045), RUSTY * 2, 0.012, tris=36)
    k.horns([((x, 0.700, s * 0.350), (x * 1.15, 0.830, s * 0.385), 0.022) for x in (0.120, -0.200) for s in (1, -1)] + [((-0.420, 0.270, s * 0.410), (-0.445, 0.420, s * 0.440), 0.024) for s in (1, -1)] + [((0.440, 0.040, s * 0.440), (0.455, 0.170, s * 0.455), 0.018) for s in (1, -1)], 34)


def bunker(k, half=0.300, high=0.235):
    """The square foot of the towers: logs and iron, a banner in front, a fire inside."""
    k.ground(0.045)
    k.palisade((half, half), 0.03, high, 24, 0.035, 0.85, tris=440, plates=0.42, tall=0.03)
    k.sheet(at(0, high + 0.004, 0), (half * 0.86, 0.016, half * 0.86), hexa("5a4632"), 0.020, tris=70)
    k.logs([[(sx * half, 0.02, sz * half, 0.030), (sx * (half - 0.035), high + 0.040, sz * (half - 0.035), 0.024)] for sx in (1, -1) for sz in (1, -1)], 160)


@sculpture
def orc_skullbreaker_turret(m):
    """A spiked bunker with one enormous gun."""
    k = Hold(m, 2.2, 0.409)
    bunker(k)
    k.flag(0.322, 0.300, 0.080, 0.082, 0.235)
    k.gate(0.300, -0.140, 0.046, 0.135, 0.040, frame=0.018, tris=110)
    skip = lambda a: abs(a) < 0.6
    k.horns([((x * 0.98, 0.190, z * 0.98), (x * 1.16, 0.345 + 0.04 * (i % 2), z * 1.16), 0.026) for i, a, x, z in ring(12, 0.310, 0.310, start=0.26, skip=skip)], 36)
    k.horns([((x, 0.035, z), (x * 1.10, 0.130, z * 1.10), 0.020) for i, a, x, z in ring(8, 0.352, 0.352, start=pi / 8)], 30)
    for s in (1, -1):
        k.sheet(at(-0.02, 0.268, s * 0.205, rx=s * 14), (0.180, 0.012, 0.052), WARRED, 0.010, tris=54, team=True)
        k.crate(0.330, s * 0.290, 0.030, s * 14)
    m.part("Body", "Main", lambda p: cylinder(p, (0, 0.288, 0), (0, 1, 0), 0.165, 0.034, 0.010), lambda c: k.w.iron(c, RUSTY * 1.5, step(0.4, 0.8, torch.sin(torch.atan2(c.p[:, 2], c.p[:, 0]) * 18))), 100)
    # Riveted gun house on a turntable
    m.node("Turret", (0, 0.325, 0))
    tilt = lambda p: turned(p, (-0.020, 0.455, 0), rz=10)
    k.sheet(at(0, 0.355, 0), (0.150, 0.035, 0.145), RUSTY * 1.3, 0.030, tris=70, node="Turret")
    k.sheet(lambda p: tilt(p) - T(-0.060, 0, 0), (0.165, 0.105, 0.150), RUSTY * 1.35, 0.060, (0.08, 0.10), 130, "Turret")
    k.sheet(lambda p: tilt(p) - T(0.110, 0, 0), (0.050, 0.095, 0.105), hexa("7a4420"), 0.036, tris=80, node="Turret")
    k.sheet(lambda p: tilt(p) - T(-0.060, 0.106, 0), (0.110, 0.012, 0.095), WARRED, 0.018, tris=60, node="Turret", team=True)
    for s in (1, -1):
        k.sheet(lambda p, s=s: tilt(p) - T(-0.060, 0, s * 0.150), (0.110, 0.066, 0.012), WARRED, 0.026, tris=60, node="Turret", team=True)
    gun = lambda p: turned(tilt(p), (0, 0, 0), rz=-90)
    k.w.barrel("Turret", gun, 0.080, 0.560, 0.070, rings=(0.17, 0.30, 0.43), light=EMBER, tris=380, colour=RUSTY * 1.9)
    k.w.barrel("Turret", gun, 0.470, 0.590, 0.092, bore=0.62, rings=(0.490,), light=EMBER, tris=190, colour=RUSTY * 1.7)
    k.horns([((-0.080 + dx, 0.540, dz), (-0.110 + dx * 1.4, 0.690, dz * 1.35), 0.026) for dx, dz in ((0.06, 0.085), (0.06, -0.085), (-0.05, 0.085), (-0.05, -0.085))] + [((-0.215, 0.450, s * 0.080), (-0.330, 0.530, s * 0.110), 0.026) for s in (1, -1)], 40, node="Turret")


@sculpture
def orc_skymauler_flak_tower(m):
    """Four fat red-nosed rockets on a scrap cradle, aimed at the sky from between tusks."""
    k = Hold(m, 2.3, 0.387)
    bunker(k, 0.275, 0.225)
    for sx, sz in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        k.tusk([(sx * 0.250, 0.040, sz * 0.300, 0.040), (sx * 0.270, 0.170, sz * 0.330, 0.038), (sx * 0.255, 0.300, sz * 0.325, 0.026), (sx * 0.215, 0.420 + 0.05 * (sx < 0), sz * 0.285, 0.003)], 110)
    k.gate(0.275, 0, 0.060, 0.130, 0.040, frame=0.020, tris=110)
    k.horns([((x * 0.98, 0.185, z * 0.98), (x * 1.16, 0.300, z * 1.16), 0.022) for i, a, x, z in ring(12, 0.285, 0.285, start=0.26, skip=lambda a: abs(a) < 0.3)], 34)
    for s in (1, -1):
        k.sheet(at(0.0, 0.252, s * 0.180, rx=s * 14), (0.170, 0.012, 0.058), WARRED, 0.010, tris=54, team=True)
        k.crate(0.335, s * 0.180, 0.028, s * 14)
    m.part("Body", "Main", lambda p: cylinder(p, (0, 0.285, 0), (0, 1, 0), 0.130, 0.036, 0.010), lambda c: k.w.iron(c, RUSTY * 1.5, step(0.4, 0.8, torch.sin(torch.atan2(c.p[:, 2], c.p[:, 0]) * 16))), 90)
    m.node("Turret", (0, 0.325, 0))
    k.sheet(at(0, 0.350, 0), (0.115, 0.032, 0.150), RUSTY * 1.3, 0.024, tris=70, node="Turret")
    for s in (1, -1):
        k.sheet(at(-0.010, 0.440, s * 0.140, rz=8), (0.055, 0.090, 0.016), AMBERED, 0.020, (0.3, 0), 60, "Turret")
    tilt = lambda p: turned(p, (0.0, 0.500, 0), rz=44)
    k.sheet(lambda p: tilt(p) - T(-0.050, -0.020, 0), (0.150, 0.024, 0.165), RUSTY * 1.5, 0.014, tris=90, node="Turret")
    for x in (-0.150, 0.050):
        k.sheet(lambda p, x=x: tilt(p) - T(x, 0.050, 0), (0.018, 0.095, 0.178), AMBERED * 1.05, 0.024, tris=80, node="Turret")
    k.sheet(lambda p: tilt(p) - T(-0.050, 0.148, 0), (0.085, 0.010, 0.130), WARRED, 0.010, tris=60, node="Turret", team=True)
    for y, z in ((0.010, 0.085), (0.010, -0.085), (0.095, 0.085), (0.095, -0.085)):
        rocket = lambda p, y=y, z=z: tilt(p) - T(0.030, y, z)
        far = lambda q: length(q[:, 1:])
        nose = lambda q: 0.046 * (1 - ((q[:, 0] - 0.150) / 0.130).clamp(0, 1) ** 1.5) + 0.002

        def paint(c, rocket=rocket):
            q = rocket(c.p)
            k.w.iron(c, hexa("8a7a68"), torch.maximum(step(0.008, 0.005, (q[:, 0] - 0.080).abs()), step(0.008, 0.005, (q[:, 0] + 0.060).abs())))
            over(c, step(0.138, 0.142, q[:, 0]), lambda s: k.w.iron(s, hexa("c4231a"), 0 * s.edge))
            over(c, step(0.036, 0.032, far(q)) * (q[:, 0] < -0.170), hot, EMBER)
        m.part("Turret", "Main", lambda p, r=rocket: smax(far(r(p)) - nose(r(p)), torch.maximum(r(p)[:, 0] - 0.282, -0.185 - r(p)[:, 0]), 0.004) * 0.85, paint, 200, lambda p, r=rocket: 0.004 * step(0.008, 0.005, (r(p)[:, 0] - 0.080).abs()), 120)
        for a in (45, 135, 225, 315):
            k.sheet(lambda p, r=rocket, a=a: turned(r(p), (0, 0, 0), rx=a) - T(-0.150, 0.058, 0), (0.034, 0.022, 0.004), WARRED, 0.010, (0.5, 0), 24, "Turret", y < 0.05)


@sculpture
def orc_drop_pod(m):
    """An iron tooth full of orcs, thrown at the ground: riveted plates, clawed fins and fire behind the hatches."""
    k = Hold(m, 2.05, 0.42)
    m.reach = 1.4
    turn = lambda p: torch.atan2(p[:, 2], p[:, 0])
    far = lambda p: length(p[:, [0, 2]])
    wide = lambda y: 0.225 + 0.050 * torch.sin((y - 0.16).clamp(0, 0.72) * pi / 0.72) - 0.55 * (y - 0.80).clamp(min=0) - 0.40 * (0.18 - y).clamp(min=0)
    six = lambda p: far(p) * torch.cos((turn(p) + pi / 8) % (pi / 4) - pi / 8)
    bands = lambda p: torch.stack([step(0.024, 0.019, (p[:, 1] - y).abs()) for y in (0.225, 0.500, 0.775)], 1).amax(1)
    hull = lambda p: smax(six(p) - wide(p[:, 1]), (p[:, 1] - 0.500).abs() - 0.430, 0.020) * 0.9
    seams = lambda p: step(0.010, 0.006, ((turn(p) / (pi / 4) + 0.0) % 1 - 0.5).abs() * 0.18)

    def paint(c):
        k.w.iron(c, hexa("5a4a40"), 0 * c.edge)
        c.albedo = c.albedo * (1 - 0.6 * seams(c.p))[:, None]
        over(c, bands(c.p), lambda s: k.w.iron(s, RUSTY * 1.8, step(0.5, 0.8, torch.sin(turn(s.p) * 24))))
        c.albedo = mix(c.albedo, hexa("17100d").expand(len(c.p), 3), step(0.42, 0.08, c.p[:, 1] + 0.25 * noise(c.p, 9, 3)) * 0.85)
    m.part("Body", "Main", hull, paint, 480, lambda p: 0.012 * bands(p) + 0.006 * noise(p, 18, 3) - 0.004 * seams(p), 150)
    m.part("Body", "Team", lambda p: smax(hull(p) - 0.012, torch.minimum((p[:, 1] - 0.640).abs() - 0.108, (p[:, 1] - 0.875).abs() - 0.045), 0.004), lambda c: (k.w.iron(c, TEAM, 0 * c.edge), setattr(c, "albedo", c.albedo * (1 - 0.6 * seams(c.p))[:, None])), 420, lambda p: 0.005 * noise(p, 18, 3), 150)
    for i in range(4):
        spin = lambda p, i=i: turned(p, (0, 0, 0), ry=90 * i)
        lamp = lambda q: step(0.020, 0.016, (q[:, 1] - 0.060).abs()) * step(0.052, 0.048, q[:, 2].abs()) * (q[:, 0] > 0)
        k.sheet(lambda p, f=spin: f(p) - T(0.262, 0.375, 0), (0.026, 0.150, 0.085), RUSTY * 1.6, 0.024, tris=80, lamp=lamp)
        fin = lambda p, i=i: turned(p, (0, 0, 0), ry=90 * i + 45)
        k.sheet(lambda p, f=fin: f(p) - T(0.290, 0.790, 0), (0.085, 0.120, 0.014), WARRED, 0.030, (0.3, 0), 60, team=True)
        claw = tubes([spline([(0.205, 0.38, 0, 0.042), (0.310, 0.32, 0, 0.038), (0.360, 0.16, 0, 0.028), (0.340, 0.004, 0, 0.004)])])
        m.part("Body", "Main", lambda p, f=fin, g=claw: g(f(p)), ivory, 110, lambda p: 0.005 * noise(p, 30, 3))
    k.horns([((0.17 * cos(a), 0.900, 0.17 * sin(a)), (0.22 * cos(a), 1.030, 0.22 * sin(a)), 0.024) for a in (pi / 4 + i * pi / 2 for i in range(4))], 36)
    for x, z, r, h in ((0, 0, 0.080, 1.00), (0.085, 0.060, 0.034, 0.97), (-0.085, 0.060, 0.034, 0.98), (0.0, -0.105, 0.034, 0.97)):
        m.part("Body", "Main", lambda p, x=x, z=z, r=r, h=h: smax(cylinder(p, (x, h - 0.080, z), (0, 1, 0), r, 0.080, 0.006), -smax(length(p[:, [0, 2]] - T(x, z)) - r * 0.72, h - 0.050 - p[:, 1], 0.003), 0.003), lambda c, x=x, z=z, r=r, h=h: (k.w.iron(c, RUSTY * 1.5, 0 * c.edge), over(c, step(r * 0.76, r * 0.70, length(c.p[:, [0, 2]] - T(x, z))) * (c.p[:, 1] > h - 0.06), hot, EMBER)), 90)
    m.part("Body", "Main", tubes([[(0.17 * cos(b), 0.12, 0.17 * sin(b), 0.045), (0.21 * cos(b), 0.0, 0.21 * sin(b), 0.004)] for b in (i * pi / 3 for i in range(6))]), lambda c: k.w.iron(c, RUSTY, 0 * c.edge), 140)
