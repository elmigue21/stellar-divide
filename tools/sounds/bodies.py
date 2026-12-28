"""What blows land on, footsteps, and things dying or falling down."""
from book import family, sound
from synth import *
from voices import rune, speak
from weapons import lightning, plasma, vary


# --- Impacts: how it was hit, and what it is made of ---

def surface(r, stuff, hard):
    """The answer of a material to a blow. `hard` goes from a scratch (0) to a crushing hit (1)."""
    k = vary(r, 0.1)
    if stuff == "metal":
        return mix((struck(r, 0.4, (640 - 330 * hard) * k, PLATE, 0.05 + 0.05 * hard, 0.75, 0.05), 1.0), (tick(r, 4200, 0.015), 0.5))
    if stuff == "wood":
        return mix((struck(r, 0.25, (420 - 230 * hard) * k, WOOD, 0.035 + 0.02 * hard, 0.75, 0.05), 1.0),
                   (creak(r, 0.18, [(0, 160), (1, 60)], 380 * k), 0.35, 0.012), (tick(r, 2600, 0.02), 0.4))
    return mix((squelch(r, 0.2 + 0.1 * hard, 820 * k), 0.9), (thump(0.2, 190 * k, 75, 0.045), 0.8))


def sharp(r, stuff):
    slice_ = moving_noise(r, count(0.14), [(0, 6500 * vary(r, 0.25)), (1, 2200 * vary(r, 0.2))], 0.8) * decay(count(0.14), 0.022 * vary(r, 0.35))
    return mix((slice_, 0.8 * vary(r, 0.2)), (surface(r, stuff, r.uniform(0.05, 0.4)), 1.0, 0.004))


def blunt(r, stuff):
    return mix((thump(0.35, 170, 62, 0.06), 0.65), (surface(r, stuff, r.uniform(0.55, 0.95)), 1.0),
               (moving_noise(r, count(0.1), [(0, 1500), (1, 500)], 0.9) * decay(count(0.1), 0.02), 0.6))


def bullet(r, stuff):
    layers = [(tick(r, 5200, 0.012), 0.8), (surface(r, stuff, 0.0), 0.7, 0.002)]
    if stuff == "metal":
        n = count(0.28)
        start = r.uniform(2400, 4200)
        whine = np.sin(math.tau * np.cumsum(curve(n, (0, start), (1, start * r.uniform(0.5, 0.75)), log=True)) / SR)
        layers.append((whine * decay(n, 0.07, 0.01), 0.22 * (r.uniform() < 0.6), 0.01))
    return mix(*layers)


def burst(r, stuff):
    """Shells, bombs and rockets going off on something."""
    bits = {"metal": PLATE, "wood": WOOD, "flesh": STONE}[stuff]
    debris = [(struck(r, 0.15, r.uniform(500, 1800), bits, 0.02, 0.8, 0.05), 0.2, r.uniform(0.08, 0.45)) for _ in range(7)]
    return room(r, mix((blast(r, 0.8, 58 * vary(r), 3000, 0.32, 0.8, 3.2), 1.0), (surface(r, stuff, 1.0), 0.4, 0.004), *debris), 0.7, 0.2, 2600)


def spore(r, stuff):
    """Spores, sap and acid: soft, wet, then fizzing."""
    fizz = high(noise(r, count(0.35)), 3500) * decay(count(0.35), 0.09, 0.02) * np.abs(unit(low(r.standard_normal(count(0.35)), 120)))
    return mix((squelch(r, 0.22, 640 * vary(r)), 1.0), (unit(fizz), 0.3, 0.03), (surface(r, stuff, 0.1), 0.35))


for _how, _maker in {"sharp": sharp, "blunt": blunt, "bullet": bullet, "burst": burst, "spore": spore}.items():
    for _stuff in ("metal", "flesh", "wood"):
        family(f"hit_{_how}_{_stuff}", lambda r, take, m=_maker, s=_stuff: m(r, s))


@sound
def hit_fire(r, take):
    n = count(0.4)
    return unit(moving_noise(r, n, [(0, 1800), (1, 500)], 1.1, 0.5) * (0.5 + 0.5 * unit(low(r.standard_normal(n), 50)))) * decay(n, 0.11, 0.01)


@sound
def hit_shield(r, take):
    """A blow caught by an energy shield."""
    n = count(0.4)
    f = curve(n, (0, 1250 * vary(r)), (0.3, 640), (1, 480), log=True)
    glow = fm(n, f, 1.41, curve(n, (0, 4), (1, 0.3))) * decay(n, 0.09, 0.001)
    return mix((glow, 0.8), (struck(r, 0.4, 990, CRYSTAL, 0.09, 0.5), 0.35), (thump(0.2, 260, 110, 0.05), 0.5))


@sound
def hit_dummy(r, take):
    """Straw packed round a wooden post."""
    straw = moving_noise(r, count(0.2), [(0, 4200), (1, 2000)], 1.0) * decay(count(0.2), 0.04, 0.002)
    rustle = high(noise(r, count(0.25)), 3000) * np.abs(unit(low(r.standard_normal(count(0.25)), 80))) ** 2 * decay(count(0.25), 0.08)
    return mix((thump(0.22, 170 * vary(r), 80, 0.05), 1.0), (straw, 0.7), (unit(rustle), 0.25, 0.03),
               (struck(r, 0.2, 240 * vary(r), WOOD, 0.045, 0.6), 0.5, 0.004), (creak(r, 0.25, [(0, 45), (1, 20)], 330), 0.15, 0.07))


# --- Footsteps of heavy things ---

@sound
def human_heavy_step(r, take):
    return mix((thump(0.25, 120 * vary(r), 52, 0.06), 1.0), (struck(r, 0.15, 340 * vary(r), PLATE, 0.025, 0.7), 0.35),
               (moving_noise(r, count(0.1), [(0, 1800), (1, 700)], 0.9) * decay(count(0.1), 0.02), 0.3))


@sound
def human_mech_step(r, take):
    motor = servo(r, 0.3, [(0, 210), (1, 95 * vary(r))], 0.3) * swell(count(0.3), 0.2, 0.3, 0.5)
    return mix((thump(0.6, 88 * vary(r), 33, 0.15), 1.0, 0.02), (struck(r, 0.5, 118 * vary(r), PLATE, 0.09, 0.7), 0.45, 0.02), (motor, 0.2),
               (moving_noise(r, count(0.25), [(0, 1400), (1, 300)], 1.1, 0.5) * decay(count(0.25), 0.05), 0.4, 0.02))


@sound
def elf_heavy_step(r, take):
    return mix((thump(0.25, 105 * vary(r), 55, 0.055), 0.9), (struck(r, 0.15, 190 * vary(r), WOOD, 0.035, 0.6), 0.5),
               (creak(r, 0.16, [(0, 50), (1, 90)], 300), 0.2), (moving_noise(r, count(0.15), [(0, 3800), (1, 2400)], 0.9) * decay(count(0.15), 0.035, 0.01), 0.2))


@sound
def elf_mech_step(r, take):
    return mix((thump(0.6, 78 * vary(r), 34, 0.16), 1.0, 0.02), (struck(r, 0.3, 96 * vary(r), WOOD, 0.07, 0.65), 0.6, 0.02),
               (creak(r, 0.45, [(0, 15), (0.5, 36), (1, 18)], 110, tau=0.05), 0.35), (whoosh(r, 0.35, 2000, 4000, 0.4), 0.12, 0.05))


@sound
def dwarf_heavy_step(r, take):
    return mix((thump(0.28, 110 * vary(r), 48, 0.065), 1.0), (struck(r, 0.2, 280 * vary(r), BAR, 0.04, 0.5), 0.35), (struck(r, 0.12, 150, STONE, 0.03), 0.35))


@sound
def dwarf_mech_step(r, take):
    return mix((thump(0.7, 82 * vary(r), 31, 0.17), 1.0, 0.03), (struck(r, 0.6, 86 * vary(r), PLATE, 0.12, 0.65), 0.55, 0.03),
               (struck(r, 0.1, 700, BAR, 0.025), 0.2), (struck(r, 0.3, 110, STONE, 0.05), 0.5, 0.03),
               (moving_noise(r, count(0.3), [(0, 3600), (1, 2000)], 0.8) * decay(count(0.3), 0.07, 0.02), 0.12, 0.1))


@sound
def orc_heavy_step(r, take):
    return mix((thump(0.26, 125 * vary(r, 0.1), 46, 0.06), 1.0), (struck(r, 0.2, 310 * vary(r, 0.12), PLATE, 0.03, 0.88, 0.08), 0.4),
               (squelch(r, 0.12, 500), 0.2))


@sound
def orc_mech_step(r, take):
    return mix((thump(0.6, 92 * vary(r), 30, 0.15), 1.0, 0.02), (struck(r, 0.5, 100 * vary(r, 0.1), PLATE, 0.08, 0.88, 0.07), 0.6, 0.02),
               (engine(r, 0.35, [(0, 18), (0.4, 34), (1, 20)], 70), 0.35), (struck(r, 0.2, 640, PLATE, 0.03, 0.9, 0.08), 0.15, 0.12))


@sound
def alien_heavy_step(r, take):
    return mix((thump(0.35, 95 * vary(r), 40, 0.09), 1.0), (squelch(r, 0.2, 420), 0.3), (tick(r, 1500, 0.02), 0.35, 0.03), (tick(r, 1900, 0.02), 0.25, 0.055))


# --- Falling in battle ---

def drop(r, hard):
    """A body reaching the ground."""
    return mix((thump(0.35, 120, 48, 0.08), 1.0), (moving_noise(r, count(0.2), [(0, 1600), (1, 500)], 1.0) * decay(count(0.2), 0.04), 0.4), (surface(r, hard, 0.6), 0.35))


def wreck(r, seconds, stuff, low_hz):
    """A big machine or creature coming apart: a burst, groaning frame, falling pieces."""
    ratios = {"metal": PLATE, "wood": WOOD}[stuff]
    pieces = [(struck(r, 0.35, r.uniform(1.5, 9) * low_hz, ratios, 0.06, 0.8, 0.06), r.uniform(0.15, 0.45), r.uniform(0.25, seconds * 0.75)) for _ in range(12)]
    groan = creak(r, seconds * 0.7, [(0, 60), (0.5, 26), (1, 11)], low_hz * 2.2, ratios, 0.06) * swell(count(seconds * 0.7), 0.1, 0.4, 0.5)
    return mix((groan, 0.5, 0.05), *pieces, (thump(0.9, 85, 30, 0.25), 1.0, seconds * 0.5), (blast(r, 0.8, 60, 1800, 0.3, 0.3, 2.5), 0.7, seconds * 0.5))


CRIES = [[(0.34, 1.35, 0.7, "a", "o", "")], [(0.12, 1.2, 1.4, "uh", "a", "k"), (0.26, 1.3, 0.65, "a", "uh", "")],
         [(0.28, 1.1, 0.6, "o", "u", "h")], [(0.2, 1.45, 1.1, "e", "a", ""), (0.2, 1.0, 0.55, "a", "u", "")]]


@sound
def human_light_death(r, take):
    return room(r, mix((radio(r, speak(r, CRIES[take], 150, 1.0, 0.25, 0.25), 0.2), 0.9), (drop(r, "metal"), 0.9, 0.42),
                       (servo(r, 0.4, [(0, 500), (1, 60)]) * swell(count(0.4), 0.05, 0.3, 0.65), 0.2, 0.3), (tick(r, 1700, 0.05), 0.3, 0.62)), 0.4, 0.14)


@sound
def human_heavy_death(r, take):
    down = servo(r, 0.9, [(0, 420 * vary(r)), (1, 40)], 0.4, 0.5) * swell(count(0.9), 0.05, 0.4, 0.55)
    return room(r, mix((radio(r, speak(r, CRIES[take], 105, 0.88, 0.3, 0.2), 0.2), 0.6), (down, 0.45), (drop(r, "metal"), 1.0, 0.62),
                       (struck(r, 0.6, 180, PLATE, 0.12, 0.75), 0.5, 0.63), (struck(r, 0.4, 420, PLATE, 0.07, 0.8), 0.25, 0.86)), 0.5, 0.18)


@sound
def human_mech_death(r, take):
    down = servo(r, 1.3, [(0, 520 * vary(r)), (0.3, 300), (1, 28)], 0.4, 0.5) * swell(count(1.3), 0.03, 0.4, 0.57)
    return room(r, mix((blast(r, 0.8, 58, 5000, 0.3, 1.0, 3.0), 0.8), (down, 0.45, 0.08), (wreck(r, 1.7, "metal", 105 * vary(r)), 1.0, 0.1),
                       (plasma(r, 0.5, 210), 0.3, 0.3)), 1.2, 0.25, 3000)


@sound
def elf_light_death(r, take):
    cry = speak(r, CRIES[take], 300, 1.16, 0.0, 0.55, 1.15)
    leaves = high(noise(r, count(0.6)), 2600) * np.abs(unit(low(r.standard_normal(count(0.6)), 45))) * swell(count(0.6), 0.2, 0.2, 0.6)
    return room(r, mix((cry, 0.7), (struck(r, 0.4, 330 * vary(r), WOOD, 0.04, 0.8), 0.7, 0.3), (unit(leaves), 0.35, 0.3), (thump(0.25, 110, 55, 0.06), 0.6, 0.42),
                       (struck(r, 0.9, 740, CRYSTAL, 0.2, 0.3), 0.14, 0.1)), 0.8, 0.28)


@sound
def elf_heavy_death(r, take):
    return room(r, mix((creak(r, 0.75, [(0, 95), (0.5, 40), (1, 14)], 170 * vary(r), tau=0.04), 0.7), (speak(r, CRIES[take], 120, 0.8, 0.2, 0.5, 1.5), 0.6),
                       (struck(r, 0.4, 150 * vary(r), WOOD, 0.07, 0.8), 0.9, 0.62), (thump(0.5, 100, 42, 0.13), 1.0, 0.62),
                       (whoosh(r, 0.6, 1800, 4200, 0.4), 0.25, 0.45)), 0.7, 0.22)


@sound
def elf_mech_death(r, take):
    moan = speak(r, CRIES[2], 72, 0.55, 0.3, 0.5, 4.0)
    return room(r, mix((struck(r, 0.4, 190, WOOD, 0.06, 0.85), 0.8), (moan, 0.6), (wreck(r, 1.9, "wood", 95 * vary(r)), 1.0, 0.1),
                       (whoosh(r, 1.2, 1500, 4200, 0.6), 0.35, 0.4)), 1.3, 0.28, 3000)


@sound
def dwarf_light_death(r, take):
    return room(r, mix((speak(r, CRIES[take], 115, 0.85, 0.45, 0.15), 0.9), (drop(r, "metal"), 0.9, 0.36), (struck(r, 0.6, 560 * vary(r), BAR, 0.12, 0.6), 0.35, 0.38),
                       (struck(r, 0.4, 820 * vary(r), BAR, 0.08, 0.6), 0.2, 0.52)), 0.5, 0.16, 3200)


@sound
def dwarf_heavy_death(r, take):
    return room(r, mix((speak(r, CRIES[take], 88, 0.74, 0.55, 0.15, 1.3), 0.7), (drop(r, "metal"), 1.0, 0.6), (struck(r, 0.8, 210 * vary(r), PLATE, 0.18, 0.7), 0.6, 0.61),
                       (struck(r, 0.5, 390, BAR, 0.1, 0.6), 0.3, 0.8), (rune(r, 0.8, 98) * np.linspace(1, 0.1, count(0.8)), 0.3)), 0.6, 0.18, 2800)


@sound
def dwarf_mech_death(r, take):
    n = count(1.4)
    steam = moving_noise(r, n, [(0, 5200), (1, 1800)], 0.9) * swell(n, 0.04, 0.3, 0.66)
    dying = fm(n, curve(n, (0, 131), (1, 36), log=True), 2, 1.4) * swell(n, 0.05, 0.3, 0.65)
    return room(r, mix((blast(r, 0.9, 50, 3400, 0.4, 0.9, 3.2), 0.8), (steam, 0.35, 0.1), (dying, 0.35, 0.05), (wreck(r, 1.8, "metal", 82 * vary(r)), 1.0, 0.12)), 1.3, 0.26, 2600)


@sound
def orc_light_death(r, take):
    return mix((speak(r, CRIES[take], 125, 0.78, 0.95, 0.35, 1.1), 1.0), (squelch(r, 0.4, 620 * vary(r)), 0.8, 0.1), (drop(r, "flesh"), 0.8, 0.42),
               (struck(r, 0.2, 520, PLATE, 0.04, 0.88, 0.08), 0.2, 0.44))


@sound
def orc_heavy_death(r, take):
    return room(r, mix((speak(r, CRIES[take], 82, 0.62, 1.0, 0.35, 1.7), 1.0), (squelch(r, 0.5, 460 * vary(r)), 0.7, 0.2), (drop(r, "flesh"), 1.0, 0.68),
                       (struck(r, 0.4, 230, PLATE, 0.06, 0.88, 0.08), 0.45, 0.69), (squelch(r, 0.25, 380), 0.4, 0.74)), 0.4, 0.12)


@sound
def orc_mech_death(r, take):
    stall = engine(r, 1.3, [(0, 58), (0.5, 24), (1, 5)], 70, 0.6) * swell(count(1.3), 0.03, 0.6, 0.37)
    return room(r, mix((stall, 0.7), (blast(r, 0.9, 52, 3600, 0.4, 0.8, 5.0), 0.8, 0.3), (speak(r, CRIES[0], 62, 0.5, 1.0, 0.4, 2.6), 0.45),
                       (wreck(r, 1.7, "metal", 98 * vary(r, 0.1)), 1.0, 0.25)), 0.9, 0.2, 2800)


@sound
def alien_light_death(r, take):
    n = count(0.55)
    cry = fm(n, curve(n, (0, 1300 * vary(r)), (0.3, 1800), (1, 260), log=True), 0.503, curve(n, (0, 2), (1, 5))) * swell(n, 0.06, 0.3, 0.64)
    return room(r, mix((cry, 0.7), (squelch(r, 0.4, 760), 0.9, 0.28), (thump(0.25, 130, 60, 0.05), 0.6, 0.36)), 0.5, 0.2)


@sound
def alien_heavy_death(r, take):
    n = count(1.2)
    howl = fm(n, curve(n, (0, 260 * vary(r)), (0.25, 380), (1, 58), log=True), 0.503, curve(n, (0, 3), (1, 6))) * swell(n, 0.08, 0.4, 0.52)
    deep = throat(r, 1.2, [(0, 110), (1, 38)], [(0, "a"), (1, "u")], 0.45, 0.8, 0.3) * swell(n, 0.1, 0.4, 0.5)
    return room(r, mix((low(howl, 3000), 0.55), (deep, 0.8), (squelch(r, 0.6, 420), 0.8, 0.75), (thump(0.7, 95, 34, 0.18), 1.0, 0.85)), 0.8, 0.24)


# --- Buildings coming down ---

def collapse(r, stuff, low_hz, dust):
    """A shudder, then everything lands within a second or so, as the picture shows it."""
    ratios = {"metal": PLATE, "wood": WOOD, "stone": STONE}[stuff]
    shake = moving_noise(r, count(1.9), [(0, 260), (0.5, 420), (1, 120)], 1.1, 1.0) * swell(count(1.9), 0.3, 0.4, 0.3)
    parts = [(struck(r, 0.4, low_hz * r.uniform(1.2, 10), ratios, 0.07, 0.8, 0.06), r.uniform(0.15, 0.5), 0.25 + 1.3 * r.uniform() ** 0.6) for _ in range(26)]
    cloud = moving_noise(r, count(1.3), [(0, dust), (1, dust * 0.3)], 1.2, 0.5) * swell(count(1.3), 0.12, 0.2, 0.68)
    return [(unit(shake), 0.8), *parts, (thump(1.2, 78, 27, 0.36), 1.2, 1.15), (blast(r, 1.2, 44, 1500, 0.5, 0.2, 2.5), 0.8, 1.15), (cloud, 0.45, 1.15)]


@sound
def human_collapse(r, take):
    return room(r, mix(*collapse(r, "metal", 95, 3200), (lightning(r, 0.5), 0.3, 0.2), (servo(r, 1.0, [(0, 380), (1, 40)]), 0.15, 0.1)), 1.4, 0.25, 2800)


@sound
def elf_collapse(r, take):
    return room(r, mix(*collapse(r, "wood", 85, 4200), (creak(r, 1.4, [(0, 80), (0.6, 30), (1, 10)], 120, tau=0.05), 0.6)), 1.4, 0.28, 3000)


@sound
def dwarf_collapse(r, take):
    return room(r, mix(*collapse(r, "stone", 90, 2200), (struck(r, 1.5, 130, BAR, 0.4, 0.5), 0.3, 1.1), (struck(r, 0.8, 310, BAR, 0.15, 0.5), 0.2, 0.7)), 1.5, 0.26, 2200)


@sound
def orc_collapse(r, take):
    pops = [(blast(r, 0.4, 75, 3200, 0.14, 0.7, 5.0), 0.5, 0.2 + i * 0.33) for i in range(3)]
    return room(r, mix(*collapse(r, "metal", 110, 2600), *pops, (engine(r, 1.0, [(0, 48), (1, 6)], 75), 0.4)), 1.1, 0.2, 2600)


# --- Being picked ---

@sound
def alien_select(r, take):
    n = count(0.35)
    trill = fm(n, curve(n, (0, 500), (0.5, 820 * vary(r)), (1, 420), log=True), 0.51, 3) * swell(n, 0.2, 0.2, 0.6) * (0.6 + 0.4 * np.sin(math.tau * 27 * times(n)))
    return room(r, mix((trill, 0.8), (squelch(r, 0.15, 900), 0.2, 0.2)), 0.5, 0.25)
