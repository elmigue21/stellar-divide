"""Measures the made sounds, since nobody listens while they are being made. Run from the repo root:
	python tools/sounds/check.py [--sheet picture.png] [beginning of a name ...]
Complains about clipping, clicks, uneven loudness, bad joins and takes that are too alike.
With --sheet it also draws a spectrogram of each sound's first take."""
import subprocess
import sys
import numpy as np
from scipy import signal
from scipy.io import wavfile
import make
import synth
from impacts import impact_of
from weapons import WEAPONS, lands_after, rounds


def load(path):
    if path.suffix == ".wav":
        return wavfile.read(path)[1] / 32768.0
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(path), "-f", "s16le", "-ac", "2", "-ar", str(synth.SR), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).reshape(-1, 2) / 32768.0


def print_of(x):
    """The sound's fingerprint: how loud each band is over time."""
    mono = x if x.ndim == 1 else x.mean(axis=1)
    f, _, s = signal.stft(mono, synth.SR, nperseg=1024, noverlap=768)
    edges = np.geomspace(60, 16000, 25)
    return f, np.array([10 * np.log10((np.abs(s[(f >= a) & (f < b)]) ** 2).sum(axis=0) + 1e-9) for a, b in zip(edges, edges[1:])])


def middle(x):
    """The balance point of the spectrum, in Hz."""
    mono = x if x.ndim == 1 else x.mean(axis=1)
    f, p = signal.welch(mono, synth.SR, nperseg=min(2048, len(mono)))
    return (f * p).sum() / max(p.sum(), 1e-12)


def covered(data):
    """Launches that are still loud when the shot lands, and would hide the impact."""
    troubles = []
    level = lambda name: data["sounds"][name].get("db", 0)
    for name, weapon in WEAPONS.items():
        hit = impact_of(weapon)
        if not hit or name not in data["sounds"]:
            continue
        landing = synth.loudness(load(make.path_of(hit, data["sounds"][hit], 0))) + level(hit)
        at = synth.count(rounds(name)[-1] + lands_after(name))
        for take in range(data["sounds"][name]["takes"]):
            launch = load(make.path_of(name, data["sounds"][name], take))
            left = synth.loudness(launch[at:at + synth.count(0.2)]) + level(name) if len(launch) > at else -99.0
            if left > landing - 12:
                troubles.append(f"{name}_{take + 1}: still at {left:.0f} dB when {hit} comes at {landing:.0f} dB")
    return troubles


def main():
    args = sys.argv[1:]
    sheet = args[args.index("--sheet") + 1] if "--sheet" in args else None
    names = tuple(a for a in args if a != "--sheet" and a != sheet)
    data = make.listed()
    troubles, pictures, size, seconds = [], [], 0, 0.0
    spread = {}
    for name, entry in data["sounds"].items():
        if names and not name.startswith(names):
            continue
        prints = []
        for take in range(entry["takes"]):
            path = make.path_of(name, entry, take)
            if not path.exists():
                troubles.append(f"{path.name}: missing")
                continue
            x = load(path)
            size += path.stat().st_size
            seconds += len(x) / synth.SR
            top = np.abs(x).max()
            loud = synth.loudness(x)
            aim = data["kinds"][entry["kind"]]["loud"]
            spread.setdefault(entry["kind"], []).append(loud - aim)
            if top > 0.97:
                troubles.append(f"{path.name}: peaks at {top:.2f}")
            if abs(loud - aim) > 1.5:
                troubles.append(f"{path.name}: {loud - aim:+.1f} dB from its kind's {aim}")
            if entry["kind"] in make.LOOPS:
                jump = np.abs(x[0] - x[-1]).max()
                usual = np.abs(np.diff(x, axis=0)).max()
                if jump > usual * 0.7:
                    troubles.append(f"{path.name}: the ends don't meet, a jump of {jump:.3f}")
            else:
                if max(np.abs(x[0]).max(), np.abs(x[-1]).max()) > 0.004:
                    troubles.append(f"{path.name}: starts or ends with a click")
                if len(x) > synth.SR * 0.1 and np.abs(x[: synth.count(0.05)]).max() < top * 0.02:
                    troubles.append(f"{path.name}: starts with silence")
            prints.append(print_of(x)[1])
            if take == 0:
                pictures.append((path.stem, x, middle(x)))
        for i in range(len(prints)):
            for j in range(i):
                k = min(prints[i].shape[1], prints[j].shape[1])
                apart = np.abs(prints[i][:, :k] - prints[j][:, :k]).mean()
                if apart < 1.5:
                    troubles.append(f"{name}: takes {j + 1} and {i + 1} are too alike, {apart:.1f} dB apart")
    if not names:
        troubles += covered(data)
    for kind, offs in spread.items():
        print(f"{kind:11s} {len(offs):4d} files, {min(offs):+.1f} to {max(offs):+.1f} dB from their aim")
    print(f"{sum(map(len, spread.values()))} files, {seconds:.0f} seconds, {size / 1e6:.1f} MB")
    print(*troubles, f"{len(troubles)} troubles", sep="\n")
    if sheet:
        draw(sheet, pictures)
    return len(troubles)


def draw(sheet, pictures):
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot
    across = 6
    down = -(-len(pictures) // across)
    figure, spots = pyplot.subplots(down, across, figsize=(across * 3, down * 1.9), squeeze=False)
    for spot in spots.flat:
        spot.axis("off")
    for spot, (name, x, centre) in zip(spots.flat, pictures):
        f, bands = print_of(x)
        spot.imshow(np.clip(bands, bands.max() - 60, None), aspect="auto", origin="lower", cmap="magma")
        spot.set_title(f"{name}  {len(x) / synth.SR:.2f}s  {centre:.0f}Hz", fontsize=7)
    figure.tight_layout()
    figure.savefig(sheet, dpi=70)


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
