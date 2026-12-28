"""The music and the battlefield's air. Everything here is stereo, and the long pieces join up end to start:
notes and echoes that run past the end carry on at the beginning."""
from book import sound
from synth import *
from voices import rune, speak
from weapons import blast

NAMES = {"C": 0, "C#": 1, "D": 2, "Eb": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "Bb": 10, "B": 11}
CHORDS = {"Dm": "D F A", "Bb": "Bb D F", "F": "F A C", "C": "C E G", "Gm": "G Bb D", "A": "A C# E", "Am": "A C E", "D": "D F# A"}


def pitch(name, octave=None):
    """The frequency of a note such as "F#4"."""
    if octave is None:
        name, octave = name[:-1], int(name[-1])
    return 440.0 * 2 ** ((NAMES[name] + 12 * octave - 57) / 12)


class Tape:
    """A stretch of music of a fixed length that wraps round."""

    def __init__(self, seconds):
        self.n = count(seconds)
        self.dry = np.zeros((self.n, 2))
        self.echo = np.zeros((self.n, 2))

    def add(self, x, at, level=1.0, place=0.0, wet=0.3):
        """Puts a mono sound on the tape at a moment, from left (-1) to right (1)."""
        angle = (place + 1) * math.pi / 4
        spots = (int(at * SR) + np.arange(len(x))) % self.n
        both = np.stack([x * math.cos(angle), x * math.sin(angle)], 1) * level * 1.41
        np.add.at(self.dry, spots, both) if len(x) > self.n else self._put(self.dry, spots, both)
        if wet:
            self._put(self.echo, spots, both * wet)

    @staticmethod
    def _put(tape, spots, both):
        tape[spots] += both

    def play(self, r, seconds=2.6, dark=3800):
        """The tape in a hall."""
        n = count(seconds)
        t = times(n)
        out = self.dry.copy()
        for side in (0, 1):
            ir = low(r.standard_normal(n), dark) * np.exp(-t * 5.5 / seconds) + 0.8 * low(r.standard_normal(n), dark / 5) * np.exp(-t * 4 / seconds)
            ir *= np.minimum(1, t / 0.02)
            ir /= math.sqrt((ir ** 2).sum())
            size = self.n
            out[:, side] += np.fft.irfft(np.fft.rfft(self.echo[:, side]) * np.fft.rfft(ir, size), size)
        return out


# --- Players. Each gives one note. ---

def strings(r, f, seconds, bright=1400, attack=0.25):
    n = count(seconds + 0.5)
    shake = 1 + 0.0035 * np.sin(math.tau * r.uniform(4.6, 5.6) * times(n) + r.uniform(0, 6)) * np.minimum(1, times(n) / 0.6)
    tone = sum(saw(n, f * shake * d) for d in (0.9965, 1.0, 1.0038))
    t = times(n)
    level = np.minimum(1, t / attack) ** 1.5 * np.clip((seconds + 0.5 - t) / 0.55, 0, 1) ** 1.5
    return low(tone / 3, min(bright + f, 9000)) * level


def choir(r, f, seconds, vowel="u"):
    n = count(seconds + 0.6)
    t = times(n)
    tone = np.zeros(n)
    for d in (0.994, 0.999, 1.004, 1.008):
        tone += saw(n, f * d * (1 + 0.005 * np.sin(math.tau * r.uniform(4.5, 6) * t + r.uniform(0, 6))))
    tone += noise(r, n) * 0.35
    peaks = VOWELS[vowel]

    def gain(f_, u):
        return 0.015 + sum(level / (1 + ((f_ - c) / w) ** 2) for c, w, level in zip(peaks, (90, 110, 160), (1.0, 0.55, 0.25)))

    return shape(tone, gain) * np.minimum(1, t / 0.4) ** 1.5 * np.clip((seconds + 0.6 - t) / 0.7, 0, 1) ** 1.5 * 0.6


def horn(r, f, seconds, force=0.5):
    """Brass: it brightens as it is blown harder."""
    n = count(seconds + 0.25)
    t = times(n)
    level = np.minimum(1, t / 0.07) * (0.82 + 0.18 * np.minimum(1, t / 0.5)) * np.clip((seconds + 0.25 - t) / 0.3, 0, 1) ** 1.3
    tone = saw(n, f * (1 + 0.003 * np.sin(math.tau * 5.1 * t) * np.minimum(1, t))) + 0.6 * saw(n, f * 1.003)
    dull, sharp = low(tone, f * 2.2 + 150), low(tone, f * 6 + 900)
    edge = np.clip(level * (0.25 + force) * np.exp(-t * 0.6), 0, 1)
    return (dull * (1 - edge) + sharp * edge) * level * 0.6


def flute(r, f, seconds):
    n = count(seconds + 0.2)
    t = times(n)
    shake = 1 + 0.005 * np.sin(math.tau * 5.2 * t) * np.clip((t - 0.25) / 0.5, 0, 1)
    phase = math.tau * np.cumsum(f * shake) / SR
    air = moving_noise(r, n, [(0, f * 2), (1, f * 2)], 0.6)
    return (np.sin(phase) + 0.28 * np.sin(2 * phase) + 0.09 * np.sin(3 * phase) + 0.12 * air) * np.minimum(1, t / 0.09) * np.clip((seconds + 0.2 - t) / 0.28, 0, 1)


def deep(r, f, seconds):
    n = count(seconds + 0.3)
    t = times(n)
    tone = np.sin(math.tau * f * t) + 0.35 * low(saw(n, f), 420)
    return tone * np.minimum(1, t / 0.05) * np.clip((seconds + 0.3 - t) / 0.4, 0, 1)


def drum(r, f, force=1.0):
    """A great skin drum."""
    skin = struck(r, 0.7, f * 1.6, [1, 1.59, 2.14, 2.3, 2.65, 2.92], 0.11, 0.5)
    slap = moving_noise(r, count(0.12), [(0, 2600), (1, 700)], 1.0) * decay(count(0.12), 0.018)
    return mix((thump(0.9, f * 2.2, f, 0.24, 0.02), 1.0), (skin, 0.35), (slap, 0.5 * force)) * force


def bell(r, f, seconds=2.0):
    n = count(seconds)
    return fm(n, f, 3.5, 1.6 * decay(n, 0.25)) * decay(n, seconds / 4, 0.002)


def cymbal(r, seconds):
    n = count(seconds)
    return high(noise(r, n), 4500) * np.linspace(0, 1, n) ** 3 * 0.8


# --- The match: two layers over the same chords, so that one can grow out of the other ---

BEAT = 60 / 80
ROUND = [("Dm", "Bb", "F", "C", "Dm", "Bb", "Gm", "A"), ("Dm", "Bb", "F", "C", "Dm", "Bb", "Gm", "A"),
         ("F", "C", "Gm", "Dm", "Bb", "F", "A", "A"), ("Dm", "Bb", "F", "C", "Gm", "A", "Dm", "A")]
TUNES = [[], [("A4", 3), ("D5", 1), ("F5", 2), ("D5", 2), ("C5", 3), ("A4", 1), ("G4", 2), ("E5", 2), ("D5", 3), ("E5", 1), ("F5", 2), ("G5", 1), ("F5", 1), ("D5", 2), ("Bb4", 2), ("C#5", 4)],
         [("A4", 2), ("C5", 2), ("G5", 3), ("E5", 1), ("D5", 2), ("G5", 2), ("F5", 3), ("A5", 1), ("Bb5", 2), ("A5", 1), ("F5", 1), ("C5", 2), ("A5", 2), ("G5", 2), ("E5", 2), ("C#5", 4)],
         [("A4", 3), ("D5", 1), ("F5", 3), ("G5", 1), ("A5", 2), ("F5", 2), ("E5", 3), ("C5", 1), ("Bb4", 2), ("D5", 2), ("C#5", 3), ("E5", 1), ("D5", 6), ("", 2)]]


def bars():
    """Every bar of the round as (number, section, chord)."""
    return [(s * 8 + i, s, chord) for s, part in enumerate(ROUND) for i, chord in enumerate(part)]


def sing(tape, tune, start, beat, voice, level, place, wet, shift=0):
    at = start
    for name, beats in tune:
        if name:
            f = pitch(name) * 2 ** (shift / 12)
            tape.add(voice(f, beats * beat * 0.96), at, level, place, wet)
        at += beats * beat


@sound
def music_calm(r, take):
    tape = Tape(32 * 4 * BEAT)
    for bar, section, chord in bars():
        at = bar * 4 * BEAT
        notes = CHORDS[chord].split()
        tape.add(deep(r, pitch(notes[0], 2 if notes[0] not in "CDEb" else 2), 4 * BEAT), at, 0.16, 0, 0.1)
        for i, (note, octave) in enumerate(zip(notes + notes[:2], (3, 3, 3, 4, 4))):
            tape.add(strings(r, pitch(note, octave), 4 * BEAT, (900, 1100, 1700, 1300)[section], 0.8), at, 0.055, (-0.7, 0.5, -0.2, 0.75, 0.1)[i], 0.5)
        if section in (2, 3):
            for i, note in enumerate(notes):
                tape.add(choir(r, pitch(note, 4), 4 * BEAT, "u" if section == 2 else "a"), at, 0.05, (-0.5, 0.0, 0.5)[i], 0.8)
        # The harp wanders up and down the chord, and rests now and then.
        steps = [0, 1, 2, 3, 4, 3, 2, 1]
        ladder = [pitch(notes[k % 3], 3 + k // 3 + (1 if section == 2 else 0)) for k in range(6)]
        for i, k in enumerate(steps):
            if section == 0 and bar % 2 and i > 3:
                continue
            tape.add(pluck(r, 2.2, ladder[k], 0.45, 0.8), at + i * BEAT / 2 + r.uniform(0, 0.012), 0.12 * r.uniform(0.7, 1.0), -0.35 + 0.12 * k, 0.45)
        if bar % 2 == 0:
            tape.add(drum(r, 48, 0.5), at, 0.22, 0, 0.5)
        for i in range(2 if section != 1 else 1):
            tape.add(bell(r, pitch(notes[(bar + i) % 3], 6)), at + (1.5 + i * 0.75) * BEAT, 0.022, 0.6 - 1.2 * i, 0.9)
    for section, voice, level in ((1, lambda f, s: flute(r, f, s), 0.12), (2, lambda f, s: horn(r, f / 2, s, 0.25), 0.17), (3, lambda f, s: strings(r, f, s, 2600, 0.12), 0.13)):
        sing(tape, TUNES[section], section * 32 * BEAT, BEAT, voice, level, 0.15, 0.6)
    sing(tape, TUNES[3], 96 * BEAT, BEAT, lambda f, s: flute(r, f, s), 0.05, -0.3, 0.8, 12)
    return tape.play(r, 3.2)


@sound
def music_battle(r, take):
    """Only what battle adds: drums, driving low strings and brass over the calm layer's chords."""
    tape = Tape(32 * 4 * BEAT)
    beats = "x..xx.x.x..xx.xx"
    for bar, section, chord in bars():
        at = bar * 4 * BEAT
        notes = CHORDS[chord].split()
        root = pitch(notes[0], 2)
        for i, hit in enumerate(beats):
            if hit == "x":
                tape.add(drum(r, 58 if i % 8 else 46, 1.0 if i % 8 == 0 else 0.6), at + i * BEAT / 4 + r.uniform(0, 0.006), 0.3, 0.25 if i % 4 else -0.1, 0.35)
        for i in range(16):
            loud = 1.0 if i % 4 == 0 else 0.72 if i % 4 == 3 else 0.5
            f = root * (1.5 if i in (6, 14) else 2 if i in (3, 11) else 1)
            n = count(0.2)
            bow = low(saw(n, f) + saw(n, f * 1.005) + saw(n, f * 2.003) * 0.6, 900 + 1500 * loud) * decay(n, 0.075, 0.008)
            tape.add(bow, at + i * BEAT / 4, 0.22 * loud, -0.35, 0.2)
        if section in (1, 2, 3):
            for i, note in enumerate(notes):
                tape.add(horn(r, pitch(note, 3), 1.4 * BEAT, 0.8), at, 0.12, (-0.4, 0.1, 0.5)[i], 0.45)
                tape.add(horn(r, pitch(note, 3), 0.4 * BEAT, 0.9), at + 2.5 * BEAT, 0.12, (-0.4, 0.1, 0.5)[i], 0.45)
        for beat in (1, 3):
            tape.add(struck(r, 0.5, 510, PLATE, 0.07, 0.8), at + beat * BEAT, 0.07, 0.55, 0.5)
            tape.add(high(noise(r, count(0.18)), 1500) * decay(count(0.18), 0.05), at + beat * BEAT, 0.12, 0.2, 0.4)
        if bar % 8 == 7:
            for i in range(8):
                tape.add(drum(r, 75, 0.5 + i * 0.06), at + (2 + i / 4) * BEAT, 0.3, 0.4 - i * 0.1, 0.35)
            tape.add(cymbal(r, 2 * BEAT), at + 2 * BEAT, 0.16, -0.3, 0.5)
        if bar % 8 == 0:
            tape.add(blast(r, 1.6, 40, 5000, 0.7, 0.2, 1.5), at, 0.26, 0, 0.5)
    for section in (1, 3):
        sing(tape, TUNES[section], section * 32 * BEAT, BEAT, lambda f, s: horn(r, f / 2, s, 0.9), 0.17, 0.2, 0.5)
    sing(tape, TUNES[2], 64 * BEAT, BEAT, lambda f, s: choir(r, f, s, "a"), 0.14, -0.1, 0.8)
    return tape.play(r, 2.0, 3200)


@sound
def music_menu(r, take):
    beat = 60 / 72
    chords = "Dm C F Bb Gm Dm A A Dm Bb F C Gm Bb A A Dm Bb Gm A".split()
    tape = Tape(len(chords) * 4 * beat)
    for bar, chord in enumerate(chords):
        at = bar * 4 * beat
        notes = CHORDS[chord].split()
        full = 8 <= bar < 16
        tape.add(deep(r, pitch(notes[0], 2), 4 * beat), at, 0.2, 0, 0.15)
        for i, (note, octave) in enumerate(zip(notes + notes[:2], (3, 3, 3, 4, 4))):
            tape.add(strings(r, pitch(note, octave), 4 * beat, 2200 if full else 1000, 0.7), at, 0.07 if full else 0.05, (-0.7, 0.5, -0.2, 0.75, 0.1)[i], 0.5)
        if bar >= 4:
            for i, note in enumerate(notes):
                tape.add(choir(r, pitch(note, 4 if i else 3), 4 * beat, "a" if full else "u"), at, 0.075 if full else 0.05, (-0.5, 0.0, 0.5)[i], 0.9)
        ladder = [pitch(notes[k % 3], 3 + k // 3) for k in range(9)]
        for i in range(8):
            tape.add(pluck(r, 2.4, ladder[i if bar % 2 == 0 else 7 - i], 0.5, 0.9), at + i * beat / 2, 0.11, -0.4 + 0.1 * i, 0.5)
        if full or bar % 4 == 0:
            for t, force in ((0, 1.0), (2.5, 0.5), (3, 0.7)) if full else ((0, 0.8),):
                tape.add(drum(r, 46, force), at + t * beat, 0.4, 0, 0.5)
        tape.add(bell(r, pitch(notes[bar % 3], 6)), at + 1.5 * beat, 0.022, 0.5, 0.9)
        if bar == 7:
            tape.add(cymbal(r, 3 * beat), at + beat, 0.16, 0.2, 0.5)
    first = [("D4", 3), ("A4", 1), ("G4", 3), ("E4", 1), ("F4", 2), ("A4", 1), ("C5", 1), ("Bb4", 4), ("G4", 2), ("Bb4", 1), ("D5", 1), ("A4", 3), ("F4", 1), ("E4", 4), ("C#4", 4)]
    second = [("A4", 3), ("D5", 1), ("F5", 3), ("E5", 1), ("C5", 2), ("F5", 2), ("E5", 3), ("G5", 1), ("Bb5", 2), ("A5", 1), ("G5", 1), ("F5", 2), ("D5", 2), ("E5", 4), ("C#5", 4)]
    sing(tape, first, 0, beat, lambda f, s: horn(r, f, s, 0.3), 0.2, 0.15, 0.6)
    sing(tape, second, 32 * beat, beat, lambda f, s: horn(r, f / 2, s, 0.7) + 0.6 * strings(r, f, s, 3000, 0.1)[:count(s + 0.25)], 0.2, 0.0, 0.6)
    sing(tape, [("A4", 4), ("Bb4", 4), ("G4", 4), ("A4", 4)], 64 * beat, beat, lambda f, s: flute(r, f * 2, s), 0.08, -0.2, 0.8)
    return tape.play(r, 3.6)


# --- Short pieces ---

def piece(r, seconds, parts, hall=2.4, dark=4200):
    """Parts are (sound, moment, level, place, echo). The tape is long enough for the echo to die."""
    tape = Tape(seconds + hall)
    for x, at, level, place, wet in parts:
        tape.add(x, at, level, place, wet)
    return tape.play(r, hall, dark)


@sound
def sting_human(r, take):
    parts = [(horn(r, pitch(n), d, 0.9), t, 0.3, p, 0.5) for n, t, d, p in
             (("D4", 0.35, 0.2, -0.2), ("D4", 0.6, 0.15, 0.2), ("A4", 0.8, 0.5, 0), ("G4", 1.3, 0.25, -0.2), ("A4", 1.55, 1.3, 0.1), ("D4", 1.55, 1.3, -0.4), ("F#4", 1.55, 1.3, 0.4), ("D3", 1.55, 1.3, 0))]
    parts += [(high(noise(r, count(0.12)), 1200) * decay(count(0.12), 0.03), t, 0.3, 0.3, 0.4) for t in (0.35, 0.5, 0.6, 0.8, 1.05, 1.2, 1.3, 1.42, 1.55)]
    parts += [(drum(r, 48), t, 0.6, 0, 0.4) for t in (0.35, 0.8, 1.55)] + [(servo(r, 0.4, [(0, 90), (1, 360)]) * swell(count(0.4), 0.4, 0.3, 0.3), 0, 0.15, 0, 0.3)]
    return piece(r, 3.2, parts)


@sound
def sting_elf(r, take):
    scale = ["D4", "F#4", "A4", "B4", "D5", "F#5", "A5", "B5", "D6"]
    parts = [(pluck(r, 2.0, pitch(n), 0.6, 0.9), 0.1 + i * 0.085, 0.3, -0.6 + 0.15 * i, 0.7) for i, n in enumerate(scale)]
    parts += [(choir(r, pitch(n), 1.7, "a"), 0.7, 0.14, p, 1.0) for n, p in (("D4", -0.4), ("A4", 0.3), ("F#5", 0))]
    parts += [(flute(r, pitch(n), d), t, 0.2, 0.2, 0.8) for n, t, d in (("A5", 1.0, 0.45), ("B5", 1.45, 0.25), ("F#5", 1.7, 1.0))]
    parts += [(bell(r, pitch(n), 2.0), t, 0.07, p, 1.0) for n, t, p in (("D6", 1.0, 0.7), ("A5", 1.7, -0.7))]
    parts += [(creak(r, 0.8, [(0, 20), (1, 70)], 250), 0, 0.12, -0.3, 0.6)]
    return piece(r, 3.2, parts, 3.0, 6000)


@sound
def sting_dwarf(r, take):
    parts = [(struck(r, 1.4, 587.3, BAR, 0.25, 0.55, 0.003), t, 0.35, p, 0.6) for t, p in ((0.05, -0.3), (0.55, 0.3), (1.05, -0.3))]
    parts += [(horn(r, pitch(n), d, 0.5), t, 0.34, p, 0.5) for n, t, d, p in
              (("D3", 0.05, 0.9, -0.2), ("A2", 0.05, 0.9, 0.2), ("F3", 1.05, 0.45, -0.2), ("G3", 1.55, 0.4, 0.2), ("A3", 2.0, 1.3, 0), ("D3", 2.0, 1.3, 0.3), ("D2", 2.0, 1.3, -0.3))]
    parts += [(choir(r, pitch(n), 1.5, "o"), 2.0, 0.22, p, 0.8) for n, p in (("D3", -0.4), ("A3", 0.4))]
    parts += [(drum(r, 42), t, 0.7, 0, 0.4) for t in (0.05, 1.05, 2.0)] + [(rune(r, 2.0, 73.4), 1.4, 0.2, 0, 0.5)]
    return piece(r, 3.6, parts, 2.8, 3000)


@sound
def sting_orc(r, take):
    parts = [(drum(r, 52 + 8 * (i % 3), 1.0 if i in (0, 3, 6, 9) else 0.7), i * 0.16, 0.6, 0.4 * (-1) ** i, 0.3) for i in range(10)]
    for f, t, d in ((73.4, 0.0, 0.9), (77.8, 0.96, 0.6), (73.4, 1.6, 1.4)):
        n = count(d)
        parts.append((drive(low(saw(n, f) + saw(n, f * 1.5) + saw(n, f * 1.008), 1600), 3.0) * swell(n, 0.06, 0.55, 0.39), t, 0.32, 0, 0.4))
    parts += [(speak(r, [(0.5, 0.9, 1.3, "o", "a", "h"), (0.5, 1.4, 1.0, "a", "a", "")], 72, 0.58, 1.0, 0.35), 1.6, 0.5, p, 0.5) for p in (-0.5, 0.0, 0.5)]
    parts += [(struck(r, 0.6, 180, PLATE, 0.12, 0.88, 0.07), 1.6, 0.4, 0, 0.4)]
    return piece(r, 3.2, parts, 1.8, 3000)


@sound
def victory(r, take):
    line = (("A4", 0.0, 0.3), ("D5", 0.3, 0.3), ("F#5", 0.6, 0.3), ("A5", 0.9, 0.9), ("G5", 1.8, 0.3), ("F#5", 2.1, 0.3), ("A5", 2.4, 2.0))
    parts = [(horn(r, pitch(n) / 2, d, 0.9), t, 0.32, 0.1, 0.5) for n, t, d in line] + [(strings(r, pitch(n), d, 3500, 0.06), t, 0.16, -0.2, 0.6) for n, t, d in line]
    for chord, t, d in (("D", 0.9, 0.9), ("Gm", 1.8, 0.6), ("D", 2.4, 2.2)):
        parts += [(choir(r, pitch(n, 4), d, "a"), t, 0.13, p, 0.8) for n, p in zip(CHORDS[chord].split(), (-0.5, 0, 0.5))]
        parts += [(horn(r, pitch(n, 3), d, 0.7), t, 0.16, p, 0.5) for n, p in zip(CHORDS[chord].split(), (0.5, 0, -0.5))]
    parts += [(drum(r, 46), t, 0.6, 0, 0.4) for t in (0.0, 0.9, 1.8, 2.1, 2.4)] + [(bell(r, pitch("D6")), 2.4, 0.1, 0.4, 1.0), (cymbal(r, 1.0), 1.4, 0.2, 0, 0.5)]
    return piece(r, 4.8, parts, 3.0, 5000)


@sound
def defeat(r, take):
    line = (("A4", 0.0, 0.7), ("F4", 0.75, 0.7), ("E4", 1.5, 0.7), ("D4", 2.25, 2.0))
    parts = [(horn(r, pitch(n) / 2, d, 0.25), t, 0.36, 0.1, 0.7) for n, t, d in line] + [(strings(r, pitch(n), d, 900, 0.3), t, 0.2, -0.3, 0.7) for n, t, d in line]
    parts += [(choir(r, pitch(n), 2.3, "u"), 2.25, 0.2, p, 0.9) for n, p in (("D3", -0.4), ("A3", 0.3), ("F4", 0))]
    parts += [(drum(r, 40), t, 0.6, 0, 0.6) for t in (0.0, 1.5, 2.25)] + [(struck(r, 2.4, 146.8, BELL, 0.7, 0.6, 0.003), 2.25, 0.3, 0, 0.8)]
    return piece(r, 4.6, parts, 3.4, 2600)


# --- The battlefield when nothing happens ---

@sound
def ambience_field(r, take):
    """Wind over grass, a planet that hums, and now and then something far away."""
    seconds = 48
    tape = Tape(seconds)
    n = tape.n
    slow = lambda cycles, late: 0.5 + 0.5 * np.sin(math.tau * cycles * np.arange(n) / n + late)
    spec_f = np.fft.rfftfreq(n, 1 / SR)
    for side in (0, 1):
        # Whole-tape noise from its spectrum joins up by itself.
        gusts = [np.fft.irfft(np.fft.rfft(r.standard_normal(n)) * np.exp(-0.5 * (np.log2(np.maximum(spec_f, 20) / c) / w) ** 2), n) for c, w in ((240, 0.8), (620, 0.6), (2600, 0.7))]
        gusts = [unit(g) for g in gusts]
        tape.dry[:, side] += 0.5 * gusts[0] * (0.5 + 0.5 * slow(3, side)) + 0.3 * gusts[1] * slow(5, 1 + side) ** 2 + 0.1 * gusts[2] * slow(7, 2 + side * 0.7) ** 3
        tape.dry[:, side] += 0.05 * np.sin(math.tau * round(55 * seconds) / seconds * np.arange(n) / SR + side) * (0.6 + 0.4 * slow(2, 0))
    for i in range(9):
        tape.add(bell(r, pitch(r.choice(["D", "A", "F", "C"]), int(r.integers(5, 7))), 3.0), r.uniform(0, seconds), 0.012, r.uniform(-0.8, 0.8), 1.5)
    for i in range(4):
        k = count(0.5)
        call = np.sin(math.tau * np.cumsum(curve(k, (0, 900 * r.uniform(0.8, 1.2)), (0.5, 1500), (1, 1100), log=True)) / SR) * swell(k, 0.3, 0.1, 0.6)
        tape.add(call, r.uniform(0, seconds), 0.012, r.uniform(-0.9, 0.9), 2.0)
    for i in range(2):
        tape.add(low(blast(r, 2.5, 35, 400, 1.2, 0, 1.2), 220), 10 + i * 23, 0.12, 0.5 - i, 1.0)
    return tape.play(r, 4.0, 2500)
