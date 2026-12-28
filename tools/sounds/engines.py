"""What runs inside the war machines while they walk. Every loop goes round without a seam, because
everything in it is laid on a ring: whatever runs past the end comes back in at the start."""
from book import sound
from synth import *
from weapons import vary

SECONDS = 4.0
N = count(SECONDS)


def ring(r, centre, width):
    """Noise around a pitch, `width` octaves to each side, that joins up by itself."""
    f = np.maximum(np.fft.rfftfreq(N, 1 / SR), 20.0)
    return unit(np.fft.irfft(np.fft.rfft(r.standard_normal(N)) * np.exp(-0.5 * (np.log2(f / centre) / width) ** 2), N))


def wander(r, turns):
    """A slow, aimless line from -1 to 1 with up to `turns` waves in the loop."""
    at = np.arange(N) / N
    return unit(sum(np.sin(math.tau * (k * at + r.uniform())) * r.uniform(0.4, 1) for k in range(1, turns + 1)))


def turning(hz, bend=0.0):
    """How many times something has gone round. It fits the loop a whole number of times; `bend` is how
    far the speed strays, as a share, given as a line that sums to nothing."""
    steady = round(hz * SECONDS) / SECONDS
    stray = np.broadcast_to(bend, N) - np.mean(bend)
    return np.cumsum(steady * (1 + stray)) / SR


def tone(hz, bend=0.0, overtones=(1.0,)):
    round_ = turning(hz, bend)
    return sum(level * np.sin(math.tau * round_ * (i + 1)) for i, level in enumerate(overtones))


def lay(*events):
    """Puts (sound, level, second) events on the ring."""
    out = np.zeros(N)
    for x, level, late in events:
        np.add.at(out, (np.arange(len(x)) + int(late * SR)) % N, x * level)
    return out


def treat(x, how):
    """Runs a filter or an effect as if the loop had always been going round."""
    return how(np.tile(x, 3))[N:2 * N]


def beats(r, many, loose=0.0):
    """Evenly spread moments, each a little early or late."""
    return [(i + r.uniform(-loose, loose)) * SECONDS / many for i in range(many)]


def mastered(x):
    return treat(unit(x), lambda y: high(y, 38))


# --- Humans: turbines and servos ---

def turbine(r, hum, whine, air):
    """A deep electric hum, a whine far above it and the air rushing through."""
    drift = 0.004 * wander(r, 5)
    body = tone(hum, drift, (1.0, 0.7, 0.45, 0.3, 0.2, 0.12))
    beat = tone(hum * 1.012, drift, (0.6, 0.4, 0.2))
    blades = tone(whine, drift, (1.0, 0.0, 0.25)) + 0.6 * tone(whine * 1.499, drift)
    rush = ring(r, air, 0.6) * (0.8 + 0.2 * wander(r, 7))
    return 0.5 * unit(body + beat) + 0.07 * unit(blades) * (0.8 + 0.2 * wander(r, 6)) + 0.3 * rush


def joints(r, many, low_hz, high_hz, seconds):
    """Servos: each limb whirrs up to its place and settles."""
    out = []
    for i, at in enumerate(beats(r, many, 0.06)):
        k = count(seconds)
        up = high_hz * vary(r, 0.08) if i % 2 else high_hz * 0.78 * vary(r, 0.08)
        move = servo(r, seconds, [(0, low_hz), (0.35, up), (0.75, up * 0.92), (1, low_hz * 1.1)], 0.18, 0.2) * swell(k, 0.18, 0.42, 0.4)
        out.append((low(move, 3800), r.uniform(0.75, 1.0), at))
    return lay(*out)


@sound
def human_atlas_engine(r, take):
    """A walking tank: a big slow turbine, and heavy servos."""
    return mastered(turbine(r, 62, 930, 900) + 0.3 * joints(r, 10, 120, 330, 0.34))


@sound
def human_paladin_engine(r, take):
    """A knight's frame: quick, bright and well oiled."""
    return mastered(turbine(r, 98, 1560, 1700) + 0.26 * joints(r, 14, 210, 560, 0.24) + 0.1 * tone(294, 0.004 * wander(r, 4)) * (0.6 + 0.4 * wander(r, 5)))


# --- Dwarves: steam, gears and stone ---

def chuffs(r, many, hz, tau, accent=2):
    """Steam thrown out of a cylinder, over and over, the first of every few the hardest."""
    out = []
    for i, at in enumerate(beats(r, many, 0.02)):
        k = count(0.3)
        breath = unit(moving_noise(r, k, [(0, hz * 2.6 * vary(r, 0.1)), (0.3, hz), (1, hz * 0.6)], 0.8, 0.5)) * decay(k, tau, 0.008)
        push = np.sin(math.tau * hz * 0.2 * times(k)) * decay(k, tau * 0.8, 0.006)
        out.append((breath + 0.8 * push, 1.0 if i % accent == 0 else r.uniform(0.6, 0.72), at))
    return lay(*out)


def boiler(r):
    """Fire and pressure: a dull roar, with a valve that simmers."""
    return ring(r, 95, 0.7) * (0.85 + 0.15 * wander(r, 6)) + 0.09 * ring(r, 4800, 0.4) * (0.7 + 0.3 * wander(r, 9))


def gears(r, teeth, hz, each=0.03):
    """Teeth meeting teeth; one wheel is a little bent, so the grinding comes and goes."""
    bite = lay(*[(struck(r, 0.09, hz * vary(r, 0.12), PLATE, each, 0.75, 0.05), r.uniform(0.5, 1), at) for at in beats(r, teeth, 0.12)])
    grit = ring(r, hz * 2.6, 0.6) * (0.5 + 0.5 * np.sin(math.tau * turning(teeth / SECONDS)))
    bent = 0.65 + 0.35 * np.sin(math.tau * turning(1.5))
    return (unit(bite) + 0.35 * grit) * bent


@sound
def dwarf_behemoth_engine(r, take):
    """A locomotive on legs."""
    rods = lay(*[(struck(r, 0.2, 300 * vary(r, 0.06), BAR, 0.035, 0.5), 1.0, at + 0.09) for at in beats(r, 12, 0.02)])
    return mastered(0.45 * boiler(r) + 0.9 * unit(chuffs(r, 24, 420, 0.055, 4)) + 0.14 * unit(rods))


@sound
def dwarf_tower_engine(r, take):
    """A gun tower hauling itself along: a small steam engine turning far too many gears."""
    return mastered(0.3 * boiler(r) + 0.55 * unit(chuffs(r, 28, 620, 0.035)) + 0.5 * unit(gears(r, 72, 520)) + 0.3 * unit(gears(r, 26, 210, 0.05)))


@sound
def dwarf_iron_golem_engine(r, take):
    """No machine at all: millstones turning over inside it, and the hum of its runes."""
    grains = lay(*[(struck(r, 0.12, r.uniform(150, 420), STONE, 0.02, 0.8, 0.08), r.uniform(0.2, 1) ** 2, r.uniform(0, SECONDS)) for _ in range(170)])
    mill = ring(r, 260, 0.8) * (0.55 + 0.45 * np.sin(math.tau * turning(1.0))) + 0.4 * ring(r, 900, 0.6) * (0.5 + 0.5 * np.sin(math.tau * turning(2.0) + 1))
    runes = tone(82, 0.003 * wander(r, 3), (1.0, 0.35, 0.3, 0.1)) * (0.75 + 0.25 * wander(r, 3))
    return mastered(0.55 * unit(mill) + 0.6 * unit(grains) + 0.16 * unit(runes))


@sound
def dwarf_steam(r, take):
    """A valve that opens as the foot comes down: tsss."""
    seconds = 0.42 * vary(r, 0.15)
    k = count(seconds)
    jet = moving_noise(r, k, [(0, 3000 * vary(r, 0.15)), (0.2, 5200 * vary(r, 0.12)), (1, 2600)], 0.65)
    return mix((unit(jet) * decay(k, seconds / 4.5, 0.012), 1.0), (tick(r, 1300, 0.02), 0.3), (unit(moving_noise(r, k, [(0, 800), (1, 400)], 0.8)) * decay(k, 0.05, 0.006), 0.35))


# --- Orcs: engines nobody should have built ---

def sputter(r, rate, body, misses, rough):
    """A bang for every turn of the crank, some too weak, some missing, some far too strong."""
    many = round(rate * SECONDS)
    k = count(0.16)
    out = []
    for at in beats(r, many, 0.13):
        luck = r.uniform()
        if luck < misses:
            continue
        force = 1.5 if luck > 0.95 else r.uniform(0.5, 1.0)
        f = body * vary(r, 0.07)
        pop = unit(moving_noise(r, k, [(0, 1700 * force), (1, 260)], 1.1, 0.7)) * decay(k, 0.016 * force, 0.001)
        out.append((pop + 1.1 * np.sin(math.tau * f * times(k)) * decay(k, 0.032, 0.002), force, at))
    return treat(unit(lay(*out)), lambda y: drive(y, rough))


def scrap(r, many, hz):
    return lay(*[(struck(r, 0.1, hz * r.uniform(0.7, 1.6), PLATE, 0.016, 0.9, 0.08), r.uniform(0.2, 1) ** 1.5, r.uniform(0, SECONDS)) for _ in range(many)])


@sound
def orc_stomper_engine(r, take):
    """One huge cylinder that keeps missing, in a hull where everything is loose."""
    return mastered(0.8 * unit(sputter(r, 15, 62, 0.12, 2.2)) + 0.24 * unit(scrap(r, 60, 700)) + 0.14 * ring(r, 180, 0.8))


@sound
def orc_dreadmaw_engine(r, take):
    """Smaller, faster and angrier: a snarl with a chain in it."""
    snarl = treat(unit(tone(66, 0.05 * wander(r, 9), [1 / (i + 1) for i in range(14)])), lambda y: low(drive(y, 3), 1500)) * (0.7 + 0.3 * wander(r, 12))
    chain = lay(*[(struck(r, 0.06, r.uniform(1500, 2300), BAR, 0.012), r.uniform(0.4, 1), at) for at in beats(r, 44, 0.15)])
    return mastered(0.6 * unit(sputter(r, 26, 84, 0.07, 2.6)) + 0.4 * unit(snarl) + 0.13 * unit(chain) + 0.1 * unit(scrap(r, 30, 900)))


# --- Elves: nothing with an engine, but trees that were never meant to walk ---

def groans(r, many, hz, slowest, fastest, seconds):
    """Trunks and boughs taking weight, one after another, overlapping."""
    out = []
    for at in beats(r, many, 0.25):
        long = seconds * vary(r, 0.25)
        a, b = r.uniform(slowest, fastest, 2)
        out.append((creak(r, long, [(0, a), (0.45, max(a, b) * 1.3), (1, b * 0.7)], hz * vary(r, 0.3), WOOD, 0.045), r.uniform(0.55, 1.0), at))
    return lay(*out)


@sound
def elf_treant_colossus_engine(r, take):
    """Old wood, deep and slow, and leaves shaken far above."""
    leaves = ring(r, 4200, 0.7) * np.abs(wander(r, 30)) ** 1.3
    return mastered(unit(groans(r, 6, 95, 9, 24, 1.5)) + 0.6 * unit(groans(r, 5, 190, 22, 55, 0.9)) + 0.1 * leaves + 0.2 * ring(r, 85, 0.5) * (0.7 + 0.3 * wander(r, 5)))


@sound
def elf_spore_titan_engine(r, take):
    """A softer trunk, sap and gas moving inside it, and one slow breath."""
    breath = ring(r, 520, 0.6) * (0.5 - 0.5 * np.cos(math.tau * turning(0.5))) ** 2
    wet = lay(*[(bubbles(r, 0.5, 6, 110, 420, 0.05), r.uniform(0.4, 1), at) for at in beats(r, 9, 0.3)])
    return mastered(0.9 * unit(groans(r, 6, 135, 12, 30, 1.2)) + 0.5 * unit(wet) + 0.28 * breath + 0.2 * ring(r, 75, 0.5))
