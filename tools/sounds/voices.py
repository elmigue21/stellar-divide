"""How each race answers when it is picked or given an order: short sounds without words, plus its gear."""
import numpy as np
from book import family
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


def human(size, r, take, mood):
    phrase = PHRASES[mood][take]
    if size == "mech":
        hz = {"select": 150, "move": 190, "attack": 230}[mood]
        motor = servo(r, 0.42, [(0, hz), (0.35, hz * 1.9), (1, hz * (1.5 if mood == "select" else 1.1))], 0.3) * swell(count(0.42), 0.15, 0.4, 0.45)
        said = radio(r, speak(r, phrase, 92, 0.86, 0.1, slow=1.05))
        clunk = struck(r, 0.35, 170 * r.uniform(0.9, 1.1), PLATE, 0.09, 0.65)
        return mix((motor, 0.45), (clunk, 0.5, 0.02), (said, 0.75, 0.13), (thump(0.3, 120, 55, 0.08), 0.5, 0.02))
    hz, body = {"worker": (152, 1.06), "light": (128, 1.0), "heavy": (98, 0.88)}[size]
    said = radio(r, speak(r, phrase, hz, body, 0.12 if mood == "attack" else 0.03))
    if size == "worker":
        return mix((said, 1.0), (struck(r, 0.2, 1250, BAR, 0.05), 0.22, 0.0), (struck(r, 0.2, 1410, BAR, 0.05), 0.2, 0.09))
    if size == "heavy":
        motor = servo(r, 0.3, [(0, 130), (0.5, 260), (1, 170)]) * swell(count(0.3), 0.2, 0.3, 0.5)
        return mix((motor, 0.3), (struck(r, 0.25, 260, PLATE, 0.06), 0.3, 0.02), (said, 1.0, 0.07))
    return mix((said, 1.0), (servo(r, 0.16, [(0, 380), (1, 620)]) * swell(count(0.16), 0.2, 0.3, 0.5), 0.12))


def elf(size, r, take, mood):
    phrase = PHRASES[mood][take]
    # Notes of a bright, open scale, so that answers never clash with each other.
    note = [587.3, 659.3, 880.0, 987.8][(take + {"select": 0, "move": 1, "attack": 2}[mood]) % 4]
    if size in ("worker", "light"):
        hz, body = (262, 1.24) if size == "worker" else (218, 1.14)
        said = speak(r, phrase, hz, body, 0.0, 0.32, 1.1)
        bell = struck(r, 0.7, note * (2 if size == "worker" else 1), CRYSTAL, 0.16, 0.35, 0.002)
        leaves = whoosh(r, 0.24, 2500, 6500, 0.4) if mood != "attack" else creak(r, 0.2, [(0, 55), (1, 120)], 520)
        return room(r, mix((said, 0.9), (bell, 0.22, 0.02), (leaves, 0.2)), 0.7, 0.28, 6000)
    if size == "heavy":
        wood = creak(r, 0.4, [(0, 26), (0.5, 48), (1, 30)], 210, tau=0.035) * swell(count(0.4), 0.1, 0.4, 0.5)
        said = speak(r, phrase, 112, 0.84, 0.1, 0.4, 1.3)
        return room(r, mix((wood, 0.6), (said, 0.9, 0.05), (struck(r, 0.6, note / 2, CRYSTAL, 0.2, 0.3, 0.002), 0.14, 0.05)), 0.8, 0.25, 4000)
    wood = creak(r, 0.75, [(0, 14), (0.4, 34), (1, 16)], 120, tau=0.05) * swell(count(0.75), 0.1, 0.4, 0.5)
    said = speak(r, phrase, 66, 0.62, 0.15, 0.45, 2.0)
    return room(r, mix((wood, 0.75), (said, 0.9, 0.06), (whoosh(r, 0.6, 800, 3000, 0.5), 0.18, 0.1)), 1.1, 0.3, 3000)


def rune(r, seconds, hz):
    """The hum of a rune waking up: a stone-deep fifth with a shimmer on top."""
    n = count(seconds)
    shake = 1 + 0.004 * np.sin(math.tau * 5.5 * times(n))
    tone = fm(n, hz * shake, 2.0, 0.8) + 0.7 * fm(n, hz * 1.5 * shake, 1.0, 0.5) + 0.25 * np.sin(math.tau * np.cumsum(hz * 4.02 * shake) / SR)
    return unit(tone) * swell(n, 0.25, 0.25, 0.5)


def dwarf(size, r, take, mood):
    phrase = PHRASES[mood][take]
    if size == "mech":
        steam = moving_noise(r, count(0.5), [(0, 3800), (1, 2200)], 0.9) * decay(count(0.5), 0.14, 0.02)
        iron = mix(struck(r, 0.7, 105, PLATE, 0.2, 0.7), (struck(r, 0.4, 330, BAR, 0.1), 0.4, 0.05))
        said = speak(r, phrase, 62, 0.66, 0.35, 0.1, 1.4)
        return room(r, mix((iron, 0.6), (steam, 0.25, 0.08), (said, 0.85, 0.06), (rune(r, 0.6, 87), 0.4)), 0.7, 0.22, 2600)
    hz, body, growl = {"worker": (118, 0.93, 0.15), "light": (98, 0.85, 0.28), "heavy": (78, 0.74, 0.35)}[size]
    said = speak(r, phrase, hz, body, growl + (0.2 if mood == "attack" else 0.0), 0.08)
    ring = struck(r, 0.5, {"worker": 980, "light": 640, "heavy": 310}[size] * r.uniform(0.95, 1.05), BAR, 0.11, 0.5)
    layers = [(said, 1.0, 0.03), (ring, 0.24 if size != "heavy" else 0.4)]
    if size == "heavy":
        layers.append((rune(r, 0.5, 110), 0.3))
    return room(r, mix(*layers), 0.4, 0.14, 3000)


def orc(size, r, take, mood):
    phrase = PHRASES[mood][take]
    if size == "mech":
        rev = engine(r, 0.7, [(0, 14), (0.3, 42 if mood != "select" else 30), (1, 17)], 70, 0.5) * swell(count(0.7), 0.08, 0.5, 0.42)
        roar = speak(r, phrase, 58, 0.55, 1.0, 0.25, 1.9)
        return mix((rev, 0.75), (roar, 0.95, 0.06))
    hz, body = {"light": (92, 0.78), "heavy": (68, 0.64)}[size]
    said = speak(r, phrase, hz, body, 0.85 if mood != "select" else 0.7, 0.2, 1.15 if size == "light" else 1.4)
    snort = moving_noise(r, count(0.1), [(0, 900), (1, 600)], 0.7) * swell(count(0.1), 0.3, 0.3, 0.4)
    scrap = struck(r, 0.25, 420 if size == "light" else 230, PLATE, 0.045, 0.85, 0.06)
    return mix((said, 1.0, 0.04), (snort, 0.25), (scrap, 0.22 if size == "light" else 0.4, 0.01))


SPEAKERS = {"human": human, "elf": elf, "dwarf": dwarf, "orc": orc}
for _race, _speaker in SPEAKERS.items():
    for _size in ("worker", "light", "heavy", "mech"):
        if _race == "orc" and _size == "worker":
            continue
        for _mood in PHRASES:
            if _size == "worker" and _mood == "attack":
                continue
            family(f"{_race}_{_size}_{_mood}", lambda r, take, s=_speaker, z=_size, m=_mood: s(z, r, take, m))
