class_name MatchHost
extends RefCounted
## Runs the simulation in real time and tells each player what they are allowed to know.

## Channels: positions (bytes), event, own and fog (dictionaries).
signal outgoing(side_id: int, channel: StringName, payload: Variant)

const MOST_STEPS := 5
const POSITION_STEPS := 2
const OWN_STEPS := 4
const FOG_STEPS := 8
## How often players hear how much is left of the deposits they see.
const STOCK_STEPS := 20

var sim: Sim
## The computers playing, by side. Nothing is sent for their sides.
var _computers: Dictionary[int, Computer] = {}
var _behind := 0.0
## For each side: what it can see now and which `arrivals` it was told of, and where the buildings it remembers stand.
var _seen: Array[Dictionary] = []
var _remembered: Array[Dictionary] = []
## How much each side knows to be left of the deposits, by id. Whatever isn't in here is full.
var _told_left: Array[Dictionary] = []
var _told_stock: Array[Dictionary] = []
var _told_defeated: Dictionary[int, bool] = {}
var _told_end := false
## In a sandbox, one person plays all of `sim.hands`: the side that hears the news for them, and the one being played now.
var _seat := -1
var _played := -1


func _init(sim_: Sim) -> void:
	sim = sim_
	for side in sim.sides:
		_seen.append({})
		_remembered.append({})
		_told_left.append({})
		_told_stock.append({})


func advance(delta: float) -> void:
	_behind = minf(_behind + delta, MOST_STEPS * Sim.DT)
	while _behind >= Sim.DT - 0.00001:
		_behind -= Sim.DT
		sim.step()
		for side_id in _computers:
			_computers[side_id].step()
		_report()


## Lets a computer play a side from now on, as well as `level` says. `replaces_player` tells everyone that someone has left.
func take_over(side_id: int, replaces_player := false, level: StringName = &"hard") -> void:
	_computers[side_id] = Computer.new(sim, side_id, level)
	if replaces_player and sim.sides[side_id].alive:
		_tell_all({type = &"taken_over", side = side_id})


## Lets one person play several sides by turns. Everything about them is told to `seat`.
func play_all(sides: Array[int], seat: int) -> void:
	sim.hands = sides
	_seat = seat
	_played = seat


## Changes which of those sides is being played.
func play_as(side_id: int) -> void:
	if sim.hands.has(side_id):
		_played = side_id
		outgoing.emit(_seat, &"own", _own(sim.sides[side_id]))


## Who hears the news about a side.
func _listener(side_id: int) -> int:
	return _seat if sim.hands.has(side_id) else side_id


func _played_by(side: Side) -> Side:
	return sim.sides[_played] if side.id == _seat else side


## Whether only one person is playing, with or without computers.
func alone() -> bool:
	return _people().size() == 1


func submit(side_id: int, order: Dictionary) -> String:
	sim.practice = alone()
	var refused := sim.issue(side_id, order)
	if refused == "" and order.get("type") == &"help":
		for other in sim.hands:
			sim.issue(other, order)
	if refused != "":
		outgoing.emit(_listener(side_id), &"event", {type = &"rejected", reason = refused})
	elif alone():
		# The menu changes things while the match is paused, when no other news comes.
		outgoing.emit(_listener(side_id), &"own", _own(_played_by(sim.sides[_listener(side_id)])))
	return refused


func _report() -> void:
	if _told_end:
		return
	if sim.tick % POSITION_STEPS == 0 or sim.winner_team != -1:
		_send_positions()
	for gain in sim.gains:
		if not _computers.has(gain.side):
			outgoing.emit(_listener(gain.side), &"event", {type = &"gained", id = gain.id, pos = gain.pos, amount = gain.amount, core = gain.core})
	for side in _people():
		if (sim.tick + side.id) % OWN_STEPS == 0:
			outgoing.emit(side.id, &"own", _own(_played_by(side)))
		if (sim.tick + side.id) % FOG_STEPS == 0:
			outgoing.emit(side.id, &"fog", _fog(side))
	for side in sim.sides:
		if not side.alive and not _told_defeated.has(side.id):
			_told_defeated[side.id] = true
			_tell_all({type = &"defeated", side = side.id})
	if sim.winner_team != -1:
		_told_end = true
		for side in _people():
			outgoing.emit(side.id, &"own", _own(side))
		_tell_all({type = &"ended", team = sim.winner_team})


func _people() -> Array[Side]:
	return sim.sides.filter(func(side: Side) -> bool: return not _computers.has(side.id) and _listener(side.id) == side.id)


func _tell_all(event: Dictionary) -> void:
	for side in _people():
		outgoing.emit(side.id, &"event", event)


func _send_positions() -> void:
	var packed: Dictionary[int, PackedByteArray] = {}
	for side in _people():
		var list: Array[PackedByteArray] = []
		var now := {}
		for e: Entity in sim.entities.values():
			if not sim.can_see(side.id, e):
				continue
			now[e.id] = e.arrivals
			if _seen[side.id].get(e.id, -1) != e.arrivals:
				_remembered[side.id].erase(e.id)
				outgoing.emit(side.id, &"event", {type = &"show", id = e.id, def = e.def_id, side = e.side,
						pos = e.pos, finished = e.finished, airborne = e.airborne,
						fresh = e.arrivals > 0 or sim.tick - e.born <= POSITION_STEPS * 2})
			if e.kind == Entity.Kind.DEPOSIT:
				_tell_left(side.id, e)
				continue
			if not packed.has(e.id):
				packed[e.id] = Snapshot.pack(e, sim.map.size)
			list.append(packed[e.id])
		_report_lost(side.id, now)
		_seen[side.id] = now
		for packet in Snapshot.bundle(sim.tick, list):
			outgoing.emit(side.id, &"positions", packet)
	for list: Array[Entity] in [sim.units, sim.structures]:
		for e in list:
			e.fired = false


## Everyone knows where the deposits are, but only who is there sees how much has been taken.
func _tell_left(side_id: int, deposit: Entity) -> void:
	var left := Defs.look_left(deposit.stock / deposit.def.stock)
	var stock := ceili(deposit.stock)
	var news: bool = left != _told_left[side_id].get(deposit.id, Defs.FULL) \
			or (stock != _told_stock[side_id].get(deposit.id, int(deposit.def.stock)) and sim.tick % STOCK_STEPS == 0)
	if news and sim.is_visible(side_id, deposit.pos):
		_told_left[side_id][deposit.id] = left
		_told_stock[side_id][deposit.id] = stock
		outgoing.emit(side_id, &"event", {type = &"left", id = deposit.id, left = left, stock = stock})


## Tells a side about things that have left its sight, died in view, or turned out to be gone.
func _report_lost(side_id: int, now: Dictionary) -> void:
	for id: int in _seen[side_id]:
		if now.has(id):
			continue
		var type := &"hide"
		if not sim.entities.has(id):
			type = &"died"
		elif sim.entities[id].kind == Entity.Kind.BUILDING:
			type = &"remember"
			_remembered[side_id][id] = sim.entities[id].pos
		outgoing.emit(side_id, &"event", {type = type, id = id})
	for id: int in _remembered[side_id].keys():
		if not sim.entities.has(id) and sim.is_visible(side_id, _remembered[side_id][id]):
			_remembered[side_id].erase(id)
			outgoing.emit(side_id, &"event", {type = &"hide", id = id})


func _own(side: Side) -> Dictionary:
	var buildings := {}
	for e in sim.structures:
		if e.side == side.id and e.kind == Entity.Kind.BUILDING:
			buildings[e.id] = {queue = e.queue.duplicate(true), rally = e.rally, progress = e.progress}
	return {
		ore = side.ore,
		corepower = side.corepower,
		army = side.population(sim),
		supply = side.supply(sim),
		workers = side.count_units(sim, true),
		forged = side.forged,
		upgrades = side.upgrades.keys(),
		buildings = buildings,
		drop_wait = side.drop_wait,
		practice = alone(),
		helps = side.helps.keys(),
		idle = sim.units.filter(func(e: Entity) -> bool:
			return e.side == side.id and e.def["class"] == "worker" and e.order.is_empty()).map(func(e: Entity) -> int: return e.id),
		scores = sim.sides.map(_score_for.bind(side)),
		no_hall = not sim.has_town_hall(side.id),
	}


## What a player may know of a side's score: enemies' stay secret until it can't matter any more.
func _score_for(of: Side, side: Side) -> Dictionary:
	return of.tally.duplicate() if of.team == side.team or (sim.hands.has(of.id) and sim.hands.has(side.id)) or sim.winner_team != -1 or sim.sees_all(side.id) else {}


func _fog(side: Side) -> Dictionary:
	if sim.sees_all(side.id):
		return {all = true}
	var visible := _together(sim.vision.visible, side)
	return {
		size = visible.size(),
		visible = visible.compress(FileAccess.COMPRESSION_DEFLATE),
		explored = _together(sim.vision.explored, side).compress(FileAccess.COMPRESSION_DEFLATE),
	}


## What a side knows of the map, with that of the others the same person plays.
func _together(known: Dictionary[int, PackedByteArray], side: Side) -> PackedByteArray:
	if not sim.hands.has(side.id):
		return known[side.team]
	var all := known[side.team].duplicate()
	for other in sim.hands:
		if other != side.id:
			var more := known[sim.sides[other].team]
			for i in all.size():
				all[i] |= more[i]
	return all
