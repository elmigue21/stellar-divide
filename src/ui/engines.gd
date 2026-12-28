class_name Engines
extends Node
## The machine inside every walking mech. It revs up as the mech starts, runs while it walks and winds
## down as it stops. Only the few that are heard best get a player, and the more run, the quieter each is.

const PLAYERS := 6
## Seconds a player takes to come in or to make way for another mech.
const SWITCH_SECONDS := 0.2
## How much louder another mech must be to take a player over, in decibels, so that they don't keep swapping.
const LOYALTY := 4.0


class Machine:
	var sound: StringName
	var entry: Dictionary
	var at := Vector2.ZERO
	## How fast its mech goes, as a share of its full speed, and how far the engine has got: 0 is off, 1 is full.
	var asked := 0.0
	var revs := 0.0
	## No two sound exactly alike.
	var tune := randf_range(0.97, 1.03)
	var level := 0.0


class Slot:
	var player := AudioStreamPlayer3D.new()
	var id := -1
	var gain := 0.0


## An engine has come on, for tests.
signal started(sound: StringName)

var _book: SoundBook
var _machines: Dictionary[int, Machine] = {}
var _slots: Array[Slot] = []
var _crowd := 1.0


func _init(book: SoundBook) -> void:
	_book = book
	for i in PLAYERS:
		var slot := Slot.new()
		# As in Sound, loudness by distance is worked out here.
		slot.player.attenuation_model = AudioStreamPlayer3D.ATTENUATION_DISABLED
		slot.player.attenuation_filter_cutoff_hz = 20500.0
		slot.player.panning_strength = 0.8
		add_child(slot.player)
		_slots.append(slot)


## Tells how fast a mech goes right now, as a share of its full speed.
func drive(id: int, sound: StringName, at: Vector2, share: float) -> void:
	if not _machines.has(id):
		if share < 0.05:
			return
		var fresh := Machine.new()
		fresh.sound = sound
		fresh.entry = _book.entry(sound)
		_machines[id] = fresh
	_machines[id].at = at
	_machines[id].asked = clampf(share, 0.0, 1.0)


## The mech is gone. Its engine winds down where it was.
func stop(id: int) -> void:
	if _machines.has(id):
		_machines[id].asked = 0.0


## Moves every engine along by one frame. `focus` and `zoom` say where the camera looks from.
func run(delta: float, focus: Vector2, zoom: float) -> void:
	for id: int in _machines.keys():
		var machine := _machines[id]
		var seconds: float = machine.entry.up if machine.asked > machine.revs else machine.entry.down
		machine.revs = move_toward(machine.revs, machine.asked, delta / seconds)
		if machine.revs <= 0.0 and machine.asked < 0.05:
			_machines.erase(id)
			continue
		machine.level = SoundGate.fade(focus.distance_to(machine.at), zoom) + linear_to_db(maxf(machine.revs, 0.001) ** 0.7)
	var chosen := _loudest()
	for slot in _slots:
		_play(slot, chosen, delta)
	_crowd = lerpf(_crowd, maxf(1.0, chosen.size()), 1.0 - exp(-delta * 4.0))


## The player a mech's engine sounds from, or null.
func playing(id: int) -> AudioStreamPlayer3D:
	for slot in _slots:
		if slot.id == id:
			return slot.player
	return null


## The mechs that are heard: the loudest ones, and only so many of a kind.
func _loudest() -> Array[int]:
	var bids: Array[Array] = []
	for id in _machines:
		if _machines[id].level > SoundGate.SILENT + 1.0:
			bids.append([_machines[id].level + (LOYALTY if playing(id) != null else 0.0), id])
	bids.sort_custom(func(a: Array, b: Array) -> bool: return a[0] > b[0])
	var chosen: Array[int] = []
	var same: Dictionary[StringName, int] = {}
	for bid in bids:
		var sound := _machines[bid[1]].sound
		if same.get(sound, 0) < _machines[bid[1]].entry.most:
			same[sound] = same.get(sound, 0) + 1
			chosen.append(bid[1])
			if chosen.size() == PLAYERS:
				break
	return chosen


func _play(slot: Slot, chosen: Array[int], delta: float) -> void:
	var stays := chosen.has(slot.id)
	slot.gain = move_toward(slot.gain, 1.0 if stays else 0.0, delta / SWITCH_SECONDS)
	if not stays and (slot.gain <= 0.0 or not _machines.has(slot.id)):
		slot.player.stop()
		slot.id = -1
		slot.gain = 0.0
		for id in chosen:
			if playing(id) == null:
				_start(slot, id)
				break
	if slot.id < 0:
		return
	var machine := _machines[slot.id]
	slot.player.position = Vector3(machine.at.x, 0.5, machine.at.y)
	slot.player.pitch_scale = lerpf(machine.entry.low, 1.0, machine.revs) * machine.tune
	slot.player.volume_db = machine.level + machine.entry.get("db", 0.0) + linear_to_db(maxf(slot.gain, 0.001)) \
			- 8.0 * log(_crowd) / log(10.0)


func _start(slot: Slot, id: int) -> void:
	slot.id = id
	var machine := _machines[id]
	slot.player.stream = looped(_book.files(machine.sound)[0])
	slot.player.bus = machine.entry.bus
	if slot.player.is_inside_tree():
		# Somewhere in the middle, so that two alike don't run in step.
		slot.player.play(randf() * slot.player.stream.get_length())
	started.emit(machine.sound)


static func looped(path: String) -> AudioStreamWAV:
	var stream: AudioStreamWAV = load(path)
	stream.loop_mode = AudioStreamWAV.LOOP_FORWARD
	stream.loop_end = roundi(stream.get_length() * stream.mix_rate)
	return stream
