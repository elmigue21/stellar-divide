"""The siege vehicles: what they fire, and wheels heavier than a worker's. No motor, no echo: weight and iron.
The elves' are giant insects with spore growths on their backs."""
from bodies import dirt, dry_creak, squelch, stamp
from book import sound
from dwarves import chain, clank, iron
from synth import *
from weapons import burn, lightning, makes_way, powder, puff, rattle, rounds, toss, vary
from workers import PACE, grain, pebbles, rolled


def volley(name, one, fade=0.05):
    """The same round over and over, each a little different and a little quieter."""
    return [(one(i), 1 - fade * i, t) for i, t in enumerate(rounds(name))]


def let_go(r, hz, rope):
    """A throwing arm: the hook slips, the rope runs, the arm slams into its stop."""
    k = vary(r)
    return mix((struck(r, 0.1, rope * 2 * k, WOOD, 0.02, 0.8), 0.5), (dry_creak(r, 0.12, 60, 160, rope * k), 0.35), (whoosh(r, 0.3, 300, 1500, 0.35, 0.7), 0.7),
               (stamp(r, hz * k, 0.12, 0.3, 700), 1.0, 0.1), (struck(r, 0.3, hz * 2.6 * k, WOOD, 0.05, 0.7), 0.7, 0.1))


# --- Humans ---

@sound
def human_hailstorm(r, take):
    """Barrels turning: a dense, dry ripple with brass falling out of it."""
    shots = volley("human_hailstorm", lambda i: mix((blast(r, 0.16, 96 * vary(r, 0.04), 6000, 0.05, 1.2, 2.4), 1.0), (thump(0.14, 130, 60, 0.03), 0.5)), 0.02)
    brass = [(struck(r, 0.1, r.uniform(2400, 3400), BAR, 0.014), 0.05, t + 0.1) for t in rounds("human_hailstorm")[::2]]
    return mix(*shots, *brass, (stamp(r, 62, 0.08), 0.5))


@sound
def human_howitzer(r, take):
    """One blow you feel in your stomach, then the barrel sliding back onto its stop."""
    shot = mix((stamp(r, 40, 0.16, 0.3, 800), 1.0), (blast(r, 0.7, 52 * vary(r), 3200, 0.2, 1.2, 3.0), 1.0), (clank(r, 150 * vary(r), 0.04), 0.4, 0.12))
    return makes_way(shot, "human_howitzer")


@sound
def human_skyguard(r, take):
    """Four slim rockets, each a slap and a tear of air."""
    return makes_way(mix(*volley("human_skyguard", lambda i: mix((blast(r, 0.24, 92 * vary(r), 4600, 0.07, 1.0, 2.2), 0.9), (burn(r, 0.4, 4400 * vary(r, 0.1), 0.15), 0.8, 0.01)))), "human_skyguard")


# --- Elves ---

@sound
def elf_thornsower(r, take):
    """Dry pods bursting in a row, each throwing out a handful of thorns."""
    def pod(i):
        k = vary(r, 0.14)
        return mix((struck(r, 0.09, 430 * k, WOOD, 0.018, 0.8), 0.9), (whoosh(r, 0.14, 5600 * k, 2400 * k, 0.1, 0.45), 0.6), (thump(0.14, 190 * k, 80, 0.03), 0.6))
    return mix(*volley("elf_thornsower", pod, 0.03))


@sound
def elf_bloatback(r, take):
    """A sac as big as a house squeezes: skin strains, then a deep wet push of air throws the spore out."""
    k = (1.0, 0.9, 1.12)[take] * vary(r, 0.03)
    skin = creak(r, 0.16, [(0, 50), (1, 120)], 170 * k)
    push = moving_noise(r, count(0.45), [(0, 900 * k), (0.3, 420 * k), (1, 200)], 1.0, 0.6) * decay(count(0.45), 0.1, 0.012)
    return makes_way(mix((skin, 0.3), (thump(0.5, 150 * k, 40 * k, 0.12), 1.0, 0.05), (push, 0.9, 0.05), (squelch(r, 0.3, 360 * k), 0.7, 0.06)), "elf_bloatback")


@sound
def elf_skystalk(r, take):
    """A blossom coughs four spores at the sky, each with a snap of its stalk."""
    def spit(i):
        k = (1.0, 0.86, 1.15)[take] * vary(r, 0.06)
        return mix((puff(r, 0.8 * k), 1.0), (struck(r, 0.08, 520 * k, WOOD, 0.018, 0.8), 0.6), (thump(0.2, 180 * k, 66, 0.045), 0.9))
    return makes_way(mix(*volley("elf_skystalk", spit, 0.06)), "elf_skystalk")


# --- Dwarves ---

@sound
def dwarf_grapeshot_wagon(r, take):
    """Short iron barrels full of shot, one after another."""
    def barrel(i):
        k = vary(r, 0.06)
        return mix((powder(r, 0.34, 74 * k, 3800, 0.1), 1.0), (iron(r, 205 * k, 0.07), 0.5, 0.005), (rattle(r, 0.12, 6, 700, 1700, STONE, 0.01), 0.3, 0.02))
    return mix(*volley("dwarf_grapeshot_wagon", barrel, 0.06))


@sound
def dwarf_earthshaker(r, take):
    """A mortar as wide as a well: the ground takes the blow before the bang is over."""
    k = vary(r, 0.04)
    return makes_way(mix((stamp(r, 34, 0.2, 0.35, 600), 1.0), (powder(r, 0.9, 44 * k, 1900, 0.26), 1.0), (iron(r, 78 * k, 0.2, 0.7), 0.7, 0.01), (clank(r, 130 * k, 0.05), 0.4, 0.24)), "dwarf_earthshaker")


@sound
def dwarf_stormcaller(r, take):
    """Lightning off an iron rod, with the breech slamming under it."""
    return mix(*volley("dwarf_stormcaller", lambda i: mix((lightning(r, 0.24), 0.9), (clank(r, 128 * vary(r), 0.06), 0.9), (thump(0.35, 105, 42, 0.08), 1.0)), 0.12))


# --- Orcs ---

@sound
def orc_fire_hog(r, take):
    """A wide gout of burning oil out of two rusty snouts."""
    lasts = rounds("orc_fire_hog")[-1] + 0.4
    n = count(lasts)
    jet = moving_noise(r, n, [(0, 380), (0.15, 950 * vary(r)), (0.5, 760), (1, 300)], 1.3, 0.8)
    lick = 0.55 + 0.45 * np.abs(unit(low(r.standard_normal(n), 16)))
    return mix((unit(jet * lick) * swell(n, 0.06, 0.56, 0.38), 1.0), (clank(r, 210 * vary(r), 0.04), 0.5), (thump(0.4, 92, 42, 0.1), 0.9, 0.01), (rattle(r, 0.3, 5, 400, 1000, PLATE, 0.014), 0.2, 0.06))


@sound
def orc_skull_hurler(r, take):
    """Chains, a beam as thick as an orc, and a rock on its way."""
    return makes_way(mix((let_go(r, 46, 190), 1.0), (chain(r, 0.22, 6, 480), 0.35), (rattle(r, 0.25, 6, 350, 900, PLATE, 0.018), 0.3, 0.14)), "orc_skull_hurler")


@sound
def orc_sky_basher(r, take):
    """Pipes banging away at the sky, none of them in time or in tune."""
    def pipe(i):
        k = vary(r, 0.18)
        return mix((blast(r, 0.26, 82 * k, 3600, 0.08, 1.0, 5.0), 1.0), (struck(r, 0.16, 300 * k, PLATE, 0.035, 0.85, 0.07), 0.45))
    return mix(*volley("orc_sky_basher", pipe, 0.03))


# --- Driving: as heavy as the workers' machines twice over ---

def bed(r, low_hz, high_hz, coarse):
    n = count(2 * PACE)
    return unit(band(noise(r, n), low_hz, high_hz)) * grain(r, n, coarse)


@sound
def human_vehicle_roll(r, take):
    """Six wide tyres with tons on them."""
    return rolled(mix((bed(r, 40, 240, 16), 1.0), (bed(r, 500, 2200, 50), 0.22), (pebbles(r, 2 * PACE, 12 + 3 * take, 500, 1800), 0.5)))


@sound
def elf_vehicle_step(r, take):
    """Three hard claws after one another, and the shell they carry rubbing plate on plate."""
    k = (1.0, 0.9, 1.1, 0.96)[take]
    claws = [(mix((struck(r, 0.07, 620 * k * vary(r, 0.12), WOOD, 0.014, 0.85), 0.7), (dirt(r, 0.09, 1900, 0.016), 0.5), (thump(0.1, 120, 62, 0.02), 0.9)), r.uniform(0.7, 1), i * 0.045 * vary(r, 0.25)) for i in range(3)]
    return uneven(mix(*claws, (dry_creak(r, 0.14, 80, 120, 420 * k), 0.12, 0.03)), take, 0.15)


@sound
def dwarf_vehicle_roll(r, take):
    """Iron rims grinding stone to flour."""
    rims = [(clank(r, r.uniform(95, 160), 0.05), r.uniform(0.5, 1), (i + r.uniform(0.1, 0.8)) * 2 * PACE / 3) for i in range(3)]
    return rolled(mix((bed(r, 30, 130, 14), 1.0), (bed(r, 160, 700, 36), 0.5), *rims))


@sound
def orc_vehicle_roll(r, take):
    """Spiked drums and loose plates."""
    loose = [(struck(r, 0.12, r.uniform(260, 620), PLATE, 0.02, 0.8, 0.08), r.uniform(0.3, 0.7), r.uniform(0.02, 2 * PACE - 0.13)) for _ in range(4)]
    return rolled(mix((bed(r, 38, 190, 12), 1.0), (bed(r, 300, 1400, 44), 0.35), (stamp(r, 70 * vary(r, 0.1), 0.05), 0.6, 0.12), *loose))
