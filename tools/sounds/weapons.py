"""How every unit and tower attacks, by data/weapons.json: one sound for each gun, and one for each move of each
fighter. Fighters' sounds are the swing only and reach their loudest as the blow lands; bodies.py has what it lands on.
Guns that fire many rounds are one long sound, with the rounds where the picture shows them."""
import json
import pathlib
from book import MAKERS, family, sound
from synth import *
from voices import rune, speak, PHRASES

ROOT = pathlib.Path(__file__).resolve().parents[2]
WEAPONS = json.loads((ROOT / "data/weapons.json").read_text("utf-8"))
## Seconds from the start of a swing to the blow, as in src/ui/unit_motion.gd.
LANDS = {"light": 0.09, "heavy": 0.115, "mech": 0.14}


def vary(r, amount=0.06):
    return r.uniform(1 - amount, 1 + amount)


def rounds(name):
    """When each round of a weapon goes off."""
    weapon = WEAPONS[name]
    return [i * weapon.get("gap", 0) for i in range(weapon.get("rounds", 1))]


# --- What weapons are made of ---

def plasma(r, seconds, hz):
    """The crackling hum of a hot blade as it sweeps past."""
    n = count(seconds)
    f = curve(n, (0, hz * 0.8), (0.4, hz * 1.35), (1, hz * 0.75), log=True)
    hum = fm(n, f, 1.005, 2.2) + 0.5 * fm(n, f * 2, 3.01, 1.4)
    spit = high(noise(r, n), 3000) * (np.abs(unit(low(r.standard_normal(n), 60))) ** 3)
    return unit(low(hum, 3800) + 0.8 * spit) * swell(n, 0.35, 0.1, 0.55)


def lightning(r, seconds):
    n = count(seconds)
    arc = high(noise(r, n), 1400) * np.abs(unit(low(r.standard_normal(n), 90))) ** 2
    buzz = drive(saw(n, 118 * (1 + 0.05 * unit(low(r.standard_normal(n), 40)))), 2.5) * np.abs(unit(low(r.standard_normal(n), 55)))
    return unit(unit(arc) + 0.6 * high(buzz, 500)) * decay(n, seconds / 3.2, 0.001)


def powder(r, seconds, body, bright, tail):
    """Black powder: the lock, a fat bang and a lot of smoke."""
    lock = mix(tick(r, 3400, 0.015), (tick(r, 2300, 0.02), 0.7, 0.012))
    smoke = moving_noise(r, count(seconds), [(0, 2200), (0.4, 900), (1, 400)], 1.1, 0.6) * decay(count(seconds), tail, 0.01)
    return mix((lock, 0.35), (blast(r, seconds, body, bright, tail, 0.9, 3.2), 1.0, 0.012), (smoke, 0.35, 0.02))


def steam(r, seconds, hz=3600):
    n = count(seconds)
    return moving_noise(r, n, [(0, hz), (1, hz * 0.5)], 0.9) * decay(n, seconds / 3.5, 0.008)


def motor(r, seconds, *pitch):
    return servo(r, seconds, pitch) * swell(count(seconds), 0.2, 0.4, 0.4)


def burn(r, seconds, hz, rough=0.4):
    """A rocket's engine going away."""
    n = count(seconds)
    fire = moving_noise(r, n, [(0, hz * 0.4), (0.15, hz), (1, hz * 0.28)], 1.0, 0.4) * swell(n, 0.05, 0.22, 0.73)
    return unit(fire * (1 - rough + rough * unit(low(r.standard_normal(n), 45))))


def toss(r, seconds, hz):
    """Something heavy sailing through the air in an arc."""
    n = count(seconds)
    return moving_noise(r, n, [(0, hz), (0.4, hz * 1.35), (1, hz * 0.7)], 0.35, 0.3) * swell(n, 0.25, 0.3, 0.45)


def grunt(r, hz, size, growl, breath=0.3, kind=0):
    return speak(r, [PHRASES["move"][1], PHRASES["attack"][0], PHRASES["attack"][2]][kind], hz, size, growl, breath, 0.75)


# --- Fighters. Each move cuts the air its own way, and each fighter adds what it holds. ---

def swing(r, move, size, pitch=1.0):
    """The air a weapon moves: chops fall, slashes sweep wide, thrusts stab and bites hiss shut."""
    lands = LANDS[size]
    heft = {"light": 1.0, "heavy": 0.62, "mech": 0.36}[size] * pitch * vary(r, 0.1)
    if move == "thrust":
        return mix((whoosh(r, lands * 2.0, 700 * heft, 4200 * heft, 0.5, 0.45), 1.0), (thump(0.12, 260 * heft, 90 * heft, 0.03), 0.4, lands * 0.8))
    if move == "slash":
        return mix((whoosh(r, lands * 3.8, 420 * heft, 2900 * heft, 0.27, 0.8), 1.0), (whoosh(r, lands * 3.4, 1800 * heft, 5200 * heft, 0.32, 0.4), 0.35))
    if move == "bite":
        n = count(lands * 1.6)
        hiss = moving_noise(r, n, [(0, 1100 * heft), (0.6, 3600 * heft), (1, 1500 * heft)], 0.7) * swell(n, 0.5, 0.1, 0.4)
        return mix((hiss, 0.8), (tick(r, 1900 * heft, 0.04), 0.8, lands), (tick(r, 2500 * heft, 0.03), 0.5, lands + 0.012))
    n = count(lands * 2.6)
    fall_ = moving_noise(r, n, [(0, 2400 * heft), (0.38, 1500 * heft), (1, 380 * heft)], 0.8, 0.4) * swell(n, 0.36, 0.06, 0.58)
    return mix((unit(fall_), 1.0), (thump(lands * 3, 170 * heft, 62 * max(heft, 0.6), lands * 0.7), 0.7, lands * 0.8))


def glow_swing(r, lands, seconds, hz, move):
    """A blade of light: a steady hum that bends up as it comes round and sinks as it passes."""
    n = count(seconds)
    top = {"slash": 1.75, "chop": 1.5, "thrust": 2.1}[move] * vary(r, 0.06)
    at = lands / seconds
    f = curve(n, (0, hz), (at, hz * top), (min(0.95, at * 2.6), hz * 0.86), (1, hz * 0.95), log=True)
    hum = 0.8 * saw(n, f) + 0.7 * saw(n, f * 1.007) + 0.5 * saw(n, f * 2.013) + 0.5 * np.sin(math.tau * np.cumsum(f) / SR)
    # Moving fast opens it up; the flutter is the light itself.
    open_ = swell(n, at, 0.08, 1 - at - 0.08)
    hum = low(hum, 900) * 0.8 + band(hum, 900, 4200) * open_ * 1.3
    hum = unit(hum) * (1 + 0.22 * np.sin(math.tau * 57 * times(n))) * (0.25 + 0.75 * open_) * swell(n, 0.06, 0.5, 0.44)
    air = whoosh(r, seconds * 0.8, 900, 5200 * top / 1.7, min(0.8, lands / seconds / 0.8), 0.6)
    return mix((hum, 1.0), (air, 0.4))


def steel_swing(r, lands, pitch, move):
    """A thin blade through the air: quick, narrow and high."""
    long = {"slash": 2.6, "chop": 2.2, "thrust": 1.7}[move]
    n = count(lands * long)
    f = curve(n, (0, 2600 * pitch), (0.38, 8200 * pitch * vary(r, 0.08)), (1, 3200 * pitch), log=True)
    peak = min(0.6, 1 / long)
    edge = moving_noise(r, n, [(0, 2600 * pitch), (peak, 7800 * pitch * vary(r, 0.08)), (1, 3000 * pitch)], 0.22, 0.2) * swell(n, peak, 0.05, 0.95 - peak)
    sing = np.sin(math.tau * np.cumsum(f * 0.5) / SR) * swell(n, peak, 0.05, 0.95 - peak)
    return mix((unit(edge), 1.0), (sing, 0.10), (whoosh(r, lands * long, 1500 * pitch, 4200 * pitch, peak, 0.35), 0.35))


def claws(r, hz, many=3):
    return mix(*[(whoosh(r, 0.13, hz, hz * 3.2 * vary(r, 0.12), 0.4, 0.4), 0.8, i * 0.024) for i in range(many)])


def rattle(r, seconds, many, lo, hi, ratios, tau=0.02):
    return mix(*[(struck(r, tau * 6, r.uniform(lo, hi), ratios, tau, 0.7), r.uniform(0.4, 1), r.uniform(0, seconds)) for _ in range(many)])


## Fighter: (size, pitch of its swing, level of its swing, what else is heard and when). Blades have their own way, below.
FIGHTERS = {
    "human_vanguard": ("light",),
    "human_juggernaut": ("light", 0.7, 0.9, lambda r: [(motor(r, 0.2, (0, 140), (0.6, 430), (1, 200)), 0.35, 0), (steam(r, 0.25), 0.45, 0.07), (struck(r, 0.3, 190 * vary(r), PLATE, 0.06), 0.35, 0.08)]),
    "human_aegis": ("heavy", 0.9, 0.8, lambda r: [(lightning(r, 0.32), 0.6, 0.05), (motor(r, 0.3, (0, 110), (0.6, 300), (1, 150)), 0.3, 0), (fm(count(0.25), 220, 1.5, 3.0) * swell(count(0.25), 0.4, 0.1, 0.5), 0.3, 0)]),
    "human_paladin": ("mech",),
    "elf_thornling": ("light", 1.3, 0.35, lambda r: [(claws(r, 1500), 0.9, 0), (creak(r, 0.14, [(0, 140), (1, 260)], 900 * vary(r)), 0.3, 0.02)]),
    "elf_sylvan_stalker": ("light",),
    "elf_briar_guardian": ("light", 0.75, 0.9, lambda r: [(creak(r, 0.26, [(0, 40), (0.6, 120), (1, 50)], 260 * vary(r)), 0.5, 0), (rattle(r, 0.16, 8, 900, 2400, WOOD, 0.012), 0.35, 0.03)]),
    "elf_rootbound": ("heavy", 0.9, 0.8, lambda r: [(creak(r, 0.4, [(0, 24), (0.5, 70), (1, 30)], 140 * vary(r), tau=0.04), 0.7, 0), (moving_noise(r, count(0.3), [(0, 1300), (1, 500)], 0.9, 0.5) * swell(count(0.3), 0.3, 0.2, 0.5), 0.5, 0.02)]),
    "elf_ironbark": ("heavy", 1.1, 0.8, lambda r: [(struck(r, 0.25, 210 * vary(r), WOOD, 0.05, 0.8), 0.7, 0.05), (struck(r, 0.25, 170 * vary(r), WOOD, 0.05, 0.8), 0.6, 0.12), (whoosh(r, 0.4, 2200, 4800, 0.35), 0.2, 0)]),
    "elf_carnivora": ("heavy", 1.2, 0.6, lambda r: [(mix(struck(r, 0.2, 330 * vary(r), WOOD, 0.04, 0.8), (tick(r, 1900, 0.04), 0.7)), 0.9, 0.11), (squelch(r, 0.28, 520), 0.6, 0.12),
                                                     (throat(r, 0.3, [(0, 90), (0.5, 150), (1, 70)], [(0, "e"), (1, "a")], 0.7, 0.7, 0.6) * swell(count(0.3), 0.3, 0.3, 0.4), 0.4, 0)]),
    "elf_treant_colossus": ("mech", 1.0, 0.9, lambda r: [(creak(r, 0.75, [(0, 12), (0.3, 46), (1, 14)], 85 * vary(r), tau=0.07), 0.8, 0), (thump(0.8, 85, 34, 0.2), 0.8, 0.12), (whoosh(r, 0.6, 1800, 4200, 0.3), 0.25, 0)]),
    "dwarf_ironguard": ("light", 0.9, 1.0, lambda r: [(struck(r, 0.4, 720 * vary(r), BAR, 0.09, 0.45), 0.2, 0.05), (grunt(r, 104, 0.86, 0.3, 0.1), 0.3, 0)]),
    "dwarf_rune_berserker": ("light", 1.1, 0.7, lambda r: [(whoosh(r, 0.24, 900, 3400, 0.4, 0.5), 0.6, 0.07), (rune(r, 0.35, 294 * vary(r, 0.02)), 0.4, 0), (grunt(r, 128, 0.88, 0.7, 0.2, 1), 0.55, 0)]),
    "dwarf_mountainbreaker": ("light", 0.6, 0.9, lambda r: [(steam(r, 0.35, 4400), 0.6, 0.06), (struck(r, 0.35, 240 * vary(r), PLATE, 0.07, 0.65), 0.5, 0.07), (struck(r, 0.12, 820, BAR, 0.02), 0.25, 0)]),
    "dwarf_bulwark": ("heavy", 0.8, 0.9, lambda r: [(struck(r, 0.3, 150 * vary(r), STONE, 0.06, 0.7), 0.7, 0.09), (struck(r, 0.4, 330 * vary(r), BAR, 0.09, 0.5), 0.25, 0.1), (rattle(r, 0.12, 4, 500, 900, PLATE), 0.2, 0)]),
    "dwarf_runewarden": ("heavy", 1.3, 0.8, lambda r: [(rune(r, 0.5, 147 * vary(r, 0.02)), 0.6, 0), (struck(r, 0.7, 587, BELL, 0.16, 0.45, 0.002), 0.18, 0.08)]),
    "dwarf_iron_golem": ("mech", 0.9, 0.9, lambda r: [(moving_noise(r, count(0.6), [(0, 260), (0.3, 520), (1, 200)], 0.9, 0.8) * swell(count(0.6), 0.25, 0.2, 0.55), 0.7, 0), (struck(r, 0.7, 98 * vary(r), PLATE, 0.18, 0.6), 0.45, 0.1), (rune(r, 0.6, 65), 0.45, 0)]),
    "orc_gretchin_raider": ("light",),
    "orc_gorefang": ("light",),
    "orc_warbrute": ("light", 0.5, 1.0, lambda r: [(rattle(r, 0.2, 9, 1100, 2100, BAR, 0.015), 0.3, 0), (grunt(r, 76, 0.68, 0.95, 0.3, 1), 0.55, 0), (thump(0.35, 125, 48, 0.09), 0.6, 0.07)]),
    "orc_crusher": ("heavy", 0.8, 0.8, lambda r: [(engine(r, 0.4, [(0, 24), (0.6, 60), (1, 30)], 85) * swell(count(0.4), 0.2, 0.4, 0.4), 0.55, 0), (steam(r, 0.3, 2200), 0.35, 0.09), (struck(r, 0.4, 210 * vary(r), PLATE, 0.06, 0.88, 0.07), 0.45, 0.1)]),
    "orc_stomper": ("mech", 0.9, 0.6, lambda r: [(engine(r, 0.6, [(0, 40), (1, 16)], 65), 0.5, 0), (struck(r, 0.7, 92 * vary(r), PLATE, 0.13, 0.85, 0.06), 0.6, 0.12), (thump(0.9, 95, 32, 0.22), 0.9, 0.12), (steam(r, 0.4, 1800), 0.25, 0.14)]),
    "alien_small": ("light", 1.4, 0.7, lambda r: [(fm(count(0.2), curve(count(0.2), (0, 900), (0.4, 1900 * vary(r, 0.1)), (1, 700), log=True), 0.51, 3.0) * swell(count(0.2), 0.2, 0.2, 0.6), 0.45, 0),
                                                  *[(tick(r, r.uniform(1800, 3200), 0.02), 0.5, 0.06 + i * 0.02) for i in range(4)]]),
    "alien_large": ("heavy", 0.8, 0.8, lambda r: [(throat(r, 0.45, [(0, 60), (0.25, 140 * vary(r)), (1, 48)], [(0, "u"), (0.4, "a"), (1, "o")], 0.5, 0.8, 0.3) * swell(count(0.45), 0.15, 0.2, 0.65), 0.8, 0),
                                                  (low(fm(count(0.4), 300, 1.37, 3.5), 2500) * swell(count(0.4), 0.2, 0.1, 0.7), 0.25, 0)]),
}


## Blades of light: (seconds, pitch of the hum). Steel blades: how high they whistle.
GLOWS = {"human_vanguard": (0.42, 128), "human_paladin": (0.75, 78)}
STEEL = {"elf_sylvan_stalker": 1.12, "orc_gretchin_raider": 1.0, "orc_gorefang": 0.74}


def fight(name, move, r):
    if name in GLOWS:
        seconds, hz = GLOWS[name]
        out = glow_swing(r, LANDS[FIGHTERS[name][0]], seconds, hz * vary(r, 0.05), move)
        if name == "human_paladin":
            out = room(r, mix((out, 1.0), (motor(r, 0.45, (0, 90), (0.5, 230), (1, 110)), 0.2)), 0.5, 0.14, 3600)
        return out
    if name in STEEL:
        out = steel_swing(r, LANDS["light"], STEEL[name] * vary(r, 0.06), move)
        voice = {"orc_gretchin_raider": (215, 1.2, 0.6, 0.3), "orc_gorefang": (98, 0.78, 0.95)}.get(name)
        return mix((out, 1.0), (grunt(r, *voice), 0.35)) if voice else out
    size, pitch, level, extra = FIGHTERS[name]
    out = mix((swing(r, move, size, pitch), level), *extra(r))
    return room(r, out, 0.5, 0.14, 2600) if size == "mech" else out


for _name in FIGHTERS:
    for _move in WEAPONS[_name]["moves"]:
        family(f"{_name}_{_move}", lambda r, take, n=_name, m=_move: uneven(fight(n, m, r), take, 0.06))


@sound
def worker_swing(r, take):
    return mix((swing(r, ("chop", "slash", "thrust")[take], "light", 0.9), 1.0), (struck(r, 0.2, 1100 * vary(r), BAR, 0.04), 0.15, 0.06))


# --- Guns: humans ---

@sound
def human_breacher(r, take):
    """A scattergun: a wide roar, then the pump."""
    k = vary(r)
    spray = high(noise(r, count(0.16)), 2400) * decay(count(0.16), 0.035)
    pump = [(struck(r, 0.12, 700, PLATE, 0.025, 0.7), 0.25, 0.3), (struck(r, 0.12, 860, PLATE, 0.025, 0.7), 0.25, 0.4)]
    return room(r, mix((blast(r, 0.5, 88 * k, 6500, 0.17, 1.3, 3.0), 1.0), (spray, 0.6), *pump), 0.4, 0.16, 3600)


@sound
def human_rifleman(r, take):
    """Three quick, clean rounds."""
    def shot():
        n = count(0.11)
        zap = fm(n, curve(n, (0, 2600 * vary(r)), (0.4, 700), (1, 240), log=True), 1.41, 2.0) * decay(n, 0.025)
        return mix((blast(r, 0.2, 125 * vary(r), 7500, 0.07, 1.2, 2.2), 1.0), (zap, 0.55))
    return room(r, mix(*[(shot(), 1.0 - i * 0.08, t) for i, t in enumerate(rounds("human_rifleman"))]), 0.35, 0.15, 5000)


@sound
def human_marksman(r, take):
    """A beam: charge, a needle of light, and the air closing behind it."""
    k = vary(r, 0.04)
    n = count(0.55)
    beam = fm(n, curve(n, (0, 4200 * k), (0.06, 1650 * k), (1, 1180 * k), log=True), 2.0, curve(n, (0, 3.5), (0.3, 0.8), (1, 0.2))) * decay(n, 0.1)
    return room(r, mix((beam, 0.9), (high(noise(r, count(0.03)), 2500) * decay(count(0.03), 0.006), 0.7), (thump(0.25, 240, 80, 0.05), 0.7),
                       (whoosh(r, 0.4, 7500, 2200, 0.04), 0.4)), 1.1, 0.35, 6500)


@sound
def human_suppressor(r, take):
    times_ = rounds("human_suppressor")
    shots = [(blast(r, 0.18, 108 * vary(r, 0.03), 5200, 0.06, 1.1, 2.4), r.uniform(0.85, 1.0), t) for t in times_]
    casings = [(struck(r, 0.12, r.uniform(2600, 3600), BAR, 0.02), 0.07, t + 0.12) for t in times_[::2]]
    spin = motor(r, 1.0, (0, 260), (0.2, 520), (0.7, 520), (1, 180))
    return room(r, mix(*shots, *casings, (spin, 0.16)), 0.45, 0.16, 4000)


@sound
def human_demolisher(r, take):
    """A cough from the tube, then a rocket streaking off."""
    k = vary(r)
    return room(r, mix((blast(r, 0.5, 72 * k, 3400, 0.16, 0.8, 2.4), 0.9), (burn(r, 0.75, 3400 * k, 0.2), 1.0, 0.015), (struck(r, 0.3, 230 * k, PLATE, 0.05), 0.25, 0.01)), 0.9, 0.24, 3600)


@sound
def human_incinerator(r, take):
    """A long roaring jet that sweeps from side to side."""
    lasts = rounds("human_incinerator")[-1] + 0.45
    n = count(lasts)
    jet = moving_noise(r, n, [(0, 700), (0.1, 1500 * vary(r)), (0.3, 1050), (0.55, 1600), (0.75, 900), (1, 420)], 1.25, 0.6)
    flutter = 0.62 + 0.38 * unit(low(r.standard_normal(n), 30))
    hiss = high(noise(r, n), 5500) * swell(n, 0.03, 0.55, 0.42)
    return mix((unit(jet * flutter) * swell(n, 0.05, 0.6, 0.35), 1.0), (hiss, 0.18), (tick(r, 4200, 0.03), 0.5), (thump(0.35, 100, 48, 0.09), 0.6, 0.02),
               (moving_noise(r, n, [(0, 180), (1, 140)], 0.7, 1.0) * swell(n, 0.08, 0.5, 0.42), 0.6))


@sound
def human_atlas(r, take):
    """Twin plasma cannons, one after the other."""
    def shot(k):
        n = count(0.6)
        bolt = fm(n, curve(n, (0, 900 * k), (0.15, 210 * k), (1, 90 * k), log=True), 1.5, curve(n, (0, 5), (1, 0.5))) * decay(n, 0.13)
        return mix((blast(r, 0.8, 54 * k, 4200, 0.34, 1.1, 2.8), 1.0), (bolt, 0.7))
    return room(r, mix(*[(shot(vary(r, 0.03) * (1 + 0.07 * i)), 1.0 - 0.1 * i, t) for i, t in enumerate(rounds("human_atlas"))],
                       (struck(r, 0.5, 135, PLATE, 0.12), 0.3, 0.02), (motor(r, 0.4, (0, 260), (1, 110)), 0.14, 0.45)), 1.1, 0.25, 3000)


@sound
def human_bastion_turret(r, take):
    k = vary(r)
    n = count(0.4)
    bolt = fm(n, curve(n, (0, 1500 * k), (0.2, 330 * k), (1, 150 * k), log=True), 1.5, 3.0) * decay(n, 0.09)
    return room(r, mix((blast(r, 0.6, 80 * k, 5200, 0.24, 1.4, 2.6), 1.0), (bolt, 0.55), (struck(r, 0.3, 320 * k, PLATE, 0.07), 0.3, 0.008)), 0.8, 0.22, 3800)


@sound
def human_skywatch_battery(r, take):
    pairs = [(mix((blast(r, 0.3, 100 * vary(r), 4500, 0.09, 1.0, 2.2), 0.8), (burn(r, 0.6, 5200 * vary(r), 0.1), 1.0)), 1.0 - 0.1 * i, t) for i, t in enumerate(rounds("human_skywatch_battery"))]
    return room(r, mix(*pairs), 1.0, 0.3, 5000)


# --- Elves ---

def puff(r, k=1.0):
    """A soft-lipped trumpet spitting a spore."""
    n = count(0.16)
    pop = np.sin(math.tau * np.cumsum(curve(n, (0, 190 * k), (0.3, 520 * k), (1, 330 * k), log=True)) / SR) * decay(n, 0.035, 0.003)
    return mix((pop, 1.0), (moving_noise(r, count(0.26), [(0, 2600 * k), (1, 900 * k)], 0.8) * decay(count(0.26), 0.06, 0.005), 0.6, 0.01))


@sound
def elf_sporeling(r, take):
    return room(r, mix((puff(r, vary(r, 0.1)), 1.0), (bubbles(r, 0.25, 5, 500, 1500, 0.02), 0.25, 0.05), (toss(r, 0.4, 1500), 0.18, 0.06)), 0.35, 0.15)


@sound
def elf_vineweaver(r, take):
    """A living root shoots out and cracks like a whip."""
    k = vary(r)
    snap = unit(high(noise(r, count(0.05)), 1500) * decay(count(0.05), 0.008, 0.0002))
    back = creak(r, 0.35, [(0, 150), (1, 45)], 420 * k)
    return room(r, mix((whoosh(r, 0.17, 500, 4600 * k, 0.7, 0.6), 0.9), (snap, 1.0, 0.12), (thump(0.2, 420, 130, 0.04), 0.5, 0.12), (back, 0.35, 0.16),
                       (whoosh(r, 0.35, 3000, 1200, 0.1), 0.25, 0.18)), 0.6, 0.25, 5500)


@sound
def elf_bloomcaster(r, take):
    """A blossom thrown with a shimmer of bells."""
    k = vary(r, 0.01)
    order = [(587, 880, 1174), (659, 988, 1318), (740, 880, 1480), (587, 988, 1174)][take]
    notes = [(struck(r, 0.9, f * k, CRYSTAL, 0.17, 0.35, 0.002), 0.3, i * 0.04) for i, f in enumerate(order)]
    return room(r, mix(*notes, (whoosh(r, 0.35, 900, 3800, 0.25), 0.7), (toss(r, 0.5, 2200), 0.3, 0.08), (thump(0.2, 220, 100, 0.05), 0.4)), 0.9, 0.3, 6500)


@sound
def elf_spore_titan(r, take):
    """Three great belches, each with a cloud."""
    def belch(k):
        n = count(0.35)
        voice = np.sin(math.tau * np.cumsum(curve(n, (0, 70 * k), (0.25, 210 * k), (1, 95 * k), log=True)) / SR)
        return mix((drive(voice, 1.8) * decay(n, 0.08, 0.006), 1.0), (moving_noise(r, count(0.5), [(0, 1800), (1, 500)], 1.0, 0.5) * decay(count(0.5), 0.12, 0.02), 0.6))
    return room(r, mix(*[(belch(vary(r, 0.05) * (1 + 0.12 * i)), 1.0, t) for i, t in enumerate(rounds("elf_spore_titan"))], (bubbles(r, 0.7, 14, 200, 900, 0.04), 0.35, 0.06),
                       (thump(0.5, 120, 42, 0.13), 0.7)), 0.8, 0.24, 3500)


@sound
def elf_thornspire(r, take):
    """Four thorns off a bent spire, one twang after another."""
    def thorn(k):
        return mix((pluck(r, 0.3, 130 * k, 0.75, 0.12), 0.7), (whoosh(r, 0.2, 5600 * k, 2000 * k, 0.12, 0.45), 0.8), (struck(r, 0.1, 420 * k, WOOD, 0.025), 0.5))
    return room(r, mix(*[(thorn(1 + 0.09 * i * r.choice([-1, 1])), 1.0 - 0.06 * i, t) for i, t in enumerate(rounds("elf_thornspire"))], (thump(0.25, 160, 70, 0.06), 0.5)), 0.5, 0.2)


@sound
def elf_sporewatch(r, take):
    return room(r, mix(*[(puff(r, vary(r, 0.04) * (1.5 + 0.22 * i)), 0.9, t) for i, t in enumerate(rounds("elf_sporewatch"))], (struck(r, 0.8, 1318, CRYSTAL, 0.15, 0.4), 0.2), (whoosh(r, 0.4, 900, 3600, 0.4), 0.4)), 0.8, 0.25, 6000)


# --- Dwarves ---

@sound
def dwarf_thunderer(r, take):
    return room(r, powder(r, 0.45, 95 * vary(r), 4600, 0.15), 0.6, 0.2, 3400)


@sound
def dwarf_longshot(r, take):
    """Runes light up in a row along the barrel and a slug leaves faster than sound."""
    k = vary(r, 0.03)
    n = count(0.6)
    ring = fm(n, curve(n, (0, 2100 * k), (0.05, 590 * k), (1, 440 * k), log=True), 2.76, curve(n, (0, 3), (1, 0.6))) * decay(n, 0.14)
    return room(r, mix((blast(r, 0.6, 76 * k, 8500, 0.2, 1.8, 2.6), 1.0), (ring, 0.5), (rune(r, 0.6, 196 * k), 0.35), (lightning(r, 0.25), 0.3, 0.01)), 1.2, 0.32, 4500)


@sound
def dwarf_bombardier(r, take):
    """A stubby mortar: a hollow tube, then the bomb goes over."""
    k = vary(r)
    tube = struck(r, 0.35, 165 * k, [1, 2.02, 3.05, 4.1], 0.07, 0.5)
    return room(r, mix((tube, 1.0), (powder(r, 0.4, 74 * k, 2200, 0.12), 0.8), (toss(r, 0.5, 950 * k), 0.3, 0.08)), 0.7, 0.2, 2600)


@sound
def dwarf_siegebreaker(r, take):
    k = vary(r)
    return room(r, mix((powder(r, 0.9, 52 * k, 3200, 0.38), 1.0), (struck(r, 0.8, 145 * k, PLATE, 0.18, 0.6), 0.4, 0.02), (struck(r, 0.4, 420, BAR, 0.08), 0.15, 0.36)), 1.0, 0.25, 2400)


@sound
def dwarf_behemoth(r, take):
    """Two charges, almost as one, out of a bore you could sleep in."""
    k = vary(r, 0.04)
    booms = [(powder(r, 1.1, (42 + 5 * i) * k, 3000, 0.5), 1.0 - 0.12 * i, t) for i, t in enumerate(rounds("dwarf_behemoth"))]
    return room(r, mix(*booms, (struck(r, 1.0, 88 * k, PLATE, 0.28, 0.65), 0.5, 0.02), (steam(r, 0.5, 4200), 0.2, 0.5)), 1.4, 0.3, 2200)


@sound
def dwarf_stonebreaker_cannon(r, take):
    k = vary(r)
    # It throws a boulder: stone grinding up the bore, a short deep cough and an iron ring.
    grind = [(struck(r, 0.12, r.uniform(240, 700), STONE, 0.02, 0.8), r.uniform(0.3, 0.6), 0.02 + i * 0.022) for i in range(8)]
    return room(r, mix((powder(r, 0.45, 66 * k, 1500, 0.14), 1.0), *grind, (struck(r, 0.5, 118 * k, STONE, 0.1), 0.9), (struck(r, 1.0, 523 * k, BAR, 0.26, 0.6), 0.45, 0.02),
                       (toss(r, 0.6, 700), 0.35, 0.1)), 0.7, 0.2, 2800)


@sound
def dwarf_stormhammer_battery(r, take):
    """A rune-struck anvil that throws lightning."""
    k = vary(r)
    return room(r, mix((lightning(r, 0.5), 1.0), (struck(r, 0.7, 410 * k, BAR, 0.14, 0.5), 0.4), (thump(0.4, 180, 50, 0.1), 0.9)), 1.0, 0.3, 4500)


# --- Orcs ---

@sound
def orc_scrapshot(r, take):
    """A plank of a gun full of nails."""
    k = vary(r, 0.1)
    bits = [(struck(r, 0.1, r.uniform(900, 2600), PLATE, 0.015, 0.9, 0.08), 0.22, r.uniform(0.0, 0.14)) for _ in range(8)]
    return room(r, mix((blast(r, 0.4, 100 * k, 3000, 0.13, 0.8, 5.0), 1.0), *bits, (struck(r, 0.2, 330, WOOD, 0.03), 0.3, 0.2)), 0.3, 0.14, 3000)


@sound
def orc_boomshoota(r, take):
    """Lit, shoved and hoped for the best."""
    k = vary(r)
    n = count(0.5)
    wail = fm(n, curve(n, (0, 700 * k), (0.4, 1500 * k), (1, 620 * k), log=True), 1.01, 1.5) * swell(n, 0.2, 0.2, 0.6)
    return room(r, mix((blast(r, 0.4, 84 * k, 2600, 0.13, 0.7, 4.0), 1.0), (burn(r, 0.55, 1700, 0.7), 0.8), (wail, 0.22, 0.04), (struck(r, 0.3, 160 * k, [1, 2.05, 3.1, 4.3], 0.05, 0.65), 0.5)), 0.6, 0.2, 3200)


@sound
def orc_deadeye(r, take):
    """An elephant gun: one enormous, filthy crack."""
    k = vary(r)
    return room(r, mix((powder(r, 0.7, 68 * k, 6500, 0.24), 1.0), (drive(unit(high(noise(r, count(0.08)), 900) * decay(count(0.08), 0.015)), 3), 0.6, 0.01),
                       (struck(r, 0.5, 610 * k, PLATE, 0.08, 0.85, 0.06), 0.3, 0.015), (struck(r, 0.2, 900, PLATE, 0.03, 0.9, 0.08), 0.2, 0.4)), 1.1, 0.3, 3200)


@sound
def orc_bombardier(r, take):
    """A rocket that corkscrews and sputters all the way."""
    n = count(0.9)
    k = vary(r)
    twirl = 1 + 0.35 * np.sin(math.tau * 11 * times(n))
    whistle = fm(n, curve(n, (0, 420 * k), (0.4, 780 * k), (1, 360 * k), log=True) * twirl, 1.5, 1.6) * swell(n, 0.1, 0.4, 0.5)
    pipe = struck(r, 0.4, 120 * k, [1, 2.05, 3.1, 4.3, 5.2], 0.08, 0.65, 0.05)
    return room(r, mix((blast(r, 0.6, 58 * k, 2600, 0.22, 0.8, 4.5), 1.0), (pipe, 0.5), (burn(r, 0.9, 1900, 0.8) * (0.6 + 0.4 * twirl / 1.35), 0.8), (whistle, 0.2, 0.03)), 0.7, 0.2, 2800)


@sound
def orc_dreadnought(r, take):
    """Two lead-spitters hammering out of step with a coughing engine."""
    shots = [(blast(r, 0.16, (118 if i % 2 else 88) * vary(r, 0.06), 3200, 0.05, 0.9, 5.0), r.uniform(0.75, 1.0), t) for i, t in enumerate(rounds("orc_dreadnought"))]
    return room(r, mix(*shots, (engine(r, 0.95, [(0, 38), (0.5, 66), (1, 26)], 120, 0.6) * swell(count(0.95), 0.06, 0.6, 0.34), 0.45), (rattle(r, 0.8, 10, 1400, 3200, PLATE, 0.015), 0.12)), 0.4, 0.14, 3000)


@sound
def orc_dreadmaw(r, take):
    """A steel lizard roaring out four shells."""
    k = vary(r, 0.04)
    roar = speak(r, PHRASES["attack"][0], 52 * k, 0.5, 1.0, 0.4, 2.2)
    shells = [(blast(r, 0.6, 62 * vary(r), 3000, 0.2, 0.9, 4.5), 0.9, t) for t in rounds("orc_dreadmaw")]
    return room(r, mix(*shells, (roar, 0.9), (struck(r, 0.6, 115, PLATE, 0.12, 0.85, 0.06), 0.35, 0.02)), 0.9, 0.22, 2600)


@sound
def orc_skullbreaker_turret(r, take):
    k = vary(r)
    return room(r, mix((blast(r, 0.7, 64 * k, 3000, 0.28, 0.9, 5.5), 1.0), (struck(r, 0.4, 250 * k, PLATE, 0.07, 0.88, 0.07), 0.5, 0.01), (rattle(r, 0.3, 5, 400, 1100, PLATE), 0.2, 0.15)), 0.7, 0.2, 2800)


@sound
def orc_skymauler_flak_tower(r, take):
    shots = [(blast(r, 0.35, 90 * vary(r, 0.12), 4200, 0.11, 1.1, 5.0), r.uniform(0.75, 1), t) for t in rounds("orc_skymauler_flak_tower")]
    return room(r, mix(*shots, (struck(r, 0.3, 480, PLATE, 0.05, 0.9, 0.08), 0.25)), 0.9, 0.28, 3400)


# --- Heavy things getting ready to strike ---

@sound
def human_windup(r, take):
    return servo(r, 0.45, [(0, 90 * vary(r, 0.2)), (1, 420 * vary(r, 0.25))], 0.3) * swell(count(0.45), 0.5, 0.3, 0.2)


@sound
def elf_windup(r, take):
    return creak(r, 0.5, [(0, 16), (1, 70 * vary(r))], 170 * vary(r, 0.15), tau=0.04) * swell(count(0.5), 0.5, 0.3, 0.2)


@sound
def dwarf_windup(r, take):
    k = vary(r, 0.2)
    clicks = [(struck(r, 0.1, 620 * k, BAR, 0.025), 0.4 + i * 0.12, i * 0.07 * vary(r, 0.15)) for i in range(4 + take % 2)]
    return mix((rune(r, 0.5, 82 * vary(r, 0.12)), 0.6), *clicks)


@sound
def orc_windup(r, take):
    return engine(r, 0.5, [(0, 16), (1, 58 * vary(r, 0.15))], 80 * vary(r, 0.15), 0.5) * swell(count(0.5), 0.4, 0.4, 0.2)


# --- Rockets, bombs and shells step aside for their own landing ---

DEFS = [json.loads((ROOT / f"data/{file}.json").read_text("utf-8")) for file in ("units", "buildings")]


def lands_after(name):
    """Seconds a shot flies over the full range."""
    return min(0.7, next(d[name]["range"] for d in DEFS if name in d) / WEAPONS[name]["speed"])


def makes_way(x, name):
    """Lets a launch die away before the shot comes down, so that the impact stands alone."""
    lands = lands_after(name)
    t = times(len(x)) - rounds(name)[-1]
    return x * 10 ** (np.interp(t, [0.35 * lands, lands, lands + 0.35], [0, -18, -45]) / 20)


for _name, _weapon in WEAPONS.items():
    if _name in MAKERS and (_weapon.get("shot") == "rocket" or _weapon.get("burst") in ("fire", "plasma", "rock")):
        family(_name, lambda r, take, n=_name, launch=MAKERS[_name]: makes_way(launch(r, take), n))
