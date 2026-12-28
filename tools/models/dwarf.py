"""Dwarves: squat, square and riveted. Iron and stone blocks, bronze trim, runes lit from the forge."""
from .meshkit import race

MATERIALS = {
    "Team": ("#ffffff", 0.0, 0.6, 0),
    "Iron": ("#4c515b", 0.2, 0.6, 0),
    "Bronze": ("#b06a38", 0.25, 0.5, 0),
    "Stone": ("#98907f", 0.0, 0.95, 0),
    "Rune": ("#ffb52e", 0.0, 0.4, 0.9),
    "Beard": ("#a83f1c", 0.0, 0.95, 0),
}
model = race(MATERIALS)

# Invented marks, each a few bars of (x, y, width, length, turn) in a unit square.
# Keep them invented: several real runes carry political baggage.
GLYPHS = (
    ((-0.2, 0.2, 0.13, 0.66, 45), (0.2, 0.2, 0.13, 0.66, -45), (-0.2, -0.2, 0.13, 0.66, -45), (0.2, -0.2, 0.13, 0.66, 45)),
    ((0, 0.38, 0.14, 0.95, 90), (-0.19, -0.06, 0.14, 0.86, -28), (0.19, -0.06, 0.14, 0.86, 28)),
    ((-0.22, 0.17, 0.14, 0.58, 45), (-0.22, -0.17, 0.14, 0.58, -45), (0.2, 0.17, 0.14, 0.58, 45), (0.2, -0.17, 0.14, 0.58, -45)),
    ((0, 0.36, 0.14, 0.86, 90), (0, -0.36, 0.14, 0.86, 90), (0, 0, 0.26, 0.3, 45)),
)


# -- shared parts ----------------------------------------------------------

def rune(m, c, size, kind=0, rot=(0, 0, 0), depth=0.03):
    """A glowing glyph lying on a surface that faces +Y before `rot`."""
    with m.at(c, rot):
        for x, z, w, h, turn in GLYPHS[kind % len(GLYPHS)]:
            m.box("Rune", (z * -size, 0, x * size), (h * size, depth, w * size), rot=(0, turn, 0))


def rivets(m, y, half_x, half_z, size=0.06, mat="Bronze"):
    for x in (-1, 1):
        for z in (-1, 1):
            m.box(mat, (x * half_x, y, z * half_z), (size,) * 3, top=(0.6, 0.6))


def gear(m, c, r, thick, mat="Bronze", teeth=8, rot=(0, 0, 0), hub="Iron"):
    """A cogwheel lying flat before `rot`."""
    with m.at(c, rot):
        m.rod(mat, (0, -thick / 2, 0), (0, thick / 2, 0), r * 0.82, n=teeth)
        m.rod(hub, (0, -thick * 0.7, 0), (0, thick * 0.7, 0), r * 0.38, n=6)
        for k in range(teeth):
            with m.at((0, 0, 0), (0, 360 * k / teeth, 0)):
                m.box(mat, (r * 0.86, 0, 0), (r * 0.3, thick, r * 0.34), top=(1, 0.9))


def crenels(m, y, half_x, half_z, size, mat="Stone", per_side=3):
    for i in range(per_side):
        o = (2 * i / (per_side - 1) - 1)
        for s in (-1, 1):
            m.box(mat, (o * half_x, y, s * half_z), (size, size, size * 0.8), top=(0.9, 0.9))
            if 0 < i < per_side - 1:
                m.box(mat, (s * half_x, y, o * half_z), (size * 0.8, size, size), top=(0.9, 0.9))


def stumps(m, hip, spread, w, boot="Iron", shin="Bronze"):
    """Short legs in boots like anvils."""
    for s, name in ((-1, "LegL"), (1, "LegR")):
        with m.node(name, (0, hip, s * spread)):
            z = s * spread
            m.box("Iron", (0, hip * 0.72, z), (w, hip * 0.6, w * 0.95))
            m.box(shin, (0.01, hip * 0.5, z), (w * 1.12, hip * 0.22, w * 1.08))
            m.plate(boot, (w * 0.18, hip * 0.19, z * 1.04), (w * 1.6, hip * 0.38, w * 1.2), w * 0.14, top=(0.85, 0.92))


def barrel_chest(m, y, h, d, w, mat="Iron", belt="Bronze"):
    """A torso as wide as it is tall, with a great buckled belt."""
    m.plate(mat, (0, y + h * 0.55, 0), (d, h * 0.9, w), d * 0.16, top=(0.96, 1.08))
    m.box(belt, (0, y + h * 0.14, 0), (d * 1.08, h * 0.2, w * 1.04))
    m.box("Rune", (d * 0.55, y + h * 0.14, 0), (0.04, h * 0.14, w * 0.2))


def slabs(m, y, z, size, tilt=10, x=0.0, sides=(-1, 1), kind=0, mat="Team"):
    """Square shoulder blocks with a rune on top."""
    sx, sy, sz = size
    for s in sides:
        with m.at((x, y, s * z), (s * tilt, 0, 0)):
            m.plate(mat, (0, 0, 0), size, min(size) * 0.18, top=(0.9, 0.88))
            m.box("Bronze", (0, -sy * 0.42, 0), (sx * 1.08, sy * 0.24, sz * 1.08))
            rune(m, (0, sy * 0.5, 0), min(sx, sz) * 0.62, kind + (s > 0))


def beard(m, c, w, h, braids=True):
    x, y, z = c
    m.loft("Beard", [[(x - 0.05, y, z - w / 2), (x + 0.07, y, z - w * 0.42), (x + 0.07, y, z + w * 0.42), (x - 0.05, y, z + w / 2)],
                     [(x - 0.02, y - h * 0.5, z - w * 0.42), (x + 0.15, y - h * 0.45, z - w * 0.34), (x + 0.15, y - h * 0.45, z + w * 0.34), (x - 0.02, y - h * 0.5, z + w * 0.42)],
                     [(x + 0.02, y - h, z - w * 0.12), (x + 0.12, y - h, z - w * 0.1), (x + 0.12, y - h, z + w * 0.1), (x + 0.02, y - h, z + w * 0.12)]])
    if braids:
        m.box("Bronze", (x + 0.07, y - h * 0.86, z), (0.13, h * 0.12, w * 0.36))


def helm(m, c, r, mat="Team", brim="Bronze", eyes="Rune"):
    """A bucket helm with brow band and nose guard."""
    x, y, z = c
    m.plate(mat, (x, y + r * 0.42, z), (r * 1.9, r * 1.1, r * 1.9), r * 0.36, top=(0.86, 0.86))
    m.box(brim, (x, y - r * 0.1, z), (r * 2.05, r * 0.28, r * 2.05))
    m.box("Iron", (x, y - r * 0.5, z), (r * 1.6, r * 0.65, r * 1.6))
    m.box(brim, (x + r * 0.98, y - r * 0.36, z), (r * 0.18, r * 0.6, r * 0.28))
    for s in (-1, 1):
        m.box(eyes, (x + r * 0.82, y - r * 0.38, z + s * r * 0.45), (r * 0.16, r * 0.2, r * 0.42))


def fist_arm(m, shoulder, elbow, hand, r, cuff="Bronze"):
    m.rod("Iron", shoulder, elbow, r, r, 6)
    m.rod(cuff, elbow, hand, r * 1.2, r * 1.45, 6)
    m.box("Iron", hand, (r * 2.4,) * 3)


def axe(m, length, blade, sides=1, mat="Iron", edge="Stone"):
    """A broad axe along local +X with its blade facing +Y."""
    m.rod("Beard", (-length * 0.4, 0, 0), (length * 0.62, 0, 0), 0.04, n=5)
    x = length * 0.45
    for s in (1, -1)[:sides]:
        m.slab(mat, [(x - 0.07, 0), (x + 0.07, 0), (x + blade * 0.75, s * blade * 0.86), (x, s * blade * 1.02), (x - blade * 0.75, s * blade * 0.86)], 0.09)
        m.slab(edge, [(x + blade * 0.75, s * blade * 0.84), (x, s * blade), (x - blade * 0.75, s * blade * 0.84), (x - blade * 0.68, s * blade * 1.02), (x, s * blade * 1.2), (x + blade * 0.68, s * blade * 1.02)], 0.05)


# -- units -----------------------------------------------------------------

@model
def dwarf_worker(m):
    stumps(m, 0.28, 0.15, 0.19)
    barrel_chest(m, 0.26, 0.42, 0.36, 0.5, "Beard")
    helm(m, (0.05, 0.82, 0), 0.155)
    beard(m, (0.17, 0.76, 0), 0.3, 0.36)
    # Winch for hauling buildings up out of the ground.
    m.box("Iron", (-0.26, 0.5, 0), (0.16, 0.34, 0.5))
    m.rod("Bronze", (-0.34, 0.62, -0.2), (-0.34, 0.62, 0.2), 0.14, n=8)
    for s in (-1, 1):
        gear(m, (-0.34, 0.62, s * 0.26), 0.23, 0.08, "Team", 6, (90, 0, 0))
    m.rod("Iron", (-0.34, 0.76, 0), (-0.08, 1.12, 0), 0.045, n=4)
    m.rod("Rune", (-0.08, 1.08, 0), (0.02, 1.12, 0), 0.06, 0.02, 5)
    fist_arm(m, (0, 0.6, -0.28), (0.05, 0.42, -0.36), (0.22, 0.4, -0.3), 0.065)
    with m.node("ArmR", (0, 0.6, 0.28)):
        fist_arm(m, (0, 0.6, 0.28), (0.05, 0.42, 0.36), (0.24, 0.46, 0.34), 0.065)
        with m.at((0.26, 0.5, 0.35), (12, -10, 62)):
            m.rod("Beard", (-0.24, 0, 0), (0.46, 0, 0), 0.035, n=5)
            m.slab("Stone", [(0.38, 0), (0.24, 0.36), (0.42, 0.13), (0.54, 0.0), (0.42, -0.13), (0.24, -0.36)], 0.09)


@model
def dwarf_ironguard(m):
    stumps(m, 0.38, 0.19, 0.25)
    barrel_chest(m, 0.36, 0.56, 0.46, 0.62)
    slabs(m, 0.98, 0.43, (0.42, 0.24, 0.32))
    helm(m, (0.06, 1.13, 0), 0.18)
    beard(m, (0.2, 1.06, 0), 0.36, 0.48)
    m.slab("Bronze", [(-0.2, 1.3), (0.2, 1.3), (0.12, 1.44), (-0.24, 1.46)], 0.07)
    # Square door of a shield.
    with m.node("ArmL", (0, 0.92, -0.4)):
        fist_arm(m, (0, 0.88, -0.4), (0.06, 0.64, -0.48), (0.34, 0.62, -0.38), 0.085)
        with m.at((0.44, 0.62, -0.36), (0, 10, 6)):
            m.plate("Iron", (0, 0, 0), (0.7, 0.1, 0.62), 0.08, rot=(0, 0, -90))
            m.plate("Team", (0.06, 0, 0), (0.54, 0.08, 0.46), 0.05, rot=(0, 0, -90))
            rune(m, (0.11, 0, 0), 0.36, 1, (0, 0, -90))
    with m.node("ArmR", (0, 0.92, 0.4)):
        fist_arm(m, (0, 0.88, 0.4), (0.04, 0.64, 0.5), (0.28, 0.64, 0.48), 0.085)
        with m.at((0.3, 0.68, 0.5), (70, -22, 36)):
            axe(m, 1.0, 0.34)


@model
def dwarf_rune_berserker(m):
    stumps(m, 0.38, 0.18, 0.23, "Beard")
    m.plate("Beard", (0, 0.66, 0), (0.42, 0.52, 0.56), 0.08, top=(1, 1.15))
    m.box("Bronze", (0, 0.44, 0), (0.46, 0.12, 0.58))
    # Harness straps with runes burning on chest and back.
    rune(m, (0.23, 0.76, 0), 0.32, 2, (0, 0, -90))
    m.plate("Team", (-0.16, 0.9, 0), (0.44, 0.16, 0.74), 0.05)
    rune(m, (-0.17, 0.98, 0), 0.32, 1)
    # Wild head: tall crest of hair, no helmet.
    m.plate("Stone", (0.08, 1.1, 0), (0.28, 0.26, 0.28), 0.05)
    beard(m, (0.18, 1.06, 0), 0.34, 0.46)
    m.slab("Team", [(0.24, 1.2), (0.28, 1.46), (0.06, 1.6), (-0.2, 1.54), (-0.4, 1.3), (-0.4, 1.02), (-0.16, 1.18)], 0.13)
    for s in (-1, 1):
        m.box("Rune", (0.22, 1.13, s * 0.08), (0.05, 0.05, 0.09))
        with m.node("ArmL" if s < 0 else "ArmR", (0, 0.88, s * 0.34)):
            m.dome("Team", (0, 0.86, s * 0.38), 0.2, 0.2, 6, 2, rot=(s * 30, 0, 0))
            m.rod("Stone", (0, 0.88, s * 0.36), (0.0, 0.68, s * 0.58), 0.1, n=6)
            m.rod("Bronze", (0.0, 0.68, s * 0.58), (0.22, 0.72, s * 0.7), 0.1, 0.12, 6)
            m.box("Rune", (0.12, 0.8, s * 0.65), (0.05, 0.04, 0.16))
            with m.at((0.26, 0.74, s * 0.72), (s * 80, -s * 26, 24)):
                axe(m, 0.9, s * 0.32, edge="Rune")


@model
def dwarf_mountainbreaker(m):
    stumps(m, 0.42, 0.22, 0.28)
    barrel_chest(m, 0.4, 0.66, 0.54, 0.7)
    slabs(m, 1.18, 0.42, (0.56, 0.24, 0.38), 6)
    helm(m, (0.16, 1.22, 0), 0.17, "Iron")
    beard(m, (0.3, 1.14, 0), 0.38, 0.5)
    # Boiler and twin stacks.
    m.plate("Iron", (-0.32, 0.92, 0), (0.24, 0.62, 0.52), 0.06)
    for s in (-1, 1):
        m.rod("Bronze", (-0.36, 1.2, s * 0.16), (-0.36, 1.58, s * 0.16), 0.08, 0.1, 6)
        m.rod("Rune", (-0.36, 1.57, s * 0.16), (-0.36, 1.6, s * 0.16), 0.07, n=6)
        # Fists the size of boulders, driven by pistons.
        with m.node("ArmL" if s < 0 else "ArmR", (0.02, 1.08, s * 0.46)):
            m.rod("Iron", (0.02, 1.06, s * 0.46), (0.02, 0.72, s * 0.62), 0.12, n=6)
            m.rod("Bronze", (0.0, 0.7, s * 0.62), (0.3, 0.6, s * 0.56), 0.15, n=6)
            m.plate("Stone", (0.52, 0.58, s * 0.54), (0.44, 0.52, 0.48), 0.09)
            m.box("Bronze", (0.36, 0.58, s * 0.54), (0.12, 0.56, 0.52))
            m.plate("Team", (0.5, 0.86, s * 0.54), (0.36, 0.1, 0.38), 0.05)
            rune(m, (0.5, 0.91, s * 0.54), 0.26, 3)
            m.box("Rune", (0.75, 0.58, s * 0.54), (0.03, 0.12, 0.34))


@model
def dwarf_thunderer(m):
    stumps(m, 0.36, 0.17, 0.23)
    barrel_chest(m, 0.34, 0.54, 0.42, 0.56, "Team")
    slabs(m, 0.92, 0.38, (0.36, 0.2, 0.28), kind=2)
    helm(m, (0.05, 1.11, 0), 0.175)
    m.box("Bronze", (0.02, 1.28, 0), (0.36, 0.1, 0.08), top=(0.6, 1))
    beard(m, (0.18, 1.04, 0), 0.34, 0.48)
    # Powder kegs.
    for s in (-1, 1):
        m.rod("Bronze", (-0.3, 0.46, s * 0.14), (-0.3, 0.86, s * 0.14), 0.13, n=7)
    with m.node("ArmR", (0, 0.86, 0)):
        fist_arm(m, (0, 0.82, 0.36), (-0.02, 0.6, 0.46), (0.2, 0.6, 0.3), 0.08)
        fist_arm(m, (0, 0.82, -0.36), (0.18, 0.6, -0.4), (0.44, 0.66, -0.02), 0.08)
        with m.at((0.24, 0.72, 0.22), (0, 16, 4)):
            m.plate("Iron", (0.02, 0, 0), (0.42, 0.24, 0.2), 0.04)
            m.box("Beard", (-0.28, -0.05, 0), (0.24, 0.2, 0.12), top=(1, 0.8))
            m.lathe("Iron", (0.2, 0.01, 0), (0.86, 0.01, 0), [(0, 0.1), (0.7, 0.1), (1, 0.22)], 8)
            m.rod("Bronze", (0.36, 0.01, 0), (0.46, 0.01, 0), 0.14, n=8)
            m.rod("Rune", (0.84, 0.01, 0), (0.88, 0.01, 0), 0.17, 0.1, 8)
            rune(m, (0.02, 0.13, 0), 0.2, 0)


@model
def dwarf_longshot(m):
    stumps(m, 0.36, 0.16, 0.21)
    barrel_chest(m, 0.34, 0.54, 0.4, 0.5)
    # Broad flat hat.
    m.rod("Team", (0.04, 1.06, 0), (0.04, 1.12, 0), 0.38, 0.35, 8)
    m.rod("Team", (0.04, 1.1, 0), (0.04, 1.32, 0), 0.2, 0.16, 8)
    m.rod("Bronze", (0.04, 1.12, 0), (0.04, 1.18, 0), 0.21, n=8)
    m.box("Stone", (0.06, 0.97, 0), (0.26, 0.2, 0.26))
    m.rod("Rune", (0.18, 1.0, 0.07), (0.26, 1.0, 0.07), 0.06, n=6)
    beard(m, (0.18, 0.95, 0), 0.32, 0.42)
    m.plate("Team", (-0.12, 0.88, 0), (0.42, 0.14, 0.66), 0.05)
    m.rod("Bronze", (-0.3, 0.82, -0.3), (-0.3, 0.82, 0.3), 0.1, n=6)
    # Square-barrelled rail gun with rune coils, on a rest.
    with m.node("ArmR", (0, 0.84, 0)):
        fist_arm(m, (0, 0.82, 0.32), (-0.02, 0.62, 0.42), (0.2, 0.66, 0.28), 0.075)
        fist_arm(m, (0, 0.82, -0.32), (0.22, 0.62, -0.32), (0.54, 0.7, 0.0), 0.075)
        with m.at((0.2, 0.78, 0.22), (0, 13, 3)):
            m.box("Beard", (-0.26, -0.04, 0), (0.32, 0.19, 0.11), top=(1, 0.8))
            m.plate("Iron", (0.1, 0, 0), (0.48, 0.2, 0.17), 0.04)
            for y in (-0.055, 0.055):
                m.box("Iron", (0.82, y, 0), (1.0, 0.06, 0.12))
            m.box("Rune", (0.8, 0, 0), (0.92, 0.05, 0.07))
            for x in (0.5, 0.82, 1.14):
                m.box("Bronze", (x, 0, 0), (0.1, 0.24, 0.22))
            m.rod("Bronze", (0.0, 0.16, 0), (0.26, 0.16, 0), 0.06, n=6)
            m.rod("Iron", (0.62, -0.05, 0), (0.6, -0.76, 0.0), 0.03, n=4)


@model
def dwarf_bombardier(m):
    stumps(m, 0.38, 0.2, 0.26)
    barrel_chest(m, 0.36, 0.58, 0.48, 0.64)
    helm(m, (0.12, 1.1, -0.1), 0.17)
    beard(m, (0.26, 1.03, -0.08), 0.36, 0.44)
    slabs(m, 1.0, 0.42, (0.42, 0.24, 0.3), sides=(-1,))
    # Fat mortar resting on the right shoulder, bombs strapped round the belt.
    with m.node("Turret", (-0.05, 1.0, 0.26)):
        m.box("Bronze", (-0.05, 0.98, 0.28), (0.3, 0.16, 0.34))
        with m.at((-0.05, 1.16, 0.28), (0, 0, 40)):
            m.rod("Team", (-0.42, 0, 0), (0.24, 0, 0), 0.2, n=8)
            m.lathe("Iron", (0.22, 0, 0), (0.54, 0, 0), [(0, 0.24), (0.3, 0.24), (1, 0.27)], 8)
            m.rod("Rune", (0.53, 0, 0), (0.56, 0, 0), 0.19, n=8)
            m.rod("Bronze", (-0.5, 0, 0), (-0.38, 0, 0), 0.23, n=8)
    for x, z in ((0.26, 0.24), (0.3, -0.02), (0.02, -0.38), (-0.3, -0.2), (-0.32, 0.1)):
        m.lathe("Iron", (x, 0.38, z), (x, 0.6, z), [(0, 0.05), (0.3, 0.12), (0.7, 0.12), (1, 0.04)], 6)
        m.box("Rune", (x, 0.61, z), (0.05, 0.06, 0.05))
    fist_arm(m, (0, 0.88, 0.4), (0.12, 0.66, 0.5), (0.34, 0.78, 0.36), 0.09)
    fist_arm(m, (0, 0.88, -0.4), (0.06, 0.62, -0.5), (0.34, 0.6, -0.42), 0.09)
    m.dome("Iron", (0.42, 0.66, -0.42), 0.13, 0.16, 7, 2)


@model
def dwarf_bulwark(m):
    stumps(m, 0.58, 0.32, 0.4)
    barrel_chest(m, 0.55, 0.9, 0.72, 0.98)
    slabs(m, 1.56, 0.62, (0.66, 0.34, 0.5), 8, kind=1)
    helm(m, (0.12, 1.7, 0), 0.23)
    beard(m, (0.33, 1.6, 0), 0.5, 0.6)
    m.plate("Iron", (-0.44, 1.05, 0), (0.28, 0.8, 0.7), 0.08)
    # A section of fortress wall carried in front.
    with m.node("ArmL", (0.05, 1.36, -0.6)):
        fist_arm(m, (0.05, 1.36, -0.58), (0.2, 0.98, -0.66), (0.62, 0.96, -0.4), 0.14)
        with m.at((0.82, 0.86, -0.16), (0, 6, 4)):
            m.box("Iron", (0, -0.02, 0), (0.2, 1.56, 1.36), top=(1, 0.96))
            m.plate("Team", (0.13, -0.04, 0), (1.22, 0.14, 1.04), 0.1, rot=(0, 0, -90))
            rune(m, (0.21, 0.0, 0), 0.74, 1, (0, 0, -90))
            for z in (-0.52, 0.0, 0.52):
                m.box("Team", (0, 0.86, z), (0.26, 0.24, 0.3), top=(0.9, 0.9))
            m.box("Bronze", (0, 0.7, 0), (0.28, 0.14, 1.42))
            m.box("Bronze", (0, -0.72, 0), (0.28, 0.14, 1.42))
    # Short square hammer.
    with m.node("ArmR", (0, 1.36, 0.6)):
        fist_arm(m, (0, 1.36, 0.6), (0.02, 1.0, 0.78), (0.3, 0.98, 0.8), 0.14)
        with m.at((0.32, 1.02, 0.82), (0, -20, 48)):
            m.rod("Beard", (-0.24, 0, 0), (0.6, 0, 0), 0.055, n=5)
            m.plate("Stone", (0.66, 0, 0), (0.3, 0.52, 0.32), 0.06)
            m.box("Bronze", (0.66, 0, 0), (0.34, 0.16, 0.36))


@model
def dwarf_siegebreaker(m):
    stumps(m, 0.56, 0.34, 0.42)
    barrel_chest(m, 0.53, 0.86, 0.78, 1.0)
    helm(m, (0.34, 1.36, 0), 0.2, "Iron")
    beard(m, (0.5, 1.27, 0), 0.46, 0.5)
    slabs(m, 1.4, 0.64, (0.62, 0.3, 0.38), 14, kind=2)
    # One enormous bombard over both shoulders.
    with m.node("Turret", (-0.1, 1.55, 0)):
        for s in (-1, 1):
            m.box("Bronze", (-0.12, 1.56, s * 0.3), (0.42, 0.4, 0.12))
        with m.at((-0.1, 1.7, 0), (0, 0, 5)):
            m.rod("Team", (-0.6, 0, 0), (0.42, 0, 0), 0.33, n=8)
            m.lathe("Iron", (0.4, 0, 0), (0.98, 0, 0), [(0, 0.28), (0.55, 0.28), (0.56, 0.37), (1, 0.37)], 8)
            m.rod("Rune", (0.96, 0, 0), (1.0, 0, 0), 0.26, 0.2, 8)
            for x in (-0.62, -0.05, 0.38):
                m.rod("Bronze", (x, 0, 0), (x + 0.12, 0, 0), 0.37, n=8)
            m.rod("Iron", (-0.74, 0, 0), (-0.6, 0, 0), 0.2, 0.3, 8)
    for s in (-1, 1):
        fist_arm(m, (0.02, 1.24, s * 0.6), (0.1, 0.88, s * 0.74), (0.46, 0.84, s * 0.62), 0.14)
    # Shot rack.
    for z in (-0.28, 0.0, 0.28):
        m.dome("Stone", (-0.52, 0.94, z), 0.16, 0.18, 6, 2)
    m.box("Bronze", (-0.5, 0.86, 0), (0.36, 0.14, 0.94))


@model
def dwarf_runewarden(m):
    stumps(m, 0.56, 0.3, 0.38, shin="Team")
    barrel_chest(m, 0.53, 0.84, 0.68, 0.9)
    slabs(m, 1.44, 0.56, (0.54, 0.28, 0.42), 10, kind=1)
    # Hooded helm with a long white-gold beard clasp.
    helm(m, (0.12, 1.56, 0), 0.21)
    beard(m, (0.31, 1.47, 0), 0.46, 0.74)
    # A fan of standing rune-stones behind the shoulders.
    for k, a in enumerate((-58, -20, 20, 58)):
        with m.at((-0.42, 1.12, 0), (a, 0, 12)):
            m.box("Stone", (0, 0.62, 0), (0.14, 0.62, 0.32), top=(0.8, 0.72))
            rune(m, (0.08, 0.62, 0), 0.4, k, (0, 0, -90))
            rune(m, (-0.08, 0.62, 0), 0.4, k, (0, 0, 90))
    m.plate("Iron", (-0.42, 1.0, 0), (0.28, 0.6, 0.6), 0.07)
    fist_arm(m, (0, 1.26, -0.52), (0.06, 0.92, -0.66), (0.4, 0.96, -0.6), 0.13)
    m.dome("Rune", (0.46, 1.1, -0.6), 0.14, 0.2, 6, 2)
    # Runic halberd as tall as a gate.
    with m.node("ArmR", (0, 1.26, 0.52)):
        fist_arm(m, (0, 1.26, 0.52), (0.04, 0.94, 0.7), (0.38, 0.98, 0.7), 0.13)
        with m.at((0.42, 0.98, 0.72), (90, -8, 58)):
            m.rod("Bronze", (-0.86, 0, 0), (0.9, 0, 0), 0.05, n=5)
            m.slab("Iron", [(0.5, 0.0), (0.86, 0.0), (1.0, 0.36), (0.68, 0.46), (0.36, 0.36)], 0.12)
            m.slab("Rune", [(0.4, 0.34), (0.68, 0.43), (0.97, 0.34), (0.94, 0.48), (0.68, 0.58), (0.42, 0.48)], 0.07)
            m.box("Team", (0.68, -0.14, 0), (0.24, 0.26, 0.2))


def walker_legs(m, hip, x, z, w):
    """Four stub legs; the left pair and the right pair are one node each."""
    for s, name in ((-1, "LegL"), (1, "LegR")):
        with m.node(name, (0, hip, s * z * 0.6)):
            for sx in (-1, 1):
                m.box("Iron", (sx * x * 0.82, hip * 0.92, s * z * 0.84), (w * 0.9, hip * 0.4, w * 1.3))
                m.plate("Bronze", (sx * x * 0.95, hip * 0.6, s * z * 0.98), (w, hip * 0.62, w * 0.95), w * 0.14)
                m.plate("Iron", (sx * x, hip * 0.16, s * z), (w * 1.5, hip * 0.32, w * 1.35), w * 0.18, top=(0.82, 0.82))


@model
def dwarf_behemoth(m):
    # A gun-carriage keep on four legs, built round one siege bore.
    walker_legs(m, 1.3, 0.78, 0.82, 0.46)
    m.plate("Iron", (0, 1.62, 0), (2.0, 0.86, 1.36), 0.16)
    m.box("Bronze", (0, 1.38, 0), (2.08, 0.18, 1.44))
    m.box("Rune", (1.02, 1.62, 0), (0.05, 0.16, 0.8))
    for s in (-1, 1):
        m.plate("Team", (0.0, 1.86, s * 0.78), (1.9, 0.5, 0.44), 0.1)
        rune(m, (0.5, 2.11, s * 0.78), 0.36, 0)
        rune(m, (-0.5, 2.11, s * 0.78), 0.36, 1)
        m.rod("Bronze", (-0.94, 1.9, s * 0.4), (-1.06, 3.1, s * 0.4), 0.16, 0.2, 7)
        m.rod("Rune", (-1.06, 3.08, s * 0.4), (-1.063, 3.12, s * 0.4), 0.14, n=7)
    with m.node("Turret", (-0.1, 2.05, 0)):
        m.plate("Team", (-0.15, 2.3, 0), (1.3, 0.56, 1.06), 0.14)
        for s in (-1, 1):
            m.slab("Iron", [(-0.5, 0), (0.45, 0), (0.25, 0.72), (-0.2, 0.72)], 0.2, c=(-0.05, 2.36, s * 0.52))
            gear(m, (-0.02, 2.78, s * 0.66), 0.3, 0.12, "Bronze", 8, (90, 0, 0))
        with m.at((-0.05, 2.8, 0), (0, 0, 24)):
            m.rod("Team", (-0.72, 0, 0), (0.62, 0, 0), 0.42, n=8)
            m.lathe("Iron", (0.6, 0, 0), (1.75, 0, 0), [(0, 0.36), (0.66, 0.33), (0.67, 0.46), (1, 0.46)], 8)
            m.rod("Rune", (1.73, 0, 0), (1.78, 0, 0), 0.32, 0.26, 8)
            for x in (-0.74, -0.1, 0.56):
                m.rod("Bronze", (x, 0, 0), (x + 0.14, 0, 0), 0.47, n=8)
            rune(m, (0.28, 0.4, 0), 0.4, 2)


@model
def dwarf_iron_golem(m):
    # All shoulders: a furnace with fists.
    for s, name in ((-1, "LegL"), (1, "LegR")):
        with m.node(name, (0, 1.2, s * 0.48)):
            m.box("Iron", (0, 0.9, s * 0.52), (0.6, 0.7, 0.56))
            m.box("Bronze", (0.02, 0.72, s * 0.54), (0.7, 0.2, 0.66))
            m.plate("Stone", (0.1, 0.3, s * 0.56), (1.0, 0.6, 0.78), 0.12, top=(0.82, 0.86))
            # Anchor claws.
            for x in (-0.36, 0.56):
                m.box("Bronze", (x, 0.16, s * 0.9), (0.2, 0.32, 0.24), top=(0.7, 0.5), shift=(0, -s * 0.05))
    m.plate("Iron", (0, 1.4, 0), (0.8, 0.5, 1.2), 0.1)
    m.plate("Stone", (0, 2.3, 0), (1.15, 1.4, 1.6), 0.18, top=(1.05, 1.12))
    m.box("Bronze", (0, 1.72, 0), (1.24, 0.2, 1.7))
    # Furnace grate.
    m.box("Iron", (0.58, 2.2, 0), (0.12, 0.74, 0.86))
    for y in (1.98, 2.2, 2.42):
        m.box("Rune", (0.65, y, 0), (0.05, 0.12, 0.66))
    # Head sunk between the shoulders.
    m.plate("Team", (0.36, 3.1, 0), (0.62, 0.5, 0.62), 0.1)
    m.box("Rune", (0.68, 3.1, 0), (0.06, 0.12, 0.44))
    m.box("Bronze", (0.66, 2.92, 0), (0.16, 0.18, 0.5))
    m.plate("Iron", (-0.62, 2.6, 0), (0.44, 1.0, 1.0), 0.1)
    m.rod("Bronze", (-0.62, 3.05, 0), (-0.68, 3.68, 0), 0.24, 0.3, 8)
    m.rod("Rune", (-0.68, 3.66, 0), (-0.68, 3.7, 0), 0.22, n=8)
    for s in (-1, 1):
        with m.node("ArmL" if s < 0 else "ArmR", (0, 2.8, s * 0.95)):
            with m.at((0, 2.98, s * 1.08), (s * 8, 0, 0)):
                m.plate("Team", (0, 0, 0), (1.12, 0.6, 0.78), 0.12, top=(0.92, 0.9))
                m.box("Bronze", (0, -0.26, 0), (1.2, 0.16, 0.84))
                rune(m, (0, 0.3, 0), 0.62, 1 + s)
            m.box("Iron", (0, 2.3, s * 1.14), (0.42, 0.7, 0.42))
            if s < 0:
                m.plate("Stone", (0.3, 1.72, s * 1.16), (1.0, 0.78, 0.72), 0.12)
                m.box("Bronze", (0.0, 1.72, s * 1.16), (0.18, 0.86, 0.8))
                m.box("Rune", (0.81, 1.72, s * 1.16), (0.04, 0.16, 0.5))
            else:
                m.plate("Iron", (0.16, 1.82, s * 1.16), (0.9, 0.72, 0.72), 0.12)
                m.lathe("Iron", (0.55, 1.82, s * 1.16), (1.45, 1.82, s * 1.16), [(0, 0.26), (0.6, 0.26), (0.61, 0.36), (1, 0.36)], 8)
                m.rod("Rune", (1.43, 1.82, s * 1.16), (1.48, 1.82, s * 1.16), 0.25, 0.2, 8)
                m.rod("Bronze", (0.62, 1.82, s * 1.16), (0.74, 1.82, s * 1.16), 0.33, n=8)


# -- buildings -------------------------------------------------------------

def bedrock(m, half, h=0.22):
    m.plate("Stone", (0, h / 2, 0), (half * 2, h, half * 2), 0.08)


def square_tower(m, c, w, h, cap="Team", kind=0):
    """Buttressed corner tower with an oversized cap."""
    x, y, z = c
    m.box("Stone", (x, y + h * 0.4, z), (w, h * 0.8, w), top=(0.86, 0.86))
    m.box("Bronze", (x, y + h * 0.78, z), (w * 1.02, h * 0.08, w * 1.02))
    m.plate(cap, (x, y + h * 0.9, z), (w * 1.12, h * 0.2, w * 1.12), w * 0.12, top=(0.9, 0.9))
    rune(m, (x, y + h, z), w * 0.6, kind)


@model
def dwarf_worldforge_citadel(m):
    bedrock(m, 1.9, 0.3)
    # Stepped keep.
    m.plate("Iron", (0, 0.85, 0), (3.1, 1.2, 3.1), 0.16, top=(0.95, 0.95))
    m.plate("Stone", (0, 1.75, 0), (2.3, 0.7, 2.3), 0.12, top=(0.93, 0.93))
    m.box("Bronze", (0, 1.44, 0), (2.5, 0.12, 2.5))
    for k, (sx, sz) in enumerate(((-1, -1), (-1, 1), (1, -1), (1, 1))):
        square_tower(m, (sx * 1.4, 0.2, sz * 1.4), 0.84, 1.9, kind=k)
    # World-forge: a crucible of molten metal ringed by roof plates.
    m.lathe("Iron", (0, 2.0, 0), (0, 2.9, 0), [(0, 0.95), (0.5, 0.78), (1, 0.92)], 8, 0)
    m.rod("Rune", (0, 2.84, 0), (0, 2.94, 0), 0.72, 0.6, 8)
    for k in range(4):
        with m.at((0, 0, 0), (0, k * 90, 0)):
            m.slab("Team", [(0.78, 2.12), (1.3, 1.98), (1.3, 2.2), (0.96, 3.04), (0.82, 3.04)], 1.1)
            rune(m, (1.15, 2.63, 0), 0.5, k, (0, 0, -68))
    # Gate under a great cog.
    m.box("Iron", (1.55, 0.8, 0), (0.5, 1.2, 1.36), top=(0.8, 0.9))
    m.box("Rune", (1.8, 0.66, 0), (0.05, 0.7, 0.62))
    m.box("Bronze", (1.79, 1.08, 0), (0.12, 0.16, 0.94))
    gear(m, (1.6, 1.72, 0), 0.5, 0.2, "Bronze", 8, (0, 0, 90))
    for s in (-1, 1):
        for x in (-0.55, 0.55):
            m.box("Stone", (x, 0.75, s * 1.6), (0.36, 1.0, 0.36), top=(0.8, 0.4), shift=(0, -s * 0.1))


@model
def dwarf_deepcore_extractor(m):
    # Stone kerb round an open shaft; the deposit shows through.
    for s in (-1, 1):
        m.box("Stone", (0, 0.16, s * 1.17), (2.8, 0.32, 0.46), top=(0.98, 0.9))
        m.box("Stone", (s * 1.17, 0.16, 0), (0.46, 0.32, 1.9), top=(0.9, 1))
    m.box("Rune", (0, 0.05, 0), (1.9, 0.08, 1.9))
    m.box("Iron", (0, 0.08, 0), (1.3, 0.12, 1.3), rot=(0, 45, 0))
    # Four pillars and a slab of machinery.
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.box("Iron", (sx * 1.02, 0.95, sz * 1.02), (0.46, 1.5, 0.46), top=(0.85, 0.85))
            m.box("Bronze", (sx * 1.02, 0.7, sz * 1.02), (0.52, 0.14, 0.52))
    m.plate("Iron", (0, 1.82, 0), (2.5, 0.42, 2.5), 0.12)
    for s in (-1, 1):
        m.plate("Team", (0, 2.12, s * 0.86), (2.3, 0.3, 0.62), 0.1)
        rune(m, (0.7, 2.27, s * 0.86), 0.42, 0)
        rune(m, (-0.7, 2.27, s * 0.86), 0.42, 1)
    # The drill, driven by a cog on top.
    m.lathe("Bronze", (0, 1.7, 0), (0, 0.1, 0), [(0, 0.42), (0.22, 0.42), (0.23, 0.62), (0.5, 0.4), (0.51, 0.5), (0.78, 0.22), (0.79, 0.3), (1, 0.03)], 7)
    gear(m, (0, 2.2, 0), 0.56, 0.22, "Bronze", 9)
    m.rod("Iron", (0, 2.0, 0), (0, 2.75, 0), 0.24, 0.2, 8)
    m.plate("Team", (0, 2.82, 0), (0.62, 0.22, 0.62), 0.08)
    m.rod("Iron", (-1.0, 2.0, 0), (-1.0, 2.9, 0), 0.16, 0.2, 7)
    m.rod("Rune", (-1.0, 2.88, 0), (-1.0, 2.93, 0), 0.14, n=7)


@model
def dwarf_runebound_hall(m):
    bedrock(m, 1.4)
    # Longhall lying along X, with a heavy stepped roof.
    m.box("Stone", (-0.15, 0.7, 0), (2.2, 1.0, 1.9), top=(0.98, 0.96))
    for x in (-1.1, -0.35, 0.4):
        for s in (-1, 1):
            m.box("Iron", (x, 0.72, s * 1.02), (0.34, 1.1, 0.36), top=(0.85, 0.5), shift=(0, -s * 0.07))
    outline = [(-1.2, 0), (1.2, 0), (1.12, 0.2), (0.62, 0.5), (0.56, 0.74), (-0.56, 0.74), (-0.62, 0.5), (-1.12, 0.2)]
    m.slab("Team", outline, 2.3, c=(-0.15, 1.2, 0), rot=(0, 90, 0))
    for x in (-1.2, -0.15, 0.9):
        m.slab("Bronze", [(px * 1.04, y * 1.08) for px, y in outline], 0.16, c=(x, 1.18, 0), rot=(0, 90, 0))
    rune(m, (-0.68, 1.95, 0), 0.7, 1)
    rune(m, (0.38, 1.95, 0), 0.7, 0)
    # Doorway flanked by standing stones, under one colossal axe.
    m.box("Iron", (1.0, 0.62, 0), (0.2, 0.86, 1.1), top=(1, 0.85))
    for s in (-1, 1):
        m.box("Rune", (1.11, 0.56, s * 0.28), (0.04, 0.62, 0.1))
        m.box("Stone", (1.18, 0.75, s * 0.92), (0.34, 1.1, 0.4), top=(0.8, 0.7))
        rune(m, (1.35, 0.78, s * 0.92), 0.42, 2, (0, 0, -90))
    m.box("Stone", (1.2, 0.3, 0), (0.34, 0.24, 0.34))
    with m.at((1.22, 1.05, 0), (90, 0, 90)):
        axe(m, 1.95, 0.66, sides=2)
        m.box("Bronze", (0.88, 0, 0), (0.34, 0.26, 0.14))


@model
def dwarf_thunderforge_arsenal(m):
    bedrock(m, 1.4)
    m.plate("Iron", (-0.4, 0.78, 0), (1.9, 1.15, 2.5), 0.14, top=(0.96, 0.97))
    m.box("Bronze", (-0.4, 0.5, 0), (1.98, 0.14, 2.58))
    m.plate("Team", (-0.55, 1.45, 0), (1.5, 0.3, 2.3), 0.12)
    # Three proof-firing bores through the front wall.
    for i, z in enumerate((-0.82, 0.0, 0.82)):
        m.plate("Team", (0.5, 1.02, z), (0.5, 0.66, 0.66), 0.08)
        m.lathe("Iron", (0.7, 1.05, z), (1.38, 1.05, z), [(0, 0.22), (0.55, 0.2), (0.56, 0.29), (1, 0.29)], 8)
        m.rod("Rune", (1.36, 1.05, z), (1.39, 1.05, z), 0.2, n=8)
        rune(m, (-0.2, 1.6, z), 0.5, i)
        m.dome("Stone", (1.1, 0.2, z), 0.2, 0.24, 6, 2)
    # Forge stacks.
    for z in (-0.7, 0.7):
        m.box("Stone", (-0.95, 1.9, z), (0.56, 0.8, 0.56), top=(0.78, 0.78))
        m.plate("Bronze", (-0.95, 2.36, z), (0.56, 0.18, 0.56), 0.06)
        m.box("Rune", (-0.95, 2.45, z), (0.34, 0.04, 0.34))


@model
def dwarf_grand_anvil(m):
    bedrock(m, 1.4)
    # The building is the anvil.
    m.plate("Team", (0, 0.46, 0), (1.9, 0.5, 1.7), 0.12, top=(0.85, 0.85))
    m.box("Iron", (0, 0.92, 0), (1.05, 0.5, 1.0), top=(1.25, 1.1))
    m.loft("Iron", [[(x, y0, -w), (x, 1.62, -w), (x, 1.62, w), (x, y0, w)]
                    for x, y0, w in ((-1.35, 1.35, 0.42), (-0.7, 1.12, 0.6), (0.62, 1.12, 0.6), (1.0, 1.28, 0.36), (1.38, 1.52, 0.06))])
    m.plate("Team", (-0.35, 1.68, 0), (1.5, 0.14, 1.16), 0.05)
    # Work glowing on the face.
    m.box("Rune", (-0.1, 1.78, 0), (0.66, 0.1, 0.3))
    rune(m, (-0.8, 1.76, 0), 0.6, 2)
    # Trip-hammer on two posts.
    for s in (-1, 1):
        m.box("Stone", (-0.5, 1.2, s * 1.08), (0.5, 2.0, 0.42), top=(0.8, 0.85))
        m.plate("Team", (-0.5, 2.3, s * 1.08), (0.6, 0.3, 0.52), 0.08)
        rune(m, (-0.5, 2.45, s * 1.08), 0.36, 0)
        gear(m, (-0.5, 1.9, s * 1.33), 0.3, 0.1, "Bronze", 8, (90, 0, 0))
        m.rod("Bronze", (1.0, 0.2, s * 0.98), (1.0, 0.72, s * 0.98), 0.28, n=8)
        m.rod("Rune", (1.0, 0.7, s * 0.98), (1.0, 0.76, s * 0.98), 0.22, n=8)
    m.rod("Bronze", (-0.5, 2.1, -1.0), (-0.5, 2.1, 1.0), 0.12, n=6)
    with m.at((-0.5, 2.1, 0), (0, 0, 34)):
        m.box("Bronze", (0.25, 0, 0), (1.5, 0.2, 0.24))
        m.plate("Team", (0.86, 0.1, 0), (0.62, 0.72, 0.76), 0.1)
        m.box("Bronze", (0.86, -0.18, 0), (0.66, 0.12, 0.8))
        m.plate("Iron", (0.86, -0.36, 0), (0.7, 0.28, 0.84), 0.06)


@model
def dwarf_ironclad_bastion(m):
    bedrock(m, 1.4)
    # A strong-room with walls thicker than its rooms.
    m.box("Iron", (-0.1, 0.95, 0), (2.3, 1.5, 2.3), top=(0.9, 0.9))
    m.box("Bronze", (-0.1, 1.62, 0), (2.2, 0.16, 2.2))
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.box("Stone", (sx * 1.02 - 0.05, 0.85, sz * 1.08), (0.62, 1.3, 0.58), top=(0.72, 0.72), shift=(-sx * 0.05, -sz * 0.05))
    m.plate("Team", (-0.1, 1.84, 0), (2.24, 0.34, 2.24), 0.1)
    crenels(m, 2.1, 0.98, 0.98, 0.3, "Team", 3)
    m.plate("Iron", (-0.1, 2.12, 0), (1.1, 0.34, 1.1), 0.1)
    rune(m, (-0.1, 2.29, 0), 0.9, 1)
    # Round vault door.
    with m.at((1.02, 0.86, 0), (0, 0, 90)):
        m.rod("Bronze", (0, 0.05, 0), (0, -0.18, 0), 0.66, n=12)
        m.rod("Iron", (0, -0.16, 0), (0, -0.28, 0), 0.52, 0.48, 12)
    gear(m, (1.31, 0.86, 0), 0.3, 0.08, "Bronze", 6, (0, 0, 90), hub="Rune")
    for s in (-1, 1):
        m.box("Rune", (1.3, 0.86, s * 0.42), (0.05, 0.1, 0.12))
        m.box("Rune", (1.3, 0.86 + s * 0.42, 0), (0.05, 0.12, 0.1))


@model
def dwarf_titanforge(m):
    bedrock(m, 1.9, 0.26)
    # Walls on three sides, casting pool in the middle.
    for s in (-1, 1):
        m.box("Iron", (-0.2, 0.95, s * 1.52), (3.0, 1.45, 0.66), top=(0.98, 0.9))
        m.plate("Team", (-0.2, 1.8, s * 1.5), (3.1, 0.32, 0.74), 0.1)
        for i, x in enumerate((-1.2, -0.2, 0.8)):
            m.box("Stone", (x, 0.8, s * 1.78), (0.4, 1.1, 0.24), top=(0.8, 0.4), shift=(0, -s * 0.05))
            rune(m, (x, 1.96, s * 1.5), 0.5, i)
        square_tower(m, (1.5, 0.2, s * 1.48), 0.7, 2.2, kind=1)
    m.box("Iron", (-1.5, 1.2, 0), (0.7, 1.95, 2.5), top=(0.94, 1))
    m.plate("Team", (-1.5, 2.3, 0), (0.8, 0.32, 2.4), 0.1)
    for z in (-0.72, 0.72):
        m.box("Stone", (-1.5, 2.8, z), (0.56, 0.8, 0.56), top=(0.8, 0.8))
        m.box("Bronze", (-1.5, 3.24, z), (0.56, 0.14, 0.56))
        m.box("Rune", (-1.5, 3.32, z), (0.34, 0.04, 0.34))
    m.box("Bronze", (0.3, 0.28, 0), (2.5, 0.12, 2.1))
    m.box("Rune", (0.3, 0.32, 0), (2.2, 0.12, 1.8))
    # A titan rising out of the metal, arms still in the mould.
    m.plate("Stone", (0.15, 1.0, 0), (0.72, 1.1, 0.96), 0.12, top=(1.1, 1.2))
    m.plate("Iron", (0.3, 1.78, 0), (0.42, 0.42, 0.42), 0.08)
    m.box("Rune", (0.52, 1.78, 0), (0.05, 0.1, 0.3))
    m.box("Rune", (0.55, 1.1, 0), (0.05, 0.4, 0.4))
    for s in (-1, 1):
        m.plate("Team", (0.12, 1.52, s * 0.74), (0.66, 0.34, 0.44), 0.08)
        m.box("Iron", (0.3, 0.9, s * 0.78), (0.32, 0.9, 0.3))
    # Drop-hammer bridge.
    m.box("Bronze", (-0.62, 2.66, 0), (0.44, 0.34, 3.3))
    for s in (-1, 1):
        m.box("Iron", (-0.62, 2.2, s * 1.5), (0.5, 0.8, 0.42))
    m.rod("Iron", (-0.62, 2.0, 0), (-0.62, 3.3, 0), 0.16, n=8)
    m.plate("Stone", (-0.62, 1.95, 0), (0.6, 0.6, 0.9), 0.1)


def cannon_top(m, y):
    """Upper works of the Stonebreaker, shared with its walking form."""
    with m.node("Turret", (0, y, 0)):
        m.rod("Iron", (0, y - 0.02, 0), (0, y + 0.14, 0), 0.58, n=8)
        m.plate("Team", (-0.22, y + 0.42, 0), (0.95, 0.6, 1.16), 0.12, top=(0.92, 0.9))
        rune(m, (-0.34, y + 0.72, 0), 0.6, 1)
        for s in (-1, 1):
            m.box("Bronze", (0.16, y + 0.4, s * 0.44), (0.5, 0.56, 0.16))
        m.lathe("Iron", (0.0, y + 0.44, 0), (1.28, y + 0.44, 0), [(0, 0.34), (0.55, 0.3), (0.72, 0.3), (0.73, 0.41), (1, 0.41)], 8)
        m.rod("Team", (0.1, y + 0.44, 0), (0.62, y + 0.44, 0), 0.37, n=8)
        m.rod("Bronze", (0.62, y + 0.44, 0), (0.72, y + 0.44, 0), 0.4, n=8)
        m.rod("Rune", (1.26, y + 0.44, 0), (1.31, y + 0.44, 0), 0.28, 0.22, 8)
        m.plate("Stone", (-0.76, y + 0.36, 0), (0.24, 0.5, 0.8), 0.06)


def storm_top(m, y):
    """Upper works of the Stormhammer, shared with its walking form."""
    with m.node("Turret", (0, y, 0)):
        m.rod("Iron", (0, y - 0.02, 0), (0, y + 0.14, 0), 0.5, n=8)
        m.plate("Stone", (-0.05, y + 0.36, 0), (0.6, 0.5, 0.56), 0.08)
        with m.at((0.0, y + 0.52, 0), (0, 0, 55)):
            m.box("Bronze", (0.0, 0, 0), (0.34, 0.24, 1.3))
            # Two hammer-headed storm coils aimed at the sky.
            for s in (-1, 1):
                m.rod("Iron", (-0.1, 0, s * 0.5), (0.7, 0, s * 0.5), 0.12, n=6)
                for x in (0.24, 0.44):
                    m.rod("Rune", (x, 0, s * 0.5), (x + 0.08, 0, s * 0.5), 0.17, n=8)
                m.plate("Team", (0.9, 0, s * 0.5), (0.42, 0.74, 0.46), 0.08)
                m.box("Bronze", (0.9, 0, s * 0.5), (0.18, 0.8, 0.52))
                m.rod("Rune", (1.1, 0, s * 0.5), (1.3, 0, s * 0.5), 0.1, 0.03, 6)
            m.plate("Team", (-0.1, 0.18, 0), (0.6, 0.2, 0.5), 0.06)
            rune(m, (-0.1, 0.28, 0), 0.36, 3)


@model
def dwarf_stonebreaker_cannon(m):
    m.plate("Stone", (0, 0.16, 0), (1.8, 0.32, 1.8), 0.1)
    m.box("Iron", (0, 0.62, 0), (1.4, 0.76, 1.4), top=(0.85, 0.85))
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.box("Stone", (sx * 0.64, 0.55, sz * 0.64), (0.4, 0.8, 0.4), top=(0.75, 0.75), shift=(-sx * 0.05, -sz * 0.05))
    m.box("Bronze", (0, 0.94, 0), (1.3, 0.12, 1.3))
    for k in range(4):
        with m.at((0, 0, 0), (0, k * 90, 0)):
            m.slab("Team", [(0.55, 0.3), (0.88, 0.3), (0.86, 0.42), (0.68, 0.84), (0.55, 0.84)], 0.62)
    cannon_top(m, 1.0)


@model
def dwarf_stormhammer_battery(m):
    m.plate("Stone", (0, 0.16, 0), (1.8, 0.32, 1.8), 0.1)
    m.box("Iron", (0, 0.72, 0), (0.95, 0.9, 0.95), top=(0.8, 0.8))
    for k in range(4):
        with m.at((0, 0, 0), (0, k * 90, 0)):
            m.slab("Team", [(0.4, 0.3), (0.86, 0.3), (0.84, 0.44), (0.5, 0.92), (0.4, 0.92)], 0.5)
    m.box("Bronze", (0, 1.1, 0), (0.95, 0.14, 0.95))
    storm_top(m, 1.15)


@model
def dwarf_stonebreaker_cannon_mobile(m):
    walker_legs(m, 0.72, 0.62, 0.66, 0.36)
    m.plate("Team", (0, 0.86, 0), (1.34, 0.46, 1.2), 0.1)
    m.box("Bronze", (0, 0.8, 0), (1.4, 0.12, 1.26))
    m.box("Rune", (0.69, 0.92, 0), (0.05, 0.12, 0.6))
    cannon_top(m, 1.08)


@model
def dwarf_stormhammer_battery_mobile(m):
    walker_legs(m, 0.72, 0.62, 0.66, 0.36)
    m.plate("Team", (0, 0.86, 0), (1.34, 0.46, 1.2), 0.1)
    m.box("Bronze", (0, 0.8, 0), (1.4, 0.12, 1.26))
    m.box("Rune", (0.69, 0.92, 0), (0.05, 0.12, 0.6))
    storm_top(m, 1.08)
