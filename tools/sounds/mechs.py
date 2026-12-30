"""How the war machines of humans move: tons of steel being set down, and a piston when they set off. Nothing runs or revs.
The dwarven ones are in dwarves.py and the elven ones are trees."""
from bodies import stomp
from book import sound
from synth import *
from weapons import vary


def piston(r, seconds, hz, oil):
    """One stroke: a valve opens with a knock, the rod slides out almost unheard, and it slams against the end of its cylinder."""
    k = count(seconds)
    push = unit(moving_noise(r, k, [(0, oil), (1, oil)], 0.55, 0.4)) * swell(k, 0.25, 0.45, 0.3)
    return mix((clank(r, hz * 2.1, 0.02), 0.3), (push, 0.07), (clank(r, hz, 0.07), 1.0, seconds * 0.9), (thump(0.25, hz * 1.2, hz * 0.45, 0.05), 0.8, seconds * 0.9))


def release(r, seconds, hz=2200):
    """Air let out of a cylinder."""
    k = count(seconds)
    return unit(moving_noise(r, k, [(0, hz * 0.6), (0.12, hz * vary(r, 0.1)), (1, hz * 0.4)], 0.8)) * decay(k, seconds / 3.6, 0.006)


@sound
def human_mech_step(r, take):
    """The foot comes down flat and the ankle takes the weight."""
    return uneven(mix((stomp(r, 32, 0.15), 1.0), (clank(r, 92 * vary(r, 0.12), 0.09), 0.75, 0.004), (clank(r, 240, 0.025), 0.2, 0.07)), take, 0.12)


@sound
def human_paladin_step(r, take):
    """A sabaton of steel plate, a size smaller than a tank's foot."""
    return uneven(mix((stomp(r, 38, 0.12), 1.0), (clank(r, 138 * vary(r, 0.12), 0.07), 0.7, 0.004), (clank(r, 290, 0.022), 0.2, 0.06)), take, 0.18)


@sound
def human_mech_start(r, take):
    """Locks open, and the first long stroke lifts the whole weight."""
    return uneven(room(r, mix((clank(r, 210, 0.04), 0.6), (piston(r, 0.42, 96, 560), 1.0, 0.07)), 0.35, 0.1, 2200), take, 0.08)


@sound
def human_mech_stop(r, take):
    """The weight settles on locked joints, and the air goes out of the cylinders."""
    return uneven(room(r, mix((clank(r, 88, 0.11), 1.0), (thump(0.5, 90, 36, 0.12), 0.9), (clank(r, 175, 0.045), 0.45, 0.14), (release(r, 0.3), 0.1, 0.12)), 0.35, 0.1, 2200), take, 0.08)
