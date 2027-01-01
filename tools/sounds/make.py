"""Makes the sounds listed in data/sounds.json. Run from the repo root:
	python tools/sounds/make.py [beginning of a name ...]
The same code always makes the same files. Music needs ffmpeg."""
import json
import pathlib
import subprocess
import sys
import tempfile
from multiprocessing import Pool
import numpy as np
from scipy.io import wavfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import book
import synth
import voices, weapons, bodies, impacts, dwarves, mechs, workers, air, vehicles, world, score  # noqa: F401, E401  Each adds its makers to the book.
from weight import weighty

LOOPS = ("music", "ambience")


def listed():
    return json.loads((ROOT / "data/sounds.json").read_text("utf-8"))


def path_of(name, entry, take):
    end = "" if entry["takes"] == 1 else f"_{take + 1}"
    return ROOT / "assets/sounds" / entry["group"] / f"{name}{end}.{entry.get('ext', 'wav')}"


def joined(x, target):
    """Sets the loudness of something that repeats, without touching where its ends meet."""
    edge = synth.count(0.5)
    for _ in range(3):
        x = x * 10 ** ((target - synth.loudness(x)) / 20)
        x = synth.limit(np.concatenate([x[-edge:], x, x[:edge]]))[edge:-edge]
    return x


def save(path, x):
    path.parent.mkdir(parents=True, exist_ok=True)
    whole = np.round(np.clip(x, -1, 1) * 32767).astype(np.int16)
    if path.suffix == ".wav":
        wavfile.write(path, synth.SR, whole)
        return
    with tempfile.TemporaryDirectory() as folder:
        wavfile.write(f"{folder}/a.wav", synth.SR, whole)
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", f"{folder}/a.wav", "-map_metadata", "-1", "-fflags", "+bitexact",
                        "-flags:a", "+bitexact", "-serial_offset", "1", "-c:a", "libvorbis", "-q:a", "5", str(path)], check=True)


def make(job):
    name, take, entry, target = job
    x = weighty(name, book.MAKERS[name](book.dice(name, take), take))
    x = joined(x, target) if entry["kind"] in LOOPS else synth.finish(x, target, 0.3 if entry["kind"] == "sting" else 0.02)
    if entry["kind"] == "sting":
        x = np.pad(x, ((synth.count(0.01),) * 2, (0, 0)))  # Packing it as OGG smears the edges a little.
    save(path_of(name, entry, take), x)
    return name, take, len(x) / synth.SR


def main():
    data = listed()
    jobs = [(name, take, entry, data["kinds"][entry["kind"]]["loud"]) for name, entry in data["sounds"].items() for take in range(entry["takes"])
            if len(sys.argv) < 2 or name.startswith(tuple(sys.argv[1:]))]
    with Pool(1) as pool:
        done = pool.map(make, jobs, 4)
    print(f"{len(done)} files, {sum(d[2] for d in done):.0f} seconds")


if __name__ == "__main__":
    main()
