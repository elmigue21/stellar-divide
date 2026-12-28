"""Building blocks for the sounds: noise, struck materials, throats, blasts, engines, rooms and mastering.
Everything is mono at 44.1 kHz in floats unless it says otherwise. The same random generator gives the same sound."""
import math
import numpy as np
from scipy import ndimage, signal

SR = 44100
## How the overtones of struck things relate to their lowest note.
PLATE = [1, 1.47, 2.09, 2.56, 3.01, 3.72, 4.31, 5.2, 6.1, 7.4, 8.9]
BAR = [1, 2.756, 5.404, 8.933, 13.34]
BELL = [0.5, 1, 1.183, 1.506, 2, 2.514, 2.662, 3.011, 4.166, 5.43]
WOOD = [1, 1.87, 2.63, 3.7, 4.9, 6.3]
CRYSTAL = [1, 2.32, 4.25, 6.63, 9.38]
STONE = [1, 1.33, 1.71, 2.35, 2.9, 3.8]
## Formants of the vowels a throat can shape: three peaks in Hz.
VOWELS = {"a": (730, 1090, 2440), "o": (570, 840, 2410), "u": (310, 870, 2240), "e": (530, 1840, 2480),
          "i": (280, 2290, 3010), "uh": (640, 1190, 2390), "er": (490, 1350, 1690), "m": (250, 900, 2100)}


def count(seconds):
    return max(1, int(seconds * SR))


def times(n):
    return np.arange(n) / SR


def curve(n, *points, log=False):
    """A line through (share of the length, value) points. `log` suits pitches."""
    at = [p[0] * n for p in points]
    values = [math.log(p[1]) if log else p[1] for p in points]
    line = np.interp(np.arange(n), at, values)
    return np.exp(line) if log else line


def decay(n, tau, attack=0.0008):
    """Starts at once and dies away; `tau` is the seconds it takes to fall to about a third."""
    t = times(n)
    return np.exp(-t / tau) * np.minimum(1.0, t / max(attack, 1e-5))


def swell(n, attack, hold, release):
    """Eases in, holds and eases out, in shares of the length."""
    x = np.linspace(0, 1, n)
    up = np.clip(x / max(attack, 1e-4), 0, 1)
    down = np.clip((attack + hold + release - x) / max(release, 1e-4), 0, 1)
    return np.sin(up * math.pi / 2) ** 2 * np.sin(down * math.pi / 2) ** 2


def mix(*layers):
    """Adds layers given as sounds, or (sound, level, seconds late)."""
    parts = [(p, 1.0, 0.0) if isinstance(p, np.ndarray) else (*p, 0.0)[:3] for p in layers]
    out = np.zeros(max(len(s) + int(late * SR) for s, _, late in parts))
    for s, level, late in parts:
        at = int(late * SR)
        out[at:at + len(s)] += s * level
    return out


def unit(x):
    """The same sound at full level."""
    return x / max(np.abs(x).max(), 1e-9)


# --- Noise and filters ---

def noise(r, n, tilt=0.0):
    """White noise, darker with more tilt: 1 is pink and 2 is brown."""
    x = r.standard_normal(n)
    if tilt:
        spec = np.fft.rfft(x)
        f = np.maximum(np.fft.rfftfreq(n, 1 / SR), 25.0)
        x = np.fft.irfft(spec * (f / 1000.0) ** (-tilt / 2), n)
    return x / max(x.std() * 3.0, 1e-9)


def low(x, hz, order=2):
    return signal.sosfilt(signal.butter(order, min(hz, SR * 0.45), "low", fs=SR, output="sos"), x)


def high(x, hz, order=2):
    return signal.sosfilt(signal.butter(order, hz, "high", fs=SR, output="sos"), x)


def band(x, lo, hi, order=2):
    return high(low(x, hi, order), lo, order)


def shape(x, gain):
    """Filters by gain(frequencies, share of the length), which may change over time."""
    size, hop = 1024, 256
    padded = np.concatenate([np.zeros(size), x, np.zeros(size * 2)])
    window = np.sqrt(signal.get_window("hann", size))
    f = np.fft.rfftfreq(size, 1 / SR)
    out = np.zeros(len(padded))
    for at in range(0, len(padded) - size, hop):
        share = min(max((at - size / 2) / max(len(x), 1), 0.0), 1.0)
        out[at:at + size] += np.fft.irfft(np.fft.rfft(padded[at:at + size] * window) * gain(f, share), size) * window
    return out[size:size + len(x)] / 2.0


def moving_noise(r, n, centre, width, tilt=0.0):
    """Noise in a band whose middle follows `centre`, a list of (share, Hz). `width` is in octaves."""
    at, hz = [p[0] for p in centre], [math.log2(p[1]) for p in centre]
    return shape(noise(r, n, tilt), lambda f, u: np.exp(-0.5 * ((np.log2(np.maximum(f, 20.0)) - np.interp(u, at, hz)) / width) ** 2)) * 2.0


def drive(x, amount):
    """Warm to brutal saturation, worked out at a higher rate so that it doesn't alias."""
    up = signal.resample_poly(x, 4, 1)
    return signal.resample_poly(np.tanh(up * amount), 1, 4)[:len(x)] / math.tanh(max(amount, 0.05))


# --- Struck, bowed and plucked things ---

def struck(r, seconds, hz, ratios, tau, bright=0.6, spread=0.02, damp=0.6):
    """Something solid that has been hit: a plate, bar, bell, plank or stone. High overtones die first."""
    n = count(seconds)
    t = times(n)
    out = np.zeros(n)
    for i, ratio in enumerate(ratios):
        f = hz * ratio * (1 + r.uniform(-spread, spread))
        if f > SR * 0.45:
            continue
        fade = tau / ratio ** damp * r.uniform(0.8, 1.2)
        level = bright ** i * r.uniform(0.6, 1.0)
        # Two close notes beat against each other, as in real metal.
        out += level * np.exp(-t / fade) * (np.sin(math.tau * f * t) + 0.5 * np.sin(math.tau * f * (1.003 + 0.002 * i) * t))
    return unit(out * np.minimum(1.0, t / 0.0006))


def thump(seconds, start, end, tau, drop=0.03):
    """A low body blow whose pitch falls."""
    n = count(seconds)
    t = times(n)
    f = end + (start - end) * np.exp(-t / drop)
    return np.sin(math.tau * np.cumsum(f) / SR) * decay(n, tau, 0.002)


def tick(r, hz=3000, seconds=0.02, width=0.8):
    n = count(seconds)
    return unit(moving_noise(r, n, [(0, hz), (1, hz * 0.7)], width) * decay(n, seconds / 4, 0.0003))


def whoosh(r, seconds, low_hz, high_hz, peak=0.6, width=0.7, tilt=0.4):
    """Something moving fast through the air, loudest at `peak`."""
    n = count(seconds)
    air = moving_noise(r, n, [(0, low_hz), (peak, high_hz), (1, low_hz * 0.8)], width, tilt)
    x = np.linspace(0, 1, n)
    level = np.where(x < peak, (x / peak) ** 2.2, np.exp(-(x - peak) / max((1 - peak) * 0.35, 0.02)))
    return unit(air * level)


def creak(r, seconds, rates, hz, ratios=WOOD, tau=0.02):
    """Wood or metal under strain: it sticks and slips, many times a second."""
    n = count(seconds)
    rate = curve(n, *rates)
    phase = np.cumsum(rate * (1 + 0.25 * low(r.standard_normal(n), 18) * 12)) / SR
    slips = np.zeros(n)
    at = np.flatnonzero(np.diff(np.floor(phase), prepend=0) > 0)
    slips[at] = r.uniform(0.4, 1.0, len(at))
    body = struck(r, 0.12, hz, ratios, tau, 0.8)
    return unit(signal.fftconvolve(slips, body)[:n]) * swell(n, 0.04, 0.4, 0.56)


def pluck(r, seconds, hz, bright=0.5, tau=1.0):
    """A plucked string."""
    n = count(seconds)
    period = SR / hz
    size = int(period)
    start = low(noise(r, size * 3), 1000 + 9000 * bright)[size:size * 2]
    start -= start.mean()
    share = period - size
    loss = 0.5 ** (1.0 / (hz * tau * 0.7))
    # One pass of the string's loop: a small averaging filter plus the odd fraction of a sample.
    kernel = np.convolve([1 - share, share], [0.25 * (1 - bright) + 0.02, 0.96 - 0.5 * (1 - bright), 0.25 * (1 - bright) + 0.02]) * loss
    excite = np.zeros(n)
    excite[:min(size, n)] = start[:n]
    a = np.zeros(size + len(kernel))
    a[0] = 1.0
    a[size - 1:size - 1 + len(kernel)] -= kernel
    return unit(signal.lfilter([1.0], a, excite))


def fm(n, hz, ratio, index):
    """A tone bent by another: glassy, metallic or electric. All may change over time."""
    phase = math.tau * np.cumsum(np.broadcast_to(np.asarray(hz, float), n)) / SR
    return np.sin(phase + index * np.sin(phase * ratio))


def saw(n, hz):
    """A buzzing wave, made at a higher rate and brought down so that it stays clean."""
    f = np.repeat(np.broadcast_to(np.asarray(hz, float), n), 4)
    phase = np.cumsum(f) / (SR * 4)
    return signal.resample_poly(2 * (phase % 1.0) - 1, 1, 4)[:n]


# --- Living things ---

def throat(r, seconds, pitch, vowels, size=1.0, growl=0.0, breath=0.1, wobble=0.012):
    """A voice without words. `pitch` is (share, Hz) points and `vowels` is (share, vowel) points.
    A `size` below 1 is a bigger body; `growl` roughens it from 0 to 1."""
    n = count(seconds)
    f0 = curve(n, *pitch, log=True) * (1 + wobble * unit(low(r.standard_normal(n), 9)) + 0.004 * r.standard_normal(n))
    phase = np.cumsum(f0) / SR
    open_ = phase % 1.0
    # Vocal folds open slowly and snap shut.
    pulse = np.where(open_ < 0.6, np.sin(math.pi * open_ / 0.6) ** 2, 0) - 0.3
    pulse = np.diff(pulse, prepend=0) * 25 + pulse * 0.3
    if growl:
        rough = 0.5 + 0.5 * np.sin(math.pi * phase + 0.6 * np.sin(math.tau * phase / 3))
        torn = 1 + growl * 1.5 * unit(low(r.standard_normal(n), 70))
        pulse = pulse * (1 - growl * 0.75 * rough) * torn
    source = pulse + breath * noise(r, n) * (0.4 + 0.6 * (open_ < 0.6)) * 3
    at = [v[0] for v in vowels]
    peaks = np.array([VOWELS[v[1]] for v in vowels], float) * size

    def gain(f, u):
        total = np.zeros_like(f) + 0.012
        for i, wide in enumerate((70, 95, 150)):
            c = np.interp(u, at, peaks[:, i])
            total += (1.0, 0.65, 0.35)[i] / (1 + ((f - c) / (wide * (1 + growl))) ** 2)
        return total / (1 + (f / 5200) ** 4)

    out = shape(source, gain)
    if growl > 0.3:
        out = drive(unit(out), 1 + growl * 2.5)
    return unit(out)


def bubbles(r, seconds, many, lo=250, hi=900, each=0.03):
    """Wet pops scattered through time."""
    n = count(seconds)
    out = np.zeros(n + count(0.1))
    for _ in range(many):
        k = count(each * r.uniform(0.5, 1.5))
        f = r.uniform(lo, hi)
        pop = np.sin(math.tau * np.cumsum(np.linspace(f, f * r.uniform(1.4, 2.4), k)) / SR) * decay(k, each / 3, 0.002)
        at = int(r.uniform(0, 1) ** 1.4 * (n - 1))
        out[at:at + k] += pop[:len(out) - at] * r.uniform(0.3, 1)
    return unit(out[:n])


def squelch(r, seconds, hz=700):
    """Flesh and gore giving way."""
    n = count(seconds)
    wet = moving_noise(r, n, [(0, hz * 2.2), (0.25, hz * 0.8), (0.6, hz * 1.3), (1, hz * 0.6)], 0.55, 0.5)
    flutter = 0.55 + 0.45 * unit(low(r.standard_normal(n), 45))
    return unit(mix((unit(wet * flutter * decay(n, seconds / 3, 0.004)), 1.0), (bubbles(r, seconds * 0.8, 7), 0.45)))


# --- Machines and weapons ---

def blast(r, seconds, body=90, bright=6000, tail=0.4, crack=1.0, dirt=2.0):
    """Gunfire and explosions: a crack, a punch, and a cloud of rumble. `body` is the punch in Hz."""
    n = count(seconds)
    snap = high(noise(r, count(0.02)), 1800) * decay(count(0.02), 0.0035, 0.0002)
    cloud = moving_noise(r, n, [(0, bright), (0.12, bright * 0.35), (0.5, body * 4), (1, body * 2)], 1.5, 0.8)
    cloud = unit(cloud) * (decay(n, tail / 5, 0.001) + 0.22 * decay(n, tail, 0.01))
    # The knock in the middle is what small speakers can play of the punch.
    knock = moving_noise(r, count(0.12), [(0, body * 14), (1, body * 5)], 0.8) * decay(count(0.12), 0.02 + tail / 12, 0.0006)
    out = mix((unit(snap), crack), (cloud, 1.0), (unit(knock), 0.9), (thump(seconds, body * 3.2, body * 0.6, tail / 2.6, 0.025), 0.7))
    return unit(drive(out, dirt))


def servo(r, seconds, pitch, gear=0.35, rough=0.3):
    """An electric motor changing speed."""
    n = count(seconds)
    f = curve(n, *pitch, log=True) * (1 + 0.006 * unit(low(r.standard_normal(n), 30)))
    whine = 0.5 * saw(n, f) + 0.6 * np.sin(math.tau * np.cumsum(f * 2.01) / SR) + 0.3 * fm(n, f * 3, 0.5, 1.2)
    teeth = 0.5 + 0.5 * saw(n, f / 9)
    grit = band(noise(r, n), 1500, 6000) * teeth
    return unit(low(whine * (1 - rough + rough * teeth), 5000) + gear * grit)


def engine(r, seconds, rate, body=90, clatter=0.4):
    """A crude motor: one bang per firing, through a rattling pipe. `rate` is (share, bangs a second)."""
    n = count(seconds)
    phase = np.cumsum(curve(n, *rate) * (1 + 0.06 * unit(low(r.standard_normal(n), 25)))) / SR
    bangs = np.zeros(n)
    at = np.flatnonzero(np.diff(np.floor(phase), prepend=0) > 0)
    bangs[at] = r.uniform(0.55, 1.0, len(at))
    k = count(0.12)
    pop = unit(noise(r, k, 1.0) * decay(k, 0.012) + 1.2 * np.sin(math.tau * body * times(k)) * decay(k, 0.03))
    out = signal.fftconvolve(bangs, pop)[:n]
    rattle = signal.fftconvolve(bangs * r.uniform(0, 1, n), struck(r, 0.1, 900, PLATE, 0.02, 0.8))[:n]
    return unit(drive(unit(out) + clatter * unit(rattle), 1.8))


def radio(r, x, hiss=0.12):
    """Heard over a military radio, with the click of the button at both ends."""
    x = np.concatenate([np.zeros(count(0.045)), x, np.zeros(count(0.05))])
    voice = drive(band(unit(x), 420, 3300, 3), 2.2) + band(noise(r, len(x)), 900, 4000) * hiss
    edge = np.minimum(1, np.minimum(np.arange(len(x)), np.arange(len(x))[::-1]) / count(0.004))
    out = unit(voice) * edge
    chirp = np.sin(math.tau * 1900 * times(count(0.018))) * decay(count(0.018), 0.008)
    return mix((out, 0.9), (tick(r, 2600, 0.02), 0.5, 0.0), (chirp, 0.25, 0.004), (tick(r, 1900, 0.025), 0.55, len(x) / SR - 0.03))


# --- Space and finish ---

def room(r, x, seconds=0.5, wet=0.2, dark=4000, stereo=False):
    """Puts a sound somewhere: early reflections, then a tail whose top end dies first."""
    n = count(seconds)
    t = times(n)

    def tail():
        ir = low(r.standard_normal(n), dark) * np.exp(-t * 6.0 / seconds) + 0.6 * low(r.standard_normal(n), dark / 4) * np.exp(-t * 4.2 / seconds)
        for _ in range(7):
            ir[int(r.uniform(0.006, 0.06) * SR) % n] += r.choice([-1, 1]) * r.uniform(2, 6)
        ir[:count(0.004)] = 0
        return ir / math.sqrt((ir ** 2).sum())

    long = np.concatenate([x, np.zeros((n,) + x.shape[1:])])
    if stereo or x.ndim == 2:
        sides = [long, long] if x.ndim == 1 else [long[:, 0], long[:, 1]]
        return np.stack([s + wet * signal.fftconvolve(s, tail())[:len(s)] for s in sides], 1)
    return long + wet * signal.fftconvolve(long, tail())[:len(long)]


def wide(parts):
    """Stereo from (sound, place from -1 to 1, seconds late) parts."""
    out = np.zeros((max(len(s) + count(late) for s, _, late in parts), 2))
    for s, place, late in parts:
        at = count(late)
        angle = (place + 1) * math.pi / 4
        out[at:at + len(s), 0] += s * math.cos(angle) * 1.41
        out[at:at + len(s), 1] += s * math.sin(angle) * 1.41
    return out


def loudness(x):
    """How loud its loudest tenth of a second sounds, in decibels, with the ear's weighting of pitch."""
    y = x if x.ndim == 2 else x[:, None]
    # The two filters of ITU-R BS.1770, for 44.1 kHz.
    y = signal.lfilter([1.5308412300, -2.6509799951, 1.1690790799], [1, -1.6636551132, 0.7125954280], y, axis=0)
    y = signal.lfilter([1, -2, 1], [1, -1.9891696736, 0.9891990357], y, axis=0)
    size = count(0.1)
    power = (y ** 2).mean(axis=1)
    if len(power) < size:
        power = np.concatenate([power, np.zeros(size - len(power))])
    peak = np.convolve(power, np.ones(size) / size, "valid").max()
    return 10 * math.log10(max(peak, 1e-12)) - 0.691


def limit(x, ceiling=0.89):
    """Turns down just the peaks, smoothly and slightly ahead of time."""
    size = count(0.004) | 1
    top = np.abs(x) if x.ndim == 1 else np.abs(x).max(axis=1)
    need = np.minimum(1.0, ceiling / np.maximum(top, 1e-9))
    gain = ndimage.uniform_filter1d(ndimage.minimum_filter1d(need, size * 2), size)
    return x * (gain if x.ndim == 1 else gain[:, None])


def uneven(x, take, much):
    """Sets one take apart from the others: a little higher or lower, and duller or brighter."""
    speed = 1 + much * (-1, 0.15, 1.1, -0.45)[take]
    shine = (0.9, -0.45, 0.25, -0.25)[take]
    x = np.interp(np.arange(0, len(x) - 1, speed), np.arange(len(x)), x)
    return x + shine * high(x, 600)


def finish(x, target, fade=0.02):
    """Trims silence, removes rumble below hearing, fades the edges and sets the loudness."""
    x = signal.sosfiltfilt(signal.butter(2, 32, "high", fs=SR, output="sos"), x, axis=0)
    top = np.abs(x) if x.ndim == 1 else np.abs(x).max(axis=1)
    heard = np.flatnonzero(top > top.max() * 0.004)
    x = x[max(heard[0] - 8, 0):heard[-1] + 1]
    edge = np.ones(len(x))
    k, m = min(40, len(x) // 4), min(count(fade), len(x) // 3)
    edge[:k] = np.sin(np.linspace(0, math.pi / 2, k)) ** 2
    edge[-m:] = np.cos(np.linspace(0, math.pi / 2, m)) ** 2
    x = x * (edge if x.ndim == 1 else edge[:, None])
    for _ in range(3):
        x = limit(x * 10 ** ((target - loudness(x)) / 20))
    return x
