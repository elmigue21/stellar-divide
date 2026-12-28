"""What blows land on, footsteps, and things dying or falling down."""
from book import MAKERS, family, sound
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


def pellets(r, stuff):
    """A handful of shot arriving nearly together."""
    return mix(*[(bullet(r, stuff), r.uniform(0.4, 0.9), r.uniform(0, 0.05)) for _ in range(5)])


def ball(r, stuff):
    """A fat lead ball."""
    return mix((thump(0.2, 230, 80, 0.045), 0.7), (surface(r, stuff, 0.5), 1.0, 0.002), (tick(r, 3000, 0.02), 0.7),
               (moving_noise(r, count(0.18), [(0, 2200), (1, 700)], 0.9) * decay(count(0.18), 0.04), 0.4, 0.01))


def thorn(r, stuff):
    """A spike that goes in and stays, humming."""
    n = count(0.25)
    hum = np.sin(math.tau * 190 * vary(r, 0.15) * times(n)) * (0.5 + 0.5 * np.sin(math.tau * 34 * times(n))) * decay(n, 0.06)
    return mix((struck(r, 0.15, 520 * vary(r, 0.15), WOOD, 0.025, 0.7), 0.9), (surface(r, stuff, 0.15), 0.6, 0.002), (hum, 0.3, 0.005))


for _how, _maker in {"sharp": sharp, "blunt": blunt, "bullet": bullet, "pellets": pellets, "ball": ball, "thorn": thorn}.items():
    for _stuff in ("metal", "flesh", "wood"):
        family(f"hit_{_how}_{_stuff}", lambda r, take, m=_maker, s=_stuff: m(r, s))


@sound
def hit_vine(r, take):
    """The lash of a living root."""
    leaves = high(noise(r, count(0.3)), 2600) * np.abs(unit(low(r.standard_normal(count(0.3)), 60))) * decay(count(0.3), 0.08)
    return mix((tick(r, 2800, 0.03), 1.0), (squelch(r, 0.2, 900 * vary(r, 0.15)), 0.6, 0.004), (thump(0.15, 230, 95, 0.035), 0.7), (unit(leaves), 0.3, 0.02))


@sound
def hit_flames(r, take):
    """Something catching fire, for as long as the jet is on it."""
    n = count(1.0)
    lick = moving_noise(r, n, [(0, 1300 * vary(r, 0.2)), (0.6, 800), (1, 380)], 1.0, 0.5) * (0.45 + 0.55 * np.abs(unit(low(r.standard_normal(n), 24))))
    crackle = [(tick(r, r.uniform(1500, 5000), 0.012), r.uniform(0.3, 1), r.uniform(0.05, 0.9)) for _ in range(26)]
    return mix((unit(lick) * swell(n, 0.15, 0.45, 0.4), 1.0), (mix(*crackle), 0.6))


# --- Shots that go off where they land ---

@sound
def burst_fire(r, take):
    debris = [(struck(r, 0.15, r.uniform(500, 1800), STONE, 0.02, 0.8, 0.05), 0.2, r.uniform(0.08, 0.45)) for _ in range(7)]
    return room(r, mix((blast(r, 0.8, 58 * vary(r, 0.12), 3000, 0.32, 0.8, 3.2), 1.0), (moving_noise(r, count(0.6), [(0, 1200), (1, 300)], 1.1) * decay(count(0.6), 0.16, 0.02), 0.4), *debris), 0.7, 0.2, 2600)


@sound
def burst_spore(r, take):
    """Wet, then a hiss of poison."""
    n = count(0.6)
    fizz = high(noise(r, n), 3500) * swell(n, 0.12, 0.2, 0.68) * (0.5 + 0.5 * np.abs(unit(low(r.standard_normal(n), 100))))
    return room(r, mix((squelch(r, 0.3, 560 * vary(r, 0.15)), 1.0), (thump(0.2, 190, 80, 0.05), 0.7), (unit(fizz), 0.28, 0.03), (bubbles(r, 0.5, 9, 300, 1300), 0.4, 0.05)), 0.4, 0.15)


@sound
def burst_petal(r, take):
    """A blossom opening all at once."""
    base = (587.3, 659.3, 740)[take]
    notes = [(struck(r, 0.8, base * k, CRYSTAL, 0.16, 0.35, 0.002), 0.25, i * 0.02) for i, k in enumerate((1, 1.5, 2))]
    return room(r, mix((whoosh(r, 0.5, 1400, 4600, 0.12), 0.9), (thump(0.3, 190, 75, 0.07), 0.8), *notes), 0.9, 0.3, 6500)


@sound
def burst_plasma(r, take):
    n = count(0.6)
    k = vary(r, 0.1)
    melt = fm(n, curve(n, (0, 1500 * k), (0.15, 420 * k), (1, 130 * k), log=True), 1.41, curve(n, (0, 6), (1, 0.6))) * decay(n, 0.12)
    return room(r, mix((melt, 0.8), (blast(r, 0.6, 72 * k, 5200, 0.2, 0.7, 2.4), 0.9), (lightning(r, 0.4), 0.35, 0.03)), 0.8, 0.24, 4500)


@sound
def burst_rock(r, take):
    """The ground breaks and comes down again as gravel."""
    gravel = [(struck(r, 0.1, r.uniform(260, 1300), STONE, 0.018, 0.8, 0.06), r.uniform(0.15, 0.5), 0.05 + 0.55 * r.uniform()) for _ in range(16)]
    return room(r, mix((thump(0.6, 120 * vary(r), 38, 0.14), 1.0), (struck(r, 0.3, 135 * vary(r), STONE, 0.06, 0.8), 0.9), (moving_noise(r, count(0.4), [(0, 1500), (1, 350)], 1.0, 0.4) * decay(count(0.4), 0.08), 0.8), *gravel), 0.5, 0.18, 2400)


@sound
def burst_flak(r, take):
    """A small dry burst in the air."""
    return room(r, mix((blast(r, 0.35, 110 * vary(r, 0.12), 4800, 0.1, 1.3, 3.0), 1.0), (high(noise(r, count(0.3)), 3000) * decay(count(0.3), 0.06), 0.25, 0.01)), 1.0, 0.32, 4000)


@sound
def burst_bolt(r, take):
    return room(r, mix((lightning(r, 0.35), 1.0), (tick(r, 4500, 0.02), 0.9), (thump(0.3, 200, 60, 0.07), 0.8)), 0.6, 0.2, 5000)


@sound
def burst_beam(r, take):
    """Armour glowing and spitting where the beam went in."""
    n = count(0.4)
    sizzle = high(noise(r, n), 2800) * np.abs(unit(low(r.standard_normal(n), 85))) * decay(n, 0.1)
    return mix((fm(n, curve(n, (0, 2300 * vary(r, 0.1)), (1, 700), log=True), 1.5, 2.0) * decay(n, 0.05), 0.7), (unit(sizzle), 0.8), (thump(0.15, 260, 110, 0.035), 0.5))


@sound
def burst_rail(r, take):
    """A slug that goes in one side and out of the other."""
    return room(r, mix((tick(r, 5200, 0.02), 1.0), (struck(r, 0.6, 470 * vary(r, 0.1), PLATE, 0.11, 0.75), 0.8), (thump(0.3, 230, 60, 0.06), 0.9), (rune(r, 0.4, 392), 0.2)), 0.7, 0.24, 4500)


@sound
def hit_shield(r, take):
    """A blow caught by an energy shield."""
    n = count(0.4)
    k = vary(r, 0.22)
    f = curve(n, (0, 1250 * k), (0.3, 640 * k), (1, 480 * k), log=True)
    glow = fm(n, f, r.uniform(1.36, 1.5), curve(n, (0, r.uniform(2.5, 5.5)), (1, 0.3))) * decay(n, 0.09 * vary(r, 0.3), 0.001)
    return mix((glow, 0.8), (struck(r, 0.4, 990 * vary(r, 0.15), CRYSTAL, 0.09, 0.5), r.uniform(0.2, 0.5)), (thump(0.2, 260, 110, 0.05), 0.5))


@sound
def hit_dummy(r, take):
    """Straw packed round a wooden post."""
    straw = moving_noise(r, count(0.2), [(0, 4200), (1, 2000)], 1.0) * decay(count(0.2), 0.04, 0.002)
    rustle = high(noise(r, count(0.25)), 3000) * np.abs(unit(low(r.standard_normal(count(0.25)), 80))) ** 2 * decay(count(0.25), 0.08)
    return mix((thump(0.22, 170 * vary(r), 80, 0.05), 1.0), (straw, 0.7), (unit(rustle), 0.25, 0.03),
               (struck(r, 0.2, 240 * vary(r), WOOD, 0.045, 0.6), 0.5, 0.004), (creak(r, 0.25, [(0, 45), (1, 20)], 330), 0.15, 0.07))


# --- Footsteps. Light troops only patter; the heavier, the more of the machine or the tree is heard. ---

def dirt(r, seconds, hz, tau):
    """Grit under a sole."""
    return moving_noise(r, count(seconds), [(0, hz), (1, hz * 0.45)], 0.9) * decay(count(seconds), tau, 0.003)


def rustle(r, seconds, tau=0.05):
    """Leaves brushing past."""
    n = count(seconds)
    return high(noise(r, n), 2400) * np.abs(unit(low(r.standard_normal(n), 70))) * decay(n, tau, 0.015)


@sound
def human_worker_step(r, take):
    return mix((thump(0.1, 170 * vary(r, 0.16), 90, 0.022), 0.7), (dirt(r, 0.1, 2200, 0.022), 0.7), (struck(r, 0.1, 2300 * vary(r, 0.2), BAR, 0.018), 0.12, 0.03))


@sound
def human_light_step(r, take):
    """An armoured boot, heel and toe."""
    return mix((thump(0.12, 160 * vary(r, 0.16), 78, 0.028), 0.9), (dirt(r, 0.09, 2600, 0.016), 0.6), (struck(r, 0.1, 620 * vary(r, 0.16), PLATE, 0.014, 0.6), 0.25), (dirt(r, 0.07, 3400, 0.012), 0.3, 0.045))


@sound
def human_juggernaut_step(r, take):
    """A powered frame: a hiss, a whirr and a flat iron foot."""
    whirr = servo(r, 0.2, [(0, 170), (0.5, 330 * vary(r, 0.16)), (1, 190)], 0.3) * swell(count(0.2), 0.2, 0.3, 0.5)
    return mix((thump(0.22, 115 * vary(r, 0.16), 50, 0.05), 1.0), (struck(r, 0.2, 250 * vary(r, 0.16), PLATE, 0.035, 0.7), 0.45), (whirr, 0.25), (dirt(r, 0.12, 4200, 0.03), 0.18, 0.05))


@sound
def human_heavy_step(r, take):
    return mix((thump(0.25, 120 * vary(r, 0.16), 52, 0.06), 1.0), (struck(r, 0.15, 340 * vary(r, 0.16), PLATE, 0.025, 0.7), 0.35 * vary(r, 0.35)),
               (moving_noise(r, count(0.1), [(0, 1800), (1, 700)], 0.9) * decay(count(0.1), 0.02 * vary(r, 0.35)), 0.3))


@sound
def human_mech_step(r, take):
    motor = servo(r, 0.3, [(0, 210), (1, 95 * vary(r, 0.16))], 0.3) * swell(count(0.3), 0.2, 0.3, 0.5)
    return mix((thump(0.6, 88 * vary(r, 0.16), 33, 0.15), 1.0, 0.02), (struck(r, 0.5, 118 * vary(r, 0.16), PLATE, 0.09, 0.7), 0.45, 0.02), (motor, 0.2),
               (moving_noise(r, count(0.25), [(0, 1400), (1, 300)], 1.1, 0.5) * decay(count(0.25), 0.05 * vary(r, 0.35)), 0.4, 0.02))


@sound
def elf_worker_step(r, take):
    return mix((rustle(r, 0.13, 0.035), 0.8), (thump(0.08, 210 * vary(r, 0.16), 120, 0.018), 0.45), (tick(r, 1400 * vary(r, 0.2), 0.015), 0.12, 0.02))


@sound
def elf_light_step(r, take):
    """Almost nothing: moss, a leaf, a twig."""
    return mix((dirt(r, 0.12, 1300, 0.03), 0.6), (rustle(r, 0.16, 0.045), 0.7, 0.01), (struck(r, 0.08, 780 * vary(r, 0.2), WOOD, 0.012, 0.6), 0.22, 0.015))


@sound
def elf_sporeling_step(r, take):
    """A bouncing little mushroom."""
    n = count(0.12)
    boing = np.sin(math.tau * np.cumsum(curve(n, (0, 190 * vary(r, 0.16)), (1, 420), log=True)) / SR) * decay(n, 0.03, 0.004)
    return mix((squelch(r, 0.11, 950 * vary(r, 0.16)), 0.8), (boing, 0.6, 0.01))


@sound
def elf_vineweaver_step(r, take):
    """No feet: roots that slither along."""
    n = count(0.4)
    drag = moving_noise(r, n, [(0, 900), (0.5, 1900 * vary(r, 0.16)), (1, 800)], 0.9, 0.4) * swell(n, 0.35, 0.2, 0.45)
    return mix((unit(drag), 0.8), (creak(r, 0.3, [(0, 45), (0.5, 110 * vary(r, 0.16)), (1, 50)], 480), 0.3, 0.04), (rustle(r, 0.3, 0.1), 0.35, 0.05))


@sound
def elf_carnivora_step(r, take):
    """Wet roots pulling along a heavy head."""
    return mix((squelch(r, 0.24, 430 * vary(r, 0.16)), 0.8), (thump(0.25, 100, 50, 0.055), 0.8), (creak(r, 0.25, [(0, 40), (1, 85)], 240 * vary(r, 0.16)), 0.4, 0.03), (rustle(r, 0.2), 0.2, 0.04))


@sound
def elf_spore_titan_step(r, take):
    """A hill of fungus sits down with every step."""
    return mix((thump(0.6, 74 * vary(r, 0.16), 32, 0.16), 1.0), (squelch(r, 0.45, 260 * vary(r, 0.16)), 0.8, 0.01), (bubbles(r, 0.45, 8, 140, 500, 0.04), 0.4, 0.08), (dirt(r, 0.4, 1500, 0.1), 0.25, 0.06))


@sound
def elf_heavy_step(r, take):
    return mix((thump(0.25, 105 * vary(r, 0.16), 55, 0.055), 0.9 * vary(r, 0.35)), (struck(r, 0.15, 190 * vary(r, 0.16), WOOD, 0.035, 0.6), 0.5 * vary(r, 0.35)),
               (rustle(r, 0.22, 0.06), 0.25, 0.02), (creak(r, 0.22, [(0, 38), (1, 90)], 260 * vary(r, 0.16)), 0.35 * vary(r, 0.35)), (moving_noise(r, count(0.15), [(0, 3800), (1, 2400)], 0.9) * decay(count(0.15), 0.035, 0.01), 0.2 * vary(r, 0.35)))


@sound
def elf_mech_step(r, take):
    return mix((thump(0.6, 78 * vary(r, 0.16), 34, 0.16), 1.0, 0.02), (struck(r, 0.3, 96 * vary(r, 0.16), WOOD, 0.07, 0.65), 0.6, 0.02),
               (creak(r, 0.45, [(0, 15), (0.5, 36), (1, 18)], 110, tau=0.05), 0.35 * vary(r, 0.35)), (whoosh(r, 0.35, 2000, 4000, 0.4), 0.12, 0.05))


@sound
def dwarf_worker_step(r, take):
    return mix((thump(0.11, 150 * vary(r, 0.16), 75, 0.026), 0.8), (dirt(r, 0.1, 1700, 0.022), 0.6), (struck(r, 0.12, 1700 * vary(r, 0.2), BAR, 0.025), 0.14, 0.025))


@sound
def dwarf_light_step(r, take):
    """Hobnails and a mail shirt."""
    rings = [(struck(r, 0.06, r.uniform(2600, 4800), BAR, 0.01), 0.1, 0.01 + i * 0.012) for i in range(4)]
    return mix((thump(0.15, 140 * vary(r, 0.16), 62, 0.035), 1.0), (struck(r, 0.1, 900 * vary(r, 0.16), STONE, 0.012), 0.35), (dirt(r, 0.1, 2000, 0.02), 0.4), *rings)


@sound
def dwarf_heavy_step(r, take):
    return mix((thump(0.28, 110 * vary(r, 0.16), 48, 0.065), 1.0), (struck(r, 0.2, 280 * vary(r, 0.16), BAR, 0.04, 0.5), 0.35 * vary(r, 0.35)), (struck(r, 0.12, 150, STONE, 0.03), 0.35 * vary(r, 0.35)))


@sound
def dwarf_mech_step(r, take):
    return mix((thump(0.7, 82 * vary(r, 0.16), 31, 0.17), 1.0, 0.03), (struck(r, 0.6, 86 * vary(r, 0.16), PLATE, 0.12, 0.65), 0.55, 0.03),
               (struck(r, 0.1, 700, BAR, 0.025), 0.2 * vary(r, 0.35)), (struck(r, 0.3, 110, STONE, 0.05), 0.5, 0.03),
               (moving_noise(r, count(0.3), [(0, 3600), (1, 2000)], 0.8) * decay(count(0.3), 0.07, 0.02), 0.12, 0.1))


@sound
def dwarf_behemoth_step(r, take):
    """A rolling fortress on legs: a boiler's puff, a gear and a very big foot."""
    puff = moving_noise(r, count(0.3), [(0, 700), (1, 300)], 1.0, 0.6) * decay(count(0.3), 0.07, 0.02)
    gear = [(struck(r, 0.08, 420 * vary(r, 0.1), BAR, 0.018), 0.16, i * 0.035) for i in range(3)]
    return mix(*gear, (thump(0.8, 70 * vary(r, 0.16), 30, 0.2), 1.0, 0.03), (struck(r, 0.7, 74 * vary(r, 0.16), PLATE, 0.14, 0.65), 0.6, 0.03), (unit(puff), 0.5, 0.14))


@sound
def dwarf_iron_golem_step(r, take):
    """A boulder set down on boulders, iron joints grating."""
    return mix((thump(0.6, 84 * vary(r, 0.16), 32, 0.14), 1.0, 0.02), (struck(r, 0.4, 92 * vary(r, 0.16), STONE, 0.07, 0.8), 0.9, 0.02), (dirt(r, 0.35, 900, 0.09), 0.5, 0.04),
               (creak(r, 0.3, [(0, 28), (1, 14)], 130 * vary(r, 0.16), tau=0.04), 0.4))


@sound
def dwarf_tower_step(r, take):
    """A gun tower on the march: chains, a stone base and an iron shoe."""
    chain = [(struck(r, 0.08, r.uniform(1100, 1900), BAR, 0.018), 0.16, i * 0.028) for i in range(6)]
    return mix(*chain, (thump(0.7, 78 * vary(r, 0.16), 31, 0.17), 1.0, 0.04), (struck(r, 0.4, 120 * vary(r, 0.16), STONE, 0.07, 0.75), 0.7, 0.04), (struck(r, 0.6, 180 * vary(r, 0.16), PLATE, 0.1, 0.7), 0.4, 0.05))


@sound
def orc_light_step(r, take):
    """A bare flat foot and loose scrap."""
    return mix((thump(0.15, 135 * vary(r, 0.18), 58, 0.036), 1.0), (dirt(r, 0.12, 1200, 0.028), 0.7), (struck(r, 0.1, 1150 * vary(r, 0.25), PLATE, 0.016, 0.9, 0.08), 0.22, 0.02))


@sound
def orc_heavy_step(r, take):
    return mix((thump(0.26, 125 * vary(r, 0.18), 46, 0.06), 1.0), (struck(r, 0.2, 310 * vary(r, 0.2), PLATE, 0.03, 0.88, 0.08), 0.4 * vary(r, 0.35)),
               (squelch(r, 0.12, 500), 0.2 * vary(r, 0.35)))


@sound
def orc_mech_step(r, take):
    return mix((thump(0.6, 92 * vary(r, 0.16), 30, 0.15), 1.0, 0.02), (struck(r, 0.5, 100 * vary(r, 0.18), PLATE, 0.08, 0.88, 0.07), 0.6, 0.02),
               (engine(r, 0.35, [(0, 18), (0.4, 34), (1, 20)], 70), 0.35 * vary(r, 0.35)), (struck(r, 0.2, 640, PLATE, 0.03, 0.9, 0.08), 0.15, 0.12))


@sound
def orc_dreadmaw_step(r, take):
    """A clawed foot, and scales of plate dragging after it."""
    claws = [(tick(r, r.uniform(900, 1700), 0.025), 0.4, i * 0.018) for i in range(3)]
    plates = [(struck(r, 0.12, r.uniform(380, 900), PLATE, 0.025, 0.88, 0.07), 0.2, 0.08 + i * 0.04) for i in range(3)]
    return mix(*claws, (thump(0.6, 88 * vary(r, 0.16), 32, 0.15), 1.0, 0.03), (dirt(r, 0.3, 1000, 0.08), 0.45, 0.05), *plates)


@sound
def alien_light_step(r, take):
    """Hard little feet, too many of them."""
    return mix(*[(tick(r, r.uniform(1500, 2900), 0.014), r.uniform(0.4, 0.9), i * 0.021 * vary(r, 0.2)) for i in range(4)], (dirt(r, 0.09, 1600, 0.02), 0.25))


@sound
def alien_heavy_step(r, take):
    return mix((thump(0.35, 95 * vary(r, 0.16), 40, 0.09), 1.0), (squelch(r, 0.2, 420), 0.3 * vary(r, 0.35)), (tick(r, 1500, 0.02), 0.35, 0.03), (tick(r, 1900, 0.02), 0.25, 0.055))


for _name in [n for n in MAKERS if n.endswith("_step")]:
    family(_name, lambda r, take, step=MAKERS[_name]: uneven(step(r, take), take, 0.14))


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
    shake = moving_noise(r, count(1.9), [(0, 260), (0.5, 420), (1, 120)], 1.1, 1.0) * swell(count(1.9), 0.1, 0.6, 0.3)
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


# --- Blades, and the Iron Golem's hammer ---

def glow_clash(r, stuff, size=1.0):
    """A blade of light bites: a white crack, a screaming flare and a long sizzle. Bigger blades burn lower and longer."""
    n = count(0.5 * size ** 0.6)
    k = vary(r, 0.14) / size ** 0.45
    spits = np.abs(unit(low(r.standard_normal(n), 130))) ** 2
    sizzle = band(noise(r, n), 2600, 11000) * (0.25 + spits) * decay(n, 0.13 * size ** 0.6, 0.0006)
    flare = fm(n, curve(n, (0, 2100 * k), (0.12, 1150 * k), (1, 520 * k), log=True), 1.37, curve(n, (0, 5.5), (0.3, 3), (1, 1))) * decay(n, 0.085 * size ** 0.5, 0.0006)
    buzz = drive(saw(n, 118 * k) + saw(n, 119.7 * k), 2.5) * (0.4 + spits) * decay(n, 0.12 * size ** 0.6, 0.001)
    layers = [(unit(sizzle), 1.0), (flare, 0.75), (band(buzz, 180, 3200), 0.5), (high(noise(r, count(0.012)), 2500) * decay(count(0.012), 0.003, 0.0001), 1.0)]
    if size > 1.5:
        layers.append((thump(0.5, 140, 44, 0.11), 0.7))
    if stuff == "metal":
        layers.append((struck(r, 0.7, 1500 * k, BAR, 0.13, 0.6, 0.03), 0.4))
    elif stuff == "wood":
        layers += [(tick(r, r.uniform(1800, 4200), 0.012), 0.4, r.uniform(0.04, 0.35)) for _ in range(7)]
    else:
        layers.append((high(squelch(r, 0.2, 1100), 500), 0.35, 0.01))
    return room(r, mix(*layers), 0.5, 0.16, 7000)


def steel_clash(r, stuff, take):
    """A saber: a bright ring and the edge sliding off, nothing dull in it."""
    k = (0.9, 1.0, 1.12, 1.24)[take] * vary(r, 0.03)
    n = count(0.16)
    slide = moving_noise(r, n, [(0, 4200 * k), (1, 9500 * k)], 0.3) * decay(n, 0.04, 0.004)
    blade = [1, 1.51, 2.13, 2.76, 3.47, 4.3, 5.4]
    ring = mix((struck(r, 0.7, 1480 * k, blade, 0.15, 0.85, 0.04, 0.4), 1.0), (struck(r, 0.6, 2150 * k * vary(r, 0.05), blade, 0.11, 0.8, 0.04, 0.4), 0.8, r.uniform(0.004, 0.02)))
    much = {"metal": 1.0, "wood": 0.6, "flesh": 0.45}[stuff]
    layers = [(ring, much), (slide, 0.6), (tick(r, 6200 * k, 0.012), 0.8)]
    if stuff == "flesh":
        layers.append((high(squelch(r, 0.16, 1300), 600), 0.5, 0.006))
    elif stuff == "wood":
        layers.append((high(struck(r, 0.12, 900 * k, WOOD, 0.018, 0.7), 500), 0.5))
    return room(r, high(mix(*layers), 450), 0.5, 0.14, 8000)


def hammer(r, stuff):
    """A rune hammer the size of an ox: iron, then stone, then the ground."""
    head = struck(r, 1.0, 132 * vary(r, 0.12), PLATE, 0.2, 0.7)
    chips = [(struck(r, 0.1, r.uniform(280, 1200), STONE, 0.018, 0.8, 0.05), r.uniform(0.15, 0.4), r.uniform(0.05, 0.4)) for _ in range(9)]
    return room(r, mix((thump(0.7, 115 * vary(r, 0.12), 33, 0.18), 1.0), (head, 0.7), (struck(r, 0.4, 150 * vary(r, 0.12), STONE, 0.07, 0.8), 0.9), (surface(r, stuff, 1.0), 0.7, 0.004),
                       *chips, (rune(r, 0.6, 98), 0.35, 0.02)), 0.8, 0.2, 2400)


for _how, _maker in {"glow": glow_clash, "blazing": lambda r, stuff: glow_clash(r, stuff, 2.2), "hammer": hammer}.items():
    for _stuff in ("metal", "flesh", "wood"):
        family(f"hit_{_how}_{_stuff}", lambda r, take, m=_maker, s=_stuff: m(r, s))
for _stuff in ("metal", "flesh", "wood"):
    family(f"hit_steel_{_stuff}", lambda r, take, s=_stuff: steel_clash(r, s, take))


# --- The Iron Golem, which has no words: iron and rock that move by themselves ---

def grinding(r, seconds, start, end, grit=1.0):
    """Boulders turning against each other."""
    n = count(seconds)
    rub = creak(r, seconds, [(0, start), (0.5, end), (1, start * 0.8)], 95, tau=0.05)
    dust = moving_noise(r, n, [(0, 420), (0.5, 900), (1, 380)], 1.0, 0.7) * (0.35 + 0.65 * np.abs(unit(low(r.standard_normal(n), 28))))
    pebbles = [(struck(r, 0.08, r.uniform(300, 1300), STONE, 0.014, 0.8), r.uniform(0.2, 0.6), r.uniform(0.05, seconds * 0.85)) for _ in range(int(14 * seconds))]
    return mix((rub, 0.9), (unit(dust) * swell(n, 0.2, 0.4, 0.4), 0.55 * grit), (mix(*pebbles), 0.45 * grit))


def groan(r, seconds, *hz):
    """A great iron plate bending: a slow, wavering metal moan."""
    n = count(seconds)
    f = curve(n, *[(i / (len(hz) - 1), h) for i, h in enumerate(hz)], log=True) * (1 + 0.02 * unit(low(r.standard_normal(n), 7)))
    moan = fm(n, f, 1.41, curve(n, (0, 1.2), (0.5, 3.4), (1, 1.0))) + 0.5 * fm(n, f * 2.76, 1.0, 1.5)
    return low(drive(moan, 1.6), 1900) * swell(n, 0.25, 0.3, 0.45)


@sound
def dwarf_iron_golem_select(r, take):
    """It wakes: the core hums up, stone settles and a joint groans."""
    k = (0.88, 1.0, 1.16)[take]
    late = (0.0, 0.5, 0.25)[take]
    return room(r, mix((grinding(r, 0.8, 14 * k, 34 * k), 0.8), (groan(r, 0.85, 62 * k, (118, 88, 140)[take] * k, 70 * k), 0.8, 0.08), (rune(r, 0.8, 82 * k), 0.4),
                       (struck(r, 0.7, 96 * k, PLATE, 0.16, 0.6), 0.45, late), (thump(0.5, 80, 34, 0.14), 0.7, late)), 0.8, 0.22, 2600)


@sound
def dwarf_iron_golem_move(r, take):
    """Two slabs shift, one after the other, and iron follows."""
    k = (1.0, 0.85, 1.18)[take]
    second = (0.34, 0.42, 0.28)[take]
    slabs = [(mix((struck(r, 0.4, h * k, STONE, 0.09, 0.8), 1.0), (thump(0.5, 95, 36, 0.13), 1.0)), 0.8, t) for h, t in ((88, 0.05), (74, 0.05 + second))]
    return room(r, mix(*slabs, (grinding(r, 0.75, 26 * k, 55 * k, 1.2), 0.75), (groan(r, 0.55, 130 * k, 85 * k), 0.5, second)), 0.7, 0.2, 2600)


@sound
def dwarf_iron_golem_attack(r, take):
    """A roar out of a furnace door: rising iron, bursting rock."""
    k = (1.0, 1.15, 0.86)[take]
    n = count(0.85)
    furnace = moving_noise(r, n, [(0, 200), (0.4, 750 * k), (1, 220)], 1.0, 0.8) * swell(n, 0.2, 0.35, 0.45)
    fists = [(struck(r, 0.6, 120 * k, PLATE, 0.13, 0.75), 0.6, t) for t in ((0.0,), (0.0, 0.16), (0.3,))[take]]
    return room(r, mix((groan(r, 0.85, 70 * k, 190 * k, 95 * k), 1.0), (unit(furnace), 0.75), (grinding(r, 0.6, 40 * k, 80 * k, 1.3), 0.6), *fists, (thump(0.6, 105, 34, 0.15), 0.8)), 0.8, 0.22, 3000)


@sound
def dwarf_iron_golem_death(r, take):
    """The light goes out and it comes apart, block by block."""
    k = (1.0, 0.87, 1.13)[take]
    blocks = [(mix((struck(r, 0.4, r.uniform(70, 190), STONE, 0.08, 0.8), 1.0), (thump(0.5, 100, 36, 0.12), 0.8)), r.uniform(0.5, 1.0), 0.55 + i * 0.16 * vary(r, 0.3)) for i in range(6)]
    plates = [(struck(r, 0.8, r.uniform(110, 260), PLATE, 0.14, 0.75), 0.4, r.uniform(0.7, 1.5)) for _ in range(3)]
    dying = rune(r, 1.0, 98 * k) * np.linspace(1, 0, count(1.0))
    return room(r, mix((groan(r, 1.3, 150 * k, 95 * k, 42 * k), 1.0), (dying, 0.5), *blocks, *plates, (grinding(r, 1.6, 45 * k, 14 * k, 1.4), 0.6, 0.3)), 1.1, 0.24, 2600)
