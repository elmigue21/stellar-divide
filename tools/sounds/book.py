"""Keeps track of every sound that can be made. A maker's name is the sound's id in data/sounds.json."""
import zlib
import numpy as np

MAKERS = {}


def sound(make):
    """Marks a function(r, take) as the maker of the sound it is named after."""
    MAKERS[make.__name__] = make
    return make


def family(name, make):
    """The same, for makers that are put together in a loop."""
    MAKERS[name] = make


def dice(name, take):
    """The random numbers for one take, always the same ones."""
    return np.random.default_rng(zlib.crc32(f"{name}/{take}".encode()))
