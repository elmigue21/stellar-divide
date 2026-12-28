"""The other elves, and the beasts and trees that fight beside them.

Elves are built from the Thornling's parts. Plants and trees are twined roots and bark with the same
gilded leaves, moss and green light. All are laid out at an elf's size; m.scale makes the bigger ones."""
from math import cos, pi, sin

import numpy as np
import torch

from .elf_elderheart import BARK, MOSS, STONE, card, leaf_sheet, on_crown
from .elf_thornling import CLOTH, GLOW, GOLD, HAIR, IVY, LEATHER, SILVER, SKIN, WOOD, Elf, big, filigree, gilded, near, painted, tresses
from .sculpt import T, along, bump, cells, cylinder, ellipsoid, hanging, hexa, leaf, length, mix, noise, over, sculpture, shine, smax, smin, spline, step, tubes, turned, veins

ROSE, VIOLET, CREAM, POISON = hexa("e85a9a"), hexa("9a6be0"), hexa("fff0cf"), hexa("c8ff4a")


def at(x, y, z, rx=0, ry=0, rz=0):
    return lambda p: turned(p, (x, y, z), rx, ry, rz)


def ring(count, start=0.0, sweep=360.0):
    return [start + sweep * k / count for k in range(count)]


class Grove(Elf):
    """Adds hoods, bark, mushrooms and flowers to the elves' parts."""

    def hood(self):
        """A leaf-shaped cowl whose tip trails behind."""
        tail = tubes([spline([(-0.03, 1.555, 0, 0.050), (-0.12, 1.555, 0, 0.040), (-0.21, 1.50, 0, 0.022), (-0.27, 1.42, 0, 0.004)])])

        def shape(p):
            shell = smin(ellipsoid(p, (-0.010, 1.475, 0), (0.112, 0.122, 0.092)), smin(tail(p), ellipsoid(p, (-0.02, 1.365, 0), (0.090, 0.070, 0.105)), 0.05), 0.04)
            face = ellipsoid(p, (0.105, 1.455, 0), (0.115, 0.090, 0.066))
            return smax(shell, -face, 0.012)

        def paint(c):
            q = near(c.p)
            painted(c, CLOTH, CLOTH * 0.62, CLOTH)
            rim = step(0.030, 0.026, ellipsoid(q, (0.105, 1.455, 0), (0.115, 0.090, 0.066)))
            seam = bump(q[:, 2], 0.004) * (q[:, 0] < 0.05)
            c.albedo = c.albedo * (1 - 0.45 * torch.maximum(rim, seam) - 0.25 * veins(torch.stack([q[:, 2], 1.6 - q[:, 1], q[:, 0]], 1), 0.3) * (1 - rim))[:, None]
        self.m.part("Body", "Team", big(shape), paint, 340, lambda p: 0.004 * noise(p, 26, 2), 120)

    def woody(self, node, paths, tris, k=0.05, colour=BARK, sap=0.0, fine=1.0, grid=130, moss=0.8, cut=None, deep=1.0, sway=None):
        """Twined roots and limbs with ridged bark, moss on top and sap glowing in the cracks."""
        f = tubes(paths, k)
        ridges = lambda g: 1 - (noise(g, 40 * fine, 2) - 0.5).abs() * 2

        def grain(p):
            """Along the limb, but wandering as real bark does."""
            return f(p, True)[1] + 0.06 / fine * torch.stack([noise(p, 9 * fine, 2) - 0.5, 0 * p[:, 0], noise(p + 5, 9 * fine, 2) - 0.5], 1)

        def paint(c):
            g = grain(c.p)
            ridge = ridges(g)
            painted(c, colour, colour * T(0.45, 0.42, 0.52), colour * 0.55 + hexa("ffe3a8") * 0.45, 0.85)
            c.albedo = c.albedo * (0.40 + 0.75 * step(0.35, 0.95, ridge) + 0.12 * noise(g, 130 * fine))[:, None]
            grow = (step(0.55, 0.75, c.n[:, 1] + 0.9 * (noise(c.p, 11, 3) - 0.5)) * moss).clamp(0, 1)
            c.albedo = mix(c.albedo, mix(MOSS * 0.62, hexa("c9de62"), noise(c.p, 60, 2)), grow)
            if sap:
                over(c, step(0.50, 0.25, ridge) * step(1 - sap, 1.12 - sap, noise(c.p, 6, 2)), shine, GLOW)
        self.m.part(node, "Main", (lambda p: smax(f(p), cut(p), 0.02)) if cut else f, paint, tris, lambda p: 0.013 * deep * ridges(grain(p)) + 0.003 * noise(p, 90, 2), grid, sway=sway)
        return f

    def gem(self, node, centre, radii, colour=GLOW, tris=60, sway=None):
        def paint(c):
            shine(c, colour)
            c.glow = mix((colour * 0.8).expand(len(c.p), 3), hexa("fffbd8").expand(len(c.p), 3), step(0.4, 0.75, noise(c.p, 45, 2)) * 0.8)
        self.m.part(node, "Main", lambda p: ellipsoid(p, centre, radii), paint, tris, sway=sway)

    def eyes(self, node, centre, apart, radii, colour=GLOW):
        x, y, z = centre
        for s in (1, -1):
            self.gem(node, (x, y, z + s * apart), radii, colour, 30)

    def mantle(self, node, centre, count, long, wide, lean, start=0.0, sweep=360.0, out=0.0, colour=CLOTH, tris=70, curl=1.2, cup=2.4, thick=0.010):
        """Leaves spreading from a point; lean 0 stands them up, 90 lays them flat."""
        if node.startswith("Loose") and node not in self.m.nodes:
            self.m.hang(node, centre)
        for a in ring(count, start, sweep):
            self.petal(node, "Team" if colour is CLOTH else "Main", colour, lambda p, a=a: turned(turned(turned(p, centre, ry=a), (out, 0, 0), rz=-lean), (0, 0, 0), ry=180), long, wide, tris, curl, cup, thick)

    def cap(self, node, centre, wide, high, tilt=0, tris=420, team=True, spots=1.0, lit=GLOW):
        """A mushroom's cap: spots above, lit gills below."""
        place = at(*centre, rz=tilt)

        def dome(p):
            q = place(p)
            r = length(q[:, [0, 2]])
            edge = 0.05 * high * torch.sin(torch.atan2(q[:, 2], q[:, 0]) * 7)
            upper = ellipsoid(q, (0, 0, 0), (wide, high, wide))
            under = -(q[:, 1] + 0.22 * high * (r / wide) ** 2 + edge) - 0.20 * high
            return smax(upper, under, 0.02 * wide / 0.3)

        def skin(p):
            """Warts of two sizes and torn fibres, laid out on the round of the cap so they never stretch."""
            q = place(p)
            u = q / T(wide, high, wide)
            warped = u + 0.10 * torch.stack([noise(u + o, 4, 2) for o in (0, 9, 18)], 1)
            big, _, tone = cells(warped, 3.0)
            small, _, _ = cells(warped + 5, 7.0)
            warts = torch.maximum(step(0.36, 0.27, big + 0.05 * noise(u, 14, 2)) * (tone > 0.25), step(0.24, 0.17, small)) * spots * (u[:, 1] > 0.05)
            a = torch.atan2(q[:, 2], q[:, 0])
            fibre = noise(torch.stack([torch.cos(a) * 9, torch.sin(a) * 9, u[:, 1] * 1.6], 1), 3, 3)
            return u, warts, fibre

        def above(c):
            u, warts, fibre = skin(c.p)
            r = length(u[:, [0, 2]])
            base = CLOTH if team else ROSE
            painted(c, base, None if not team else base * 0.55, None if not team else base)
            c.albedo = c.albedo * (0.74 + 0.42 * step(-0.45, 0.45, fibre))[:, None]
            c.albedo = c.albedo * (0.90 + 0.22 * noise(u, 22, 2))[:, None]
            # The rim is darker and torn into the fibres
            c.albedo = c.albedo * (1 - 0.42 * step(0.80, 1.0, r + 0.13 * fibre))[:, None]
            c.albedo = mix(c.albedo, (base * 0.44 if team else hexa("fffbe8")) * (0.86 + 0.25 * noise(u, 30, 2))[:, None], warts)
            c.rough = c.rough + (0.92 - c.rough) * warts * 0.8

        def relief(p):
            _, warts, fibre = skin(p)
            return wide / 0.3 * (0.013 * warts + 0.004 * fibre)

        def gills(c):
            q = place(c.p)
            a = torch.atan2(q[:, 2], q[:, 0])
            fold = 0.5 + 0.5 * torch.sin(a * 46)
            painted(c, CREAM, hexa("a98a6a"))
            c.albedo = c.albedo * (0.45 + 0.6 * fold)[:, None]
            c.glow = lit * (0.55 * (1 - fold) * step(1.0, 0.35, length(q[:, [0, 2]]) / wide))[:, None]
        self.m.part(node, "Team" if team else "Main", lambda p: smax(dome(p), -(place(p)[:, 1] + 0.13 * high + 0.20 * high * (length(place(p)[:, [0, 2]]) / wide) ** 2), 0.004), above, tris, relief, 130)
        self.m.part(node, "Main", lambda p: smax(dome(p), place(p)[:, 1] + 0.10 * high + 0.20 * high * (length(place(p)[:, [0, 2]]) / wide) ** 2, 0.004), gills, tris // 2, lambda p: 0.010 * wide / 0.3 * torch.sin(torch.atan2(place(p)[:, 2], place(p)[:, 0]) * 46))

    def foliage(self, node, lumps, count, size, seed=0, blossoms=0, inside=0.86):
        """Painted leaf cards over a dark thicket. The Team texture is then all leaves."""
        if "Team" not in self.m.painted:
            leaf_sheet(self.m)
        lumps = [(np.array(c, float), np.array(r, float)) for c, r in lumps]

        def thicket(c):
            first, second, tone = cells(c.p * T(1, 1.4, 1), 4.5 / size)
            c.albedo = hexa("2f5a3a") * (0.35 + 0.9 * tone + 0.5 * step(0.05, 0.4, second - first))[:, None]
            c.rough = torch.full((len(c.p),), 0.95)
        self.m.part(node, "Main", lambda p: torch.stack([ellipsoid(p, tuple(c), tuple(r * inside)) for c, r in lumps], 1).amin(1), thicket, 220, lambda p: 0.1 * size * cells(p * T(1, 1.4, 1), 4.5 / size)[0], 80, density=0.5)
        rng = np.random.default_rng(seed + 3)
        low, high = min(c[1] - r[1] for c, r in lumps), max(c[1] + r[1] for c, r in lumps)
        for where, out in on_crown(count, seed, lumps):
            bright = out[1] + 0.8 * ((where[1] - low) / (high - low) - 0.5) + rng.uniform(-0.3, 0.3)
            pick = 0 if bright > 0.7 else 1 if bright > 0.25 else 2 if bright > -0.35 else 3
            box = (pick % 2 / 2, pick // 2 / 2, pick % 2 / 2 + 0.5, pick // 2 / 2 + 0.5)
            self.m.cards.append((node, "Team", *card(where, out, size * rng.uniform(0.85, 1.2), rng.uniform(0, 2 * pi), box, rng.normal(0, 0.27, 3))))
        for where, out in on_crown(blossoms, seed + 1.0, lumps) if blossoms else ():
            if out[1] > -0.3:
                self.m.cards.append((node, "Blossom", *card(where + out * size * 0.2, out, size * rng.uniform(0.38, 0.55), rng.uniform(0, 6), (0, 0, 1, 1), rng.normal(0, 0.2, 3))))

    def root_legs(self, spread, thick, high, tris=420, toes=4, bend=0.05, sap=0.0):
        """Two legs of twined roots that splay into toes."""
        for name, s in (("LegL", -1), ("LegR", 1)):
            self.m.node(name, (0, high, s * spread * 0.8))
            x, z = 0.04 * s, s * spread
            paths = [spline([(0.0 + 0.4 * thick * cos(o), high, z * 0.8 + 0.4 * thick * sin(o), thick * 0.75), (bend + x + 0.4 * thick * cos(o + 1.6), high * 0.55, z + 0.4 * thick * sin(o + 1.6), thick * 0.62),
                             (x + 0.35 * thick * cos(o + 3), high * 0.16, z + 0.35 * thick * sin(o + 3), thick * 0.60)]) for o in (0, 2.1, 4.2)]
            for a in ring(toes, 25, 360):
                a = a * pi / 180
                paths.append(spline([(x, high * 0.20, z, thick * 0.55), (x + thick * 1.25 * cos(a), high * 0.10, z + thick * 1.15 * sin(a), thick * 0.36), (x + thick * 2.1 * cos(a), 0.012, z + thick * 1.8 * sin(a), thick * 0.12)]))
            self.woody(name, paths, tris, thick * 0.4, sap=sap, cut=lambda p: -p[:, 1])


@sculpture
def elf_worker(m):
    """A small gatherer in a leaf hood with a sickle and a basket of glowing nectar."""
    m.scale = 0.74, 0.71, 0.74
    e = Grove(m)
    e.body(armour=hexa("c9a46a"))
    e.leaves(IVY, ((112, 0.21, 1.20), (72, 0.22, 1.23)))
    e.belt(((60, 0.30), (120, 0.30)), (IVY, IVY))
    e.head()
    e.hood()
    basket = at(-0.215, 1.08, 0, rz=-6)

    def weave(p):
        q = basket(p)
        a = torch.atan2(q[:, 2], q[:, 0]) * 14
        return torch.sin(q[:, 1] * 150 + pi * (torch.floor(a / pi) % 2)) * (torch.sin(a).abs() ** 0.4)

    def wicker(c):
        painted(c, WOOD, hexa("7a4a2a"))
        c.albedo = c.albedo * (0.62 + 0.40 * step(-0.6, 0.6, weave(c.p)))[:, None]
    round_ = lambda p: length(basket(p)[:, [0, 2]] * T(1.15, 1.0)) - 0.135 - 0.18 * basket(p)[:, 1]
    m.part("Body", "Main", lambda p: smax(round_(p), basket(p)[:, 1].abs() - 0.17, 0.012), wicker, 260, lambda p: 0.009 * weave(p), 130)
    m.part("Body", "Team", lambda p: smax((round_(p) - 0.010).abs() - 0.010, (basket(p)[:, 1] - 0.155).abs() - 0.026, 0.004), lambda c: painted(c, CLOTH, CLOTH * 0.6, CLOTH), 150)
    for x, z, r in ((-0.20, 0.055, 0.062), (-0.27, -0.03, 0.066), (-0.17, -0.055, 0.056)):
        e.gem("Body", (x, 1.265, z), (r, r * 1.25, r), hexa("ffcf4a"), 60)
    e.mantle("Body", (-0.225, 1.24, 0), 5, 0.20, 0.070, 62, 20, out=0.10, tris=50)
    e.arm("Body", -1, (-0.035, 1.00, -0.235), (0.150, 0.98, -0.18), "f1dfae")
    e.arm("ArmR", 1, (-0.045, 0.985, 0.245), (0.165, 0.955, 0.235), "f1dfae")
    crown = e.staff("ArmR", (0.265, 1.10, 0.260), (0.09, 0.82, 0.225))
    e.blade("ArmR", crown, 0.33, 0.050, 2.6)
    e.legs("8a7a4a", IVY)


@sculpture
def elf_sylvan_stalker(m):
    """Hooded, crouched, with a crescent blade in each hand."""
    m.thrift = 0.95
    m.scale = 1.0, 0.94, 1.0
    e = Grove(m)
    e.body(armour=hexa("5f9a86"))
    e.leaves(SILVER, ((118, 0.20, 1.20), (80, 0.25, 1.23)))
    e.belt(((60, 0.26), (120, 0.30)))
    e.cloth(True, (0.22, 0.330, -0.42))
    e.head(eyes=POISON, war_paint="1f5a4a")
    e.hood()
    e.arm("ArmL", -1, (-0.075, 1.01, -0.250), (0.125, 0.90, -0.285), "4f7a5c")
    e.arm("ArmR", 1, (-0.075, 1.01, 0.250), (0.125, 0.90, 0.285), "4f7a5c")
    for node, s in (("ArmL", -1), ("ArmR", 1)):
        grip = along((0.170, 0.93, s * 0.300), (0.090, 0.88, s * 0.272), (0, 1, 0))
        m.part(node, "Main", lambda p, g=grip: cylinder(g(p), (0, 0, 0), (0, 1, 0), 0.016, 0.065, 0.006), gilded, 50)
        for sign in (1, -1):
            e.blade(node, lambda p, g=grip, k=sign: turned(g(p) * T(1, k, 1) - T(0, 0.05, 0), (0, 0, 0), rz=0) @ T([0, 0, 1], [0, 1, 0], [1, 0, 0]), 0.40 if sign > 0 else 0.26, 0.046, 1.5, 0.010, 100)
    e.legs("4a6a50", IVY)


@sculpture
def elf_briar_guardian(m):
    """The front line: an antlered helm, layered leaf plate and a shield grown from one great leaf."""
    m.thrift = 0.82
    m.scale = 1.12, 0.89, 1.12
    e = Grove(m)
    e.body()
    e.leaves(GOLD, ((128, 0.27, 1.17), (100, 0.31, 1.21), (66, 0.29, 1.245)))
    e.belt(((40, 0.36), (92, 0.38), (140, 0.36)), (SILVER, IVY))
    e.cloth(False, (0.30, 0.250, -0.28))
    e.head()

    def helm(p):
        shell = ellipsoid(p, (0.000, 1.478, 0), (0.098, 0.108, 0.082))
        face = smax(p[:, 1] - 1.488, -(p[:, 0] - 0.035), 0.01)
        slot = smax(p[:, 2].abs() - 0.052 - 0.4 * (1.45 - p[:, 1]).clamp(min=0) * 0, face, 0.01)
        return smax(shell, -slot, 0.008)
    m.part("Body", "Main", big(helm), gilded, 260, lambda p: 0.004 * filigree(p, 30), density=1.2)
    antlers = []
    for s in (1, -1):
        antlers += [spline([(0.01, 1.545, s * 0.060, 0.016), (-0.02, 1.62, s * 0.130, 0.014), (0.01, 1.70, s * 0.165, 0.011), (0.05, 1.78, s * 0.150, 0.003)]),
                    [(-0.015, 1.61, s * 0.120, 0.011), (0.055, 1.655, s * 0.130, 0.003)], [(0.005, 1.68, s * 0.160, 0.010), (-0.045, 1.755, s * 0.200, 0.003)]]
    m.part("Body", "Main", big(tubes(antlers, 0.01)), lambda c: painted(c, CREAM, hexa("9a7a5a")), 200, grid=130)
    e.arm("ArmL", -1, (0.00, 1.00, -0.240), (0.190, 0.96, -0.185))
    great = at(0.275, 0.42, -0.175, ry=12, rz=-4)
    e.petal("ArmL", "Team", CLOTH, great, 0.86, 0.205, 330, -0.10, -1.7, 0.018)
    thorns = [[(0.0, y, z, 0.022), (0.085, y + 0.03, z * 1.35, 0.002)] for y, z in ((0.25, 0.10), (0.25, -0.10), (0.45, 0.14), (0.45, -0.14), (0.63, 0.09), (0.63, -0.09), (0.35, 0.0), (0.54, 0.0))]
    m.part("ArmL", "Main", lambda p, f=tubes(thorns, 0.002): f(great(p) + T(1.7, 0, 0) * great(p)[:, 2:3] ** 2), lambda c: painted(c, CREAM, hexa("8a5a34")), 200, grid=130)
    e.gem("ArmL", (0.300, 0.86, -0.180), (0.030, 0.052, 0.036))
    e.arm("ArmR", 1, (-0.045, 0.985, 0.245), (0.165, 0.955, 0.235))
    crown = e.staff("ArmR", (0.43, 1.46, 0.29), (0.0, 0.52, 0.20))
    e.blade("ArmR", crown, 0.30, 0.042, 0.0)
    e.legs("7a8a5a", GOLD)


@sculpture
def elf_sporeling(m):
    """A mushroom sprite under a wide cap, with a blowpipe and pouches of spores."""
    m.scale = 0.98, 0.98, 0.98
    e = Grove(m)

    def flesh(c):
        painted(c, CREAM, hexa("b98a78"))
        c.albedo = c.albedo * (0.80 + 0.22 * noise(c.p * T(1, 0.12, 1), 80, 2))[:, None]
        c.albedo = mix(c.albedo, hexa("9a6be0").expand(len(c.p), 3), step(0.55, 0.30, c.p[:, 1]) * 0.45)
    trunk = tubes([spline([(0, 0.40, 0, 0.150), (0.0, 0.60, 0, 0.185), (0.0, 0.80, 0, 0.150), (0.0, 0.98, 0, 0.135), (0, 1.12, 0, 0.11)])], 0.05)

    def eye(p, size):
        return length(torch.stack([(p[:, 1] - 0.955) * 0.8, p[:, 2].abs() - 0.056], 1)) - size + (p[:, 0] < 0.05)

    def face(c):
        flesh(c)
        c.light = c.light.clamp(min=0.75)
        over(c, step(0.004, -0.002, eye(c.p, 0.034)), painted, hexa("4a2a4a"))
        over(c, step(0.003, -0.002, eye(c.p, 0.026)), shine, POISON)
        c.albedo = mix(c.albedo, hexa("6a2f4a").expand(len(c.p), 3), bump(c.p[:, 1] - 0.885 - 1.2 * c.p[:, 2] ** 2, 0.007) * step(0.05, 0.045, c.p[:, 2].abs()) * (c.p[:, 0] > 0.05))
        for s in (1, -1):
            c.albedo = mix(c.albedo, hexa("ee7a98").expand(len(c.p), 3), bump(length(c.p[:, 1:] - T(0.905, s * 0.085)), 0.022) * (c.p[:, 0] > 0.02) * 0.6)
    m.part("Body", "Main", trunk, face, 420, lambda p: 0.004 * noise(p * T(1, 0.12, 1), 80, 2), density=1.3)
    e.cap("Body", (-0.01, 1.075, 0), 0.360, 0.290, 6, 560)
    e.mantle("Loose_Leaf_1", (0, 0.80, 0), 7, 0.24, 0.085, 122, 10, out=0.110, colour=IVY, tris=50)
    e.mantle("Loose_Leaf_2", (0, 0.56, 0), 6, 0.26, 0.095, 142, 40, out=0.150, colour=SILVER, tris=50)
    for x, z, y, r in ((-0.17, 0.12, 0.62, 0.070), (-0.20, -0.04, 0.66, 0.085), (-0.14, -0.15, 0.58, 0.060)):
        e.gem("Body", (x, y, z), (r, r * 1.1, r), POISON, 80)
    for name, s in (("LegL", -1), ("LegR", 1)):
        m.node(name, (0, 0.44, s * 0.09))
        leg = tubes([[(0, 0.44, s * 0.085, 0.080), (0.02, 0.22, s * 0.100, 0.058), (0.0, 0.07, s * 0.105, 0.060)], [(0.0, 0.055, s * 0.105, 0.065), (0.09, 0.04, s * 0.110, 0.055)]], 0.04)
        m.part(name, "Main", lambda p, f=leg: smax(f(p), -p[:, 1], 0.006), flesh, 160, lambda p: 0.004 * noise(p, 45, 2))
    m.node("ArmR", (0.05, 0.80, 0.17))
    for s, bend, hand in ((1, (0.14, 0.72, 0.25), (0.27, 0.86, 0.14)), (-1, (0.16, 0.70, -0.22), (0.40, 0.90, 0.0))):
        m.part("ArmR", "Main", tubes([spline([(0.02, 0.80, s * 0.12, 0.052), (*bend, 0.040), (*hand, 0.042)])]), flesh, 150)
    pipe = along((0.70, 1.00, 0.05), (0.13, 0.885, 0.065), (0, 1, 0))
    e.staff("ArmR", (0.70, 1.00, 0.05), (0.13, 0.885, 0.065))
    m.part("ArmR", "Main", lambda p: smax(length(pipe(p)[:, [0, 2]]) - 0.030 - 0.35 * (pipe(p)[:, 1] - 0.20).clamp(min=0), (pipe(p)[:, 1] - 0.24).abs() - 0.055, 0.004), lambda c: (painted(c, ROSE), over(c, step(0.285, 0.292, pipe(c.p)[:, 1]), shine, POISON)), 110)
    e.mantle("ArmR", (0.655, 0.99, 0.05), 5, 0.12, 0.040, 35, 0, colour=IVY, tris=40)


@sculpture
def elf_vineweaver(m):
    """A sorceress who drifts on a skirt of living vines and commands them with an orb."""
    m.thrift = 0.84
    m.scale = 1.0, 0.95, 1.0
    e = Grove(m)
    e.body(armour=hexa("b48ae0"))
    e.leaves(GOLD, ((100, 0.24, 1.21), (62, 0.30, 1.245)))
    e.belt(((30, 0.40), (70, 0.44), (110, 0.44), (150, 0.40)), (IVY, IVY))
    e.head(eyes=hexa("d9a0ff"), war_paint="7a3fb0")
    e.hair(hexa("c9d8ff"), 560)
    e.circlet()
    e.cloth(True, (0.16, 0.330, -0.38))
    vines = []
    for k, a in enumerate(ring(11, 8)):
        a, long = a * pi / 180, 0.25 + 0.07 * (k % 3)
        r = lambda d, t: (d * cos(a + t), d * sin(a + t))
        pts = ((0.05, 0.0, 0.88, 0.036), (0.13, 0.35, 0.62, 0.042), (0.16, 0.9, 0.34, 0.036), (long * 0.8, 1.25, 0.10, 0.028), (long + 0.05, 1.6, 0.035, 0.016), (long, 1.95, 0.09, 0.003))
        vines.append(spline([(r(d, t)[0], y, r(d, t)[1], w) for d, t, y, w in pts]))
    # The vines and the leaves of the belt swing together
    e.woody("Loose_Leaf_1", vines, 860, 0.02, hexa("6f9a4a"), 0.45, 1.6, 170, 0.0, lambda p: -p[:, 1], 0.6, hanging((0, 0.80, 0), (0, 0.03, 0), wide=0.8))
    e.arm("ArmL", -1, (-0.02, 1.06, -0.265), (0.210, 1.16, -0.260), "d9c4f7")
    e.arm("ArmR", 1, (-0.045, 1.00, 0.255), (0.165, 0.985, 0.260), "d9c4f7")
    whip = tubes([spline([(0.23, 1.16, -0.27, 0.014), (0.36, 1.30, -0.36, 0.015), (0.50, 1.22, -0.26, 0.013), (0.46, 1.08, -0.14, 0.010), (0.56, 1.02, -0.10, 0.003)])])
    m.part("ArmL", "Main", whip, lambda c: (painted(c, IVY), over(c, step(0.2, 0.6, torch.sin(whip(c.p, True)[1][:, 1] * 900)), shine, GLOW)), 170, grid=130)
    crown = e.staff("ArmR", (0.29, 1.50, 0.300), (0.05, 0.34, 0.235))
    hold = tubes([spline([(0.0, -0.02, 0, 0.014), (0.075 * cos(a), 0.05, 0.075 * sin(a), 0.013), (0.080 * cos(a + 0.6), 0.14, 0.080 * sin(a + 0.6), 0.010), (0.03 * cos(a + 1.2), 0.21, 0.03 * sin(a + 1.2), 0.002)]) for a in (0, 2.1, 4.2)], 0.01)
    m.part("ArmR", "Main", lambda p: hold(crown(p)), gilded, 200)

    def orb(c):
        shine(c, VIOLET)
        c.glow = mix(VIOLET.expand(len(c.p), 3), hexa("f4e4ff").expand(len(c.p), 3), step(0.45, 0.7, noise(c.p, 24, 3)))
    m.part("ArmR", "Main", lambda p: length(crown(p) - T(0, 0.095, 0)) - 0.058, orb, 110)


def flower_head(e, node, centre, tilt, size, inner=ROSE, core=hexa("ffd24a"), rows=((9, 1.0, 74, 0), (8, 0.78, 48, 20)), petals_team=True):
    """A great blossom facing up along the tilted y axis: rows of petals round a lit bowl of seeds."""
    m, place = e.m, at(*centre, rz=tilt)
    for n, (count, long, lean, start) in enumerate(rows):
        for a in ring(count, start):
            frame = lambda p, a=a, lean=lean: turned(turned(turned(place(p), (0, 0, 0), ry=a), (0.16 * size, 0, 0), rz=-lean), (0, 0, 0), ry=180)
            e.petal(node, "Team" if n == 0 or petals_team else "Main", CLOTH if n == 0 or petals_team else inner, frame, long * size, 0.34 * size, 60, 0.5 / size, 1.2 / size, 0.022 * size)

    def bowl(c):
        q = place(c.p)
        r, a = length(q[:, [0, 2]]) / size, torch.atan2(q[:, 2], q[:, 0])
        painted(c, inner)
        swirl = torch.maximum(torch.sin(a * 13 + r * 60), torch.sin(a * 13 - r * 60))
        over(c, step(0.24, 0.21, r) * (q[:, 1] > 0), shine, core)
        c.glow = c.glow * (0.45 + 0.55 * step(0.0, 0.8, swirl))[:, None]
    m.part(node, "Main", lambda p: smax(ellipsoid(place(p), (0, 0, 0), (0.27 * size, 0.17 * size, 0.27 * size)), -ellipsoid(place(p), (0, 0.20 * size, 0), (0.19 * size, 0.13 * size, 0.19 * size)), 0.01), bowl, 200, density=1.3)
    return place


@sculpture
def elf_bloomcaster(m):
    """An elf who carries a cannon of a flower on their shoulder."""
    m.thrift = 0.84
    m.scale = 1.0, 0.96, 1.0
    e = Grove(m)
    e.body(armour=hexa("f0a6b8"))
    e.leaves(IVY, ((118, 0.22, 1.19), (84, 0.25, 1.22)))
    e.belt()
    e.cloth(True, (0.36, 0.220, -0.26))
    e.head(war_paint="b03f6a")
    e.hair(hexa("ff9a6a"), 480)
    e.arm("Body", -1, (0.00, 1.01, -0.235), (0.190, 1.06, -0.12))
    m.node("Turret", (-0.02, 1.06, 0.0))
    e.arm("Turret", 1, (-0.03, 1.00, 0.265), (0.160, 1.06, 0.265), pivot=False)
    e.woody("Turret", [spline([(-0.34, 1.08, 0.20, 0.030), (-0.22, 1.16, 0.24, 0.062), (0.0, 1.25, 0.29, 0.070), (0.20, 1.30, 0.33, 0.060)]), spline([(-0.34, 1.08, 0.20, 0.018), (-0.44, 1.16, 0.16, 0.014), (-0.42, 1.26, 0.20, 0.003)])], 260, 0.02, hexa("7fae4a"), 0.0, 1.4, moss=0)
    flower_head(e, "Turret", (0.24, 1.315, 0.335), -66, 0.205, petals_team=False)
    for x, y in ((-0.16, 1.245), (-0.05, 1.285)):
        e.gem("Turret", (x, y, 0.27), (0.042, 0.042, 0.050), hexa("ffd24a"), 50)
    e.legs()


def tree_face(e, node, x, y, z, size, colour=GLOW):
    """Deep-set lit eyes under heavy brows, and a beard of moss."""
    e.eyes(node, (x, y, 0), z, (0.030 * size, 0.024 * size, 0.034 * size), colour)
    e.woody(node, [spline([(x + 0.010 * size, y + 0.030 * size, s * 0.012, 0.022 * size), (x + 0.014 * size, y + 0.045 * size, s * z, 0.026 * size), (x - 0.03 * size, y + 0.085 * size, s * z * 2.1, 0.012 * size)]) for s in (1, -1)]
            + [[(x + 0.015 * size, y + 0.02 * size, 0, 0.022 * size), (x + 0.040 * size, y - 0.055 * size, 0, 0.028 * size)]], 130, 0.02)
    m = e.m
    beard = tubes([spline([(x - 0.01, y - 0.075 * size, s * 0.028 * size, 0.030 * size), (x + 0.02 * size, y - 0.15 * size, s * 0.030 * size, 0.026 * size), (x, y - (0.24 - 0.012 * s * s) * size, s * 0.022 * size, 0.003)]) for s in (-2, -1, 0, 1, 2)], 0.01)
    root = (x, y - 0.075 * size, 0)
    m.hang("Loose_Beard_1", root, node)
    m.part("Loose_Beard_1", "Main", beard, lambda c: tresses(c, MOSS, beard(c.p, True)[1]), 170, lambda p: 0.008 * noise(beard(p, True)[1], 75, 2),
           sway=hanging(root, (x, y - 0.24 * size, 0), wide=0.16 * size))


def fist(x, y, z, r, fingers, reach, forward=1.0):
    """Root fingers hanging from a hand."""
    out = []
    for k in range(fingers):
        a = (k - (fingers - 1) / 2) / fingers * 2.4
        out.append(spline([(x, y, z, r), (x + forward * r * 1.0, y - r * 0.9, z + r * 1.5 * sin(a), r * 0.50), (x + forward * r * 1.5, y - r * 0.9 - reach * 0.55, z + r * 1.7 * sin(a), r * 0.36), (x + forward * r * 1.1, y - r * 0.9 - reach, z + r * 1.3 * sin(a), r * 0.06)]))
    return out


@sculpture
def elf_rootbound(m):
    """A lanky root-walker whose hands are roots that grab whatever stands still."""
    m.scale = 1.22, 1.17, 1.22
    m.reach = 1.2
    e = Grove(m)
    e.woody("Body", [spline([(0.0 + 0.07 * cos(a), 0.60, 0.09 * sin(a), 0.060), (0.09 * cos(a + 1), 0.85, 0.11 * sin(a + 1), 0.062), (0.02 + 0.10 * cos(a + 2), 1.10, 0.15 * sin(a + 2), 0.062), (0.06 + 0.05 * cos(a + 3), 1.30, 0.06 * sin(a + 3), 0.045)]) for a in (0.3, 1.5, 2.8, 4.1, 5.3)], 900, 0.03, sap=0.5, grid=150)
    e.gem("Body", (0.075, 0.99, 0), (0.060, 0.100, 0.060))
    e.woody("Body", [spline([(0.03, 1.28, 0, 0.060), (0.09, 1.38, 0, 0.088), (0.06, 1.48, 0, 0.060)])], 200, 0.03)
    tree_face(e, "Body", 0.165, 1.385, 0.042, 0.95)
    horns = []
    for s in (1, -1):
        horns += [spline([(0.04, 1.46, s * 0.04, 0.026), (-0.02, 1.56, s * 0.13, 0.021), (0.02, 1.66, s * 0.19, 0.013), (0.06, 1.75, s * 0.17, 0.003)]), [(-0.015, 1.55, s * 0.12, 0.016), (0.08, 1.62, s * 0.13, 0.003)], [(0.01, 1.64, s * 0.18, 0.012), (-0.05, 1.72, s * 0.25, 0.003)]]
    e.woody("Body", horns, 260, 0.012, WOOD, 0, 1.3, moss=0.3)
    e.mantle("Body", (0.02, 1.235, 0), 7, 0.36, 0.130, 108, 50, 300, out=0.09, tris=80)
    e.mantle("Body", (0.0, 1.27, 0), 5, 0.27, 0.105, 74, 90, 230, out=0.06, tris=70)
    e.mantle("Loose_Leaf_1", (0, 0.70, 0), 6, 0.30, 0.090, 158, 20, out=0.115, tris=60)
    for node, s in (("ArmL", -1), ("ArmR", 1)):
        m.node(node, (0.03, 1.19, s * 0.17))
        e.woody(node, [spline([(0.03, 1.19, s * 0.15, 0.062), (-0.02, 1.02, s * 0.30, 0.050), (0.06, 0.82, s * 0.36, 0.044), (0.20, 0.68, s * 0.33, 0.050)]), spline([(0.0, 1.16, s * 0.17, 0.040), (0.03, 0.98, s * 0.33, 0.036), (0.12, 0.76, s * 0.33, 0.034), (0.20, 0.68, s * 0.33, 0.040)])] + fist(0.21, 0.68, s * 0.33, 0.050, 4, 0.30), 640, 0.025, sap=0.4, grid=150)
    e.root_legs(0.15, 0.070, 0.62, 460, 5, sap=0.35)


@sculpture
def elf_ironbark(m):
    """A stout walking stump in gilded bark plates with a crown of leaves."""
    m.scale = 1.30, 1.22, 1.30
    m.reach = 1.3
    e = Grove(m)
    e.woody("Body", [spline([(0.14 * cos(a), 0.46, 0.15 * sin(a), 0.105), (0.16 * cos(a + 0.4), 0.72, 0.18 * sin(a + 0.4), 0.115), (0.17 * cos(a + 0.8), 0.98, 0.22 * sin(a + 0.8), 0.115), (0.12 * cos(a + 1.2), 1.22, 0.14 * sin(a + 1.2), 0.085)]) for a in ring(6, 0.3, 2 * pi)], 1100, 0.05, sap=0.40, grid=150)
    e.gem("Body", (0.285, 0.78, 0), (0.045, 0.085, 0.060))
    tree_face(e, "Body", 0.262, 1.075, 0.066, 1.25)
    # Plates of iron-hard bark with gilded rims
    def plate(node, frame, half, tris=130):
        w, h = half
        edge = lambda p: length(torch.stack([frame(p)[:, 1] / h, frame(p)[:, 2] / w], 1)) - 1

        def paint(c):
            q = frame(c.p)
            painted(c, hexa("8d9a8a"), hexa("44505a"), hexa("dfe6cf"), 0.6)
            c.albedo = c.albedo * (0.62 + 0.45 * noise(q * T(1, 0.2, 1), 45, 2))[:, None]
            over(c, step(-0.16, -0.12, edge(c.p)), gilded)
            over(c, step(0.5, 0.8, bump(length(q[:, 1:]) - 0.42 * min(w, h), 0.010)), shine, GLOW)
        m.part(node, "Main", lambda p: smax((length(frame(p) * T(1, w / h, 1) + T(w * 1.4, 0, 0)) - w * 1.72).abs() - 0.020, edge(p) * min(w, h), 0.012), paint, tris, lambda p: 0.008 * noise(frame(p) * T(1, 0.2, 1), 45, 2) + 0.008 * step(-0.16, -0.12, edge(p)))
    for s in (1, -1):
        plate("Body", at(0.235, 0.80, s * 0.165, ry=-s * 32), (0.100, 0.170))
    for node, s in (("ArmL", -1), ("ArmR", 1)):
        m.node(node, (0.0, 1.14, s * 0.30))
        e.woody(node, [spline([(0.0, 1.14, s * 0.24, 0.105), (0.0, 0.94, s * 0.42, 0.095), (0.10, 0.66, s * 0.44, 0.105), (0.17, 0.50, s * 0.42, 0.125)]), spline([(0.04, 1.10, s * 0.28, 0.070), (0.07, 0.86, s * 0.44, 0.070), (0.03, 0.64, s * 0.46, 0.080), (0.17, 0.50, s * 0.42, 0.080)])] + fist(0.18, 0.48, s * 0.42, 0.095, 4, 0.12), 720, 0.04, sap=0.35, grid=150)
        plate(node, at(0.045, 0.80, s * 0.535, ry=-s * 90, rz=0), (0.105, 0.165), 120)
    e.foliage("Body", [((-0.06, 1.33, 0), (0.27, 0.19, 0.27)), ((-0.05, 1.20, 0.33), (0.20, 0.14, 0.18)), ((-0.05, 1.20, -0.33), (0.20, 0.14, 0.18)), ((-0.24, 1.10, 0), (0.17, 0.24, 0.25))], 430, 0.150, 2, 26)
    e.root_legs(0.19, 0.115, 0.50, 420, 4, 0.03)


@sculpture
def elf_carnivora(m):
    """A stalking flytrap: a snapping, toothed head on a neck of vines."""
    m.scale = 1.30, 1.22, 1.30
    m.reach = 1.3
    e = Grove(m)
    green = hexa("6fae3f")
    e.woody("Body", [spline([(0.12, 0.72 + 0.05 * sin(a), 0.10 * cos(a), 0.105), (-0.08, 0.80 + 0.09 * sin(a), 0.13 * cos(a), 0.130), (-0.28, 0.76 + 0.05 * sin(a), 0.07 * cos(a), 0.090), (-0.45, 0.66, 0, 0.055), (-0.56, 0.72, 0, 0.030), (-0.62, 0.84, 0, 0.004)]) for a in (0.5, 2.6, 4.7)], 700, 0.04, green, 0.4, moss=0.2, grid=150)
    e.mantle("Loose_Petal_1", (-0.05, 0.86, 0), 9, 0.40, 0.150, 82, 20, out=0.05, tris=90)
    e.mantle("Loose_Petal_1", (-0.10, 0.92, 0), 6, 0.30, 0.110, 52, 60, out=0.03, tris=70)
    for x, z in ((-0.10, 0.0), (0.02, 0.10), (0.0, -0.10)):
        e.gem("Body", (x, 0.955, z), (0.060, 0.075, 0.060), hexa("ff9a3a"), 60)
    m.node("Turret", (0.10, 0.85, 0))
    e.woody("Turret", [spline([(0.05, 0.82, 0.05 * z, 0.085), (0.14, 1.00, 0.09 * z, 0.060), (0.11, 1.16, -0.05 * z, 0.060), (0.20, 1.26, 0, 0.070)]) for z in (1, -1)], 260, 0.025, green, 0.3, moss=0)
    for s, lean in ((1, 26), (-1, -16)):
        jaw = lambda p, s=s, lean=lean: turned(p, (0.17, 1.27, 0), rz=lean) * T(1, s, 1)
        lobe = lambda q: ellipsoid(q, (0.205, 0.0, 0), (0.245, 0.155, 0.205))
        hollow = lambda q: ellipsoid(q, (0.215, -0.045, 0), (0.225, 0.150, 0.178))

        def outside(c, jaw=jaw):
            q = jaw(c.p)
            painted(c, CLOTH, CLOTH * 0.55, CLOTH)
            c.albedo = c.albedo * (1 - 0.45 * veins(torch.stack([q[:, 1], q[:, 0], q[:, 2]], 1), 0.45, 9) - 0.3 * step(0.45, 0.35, cells(q, 16)[0]))[:, None]

        def inside(c, jaw=jaw):
            q = jaw(c.p)
            painted(c, ROSE, hexa("8a1f4a"), hexa("ffb0b8"), 0.3)
            c.albedo = c.albedo * (0.70 + 0.35 * noise(torch.stack([q[:, 0] * 0.2, q[:, 1], q[:, 2]], 1), 60, 2))[:, None]
            over(c, step(0.40, 0.25, cells(q, 22)[0]) * 0.8, shine, hexa("ffcf4a"))
        m.part("Turret", "Team", lambda p, j=jaw: smax(smax(lobe(j(p)), -hollow(j(p)), 0.006), -j(p)[:, 1] - 0.005, 0.006), outside, 330, lambda p: 0.004 * noise(p, 30, 2), 130)
        m.part("Turret", "Main", lambda p, j=jaw: smax((hollow(j(p)) - 0.004).abs() - 0.007, -j(p)[:, 1] - 0.010, 0.004), inside, 240, lambda p: 0.004 * noise(p, 60, 2), 120)
        teeth = []
        for a in np.linspace(-2.25, 2.25, 13):
            x, z = 0.205 + 0.235 * cos(a), 0.195 * sin(a)
            teeth.append([(x, 0.012, z, 0.018), (x + 0.045 * cos(a), -0.105, z + 0.025 * sin(a), 0.002)])
        m.part("Turret", "Main", lambda p, f=tubes(teeth, 0.001), j=jaw: f(j(p)), lambda c: painted(c, CREAM, hexa("b98a5a")), 270, grid=130)
    m.part("Turret", "Main", tubes([spline([(0.20, 1.27, 0, 0.040), (0.36, 1.25, 0, 0.034), (0.50, 1.27, 0.03, 0.026), (0.60, 1.20, 0.05, 0.004)])]), lambda c: painted(c, hexa("c23a6a"), rough=0.25), 90)
    e.eyes("Turret", (0.24, 1.455, 0), 0.105, (0.030, 0.026, 0.026), POISON)
    e.root_legs(0.17, 0.082, 0.70, 460, 4, -0.10, 0.3)


@sculpture
def elf_treant_colossus(m):
    """The eldest of the forest: carved standing stones for pauldrons, a heart of light, a canopy for hair."""
    m.thrift = 0.92
    m.scale = 2.35, 2.36, 2.35
    m.reach = 2.2
    e = Grove(m)
    trunk = lambda p: ellipsoid(p, (0.235, 0.90, 0), (0.115, 0.165, 0.085))
    e.woody("Body", [spline([(0.10 * cos(a), 0.60, 0.13 * sin(a), 0.080), (0.13 * cos(a + 0.5), 0.80, 0.17 * sin(a + 0.5), 0.085), (0.13 * cos(a + 1.0), 1.02, 0.20 * sin(a + 1.0), 0.085), (0.08 * cos(a + 1.5), 1.24, 0.10 * sin(a + 1.5), 0.062)]) for a in ring(7, 0.2, 2 * pi)], 1200, 0.03, sap=0.45, grid=170, cut=lambda p: -trunk(p))
    m.part("Body", "Main", lambda p: length(p - T(0.0, 0.90, 0)) - 0.150, lambda c: painted(c, hexa("f0dd9a")), 100)
    e.gem("Body", (0.150, 0.90, 0), (0.060, 0.115, 0.062), tris=110)
    e.woody("Body", [spline([(0.19, 0.72, z * 0.4, 0.022), (0.235, 0.84, z, 0.018), (0.235, 0.97, z, 0.018), (0.18, 1.09, z * 0.4, 0.022)]) for z in (0.070, -0.070)], 150, 0.015)
    e.woody("Body", [spline([(0.04, 1.20, 0, 0.095), (0.10, 1.30, 0, 0.100), (0.05, 1.42, 0, 0.080)])], 200, 0.03)
    tree_face(e, "Body", 0.190, 1.305, 0.048, 1.0)

    def menhir(node, frame, half, tris=130):
        def carving(p):
            q = frame(p)
            r, a = length(q[:, 1:]), torch.atan2(q[:, 2], q[:, 1])
            return step(0.45, 0.8, torch.cos(a * 2 - r / half[2] * 12)) * step(half[2] * 0.85, half[2] * 0.78, r) * (q[:, 0].abs() > half[0] * 0.5)

        def paint(c):
            painted(c, STONE, hexa("6d6a86"), hexa("f7eed0"), 0.9)
            c.albedo = c.albedo * (0.78 + 0.35 * noise(c.p, 34, 3))[:, None]
            over(c, carving(c.p), shine, GLOW * 0.9)
            grow = step(0.45, 0.70, c.n[:, 1] + 0.9 * (noise(c.p, 12, 3) - 0.5))
            c.albedo = mix(c.albedo, mix(MOSS * 0.62, hexa("c9de62"), noise(c.p, 60, 2)), grow)
        m.part(node, "Main", lambda p: smax(ellipsoid(frame(p), (0, 0, 0), [v * 1.25 for v in half]), frame(p)[:, 0].abs() - half[0], 0.02) + 0.02 * noise(p, 9, 2), paint, tris, lambda p: 0.006 * noise(p, 40, 3) - 0.007 * carving(p))
    for node, s in (("ArmL", -1), ("ArmR", 1)):
        m.node(node, (0.0, 1.10, s * 0.24))
        e.woody(node, [spline([(0.0, 1.10, s * 0.20, 0.080), (-0.03, 0.92, s * 0.35, 0.064), (0.04, 0.68, s * 0.40, 0.066), (0.13, 0.48, s * 0.38, 0.080)]), spline([(0.03, 1.08, s * 0.22, 0.055), (0.03, 0.86, s * 0.38, 0.052), (0.0, 0.66, s * 0.42, 0.056), (0.13, 0.48, s * 0.38, 0.060)]), spline([(-0.03, 1.06, s * 0.24, 0.045), (-0.06, 0.84, s * 0.34, 0.045), (0.07, 0.62, s * 0.36, 0.045), (0.13, 0.48, s * 0.38, 0.050)])] + fist(0.14, 0.46, s * 0.38, 0.068, 4, 0.14), 820, 0.025, sap=0.35, grid=160)
        menhir(node, at(0.0, 1.150, s * 0.315, ry=s * 90, rx=0, rz=-24), (0.050, 0.135, 0.115))
        menhir(node, at(0.045, 0.70, s * 0.480, ry=s * 90, rz=6), (0.032, 0.115, 0.075), 110)
    e.foliage("Body", [((-0.04, 1.44, 0), (0.21, 0.13, 0.22)), ((-0.13, 1.33, 0.17), (0.17, 0.12, 0.15)), ((-0.13, 1.33, -0.17), (0.17, 0.12, 0.15)), ((-0.20, 1.14, 0), (0.12, 0.20, 0.21))], 560, 0.105, 5, 34)
    e.root_legs(0.165, 0.085, 0.64, 620, 5, 0.03, 0.35)


@sculpture
def elf_spore_titan(m):
    """A mushroom as tall as a tower that rains spores from under its lit cap."""
    m.thrift = 0.88
    m.scale = 2.45, 2.30, 2.45
    m.reach = 2.2
    e = Grove(m)

    def stalk(c):
        painted(c, CREAM, hexa("a07a9a"))
        c.albedo = c.albedo * (0.70 + 0.35 * noise(c.p * T(1, 0.10, 1), 60, 2))[:, None]
        c.albedo = mix(c.albedo, hexa("8a5fc0").expand(len(c.p), 3), step(0.50, 0.38, cells(c.p, 9)[0]) * 0.35)
    e.woody("Body", [spline([(0.09 * cos(a), 0.55, 0.13 * sin(a), 0.075), (0.12 * cos(a + 0.6), 0.70, 0.18 * sin(a + 0.6), 0.080), (0.10 * cos(a + 1.2), 0.88, 0.13 * sin(a + 1.2), 0.060)]) for a in ring(6, 0.2, 2 * pi)], 700, 0.03, sap=0.4, grid=150)
    e.mantle("Loose_Leaf_1", (0, 0.86, 0), 7, 0.25, 0.095, 118, 25, out=0.13, colour=IVY, tris=60)
    for x, y, z, w, t in ((0.12, 0.72, 0.20, 0.090, 0), (-0.10, 0.76, -0.22, 0.110, 0), (-0.20, 0.66, 0.08, 0.090, 0), (0.05, 0.60, -0.24, 0.075, 0)):
        e.cap("Body", (x, y, z), w, w * 0.65, t, 110, team=False)
    m.node("Turret", (0, 0.92, 0))
    neck = tubes([spline([(0, 0.88, 0, 0.140), (0, 1.02, 0, 0.170), (0.0, 1.18, 0, 0.130), (0, 1.34, 0, 0.12)])], 0.05)
    m.part("Turret", "Main", neck, stalk, 420, lambda p: 0.007 * noise(p * T(1, 0.10, 1), 60, 2))
    e.eyes("Turret", (0.150, 1.075, 0), 0.060, (0.022, 0.026, 0.032), POISON)
    mouth = lambda p: ellipsoid(p, (0.165, 0.985, 0), (0.030, 0.026, 0.070))
    m.part("Turret", "Main", mouth, lambda c: painted(c, hexa("4a1f4a")), 60)
    e.cap("Turret", (0.0, 1.235, 0), 0.440, 0.300, -5, 900)
    beads = []
    m.hang("Loose_Bead_1", (0, 1.16, 0), "Turret")
    for k, a in enumerate(ring(14, 5)):
        a = a * pi / 180
        x, z, low = 0.33 * cos(a), 0.33 * sin(a), 1.02 - 0.05 * (k % 3)
        beads.append((x, low, z))
        swing = hanging((x, 1.16, z), (x, low - 0.02, z), wide=0.05)
        m.part("Loose_Bead_1", "Main", tubes([[(x, 1.20, z, 0.006), (x, low, z, 0.005)]]), lambda c: painted(c, CREAM), 20, sway=swing)
        e.gem("Loose_Bead_1", (x, low, z), (0.020, 0.027, 0.020), POISON, 30, swing)
    for x, z, y in ((0.0, 0.0, 1.55), (-0.14, 0.14, 1.485), (-0.12, -0.16, 1.48)):
        e.gem("Turret", (x, y - 0.02, z), (0.055, 0.050, 0.055), POISON, 80)
    for s in (1, -1):
        e.woody("Turret", [spline([(0.02, 1.00, s * 0.13, 0.055), (0.02, 0.90, s * 0.29, 0.046), (0.13, 0.74, s * 0.34, 0.046), (0.24, 0.66, s * 0.29, 0.052)])] + fist(0.24, 0.66, s * 0.29, 0.046, 3, 0.12), 380, 0.025, sap=0.3)
    e.root_legs(0.17, 0.090, 0.60, 560, 5, 0.03, 0.35)


@sculpture
def elf_lifebloom(m):
    """A sapling of light in a cradle of leaves."""
    m.scale = 1.0, 1.0, 1.0
    e = Grove(m)
    e.woody("Body", [spline([(0.19 * cos(a), 0.012, 0.19 * sin(a), 0.010), (0.10 * cos(a + 0.4), 0.06, 0.10 * sin(a + 0.4), 0.034), (0.04 * cos(a + 1.2), 0.22, 0.04 * sin(a + 1.2), 0.036), (0.035 * cos(a + 2.4), 0.46, 0.035 * sin(a + 2.4), 0.026)]) for a in ring(6, 0, 2 * pi)], 620, 0.02, hexa("8fbf5a"), 0.4, 1.5, moss=0.2, cut=lambda p: -p[:, 1])
    e.mantle("Body", (0, 0.07, 0), 6, 0.24, 0.085, 74, 30, out=0.05, colour=IVY, tris=60)
    e.mantle("Loose_Petal_1", (0, 0.46, 0), 6, 0.34, 0.120, 66, 0, tris=90)
    e.mantle("Loose_Petal_1", (0, 0.47, 0), 5, 0.36, 0.115, 32, 20, tris=90)
    e.gem("Body", (0, 0.68, 0), (0.095, 0.150, 0.095), tris=160)
    hold = tubes([spline([(0.02 * cos(a), 0.46, 0.02 * sin(a), 0.014), (0.115 * cos(a), 0.62, 0.115 * sin(a), 0.012), (0.085 * cos(a + 0.5), 0.80, 0.085 * sin(a + 0.5), 0.010), (0.02 * cos(a + 1), 0.92, 0.02 * sin(a + 1), 0.002)]) for a in ring(3, 0.4, 2 * pi)], 0.01)
    m.part("Body", "Main", hold, gilded, 260)
