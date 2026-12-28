"""Puts every sound on one page to listen to and judge. Run from the repo root after make.py:
	python tools/sounds/preview.py [commit]
With a commit, every sound that was made or changed since then is marked as new, and the page opens with only those.
Writes tools/out/sounds.html, which holds the sound itself (compressed copies) and opens with a double-click. Needs ffmpeg."""
import base64
import html
import json
import pathlib
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scipy.io import wavfile
import make
import synth

GROUPS = [("human", "Humans"), ("elf", "Elves"), ("dwarf", "Dwarves"), ("orc", "Orcs"), ("alien", "Aliens"), ("combat", "Blows and hits"),
          ("interface", "Interface"), ("economy", "Minerals"), ("alerts", "Alerts"), ("music", "Music and ambience")]


## Seconds between the footsteps of a walking war machine.
STEP_SECONDS = 0.42
## Seconds between two rolls of a worker that drives or hovers, at its own speed.
ROLLS = {"human_worker_roll": 0.8 / 4, "elf_worker_glide": 0.8 / 4.4, "dwarf_worker_roll": 0.8 / 3.6}
## The footsteps that also get a button with the whole walk.
WALKERS = ("human_mech_step", "human_paladin_step", "elf_mech_step", "elf_spore_titan_step", "dwarf_mech_step", "dwarf_behemoth_step", "dwarf_iron_golem_step", "dwarf_tower_step", "orc_mech_step", "orc_dreadmaw_step")
BADGE = '<span class="badge">New</span>'


def squeezed(path, long):
    """The sound as a small Opus file, in text."""
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(path), "-map_metadata", "-1", "-c:a", "libopus", "-b:a", "112k" if long else "72k", "-f", "ogg", "-"],
                         capture_output=True, check=True).stdout
    return base64.b64encode(raw).decode()


def walk(data, name, folder):
    """A machine on the move as the game plays it: it sets off, takes its steps or rolls along, and stops."""
    works = name.split("_")[0] + "_mech"
    going = 4.0
    heard = [(name, i, late) for i, late in enumerate(np.arange(0.35, going, ROLLS.get(name, STEP_SECONDS)))]
    if name in WALKERS and works + "_start" in data["sounds"] and "golem" not in name:
        heard += [(works + "_start", 0, 0.0), (works + "_stop", 0, going + 0.2)]
    out = np.zeros(synth.count(going + 1.6))
    for sound, i, late in heard:
        entry = data["sounds"][sound]
        beat = wavfile.read(make.path_of(sound, entry, i % entry["takes"]))[1] / 32768.0
        begin = synth.count(late)
        beat = beat[:len(out) - begin] * 10 ** ((entry.get("db", 0) - data["sounds"][name].get("db", 0)) / 20)
        out[begin:begin + len(beat)] += beat
    path = pathlib.Path(folder) / f"{name}_walking.wav"
    make.save(path, out)
    return path


def changed(since):
    """The names of all sound files that differ from a commit."""
    if not since:
        return set()
    git = lambda *words: subprocess.run(["git", *words, "--", "assets/sounds"], cwd=make.ROOT, capture_output=True, text=True, check=True).stdout.split()
    return {pathlib.Path(f).name for f in git("diff", "--name-only", since) + git("ls-files", "--others", "--exclude-standard")}


def main():
    with tempfile.TemporaryDirectory() as folder:
        write(make.listed(), folder)


def write(data, folder):
    rows = []
    fresh = changed(" ".join(sys.argv[1:]))
    for name, entry in data["sounds"].items():
        kind = data["kinds"][entry["kind"]]
        files = [make.path_of(name, entry, take) for take in range(entry["takes"])]
        if all(f.exists() for f in files):
            if name in WALKERS or name in ROLLS:
                files.append(walk(data, name, folder))
            rows.append(dict(takes=entry["takes"], new=any(f.name in fresh for f in files), group=entry["group"], id=name, title=entry["title"], when=entry["when"], db=entry.get("db", 0), long=entry["kind"] in make.LOOPS, files=files, bus=kind["bus"]))
    with ThreadPoolExecutor(4) as pool:
        audio = {f.name: text for f, text in zip([f for row in rows for f in row["files"]],
                 pool.map(lambda job: squeezed(*job), [(f, row["long"]) for row in rows for f in row["files"]]))}
    body = []
    for key, title in GROUPS:
        here = [row for row in rows if row["group"] == key]
        if not here:
            continue
        body.append(f'<section id="{key}"><header><h2>{title}</h2><span class="count">{len(here)} sounds</span><button class="all" data-group="{key}">Play this group</button></header>')
        for row in here:
            takes = "".join(f'<button class="take" data-file="{f.name}" data-db="{row["db"]}" aria-label="Play {html.escape(row["title"])}, version {i + 1}">{"Walking" if f.stem.endswith("_walking") else i + 1 if len(row["files"]) > 1 else "Play"}</button>'
                            for i, f in enumerate(row["files"]))
            body.append(f'<div class="row{" new" if row["new"] else ""}" data-id="{row["id"]}" data-files="{row["files"][0].name if len(row["files"]) == 1 else row["id"] + "_1 to " + str(row["takes"])}">'
                        f'<div class="what"><h3>{html.escape(row["title"])}{BADGE if row["new"] else ""}</h3><p>{html.escape(row["when"])}</p></div><div class="takes">{takes}</div>'
                        f'<div class="judge"><button class="good" aria-pressed="false">Good</button><button class="redo" aria-pressed="false">Redo</button>'
                        f'<input type="text" placeholder="Note" aria-label="Note on {html.escape(row["title"])}"></div></div>')
        body.append("</section>")
    links = "".join(f'<a href="#{key}">{title}</a>' for key, title in GROUPS if any(row["group"] == key for row in rows))
    page = PAGE.replace("%NEW%", str(sum(row["new"] for row in rows))).replace("%LINKS%", links).replace("%BODY%", "".join(body)).replace("%COUNT%", str(len(rows))).replace("%FILES%", str(len(audio))).replace("%AUDIO%", json.dumps(audio))
    out = make.ROOT / "tools/out/sounds.html"
    out.write_text(page, "utf-8")
    print(f"{out}: {len(rows)} sounds, {len(audio)} files, {out.stat().st_size / 1e6:.1f} MB")


PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Stellar Divide: all sounds</title>
<style>
:root { --night: #060914; --panel: #0f172b; --raised: #1a2542; --gold: #e9c98a; --bright: #ffe9b0; --text: #dbe4f5; --muted: #8d9bb8; --cyan: #60dcff; --warn: #ffb27a; --good: #5fd68b; --edge: rgba(233, 201, 138, .28); }
* { box-sizing: border-box; }
html { scroll-padding-top: 150px; }
body { margin: 0; background: radial-gradient(1200px 600px at 50% -100px, #16234a, var(--night)) fixed; color: var(--text); font: 17px/1.45 "Palatino Linotype", Palatino, "Book Antiqua", Georgia, serif; }
main, .bar > div { max-width: 1080px; margin: 0 auto; padding: 0 20px; }
h1, h2, h3 { color: var(--bright); margin: 0; font-weight: 700; }
h1 { font-size: 26px; } h2 { font-size: 24px; } h3 { font-size: 17px; }
.bar { position: sticky; top: 0; z-index: 2; background: rgba(6, 9, 20, .95); border-bottom: 1px solid var(--edge); padding: 14px 0 10px; }
.controls { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; }
.controls h1 { margin-right: auto; }
nav { display: flex; flex-wrap: wrap; gap: 4px 18px; margin-top: 8px; font-size: 15px; }
a { color: var(--gold); } a:hover { color: var(--bright); }
#now { color: var(--cyan); font-size: 15px; min-height: 22px; margin-top: 4px; }
button { font: inherit; font-size: 15px; color: var(--gold); background: linear-gradient(#223056, #131c36); border: 1px solid #c9a058; border-radius: 5px; padding: 6px 13px; cursor: pointer; transition: transform 120ms cubic-bezier(.2, .8, .3, 1.3), background-color 150ms, box-shadow 150ms; }
@media (hover: hover) { button:hover { color: var(--bright); box-shadow: 0 0 10px rgba(96, 220, 255, .35); } }
button:active { transform: scale(.95, .92); }
button:focus-visible, input:focus-visible, a:focus-visible { outline: 2px solid var(--cyan); outline-offset: 2px; }
label { display: flex; align-items: center; gap: 8px; font-size: 15px; color: var(--muted); }
input[type=range] { accent-color: var(--gold); width: 130px; }
.about { color: var(--muted); font-size: 15px; margin: 18px 0 0; max-width: 72ch; }
section { margin: 30px 0; }
section header { display: flex; align-items: center; gap: 14px; margin-bottom: 8px; }
.count { color: var(--muted); font-size: 15px; } .all { margin-left: auto; }
.row { display: grid; grid-template-columns: minmax(0, 1fr) auto minmax(0, 330px); gap: 8px 20px; align-items: center; padding: 11px 14px; background: var(--panel); border-bottom: 1px solid rgba(233, 201, 138, .12); transition: background-color 200ms; }
.row p { margin: 1px 0 0; color: var(--muted); font-size: 14px; }
.row.on { background: #1b2b54; box-shadow: inset 3px 0 var(--cyan); }
.badge { margin-left: 9px; padding: 1px 8px; border-radius: 9px; background: var(--good); color: var(--night); font-size: 13px; }
body.fresh .row:not(.new), body.fresh section:not(:has(.new)) { display: none; }
#fresh[aria-pressed=true] { color: var(--night); background: var(--good); border-color: var(--good); }
.takes { display: flex; gap: 6px; }
.take { min-width: 38px; }
.take.on { color: var(--night); background: var(--cyan); border-color: var(--cyan); transform: scale(1.08); }
.judge { display: flex; gap: 6px; }
.judge input { flex: 1; min-width: 60px; font: inherit; font-size: 15px; color: var(--text); background: var(--night); border: 1px solid #3a4770; border-radius: 5px; padding: 5px 9px; }
.good[aria-pressed=true] { color: var(--night); background: var(--good); border-color: var(--good); }
.redo[aria-pressed=true] { color: var(--night); background: var(--warn); border-color: var(--warn); }
#text { width: 100%; height: 160px; margin-top: 10px; background: var(--night); color: var(--text); border: 1px solid var(--edge); }
@media (max-width: 800px) { .row { grid-template-columns: 1fr; } .bar { position: static; } }
@media (prefers-reduced-motion: reduce) { * { transition: none !important; } .take.on, button:active { transform: none; } }
</style></head><body>
<div class="bar"><div><div class="controls"><h1>Stellar Divide sounds</h1>
<button id="fresh" aria-pressed="false">Only new (%NEW%)</button><button id="everything">Play everything</button><button id="stop">Stop</button>
<label>Volume <input id="volume" type="range" min="0" max="100" value="45"></label>
<button id="copy">Copy feedback</button></div>
<nav>%LINKS%</nav><div id="now" aria-live="polite"></div></div></div>
<main><p class="about">%COUNT% sounds in %FILES% files. Numbered buttons are versions of the same sound; the game picks one at random. "Walking" plays a war machine on the move: it sets off, walks and stops. The new workers have one too. Loudness between sounds is as in the game, before distance. Sounds on this page are compressed copies, so the game's own files are slightly cleaner. The answers of the troops are missing here: spoken voices are being made for them. Choices and notes stay in this browser. Press Copy feedback when you are done and paste the result in the chat.</p>
<textarea id="text" hidden aria-label="Feedback to copy"></textarea>%BODY%</main>
<script>
const AUDIO = %AUDIO%;
const KEY = "stellar-divide-sounds";
const $ = (s, from = document) => from.querySelector(s), all = (s, from = document) => [...from.querySelectorAll(s)];
let kept = {}, air, master, playing, queue = [], turn = 0;
try { kept = JSON.parse(localStorage.getItem(KEY)) || {}; } catch (e) {}
const keep = () => { try { localStorage.setItem(KEY, JSON.stringify(kept)); } catch (e) {} };
const level = () => ($("#volume").value / 100) ** 2;
function ready() {
	if (!air) { air = new AudioContext(); master = air.createGain(); master.gain.value = level(); master.connect(air.destination); }
	return air.resume();
}
function hush() {
	turn++;
	if (playing) { playing.onended = null; try { playing.stop(); } catch (e) {} playing = null; }
	all(".on").forEach(e => e.classList.remove("on"));
	$("#now").textContent = "";
}
async function play(button, then) {
	hush();
	const mine = turn, row = button.closest(".row");
	button.classList.add("on"); row.classList.add("on");
	$("#now").textContent = "Playing: " + $("h3", row).firstChild.textContent + " (" + button.dataset.file + ")";
	await ready();
	const bytes = Uint8Array.from(atob(AUDIO[button.dataset.file]), c => c.charCodeAt(0));
	const sound = await air.decodeAudioData(bytes.buffer);
	if (mine !== turn) return;
	playing = air.createBufferSource();
	playing.buffer = sound;
	const gain = air.createGain();
	gain.gain.value = 10 ** (button.dataset.db / 20);
	playing.connect(gain).connect(master);
	playing.onended = () => { hush(); if (then) then(); };
	playing.start();
}
function next() {
	const button = queue.shift();
	if (!button) return;
	const row = button.closest(".row"), box = row.getBoundingClientRect();
	if (box.top < 170 || box.bottom > innerHeight - 40) row.scrollIntoView({ block: "center", behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
	const mine = turn + 1;
	play(button, () => setTimeout(() => { if (turn === mine + 1) next(); }, 280));
}
function run(buttons) { hush(); queue = buttons.filter(b => b.offsetParent); next(); }
const onlyNew = on => { document.body.classList.toggle("fresh", on); $("#fresh").setAttribute("aria-pressed", on); };
$("#fresh").hidden = !$(".new");
$("#fresh").onclick = () => onlyNew(!document.body.classList.contains("fresh"));
onlyNew(!!$(".new"));
all(".take").forEach(b => b.onclick = () => { queue = []; b.classList.contains("on") ? hush() : play(b); });
all(".all").forEach(b => b.onclick = () => run(all("#" + b.dataset.group + " .take")));
$("#everything").onclick = () => run(all(".take"));
$("#stop").onclick = () => { queue = []; hush(); };
$("#volume").oninput = () => { if (master) master.gain.value = level(); };
all(".row").forEach(row => {
	const id = row.dataset.id, good = $(".good", row), redo = $(".redo", row), note = $("input", row);
	const show = () => { const k = kept[id] || {}; good.setAttribute("aria-pressed", k.say === "Good"); redo.setAttribute("aria-pressed", k.say === "Redo"); };
	const say = word => { const k = kept[id] || (kept[id] = {}); k.say = k.say === word ? "" : word; keep(); show(); };
	good.onclick = () => say("Good"); redo.onclick = () => say("Redo");
	note.value = (kept[id] || {}).note || "";
	note.oninput = () => { (kept[id] || (kept[id] = {})).note = note.value; keep(); };
	show();
});
$("#copy").onclick = async () => {
	const lines = all(".row").map(row => [row, kept[row.dataset.id] || {}]).filter(([, k]) => k.say || k.note)
		.map(([row, k]) => row.dataset.files + ": " + (k.say || "Note") + (k.note ? " - " + k.note : ""));
	const text = lines.length ? "Sound feedback\\n" + lines.join("\\n") : "";
	const box = $("#text"), button = $("#copy");
	if (!text) { button.textContent = "Nothing marked yet"; setTimeout(() => button.textContent = "Copy feedback", 1800); return; }
	box.hidden = false; box.value = text;
	try { await navigator.clipboard.writeText(text); } catch (e) { box.select(); document.execCommand("copy"); }
	button.textContent = "Copied"; setTimeout(() => button.textContent = "Copy feedback", 1800);
};
</script></body></html>
"""

if __name__ == "__main__":
    main()
