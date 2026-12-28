"""Mining, building, the races' specials, the interface and the alerts."""
from book import sound
from synth import *
from voices import rune, speak
from weapons import vary


# --- Minerals ---

@sound
def dig(r, take):
    """A pick on glowing crystal."""
    k = vary(r, 0.1)
    chips = [(struck(r, 0.15, r.uniform(2200, 4600), CRYSTAL, 0.025, 0.5), 0.16, r.uniform(0.03, 0.2)) for _ in range(4)]
    return room(r, mix((struck(r, 0.4, 860 * k, CRYSTAL, 0.07, 0.6), 0.8), (tick(r, 3600, 0.02), 0.7), (thump(0.15, 210, 90, 0.035), 0.5), *chips), 0.3, 0.12, 6000)


@sound
def deliver(r, take):
    gems = [(struck(r, 0.4, f * vary(r, 0.02), CRYSTAL, 0.07, 0.45), 0.5, i * 0.045) for i, f in enumerate((1174, 1568, 1760))]
    return mix(*gems, (struck(r, 0.2, 260, WOOD, 0.04), 0.35), (tick(r, 2800, 0.02), 0.3))


# --- Putting buildings up ---

@sound
def human_build(r, take):
    if take % 2 == 0:
        k = vary(r, 0.1)
        return room(r, mix((struck(r, 0.3, 760 * k, BAR, 0.05, 0.6), 0.9), (struck(r, 0.2, 240 * k, PLATE, 0.04, 0.6), 0.5), (tick(r, 3800, 0.015), 0.5)), 0.3, 0.14)
    n = count(0.4)
    weld = high(noise(r, n), 2500) * np.abs(unit(low(r.standard_normal(n), 100))) ** 2
    return mix((unit(weld) * swell(n, 0.05, 0.6, 0.35), 0.8), (drive(saw(n, 100.0), 2) * swell(n, 0.05, 0.6, 0.35), 0.22))


@sound
def elf_build(r, take):
    k = vary(r, 0.1)
    n = count(0.9)
    sprout = [(struck(r, 0.12, r.uniform(500, 1200), WOOD, 0.015, 0.6), 0.2, r.uniform(0.05, 0.7)) for _ in range(6)]
    return room(r, mix((creak(r, 0.9, [(0, 18), (0.6, 46), (1, 26)], 240 * k, tau=0.03) * swell(n, 0.25, 0.3, 0.45), 0.8),
                       (whoosh(r, 0.8, 1500, 3800, 0.6), 0.25), *sprout, (struck(r, 0.8, 880 * k, CRYSTAL, 0.2, 0.3), 0.1, 0.4)), 0.6, 0.22)


@sound
def dwarf_build(r, take):
    """A winch hauling a finished hall out of the ground, one click at a time."""
    k = vary(r)
    clicks = [(struck(r, 0.18, 430 * k * vary(r, 0.03), BAR, 0.035, 0.6), 0.8, i * 0.13) for i in range(5)]
    grind = moving_noise(r, count(0.7), [(0, 240), (1, 330)], 0.9, 0.8) * swell(count(0.7), 0.15, 0.6, 0.25)
    chain = [(struck(r, 0.1, r.uniform(1300, 2400), BAR, 0.02), 0.13, r.uniform(0, 0.65)) for _ in range(9)]
    return room(r, mix(*clicks, *chain, (unit(grind), 0.7)), 0.4, 0.15, 2800)


def fall(r, seconds, start, end):
    """Something large coming down from orbit: a howl that falls in pitch and a roar that grows."""
    n = count(seconds)
    howl = fm(n, curve(n, (0, start), (1, end), log=True) * (1 + 0.01 * unit(low(r.standard_normal(n), 14))), 1.005, 1.8)
    roar = moving_noise(r, n, [(0, 700), (1, 320)], 1.2, 0.6)
    grow = np.linspace(0, 1, n) ** 1.8
    return unit(mix((howl * grow, 0.35), (unit(roar) * (0.15 + 0.85 * grow), 1.0)))


@sound
def orc_build(r, take):
    return fall(r, 1.6, 900 * vary(r), 240)


@sound
def orc_pod_fall(r, take):
    return fall(r, 1.2, 1500 * vary(r), 420)


@sound
def orc_building_land(r, take):
    k = vary(r)
    bits = [(struck(r, 0.25, r.uniform(250, 1300), PLATE, 0.04, 0.88, 0.08), 0.22, r.uniform(0.1, 0.6)) for _ in range(9)]
    return room(r, mix((blast(r, 1.3, 38 * k, 2200, 0.55, 0.6, 4.0), 1.0), (struck(r, 0.9, 74 * k, PLATE, 0.2, 0.85, 0.06), 0.6), *bits), 1.0, 0.22, 2200)


@sound
def orc_pod_land(r, take):
    k = vary(r)
    hatch = struck(r, 0.2, 470 * k, PLATE, 0.04, 0.88, 0.07)
    return mix((blast(r, 0.5, 68 * k, 2400, 0.18, 0.6, 3.5), 1.0), (struck(r, 0.4, 165 * k, PLATE, 0.09, 0.85, 0.06), 0.6), (hatch, 0.4, 0.24),
               (moving_noise(r, count(0.3), [(0, 3000), (1, 1500)], 0.9) * decay(count(0.3), 0.08, 0.02), 0.2, 0.2))


## The four notes each race announces itself with: sure, open, heavy and wrong.
CALLS = {"human": (293.7, 440.0, 587.3), "elf": (587.3, 880.0, 1318.5), "dwarf": (146.8, 220.0, 293.7), "orc": (110.0, 116.5, 82.4)}


@sound
def human_built(r, take):
    notes = [(low(fm(count(0.5), f, 1.0, 1.1) * decay(count(0.5), 0.16, 0.008), 3500), 0.4, 0.1 + i * 0.1) for i, f in enumerate(CALLS["human"])]
    return room(r, mix((struck(r, 0.5, 190, PLATE, 0.1), 0.6), (servo(r, 0.3, [(0, 180), (1, 480)]) * swell(count(0.3), 0.2, 0.3, 0.5), 0.2), *notes), 0.6, 0.22)


@sound
def elf_built(r, take):
    notes = [(struck(r, 1.0, f, CRYSTAL, 0.25, 0.35, 0.002), 0.4, i * 0.09) for i, f in enumerate(CALLS["elf"])]
    return room(r, mix(*notes, (whoosh(r, 0.6, 1600, 5000, 0.4), 0.4), (creak(r, 0.4, [(0, 60), (1, 25)], 260), 0.25)), 1.2, 0.32, 6000)


@sound
def dwarf_built(r, take):
    return room(r, mix((struck(r, 1.0, 587.3, BAR, 0.25, 0.5, 0.003), 0.7), (struck(r, 1.0, 440, BAR, 0.25, 0.5, 0.003), 0.6, 0.18), (thump(0.4, 120, 50, 0.1), 0.8),
                       (rune(r, 0.9, 146.8), 0.45, 0.1)), 0.9, 0.25, 3500)


@sound
def orc_built(r, take):
    return room(r, mix((struck(r, 0.6, 210, PLATE, 0.12, 0.88, 0.07), 0.6), (speak(r, [(0.3, 0.9, 1.3, "o", "a", ""), (0.2, 1.3, 1.1, "a", "a", "h")], 88, 0.65, 1.0, 0.3), 0.9, 0.06),
                       (thump(0.4, 110, 40, 0.12), 0.8)), 0.5, 0.16)


@sound
def human_trained(r, take):
    return uneven(mix((servo(r, 0.3, [(0, 180), (0.6, 520), (1, 420)]) * swell(count(0.3), 0.2, 0.4, 0.4), 0.5), (struck(r, 0.35, 330 * vary(r), PLATE, 0.07), 0.6, 0.2), (tick(r, 1600, 0.05), 0.4), (moving_noise(r, count(0.3), [(0, 2600), (1, 900)], 0.8) * decay(count(0.3), 0.08, 0.01), 0.3)), take, 0.07)


@sound
def elf_trained(r, take):
    n = count(0.5)
    rise = moving_noise(r, n, [(0, 900), (1, 3800)], 0.7) * swell(n, 0.5, 0.2, 0.3)
    return room(r, mix((rise, 0.5), (bubbles(r, 0.4, 6, 400, 1200), 0.35), (struck(r, 0.8, 880 * vary(r, 0.005), CRYSTAL, 0.2, 0.35, 0.002), 0.35, 0.25),
                       (creak(r, 0.3, [(0, 40), (1, 90)], 420), 0.3)), 0.7, 0.28, 6000)


@sound
def dwarf_trained(r, take):
    gate = moving_noise(r, count(0.4), [(0, 400), (1, 260)], 0.8, 0.6) * swell(count(0.4), 0.2, 0.4, 0.4)
    return room(r, mix((gate, 0.5), (struck(r, 0.6, 440 * vary(r, 0.01), BAR, 0.14, 0.5), 0.6, 0.18), (speak(r, [(0.16, 1.05, 0.85, "o", "uh", "h")], 96, 0.84, 0.35), 0.7, 0.24)), 0.5, 0.18)


@sound
def orc_trained(r, take):
    return mix((speak(r, [(0.22, 0.95, 1.25, "uh", "a", "")], 92 * vary(r), 0.74, 0.95, 0.3), 0.9), (struck(r, 0.25, 480, PLATE, 0.05, 0.88, 0.07), 0.4))


def fanfare(r, notes, voice, step):
    return mix(*[(voice(f), 0.55, i * step) for i, f in enumerate(notes)])


@sound
def human_researched(r, take):
    voice = lambda f: low(saw(count(0.6), f) + saw(count(0.6), f * 1.004), 2200) * decay(count(0.6), 0.2, 0.012)
    return room(r, mix(fanfare(r, (293.7, 370, 440, 587.3), voice, 0.09), (radio(r, noise(r, count(0.12)) * 0.2), 0.15)), 0.8, 0.28)


@sound
def elf_researched(r, take):
    voice = lambda f: pluck(r, 1.0, f, 0.6, 0.5)
    return room(r, mix(fanfare(r, (440, 587.3, 659.3, 880, 1174.7), voice, 0.075), (whoosh(r, 0.8, 2000, 6000, 0.5), 0.2)), 1.3, 0.35, 6500)


@sound
def dwarf_researched(r, take):
    return room(r, mix((struck(r, 1.4, 293.7, BELL, 0.4, 0.6, 0.002), 0.7), (struck(r, 0.4, 700, BAR, 0.07), 0.5), (rune(r, 1.1, 146.8), 0.6, 0.1), (rune(r, 0.9, 220), 0.4, 0.3)), 1.2, 0.3, 3500)


@sound
def orc_researched(r, take):
    drums = [(thump(0.3, 150, 55, 0.08), 0.9, t) for t in (0.0, 0.14, 0.28)]
    return room(r, mix(*drums, (speak(r, [(0.45, 0.9, 1.35, "o", "a", "h")], 74, 0.6, 1.0, 0.3), 0.8, 0.3), (struck(r, 0.4, 190, PLATE, 0.09, 0.88, 0.07), 0.5, 0.28)), 0.7, 0.22)


# --- What only one race does ---

@sound
def rally_flag(r, take):
    cloth = moving_noise(r, count(0.7), [(0, 900), (0.3, 1800), (1, 800)], 0.8) * (0.4 + 0.6 * np.abs(np.sin(math.tau * 5.5 * times(count(0.7))))) * swell(count(0.7), 0.15, 0.3, 0.55)
    horn = [(low(saw(count(0.5), f) + saw(count(0.5), f * 1.005), 1500) * swell(count(0.5), 0.08, 0.45, 0.47), 0.3, t) for f, t in ((293.7, 0.1), (440, 0.32))]
    return room(r, mix((thump(0.3, 150, 60, 0.07), 0.9), (struck(r, 0.4, 330, BAR, 0.07), 0.4), (cloth, 0.6, 0.12), *horn), 0.9, 0.28)


@sound
def lifebloom(r, take):
    notes = [(struck(r, 1.2, f, CRYSTAL, 0.3, 0.3, 0.002), 0.35, 0.15 + i * 0.1) for i, f in enumerate((587.3, 740, 880, 1174.7))]
    return room(r, mix(*notes, (creak(r, 0.5, [(0, 25), (1, 90)], 340), 0.4), (bubbles(r, 0.5, 8, 350, 1100), 0.3, 0.1), (whoosh(r, 0.9, 1200, 5000, 0.6), 0.3)), 1.4, 0.35, 6500)


@sound
def paratroop(r, take):
    """A war horn, bellowing, and the launch."""
    n = count(1.1)
    f = curve(n, (0, 82), (0.12, 110), (0.8, 110), (1, 98), log=True)
    horn = drive(low(saw(n, f) + saw(n, f * 1.01) + saw(n, f * 1.5) * 0.4, 1300), 1.6) * swell(n, 0.08, 0.6, 0.32)
    return room(r, mix((unit(horn), 0.8), (speak(r, [(0.6, 1.0, 1.4, "o", "a", "h")], 76, 0.6, 1.0, 0.4), 0.6, 0.3), (whoosh(r, 0.9, 300, 2400, 0.7, 1.0), 0.6, 0.5)), 1.2, 0.3, 3000)


def joints(r, notes, hiss_first):
    steam = moving_noise(r, count(0.6), [(0, 4500), (1, 1700)], 0.9) * decay(count(0.6), 0.16, 0.02)
    clanks = [(struck(r, 0.5, f, BAR, 0.09, 0.6), 0.6, 0.12 + i * 0.22) for i, f in enumerate(notes)]
    gears = moving_noise(r, count(1.0), [(0, 260), (1, 420)], 0.8, 0.6) * swell(count(1.0), 0.15, 0.5, 0.35)
    return mix((steam, 0.5, 0.0 if hiss_first else 0.75), *clanks, (unit(gears), 0.6))


@sound
def detach(r, take):
    return room(r, mix(joints(r, (260, 330, 440), True), (rune(r, 1.0, 110), 0.35)), 0.7, 0.2, 3000)


@sound
def anchor(r, take):
    return room(r, mix(joints(r, (440, 330, 220), False), (thump(0.7, 95, 32, 0.2), 1.1, 0.8), (struck(r, 0.7, 98, STONE, 0.1), 0.6, 0.8), (rune(r, 1.0, 82), 0.35, 0.3)), 0.8, 0.22, 2600)


# --- The interface: gold, glass and a little cyan energy ---

def glass(r, f, seconds=0.35, tau=0.07):
    return struck(r, seconds, f, CRYSTAL, tau, 0.35, 0.001)


@sound
def ui_hover(r, take):
    return mix((glass(r, (1480, 1568, 1661)[take], 0.09, 0.016), 0.7), (tick(r, 5200, 0.01), 0.25))


@sound
def ui_click(r, take):
    return mix((struck(r, 0.12, 620 * vary(r, 0.02), BAR, 0.022, 0.5), 0.7), (tick(r, 3200, 0.012), 0.6), (glass(r, 1174.7, 0.22, 0.04), 0.35, 0.012), (thump(0.08, 260, 120, 0.02), 0.5))


@sound
def ui_refused(r, take):
    n = count(0.13)
    buzz = low(saw(n, 116.5) + saw(n, 123.5), 900) * swell(n, 0.05, 0.5, 0.45)
    return mix((buzz, 0.6), (buzz, 0.5, 0.13), (struck(r, 0.15, 190, WOOD, 0.03), 0.5))


@sound
def ui_page_open(r, take):
    return mix((whoosh(r, 0.22, 900, 4200, 0.6, 0.7), 0.45), (glass(r, 880), 0.35, 0.05), (glass(r, 1174.7), 0.35, 0.1), (tick(r, 2400, 0.02), 0.35))


@sound
def ui_page_back(r, take):
    return mix((whoosh(r, 0.2, 3800, 900, 0.2, 0.7), 0.45), (glass(r, 1174.7), 0.3, 0.0), (glass(r, 880), 0.35, 0.06), (tick(r, 2000, 0.02), 0.35))


@sound
def ui_menu_open(r, take):
    return room(r, mix((thump(0.3, 160, 70, 0.07), 0.8), (struck(r, 0.6, 293.7, BELL, 0.13, 0.5, 0.002), 0.5), (whoosh(r, 0.35, 500, 2400, 0.4), 0.4)), 0.7, 0.25)


@sound
def ui_menu_close(r, take):
    return room(r, mix((thump(0.2, 130, 60, 0.05), 0.7), (struck(r, 0.5, 220, BELL, 0.1, 0.5, 0.002), 0.45), (whoosh(r, 0.25, 2200, 500, 0.25), 0.35)), 0.6, 0.2)


@sound
def ui_join(r, take):
    return room(r, mix((glass(r, 587.3, 0.7, 0.16), 0.5), (glass(r, 880, 0.7, 0.16), 0.5, 0.1), (struck(r, 0.2, 240, WOOD, 0.04), 0.4)), 0.8, 0.3)


@sound
def ui_leave(r, take):
    return room(r, mix((glass(r, 880, 0.6, 0.13), 0.45), (glass(r, 587.3, 0.7, 0.16), 0.5, 0.11), (struck(r, 0.2, 200, WOOD, 0.04), 0.4)), 0.8, 0.28)


@sound
def ui_choice(r, take):
    return mix((struck(r, 0.2, 440, BAR, 0.035, 0.45), 0.6), (glass(r, 1318.5, 0.25, 0.05), 0.4, 0.02), (tick(r, 2600, 0.015), 0.4))


@sound
def ui_start(r, take):
    n = count(1.3)
    lift = moving_noise(r, n, [(0, 300), (0.7, 3200), (1, 1500)], 0.9, 0.4) * swell(n, 0.65, 0.05, 0.3)
    hit = [(struck(r, 1.6, f, BELL, 0.45, 0.55, 0.002), 0.4, 0.85) for f in (146.8, 220, 293.7)]
    return room(r, mix((lift, 0.6), (thump(0.3, 130, 60, 0.07), 0.35), *hit, (thump(1.0, 110, 36, 0.28), 1.0, 0.85)), 1.6, 0.32, 5000)


@sound
def ui_spot_good(r, take):
    return mix((struck(r, 0.25, 330, WOOD, 0.05), 0.7), (thump(0.2, 170, 80, 0.045), 0.7), (glass(r, 880, 0.4, 0.08), 0.35, 0.02), (glass(r, 1318.5, 0.4, 0.08), 0.3, 0.06))


@sound
def ui_spot_bad(r, take):
    return mix((struck(r, 0.2, 150, WOOD, 0.04), 0.8), (struck(r, 0.3, 185, PLATE, 0.04, 0.6), 0.4), (low(saw(count(0.16), 98.0), 700) * swell(count(0.16), 0.05, 0.4, 0.55), 0.5, 0.02))


@sound
def ui_rally(r, take):
    return mix((glass(r, 740, 0.4, 0.08), 0.45), (glass(r, 987.8, 0.5, 0.1), 0.45, 0.07), (whoosh(r, 0.2, 1200, 3600, 0.4), 0.3))


@sound
def building_select(r, take):
    return mix((struck(r, 0.3, 220 * vary(r, 0.15), STONE, 0.06), 0.7), (thump(0.18, 130, 65, 0.045), 0.6), (glass(r, 1174.7, 0.3, 0.05), 0.2, 0.02))


@sound
def deposit_select(r, take):
    return room(r, mix((struck(r, 0.6, 988, CRYSTAL, 0.13, 0.5), 0.6), (struck(r, 0.6, 1480, CRYSTAL, 0.11, 0.4), 0.3, 0.04)), 0.5, 0.22, 7000)


# --- Alerts ---

def horn(n, f, bright=1500):
    return unit(low(saw(n, f) + saw(n, f * 1.006) + 0.5 * saw(n, f * 0.5), bright))


@sound
def under_attack(r, take):
    calls = [(horn(count(0.24), f, 2000) * swell(count(0.24), 0.08, 0.5, 0.42), 0.6, t) for f, t in ((349.2, 0), (293.7, 0.2), (349.2, 0.4))]
    return room(r, mix(*calls, (thump(0.4, 140, 48, 0.1), 0.8), (thump(0.4, 140, 48, 0.1), 0.8, 0.4)), 0.9, 0.28)


@sound
def base_attack(r, take):
    tolls = [(struck(r, 1.0, 233.1, BELL, 0.3, 0.7, 0.003), 0.7, t) for t in (0, 0.3, 0.6)]
    call = horn(count(0.9), curve(count(0.9), (0, 146.8), (0.15, 174.6), (1, 164.8), log=True), 1500) * swell(count(0.9), 0.1, 0.5, 0.4)
    return room(r, mix(*tolls, (call, 0.6, 0.05), (thump(0.5, 120, 42, 0.13), 0.8)), 1.1, 0.28)


@sound
def low_minerals(r, take):
    """Two hollow knocks on an empty crate and a crystal that will not ring."""
    dull = struck(r, 0.12, 1046, CRYSTAL, 0.018, 0.5)
    knocks = [(struck(r, 0.25, f, WOOD, 0.05, 0.6), 0.8, t) for f, t in ((247, 0.0), (185, 0.15))]
    return room(r, mix(*knocks, (dull, 0.45, 0.004), (dull, 0.35, 0.154), (low(saw(count(0.2), 92.5), 600) * swell(count(0.2), 0.05, 0.4, 0.55), 0.35, 0.15)), 0.3, 0.12)


@sound
def limit_reached(r, take):
    return room(r, mix(*[(struck(r, 0.4, f, BAR, 0.08, 0.5), 0.6, t) for f, t in ((440, 0), (440, 0.12), (311.1, 0.24))], (thump(0.2, 140, 70, 0.05), 0.5, 0.24)), 0.4, 0.16)


@sound
def idle_worker(r, take):
    return room(r, mix((struck(r, 0.3, 660, WOOD, 0.045, 0.5), 0.6), (struck(r, 0.3, 880, WOOD, 0.045, 0.5), 0.6, 0.13), (glass(r, 1318.5, 0.4, 0.08), 0.18, 0.13)), 0.4, 0.18)


@sound
def side_out(r, take):
    """Someone has been knocked out of the match."""
    fallen = horn(count(1.2), curve(count(1.2), (0, 146.8), (0.6, 138.6), (1, 110), log=True), 900) * swell(count(1.2), 0.1, 0.4, 0.5)
    return room(r, mix((struck(r, 1.8, 146.8, BELL, 0.5, 0.65, 0.003), 0.8), (thump(0.9, 100, 34, 0.25), 1.0), (fallen, 0.5, 0.1)), 1.8, 0.35, 3000)
