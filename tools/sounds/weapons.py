"""Every weapon, by race. Blades and fists carry the swing only; what they land on is in impacts.py."""
from book import sound
from synth import *
from voices import rune, speak, PHRASES


def vary(r, amount=0.06):
    return r.uniform(1 - amount, 1 + amount)


# --- Humans: plasma, rails and disciplined cannon fire ---

def plasma(r, seconds, hz):
    """The crackling hum of a hot blade as it sweeps past."""
    n = count(seconds)
    f = curve(n, (0, hz * 0.8), (0.4, hz * 1.35), (1, hz * 0.75), log=True)
    hum = fm(n, f, 1.005, 2.2) + 0.5 * fm(n, f * 2, 3.01, 1.4)
    spit = high(noise(r, n), 3000) * (np.abs(unit(low(r.standard_normal(n), 60))) ** 3)
    return unit(low(hum, 3800) + 0.8 * spit) * swell(n, 0.35, 0.1, 0.55)


@sound
def human_blade(r, take):
    k = vary(r)
    return mix((whoosh(r, 0.3, 500, 2600 * k, 0.35), 0.8), (plasma(r, 0.34, 135 * k), 0.75),
               (moving_noise(r, count(0.18), [(0, 6500), (1, 2500)], 0.9) * decay(count(0.18), 0.04), 0.45, 0.09))


@sound
def human_ram(r, take):
    k = vary(r)
    piston = moving_noise(r, count(0.2), [(0, 3000), (1, 900)], 0.9) * decay(count(0.2), 0.05, 0.004)
    return mix((servo(r, 0.22, [(0, 140 * k), (0.6, 420 * k), (1, 200 * k)]) * swell(count(0.22), 0.3, 0.3, 0.4), 0.4),
               (piston, 0.5, 0.06), (whoosh(r, 0.32, 160, 700 * k, 0.4, 0.9), 0.9), (thump(0.3, 150 * k, 50, 0.07), 0.8, 0.1))


@sound
def human_rifle(r, take):
    k = vary(r)
    zap = fm(count(0.12), curve(count(0.12), (0, 2600 * k), (0.4, 700), (1, 240), log=True), 1.41, 2.0) * decay(count(0.12), 0.03)
    return room(r, mix((blast(r, 0.3, 120 * k, 7000, 0.12, 1.2, 2.2), 1.0), (zap, 0.5), (struck(r, 0.12, 1500, BAR, 0.02), 0.12, 0.05)), 0.35, 0.16, 5000)


@sound
def human_rail(r, take):
    k = vary(r, 0.04)
    n = count(0.5)
    ring = fm(n, curve(n, (0, 3400 * k), (0.08, 950 * k), (1, 610 * k), log=True), 2.76, 1.6) * decay(n, 0.11)
    return room(r, mix((blast(r, 0.6, 85 * k, 9000, 0.24, 1.7, 2.6), 1.0), (ring, 0.45), (whoosh(r, 0.35, 6000, 1500, 0.05), 0.4)), 0.9, 0.28, 5000)


@sound
def human_suppressor(r, take):
    shots = [(blast(r, 0.22, 105 * vary(r, 0.03), 5200, 0.09, 1.1, 2.4), r.uniform(0.85, 1.0), i * 0.072) for i in range(4)]
    casings = [(struck(r, 0.12, r.uniform(2600, 3600), BAR, 0.02), 0.08, 0.16 + i * 0.07) for i in range(3)]
    return room(r, mix(*shots, *casings), 0.4, 0.18, 4000)


@sound
def human_scatter(r, take):
    """A breacher's scattergun, fired with the muzzle against the target."""
    k = vary(r)
    pump = [(struck(r, 0.12, 700, PLATE, 0.025, 0.7), 0.25, 0.26), (struck(r, 0.12, 860, PLATE, 0.025, 0.7), 0.25, 0.35)]
    return room(r, mix((blast(r, 0.5, 88 * k, 6500, 0.17, 1.3, 3.0), 1.0), (whoosh(r, 0.2, 500, 1500, 0.3), 0.3), *pump), 0.4, 0.16, 3600)


@sound
def human_rocket(r, take):
    """Four tubes on one shoulder: a cough, then the rocket is gone."""
    k = vary(r)
    n = count(0.75)
    burn = moving_noise(r, n, [(0, 900), (0.15, 3200 * k), (1, 700)], 1.0, 0.4) * swell(n, 0.05, 0.2, 0.75)
    return room(r, mix((blast(r, 0.6, 66 * k, 3400, 0.22, 0.9, 2.6), 1.0), (unit(burn), 0.85, 0.02), (struck(r, 0.3, 230 * k, PLATE, 0.06), 0.25, 0.01)), 0.9, 0.24, 3400)


@sound
def human_flame(r, take):
    n = count(0.85)
    fire = moving_noise(r, n, [(0, 500), (0.15, 1500 * vary(r)), (0.6, 900), (1, 350)], 1.2, 0.7)
    roll = 0.6 + 0.4 * unit(low(r.standard_normal(n), 28))
    return mix((unit(fire * roll) * swell(n, 0.09, 0.35, 0.56), 1.0), (thump(0.4, 95, 45, 0.12), 0.7, 0.02), (tick(r, 4200, 0.03), 0.5),
               (high(noise(r, n), 5000) * swell(n, 0.05, 0.3, 0.6), 0.18))


@sound
def human_mech_gun(r, take):
    k = vary(r, 0.04)
    first, second = blast(r, 0.9, 52 * k, 3800, 0.45, 1.2, 3.0), blast(r, 0.9, 58 * k, 3600, 0.45, 1.0, 3.0)
    return room(r, mix((first, 1.0), (second, 0.85, 0.11), (struck(r, 0.6, 135, PLATE, 0.14), 0.35, 0.02),
                       (servo(r, 0.4, [(0, 260), (1, 110)]) * swell(count(0.4), 0.2, 0.4, 0.4), 0.16, 0.4)), 1.2, 0.26, 2600)


@sound
def human_mech_blade(r, take):
    k = vary(r)
    return mix((whoosh(r, 0.55, 120, 900 * k, 0.4, 1.0), 1.0), (plasma(r, 0.6, 72 * k), 0.9), (thump(0.5, 110, 40, 0.14), 0.8, 0.18),
               (servo(r, 0.4, [(0, 95), (0.5, 230), (1, 120)]) * swell(count(0.4), 0.2, 0.4, 0.4), 0.3),
               (moving_noise(r, count(0.3), [(0, 5000), (1, 1500)], 1.0) * decay(count(0.3), 0.07), 0.4, 0.2))


@sound
def human_turret(r, take):
    k = vary(r)
    return room(r, mix((blast(r, 0.6, 74 * k, 5200, 0.28, 1.4, 2.8), 1.0), (struck(r, 0.4, 320 * k, PLATE, 0.09), 0.3, 0.008)), 0.8, 0.22, 3600)


@sound
def human_flak(r, take):
    shots = [(blast(r, 0.4, 82 * vary(r), 6000, 0.17, 1.4, 2.4), 1.0, 0.0), (blast(r, 0.4, 88 * vary(r), 5600, 0.17, 1.2, 2.4), 0.85, 0.12)]
    return room(r, mix(*shots, (whoosh(r, 0.4, 1200, 4000, 0.3), 0.25, 0.06)), 1.0, 0.3, 4500)


# --- Elves: claws, thorns, spores and roots ---

@sound
def elf_claw(r, take):
    rakes = [(whoosh(r, 0.17, 1400, 5200 * vary(r, 0.12), 0.35, 0.5), 0.8, i * 0.032) for i in range(3)]
    return mix(*rakes, (creak(r, 0.14, [(0, 140), (1, 260)], 900 * vary(r)), 0.35, 0.02), (struck(r, 0.35, 1760, CRYSTAL, 0.07, 0.35), 0.1, 0.05))


@sound
def elf_branch(r, take):
    k = vary(r)
    return mix((whoosh(r, 0.36, 260, 1500 * k, 0.45, 0.8), 1.0), (creak(r, 0.3, [(0, 40), (0.6, 110), (1, 50)], 260 * k), 0.55),
               (whoosh(r, 0.3, 3000, 7000, 0.5), 0.25, 0.04), (thump(0.25, 130, 60, 0.06), 0.45, 0.14))


@sound
def elf_spore(r, take):
    k = vary(r, 0.1)
    n = count(0.16)
    pop = np.sin(math.tau * np.cumsum(curve(n, (0, 190 * k), (0.3, 520 * k), (1, 330 * k), log=True)) / SR) * decay(n, 0.035, 0.003)
    puff = moving_noise(r, count(0.3), [(0, 2600), (1, 900)], 0.8) * decay(count(0.3), 0.07, 0.006)
    return room(r, mix((pop, 1.0), (puff, 0.6, 0.01), (bubbles(r, 0.25, 5, 500, 1500, 0.02), 0.25, 0.05)), 0.35, 0.15)


@sound
def elf_vine(r, take):
    """A long vine cracked like a whip."""
    k = vary(r)
    snap = high(noise(r, count(0.05)), 1500) * decay(count(0.05), 0.008, 0.0002)
    return room(r, mix((whoosh(r, 0.34, 400, 4200 * k, 0.75, 0.6), 0.85), (unit(snap), 1.0, 0.25), (thump(0.2, 420, 130, 0.04), 0.5, 0.25),
                       (creak(r, 0.3, [(0, 60), (1, 150)], 480), 0.22)), 0.6, 0.25, 5500)


@sound
def elf_bloom(r, take):
    k = vary(r)
    notes = [(struck(r, 0.9, f * k, CRYSTAL, 0.17, 0.35, 0.002), 0.25, i * 0.035) for i, f in enumerate((587, 880, 1174))]
    burst = moving_noise(r, count(0.5), [(0, 900), (0.2, 2800), (1, 1000)], 0.9) * swell(count(0.5), 0.12, 0.1, 0.78)
    return room(r, mix(*notes, (burst, 0.8), (thump(0.4, 170, 70, 0.1), 0.8)), 0.9, 0.3, 6000)


@sound
def elf_root(r, take):
    """Heavy wooden fists dragging roots behind them."""
    k = vary(r)
    return mix((whoosh(r, 0.45, 130, 800 * k, 0.45, 0.9), 1.0), (creak(r, 0.45, [(0, 24), (0.5, 70), (1, 30)], 150 * k, tau=0.04), 0.8),
               (thump(0.45, 105, 45, 0.12), 0.7, 0.18), (whoosh(r, 0.4, 2000, 4500, 0.6), 0.2))


@sound
def elf_jaws(r, take):
    """A giant flytrap snapping shut."""
    snap = mix(struck(r, 0.2, 330 * vary(r), WOOD, 0.04, 0.8), (tick(r, 1900, 0.04), 0.7))
    hiss = moving_noise(r, count(0.24), [(0, 1500), (1, 4000)], 0.7) * swell(count(0.24), 0.6, 0.2, 0.2)
    return mix((hiss, 0.45), (snap, 1.0, 0.13), (squelch(r, 0.28, 520), 0.65, 0.14), (thump(0.25, 150, 60, 0.07), 0.8, 0.13))


@sound
def elf_colossus(r, take):
    k = vary(r)
    trunk = creak(r, 0.8, [(0, 12), (0.4, 44), (1, 14)], 85 * k, tau=0.07)
    return room(r, mix((whoosh(r, 0.7, 80, 480 * k, 0.4, 1.0), 1.0), (trunk, 0.8), (thump(0.8, 85, 33, 0.22), 1.0, 0.26),
                       (whoosh(r, 0.7, 1800, 4200, 0.45), 0.25)), 0.8, 0.2, 2500)


@sound
def elf_titan(r, take):
    k = vary(r)
    n = count(0.35)
    belch = np.sin(math.tau * np.cumsum(curve(n, (0, 70 * k), (0.25, 210 * k), (1, 95 * k), log=True)) / SR) * decay(n, 0.09, 0.006)
    cloud = moving_noise(r, count(0.9), [(0, 1800), (1, 500)], 1.0, 0.5) * decay(count(0.9), 0.22, 0.02)
    return room(r, mix((belch, 1.0), (cloud, 0.7), (bubbles(r, 0.6, 14, 200, 900, 0.04), 0.4, 0.06), (thump(0.5, 120, 40, 0.14), 0.8)), 0.8, 0.24, 3500)


@sound
def elf_turret(r, take):
    """A spire letting fly a great thorn."""
    k = vary(r)
    return room(r, mix((pluck(r, 0.5, 98 * k, 0.7, 0.18), 0.8), (whoosh(r, 0.3, 5200, 1700, 0.12, 0.5), 0.8), (struck(r, 0.2, 380 * k, WOOD, 0.035), 0.6),
                       (thump(0.25, 160, 70, 0.06), 0.7)), 0.5, 0.2)


@sound
def elf_flak(r, take):
    puffs = [(elf_spore(r, take), 0.9, i * 0.07) for i in range(3)]
    return room(r, mix(*puffs, (struck(r, 0.8, 1318, CRYSTAL, 0.15, 0.4), 0.2), (whoosh(r, 0.4, 900, 3600, 0.4), 0.5)), 0.8, 0.25, 6000)


# --- Dwarves: iron, black powder and runes ---

@sound
def dwarf_axe(r, take):
    k = vary(r)
    return mix((whoosh(r, 0.3, 350, 1900 * k, 0.45, 0.7), 1.0), (struck(r, 0.4, 720 * k, BAR, 0.09, 0.4), 0.13, 0.08), (rune(r, 0.3, 196), 0.16),
               (thump(0.2, 140, 65, 0.05), 0.4, 0.12))


@sound
def dwarf_halberd(r, take):
    """A runic halberd as tall as a gate."""
    k = vary(r)
    return mix((whoosh(r, 0.45, 220, 1400 * k, 0.5, 0.8), 1.0), (rune(r, 0.5, 147 * k), 0.45), (struck(r, 0.6, 520 * k, BAR, 0.14, 0.45), 0.16, 0.14),
               (thump(0.35, 125, 50, 0.09), 0.6, 0.2))


@sound
def dwarf_hammer(r, take):
    k = vary(r)
    return mix((whoosh(r, 0.42, 150, 900 * k, 0.5, 0.8), 1.0), (rune(r, 0.45, 98 * k), 0.4), (thump(0.4, 120, 46, 0.1), 0.8, 0.2),
               (struck(r, 0.5, 250 * k, BAR, 0.12, 0.5), 0.2, 0.18))


def powder(r, seconds, body, bright, tail):
    """Black powder: the lock, a fat bang and a lot of smoke."""
    lock = mix(tick(r, 3400, 0.015), (tick(r, 2300, 0.02), 0.7, 0.012))
    smoke = moving_noise(r, count(seconds), [(0, 2200), (0.4, 900), (1, 400)], 1.1, 0.6) * decay(count(seconds), tail, 0.01)
    return mix((lock, 0.35), (blast(r, seconds, body, bright, tail, 0.9, 3.2), 1.0, 0.022), (smoke, 0.35, 0.03))


@sound
def dwarf_musket(r, take):
    return room(r, powder(r, 0.45, 92 * vary(r), 4200, 0.16), 0.6, 0.2, 3200)


@sound
def dwarf_longshot(r, take):
    k = vary(r, 0.04)
    return room(r, mix((powder(r, 0.6, 78 * k, 6200, 0.22), 1.0), (rune(r, 0.4, 392 * k), 0.22), (whoosh(r, 0.4, 4800, 1300, 0.06), 0.3, 0.02)), 1.1, 0.3, 3800)


@sound
def dwarf_bomb(r, take):
    """A stubby mortar: a hollow tube, then the bomb goes over."""
    k = vary(r)
    tube = struck(r, 0.35, 165 * k, [1, 2.02, 3.05, 4.1], 0.07, 0.5)
    return room(r, mix((tube, 0.9), (powder(r, 0.5, 70 * k, 2200, 0.18), 0.9), (whoosh(r, 0.4, 1400, 600, 0.2, 0.4), 0.25, 0.08)), 0.7, 0.2, 2600)


@sound
def dwarf_siege(r, take):
    k = vary(r)
    return room(r, mix((powder(r, 0.9, 50 * k, 3200, 0.42), 1.0), (struck(r, 0.8, 145 * k, PLATE, 0.18, 0.6), 0.35, 0.02),
                       (struck(r, 0.4, 420, BAR, 0.08), 0.15, 0.36)), 1.0, 0.25, 2400)


@sound
def dwarf_behemoth(r, take):
    k = vary(r, 0.04)
    return room(r, mix((powder(r, 1.2, 41 * k, 3000, 0.6), 1.0), (struck(r, 1.0, 88 * k, PLATE, 0.28, 0.65), 0.45, 0.02),
                       (moving_noise(r, count(0.5), [(0, 4200), (1, 2400)], 0.8) * decay(count(0.5), 0.12, 0.03), 0.2, 0.42)), 1.4, 0.3, 2200)


@sound
def dwarf_golem(r, take):
    k = vary(r)
    return room(r, mix((whoosh(r, 0.6, 90, 520 * k, 0.45, 1.0), 0.9), (rune(r, 0.7, 65 * k), 0.7), (struck(r, 0.8, 98 * k, PLATE, 0.2, 0.6), 0.4, 0.2),
                       (thump(0.7, 95, 34, 0.2), 1.0, 0.22)), 0.7, 0.2, 2400)


@sound
def dwarf_turret(r, take):
    k = vary(r)
    return room(r, mix((powder(r, 0.8, 58 * k, 3800, 0.34), 1.0), (struck(r, 0.6, 190 * k, PLATE, 0.13), 0.35, 0.02)), 1.0, 0.25, 2800)


def lightning(r, seconds):
    n = count(seconds)
    arc = high(noise(r, n), 1400) * np.abs(unit(low(r.standard_normal(n), 90))) ** 2
    buzz = drive(saw(n, 118 * (1 + 0.05 * unit(low(r.standard_normal(n), 40)))), 2.5) * np.abs(unit(low(r.standard_normal(n), 55)))
    return unit(unit(arc) + 0.6 * high(buzz, 500)) * decay(n, seconds / 3.2, 0.001)


@sound
def dwarf_flak(r, take):
    """Storm hammers: a rune-struck anvil that throws lightning."""
    k = vary(r)
    return room(r, mix((lightning(r, 0.5), 1.0), (struck(r, 0.7, 410 * k, BAR, 0.14, 0.5), 0.4), (thump(0.4, 180, 50, 0.1), 0.9)), 1.0, 0.3, 4500)


# --- Orcs: meat cleavers, scrap guns and engines that should not run ---

@sound
def orc_knife(r, take):
    k = vary(r, 0.12)
    return mix((whoosh(r, 0.16, 900, 3800 * k, 0.4, 0.6), 1.0), (struck(r, 0.15, 1250 * k, BAR, 0.03, 0.6, 0.05), 0.2, 0.03),
               (speak(r, PHRASES["move"][take % 3], 190 * k, 1.15, 0.7, 0.3, 0.55), 0.4))


@sound
def orc_cleaver(r, take):
    k = vary(r, 0.09)
    return mix((whoosh(r, 0.26, 320, 1700 * k, 0.4, 0.8), 1.0), (struck(r, 0.25, 540 * k, PLATE, 0.05, 0.85, 0.07), 0.3, 0.05),
               (speak(r, PHRASES["move"][1], 98 * k, 0.8, 0.9, 0.3, 0.8), 0.4))


@sound
def orc_ball(r, take):
    """A wrecking ball on a chain."""
    k = vary(r)
    links = [(struck(r, 0.1, r.uniform(1100, 2100), BAR, 0.02, 0.6), 0.16, 0.02 + i * 0.03) for i in range(7)]
    return mix((whoosh(r, 0.42, 140, 800 * k, 0.5, 0.9), 1.0), *links, (speak(r, PHRASES["attack"][0], 78 * k, 0.7, 0.95, 0.3, 0.85), 0.5),
               (thump(0.35, 125, 48, 0.1), 0.7, 0.19))


@sound
def orc_scrapgun(r, take):
    k = vary(r, 0.1)
    bits = [(struck(r, 0.1, r.uniform(900, 2600), PLATE, 0.015, 0.9, 0.08), 0.18, r.uniform(0.0, 0.1)) for _ in range(5)]
    return room(r, mix((blast(r, 0.35, 105 * k, 3600, 0.12, 0.9, 4.5), 1.0), *bits), 0.3, 0.14, 3000)


@sound
def orc_rocket(r, take):
    n = count(0.7)
    burn = moving_noise(r, n, [(0, 700), (0.2, 2400 * vary(r)), (1, 600)], 1.0, 0.4) * swell(n, 0.06, 0.25, 0.69)
    sputter = 0.55 + 0.45 * unit(low(r.standard_normal(n), 45))
    whistle = fm(n, curve(n, (0, 900), (0.5, 1500), (1, 800), log=True), 1.01, 1.5) * swell(n, 0.2, 0.2, 0.6)
    return room(r, mix((unit(burn * sputter), 1.0), (blast(r, 0.4, 80, 2600, 0.14, 0.7, 3.5), 0.9), (whistle, 0.12, 0.03)), 0.6, 0.2, 3500)


@sound
def orc_harpoon(r, take):
    """A leaf spring lets go and the harpoon screams off."""
    k = vary(r)
    spring = struck(r, 0.5, 140 * k, BAR, 0.1, 0.75, 0.05)
    return room(r, mix((pluck(r, 0.5, 74 * k, 0.8, 0.16), 0.9), (spring, 0.7), (whoosh(r, 0.35, 4200, 1300, 0.1, 0.5), 0.8), (thump(0.25, 190, 65, 0.06), 0.9),
                       (struck(r, 0.2, 900, PLATE, 0.03, 0.9, 0.08), 0.25, 0.3)), 0.6, 0.2, 3500)


@sound
def orc_crusher(r, take):
    k = vary(r)
    return mix((whoosh(r, 0.5, 110, 620 * k, 0.45, 1.0), 1.0), (engine(r, 0.45, [(0, 24), (0.6, 60), (1, 30)], 85) * swell(count(0.45), 0.2, 0.5, 0.3), 0.45),
               (thump(0.5, 100, 38, 0.15), 0.9, 0.2), (speak(r, PHRASES["attack"][2], 62, 0.62, 1.0, 0.3), 0.4))


@sound
def orc_mortar(r, take):
    k = vary(r)
    pipe = struck(r, 0.4, 120 * k, [1, 2.05, 3.1, 4.3, 5.2], 0.09, 0.65, 0.05)
    return room(r, mix((blast(r, 0.8, 55 * k, 2600, 0.36, 0.8, 4.5), 1.0), (pipe, 0.6), (struck(r, 0.3, 700, PLATE, 0.05, 0.9, 0.08), 0.2, 0.25)), 0.8, 0.22, 2400)


@sound
def orc_chaingun(r, take):
    shots = [(blast(r, 0.2, 96 * vary(r, 0.12), 3400, 0.08, 0.9, 4.5), r.uniform(0.7, 1.0), i * 0.058 + r.uniform(0, 0.012)) for i in range(6)]
    motor = engine(r, 0.5, [(0, 40), (0.5, 72), (1, 34)], 120, 0.6) * swell(count(0.5), 0.1, 0.5, 0.4)
    return room(r, mix(*shots, (motor, 0.35)), 0.4, 0.16, 3000)


@sound
def orc_stomp(r, take):
    k = vary(r)
    return room(r, mix((thump(0.9, 95 * k, 30, 0.26), 1.0, 0.06), (moving_noise(r, count(0.6), [(0, 1500), (1, 200)], 1.2, 0.8) * decay(count(0.6), 0.12), 0.7, 0.06),
                       (struck(r, 0.7, 92 * k, PLATE, 0.13, 0.8, 0.06), 0.55, 0.06), (engine(r, 0.6, [(0, 38), (1, 16)], 65), 0.35)), 0.6, 0.2, 2200)


@sound
def orc_maw(r, take):
    """A machine with a mouth: it roars out its shells."""
    k = vary(r, 0.04)
    roar = speak(r, PHRASES["attack"][0], 52 * k, 0.5, 1.0, 0.4, 1.9)
    return room(r, mix((blast(r, 1.0, 46 * k, 2800, 0.45, 0.9, 5.0), 1.0), (roar, 0.7), (struck(r, 0.6, 115, PLATE, 0.12, 0.85, 0.06), 0.35, 0.02)), 1.0, 0.24, 2400)


@sound
def orc_turret(r, take):
    k = vary(r)
    return room(r, mix((blast(r, 0.7, 63 * k, 3400, 0.3, 1.0, 5.0), 1.0), (struck(r, 0.4, 260 * k, PLATE, 0.07, 0.88, 0.07), 0.4, 0.01)), 0.7, 0.2, 2800)


@sound
def orc_flak(r, take):
    shots = [(blast(r, 0.4, 84 * vary(r, 0.1), 3800, 0.15, 1.0, 5.0), r.uniform(0.75, 1), i * 0.095) for i in range(3)]
    return room(r, mix(*shots, (struck(r, 0.3, 480, PLATE, 0.05, 0.9, 0.08), 0.25)), 0.9, 0.28, 3200)


# --- Aliens and workers ---

@sound
def alien_bite(r, take):
    k = vary(r, 0.12)
    n = count(0.2)
    screech = fm(n, curve(n, (0, 900 * k), (0.3, 1900 * k), (1, 700 * k), log=True), 0.51, 3.0) * swell(n, 0.2, 0.2, 0.6)
    clicks = [(tick(r, r.uniform(1800, 3200), 0.02), 0.6, i * 0.022) for i in range(4)]
    return mix((screech, 0.5), *clicks, (whoosh(r, 0.24, 700, 2600, 0.4), 0.7), (squelch(r, 0.15, 900), 0.3, 0.08))


@sound
def alien_slam(r, take):
    k = vary(r)
    call = throat(r, 0.5, [(0, 60 * k), (0.3, 140 * k), (1, 48 * k)], [(0, "u"), (0.4, "a"), (1, "o")], 0.5, 0.8, 0.3) * swell(count(0.5), 0.15, 0.3, 0.55)
    ring = fm(count(0.5), curve(count(0.5), (0, 420), (1, 190), log=True), 1.37, 3.5) * swell(count(0.5), 0.2, 0.1, 0.7)
    return room(r, mix((call, 0.9), (low(ring, 2500), 0.3), (whoosh(r, 0.45, 150, 700, 0.45, 0.9), 0.8), (thump(0.5, 100, 40, 0.14), 0.9, 0.2)), 0.6, 0.2)


@sound
def worker_swing(r, take):
    return mix((whoosh(r, 0.22, 450, 1900 * vary(r), 0.45), 1.0), (struck(r, 0.2, 1100 * vary(r), BAR, 0.04), 0.15, 0.08))


# --- Heavy things getting ready to strike ---

@sound
def human_windup(r, take):
    return servo(r, 0.45, [(0, 90), (1, 420 * vary(r))], 0.3) * swell(count(0.45), 0.5, 0.3, 0.2)


@sound
def elf_windup(r, take):
    return creak(r, 0.5, [(0, 16), (1, 70 * vary(r))], 170, tau=0.04) * swell(count(0.5), 0.5, 0.3, 0.2)


@sound
def dwarf_windup(r, take):
    clicks = [(struck(r, 0.1, 620 * vary(r), BAR, 0.025), 0.4 + i * 0.12, i * 0.07) for i in range(5)]
    return mix((rune(r, 0.5, 82), 0.7), *clicks)


@sound
def orc_windup(r, take):
    return engine(r, 0.5, [(0, 16), (1, 58 * vary(r))], 80, 0.5) * swell(count(0.5), 0.4, 0.4, 0.2)
