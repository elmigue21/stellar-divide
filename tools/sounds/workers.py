"""The workers that are machines: a rover on rubber wheels, a crawler on iron tracks and a wisp that hovers.
The game plays a roll every 0.8 m, so each one swells and fades over twice that time and runs into the next.
Nothing here has a motor: no pitch or beat ever speeds up."""
from bodies import dry_creak, stamp
from book import sound
from dwarves import chain, clank, iron
from synth import *
from weapons import vary

## Seconds between two rolls at full speed.
PACE = 0.8 / 4.0


def rolled(x):
    """Fades a roll in and out so that a row of them adds up to one even sound."""
    n = count(2 * PACE)
    return x[:n] * np.sin(np.pi * np.arange(n) / n) ** 2


def pebbles(r, seconds, many, lowest, highest, level=0.5):
    return mix(*[(struck(r, 0.06, r.uniform(lowest, highest), STONE, 0.007, 0.8), level * r.uniform(0.2, 1) ** 1.5, r.uniform(0, seconds - 0.06)) for _ in range(many)], (np.zeros(count(seconds)), 1.0))


def grain(r, n, coarse):
    """An uneven surface: how hard it scrapes from one moment to the next."""
    return 0.35 + 0.65 * np.abs(unit(low(r.standard_normal(n), coarse)))


# --- Human: the Utility Rover ---

@sound
def human_worker_roll(r, take):
    """Four rubber tyres press gravel into soft earth."""
    n = count(2 * PACE)
    tyres = unit(band(noise(r, n), 70, 420)) * grain(r, n, 25)
    gravel = unit(band(noise(r, n), 900, 3800)) * grain(r, n, 60) ** 2
    return rolled(mix((tyres, 1.0), (gravel, 0.3), (pebbles(r, 2 * PACE, 14 + 4 * take, 700, 2600), 0.6)))


@sound
def human_worker_dig(r, take):
    """The claw bites into the crystal at once, then its small steel joints open for the next bite."""
    chips = [(struck(r, 0.14, r.uniform(1700, 3600), CRYSTAL, 0.02, 0.5), 0.16, r.uniform(0.02, 0.16)) for _ in range(5)]
    crunch = unit(band(noise(r, count(0.12)), 500, 2800)) * grain(r, count(0.12), 90) * decay(count(0.12), 0.04, 0.001)
    joints = [(struck(r, 0.07, hz * vary(r, 0.1), PLATE, 0.011, 0.7), level, late * vary(r, 0.1)) for hz, level, late in ((620, 0.3, 0.24), (760, 0.26, 0.31), (540, 0.34, 0.39))]
    return uneven(mix((struck(r, 0.3, 640 * vary(r, 0.15), CRYSTAL, 0.02, 0.5), 0.6), (crunch, 0.8), (stamp(r, 88, 0.035), 0.6), *chips, *joints), take, 0.12)


# --- Dwarves: the Forge Crawler ---

@sound
def dwarf_worker_roll(r, take):
    """Iron track plates slap down one after another under tons of machine."""
    n = count(2 * PACE)
    bed = unit(band(noise(r, n), 35, 150)) * grain(r, n, 18)
    grit = unit(band(noise(r, n), 180, 900)) * grain(r, n, 45)
    plates = [(clank(r, r.uniform(130, 210), 0.05), r.uniform(0.6, 1), (i + r.uniform(0.1, 0.8)) * 2 * PACE / 3) for i in range(3)]
    return rolled(mix((bed, 1.0), (grit, 0.45), *plates, (np.zeros(n), 1.0)))


@sound
def dwarf_worker_dig(r, take):
    """The drill grinds into the rock: iron teeth bite, slip and bite again. The rock is heard, not what turns the drill."""
    seconds = 0.8
    n = count(seconds)
    rock = unit(band(noise(r, n), 160, 1300)) * grain(r, n, 34)
    deep = unit(band(noise(r, n), 38, 140)) * grain(r, n, 14)
    teeth = [(iron(r, r.uniform(210, 420), 0.045, 0.8), r.uniform(0.3, 0.9), r.uniform(0, seconds - 0.1)) for _ in range(13)]
    shape_ = np.minimum(1, times(n) / 0.02) * np.minimum(1, times(n)[::-1] / 0.18)
    out = mix((rock, 0.9), (deep, 1.0), *teeth, (pebbles(r, seconds, 18, 350, 1500), 0.5))[:n] * shape_
    return uneven(drive(unit(out), 1.6), take, 0.1)


@sound
def dwarf_worker_winch(r, take):
    """The pawl falls, the rope groans tight, and the building comes up a hand's breadth."""
    pawl = [(clank(r, 165 * vary(r, 0.1), 0.06), 0.9, i * 0.27 * vary(r, 0.06)) for i in range(3)]
    rope = unit(creak(r, 0.75, [(0, 30 * vary(r, 0.2)), (1, 12)], 118 * vary(r, 0.12), tau=0.03))
    return uneven(mix(*pawl, (rope, 0.6, 0.04), (chain(r, 0.5, 5, 300), 0.22, 0.05), (stamp(r, 50, 0.09), 0.8, 0.0)), take, 0.1)


# --- Elves: the Wisp Harvester ---

def hum(n, *notes):
    """A soft, living note. Its parts are whole multiples of the lowest, or they would beat like a motor."""
    t = times(n)
    return unit(sum(level * np.sin(math.tau * hz * t + 0.25 * np.sin(math.tau * hz * 2 * t)) for hz, level in notes))


@sound
def elf_worker_glide(r, take):
    """One soft beat of the leafy fins, and the hum that carries it."""
    n = count(2 * PACE)
    air = unit(band(noise(r, n), 180, 900 + 120 * take)) * (0.4 + 0.6 * np.sin(np.pi * np.arange(n) / n) ** 4)
    leaves = unit(band(noise(r, n), 1800, 4200)) * grain(r, n, 40) ** 3
    return rolled(mix((air, 1.0), (leaves, 0.12), (hum(n, (146.8, 1.0), (293.6, 0.3)), 0.4)))


@sound
def elf_worker_dig(r, take):
    """The green beam draws light from the crystal: a low hum that swells and sinks, with a few glints."""
    seconds = 1.0
    n = count(seconds)
    sway = 0.75 + 0.25 * np.sin(math.tau * (2.5 + 0.4 * take) * times(n) + take)
    draw = hum(n, (146.8, 1.0), (293.6, 0.4), (440.4, 0.12)) * sway * swell(n, 0.25, 0.35, 0.4)
    glints = [(struck(r, 0.4, hz * vary(r, 0.01), CRYSTAL, 0.07, 0.3), 0.07, r.uniform(0.15, 0.6)) for hz in r.choice((880, 1174.7, 1318.5, 1760), 3)]
    sap = unit(band(noise(r, n), 250, 800)) * swell(n, 0.25, 0.35, 0.4)
    return mix((draw, 1.0), (sap, 0.16), *glints)
