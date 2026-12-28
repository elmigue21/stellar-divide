"""Everything dwarven: thick iron with real mass. Metal that is struck low, rings densely and is damped at once,
so that it is heavy instead of tinny; the bigger the thing, the lower and longer."""
from book import family, sound
from bodies import CRIES, collapse, dirt, drop, grinding, groan, stomp
from synth import *
from voices import rune, speak
from weapons import lightning, makes_way, powder, rounds, steam, toss, vary


# --- Iron: these stand in for the longer ringing ones in synth.py. Dwarven iron comes in blocks. ---

RINGING = iron


def iron(r, hz, tau=0.08, bright=0.84):
    """A block of iron: a blunt knock that is over almost at once."""
    return RINGING(r, hz, tau * 0.5, bright * 0.9)


def clank(r, hz, tau=0.06):
    """One slab slamming onto another. It doesn't bounce."""
    return mix((iron(r, hz, tau), 1.0), (iron(r, hz * 0.62, tau * 1.2), 0.6), (thump(0.2, min(hz * 1.3, 190), max(hz * 0.45, 42), 0.035), 0.8), (tick(r, 1500, 0.012), 0.2))


def anvil(r, hz, tau=0.12):
    """A hammer on an anvil, with the block of iron moving under it."""
    return mix((iron(r, hz, tau, 0.88), 1.0), (iron(r, hz * 0.5, tau * 1.2, 0.7), 0.7), (thump(0.3, 150, 58, 0.05), 0.7), (tick(r, 3000, 0.01), 0.4))


def chain(r, seconds, many, hz=620):
    """Links as thick as an arm, dragged over an edge."""
    return mix(*[(iron(r, hz * r.uniform(0.75, 1.5), 0.016, 0.75), r.uniform(0.4, 1), i * seconds / many * vary(r, 0.12)) for i in range(many)])


def shut(r, hz=190):
    """A breech or a bolt: it slides home, and locks."""
    k = count(0.1)
    slide = moving_noise(r, k, [(0, 700), (1, 1500)], 0.6, 0.3) * swell(k, 0.5, 0.2, 0.3)
    return mix((unit(slide), 0.3), (clank(r, hz * 1.5, 0.03), 0.6, 0.01), (clank(r, hz, 0.055), 1.0, 0.1), (thump(0.2, 130, 60, 0.04), 0.6, 0.1))


def slam(r, hz, tau, knock=0.7, bright=900):
    """Tons of iron dropped flat: one dead blow at one pitch. No glide, no ring and nothing after it."""
    k = count(tau * 5)
    body = thump(tau * 5, hz * 1.35, hz, tau, 0.008) + 0.8 * thump(tau * 5, hz * 2.6, hz * 2.2, tau * 0.6, 0.008)
    slap = unit(low(noise(r, k, 0.3), bright * vary(r, 0.2))) * decay(k, 0.016, 0.001)
    return unit(drive(mix((unit(body), 1.0), (slap, knock), (RINGING(r, hz * 3.1 * vary(r, 0.12), 0.016, 0.7), 0.55)), 1.8))


def footfall(r, take, hz, tau, knock=0.7):
    """Four feet that differ in weight and in how hard the ground is."""
    return slam(r, hz * (0.88, 1.0, 1.2, 1.06)[take], tau * (1.1, 0.8, 0.9, 1.2)[take], knock * (1.0, 1.9, 0.4, 0.8)[take], (800, 1300, 420, 2400)[take])


# --- Footsteps. Plates and mail, each only for an instant, or a company on the march would never stop ringing. ---

def tread(r, take, low_hz, tau, plate, plate_tau, *more):
    low_hz *= (1.0, 0.92, 1.0, 1.3)[take]
    foot = mix((thump(tau * 5 + 0.05, low_hz * 2.3 * vary(r, 0.14), low_hz, tau), 1.0), (clank(r, plate * vary(r, 0.12), plate_tau), 0.75, 0.004), *more)
    foot = mix((foot, 1.0), (low(noise(r, count(0.08)), 1400) * decay(count(0.08), 0.014, 0.001), (0.1, 1.2, 0.3, 0.0)[take]))
    return uneven(foot, take, 0.2)


@sound
def dwarf_worker_step(r, take):
    return tread(r, take, 74, 0.026, 520, 0.018, (dirt(r, 0.1, 1500, 0.02), 0.45))


@sound
def dwarf_light_step(r, take):
    """An iron boot, heel and sole at once."""
    return tread(r, take, 54, 0.045, 390, 0.024, (dirt(r, 0.1, 1500, 0.02), 0.3))


@sound
def dwarf_heavy_step(r, take):
    """Slabs of plate, one sliding over the next."""
    return tread(r, take, 44, 0.075, 230, 0.042, (clank(r, 340, 0.026), 0.35, 0.05), (dirt(r, 0.14, 900, 0.03), 0.25))


@sound
def dwarf_mech_step(r, take):
    return footfall(r, take, 44, 0.075)


@sound
def dwarf_behemoth_step(r, take):
    """The heaviest foot there is: a block of iron the size of a cart."""
    return footfall(r, take, 38, 0.09, 0.8)


@sound
def dwarf_iron_golem_step(r, take):
    """A boulder set down on boulders, once."""
    return mix((footfall(r, take, 41, 0.08, 0.9), 1.0), (struck(r, 0.12, 190 * vary(r, 0.2), STONE, 0.02, 0.6), 0.5))


@sound
def dwarf_tower_step(r, take):
    """A gun tower on the march: a block of stone in an iron shoe."""
    return footfall(r, take, 47, 0.07, 0.6)


# --- Fighters: the air, what they swing, and the iron they wear ---

def cut(r, seconds, lo, hi, peak=0.5):
    return whoosh(r, seconds, lo, hi, peak, 0.7)


FIGHTS = {
    "dwarf_worker_swing": lambda r: [(cut(r, 0.24, 300, 1900), 0.9), (clank(r, 480, 0.025), 0.35, 0.07)],
    # An axe and a shield that knocks against the breastplate.
    "dwarf_ironguard_chop": lambda r: [(cut(r, 0.26, 260, 1700, 0.4), 1.0), (clank(r, 330, 0.05), 0.6, 0.075)],
    "dwarf_ironguard_thrust": lambda r: [(cut(r, 0.2, 340, 2300), 1.0), (clank(r, 400, 0.04), 0.55, 0.06)],
    # Two axes: one ring runs into the other, over burning runes.
    "dwarf_rune_berserker_slash": lambda r: [(cut(r, 0.24, 360, 2600, 0.35), 0.8), (cut(r, 0.24, 420, 3000, 0.4), 0.6, 0.07), (iron(r, 470, 0.07), 0.5, 0.05), (iron(r, 590, 0.06), 0.4, 0.12), (rune(r, 0.35, 294), 0.3)],
    "dwarf_rune_berserker_chop": lambda r: [(cut(r, 0.26, 300, 2200, 0.35), 0.9), (iron(r, 430, 0.08), 0.55, 0.075), (iron(r, 520, 0.06), 0.45, 0.1), (rune(r, 0.35, 262), 0.3)],
    # A steam hammer: the piston slams the head forward.
    "dwarf_mountainbreaker_chop": lambda r: [(cut(r, 0.34, 170, 1100, 0.28), 1.0), (shut(r, 200), 0.7), (steam(r, 0.3, 3000), 0.3, 0.09)],
    # A door with a dwarf behind it.
    "dwarf_bulwark_thrust": lambda r: [(cut(r, 0.36, 130, 900, 0.33), 0.9), (iron(r, 126, 0.11, 0.78), 0.9, 0.1), (clank(r, 260, 0.05), 0.45, 0.02)],
    # A staff of black iron, humming with runes.
    "dwarf_runewarden_slash": lambda r: [(cut(r, 0.4, 230, 1700, 0.29), 0.9), (iron(r, 215, 0.13, 0.7), 0.6, 0.08), (rune(r, 0.5, 147), 0.5)],
    "dwarf_runewarden_thrust": lambda r: [(cut(r, 0.26, 300, 2100, 0.45), 0.9), (iron(r, 245, 0.11, 0.7), 0.65, 0.09), (rune(r, 0.45, 165), 0.5)],
    "dwarf_iron_golem_chop": lambda r: [(cut(r, 0.5, 90, 700, 0.28), 1.0), (grinding(r, 0.45, 24, 50), 0.6), (iron(r, 92, 0.17, 0.75), 0.75, 0.1), (rune(r, 0.6, 65), 0.35)],
}
for _name, _layers in FIGHTS.items():
    family(_name, lambda r, take, layers=_layers: uneven(room(r, mix(*layers(r)), 0.35, 0.1, 2400), take, 0.07))


def hit_iron(r, stuff):
    """A thick axe head: it bites, and the whole of it shudders."""
    under = {"metal": (clank(r, 210, 0.07), 0.8, 0.003), "wood": (struck(r, 0.25, 190 * vary(r, 0.15), WOOD, 0.045, 0.75), 0.9, 0.003), "flesh": (squelch(r, 0.18, 620), 0.7, 0.003)}[stuff]
    much = {"metal": 1.0, "wood": 0.6, "flesh": 0.5}[stuff]
    return mix((iron(r, 340 * vary(r, 0.12), 0.085), much), under, (tick(r, 3000, 0.012), 0.6))


def hit_anvil(r, stuff):
    """A hammer or a shield as heavy as a door."""
    under = {"metal": (clank(r, 118, 0.1), 0.8, 0.002), "wood": (struck(r, 0.3, 130 * vary(r, 0.15), WOOD, 0.055, 0.75), 0.9, 0.002), "flesh": (squelch(r, 0.22, 420), 0.6, 0.002)}[stuff]
    much = {"metal": 1.0, "wood": 0.6, "flesh": 0.5}[stuff]
    return mix((anvil(r, 235 * vary(r, 0.12), 0.11), much), under)


for _how, _maker in {"iron": hit_iron, "anvil": hit_anvil}.items():
    for _stuff in ("metal", "flesh", "wood"):
        family(f"hit_{_how}_{_stuff}", lambda r, take, m=_maker, s=_stuff: uneven(room(r, m(r, s), 0.35, 0.1, 2400), take, 0.07))


@sound
def dwarf_windup(r, take):
    """A ratchet, tooth by tooth, each a little heavier."""
    teeth = [(clank(r, 250 * (1 - 0.04 * i), 0.026), 0.5 + i * 0.12, i * 0.075 * vary(r, 0.12)) for i in range(4 + take % 2)]
    return uneven(mix(*teeth), take, 0.1)


# --- Guns: a bang inside a thick iron barrel. Nothing is heard after the shot. ---

@sound
def dwarf_thunderer(r, take):
    k = vary(r)
    return room(r, mix((powder(r, 0.45, 90 * k, 4200, 0.14), 1.0), (iron(r, 290 * k, 0.05), 0.45, 0.006)), 0.5, 0.16, 2800)


@sound
def dwarf_longshot(r, take):
    """Runes light up in a row along the barrel, a slug leaves faster than sound and the rail rings like a girder."""
    k = vary(r, 0.03)
    return room(r, mix((blast(r, 0.6, 72 * k, 7500, 0.2, 1.7, 2.6), 1.0), (iron(r, 365 * k, 0.16, 0.9), 0.65, 0.004), (rune(r, 0.6, 196 * k), 0.3)), 0.9, 0.24, 3400)


@sound
def dwarf_bombardier(r, take):
    k = vary(r)
    launch = mix((iron(r, 165 * k, 0.09), 1.0), (powder(r, 0.4, 74 * k, 2000, 0.12), 0.8), (toss(r, 0.5, 700 * k), 0.2, 0.08))
    return room(r, makes_way(launch, "dwarf_bombardier"), 0.5, 0.12, 2400)


@sound
def dwarf_siegebreaker(r, take):
    k = vary(r)
    return room(r, makes_way(mix((powder(r, 0.9, 52 * k, 3000, 0.34), 1.0), (iron(r, 142 * k, 0.12), 0.6, 0.008)), "dwarf_siegebreaker"), 0.5, 0.12, 2400)


@sound
def dwarf_behemoth(r, take):
    """Two great guns, one after the other, and a hull that takes the kick."""
    k = vary(r, 0.04)
    booms = [(mix((powder(r, 1.1, (42 + 5 * i) * k, 2700, 0.45), 1.0), (iron(r, (84 + 14 * i) * k, 0.18), 0.6, 0.008)), 1.0 - 0.12 * i, t) for i, t in enumerate(rounds("dwarf_behemoth"))]
    return room(r, makes_way(mix(*booms), "dwarf_behemoth"), 0.5, 0.12, 2400)


@sound
def dwarf_stonebreaker_cannon(r, take):
    """It throws a boulder: stone grinding up an iron bore, and a ring as deep as a well."""
    k = vary(r)
    grind = [(struck(r, 0.12, r.uniform(240, 700), STONE, 0.02, 0.8), r.uniform(0.3, 0.5), 0.02 + i * 0.022) for i in range(7)]
    launch = mix((powder(r, 0.45, 62 * k, 1500, 0.14), 1.0), *grind, (iron(r, 108 * k, 0.19, 0.88), 0.9, 0.01), (toss(r, 0.6, 600), 0.2, 0.1))
    return room(r, makes_way(launch, "dwarf_stonebreaker_cannon"), 0.5, 0.12, 2400)


@sound
def dwarf_stormhammer_battery(r, take):
    """A hammer the size of a house falls on an iron coil. The lightning is a growl behind it."""
    k = vary(r, 0.05)
    growl = low(unit(lightning(r, 0.6)), 750, 4)
    return low(room(r, mix((stomp(r, 40, 0.2), 1.0), (anvil(r, 92 * k, 0.17), 1.0, 0.003), (unit(growl), 0.55, 0.005), (iron(r, 58 * k, 0.2, 0.7), 0.5, 0.003)), 0.8, 0.2, 1500), 2200)


# --- Falling ---

def armour(r, pieces, hz, begin, spread):
    """Plate hitting the ground piece by piece, the largest first."""
    return [(clank(r, hz * (1 + 0.28 * i) * vary(r, 0.1), 0.085 / (1 + 0.3 * i)), 1.0 / (1 + 0.45 * i), begin + spread * (i / pieces) ** 0.8 * vary(r, 0.15)) for i in range(pieces)]


@sound
def dwarf_light_death(r, take):
    return room(r, mix((speak(r, CRIES[take], 115, 0.85, 0.45, 0.15), 0.6), (drop(r, "metal"), 0.8, 0.36), *armour(r, 5, 205, 0.38, 0.45)), 0.45, 0.13, 2600)


@sound
def dwarf_heavy_death(r, take):
    return room(r, mix((speak(r, CRIES[take], 88, 0.74, 0.55, 0.15, 1.3), 0.45), (drop(r, "metal"), 0.9, 0.6), (thump(0.5, 95, 38, 0.13), 0.9, 0.6), *armour(r, 6, 118, 0.6, 0.7)), 0.55, 0.15, 2400)


@sound
def dwarf_mech_death(r, take):
    """The boiler goes, and then tons of iron come down one after another."""
    k = vary(r)
    n = count(1.2)
    vapour = moving_noise(r, n, [(0, 4200), (1, 1500)], 0.9) * swell(n, 0.04, 0.3, 0.66)
    return room(r, mix((blast(r, 0.9, 48, 3000, 0.4, 0.9, 3.2), 0.9), (unit(vapour), 0.2, 0.1), (groan(r, 1.2, 130 * k, 88 * k, 44 * k), 0.55, 0.1), *armour(r, 9, 66 * k, 0.45, 1.3),
                       (thump(0.9, 80, 30, 0.24), 1.0, 0.85), (chain(r, 0.4, 4, 260), 0.2, 0.9)), 1.1, 0.2, 2200)


@sound
def dwarf_collapse(r, take):
    """Halls of stone, but it is the iron in them that is heard: girders, plates and the great door."""
    k = vary(r)
    return room(r, mix(*collapse(r, "stone", 90, 2000), (groan(r, 1.4, 58 * k, 92 * k, 40 * k), 0.7, 0.1), *[(x, 0.75 * level, late) for x, level, late in armour(r, 10, 58 * k, 0.35, 1.6)],
                       (iron(r, 44, 0.4, 0.8), 0.8, 1.25)), 1.2, 0.2, 2000)


# --- Building and being ready ---

@sound
def dwarf_place(r, take):
    """A marker driven into the ground with one blow."""
    return room(r, uneven(mix((anvil(r, 260, 0.09), 1.0), (dirt(r, 0.15, 900, 0.03), 0.4, 0.005)), take, 0.08), 0.35, 0.1, 2600)


@sound
def dwarf_build(r, take):
    """A winch as big as a house: the pawl drops, chain runs, and now and then a hammer falls."""
    k = vary(r)
    pawl = [(clank(r, 215 * k, 0.04), 0.9, i * 0.15) for i in range(5)]
    grind = moving_noise(r, count(0.8), [(0, 190), (1, 260)], 0.8, 0.8) * swell(count(0.8), 0.15, 0.6, 0.25)
    return room(r, uneven(mix(*pawl, (chain(r, 0.7, 10, 520), 0.35), (unit(grind), 0.5), (anvil(r, 300 * k, 0.1), 0.8, (0.33, 0.48, 0.63, 0.18)[take])), take, 0.07), 0.45, 0.14, 2400)


@sound
def dwarf_built(r, take):
    """The great door falls shut, and two bolts go home."""
    return room(r, mix((iron(r, 66, 0.3, 0.82), 1.0), (thump(0.7, 95, 36, 0.17), 1.0), (shut(r, 150), 0.8, 0.26), (shut(r, 128), 0.9, 0.5), (rune(r, 0.8, 146.8), 0.2, 0.5)), 0.8, 0.2, 2400)


@sound
def dwarf_trained(r, take):
    """A gate goes up on its chain, and a fist strikes a breastplate."""
    return room(r, uneven(mix((chain(r, 0.3, 7, 560), 0.45), (shut(r, 185), 0.6, 0.12), (anvil(r, 190, 0.13), 1.0, 0.36)), take, 0.07), 0.5, 0.15, 2400)


@sound
def dwarf_researched(r, take):
    """Three blows on the anvil, and the runes in the iron light up."""
    blows = [(anvil(r, hz, 0.15), level, t) for hz, level, t in ((220, 0.7, 0.0), (247, 0.8, 0.24), (165, 1.0, 0.5))]
    return room(r, mix(*blows, (rune(r, 1.1, 146.8), 0.45, 0.5), (rune(r, 0.9, 220), 0.3, 0.7)), 0.9, 0.22, 2800)


# --- War machines setting off and stopping ---

@sound
def dwarf_mech_start(r, take):
    """A bolt as thick as a leg is thrown, and the whole weight leans forward."""
    return uneven(mix((slam(r, 95, 0.03), 0.6), (slam(r, 44, 0.09), 1.0, 0.2)), take, 0.15)


@sound
def dwarf_mech_stop(r, take):
    """Tons settle, and the bolt falls back."""
    return uneven(mix((slam(r, 41, 0.1), 1.0), (slam(r, 88, 0.03), 0.5, 0.24)), take, 0.15)