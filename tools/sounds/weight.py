"""Puts weight behind every attack and every hit: a short low thump at the very moment of the shot or the blow.
The bigger the one who strikes, the deeper and longer. What has plenty already only gets a little deeper."""
import json
from synth import *
from weapons import LANDS, ROOT, WEAPONS

UNITS = json.loads((ROOT / "data/units.json").read_text("utf-8")) | json.loads((ROOT / "data/shelved.json").read_text("utf-8"))["units"]
## The lowest note in Hz, seconds until it has died away to a third, and the share of the sound's energy that belongs
## below 150 Hz for a blow or a shot, and for a swing through the air.
SIZES = {"light": (68, 0.034, 0.32, 0.22), "heavy": (55, 0.062, 0.5, 0.36), "mech": (45, 0.105, 0.66, 0.5)}
## What lands, by the beginning of its name. The rest is light.
HITS = {"hit_blunt": "heavy", "hit_ball": "heavy", "hit_dummy": "heavy", "hit_blazing": "mech", "hit_hammer": "mech", "hit_iron": "heavy", "hit_anvil": "heavy", "burst_rock": "mech",
        "burst_spore": "heavy", "burst_petal": "heavy", "burst_flak": "heavy", "burst_bolt": "heavy", "burst_rail": "heavy"}
## Never louder than this many times the sound's own peak, so that a blade still sounds like a blade.
MOST = 1.5


def share(x, hz=150):
    """How much of a sound's energy lies below a pitch, 0 to 1."""
    mono = x if x.ndim == 1 else x.mean(axis=1)
    power = np.abs(np.fft.rfft(mono)) ** 2
    return power[np.fft.rfftfreq(len(mono), 1 / SR) < hz].sum() / max(power.sum(), 1e-12)


def thud(size):
    """The thump itself. A second, higher one on top is what laptop speakers can play of it."""
    floor, tau, _, _ = SIZES[size]
    n = count(tau * 7)
    t = times(n)
    drop = np.exp(-t / 0.016)
    deep = np.sin(math.tau * np.cumsum(floor * (1 + 1.6 * drop)) / SR) * decay(n, tau, 0.0025)
    body = np.sin(math.tau * np.cumsum(floor * 2.4 * (1 + 0.8 * drop)) / SR) * decay(n, tau * 0.6, 0.002)
    return deep + 0.5 * body


def place(name):
    """[size, the moments in seconds, whether it is a swing] for an attack or a hit, or nothing for any other sound."""
    if name.startswith(("hit_", "burst_")):
        return next((size for start, size in HITS.items() if name.startswith(start)), "light"), [0.0], False
    if name.endswith("worker_swing"):
        return "light", [LANDS["light"]], True
    owner = max((id_ for id_ in WEAPONS if name == id_ or name.startswith(id_ + "_")), key=len, default="")
    weapon = WEAPONS.get(owner, {})
    size = {"worker": "light", "air": "heavy"}.get(UNITS.get(owner, {}).get("class", "mech"), UNITS.get(owner, {}).get("class", "mech"))
    if name == owner and "shot" in weapon:
        if weapon["shot"] in ("rocket", "shell"):
            size = "mech"
        elif weapon.get("burst") == "fire":
            size = "heavy"
        many = 1 if weapon["shot"] == "flames" else weapon.get("rounds", 1)
        return size, [i * weapon.get("gap", 0) for i in range(many)], False
    if name[len(owner) + 1:] in weapon.get("moves", []):
        return size, [LANDS[size]], True
    return None


def weighty(name, x):
    where = place(name)
    if where is None:
        return x
    size, moments, swings = where
    one = thud(size)
    low_end = np.zeros(max(len(x), count(moments[-1]) + len(one)))
    x = np.append(x, np.zeros(len(low_end) - len(x)))
    for late in moments:
        at = count(late) if late else 0
        spot = x[at:at + len(one)]
        # Pushes the same way as what is already there, or the two would cancel out.
        push = 1.0 if np.dot(low(spot, 200), one[:len(spot)]) >= 0 else -1.0
        low_end[at:at + len(one)] += push * one
    aim = max(SIZES[size][3 if swings else 2], share(x) + 0.2 * (1 - share(x)))
    whole, added = (x ** 2).sum(), (low_end ** 2).sum()
    lacks = aim * whole - share(x) * whole
    gives = share(low_end) * added - aim * added
    if lacks <= 0:
        return x
    much = math.sqrt(lacks / gives) if gives > 0 else MOST
    return x + low_end * min(much, MOST * np.abs(x).max() / np.abs(low_end).max())
