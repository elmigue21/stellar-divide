"""Throats for grunts, cries and roars, and the hum of runes. Spoken words are in data/voices.json."""
import numpy as np
from synth import *

## Syllables are (seconds, starting pitch, ending pitch, first vowel, last vowel, opening sound).
PHRASES = {
    "select": [[(0.2, 0.95, 1.25, "m", "e", "")], [(0.11, 1.0, 1.05, "uh", "uh", "h"), (0.17, 1.1, 1.3, "e", "i", "")],
               [(0.24, 1.15, 1.0, "a", "er", "k")]],
    "move": [[(0.1, 1.1, 1.05, "o", "a", "k"), (0.17, 1.0, 0.8, "a", "uh", "")], [(0.22, 1.12, 0.82, "e", "a", "h")],
             [(0.09, 0.95, 1.0, "u", "o", "k"), (0.09, 1.1, 1.05, "a", "a", "k"), (0.14, 0.95, 0.78, "o", "u", "")]],
    "attack": [[(0.3, 1.25, 1.0, "a", "a", "h")], [(0.08, 1.05, 1.15, "uh", "a", "k"), (0.26, 1.4, 1.05, "a", "o", "k")],
               [(0.24, 1.1, 1.5, "o", "a", "k")]],
}


def speak(r, phrase, hz, size, growl=0.0, breath=0.1, slow=1.0, lift=1.0):
    """Says one of the phrases with a given throat."""
    layers, at = [], 0.0
    for seconds, start, end, first, last, opening in phrase:
        seconds *= slow * r.uniform(0.93, 1.07)
        n = count(seconds)
        said = throat(r, seconds, [(0, hz * start * 0.9), (0.18, hz * start * lift), (1, hz * end * lift)],
                      [(0, first), (0.45, last), (1, last)], size, growl, breath) * swell(n, 0.12, 0.45, 0.43)
        if opening == "k":
            layers.append((tick(r, 2300 * size, 0.03, 0.9), 0.35, at))
            at += 0.018
        elif opening == "h":
            h = count(0.07)
            layers.append((moving_noise(r, h, [(0, 1700 * size), (1, 1200 * size)], 0.9) * swell(h, 0.4, 0.2, 0.4), 0.3, at))
            at += 0.045
        layers.append((said, 1.0, at))
        at += seconds * 0.86
    return unit(mix(*layers))


def rune(r, seconds, hz):
    """The hum of a rune waking up: a stone-deep fifth with a shimmer on top."""
    n = count(seconds)
    shake = 1 + 0.004 * np.sin(math.tau * 5.5 * times(n))
    tone = fm(n, hz * shake, 2.0, 0.8) + 0.7 * fm(n, hz * 1.5 * shake, 1.0, 0.5) + 0.25 * np.sin(math.tau * np.cumsum(hz * 4.02 * shake) / SR)
    return unit(tone) * swell(n, 0.25, 0.25, 0.5)
