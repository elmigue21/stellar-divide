"""Where rockets, bombs and shells come down: a crack, a boom, then what was thrown up falling back and a
rumble that rolls away. Heavier than any launch, since the landing is what the shot was for."""
from book import sound
from synth import *
from weapons import lightning, vary


def impact_of(weapon):
    """The sound of a weapon's shot landing, as in src/ui/sound_book.gd, or nothing if it doesn't blow up."""
    kind = weapon.get("burst", "fire" if weapon.get("shot") == "rocket" else "")
    if kind not in ("fire", "plasma", "rock"):
        return ""
    size = weapon.get("size", 1.0)
    return "impact_" + kind + ("_small" if kind == "fire" and size < 0.95 and weapon["shot"] == "lob" else "_big" if kind == "fire" and size > 1.25 else "")


def crack(r, hz=2600):
    """The first instant: the air itself splitting. Over before the boom has begun."""
    k = count(0.05)
    snap = high(noise(r, k), hz) * decay(k, 0.0022, 0.0001)
    slap = band(noise(r, k), 900, 5200) * decay(k, 0.008, 0.0003)
    return unit(unit(snap) + 0.8 * unit(slap))


def boom(r, size, dirt=3.0):
    """The blow: a pitch that drops through the floor, with a knock on top for small speakers."""
    seconds = 0.55 + 0.5 * size
    n = count(seconds)
    k = vary(r, 0.09)
    floor = 46 * k / size ** 0.35
    push = np.sin(math.tau * np.cumsum(floor + 150 * k * np.exp(-times(n) / 0.028) + 34 * np.exp(-times(n) / 0.14)) / SR) * decay(n, 0.15 * size + 0.04, 0.0015)
    fire = unit(moving_noise(r, n, [(0, 1500 * k), (0.12, 520), (0.45, 210), (1, 110)], 1.0, 0.6)) * decay(n, 0.075 + 0.06 * size, 0.001)
    knock = unit(moving_noise(r, count(0.14), [(0, 780 * k), (1, 260)], 0.7)) * decay(count(0.14), 0.03, 0.001)
    return unit(drive(mix((push, 1.0), (fire, 0.75), (knock, 0.7)), dirt))


def debris(r, size, stuff, lo, hi):
    """Pieces come down thick at first, then fewer and smaller."""
    out = []
    for _ in range(int(16 + 16 * size)):
        late = 0.09 + (0.35 + 0.55 * size) * r.uniform() ** 1.6
        out.append((struck(r, 0.14, r.uniform(lo, hi), stuff, 0.016 + 0.01 * size, 0.8, 0.07), r.uniform(0.25, 1) * math.exp(-late * 1.1), late))
    n = count(0.5 + 0.5 * size)
    grit = high(noise(r, n), 1500) * np.abs(unit(low(r.standard_normal(n), 38))) ** 2 * swell(n, 0.18, 0.1, 0.72)
    return mix((unit(mix(*out)), 1.0), (unit(grit), 0.45, 0.07))


def rumble(r, size):
    """The boom rolling away over the land."""
    n = count(0.9 + 0.9 * size)
    roll = 0.65 + 0.35 * unit(low(r.standard_normal(n), 7))
    return unit(moving_noise(r, n, [(0, 190), (0.4, 95), (1, 62)], 0.8, 0.4) * roll * decay(n, 0.22 + 0.2 * size, 0.05))


def impact(r, size, stuff=STONE, lo=320, hi=1700, *more):
    x = mix((crack(r), 1.5), (boom(r, size), 1.0, 0.007), (debris(r, size, stuff, lo, hi), 0.2), (rumble(r, size), 0.34, 0.03), *more)
    return room(r, x, 0.7 + 0.5 * size, 0.16, 2200)


def apart(x, r, take):
    return uneven(x, take, 0.09)


@sound
def impact_fire_small(r, take):
    """A bomb thrown by hand."""
    return apart(impact(r, 0.6, STONE, 500, 2200), r, take)


@sound
def impact_fire(r, take):
    """A rocket or a shell: fire rolls up out of the hole."""
    k = count(0.6)
    flames = moving_noise(r, k, [(0, 1100), (0.4, 480), (1, 220)], 0.9, 0.5) * swell(k, 0.15, 0.1, 0.75)
    return apart(impact(r, 1.0, STONE, 320, 1700, (unit(flames), 0.28, 0.05)), r, take)


@sound
def impact_fire_big(r, take):
    """The largest guns: the ground jumps, and it takes a while for everything to come down."""
    k = count(1.0)
    flames = moving_noise(r, k, [(0, 900), (0.4, 360), (1, 160)], 0.9, 0.5) * swell(k, 0.15, 0.1, 0.75)
    return apart(impact(r, 1.6, STONE, 200, 1300, (unit(flames), 0.3, 0.06), (thump(0.7, 70, 34, 0.2), 0.35, 0.11)), r, take)


@sound
def impact_plasma(r, take):
    """A bolt of light that hits like a shell and leaves the air crackling."""
    n = count(0.5)
    k = vary(r, 0.1)
    melt = fm(n, curve(n, (0, 1700 * k), (0.15, 420 * k), (1, 130 * k), log=True), 1.41, curve(n, (0, 6), (1, 0.6))) * decay(n, 0.1)
    return apart(impact(r, 1.1, PLATE, 400, 1900, (melt, 0.42, 0.004), (lightning(r, 0.5), 0.2, 0.08)), r, take)


@sound
def impact_rock(r, take):
    """A boulder: it breaks what it hits, and then itself."""
    split = [(struck(r, 0.35, f * vary(r, 0.12), STONE, 0.06, 0.85, 0.06), level, late) for f, level, late in ((105, 0.8, 0.002), (170, 0.6, 0.035), (240, 0.4, 0.08))]
    return apart(impact(r, 1.3, STONE, 160, 950, *split), r, take)
