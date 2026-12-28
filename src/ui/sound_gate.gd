class_name SoundGate
extends RefCounted
## Decides which sounds get one of the few voices, so a huge fight stays clear and cheap.
## Each voice holds what it plays; a more important or louder sound can take over the least important one.

const SILENT := -80.0
## How far from the middle of the view something can be heard, in metres, at the starting zoom.
const REACH := 46.0


class Voice:
	var sound: StringName
	var rank := 0
	var level := 0.0
	var ends := -1.0


var _voices: Array[Voice] = []
## When each sound was last let through.
var _last: Dictionary[StringName, float] = {}


func _init(voices: int) -> void:
	for i in voices:
		_voices.append(Voice.new())


## Asks to play a sound of some length now. Returns the voice to use, or -1 to stay quiet.
func ask(id: StringName, entry: Dictionary, level: float, now: float, seconds: float) -> int:
	if now - _last.get(id, -INF) < entry.gap:
		return -1
	var same := 0
	var best := -1
	for i in _voices.size():
		var voice := _voices[i]
		if voice.ends <= now:
			if best < 0 or _voices[best].ends > now:
				best = i
			continue
		if voice.sound == id:
			same += 1
			if same >= entry.most:
				return -1
		if best < 0 or (_voices[best].ends > now and _less(voice, _voices[best])):
			best = i
	var chosen := _voices[best]
	if chosen.ends > now and (chosen.rank > entry.rank or (chosen.rank == int(entry.rank) and chosen.level >= level)):
		return -1
	chosen.sound = id
	chosen.rank = int(entry.rank)
	chosen.level = level
	chosen.ends = now + seconds
	_last[id] = now
	return best


## How many voices are playing.
func busy(now: float) -> int:
	return _voices.filter(func(voice: Voice) -> bool: return voice.ends > now).size()


static func _less(a: Voice, b: Voice) -> bool:
	return a.level < b.level if a.rank == b.rank else a.rank < b.rank


## How much quieter something is, in decibels, by its distance from where the camera looks and by how
## far out the camera is (1 is where it starts).
static func fade(distance: float, zoom: float) -> float:
	var share := distance / (REACH * maxf(zoom, 0.7))
	if share >= 1.0:
		return SILENT
	return -26.0 * share * sqrt(share) + clampf(-7.0 * log(zoom) / log(2.0), -8.0, 3.0)
