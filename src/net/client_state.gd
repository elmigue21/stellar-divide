class_name ClientState
extends RefCounted
## Everything one player has been told about the match. The screen draws only from this.

signal shown(id: int)
signal gone(id: int, died: bool)
signal fired(id: int)
## Less is left of a deposit than it looked like.
signal mined(id: int)
## Ore or Corepower came in at one of this player's buildings.
signal gained(id: int, pos: Vector2, amount: int, core: bool)
signal refused(reason: String)
signal side_defeated(side: int)
## A player left and a computer plays on for them.
signal side_taken_over(side: int)
signal ended(team: int)
signal own_changed
signal fog_changed

## How far behind the newest update things are drawn, so motion stays smooth.
const DELAY := 0.15
const MOST_SAMPLES := 5


class Seen:
	var id: int
	var def_id: StringName
	var side: int
	var pos: Vector2
	## Shares of the maximum, 0 to 1.
	var hp := 1.0
	var shield := 0.0
	var facing := 0.0
	var finished := true
	var remembered := false
	## Just made or just arrived, rather than coming into view.
	var fresh := false
	## When it came into view, on the `now` clock.
	var shown_at := 0.0
	var connected := true
	var anchored := false
	var airborne := false
	var changing := false
	var carrying := false
	var working := false
	var roots := 0
	## For deposits: how full it looks, as in Defs.look_left.
	var left := Defs.FULL
	## For deposits: how much there is, as far as this player has seen.
	var stock := 0
	var tick := -1
	## Recent [time, position] pairs, oldest first.
	var samples: Array[Array] = []


var map_size: int
## The screen's clock, in seconds. Whoever drives the screen moves it forward.
var now := 0.0
var entities: Dictionary[int, Seen] = {}
## This player's private numbers: ore, army, workers, upgrades, buildings, no_hall.
var own: Dictionary = {}
var visible := PackedByteArray()
var explored := PackedByteArray()
var sees_all := false
var defeated: Dictionary[int, bool] = {}
var taken_over: Dictionary[int, bool] = {}
var winner_team := -1


func _init(map_size_: int) -> void:
	map_size = map_size_


func apply(channel: StringName, payload: Variant) -> void:
	match channel:
		&"positions":
			_apply_positions(payload)
		&"event":
			_apply_event(payload)
		&"own":
			own = payload
			own_changed.emit()
		&"fog":
			sees_all = payload.get("all", false)
			if not sees_all:
				visible = payload.visible.decompress(payload.size, FileAccess.COMPRESSION_DEFLATE)
				explored = payload.explored.decompress(payload.size, FileAccess.COMPRESSION_DEFLATE)
			fog_changed.emit()


func _apply_positions(bytes: PackedByteArray) -> void:
	var update := Snapshot.decode(bytes, map_size)
	for entry: Dictionary in update.entries:
		var e: Seen = entities.get(entry.id)
		if e == null or e.remembered or update.tick <= e.tick:
			continue
		e.tick = update.tick
		e.pos = entry.pos
		e.hp = entry.hp
		e.shield = entry.shield
		e.facing = entry.facing
		e.finished = entry.finished
		e.connected = entry.connected
		e.anchored = entry.anchored
		e.airborne = entry.airborne
		e.changing = entry.changing
		e.carrying = entry.carrying
		e.working = entry.working
		e.roots = entry.roots
		e.samples.append([now, entry.pos])
		if e.samples.size() > MOST_SAMPLES:
			e.samples.pop_front()
		if entry.fired:
			fired.emit(e.id)


func _apply_event(event: Dictionary) -> void:
	match event.type:
		&"show":
			var e := Seen.new()
			e.id = event.id
			e.def_id = event.def
			e.side = event.side
			e.pos = event.pos
			e.finished = event.finished
			e.shown_at = now
			e.fresh = event.get("fresh", false)
			e.airborne = event.get("airborne", false)
			e.samples = [[now, event.pos]]
			e.stock = int(Defs.DEPOSITS.get(e.def_id, {}).get("stock", 0))
			entities[e.id] = e
			shown.emit(e.id)
		&"left":
			if entities.has(event.id):
				entities[event.id].stock = event.stock
				if entities[event.id].left != event.left:
					entities[event.id].left = event.left
					mined.emit(event.id)
		&"gained":
			gained.emit(event.id, event.pos, event.amount, event.core)
		&"remember":
			if entities.has(event.id):
				entities[event.id].remembered = true
		&"hide", &"died":
			if entities.has(event.id):
				gone.emit(event.id, event.type == &"died")
				entities.erase(event.id)
		&"rejected":
			refused.emit(event.reason)
		&"defeated":
			defeated[event.side] = true
			side_defeated.emit(event.side)
		&"taken_over":
			taken_over[event.side] = true
			side_taken_over.emit(event.side)
		&"ended":
			winner_team = event.team
			ended.emit(event.team)


## Where to draw something at a moment on the `now` clock.
func position_at(id: int, time: float) -> Vector2:
	var samples := entities[id].samples
	var moment := time - DELAY
	for i in range(samples.size() - 1, -1, -1):
		if samples[i][0] <= moment:
			if i == samples.size() - 1:
				return samples[i][1]
			var share: float = (moment - samples[i][0]) / maxf(samples[i + 1][0] - samples[i][0], 0.001)
			return samples[i][1].lerp(samples[i + 1][1], share)
	return samples[0][1]


## 0 unexplored, 1 explored, 2 visible.
func fog_level(pos: Vector2) -> int:
	if sees_all:
		return 2
	var width := ceili(map_size / Vision.CELL)
	if visible.size() != width * width:
		return 0
	var cell := Vector2i((pos / Vision.CELL).floor()).clamp(Vector2i.ZERO, Vector2i.ONE * (width - 1))
	var index := cell.y * width + cell.x
	return 2 if visible[index] else int(explored[index])
