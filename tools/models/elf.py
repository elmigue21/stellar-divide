"""Elves: grown, not built. Bark limbs, sweeping leaves, thorns and glowing bulbs; no straight edges."""
from math import cos, pi, sin

from .meshkit import curve, race

MATERIALS = {
    "Team": ("#ffffff", 0.0, 0.7, 0),
    "Bark": ("#7a5236", 0.0, 0.95, 0),
    "DarkBark": ("#3a2a26", 0.0, 0.95, 0),
    "Moss": ("#2f7a52", 0.0, 0.9, 0),
    "Thorn": ("#ead9a4", 0.0, 0.6, 0),
    "Glow": ("#c4ff4a", 0.0, 0.4, 0.8),
}
model = race(MATERIALS)


# -- shared parts ----------------------------------------------------------

def turned(m, angle, pos=(0, 0, 0)):
    """Working space whose +X points `angle` degrees round from the front, towards the right."""
    return m.at(pos, (0, -angle, 0))


def root_legs(m, hip, spread, r, reach=0.0, mat="Bark", toes=2):
    """Backward-bent legs ending in root claws."""
    for s, name in ((-1, "LegL"), (1, "LegR")):
        with m.node(name, (reach, hip, s * spread)):
            z = s * spread
            knee = (reach + hip * 0.22, hip * 0.62, z * 1.3)
            heel = (reach - hip * 0.24, hip * 0.3, z * 1.35)
            m.tube(mat, [(reach, hip, z), knee, heel, (reach, 0.03, z * 1.4)], r * 1.35, r * 0.75)
            for k in range(toes):
                o = (k - (toes - 1) / 2) * r * 2.2
                m.rod("DarkBark", (reach - r * 0.5, r * 0.7, z * 1.4 + o * 0.4), (reach + hip * 0.36, 0.01, z * 1.4 + o), r * 0.75, 0.01, 4)


def seed_head(m, c, r, antlers=0.0, eyes="Glow", mat="Bark"):
    """A pointed seed-shaped mask with slanted eyes."""
    x, y, z = c
    m.lathe(mat, (x - r * 1.1, y + r * 0.35, z), (x + r * 1.5, y - r * 0.35, z), [(0, r * 0.35), (0.35, r), (0.6, r * 0.85), (1, r * 0.12)], 6)
    for s in (-1, 1):
        m.box(eyes, (x + r * 0.62, y + r * 0.22, z + s * r * 0.5), (r * 0.6, r * 0.28, r * 0.36), rot=(s * 25, s * 28, -15))
        if antlers:
            tip = (x - r * 1.6, y + r * 1.1 + antlers, z + s * (r + antlers * 0.75))
            m.tube("Thorn", curve((x - r * 0.4, y + r * 0.6, z + s * r * 0.5), (x - r * 0.4, y + r + antlers * 0.4, z + s * (r + antlers * 0.9)), tip, 3), r * 0.28, 0.01, 4)
            m.rod("Thorn", (x - r * 0.7, y + r + antlers * 0.42, z + s * (r * 0.8 + antlers * 0.45)), (x + r * 0.4, y + r + antlers * 0.85, z + s * (r + antlers * 0.6)), r * 0.2, 0.01, 4)


def mantle(m, y, z, length, width, x=0.0, lift=0.35, count=2, mat="Team"):
    """Swept-back leaves standing off each shoulder."""
    for s in (-1, 1):
        for k in range(count):
            f = 1 - k * 0.22
            start = (x - k * 0.06, y - k * 0.1, s * z * 0.5)
            end = (x - length * (0.45 + k * 0.4) * f, y + length * (lift - k * 0.4), s * (z + length * 0.75 * f))
            bend = (x + length * 0.1, y + length * (lift * 0.9 - k * 0.2) + 0.08, s * (z + length * 0.2))
            m.leaf(mat, curve(start, bend, end, 4), width * f, 0.035)


def limb(m, points, r, mat="Bark", claws=0, claw=0.2):
    """An arm; `claws` thorns fan out from its end along its last direction."""
    m.tube(mat, points, r, r * 0.8)
    a, b = points[-2], points[-1]
    d = [q - p for p, q in zip(a, b)]
    k = sum(v * v for v in d) ** 0.5
    d = [v / k for v in d]
    for i in range(claws):
        o = (i - (claws - 1) / 2) * r * 1.5
        m.rod("Thorn", (b[0], b[1], b[2] + o * 0.5), (b[0] + d[0] * claw, b[1] + d[1] * claw, b[2] + d[2] * claw + o * 1.4), r * 0.55, 0.01, 4)


def bulb(m, c, r, h=None, mat="Glow", n=7):
    h = h or r * 2.2
    x, y, z = c
    m.lathe(mat, (x, y - h / 2, z), (x, y + h / 2, z), [(0, r * 0.35), (0.35, r), (0.65, r * 0.8), (1, r * 0.1)], n)


def flower(m, r, petals=6, cup=0.5, width=None, mat="Team", droop=0.0, offset=0.0, steps=3):
    """Petals opening round the local +Y axis. `cup` is how far the tips rise, as a share of r."""
    width = width or r * 1.15
    for k in range(petals):
        with turned(m, 360 * k / petals + offset):
            m.leaf(mat, curve((r * 0.12, 0, 0), (r * 0.75, r * cup * 0.15, 0), (r, r * (cup - droop), 0), steps), width, r * 0.05, blunt=0.45)


def mushroom(m, c, r, h, cap="Team", tilt=(0, 0, 0), n=9):
    with m.at(c, tilt):
        m.lathe("Thorn", (0, 0, 0), (0, h, 0), [(0, r * 0.45), (0.4, r * 0.26), (1, r * 0.3)], 6)
        m.rod("Glow", (0, h * 0.97, 0), (0, h + r * 0.08, 0), r * 0.55, r * 0.9, n)
        m.lathe(cap, (0, h, 0), (0, h + r * 0.72, 0), [(0, r * 0.9), (0.14, r), (0.5, r * 0.8), (0.82, r * 0.42), (1, r * 0.08)], n)


def spots(m, c, r, h, count=4, size=0.16):
    """Glowing warts on a mushroom cap of the same centre and size."""
    for k in range(count):
        a = 2 * pi * k / count + 0.5
        m.dome("Glow", (c[0] + r * 0.58 * cos(a), c[1] + h + r * 0.44, c[2] + r * 0.58 * sin(a)), r * size, r * size * 1.2, 5, 2)


def mound(m, r, h=0.16, roots=8, reach=None, seed=0.0, mat="DarkBark", thick=0.13):
    """Soil heap with roots crawling out of it; the elves' answer to a foundation."""
    reach = reach or r
    m.lathe(mat, (0, 0, 0), (0, h, 0), [(0, r * 0.86), (0.6, r * 0.8), (1, r * 0.6)], 9, seed * 40)
    for k in range(roots):
        a = 360 * (k + 0.5) / roots + seed * 30 + 9 * sin(k * 2.3 + seed)
        with turned(m, a):
            bend = 0.22 * sin(k * 1.7 + seed)
            m.tube("Bark", [(r * 0.4, h * 1.3, 0), (r * 0.72, h * 1.2, bend * r * 0.6), (reach - 0.03, 0.03, bend * r * 0.3)], thick, 0.03, 5)


# -- units -----------------------------------------------------------------

@model
def elf_worker(m):
    # A beetle-like tender with a seed pod for a shell, on four root legs.
    for s, name in ((-1, "LegL"), (1, "LegR")):
        with m.node(name, (0, 0.42, s * 0.16)):
            for x in (-0.2, 0.18):
                m.tube("Bark", [(x * 0.6, 0.42, s * 0.14), (x * 1.3, 0.5, s * 0.34), (x * 1.6, 0.01, s * 0.42)], 0.06, 0.025, 4)
    m.tube("Bark", [(-0.3, 0.4, 0), (0, 0.44, 0), (0.24, 0.56, 0)], 0.16, 0.13, 6, mid=0.2)
    # Leaf wing-cases, a little open over the glowing seed.
    for s in (-1, 1):
        m.leaf("Team", curve((0.16, 0.64, s * 0.05), (-0.05, 0.98, s * 0.26), (-0.52, 0.62, s * 0.24), 4), 0.46, 0.05, up=(0, 1, s * 0.7), blunt=0.5)
    bulb(m, (-0.14, 0.76, 0), 0.17, 0.4)
    seed_head(m, (0.32, 0.68, 0), 0.14)
    # A curled feeler carrying a lantern bud.
    m.tube("Moss", curve((0.2, 0.76, 0), (0.05, 1.3, 0), (0.46, 1.08, 0), 4), 0.045, 0.025, 4)
    bulb(m, (0.48, 1.0, 0), 0.075, 0.18)
    # Pruning-hook arms.
    for s in (-1, 1):
        with m.node("ArmL" if s < 0 else "ArmR", (0.18, 0.5, s * 0.16)):
            m.tube("Bark", [(0.18, 0.5, s * 0.16), (0.36, 0.42, s * 0.34), (0.52, 0.5, s * 0.28)], 0.055, 0.045, 4)
            m.tube("Thorn", curve((0.5, 0.5, s * 0.28), (0.78, 0.6, s * 0.28), (0.74, 0.3, s * 0.12), 3), 0.055, 0.01, 4)


@model
def elf_thornling(m):
    # A leaping, low-slung hunter with a whip tail and mantis blades.
    root_legs(m, 0.62, 0.17, 0.075)
    m.tube("Bark", [(-0.32, 0.72, 0), (0, 0.7, 0), (0.28, 0.9, 0)], 0.1, 0.13, 6, mid=0.19)
    m.tube("Moss", curve((-0.3, 0.72, 0), (-0.56, 0.6, 0), (-0.68, 1.0, 0), 4), 0.09, 0.015, 4)
    seed_head(m, (0.42, 1.02, 0), 0.15)
    # Sail of leaves down the spine.
    for x, y, h, w in ((0.24, 1.06, 0.42, 0.3), (0.02, 0.94, 0.46, 0.34), (-0.2, 0.84, 0.36, 0.28)):
        for s in (-1, 1):
            m.leaf("Team", curve((x, y - 0.08, s * 0.05), (x - 0.02, y + h * 0.7, s * 0.14), (x - 0.34, y + h, s * 0.36), 3), w, 0.03, up=(0.6, 0.6, -s * 0.4))
    for s in (-1, 1):
        with m.node("ArmL" if s < 0 else "ArmR", (0.2, 0.9, s * 0.14)):
            m.tube("Bark", [(0.2, 0.88, s * 0.14), (0.16, 0.68, s * 0.38), (0.42, 0.78, s * 0.44)], 0.065, 0.06)
            m.leaf("Thorn", curve((0.36, 0.76, s * 0.44), (0.76, 1.14, s * 0.5), (0.98, 0.5, s * 0.24), 4), 0.17, 0.035, up=(0, 0.3, 1))


@model
def elf_sylvan_stalker(m):
    # Slim antlered duellist, two crescent blades and a train of leaves.
    root_legs(m, 0.66, 0.13, 0.065)
    m.tube("Bark", [(0, 0.62, 0), (-0.03, 0.8, 0), (0.05, 1.08, 0)], 0.12, 0.15, 6, mid=0.09)
    m.leaf("Moss", curve((0.12, 1.14, 0), (0.22, 0.86, 0), (0.1, 0.42, 0), 3), 0.24, 0.03, up=(1, 0, 0))
    seed_head(m, (0.12, 1.28, 0), 0.13, antlers=0.24)
    for s in (-1, 1):
        m.leaf("Team", curve((0.0, 1.16, s * 0.07), (-0.34, 1.2, s * 0.24), (-0.58, 0.34, s * 0.36), 4), 0.42, 0.03, blunt=0.6)
    m.leaf("Team", curve((-0.02, 1.18, 0), (-0.4, 1.16, 0), (-0.65, 0.22, 0), 4), 0.36, 0.03, blunt=0.6)
    mantle(m, 1.12, 0.18, 0.3, 0.24, x=0.04, lift=0.5, count=1)
    for s in (-1, 1):
        with m.node("ArmL" if s < 0 else "ArmR", (0.02, 1.08, s * 0.18)):
            m.tube("Bark", [(0.02, 1.08, s * 0.16), (0.0, 0.86, s * 0.36), (0.26, 0.84, s * 0.44)], 0.055, 0.05)
            m.tube("DarkBark", [(0.18, 0.84, s * 0.4), (0.34, 0.86, s * 0.48)], 0.035, 0.035, 4)
            m.leaf("Thorn", curve((0.26, 0.84, s * 0.44), (0.7, 0.72, s * 1.0), (0.98, 1.2, s * 0.62), 5), 0.17, 0.025, up=(0, 1, 0))
            m.leaf("Glow", curve((0.3, 0.87, s * 0.47), (0.68, 0.76, s * 0.95), (0.9, 1.1, s * 0.66), 4), 0.06, 0.035, up=(0, 1, 0))


@model
def elf_briar_guardian(m):
    # A walking thicket: thorn-covered shell, fists like knotted clubs.
    root_legs(m, 0.52, 0.22, 0.12)
    m.tube("Bark", [(-0.08, 0.46, 0), (-0.08, 0.8, 0), (0.12, 1.12, 0)], 0.24, 0.22, 7, mid=0.32)
    seed_head(m, (0.36, 1.12, 0), 0.16, mat="DarkBark")
    m.dome("Team", (-0.09, 0.9, 0), 0.47, 0.6, 9, 3, rot=(0, 0, 16))
    for ring, lift, count, size in ((0.4, 0.28, 7, 0.36), (0.2, 0.5, 4, 0.38)):
        for k in range(count):
            a = 2 * pi * (k + 0.5) / count
            x, z = ring * cos(a), ring * sin(a)
            with m.at((-0.09, 0.9, 0), (0, 0, 16)):
                m.rod("Thorn", (x * 0.6, lift * 0.55, z * 0.6), (x * 0.92 + cos(a) * size * 0.3, lift + size * 0.6, z + sin(a) * size * 0.55), 0.08, 0.005, 4)
    for s in (-1, 1):
        with m.node("ArmL" if s < 0 else "ArmR", (0.06, 1.0, s * 0.32)):
            m.tube("Bark", [(0.04, 1.0, s * 0.32), (0.08, 0.66, s * 0.58), (0.38, 0.5, s * 0.5)], 0.12, 0.13, 6)
            m.lathe("DarkBark", (0.24, 0.58, s * 0.52), (0.66, 0.42, s * 0.46), [(0, 0.12), (0.4, 0.22), (0.8, 0.18), (1, 0.06)], 6)
            for a in (-60, 0, 60, 180):
                with m.at((0.48, 0.49, s * 0.49), (a, 0, 0)):
                    m.rod("Thorn", (0, 0.14, 0), (0.08, 0.34, 0), 0.05, 0.005, 4)


@model
def elf_sporeling(m):
    # A toadstool on legs, puffing from a trumpet.
    root_legs(m, 0.44, 0.14, 0.08)
    m.lathe("Thorn", (0, 0.36, 0), (0.02, 0.96, 0), [(0, 0.17), (0.35, 0.24), (1, 0.14)], 7)
    for s in (-1, 1):
        m.box("Glow", (0.2, 0.74, s * 0.09), (0.07, 0.1, 0.07))
    with m.at((0.02, 0.9, 0), (0, 0, -8)):
        m.rod("Glow", (0, 0, 0), (0, 0.06, 0), 0.24, 0.42, 10)
        m.lathe("Team", (0, 0.05, 0), (0, 0.46, 0), [(0, 0.44), (0.15, 0.5), (0.5, 0.42), (0.82, 0.24), (1, 0.05)], 10)
        spots(m, (0, 0, 0), 0.48, 0.13, 5, 0.2)
    with m.node("ArmR", (0.05, 0.62, 0.2)):
        m.tube("Moss", [(-0.2, 0.52, 0.2), (0.08, 0.5, 0.36), (0.42, 0.62, 0.3)], 0.09, 0.07, 6)
        m.lathe("Bark", (0.38, 0.61, 0.31), (0.72, 0.7, 0.28), [(0, 0.07), (0.6, 0.1), (1, 0.19)], 7)
        m.rod("Glow", (0.7, 0.695, 0.282), (0.74, 0.705, 0.278), 0.15, 0.08, 7)
    m.tube("Moss", [(0.02, 0.66, -0.18), (0.12, 0.5, -0.36), (0.32, 0.56, -0.3)], 0.055, 0.045)


@model
def elf_vineweaver(m):
    # A robed caster with four long tendrils arching overhead.
    for k in range(6):
        with turned(m, 60 * k + 30):
            m.leaf("Team" if k % 2 else "Moss", curve((0.08, 0.92, 0), (0.24, 0.6, 0), (0.42, 0.04, 0), 3), 0.36, 0.03, up=(1, 0.3, 0), blunt=0.6)
    m.tube("Bark", [(0, 0.5, 0), (-0.02, 0.86, 0), (0.05, 1.12, 0)], 0.16, 0.13, 6, mid=0.12)
    m.leaf("Team", curve((0.16, 1.06, 0), (-0.06, 1.24, 0), (-0.38, 1.0, 0), 3), 0.62, 0.05, blunt=0.7)
    seed_head(m, (0.12, 1.26, 0), 0.13)
    m.leaf("Team", curve((0.14, 1.34, 0), (-0.04, 1.5, 0), (-0.36, 1.5, 0), 3), 0.24, 0.03)
    for s in (-1, 1):
        with m.node("ArmL" if s < 0 else "ArmR", (-0.04, 1.06, s * 0.12)):
            for reach, wide, high in ((1.08, 0.42, 1.62), (0.6, 0.86, 1.45)):
                end = (reach, 0.92, s * wide)
                m.tube("Moss", curve((-0.08, 1.02, s * 0.1), (reach * 0.2 - 0.2, high * 1.18, s * wide * 1.2), end, 5), 0.05, 0.03, 4)
                bulb(m, (reach, 0.86, s * wide), 0.085, 0.24)
    m.tube("Bark", [(0.04, 1.06, 0.14), (0.16, 0.84, 0.28), (0.34, 0.92, 0.16)], 0.045, 0.04)
    m.tube("Bark", [(0.04, 1.06, -0.14), (0.16, 0.84, -0.28), (0.34, 0.92, -0.16)], 0.045, 0.04)


@model
def elf_bloomcaster(m):
    # Carries a sunflower-sized blossom that fires from its heart.
    root_legs(m, 0.56, 0.17, 0.09)
    m.tube("Bark", [(-0.04, 0.5, 0), (-0.08, 0.8, 0), (-0.02, 1.0, 0)], 0.17, 0.17, 6, mid=0.2)
    m.tube("Moss", curve((-0.1, 0.62, 0), (-0.5, 0.9, 0), (-0.06, 1.12, 0), 4), 0.1, 0.12, 6)
    for s in (-1, 1):
        m.leaf("Moss", curve((-0.12, 0.72, s * 0.1), (-0.4, 0.9, s * 0.3), (-0.62, 0.5, s * 0.44), 3), 0.28, 0.03)
    with m.node("Turret", (-0.02, 1.06, 0)):
        with m.at((-0.02, 1.06, 0), (0, 0, -58)):
            flower(m, 0.58, 7, 0.34, 0.44)
            flower(m, 0.36, 6, 0.75, 0.3, "Thorn", offset=20)
            m.lathe("DarkBark", (0, -0.12, 0), (0, 0.14, 0), [(0, 0.12), (0.5, 0.24), (1, 0.22)], 8)
            m.dome("Glow", (0, 0.13, 0), 0.19, 0.22, 8, 2)
    for s in (-1, 1):
        m.tube("Bark", [(0, 0.88, s * 0.16), (0.1, 0.62, s * 0.38), (0.34, 0.6, s * 0.3)], 0.06, 0.05)


@model
def elf_rootbound(m):
    # A living stump dragging a skirt of roots, with two rooting fists.
    for s, name in ((-1, "LegL"), (1, "LegR")):
        with m.node(name, (0, 0.7, s * 0.26)):
            for a, r in ((38, 0.74), (90, 0.66), (142, 0.78)):
                with turned(m, s * a):
                    m.tube("Bark", [(0.16, 0.74, 0), (0.46, 0.6, 0.06), (r * 0.82, 0.14, 0), (r + 0.06, 0.02, -0.05)], 0.15, 0.04, 5)
    m.lathe("Bark", (0, 0.5, 0), (0.08, 1.5, 0), [(0, 0.36), (0.3, 0.42), (0.7, 0.4), (1, 0.46)], 8)
    m.lathe("DarkBark", (0.08, 1.46, 0), (0.09, 1.56, 0), [(0, 0.4), (1, 0.34)], 8)
    # Broken crown of splinters with leaves pushing through.
    for k in range(6):
        with turned(m, k * 60 + 30, (0.08, 0, 0)):
            m.rod("Bark", (0.36, 1.4, 0), (0.5, 1.84 - 0.12 * (k % 2), 0), 0.13, 0.02, 4)
            m.leaf("Team", curve((0.14, 1.5, 0), (0.42, 1.92, 0), (0.78, 1.62, 0), 4), 0.46, 0.04)
    bulb(m, (0.08, 1.68, 0), 0.2, 0.46)
    for s in (-1, 1):
        m.box("Glow", (0.44, 1.18, s * 0.17), (0.12, 0.1, 0.18), rot=(s * 24, 0, 0))
        with m.node("ArmL" if s < 0 else "ArmR", (0.06, 1.3, s * 0.4)):
            m.tube("Bark", [(0.04, 1.3, s * 0.36), (0.12, 1.0, s * 0.8), (0.52, 0.62, s * 0.74)], 0.17, 0.22, 6)
            for dz, dx in ((-0.16, 0.36), (0.0, 0.44), (0.16, 0.34)):
                m.tube("DarkBark", [(0.5, 0.64, s * 0.74 + dz * 0.6), (0.5 + dx * 0.8, 0.52, s * 0.74 + dz * 1.4), (0.5 + dx, 0.1, s * 0.74 + dz)], 0.09, 0.02, 4)


@model
def elf_ironbark(m):
    # A tree in armour of its own bark, a door-sized plate on each arm.
    root_legs(m, 0.74, 0.28, 0.17, toes=3)
    m.tube("Bark", [(0, 0.66, 0), (-0.04, 1.05, 0), (0.06, 1.5, 0)], 0.3, 0.38, 7, mid=0.32)
    for y, w in ((1.36, 0.62), (1.1, 0.52), (0.86, 0.42)):
        m.leaf("DarkBark", curve((0.36, y + 0.14, 0), (0.48, y - 0.02, 0), (0.36, y - 0.2, 0), 2), w, 0.06, up=(1, 0, 0), blunt=0.8)
    seed_head(m, (0.3, 1.66, 0), 0.19, mat="DarkBark")
    # Shoulder shells and a swept crest.
    for s in (-1, 1):
        m.leaf("Team", curve((0.34, 1.5, s * 0.36), (0.04, 1.98, s * 0.56), (-0.52, 1.56, s * 0.6), 4), 0.68, 0.09, up=(0, 1, s * 0.55), blunt=0.7)
        m.leaf("Team", curve((0.1, 1.72, s * 0.08), (-0.2, 2.06, s * 0.12), (-0.62, 1.9, s * 0.2), 3), 0.3, 0.05)
    for s in (-1, 1):
        with m.node("ArmL" if s < 0 else "ArmR", (0.02, 1.4, s * 0.44)):
            m.tube("Bark", [(0.02, 1.4, s * 0.44), (0.06, 1.0, s * 0.72), (0.42, 0.9, s * 0.6)], 0.15, 0.15, 6)
            face = [(-0.3, -0.56), (0.02, -0.82), (0.32, -0.5), (0.4, 0.2), (0.24, 0.62), (-0.08, 0.74), (-0.34, 0.5), (-0.4, 0.0)]
            with m.at((0.6, 0.98, s * 0.56), (0, -s * 14, 4)):
                m.slab("DarkBark", [(x * -s, y) for x, y in face], 0.14, rot=(0, 90, 0))
                m.slab("Team", [(x * -s * 0.8, y * 0.8) for x, y in face], 0.12, c=(0.1, 0, 0), rot=(0, 90, 0), taper=0.7)
                m.tube("Glow", [(0.17, 0.42, 0), (0.18, 0.1, 0.06), (0.17, -0.42, 0)], 0.03, 0.02, 4)


@model
def elf_carnivora(m):
    # A flytrap that learned to walk: nearly all jaw.
    for s, name in ((-1, "LegL"), (1, "LegR")):
        with m.node(name, (0, 0.7, s * 0.22)):
            for a, r in ((42, 0.66), (136, 0.72)):
                with turned(m, s * a):
                    m.tube("Bark", [(0.08, 0.7, 0), (0.44, 0.86, 0), (r, 0.3, 0), (r * 1.02, 0.01, 0)], 0.13, 0.05, 5)
    m.tube("Moss", [(-0.34, 0.62, 0), (0, 0.66, 0), (0.0, 1.0, 0)], 0.16, 0.22, 7, mid=0.3)
    m.tube("Moss", curve((-0.3, 0.62, 0), (-0.8, 0.5, 0), (-0.84, 1.16, 0), 4), 0.12, 0.03, 5)
    m.leaf("Team", curve((-0.8, 0.98, 0), (-0.9, 1.36, 0), (-0.7, 1.7, 0), 3), 0.34, 0.03, up=(1, 0, 0))
    with m.node("Turret", (-0.1, 1.08, 0)):
        # Two cupped lobes hinged at the back.
        for pitch, roll in ((40, 0), (-14, 180)):
            with m.at((-0.22, 1.18, 0), (roll, 0, pitch)):
                m.loft("Team", [[(x, y0, -w), (x, y1, -w * 0.62), (x, y1, w * 0.62), (x, y0, w)]
                                for x, w, y0, y1 in ((-0.1, 0.2, 0.0, 0.16), (0.2, 0.48, 0.02, 0.34), (0.62, 0.56, 0.04, 0.38), (0.96, 0.4, 0.04, 0.26), (1.12, 0.16, 0.04, 0.1))])
                m.loft("Glow", [[(x, -0.02, -w), (x, 0.06, -w), (x, 0.06, w), (x, -0.02, w)]
                                for x, w in ((0.0, 0.16), (0.3, 0.4), (0.62, 0.44), (0.98, 0.24))])
                for x, w in ((0.3, 0.5), (0.6, 0.55), (0.88, 0.44)):
                    for s in (-1, 1):
                        m.rod("Thorn", (x, 0.08, s * w * 0.95), (x + 0.12, -0.3, s * w * 1.02), 0.055, 0.005, 4)
                for z in (-0.12, 0.12):
                    m.rod("Thorn", (1.06, 0.08, z), (1.2, -0.26, z), 0.055, 0.005, 4)


def canopy(m, c, r, tufts=6, rise=0.55):
    """A crown: rounded clumps of foliage with broad leaves drooping round the rim."""
    x, y, z = c
    with m.at(c):
        for k in range(tufts):
            with turned(m, 360 * k / tufts):
                m.leaf("Team", curve((r * 0.3, r * 0.2, 0), (r * 0.8, r * rise, 0), (r, -r * 0.22, 0), 4), r * 0.95, r * 0.06, blunt=0.7)
        m.lathe("Moss", (0, -r * 0.2, 0), (0, r * 0.2, 0), [(0, r * 0.3), (0.6, r * 0.72), (1, r * 0.66)], 9)
        m.dome("Team", (0, r * 0.12, 0), r * 0.7, r * 0.66, 9, 3)
        for k in range(3):
            with turned(m, 120 * k + 40):
                m.dome("Team", (r * 0.42, r * 0.22, 0), r * 0.42, r * 0.36, 7, 2, rot=(0, 0, -28))


@model
def elf_treant_colossus(m):
    root_legs(m, 1.5, 0.46, 0.26, toes=3)
    m.tube("Bark", [(0, 1.3, 0), (-0.08, 1.9, 0), (0.12, 2.7, 0)], 0.5, 0.56, 8, mid=0.52)
    # Bark ridges, a hollow glowing chest and a craggy face.
    for s in (-1, 1):
        m.tube("DarkBark", [(0.4, 1.4, s * 0.24), (0.56, 1.95, s * 0.34), (0.56, 2.5, s * 0.22)], 0.09, 0.09, 5)
        m.box("Glow", (0.68, 2.68, s * 0.22), (0.12, 0.14, 0.24), rot=(s * 26, 0, 0))
    bulb(m, (0.42, 1.95, 0), 0.23, 0.7)
    m.tube("DarkBark", curve((0.6, 2.56, -0.4), (0.86, 2.9, 0), (0.6, 2.56, 0.4), 4), 0.1, 0.1, 5, up=(0, 1, 0))
    m.rod("Bark", (0.62, 2.6, 0), (0.84, 2.3, 0), 0.13, 0.05, 5)
    canopy(m, (-0.05, 3.1, 0), 1.05, 7, 0.62)
    m.tube("Bark", [(-0.1, 2.6, 0), (-0.14, 3.0, 0), (-0.06, 3.4, 0)], 0.44, 0.2, 6)
    for s in (-1, 1):
        m.leaf("Team", curve((0.2, 2.6, s * 0.5), (0.0, 2.95, s * 0.95), (-0.35, 2.3, s * 1.3), 4), 0.62, 0.06)
        with m.node("ArmL" if s < 0 else "ArmR", (0.05, 2.5, s * 0.62)):
            m.tube("Bark", [(0.05, 2.5, s * 0.55), (0.0, 1.9, s * 1.12), (0.4, 1.35, s * 1.16), (0.78, 1.0, s * 1.02)], 0.24, 0.34, 7)
            for dz, dx in ((-0.24, 0.3), (0.0, 0.42), (0.24, 0.3)):
                m.tube("DarkBark", [(0.76, 1.0, s * 1.02 + dz * 0.7), (0.78 + dx, 0.86, s * 1.02 + dz * 1.3), (0.84 + dx, 0.42, s * 1.02 + dz)], 0.13, 0.03, 5)
            m.leaf("Moss", curve((0.0, 2.0, s * 1.2), (-0.1, 1.9, s * 1.5), (-0.4, 1.5, s * 1.5), 3), 0.34, 0.04)


@model
def elf_spore_titan(m):
    # A lumbering grove of fungus: four trunk legs, a cap for a roof, a trumpet for a gun.
    for s, name in ((-1, "LegL"), (1, "LegR")):
        with m.node(name, (0, 1.4, s * 0.5)):
            for x in (-0.5, 0.5):
                m.tube("Bark", [(x * 0.7, 1.5, s * 0.4), (x * 1.5, 1.2, s * 0.86), (x * 1.45, 0.4, s * 0.86), (x * 1.6, 0.02, s * 0.92)], 0.26, 0.24, 6)
                for o in (-0.14, 0.14):
                    m.rod("DarkBark", (x * 1.6, 0.14, s * 0.92 + o * 0.5), (x * 1.6 + 0.4, 0.01, s * 0.92 + o * 1.6), 0.12, 0.02, 4)
    m.tube("Bark", [(-0.85, 1.5, 0), (0, 1.62, 0), (0.75, 1.72, 0)], 0.36, 0.42, 8, mid=0.66)
    seed_head(m, (1.02, 1.66, 0), 0.3, mat="DarkBark")
    # Fungus colony along the back.
    m.lathe("Thorn", (-0.15, 1.9, 0), (-0.22, 2.75, 0), [(0, 0.5), (0.5, 0.34), (1, 0.4)], 8)
    m.rod("Glow", (-0.22, 2.7, 0), (-0.22, 2.82, 0), 0.7, 1.08, 11)
    m.lathe("Team", (-0.22, 2.8, 0), (-0.22, 3.62, 0), [(0, 1.1), (0.16, 1.2), (0.5, 0.98), (0.82, 0.55), (1, 0.12)], 11)
    spots(m, (-0.22, 2.72, 0), 1.18, 0.05, 6, 0.17)
    for x, z, r, h, t in ((-0.95, 0.42, 0.4, 0.55, 22), (-0.95, -0.4, 0.34, 0.75, -20), (-0.3, 0.72, 0.34, 0.5, 40), (-0.2, -0.72, 0.38, 0.45, -42)):
        mushroom(m, (x * 0.85, 1.72, z), r, h, "Team", (t, 0, 18 if x < -0.5 else 0), 7)
    with m.node("Turret", (0.45, 2.15, 0)):
        m.tube("Moss", [(0.15, 1.95, 0), (0.6, 2.42, 0), (1.15, 2.4, 0)], 0.3, 0.24, 7)
        m.lathe("Team", (1.1, 2.4, 0), (1.72, 2.5, 0), [(0, 0.24), (0.55, 0.32), (1, 0.6)], 9)
        m.rod("Glow", (1.69, 2.495, 0), (1.77, 2.508, 0), 0.5, 0.2, 9)


# -- buildings -------------------------------------------------------------

@model
def elf_elderheart(m):
    mound(m, 1.75, 0.26, 10, 1.88, 0.3, thick=0.24)
    # Three trunks wound round a glowing heart.
    for k in range(3):
        with turned(m, k * 120 + 60):
            m.tube("Bark", [(1.15, 0.05, 0.25), (0.98, 0.7, -0.1), (0.72, 1.4, -0.4), (0.3, 2.1, -0.3), (0.3, 2.7, 0.1)], 0.46, 0.26, 7)
            m.tube("DarkBark", [(1.3, 0.1, -0.5), (0.95, 0.8, -0.62), (0.55, 1.6, -0.62), (0.3, 2.3, -0.1)], 0.2, 0.1, 5)
    m.lathe("Glow", (0, 0.3, 0), (0, 2.1, 0), [(0, 0.3), (0.35, 0.66), (0.65, 0.55), (1, 0.2)], 9)
    # Crown: broad outer leaves, upright inner ones, a last bud.
    with m.at((0, 2.45, 0)):
        for k in range(8):
            with turned(m, k * 45):
                m.leaf("Team", curve((0.2, 0.2, 0), (1.1, 1.05, 0), (1.72, -0.25, 0), 5), 1.12, 0.07, blunt=0.4)
        for k in range(6):
            with turned(m, k * 60 + 30):
                m.leaf("Team", curve((0.12, 0.4, 0), (0.7, 0.8, 0), (0.9, 1.35, 0), 4), 0.62, 0.05, up=(-1, 0.4, 0), blunt=0.5)
        bulb(m, (0, 1.05, 0), 0.32, 0.95)
    # Young shoots at the roots.
    for a, h in ((25, 0.7), (150, 0.85), (265, 0.6)):
        with turned(m, a, (0, 0.1, 0)):
            m.tube("Moss", curve((1.35, 0, 0), (1.35, h, 0), (1.6, h, 0), 3), 0.07, 0.04, 4)
            bulb(m, (1.6, h - 0.02, 0), 0.13, 0.3)


@model
def elf_nectar_well(m):
    # Roots ring an open pool so the deposit still shows.
    for k in range(9):
        with turned(m, k * 40):
            m.tube("Bark", [(1.15, 0.02, -0.6), (1.06, 0.26, -0.1), (1.08, 0.22, 0.3), (1.15, 0.02, 0.58)], 0.09, 0.09, 5, mid=0.22)
    m.rod("Glow", (0, 0.0, 0), (0, 0.1, 0), 0.98, n=12)
    m.lathe("DarkBark", (0, 0.05, 0), (0, 0.24, 0), [(0, 0.5), (1, 0.3)], 8)
    # Straws dipping into the pool, feeding a great pitcher.
    for k in range(5):
        with turned(m, k * 72 + 36):
            m.tube("Moss", curve((0.92, 0.06, 0), (0.98, 1.5, 0), (0.24, 1.16, 0), 5), 0.07, 0.1, 5)
    m.lathe("Team", (0, 0.2, 0), (0, 1.9, 0), [(0, 0.2), (0.3, 0.48), (0.6, 0.5), (0.85, 0.36), (1, 0.62)], 10)
    m.rod("Glow", (0, 1.86, 0), (0, 1.94, 0), 0.5, 0.42, 10)
    m.tube("Bark", curve((-0.44, 1.7, 0), (-0.75, 2.1, 0), (-0.5, 2.35, 0), 3), 0.12, 0.08, 5)
    m.leaf("Team", curve((-0.56, 2.25, 0), (0.0, 2.95, 0), (0.62, 2.45, 0), 4), 1.0, 0.06, blunt=0.6)
    for k in range(4):
        with turned(m, k * 90 + 45):
            m.leaf("Team", curve((1.0, 0.24, 0), (1.12, 0.8, 0), (1.34, 0.62, 0), 3), 0.5, 0.04)


@model
def elf_thorn_sanctuary(m):
    mound(m, 1.36, 0.14, 7, 1.38, 1.2)
    m.rod("Moss", (0, 0.12, 0), (0, 0.2, 0), 0.8, 0.74, 10)
    # A cage of enormous thorns, open at the front.
    for k in range(7):
        with turned(m, 60 + k * 40):
            tall = 2.5 if k % 2 == 0 else 2.05
            m.tube("Thorn" if k % 2 == 0 else "Bark", curve((1.12, 0.05, 0), (1.5 if k % 2 else 1.42, tall * 0.8, 0), (0.3, tall, 0.1), 5), 0.21, 0.015, 5)
            m.leaf("Team", curve((1.02, 0.5, 0), (1.34, 1.5, 0), (0.5, 2.0, 0), 4), 0.8 if k % 2 else 0.95, 0.05, up=(1, 0.2, 0), blunt=0.6)
    # Entrance tusks.
    for s in (-1, 1):
        m.tube("Thorn", curve((0.85, 0.05, s * 0.72), (1.42, 0.7, s * 0.9), (1.2, 1.5, s * 0.25), 4), 0.17, 0.01, 5)
        m.leaf("Team", curve((0.8, 0.2, s * 0.95), (1.1, 0.7, s * 1.25), (0.8, 0.95, s * 1.34), 3), 0.5, 0.04)
    # Crossed thorn blades on the altar.
    m.lathe("DarkBark", (0, 0.18, 0), (0, 0.6, 0), [(0, 0.38), (0.5, 0.24), (1, 0.34)], 7)
    for s in (-1, 1):
        m.leaf("Glow", curve((0, 0.62, -s * 0.34), (0, 1.1, s * 0.1), (0, 1.65, s * 0.3), 4), 0.2, 0.04, up=(1, 0, 0))


@model
def elf_spore_enclave(m):
    mound(m, 1.36, 0.14, 7, 1.38, 2.1)
    for x, z, r, h, n in ((-0.4, -0.3, 0.92, 1.75, 11), (0.55, 0.62, 0.66, 1.05, 9), (0.62, -0.72, 0.52, 0.72, 9), (-0.7, 0.86, 0.46, 0.6, 8)):
        mushroom(m, (x, 0.08, z), r, h, n=n)
        spots(m, (x, 0.08, z), r, h, 5, 0.17)
    # Puffballs and a firing trumpet at the front.
    for x, z, r in ((1.12, 0.0, 0.17), (0.98, -0.2, 0.12), (0.05, 1.18, 0.16), (-1.15, 0.2, 0.17)):
        bulb(m, (x, r + 0.1, z), r, r * 2.1)
    m.tube("Moss", [(0.1, 0.15, 0.05), (0.42, 0.6, 0.02), (0.8, 0.62, 0.0)], 0.15, 0.1, 6)
    m.lathe("Bark", (0.76, 0.62, 0), (1.2, 0.72, 0), [(0, 0.1), (0.6, 0.15), (1, 0.28)], 8)
    m.rod("Glow", (1.18, 0.715, 0), (1.22, 0.725, 0), 0.22, 0.1, 8)


@model
def elf_genesis_bloom(m):
    mound(m, 1.3, 0.14, 8, 1.38, 0.7)
    with m.at((0, 0.3, 0)):
        flower(m, 1.36, 8, 0.26, 0.98, "Moss", offset=22.5)
        flower(m, 1.26, 8, 0.52, 0.86)
    with m.at((0, 0.42, 0)):
        flower(m, 0.92, 7, 1.0, 0.68)
    # The seed at its heart, held by stamens.
    m.lathe("DarkBark", (0, 0.2, 0), (0, 0.62, 0), [(0, 0.5), (1, 0.32)], 8)
    m.lathe("Glow", (0, 0.6, 0), (0, 1.75, 0), [(0, 0.2), (0.3, 0.42), (0.6, 0.36), (1, 0.03)], 9)
    for k in range(6):
        with turned(m, k * 60):
            m.tube("Thorn", curve((0.3, 0.55, 0), (0.62, 1.2, 0), (0.46, 1.75 + 0.2 * (k % 2), 0), 4), 0.045, 0.025, 4)
            bulb(m, (0.46, 1.8 + 0.2 * (k % 2), 0), 0.1, 0.2, n=5)


def bud_spire(m, c, r, h):
    """A tall closed bud wrapped in leaves, coming to a fine point."""
    x, y, z = c
    m.lathe("Bark", (x, y, z), (x, y + h * 0.5, z), [(0, r), (0.5, r * 0.75), (1, r * 0.95)], 7)
    m.lathe("Glow", (x, y + h * 0.42, z), (x, y + h * 0.8, z), [(0, r * 0.7), (0.5, r * 0.78), (1, r * 0.2)], 7)
    for k in range(5):
        with turned(m, k * 72 + 36, c):
            m.leaf("Team", curve((r * 0.8, h * 0.34, 0), (r * 1.75, h * 0.62, 0), (0.0, h, 0), 5), r * 1.15, 0.05, up=(1, 0, 0), blunt=0.6)


@model
def elf_briar_cathedral(m):
    mound(m, 1.36, 0.16, 8, 1.38, 0.2)
    bud_spire(m, (-0.45, 0.1, 0), 0.52, 3.3)
    for s in (-1, 1):
        bud_spire(m, (0.3, 0.1, s * 0.86), 0.32, 2.1)
        bud_spire(m, (-0.95, 0.1, s * 0.95), 0.26, 1.5)
        # Flying buttresses.
        m.tube("Bark", curve((0.3, 0.9, s * 0.8), (0.1, 1.75, s * 0.5), (-0.3, 1.6, s * 0.2), 4), 0.12, 0.1, 5)
        # Pointed gateway.
        m.tube("Bark", curve((1.05, 0.05, s * 0.5), (1.16, 0.95, s * 0.52), (0.95, 1.5, 0), 5), 0.17, 0.1, 6)
        for y, z in ((0.45, 0.62), (0.9, 0.5)):
            m.rod("Thorn", (1.08, y, s * z), (1.24, y + 0.2, s * (z + 0.3)), 0.07, 0.005, 4)
    m.lathe("Bark", (0.35, 0.1, 0), (0.2, 1.35, 0), [(0, 0.62), (0.5, 0.56), (1, 0.3)], 8)
    m.leaf("Glow", curve((0.98, 0.15, 0), (1.0, 0.7, 0), (0.86, 1.25, 0), 3), 0.56, 0.05, up=(1, 0, 0), blunt=0.9)
    m.leaf("Team", curve((1.06, 1.36, 0), (0.6, 1.78, 0), (-0.05, 1.55, 0), 4), 0.95, 0.06, blunt=0.5)


@model
def elf_colossus_grove(m):
    mound(m, 1.75, 0.2, 10, 1.88, 1.5, thick=0.2)
    m.rod("Moss", (0.3, 0.16, 0), (0.3, 0.26, 0), 1.0, 0.9, 11)
    # Two old trees leaning together over a cocoon.
    for s in (-1, 1):
        m.tube("Bark", [(-0.5, 0.05, s * 1.32), (-0.35, 1.0, s * 1.3), (-0.15, 1.9, s * 1.0), (0.0, 2.55, s * 0.4)], 0.46, 0.2, 7)
        m.tube("DarkBark", [(-0.25, 1.4, s * 1.25), (0.3, 1.95, s * 1.42), (0.6, 2.1, s * 1.3)], 0.16, 0.1, 5)
        with m.at((-0.2, 2.35, s * 1.0)):
            for k in range(6):
                with turned(m, k * 60 + 30):
                    m.leaf("Team", curve((0.05, 0.1, 0), (0.55, 0.62, 0), (0.82, -0.12, 0), 4), 0.72, 0.05, blunt=0.5)
        with m.at((0.68, 2.05, s * 1.24)):
            flower(m, 0.56, 5, 0.2, 0.55)
            bulb(m, (0, 0.08, 0), 0.14, 0.32)
    m.tube("Bark", curve((-1.3, 0.1, 0), (-1.5, 2.4, 0), (-0.1, 2.75, 0), 5), 0.4, 0.16, 7)
    canopy(m, (-0.55, 2.85, 0), 0.92, 6, 0.6)
    # The colossus growing inside.
    m.tube("Moss", [(0.2, 2.6, 0), (0.28, 2.2, 0)], 0.1, 0.16, 5)
    m.lathe("Glow", (0.3, 0.45, 0), (0.28, 2.3, 0), [(0, 0.18), (0.3, 0.55), (0.62, 0.48), (1, 0.12)], 9)
    for k in range(5):
        with turned(m, k * 72, (0.3, 0, 0)):
            m.tube("Bark", curve((0.8, 0.12, 0), (0.86, 1.2, 0), (0.18, 2.05, 0), 5), 0.13, 0.05, 5)
    for s in (-1, 1):
        m.tube("Thorn", curve((1.5, 0.05, s * 0.8), (1.95, 0.8, s * 0.95), (1.5, 1.45, s * 0.6), 4), 0.16, 0.01, 5)


@model
def elf_thornspire(m):
    mound(m, 0.84, 0.14, 6, 0.86, 0.4, thick=0.12)
    for k in range(3):
        with turned(m, k * 120):
            m.tube("Bark", [(0.52, 0.02, 0.1), (0.38, 0.6, -0.2), (0.12, 1.2, -0.16), (0.08, 1.6, 0.05)], 0.2, 0.12, 6)
        with turned(m, k * 120 + 60):
            m.leaf("Team", curve((0.3, 0.15, 0), (0.56, 0.95, 0), (0.85, 0.7, 0), 4), 0.72, 0.05, blunt=0.6)
    with m.node("Turret", (0, 1.6, 0)):
        # A bud pulled back round one enormous spine.
        m.lathe("DarkBark", (-0.42, 1.72, 0), (0.42, 1.72, 0), [(0, 0.1), (0.35, 0.32), (0.75, 0.28), (1, 0.16)], 7)
        m.lathe("Thorn", (0.3, 1.72, 0), (1.32, 1.72, 0), [(0, 0.16), (0.3, 0.13), (1, 0.005)], 5)
        m.rod("Glow", (0.36, 1.72, 0), (0.44, 1.72, 0), 0.2, 0.17, 7)
        for a in (90, 162, 234, 306, 18):
            with m.at((0, 1.72, 0), (a, 0, 0)):
                m.leaf("Team", curve((0.42, 0.14, 0), (0.05, 0.6, 0), (-0.7, 0.52, 0), 4), 0.46, 0.04, blunt=0.6)


@model
def elf_sporewatch(m):
    mound(m, 0.84, 0.14, 6, 0.86, 1.1, thick=0.12)
    m.tube("Bark", [(0.05, 0.05, 0.1), (-0.12, 0.5, 0), (0, 1.1, 0)], 0.34, 0.24, 7, mid=0.2)
    for k in range(4):
        with turned(m, k * 90 + 45):
            m.leaf("Team", curve((0.14, 0.4, 0), (0.55, 0.85, 0), (0.86, 0.35, 0), 4), 0.56, 0.04)
    with m.node("Turret", (0, 1.1, 0)):
        m.dome("Moss", (0, 1.0, 0), 0.34, 0.3, 7, 2)
        # Three spore trumpets craning at the sky.
        for yaw, lean, reach in ((0, 38, 1.25), (118, 30, 1.0), (-118, 30, 1.0)):
            with m.at((0, 1.12, 0), (0, yaw, 0)):
                with m.at((0, 0, 0), (0, 0, -lean)):
                    m.tube("Moss", [(0, 0, 0), (0.06, reach * 0.35, 0), (0, reach * 0.62, 0)], 0.13, 0.1, 6)
                    m.lathe("Team", (0, reach * 0.55, 0), (0, reach, 0), [(0, 0.12), (0.5, 0.2), (1, 0.4)], 9)
                    m.rod("Glow", (0, reach - 0.02, 0), (0, reach + 0.03, 0), 0.32, 0.14, 9)
                    m.rod("Thorn", (0, reach, 0), (0, reach + 0.26, 0), 0.06, 0.005, 4)


@model
def elf_lifebloom(m):
    for k in range(4):
        with turned(m, k * 90 + 20):
            m.tube("Bark", [(0.05, 0.12, 0), (0.18, 0.08, 0.03), (0.3, 0.01, 0)], 0.05, 0.015, 4)
    m.tube("Moss", curve((0, 0.05, 0), (-0.14, 0.4, 0), (0.0, 0.62, 0), 4), 0.06, 0.04, 5)
    for k in range(4):
        with turned(m, k * 90 + 45):
            m.leaf("Team", curve((0.03, 0.2, 0), (0.22, 0.52, 0), (0.4, 0.26, 0), 4), 0.27, 0.025)
    with m.at((0, 0.58, 0)):
        flower(m, 0.24, 5, 0.9, 0.24)
    bulb(m, (0, 0.8, 0), 0.15, 0.42)
