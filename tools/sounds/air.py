"""Everything that flies, what it carries, and the stranger aliens. Aircraft pass by as moving air, wing beats and the
slow knock of propellers: nothing revs, hums on one note or echoes. The Scrap Runner's wheels are here too."""
from bodies import dirt, dry_creak, squelch, stamp, wreck
from book import MAKERS, family, sound
from mechs import clank, release
from synth import *
from weapons import FIGHTERS, WEAPONS, burn, claws, fight, lightning, makes_way, puff, rattle, rounds, steam, vary
from workers import grain, pebbles

# --- Weapons ---

@sound
def human_interceptor(r, take):
    """Six rounds from two light guns, so quick that they run together like cloth being torn."""
    def shot(k):
        return mix((blast(r, 0.13, 150 * k, 8200, 0.045, 1.4, 2.4), 1.0), (high(noise(r, count(0.05)), 3000) * decay(count(0.05), 0.012), 0.4))
    return mix(*[(shot(vary(r, 0.04)), r.uniform(0.85, 1), t) for t in rounds("human_interceptor")], (thump(0.4, 110, 52, 0.09), 0.5))


@sound
def human_thunderhawk(r, take):
    """Rockets leave their pods in pairs: a slap, then a rush of air."""
    return mix(*[(mix((blast(r, 0.3, 82 * vary(r), 3600, 0.09, 0.9, 2.4), 0.9), (burn(r, 0.45, 2600 * vary(r), 0.25), 0.8, 0.012)), 1 - 0.07 * i, t) for i, t in enumerate(rounds("human_thunderhawk"))])


@sound
def elf_skyreaver(r, take):
    """Three long thorns flicked off its arms, each with a dry snap."""
    def thorn(k):
        return mix((struck(r, 0.1, (560, 700, 840)[take] * k, WOOD, 0.02, 0.8), 0.8), (whoosh(r, 0.18, 6200 * k, 2600 * k, 0.1, 0.45), 0.9), (tick(r, (2100, 2700, 3300)[take] * k, 0.02), (0.6, 0.35, 0.15)[take]))
    return mix(*[(thorn(vary(r, 0.1)), 1 - 0.08 * i, t) for i, t in enumerate(rounds("elf_skyreaver"))], (thump(0.2, 150, 70, 0.04), 0.5))


@sound
def elf_sporewing(r, take):
    """Pods let go one by one: a wet pop and a breath."""
    return mix(*[(mix((puff(r, 0.62 * vary(r, 0.1)), 0.9), (squelch(r, 0.2, 520), 0.5)), 1 - 0.08 * i, t) for i, t in enumerate(rounds("elf_sporewing"))])


@sound
def dwarf_stormwing(r, take):
    """Two cracks of rune lightning, each thrown out by a heavy iron breech."""
    return mix(*[(mix((lightning(r, 0.3), 0.9), (clank(r, 175 * vary(r), 0.05), 0.7), (thump(0.3, 120, 48, 0.07), 0.8)), 1 - 0.12 * i, t) for i, t in enumerate(rounds("dwarf_stormwing"))])


@sound
def dwarf_iron_leviathan(r, take):
    """The biggest gun in the sky. The whole hull takes the blow."""
    return mix((stamp(r, 36, 0.17, 0.3, 700), 1.0), (blast(r, 0.9, 46 * vary(r), 2600, 0.28, 1.0, 3.4), 0.9), (clank(r, 84 * vary(r, 0.1), 0.12), 0.6, 0.02), (clank(r, 150, 0.05), 0.35, 0.34), (release(r, 0.4, 1500), 0.12, 0.4))


@sound
def orc_skyrippa(r, take):
    """Scrap guns bolted to the wings, no two rounds alike."""
    shots = [(blast(r, 0.2, 105 * vary(r, 0.16), 3400, 0.06, 1.0, 5.0), r.uniform(0.7, 1), t) for t in rounds("orc_skyrippa")]
    return mix(*shots, (rattle(r, 0.35, 7, 500, 1700, PLATE, 0.016), 0.3))


@sound
def orc_dreadzepplin(r, take):
    """Bombs kicked over the side: a hook, a chain, and a shove."""
    return mix(*[(mix((clank(r, 260 * vary(r, 0.15), 0.035), 0.7), (rattle(r, 0.12, 5, 900, 2000, BAR, 0.012), 0.35, 0.01), (thump(0.25, 130, 55, 0.055), 0.9, 0.03)), 1 - 0.08 * i, t) for i, t in enumerate(rounds("orc_dreadzepplin"))])


@sound
def alien_wraith(r, take):
    """A lance of violet light, with splinters of crystal breaking off it."""
    n, k = count(0.42), vary(r, 0.05)
    lance = fm(n, curve(n, (0, 1500 * k), (0.1, 520 * k), (1, 330 * k), log=True), 0.503, curve(n, (0, 6), (0.4, 2), (1, 0.6))) * decay(n, 0.09)
    chips = [(struck(r, 0.08, r.uniform(1800, 4200), CRYSTAL, 0.012, 0.5), 0.2, r.uniform(0, 0.2)) for _ in range(6)]
    return mix((low(lance, 5000), 0.8), (high(noise(r, count(0.05)), 2000) * decay(count(0.05), 0.01), 0.6), (thump(0.3, 150, 52, 0.07), 0.8), *chips)


@sound
def alien_ray(r, take):
    """It gathers its light with a gulp and spits it out."""
    n, k = count((0.36, 0.44, 0.3)[take]), (1.0, 0.8, 1.22)[take] * vary(r, 0.04)
    spit = fm(n, curve(n, (0, 240 * k), (0.18, 640 * k), (1, 110 * k), log=True), 0.51, curve(n, (0, 1), (0.2, 5), (1, 1))) * swell(n, 0.12, 0.1, 0.78)
    return mix((low(spit, 3600), 0.8), (squelch(r, 0.2, 640 * k), (0.5, 0.8, 0.3)[take]), (thump(0.4, 125, 44, 0.09), 0.9, 0.04), (whoosh(r, 0.3, 1500, 4200, 0.2), 0.4, 0.04))


FIGHTERS["alien_hive"] = ("light", 1.6, 0.3, lambda r: [(claws(r, 1900), 0.8, 0.02), *[(tick(r, r.uniform(1100, 2300), 0.018), 0.6, 0.05 + i * 0.022) for i in range(3)]])
family("alien_hive_bite", lambda r, take: uneven(fight("alien_hive", "bite", r), take, 0.08))


for _name, _weapon in WEAPONS.items():
    if _name in MAKERS and MAKERS[_name].__module__ == __name__ and (_weapon.get("shot") == "rocket" or _weapon.get("burst") in ("fire", "plasma", "rock")):
        family(_name, lambda r, take, n=_name, launch=MAKERS[_name]: makes_way(launch(r, take), n))


# --- Passing by ---

def passing(r, seconds, lo, hi, coarse):
    """Air pushed aside: it comes and goes, and never settles on a note."""
    n = count(seconds)
    return unit(band(noise(r, n), lo, hi)) * grain(r, n, coarse) * swell(n, 0.4, 0.1, 0.5)


@sound
def human_air_step(r, take):
    return uneven(mix((passing(r, 0.9, 60, 420, 12), 1.0), (passing(r, 0.8, 900, 2600, 20), 0.18, 0.05)), take, 0.12)


@sound
def elf_air_step(r, take):
    """Two slow beats of great soft wings."""
    beat = lambda k: mix((whoosh(r, 0.34, 260 * k, 900 * k, 0.5, 0.9), 1.0), (thump(0.2, 90, 55, 0.05), 0.4, 0.14))
    return uneven(mix((beat(vary(r, 0.1)), 1.0), (beat(0.85), 0.8, 0.4)), take, 0.14)


@sound
def dwarf_air_step(r, take):
    """Great propeller blades going round, slow enough to count."""
    return uneven(mix(*[(mix((thump(0.2, 84 * vary(r, 0.08), 46, 0.05), 1.0), (whoosh(r, 0.2, 240, 620, 0.4, 0.8), 0.6)), r.uniform(0.75, 1), i * 0.21 * vary(r, 0.05)) for i in range(4)], (clank(r, 130, 0.04), 0.14, 0.3)), take, 0.1)


@sound
def orc_air_step(r, take):
    """Loose plates in the wind and a pipe that coughs now and then."""
    coughs = [(blast(r, 0.16, 78 * vary(r, 0.15), 1200, 0.045, 0.4, 4.0), r.uniform(0.5, 1), t * vary(r, 0.2)) for t in (0.08, 0.34, 0.47)]
    return uneven(mix((passing(r, 0.8, 70, 500, 16), 0.7), *coughs, (rattle(r, 0.6, 6, 420, 1300, PLATE, 0.018), 0.22)), take, 0.14)


@sound
def alien_air_step(r, take):
    """A wide mantle rolling through the air."""
    return uneven(mix((passing(r, 0.8, 90, 480, 9), 1.0), (whoosh(r, 0.7, 140, 520, 0.4, 0.9), 0.5), (squelch(r, 0.25, 300), 0.12, 0.4)), take, 0.12)


@sound
def orc_worker_step(r, take):
    """Fat tyres over dirt, with loose scrap jumping in the back."""
    n = count(0.3)
    tyres = unit(band(noise(r, n), 70, 460)) * grain(r, n, 28) * swell(n, 0.3, 0.2, 0.5)
    return uneven(mix((tyres, 1.0), (pebbles(r, 0.28, 8, 600, 2000), 0.3), (rattle(r, 0.2, 3, 700, 1700, PLATE, 0.014), 0.3)), take, 0.14)


# --- Shot down. The ground takes them about a second later. ---

## Seconds from the hit until it lies on the ground, as src/ui/flyer_motion.gd lets it fall.
LANDS_AT = 1.1


def falling(r, start, end):
    """Air tearing past something that is coming down."""
    n = count(LANDS_AT)
    return unit(moving_noise(r, n, [(0, start), (1, end)], 0.7, 0.4)) * swell(n, 0.75, 0.2, 0.05)


@sound
def human_air_death(r, take):
    return mix((blast(r, 0.5, 74 * vary(r), 4600, 0.16, 1.1, 3.0), 0.8), (falling(r, 500, 1500), 0.4), (stamp(r, 42, 0.16, 0.3, 700), 1.0, LANDS_AT), (blast(r, 0.8, 52, 3200, 0.26, 0.8, 3.0), 0.9, LANDS_AT),
               *[(clank(r, r.uniform(140, 420), 0.05), r.uniform(0.2, 0.45), LANDS_AT + r.uniform(0.05, 0.5)) for _ in range(6)])


@sound
def elf_air_death(r, take):
    n = count(0.7)
    cry = fm(n, curve(n, (0, 620 * vary(r)), (0.3, 900), (1, 300), log=True), 1.0, curve(n, (0, 1), (1, 3))) * swell(n, 0.08, 0.3, 0.62)
    return mix((low(cry, 3200), 0.4), (falling(r, 400, 900), 0.4), (stamp(r, 48, 0.12, 0.4, 500), 1.0, LANDS_AT), (squelch(r, 0.4, 480), 0.6, LANDS_AT), (dry_creak(r, 0.4, 60, 14, 240), 0.5, LANDS_AT + 0.05),
               (dirt(r, 0.4, 1600, 0.1), 0.4, LANDS_AT))


@sound
def dwarf_air_death(r, take):
    return mix((blast(r, 0.6, 60 * vary(r), 3000, 0.2, 0.9, 3.4), 0.8), (steam(r, 0.8, 2400), 0.25, 0.1), (falling(r, 260, 700), 0.4), (stamp(r, 34, 0.2, 0.35, 600), 1.0, LANDS_AT), (wreck(r, 1.0, "metal", 88 * vary(r)), 0.8, LANDS_AT),
               (clank(r, 78, 0.13), 0.8, LANDS_AT + 0.01))


@sound
def orc_air_death(r, take):
    pops = [(blast(r, 0.3, 90 * vary(r, 0.15), 3000, 0.1, 0.8, 5.0), 0.6, t) for t in (0.0, 0.22, 0.5)]
    return mix(*pops, (falling(r, 420, 1100), 0.35), (stamp(r, 42, 0.16, 0.4, 700), 1.0, LANDS_AT), (blast(r, 0.8, 54, 2800, 0.28, 0.9, 5.0), 1.0, LANDS_AT), (rattle(r, 0.6, 12, 300, 1400, PLATE, 0.03), 0.5, LANDS_AT + 0.05))


@sound
def alien_air_death(r, take):
    n = count(0.9)
    moan = fm(n, curve(n, (0, 330 * vary(r)), (0.3, 420), (1, 90), log=True), 0.503, curve(n, (0, 2), (1, 5))) * swell(n, 0.1, 0.4, 0.5)
    return mix((low(moan, 2400), 0.6), (falling(r, 300, 700), 0.35), (stamp(r, 40, 0.15, 0.3, 450), 1.0, LANDS_AT), (squelch(r, 0.6, 380), 0.9, LANDS_AT))
