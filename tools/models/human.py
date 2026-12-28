"""Humans, the Novaris: industrial military plate, square shoulders, hazard brass. Also the mineral deposit."""
from math import cos, pi, sin

from .meshkit import race

# name: (colour, metallic, roughness, glow strength)
MATERIALS = {
    "Team": ("#ffffff", 0.0, 0.6, 0),
    "Plate": ("#8c949b", 0.15, 0.6, 0),
    "Dark": ("#30363e", 0.1, 0.7, 0),
    "Brass": ("#c58a2c", 0.2, 0.5, 0),
    "Concrete": ("#7d776b", 0.0, 0.95, 0),
    "Glow": ("#6fe9ff", 0.0, 0.4, 0.9),
    "Fire": ("#ff8a1f", 0.0, 0.4, 0.9),
    "Rock": ("#574c46", 0.0, 1.0, 0),
    "Crystal": ("#2a9fe0", 0.0, 0.25, 0.35),
    "CrystalLight": ("#9beaff", 0.0, 0.25, 0.5),
}
model = race(MATERIALS)


# -- shared unit parts -----------------------------------------------------

def legs(m, hip, spread, w, armour="Plate", knee=None):
    """Two heavy-booted legs, each its own node turning at the hip."""
    for s, name in ((-1, "LegL"), (1, "LegR")):
        with m.node(name, (0, hip, s * spread)):
            z = s * spread
            m.box("Dark", (0, hip * 0.72, z), (w * 0.8, hip * 0.6, w * 0.75))
            m.plate(armour, (0.01, hip * 0.33, z * 1.08), (w * 1.05, hip * 0.5, w * 1.05), 0.04, top=(0.85, 0.85))
            m.box("Dark", (w * 0.22, hip * 0.09, z * 1.1), (w * 1.65, hip * 0.18, w * 1.15), top=(0.8, 0.85))
            if knee:
                m.box(knee, (w * 0.55, hip * 0.56, z * 1.05), (w * 0.3, hip * 0.24, w * 0.8), top=(0.5, 0.8))


def pauldrons(m, y, z, size, tilt=24, x=0.0, mat="Team", rim="Plate", sides=(-1, 1)):
    """Oversized shoulder plates with a contrasting lower lip."""
    sx, sy, sz = size
    for s in sides:
        with m.at((x, y, s * z), (s * tilt, 0, 0)):
            m.plate(mat, (0, 0, 0), size, min(size) * 0.22, top=(0.78, 0.7))
            m.box(rim, (0, -sy * 0.42, s * sz * 0.12), (sx * 1.1, sy * 0.3, sz * 1.06))


def torso(m, y, h, d, w, belt="Brass", chest="Plate"):
    """Waist, wedge chest widening to the shoulders, collar."""
    m.box("Dark", (0, y + h * 0.1, 0), (d * 0.75, h * 0.35, w * 0.62))
    m.box(belt, (0, y + h * 0.16, 0), (d * 0.85, h * 0.12, w * 0.68))
    m.plate(chest, (0.01, y + h * 0.62, 0), (d * 0.8, h * 0.72, w * 0.72), 0.06, top=(1.2, 1.3))


def helmet(m, c, r, mat="Team", glow="Glow", jaw="Dark"):
    x, y, z = c
    m.plate(mat, (x - r * 0.1, y + r * 0.25, z), (r * 1.9, r * 1.4, r * 1.7), r * 0.45, top=(0.85, 0.85))
    m.box(jaw, (x + r * 0.2, y - r * 0.55, z), (r * 1.6, r * 0.7, r * 1.35))
    m.box(glow, (x + r * 0.82, y + r * 0.02, z), (r * 0.35, r * 0.34, r * 1.35))


def chevrons(m, x, y, size, mat="Glow", count=2):
    """The Novaris mark on shield faces: stacked arrowheads."""
    for i in range(count):
        o = y - i * size * 0.62
        m.slab(mat, [(-size, o - size * 0.55), (0, o), (size, o - size * 0.55), (size, o - size * 0.2), (0, o + size * 0.4), (-size, o - size * 0.2)],
               0.06, c=(x, 0, 0), rot=(0, 90, 0))


def arm(m, shoulder, elbow, hand, r, cuff="Plate"):
    m.rod("Dark", shoulder, elbow, r, r * 0.9, 5)
    m.rod(cuff, elbow, hand, r * 1.25, r * 1.45, 6)
    x, y, z = hand
    m.box("Dark", hand, (r * 2.2,) * 3)


# -- units -----------------------------------------------------------------

@model
def human_worker(m):
    legs(m, 0.36, 0.13, 0.17, "Brass")
    torso(m, 0.36, 0.36, 0.32, 0.42, "Dark", "Brass")
    # Hard hat with a brim and lamp.
    m.lathe("Team", (0.04, 0.8, 0), (0.04, 1.0, 0), [(0, 0.24), (0.15, 0.24), (0.16, 0.19), (0.7, 0.16), (1, 0.07)], 8)
    m.box("Dark", (0.06, 0.75, 0), (0.24, 0.14, 0.24))
    m.box("Glow", (0.21, 0.88, 0), (0.08, 0.09, 0.12))
    # Tool pack with a folded crane arm.
    m.plate("Team", (-0.25, 0.68, 0), (0.24, 0.42, 0.44), 0.05)
    m.rod("Dark", (-0.27, 0.82, -0.16), (-0.33, 1.08, -0.22), 0.045, n=5)
    m.rod("Dark", (-0.33, 1.08, -0.22), (0.06, 1.12, -0.32), 0.04, n=5)
    m.rod("Brass", (0.06, 1.12, -0.32), (0.14, 0.94, -0.33), 0.06, 0.02, 5)
    arm(m, (0, 0.68, -0.25), (0.05, 0.5, -0.33), (0.22, 0.45, -0.27), 0.06, "Dark")
    # A drill as big as the worker's torso.
    with m.node("ArmR", (0, 0.68, 0.25)):
        arm(m, (0, 0.68, 0.25), (0.02, 0.5, 0.33), (0.16, 0.47, 0.31), 0.06, "Dark")
        m.plate("Plate", (0.2, 0.47, 0.32), (0.3, 0.24, 0.24), 0.05)
        m.rod("Brass", (0.35, 0.47, 0.32), (0.42, 0.47, 0.32), 0.14, n=8)
        m.lathe("Plate", (0.42, 0.47, 0.32), (0.74, 0.47, 0.32), [(0, 0.12), (0.3, 0.1), (0.31, 0.075), (0.62, 0.05), (1, 0.01)], 6)


@model
def human_vanguard(m):
    legs(m, 0.58, 0.16, 0.2, knee="Team")
    torso(m, 0.56, 0.5, 0.38, 0.52)
    pauldrons(m, 1.1, 0.4, (0.44, 0.24, 0.36))
    helmet(m, (0.05, 1.22, 0), 0.15)
    # Tall fore-and-aft crest.
    m.slab("Brass", [(-0.24, 1.2), (-0.26, 1.42), (-0.05, 1.56), (0.17, 1.5), (0.12, 1.4), (-0.1, 1.38)], 0.07)
    m.plate("Dark", (-0.24, 0.92, 0), (0.18, 0.34, 0.34), 0.04)
    m.rod("Glow", (-0.3, 1.09, 0), (-0.3, 1.13, 0), 0.07)
    # Small wrist buckler.
    arm(m, (0, 1.02, -0.36), (0.08, 0.8, -0.46), (0.3, 0.84, -0.38), 0.075)
    m.rod("Plate", (0.34, 0.86, -0.42), (0.4, 0.87, -0.43), 0.21, 0.15, 6)
    # Great energy blade, swept out to the side.
    with m.node("ArmR", (0, 1.02, 0.36)):
        arm(m, (0, 1.02, 0.36), (0.08, 0.8, 0.48), (0.3, 0.82, 0.46), 0.075)
        with m.at((0.32, 0.84, 0.46), (70, -34, 34)):
            m.rod("Dark", (-0.16, 0, 0), (0.12, 0, 0), 0.045, n=5)
            m.box("Brass", (0.14, 0, 0), (0.08, 0.34, 0.12))
            m.slab("Glow", [(0.18, -0.08), (0.95, -0.13), (1.22, 0.0), (0.95, 0.13), (0.18, 0.08)], 0.05)
            m.box("Dark", (0.42, 0, 0), (0.48, 0.06, 0.08))


@model
def human_breacher(m):
    legs(m, 0.56, 0.17, 0.23, knee="Dark")
    torso(m, 0.54, 0.52, 0.44, 0.6)
    pauldrons(m, 1.09, 0.42, (0.4, 0.26, 0.32), sides=(1,))
    pauldrons(m, 1.07, 0.4, (0.32, 0.2, 0.26), sides=(-1,), mat="Plate", rim="Dark")
    # Flat-topped sealed helmet with a breathing mask.
    m.plate("Team", (0.03, 1.25, 0), (0.32, 0.26, 0.32), 0.05)
    m.box("Fire", (0.19, 1.27, 0), (0.05, 0.07, 0.24))
    m.rod("Dark", (0.17, 1.15, 0), (0.27, 1.12, 0), 0.08, 0.06)
    m.plate("Dark", (-0.27, 0.92, 0), (0.18, 0.4, 0.42), 0.04)
    # Broad riot shield, arm's length in front of the left side.
    with m.node("ArmL", (0, 1.02, -0.36)):
        arm(m, (0, 1.02, -0.36), (0.1, 0.8, -0.44), (0.36, 0.8, -0.32), 0.08)
        with m.at((0.46, 0.74, -0.28), (0, 12, 8)):
            hexagon = [(-0.36, -0.3), (0, -0.52), (0.36, -0.3), (0.36, 0.36), (0.2, 0.5), (-0.2, 0.5), (-0.36, 0.36)]
            m.slab("Team", hexagon, 0.09, rot=(0, 90, 0), taper=0.86)
            m.slab("Dark", [(x * 1.12, y * 1.1) for x, y in hexagon], 0.05, c=(-0.05, 0, 0), rot=(0, 90, 0))
            m.box("Fire", (0.05, 0.22, 0), (0.03, 0.09, 0.34))
            m.box("Brass", (0.05, -0.12, 0), (0.05, 0.1, 0.42))
    # Stubby wide-mouthed scattergun.
    with m.node("ArmR", (0, 1.02, 0.36)):
        arm(m, (0, 1.02, 0.36), (-0.04, 0.8, 0.48), (0.2, 0.74, 0.42), 0.08)
        m.plate("Dark", (0.26, 0.78, 0.42), (0.42, 0.2, 0.18), 0.04)
        for z in (0.35, 0.49):
            m.rod("Plate", (0.44, 0.8, z), (0.76, 0.8, z), 0.065, 0.085, 6)
        m.box("Brass", (0.56, 0.72, 0.42), (0.2, 0.1, 0.2))


@model
def human_juggernaut(m):
    legs(m, 0.6, 0.2, 0.24, knee="Brass")
    # Exoskeleton struts outside the legs and up the back.
    for s in (-1, 1):
        m.rod("Brass", (-0.08, 0.72, s * 0.34), (-0.16, 1.2, s * 0.36), 0.05, n=5)
        m.rod("Dark", (-0.3, 1.42, s * 0.16), (-0.02, 1.5, s * 0.5), 0.06, n=5)
        m.box("Brass", (-0.02, 0.68, s * 0.34), (0.2, 0.16, 0.12))
    torso(m, 0.58, 0.62, 0.48, 0.66, chest="Team")
    pauldrons(m, 1.3, 0.46, (0.5, 0.26, 0.4), 16)
    helmet(m, (0.12, 1.36, 0), 0.14, "Plate", "Fire")
    m.plate("Dark", (-0.32, 1.12, 0), (0.24, 0.56, 0.46), 0.05)
    for s in (-1, 1):
        m.rod("Fire", (-0.34, 1.38, s * 0.13), (-0.34, 1.46, s * 0.13), 0.07, 0.05, 6)
    arm(m, (0, 1.2, -0.46), (0.12, 0.92, -0.56), (0.38, 0.86, -0.28), 0.1, "Brass")
    # Two-handed power hammer.
    with m.node("ArmR", (0, 1.2, 0.44)):
        arm(m, (0, 1.2, 0.44), (0.1, 0.94, 0.56), (0.36, 0.96, 0.42), 0.1, "Brass")
        with m.at((0.36, 0.92, 0.3), (0, -38, 40)):
            m.rod("Dark", (-0.62, 0, 0), (0.62, 0, 0), 0.045, n=5)
            m.plate("Plate", (0.66, 0, 0), (0.34, 0.62, 0.36), 0.07)
            m.box("Brass", (0.66, 0, 0), (0.38, 0.18, 0.4))
            for s in (-1, 1):
                m.box("Fire", (0.66, s * 0.33, 0), (0.22, 0.05, 0.24))


@model
def human_rifleman(m):
    legs(m, 0.56, 0.14, 0.18)
    torso(m, 0.54, 0.48, 0.34, 0.46)
    pauldrons(m, 1.04, 0.34, (0.34, 0.18, 0.28))
    # Rounded field helmet with a peak.
    m.lathe("Team", (0.02, 1.16, 0), (0.02, 1.4, 0), [(0, 0.2), (0.3, 0.2), (0.75, 0.15), (1, 0.06)], 8)
    m.box("Dark", (0.06, 1.12, 0), (0.24, 0.16, 0.22))
    m.box("Glow", (0.18, 1.14, 0), (0.04, 0.07, 0.18))
    # Square field pack and bedroll.
    m.plate("Team", (-0.25, 0.86, 0), (0.2, 0.38, 0.36), 0.05)
    m.rod("Brass", (-0.26, 1.1, -0.22), (-0.26, 1.1, 0.22), 0.075)
    with m.node("ArmR", (0, 0.98, 0)):
        arm(m, (0, 0.98, 0.3), (0.02, 0.76, 0.4), (0.24, 0.78, 0.22), 0.065)
        arm(m, (0, 0.98, -0.3), (0.2, 0.78, -0.34), (0.5, 0.84, -0.04), 0.065)
        with m.at((0.24, 0.86, 0.18), (0, 22, 4), 1.18):
            m.plate("Dark", (0.12, 0, 0), (0.52, 0.17, 0.11), 0.03)
            m.box("Plate", (-0.24, -0.03, 0), (0.24, 0.15, 0.09))
            m.rod("Dark", (0.36, 0.02, 0), (0.74, 0.02, 0), 0.04, n=5)
            m.box("Brass", (0.12, -0.14, 0), (0.12, 0.18, 0.08), shift=(-0.04, 0))
            m.box("Plate", (0.12, 0.12, 0), (0.2, 0.07, 0.07))


@model
def human_marksman(m):
    legs(m, 0.6, 0.12, 0.16)
    torso(m, 0.58, 0.46, 0.3, 0.4, chest="Dark")
    # Hood and a long split cloak.
    m.loft("Team", [[(-0.2, 1.1, -0.2), (0.12, 1.1, -0.2), (0.12, 1.1, 0.2), (-0.2, 1.1, 0.2)],
                    [(-0.22, 1.3, -0.16), (0.15, 1.34, -0.15), (0.15, 1.34, 0.15), (-0.22, 1.3, 0.16)],
                    [(-0.16, 1.44, -0.05), (0.1, 1.48, -0.06), (0.1, 1.48, 0.06), (-0.16, 1.44, 0.05)]])
    m.box("Dark", (0.1, 1.24, 0), (0.12, 0.2, 0.2))
    m.rod("Fire", (0.14, 1.29, 0.05), (0.24, 1.29, 0.05), 0.055)
    for s in (-1, 1):
        m.loft("Team", [[(-0.5, 0.2, s * 0.05), (-0.36, 0.2, s * 0.08), (-0.26, 0.2, s * 0.38), (-0.42, 0.2, s * 0.38)],
                        [(-0.22, 1.0, s * 0.01), (0.02, 1.02, s * 0.01), (0.1, 0.94, s * 0.4), (-0.16, 0.92, s * 0.4)],
                        [(-0.16, 1.18, s * 0.01), (0.08, 1.18, s * 0.01), (0.08, 1.12, s * 0.25), (-0.12, 1.12, s * 0.25)]])
    # Rifle longer than its owner is tall.
    with m.node("ArmR", (0, 1.0, 0)):
        arm(m, (0, 1.0, 0.26), (0.04, 0.8, 0.36), (0.24, 0.86, 0.2), 0.06)
        arm(m, (0, 1.0, -0.26), (0.24, 0.8, -0.26), (0.56, 0.88, 0.02), 0.06)
        with m.at((0.2, 0.94, 0.15), (0, 10, 3)):
            m.plate("Plate", (0.14, 0, 0), (0.56, 0.15, 0.12), 0.03)
            m.box("Dark", (-0.24, -0.04, 0), (0.28, 0.17, 0.08), top=(1, 0.8))
            m.rod("Dark", (0.4, 0.01, 0), (1.22, 0.01, 0), 0.04, 0.034, 5)
            m.box("Brass", (1.26, 0.01, 0), (0.18, 0.1, 0.14))
            m.rod("Dark", (-0.02, 0.15, 0), (0.34, 0.15, 0), 0.055, 0.07, 6)
            m.rod("Fire", (0.34, 0.15, 0), (0.36, 0.15, 0), 0.06, n=6)
            for s in (-1, 1):
                m.rod("Dark", (0.72, 0, 0), (0.8, -0.24, s * 0.12), 0.02, n=4)


@model
def human_suppressor(m):
    legs(m, 0.56, 0.18, 0.23, knee="Team")
    torso(m, 0.54, 0.54, 0.44, 0.6)
    pauldrons(m, 1.1, 0.42, (0.4, 0.24, 0.32))
    helmet(m, (0.07, 1.2, 0), 0.14)
    # Ammunition drum across the back, belt feeding over the hip.
    m.rod("Brass", (-0.34, 0.98, -0.32), (-0.34, 0.98, 0.32), 0.24, n=8)
    for s in (-1, 1):
        m.rod("Team", (-0.34, 0.98, s * 0.2), (-0.34, 0.98, s * 0.38), 0.28, n=8)
    belt = [(-0.3, 0.8, 0.42), (-0.08, 0.66, 0.56), (0.2, 0.68, 0.5)]
    for a, b in zip(belt, belt[1:]):
        m.rod("Brass", a, b, 0.07, n=4)
    # Six-barrelled heavy gun slung at the hip.
    with m.node("ArmR", (0, 1.0, 0.1)):
        arm(m, (0, 1.0, 0.4), (-0.04, 0.8, 0.5), (0.1, 0.8, 0.34), 0.08)
        arm(m, (0, 1.0, -0.4), (0.22, 0.82, -0.42), (0.4, 0.92, 0.08), 0.08)
        with m.at((0.24, 0.72, 0.3)):
            m.plate("Dark", (0.02, 0, 0), (0.48, 0.3, 0.28), 0.06)
            m.box("Team", (0.02, 0.17, 0), (0.3, 0.06, 0.16))
            for k in range(6):
                y, z = 0.1 * cos(k * pi / 3), 0.1 * sin(k * pi / 3)
                m.rod("Plate", (0.24, y, z), (0.86, y, z), 0.042, n=4)
            for x in (0.32, 0.72):
                m.rod("Dark", (x, 0, 0), (x + 0.08, 0, 0), 0.17, n=8)


@model
def human_aegis(m):
    legs(m, 0.72, 0.27, 0.34, knee="Brass")
    torso(m, 0.7, 0.8, 0.62, 0.86)
    pauldrons(m, 1.6, 0.6, (0.66, 0.36, 0.5), 20)
    helmet(m, (0.1, 1.76, 0), 0.19)
    m.slab("Brass", [(-0.14, 1.9), (0.3, 1.84), (0.3, 1.94), (-0.1, 2.08)], 0.08)
    # Field generator.
    m.plate("Dark", (-0.42, 1.24, 0), (0.3, 0.66, 0.62), 0.07)
    m.rod("Glow", (-0.42, 1.56, 0), (-0.42, 1.64, 0), 0.17, 0.12, 8)
    # Tower shield, nearly the height of the suit.
    with m.node("ArmL", (0.05, 1.48, -0.54)):
        arm(m, (0.05, 1.48, -0.54), (0.24, 1.14, -0.62), (0.58, 1.1, -0.36), 0.13)
        with m.at((0.74, 0.98, -0.22), (0, 8, 5)):
            tall = [(-0.6, -0.72), (-0.44, -0.88), (0.44, -0.88), (0.6, -0.72), (0.6, 0.66), (0.34, 0.92), (-0.34, 0.92), (-0.6, 0.66)]
            m.slab("Plate", tall, 0.14, rot=(0, 90, 0))
            m.slab("Team", [(x * 0.84, y * 0.86) for x, y in tall], 0.12, c=(0.1, 0, 0), rot=(0, 90, 0), taper=0.8)
            chevrons(m, 0.16, 0.36, 0.36)
            m.box("Glow", (0.16, -0.42, 0), (0.05, 0.3, 0.1))
            m.box("Team", (0, 0.93, 0), (0.22, 0.08, 0.66))
    # Shock mace.
    with m.node("ArmR", (0, 1.48, 0.54)):
        arm(m, (0, 1.48, 0.54), (0.02, 1.12, 0.74), (0.34, 1.08, 0.74), 0.13)
        with m.at((0.36, 1.08, 0.76), (0, -12, 40)):
            m.rod("Dark", (-0.22, 0, 0), (0.5, 0, 0), 0.055, n=5)
            m.lathe("Plate", (0.46, 0, 0), (0.86, 0, 0), [(0, 0.09), (0.3, 0.19), (0.7, 0.19), (1, 0.07)], 6)
            m.rod("Glow", (0.62, 0, 0), (0.7, 0, 0), 0.21, n=6)


@model
def human_demolisher(m):
    legs(m, 0.7, 0.28, 0.34, knee="Team")
    torso(m, 0.68, 0.78, 0.62, 0.84)
    pauldrons(m, 1.52, 0.58, (0.6, 0.32, 0.44), 20, sides=(-1,))
    helmet(m, (0.16, 1.58, -0.06), 0.17, "Plate", "Fire")
    m.plate("Dark", (-0.42, 1.2, 0), (0.3, 0.7, 0.66), 0.07)
    # Spare rockets racked on the back.
    for z in (-0.24, 0.0, 0.24):
        m.rod("Plate", (-0.52, 1.0, z), (-0.52, 1.58, z), 0.09, n=6)
        m.rod("Brass", (-0.52, 1.58, z), (-0.52, 1.8, z), 0.1, 0.02, 6)
    # Four-tube launcher riding on the right shoulder.
    with m.node("Turret", (0, 1.6, 0.52)):
        m.box("Dark", (0, 1.52, 0.52), (0.4, 0.3, 0.36))
        with m.at((0.04, 1.76, 0.54), (0, 0, 5)):
            m.plate("Team", (-0.06, 0, 0), (1.1, 0.52, 0.56), 0.08)
            m.box("Dark", (0.54, 0, 0), (0.14, 0.58, 0.62))
            m.box("Dark", (-0.66, 0, 0), (0.12, 0.44, 0.48))
            m.box("Brass", (-0.1, 0, 0), (0.14, 0.56, 0.6))
            for y in (-0.13, 0.13):
                for z in (-0.14, 0.14):
                    m.rod("Fire", (0.56, y, z), (0.76, y, z), 0.095, 0.02, 6)
    arm(m, (0, 1.36, 0.54), (0.1, 1.04, 0.66), (0.4, 1.02, 0.58), 0.13)
    arm(m, (0, 1.4, -0.54), (0.06, 1.04, -0.68), (0.38, 0.98, -0.56), 0.13, "Brass")


@model
def human_incinerator(m):
    legs(m, 0.7, 0.28, 0.35, "Dark", knee="Brass")
    torso(m, 0.68, 0.78, 0.64, 0.84, chest="Team")
    pauldrons(m, 1.52, 0.58, (0.58, 0.34, 0.46), 24, x=0.06)
    # Domed heat hood instead of a helmet.
    m.dome("Team", (0.1, 1.46, 0), 0.26, 0.34, 8, 3)
    m.box("Fire", (0.32, 1.58, 0), (0.08, 0.1, 0.28))
    # Two pressure tanks, taller than the head.
    for s in (-1, 1):
        m.lathe("Fire", (-0.52, 0.72, s * 0.27), (-0.52, 1.98, s * 0.27),
                [(0, 0.12), (0.1, 0.24), (0.86, 0.24), (1, 0.1)], 8)
        for y in (1.02, 1.6):
            m.rod("Dark", (-0.52, y, s * 0.27), (-0.52, y + 0.1, s * 0.27), 0.265, n=8)
        m.rod("Dark", (-0.52, 1.96, s * 0.27), (-0.52, 2.06, s * 0.27), 0.07, n=5)
    m.box("Dark", (-0.4, 1.3, 0), (0.3, 0.6, 0.5))
    hose = [(-0.5, 0.86, 0.46), (-0.2, 0.72, 0.76), (0.2, 0.84, 0.68)]
    for a, b in zip(hose, hose[1:]):
        m.rod("Brass", a, b, 0.06, n=5)
    # Projector with a flared nozzle.
    with m.node("ArmR", (0, 1.38, 0.1)):
        arm(m, (0, 1.38, 0.54), (0.0, 1.04, 0.7), (0.26, 1.0, 0.5), 0.13)
        arm(m, (0, 1.38, -0.54), (0.24, 1.08, -0.6), (0.6, 1.12, 0.02), 0.13)
        with m.at((0.4, 0.98, 0.36), (0, 8, 0)):
            m.plate("Plate", (0, 0, 0), (0.6, 0.32, 0.3), 0.07)
            m.rod("Dark", (0.3, 0, 0), (0.8, 0, 0), 0.1, n=6)
            m.rod("Brass", (0.76, 0, 0), (1.06, 0, 0), 0.11, 0.23, 8)
            m.rod("Fire", (1.05, 0, 0), (1.09, 0, 0), 0.19, 0.12, 8)


@model
def human_atlas(m):
    # Bird-like legs under a hunched gun platform.
    for s, name in ((-1, "LegL"), (1, "LegR")):
        with m.node(name, (0, 1.75, s * 0.5)):
            m.rod("Dark", (0, 1.75, s * 0.4), (0, 1.75, s * 0.78), 0.26, n=8)
            m.rod("Dark", (0, 1.75, s * 0.62), (-0.5, 1.0, s * 0.66), 0.17, n=6)
            m.plate("Team", (-0.2, 1.46, s * 0.68), (0.46, 0.78, 0.42), 0.08, rot=(0, 0, -34))
            m.rod("Plate", (-0.52, 1.02, s * 0.66), (0.0, 0.24, s * 0.68), 0.15, 0.19, 6)
            m.rod("Brass", (-0.54, 1.0, s * 0.48), (-0.54, 1.0, s * 0.84), 0.15, n=6)
            m.plate("Plate", (0.08, 0.16, s * 0.68), (0.9, 0.32, 0.56), 0.09, top=(0.6, 0.7), shift=(-0.08, 0))
            for z in (-0.17, 0.17):
                m.box("Dark", (0.5, 0.1, s * 0.68 + z), (0.42, 0.2, 0.2), top=(0.4, 0.8), shift=(-0.1, 0))
            m.box("Dark", (-0.42, 0.09, s * 0.68), (0.3, 0.18, 0.26), top=(0.6, 0.8))
    m.plate("Dark", (0, 1.76, 0), (0.7, 0.42, 0.8), 0.08)
    with m.node("Turret", (0, 1.95, 0)):
        m.rod("Dark", (0, 1.95, 0), (0, 2.12, 0), 0.4, n=8)
        # Hull: a blunt wedge leaning forward.
        m.loft("Plate", [[(-0.7, 2.1, -0.4), (0.8, 2.1, -0.3), (0.8, 2.1, 0.3), (-0.7, 2.1, 0.4)],
                         [(-0.95, 2.5, -0.55), (1.15, 2.35, -0.4), (1.15, 2.35, 0.4), (-0.95, 2.5, 0.55)],
                         [(-0.75, 3.05, -0.45), (0.45, 2.98, -0.4), (0.45, 2.98, 0.4), (-0.75, 3.05, 0.45)]])
        m.box("Glow", (0.86, 2.72, 0), (0.34, 0.26, 0.56), rot=(0, 0, -40))
        m.plate("Team", (-0.2, 3.08, 0), (1.0, 0.18, 0.72), 0.08)
        # Rocket rack and exhausts behind.
        m.plate("Dark", (-0.75, 3.12, 0), (0.5, 0.5, 0.9), 0.08)
        for s in (-1, 1):
            m.rod("Brass", (-0.86, 3.3, s * 0.27), (-0.96, 3.62, s * 0.27), 0.12, 0.14, 6)
            # Shoulder block and long cannon.
            m.rod("Dark", (0, 2.62, s * 0.4), (0, 2.62, s * 0.8), 0.24, n=8)
            m.plate("Team", (-0.05, 2.76, s * 1.0), (1.15, 0.66, 0.6), 0.14, top=(0.86, 0.8))
            m.box("Dark", (-0.05, 2.44, s * 1.0), (1.0, 0.2, 0.5))
            m.rod("Plate", (0.5, 2.68, s * 1.0), (0.85, 2.68, s * 1.0), 0.24, n=8)
            m.rod("Dark", (0.85, 2.68, s * 1.0), (1.75, 2.68, s * 1.0), 0.15, n=8)
            m.lathe("Brass", (1.7, 2.68, s * 1.0), (2.05, 2.68, s * 1.0), [(0, 0.17), (0.2, 0.24), (1, 0.24)], 8)
            m.rod("Fire", (2.04, 2.68, s * 1.0), (2.07, 2.68, s * 1.0), 0.15, n=8)


@model
def human_paladin(m):
    # An upright walking knight.
    for s, name in ((-1, "LegL"), (1, "LegR")):
        with m.node(name, (0, 1.75, s * 0.4)):
            m.rod("Dark", (0, 1.75, s * 0.44), (0.05, 1.0, s * 0.5), 0.22, n=6)
            m.plate("Plate", (0.05, 0.66, s * 0.52), (0.56, 0.86, 0.52), 0.1, top=(1.1, 1.1))
            m.box("Brass", (0.36, 1.12, s * 0.52), (0.2, 0.34, 0.4), top=(0.5, 0.7))
            m.plate("Dark", (0.12, 0.15, s * 0.54), (0.96, 0.3, 0.58), 0.08, top=(0.75, 0.85), shift=(-0.06, 0))
    m.plate("Dark", (0, 1.8, 0), (0.6, 0.44, 0.84), 0.08)
    m.slab("Team", [(-0.26, 0), (0.26, 0), (0.2, -0.8), (0, -1.0), (-0.2, -0.8)], 0.08, c=(0.38, 1.98, 0), rot=(0, 90, 0))
    m.box("Brass", (0.02, 2.04, 0), (0.76, 0.16, 0.92))
    m.plate("Plate", (0.02, 2.62, 0), (0.8, 1.05, 1.0), 0.14, top=(1.25, 1.4))
    m.box("Glow", (0.54, 2.72, 0), (0.1, 0.42, 0.2), rot=(0, 0, 8))
    # Great helm between the shoulders.
    m.plate("Team", (0.16, 3.42, 0), (0.5, 0.56, 0.46), 0.1, top=(0.9, 0.85))
    m.box("Glow", (0.42, 3.44, 0), (0.08, 0.1, 0.38))
    m.box("Dark", (0.42, 3.28, 0), (0.07, 0.26, 0.1))
    m.slab("Brass", [(-0.26, 3.5), (0.42, 3.62), (0.3, 3.78), (-0.1, 3.94), (-0.36, 3.86)], 0.11)
    # Reactor and swept vanes.
    m.plate("Dark", (-0.6, 2.7, 0), (0.46, 0.9, 0.8), 0.1)
    for s in (-1, 1):
        m.slab("Team", [(0, 0), (-0.75, 0.55), (-0.95, 0.3), (-0.4, -0.35), (0, -0.3)], 0.1, c=(-0.6, 3.05, s * 0.34), rot=(0, -s * 24, 0))
    # Left arm: kite shield.
    with m.node("ArmL", (0, 2.95, -0.82)):
        m.dome("Team", (0, 2.86, -0.96), 0.52, 0.46, 8, 3, rot=(-14, 0, 0))
        m.rod("Brass", (0, 2.8, -0.94), (0, 2.88, -0.96), 0.56, n=8)
        arm(m, (0, 2.8, -0.94), (0.1, 2.2, -1.1), (0.6, 2.0, -0.92), 0.17)
        with m.at((0.86, 1.9, -0.86), (0, 14, 4)):
            kite = [(-0.66, 0.5), (-0.5, 0.92), (0.5, 0.92), (0.66, 0.5), (0.5, -0.6), (0, -1.3), (-0.5, -0.6)]
            m.slab("Brass", kite, 0.14, rot=(0, 90, 0))
            m.slab("Team", [(x * 0.86, y * 0.86) for x, y in kite], 0.14, c=(0.1, 0, 0), rot=(0, 90, 0), taper=0.82)
            chevrons(m, 0.18, 0.4, 0.4)
            m.box("Glow", (0.18, -0.52, 0), (0.05, 0.4, 0.12))
    # Right arm: lance cannon.
    with m.node("ArmR", (0, 2.95, 0.82)):
        m.dome("Team", (0, 2.86, 0.96), 0.52, 0.46, 8, 3, rot=(14, 0, 0))
        m.rod("Brass", (0, 2.8, 0.94), (0, 2.88, 0.96), 0.56, n=8)
        m.rod("Dark", (0, 2.8, 0.94), (-0.04, 2.2, 1.1), 0.18, n=6)
        m.plate("Plate", (0.2, 2.08, 1.1), (0.9, 0.5, 0.46), 0.1)
        for y in (2.2, 1.98):
            m.box("Dark", (1.25, y, 1.1), (1.4, 0.13, 0.32), top=(1, 0.7))
        m.box("Glow", (1.2, 2.09, 1.1), (1.24, 0.12, 0.16))
        m.box("Brass", (0.66, 2.09, 1.1), (0.16, 0.5, 0.42))


# -- buildings -------------------------------------------------------------

def ring8(x, z, k, y):
    """Square with cut corners, half-sizes x and z, at height y."""
    return [(-x, y, -z + k), (-x + k, y, -z), (x - k, y, -z), (x, y, -z + k),
            (x, y, z - k), (x - k, y, z), (-x + k, y, z), (-x, y, z - k)]


def foundation(m, half, h=0.2):
    m.loft("Concrete", [ring8(half, half, 0.3, 0), ring8(half, half, 0.3, h * 0.6), ring8(half - 0.08, half - 0.08, 0.3, h)])


def hazard(m, x, z, length, y=0.21, along="z"):
    """A dashed warning strip lying on the ground."""
    n = max(int(length / 0.3), 1)
    for i in range(n):
        o = -length / 2 + length * (i + 0.5) / n
        c = (x, y, z + o) if along == "z" else (x + o, y, z)
        m.box("Brass", c, (0.12, 0.04, length / n * 0.55) if along == "z" else (length / n * 0.55, 0.04, 0.12))


def windows(m, c, n, step, size, mat="Glow"):
    for i in range(n):
        m.box(mat, (c[0], c[1], c[2] + (i - (n - 1) / 2) * step), size)


@model
def human_command_nexus(m):
    foundation(m, 1.9, 0.3)
    m.loft("Plate", [ring8(1.4, 1.4, 0.4, 0.3), ring8(1.25, 1.25, 0.4, 1.3), ring8(1.05, 1.05, 0.35, 1.45)])
    # Corner bastions.
    for sx in (-1, 1):
        for sz in (-1, 1):
            c = (sx * 1.3, sz * 1.3)
            m.box("Dark", (c[0], 0.85, c[1]), (0.95, 1.2, 0.95), top=(0.8, 0.8))
            m.plate("Team", (c[0], 1.6, c[1]), (1.0, 0.36, 1.0), 0.14, top=(0.75, 0.75), shift=(-sx * 0.05, -sz * 0.05))
            m.rod("Brass", (c[0], 1.75, c[1]), (c[0], 1.95, c[1]), 0.12, 0.08, 6)
    # Gate and ramp.
    m.box("Dark", (1.36, 0.75, 0), (0.4, 1.0, 1.0), top=(0.7, 0.8))
    m.box("Glow", (1.55, 0.66, 0), (0.06, 0.62, 0.56))
    m.slab("Concrete", [(1.4, 0.0), (1.9, 0.0), (1.9, 0.06), (1.4, 0.36)], 1.0)
    hazard(m, 1.72, 0, 1.6, 0.31)
    for s in (-1, 1):
        m.box("Brass", (0, 0.8, s * 1.38), (0.9, 0.14, 0.12))
        m.box("Dark", (0, 0.55, s * 1.4), (0.7, 0.5, 0.16))
    # Command tower: drum, overhanging bridge, armoured cap.
    m.lathe("Dark", (0, 1.4, 0), (0, 2.4, 0), [(0, 0.85), (0.6, 0.66), (1, 0.8)], 8)
    for k in range(4):
        a = k * pi / 2 + pi / 4
        m.box("Plate", (0.74 * cos(a), 1.8, 0.74 * sin(a)), (0.3, 1.0, 0.24), rot=(0, -a * 180 / pi, 0))
    m.lathe("Plate", (0, 2.36, 0), (0, 2.58, 0), [(0, 0.85), (1, 1.12)], 8)
    m.rod("Glow", (0, 2.58, 0), (0, 2.8, 0), 1.06, 1.02, 8)
    m.lathe("Team", (0, 2.8, 0), (0, 3.2, 0), [(0, 1.18), (0.25, 1.18), (0.9, 0.62), (1, 0.55)], 8)
    m.box("Dark", (0.98, 2.72, 0), (0.4, 0.2, 0.5))
    # Dish and mast.
    m.rod("Dark", (-0.1, 3.15, 0.22), (-0.1, 3.45, 0.22), 0.1, n=6)
    m.lathe("Plate", (-0.12, 3.42, 0.2), (0.12, 3.62, 0.42), [(0, 0.08), (0.7, 0.36), (1, 0.42)], 8)
    m.rod("Brass", (-0.2, 3.15, -0.3), (-0.2, 4.1, -0.3), 0.05, 0.03, 5)
    m.box("Glow", (-0.2, 4.12, -0.3), (0.12, 0.12, 0.12))


@model
def human_extraction_refinery(m):
    # Four beams round an open pit, so the deposit shows through the floor.
    for s in (-1, 1):
        m.box("Concrete", (0, 0.12, s * 1.15), (2.8, 0.24, 0.5), top=(0.98, 0.9))
        m.box("Concrete", (s * 1.15, 0.12, 0), (0.5, 0.24, 1.9), top=(0.9, 1))
    hazard(m, 1.0, 0, 1.6, 0.25)
    m.box("Dark", (0, 0.05, 0), (1.9, 0.08, 1.9))
    for x, z, h, r, tilt in ((0.5, 0.45, 0.75, 0.2, 14), (0.5, -0.35, 0.6, 0.17, -16), (-0.2, 0.6, 0.55, 0.16, 20), (0.1, -0.6, 0.65, 0.15, -8)):
        with m.at((x, 0.05, z), (tilt, 0, -tilt)):
            m.lathe("Glow", (0, 0, 0), (0, h, 0), [(0, r * 0.8), (0.7, r), (1, 0.02)], 5)
    # Derrick with a drill through the middle.
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.rod("Plate", (0.1 + sx * 0.92, 0.2, sz * 0.92), (0.1 + sx * 0.3, 2.3, sz * 0.3), 0.09, 0.07, 5)
        m.rod("Brass", (0.1 + sx * 0.66, 1.1, -0.66), (0.1 + sx * 0.66, 1.1, 0.66), 0.05, n=4)
        m.rod("Brass", (-0.56, 1.1, sx * 0.66), (0.76, 1.1, sx * 0.66), 0.05, n=4)
    m.plate("Team", (0.1, 2.42, 0), (1.2, 0.44, 1.2), 0.12, top=(0.85, 0.85))
    m.rod("Dark", (0.1, 2.6, 0), (0.1, 2.85, 0), 0.24, 0.18, 8)
    m.rod("Dark", (0.1, 0.9, 0), (0.1, 2.3, 0), 0.13, n=6)
    m.lathe("Brass", (0.1, 1.0, 0), (0.1, 0.15, 0), [(0, 0.2), (0.1, 0.3), (0.45, 0.2), (0.46, 0.24), (1, 0.03)], 6)
    # Storage tanks behind.
    for s in (-1, 1):
        m.rod("Plate", (-0.98, 0.2, s * 0.92), (-0.98, 1.5, s * 0.92), 0.4, n=10)
        m.dome("Team", (-0.98, 1.42, s * 0.92), 0.42, 0.34, 10, 2)
        m.rod("Team", (-0.98, 0.6, s * 0.92), (-0.98, 1.0, s * 0.92), 0.42, n=10)
        m.rod("Brass", (-0.9, 1.3, s * 0.6), (-0.2, 2.35, s * 0.28), 0.07, n=5)
    # Loading hopper.
    m.box("Dark", (1.05, 0.5, 1.02), (0.55, 0.55, 0.6), top=(1.25, 1.25))
    m.plate("Team", (1.08, 0.46, -1.05), (0.6, 0.6, 0.6), 0.12)
    m.box("Glow", (1.05, 0.8, 1.02), (0.5, 0.1, 0.55), top=(0.6, 0.6))


def energy_sword(m, length, width):
    """A monument-sized blade standing on its hilt, along +Y."""
    m.rod("Dark", (0, 0, 0), (0, length * 0.18, 0), width * 0.28, n=6)
    m.box("Brass", (0, length * 0.2, 0), (width * 0.7, length * 0.06, width * 2.4))
    m.loft("Glow", [[(-t, y, 0), (0, y, -w), (t, y, 0), (0, y, w)] for y, w, t in
                    ((length * 0.23, width * 0.55, width * 0.2), (length * 0.85, width * 0.6, width * 0.2), (length, 0.01, 0.01))])


@model
def human_war_academy(m):
    foundation(m, 1.4)
    # Drill hall across the back, under a steep armoured roof.
    m.box("Plate", (-0.62, 0.72, 0), (1.35, 1.05, 2.4), top=(0.94, 0.96))
    m.slab("Team", [(-0.8, 0), (0.8, 0), (0.72, 0.16), (0.16, 0.72), (-0.16, 0.72), (-0.72, 0.16)], 2.6, c=(-0.59, 1.22, 0))
    m.box("Dark", (-0.62, 1.96, 0), (0.42, 0.1, 2.66))
    for z in (-1.02, 1.02):
        m.box("Dark", (0.06, 0.75, z), (0.34, 1.15, 0.36), top=(0.6, 0.8), shift=(-0.06, 0))
        m.box("Dark", (-1.24, 0.7, z), (0.24, 1.0, 0.36), top=(0.6, 0.8), shift=(0.04, 0))
    m.box("Dark", (0.06, 0.62, 0), (0.12, 0.84, 0.9))
    m.box("Brass", (0.1, 1.1, 0), (0.14, 0.14, 1.1))
    # Two great blades crossed above the gate.
    for s in (-1, 1):
        with m.at((0.34 + s * 0.05, 0.25, s * 0.82), (-s * 34, 0, 0)):
            energy_sword(m, 2.3, 0.17)
    # Sparring ring in the yard.
    m.rod("Dark", (0.86, 0.18, 0), (0.86, 0.25, 0), 0.52, n=12)
    m.rod("Team", (0.86, 0.24, 0), (0.86, 0.28, 0), 0.4, n=12)
    m.rod("Dark", (0.86, 0.27, 0), (0.86, 0.31, 0), 0.24, n=12)
    for z in (-1.1, 1.1):
        # Practice dummies.
        m.rod("Dark", (0.95, 0.2, z), (0.95, 0.8, z), 0.05, n=5)
        m.box("Brass", (0.95, 0.72, z), (0.16, 0.36, 0.3), top=(1, 1.3))
        m.box("Plate", (0.95, 0.98, z), (0.15, 0.15, 0.15))


@model
def human_ballistics_foundry(m):
    foundation(m, 1.4)
    m.box("Dark", (-0.35, 0.65, -0.3), (2.0, 0.9, 2.05), top=(0.97, 0.97))
    # Saw-tooth roof with furnace light in its uprights.
    for i in range(3):
        x = -1.02 + i * 0.66
        m.slab("Team", [(-0.33, 0), (0.33, 0), (0.33, 0.62), (0.22, 0.62), (-0.33, 0.12)], 2.1, c=(x, 1.1, -0.3))
        m.box("Fire", (x + 0.34, 1.42, -0.3), (0.04, 0.36, 1.8))
    m.box("Plate", (0.66, 0.6, -0.3), (0.1, 0.72, 1.1))
    m.box("Fire", (0.7, 0.42, -0.3), (0.08, 0.36, 0.8))
    # Stacks.
    for x in (-1.0, -0.45):
        m.lathe("Plate", (x, 0.2, 0.95), (x, 2.75, 0.95), [(0, 0.3), (0.35, 0.22), (0.9, 0.2), (0.91, 0.26), (1, 0.26)], 8)
        m.rod("Dark", (x, 2.0, 0.95), (x, 2.16, 0.95), 0.25, n=8)
        m.rod("Fire", (x, 2.74, 0.95), (x, 2.77, 0.95), 0.18, n=8)
    # A finished gun barrel on cradles, and giant shells waiting beside it.
    for x in (0.3, 1.0):
        m.box("Concrete", (x, 0.34, 0.98), (0.2, 0.36, 0.5), top=(1, 0.6))
    m.lathe("Plate", (0.05, 0.66, 0.98), (1.38, 0.66, 0.98), [(0, 0.24), (0.35, 0.22), (0.36, 0.16), (0.84, 0.13), (0.85, 0.2), (1, 0.2)], 8)
    for z in (-1.05, -0.55, -0.05):
        m.rod("Brass", (1.1, 0.2, z), (1.1, 0.85, z), 0.19, n=8)
        m.lathe("Plate", (1.1, 0.85, z), (1.1, 1.25, z), [(0, 0.17), (0.5, 0.13), (1, 0.02)], 8)


@model
def human_military_research_complex(m):
    foundation(m, 1.4)
    # Glowing reactor dome held by armoured petals.
    m.lathe("Plate", (0, 0.2, 0), (0, 0.8, 0), [(0, 1.12), (0.7, 1.05), (1, 0.92)], 10)
    m.dome("Glow", (0, 0.8, 0), 0.8, 0.85, 10, 4)
    for k in range(5):
        a = 2 * pi * k / 5
        with m.at((0, 0, 0), (0, -a * 180 / pi, 0)):
            m.slab("Team", [(0.86, 0.7), (1.16, 0.62), (1.12, 1.1), (0.78, 1.6), (0.3, 1.86), (0.24, 1.72), (0.64, 1.46), (0.84, 1.1)], 0.52)
            m.box("Dark", (1.1, 0.5, 0), (0.24, 0.62, 0.36), top=(0.6, 0.8))
    m.lathe("Dark", (0, 1.62, 0), (0, 1.95, 0), [(0, 0.36), (0.6, 0.34), (1, 0.16)], 8)
    # Spire with containment rings.
    m.rod("Plate", (0, 1.9, 0), (0, 3.0, 0), 0.08, 0.04, 6)
    for y, r in ((2.15, 0.34), (2.45, 0.26), (2.72, 0.18)):
        m.rod("Brass", (0, y, 0), (0, y + 0.08, 0), r, n=8)
    m.box("Glow", (0, 3.04, 0), (0.14, 0.18, 0.14))
    # Listening dish and lab pods on the corners.
    m.rod("Dark", (-1.05, 0.2, 1.05), (-1.05, 1.2, 1.05), 0.12, 0.09, 6)
    m.lathe("Plate", (-1.05, 1.2, 1.02), (-0.86, 1.5, 0.98), [(0, 0.1), (0.6, 0.32), (1, 0.38)], 8)
    m.rod("Brass", (-1.0, 1.28, 1.0), (-0.78, 1.64, 0.96), 0.03, n=4)
    for x, z in ((1.02, 1.02), (1.02, -1.02), (-1.02, -1.02)):
        m.rod("Dark", (x, 0.2, z), (x, 0.5, z), 0.33, n=8)
        m.dome("Plate", (x, 0.5, z), 0.33, 0.26, 8, 2)


@model
def human_armored_operations_center(m):
    foundation(m, 1.4)
    # Low, thick bunker.
    m.loft("Plate", [ring8(1.25, 1.25, 0.35, 0.2), ring8(1.15, 1.15, 0.35, 0.75), ring8(0.8, 0.85, 0.25, 1.35)])
    for sz in (-1, 1):
        for x in (-0.75, 0.1):
            m.box("Dark", (x, 0.62, sz * 1.18), (0.34, 0.86, 0.36), top=(0.7, 0.4), shift=(0, -sz * 0.12))
        # Roof plates like a pair of giant pauldrons.
        with m.at((-0.15, 1.38, sz * 0.74), (sz * 24, 0, 0)):
            m.plate("Team", (0, 0, 0), (1.7, 0.36, 0.95), 0.14, top=(0.86, 0.8))
            m.box("Brass", (0, -0.12, sz * 0.05), (1.8, 0.14, 0.98))
    # Blast door between two shields.
    m.box("Dark", (1.1, 0.66, 0), (0.36, 0.95, 1.1), top=(0.6, 0.9), shift=(-0.06, 0))
    m.box("Fire", (1.27, 0.9, 0), (0.06, 0.08, 0.8))
    for s in (-1, 1):
        m.box("Plate", (1.24, 0.5, s * 0.25), (0.12, 0.56, 0.42))
        shield = [(-0.26, 0.3), (0, 0.42), (0.26, 0.3), (0.26, -0.15), (0, -0.42), (-0.26, -0.15)]
        m.slab("Team", shield, 0.12, c=(1.24, 0.72, s * 0.86), rot=(0, 90, 0), taper=0.8)
    hazard(m, 1.33, 0, 1.2)
    # Raised command cupola with a pair of rocket boxes.
    m.plate("Dark", (-0.15, 1.52, 0), (0.95, 0.5, 0.6), 0.1)
    m.box("Fire", (0.32, 1.6, 0), (0.06, 0.1, 0.42))
    for s in (-1, 1):
        with m.at((-0.2, 1.96, s * 0.24), (0, 0, 18)):
            m.plate("Plate", (0, 0, 0), (0.6, 0.34, 0.36), 0.06)
            for z in (-0.08, 0.08):
                m.rod("Fire", (0.28, 0, z), (0.4, 0, z), 0.07, 0.02, 5)
    m.rod("Dark", (-1.0, 1.1, 0), (-1.0, 1.9, 0), 0.16, 0.13, 6)


@model
def human_mechanized_assembly_plant(m):
    foundation(m, 1.9, 0.22)
    # A U of heavy blocks round an open assembly floor.
    for s in (-1, 1):
        m.box("Plate", (-0.1, 1.05, s * 1.45), (3.1, 1.7, 0.8), top=(0.97, 0.9))
        m.plate("Team", (-0.1, 2.02, s * 1.45), (3.2, 0.34, 0.86), 0.14, top=(0.97, 0.8))
        for x in (-1.1, -0.1, 0.9):
            m.box("Dark", (x, 0.95, s * 1.78), (0.3, 1.5, 0.22), top=(0.8, 0.4), shift=(0, -s * 0.06))
        m.box("Dark", (1.6, 1.2, s * 1.42), (0.4, 2.0, 0.6), top=(0.8, 0.9))
        m.box("Fire", (1.8, 1.5, s * 1.42), (0.05, 0.7, 0.16))
    m.box("Plate", (-1.45, 1.2, 0), (0.75, 2.0, 2.3), top=(0.9, 1))
    m.plate("Team", (-1.45, 2.3, 0), (0.86, 0.3, 2.2), 0.12)
    for z in (-0.6, 0.6):
        m.lathe("Dark", (-1.5, 2.3, z), (-1.5, 3.3, z), [(0, 0.24), (0.8, 0.18), (0.81, 0.24), (1, 0.24)], 8)
        m.rod("Fire", (-1.5, 3.29, z), (-1.5, 3.32, z), 0.17, n=8)
    m.box("Dark", (0.35, 0.24, 0), (2.8, 0.06, 1.9))
    for s in (-1, 1):
        hazard(m, 0.45, s * 0.86, 2.6, 0.28, "x")
    # Travelling gantry.
    for s in (-1, 1):
        m.box("Brass", (0.75, 2.45, s * 1.45), (0.4, 0.7, 0.34), top=(0.7, 0.8))
    m.box("Brass", (0.75, 2.88, 0), (0.34, 0.3, 3.3))
    m.box("Dark", (0.75, 2.62, 0.0), (0.46, 0.3, 0.6))
    m.rod("Dark", (0.75, 2.0, 0), (0.75, 2.6, 0), 0.05, n=4)
    # Half-built mech standing under the hook.
    with m.at((0.35, 0.26, 0), (0, 0, 0), 0.62):
        for s in (-1, 1):
            m.plate("Plate", (0.1, 0.16, s * 0.5), (0.9, 0.3, 0.46), 0.08, top=(0.7, 0.8))
            m.rod("Dark", (0.05, 0.3, s * 0.5), (0, 1.35, s * 0.42), 0.2, n=6)
            m.dome("Team", (0.1, 2.3, s * 0.82), 0.44, 0.36, 8, 2)
        m.plate("Plate", (0, 1.9, 0), (0.85, 1.05, 1.1), 0.14, top=(1.15, 1.25))
        m.box("Fire", (0.46, 2.0, 0), (0.1, 0.36, 0.36))
        m.plate("Dark", (0.2, 2.6, 0), (0.4, 0.4, 0.4), 0.08)
    # Welding arms reaching in from the walls.
    for s in (-1, 1):
        m.rod("Brass", (-0.35, 2.15, s * 1.15), (-0.2, 2.5, s * 0.75), 0.08, n=5)
        m.rod("Brass", (-0.2, 2.5, s * 0.75), (0.1, 1.75, s * 0.62), 0.07, 0.03, 5)


@model
def human_bastion_turret(m):
    # Hexagonal pillbox with sloped armour skirts.
    m.lathe("Concrete", (0, 0, 0), (0, 0.75, 0), [(0, 0.9), (0.3, 0.9), (1, 0.66)], 6, 30)
    for k in range(6):
        with m.at((0, 0, 0), (0, k * 60, 0)):
            m.slab("Team" if k % 2 else "Plate", [(0.6, 0.0), (0.88, 0.0), (0.86, 0.34), (0.62, 0.74), (0.52, 0.7)], 0.56)
    m.rod("Dark", (0, 0.7, 0), (0, 0.95, 0), 0.5, n=8)
    with m.node("Turret", (0, 0.95, 0)):
        m.plate("Team", (-0.08, 1.22, 0), (1.1, 0.5, 0.9), 0.16, top=(0.8, 0.75), shift=(-0.06, 0))
        m.box("Dark", (0.42, 1.18, 0), (0.3, 0.36, 0.66))
        m.plate("Plate", (-0.6, 1.24, 0), (0.34, 0.4, 0.66), 0.08)
        for s in (-1, 1):
            m.rod("Dark", (0.5, 1.2, s * 0.19), (1.15, 1.2, s * 0.19), 0.085, n=8)
            m.rod("Plate", (0.55, 1.2, s * 0.19), (0.78, 1.2, s * 0.19), 0.125, n=8)
            m.rod("Brass", (1.1, 1.2, s * 0.19), (1.32, 1.2, s * 0.19), 0.12, n=8)
        m.rod("Dark", (-0.2, 1.45, 0.16), (-0.2, 1.58, 0.16), 0.17, n=8)
        m.box("Fire", (0.02, 1.5, -0.2), (0.16, 0.12, 0.16))


@model
def human_skywatch_battery(m):
    m.loft("Concrete", [ring8(0.9, 0.9, 0.25, 0), ring8(0.9, 0.9, 0.25, 0.15), ring8(0.72, 0.72, 0.2, 0.4)])
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.box("Dark", (sx * 0.66, 0.24, sz * 0.66), (0.36, 0.44, 0.36), top=(0.6, 0.6), shift=(-sx * 0.06, -sz * 0.06))
    m.lathe("Plate", (0, 0.38, 0), (0, 0.95, 0), [(0, 0.5), (0.5, 0.34), (1, 0.46)], 8)
    for k in range(4):
        with m.at((0, 0, 0), (0, k * 90, 0)):
            m.slab("Team", [(0.66, 0.36), (0.88, 0.12), (0.9, 0.2), (0.7, 0.48)], 0.8)
    with m.node("Turret", (0, 0.95, 0)):
        m.rod("Dark", (0, 0.95, 0), (0, 1.08, 0), 0.52, n=8)
        m.plate("Plate", (-0.06, 1.3, 0), (0.62, 0.46, 0.5), 0.1)
        # Quad guns pitched at the sky.
        with m.at((0.0, 1.45, 0), (0, 0, 52)):
            for s in (-1, 1):
                m.plate("Team", (0.05, 0, s * 0.52), (0.8, 0.56, 0.46), 0.1)
                m.box("Dark", (0.46, 0, s * 0.52), (0.08, 0.46, 0.38))
                for y in (-0.12, 0.12):
                    m.rod("Dark", (0.45, y, s * 0.52), (1.25, y, s * 0.52), 0.065, 0.055, 6)
                    m.rod("Brass", (1.15, y, s * 0.52), (1.35, y, s * 0.52), 0.09, n=6)
        # Tracking radar.
        m.rod("Dark", (-0.3, 1.4, 0), (-0.42, 1.95, 0), 0.07, n=5)
        m.slab("Team", [(-0.4, -0.1), (0.4, -0.1), (0.5, 0.12), (0.3, 0.3), (-0.3, 0.3), (-0.5, 0.12)], 0.08, c=(-0.4, 2.02, 0), rot=(0, 90, 20))
        m.box("Glow", (-0.28, 2.06, 0), (0.12, 0.1, 0.12))


# -- others ----------------------------------------------------------------

@model
def human_rally_flag(m):
    m.lathe("Dark", (0, 0, 0), (0, 0.22, 0), [(0, 0.42), (0.5, 0.42), (1, 0.24)], 6)
    for k in range(3):
        with m.at((0, 0, 0), (0, k * 120 + 60, 0)):
            m.box("Plate", (0.36, 0.12, 0), (0.34, 0.24, 0.2), top=(0.4, 0.7), shift=(-0.1, 0))
    m.rod("Glow", (0, 0.2, 0), (0, 0.28, 0), 0.19, 0.15, 6)
    m.rod("Plate", (0, 0.2, 0), (0, 2.5, 0), 0.055, 0.045, 6)
    # Banner caught mid-wave, thick enough to read from above.
    xs = [0.04, 0.36, 0.7, 1.02, 1.3]
    zs = [0.0, 0.13, 0.0, -0.13, -0.02]
    top = [2.36, 2.34, 2.3, 2.3, 2.24]
    low = [1.46, 1.46, 1.42, 1.44, 1.38]
    m.loft("Team", [[(x, lo, z - 0.05), (x, lo, z + 0.05), (x, hi, z + 0.05), (x, hi, z - 0.05)]
                    for x, z, hi, lo in zip(xs, zs, top, low)])
    m.lathe("Brass", (0, 2.46, 0), (0, 2.8, 0), [(0, 0.06), (0.35, 0.14), (1, 0.01)], 4)


@model
def deposit(m):
    for x, z, r, h, n in ((0, 0, 1.0, 0.34, 7), (-0.75, 0.7, 0.6, 0.26, 6), (0.8, -0.6, 0.58, 0.3, 6), (0.75, 0.8, 0.5, 0.2, 5), (-0.8, -0.75, 0.55, 0.22, 6)):
        m.lathe("Rock", (x, 0, z), (x, h, z), [(0, r), (0.5, r * 0.85), (1, r * 0.5)], n, r * 90)
    shards = [(0, 0, 1.75, 0.3, 4, 0), (0.42, 0.22, 1.25, 0.23, 24, -30), (-0.4, 0.3, 1.3, 0.24, 22, -140),
              (-0.2, -0.45, 1.15, 0.22, 26, 110), (0.42, -0.4, 0.95, 0.19, 34, 45), (-0.85, 0.72, 0.85, 0.18, 20, -130),
              (0.88, -0.66, 0.9, 0.19, 22, 40), (0.82, 0.8, 0.65, 0.15, 18, -45), (-0.86, -0.8, 0.75, 0.17, 20, 130),
              (-0.05, 0.85, 0.7, 0.15, 30, -90), (0.6, -1.0, 0.5, 0.12, 25, 70), (-1.1, 0.1, 0.5, 0.12, 28, 180)]
    for i, (x, z, h, r, lean, yaw) in enumerate(shards):
        with m.at((x, 0.13, z), (0, yaw, -lean)):
            m.lathe("CrystalLight" if i % 3 == 1 else "Crystal", (0, 0, 0), (0, h, 0), [(0, r * 0.75), (0.68, r), (1, r * 0.12)], 6)
