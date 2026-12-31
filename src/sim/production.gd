class_name Production
extends RefCounted
## Training units and researching upgrades.

const QUEUE_LIMIT := 5
## However many supply buildings there are.
const ARMY_CAP := 80
const WORKER_CAP := 16
## Everyone gets to see a building at work for at least this long, even when training takes no time.
const SHOWN_SECONDS := 2.0


static func step(sim: Sim) -> void:
	var hurry := _hurry(sim)
	for building in sim.structures.duplicate():
		var busy: bool = not building.queue.is_empty() and building.connected
		if busy and not building.working:
			building.busy_left = SHOWN_SECONDS
		building.busy_left = maxf(0.0, building.busy_left - Sim.DT)
		building.working = busy or building.busy_left > 0.0
		if not busy:
			continue
		var job: Dictionary = building.queue[0]
		job.left = maxf(0.0, job.left - Sim.DT * hurry[building.side])
		if job.left > 0.0001:
			continue
		if job.upgrade:
			sim.sides[building.side].upgrades[job.def] = true
		elif not _deliver(sim, building, job.def):
			continue
		building.queue.pop_front()


## How fast each side works. One building that speeds things up is enough; more add nothing.
static func _hurry(sim: Sim) -> Array[float]:
	var speeds: Array[float] = []
	for side in sim.sides:
		speeds.append(1.0)
	for e in sim.structures:
		if e.def.has("speeds") and e.finished and e.connected:
			speeds[e.side] = 1.0 + e.def.speeds
	return speeds


## Puts a finished unit beside its building. Returns false if there is no room.
static func _deliver(sim: Sim, building: Entity, def_id: StringName) -> bool:
	var toward := building.rally if building.rally != Vector2.INF else building.pos + Vector2(0, 5)
	var size := int(building.def.size)
	var corner := NavGrid.corner(building.pos, size)
	var best := Vector2.INF
	for y in range(-1, size + 1):
		for x in range(-1, size + 1):
			var spot := Vector2(corner + Vector2i(x, y)) + Vector2(0.5, 0.5)
			if sim.nav.is_walkable(spot) and (best == Vector2.INF
					or spot.distance_squared_to(toward) < best.distance_squared_to(toward)):
				best = spot
	if best == Vector2.INF:
		return false
	var unit := sim.spawn(def_id, building.side, best)
	sim.sides[building.side].tally.trained += 1.0
	if unit.def.race == "orc":
		Drops.launch(unit)
	if unit.def["class"] == "worker":
		var from := building.rally if building.rally != Vector2.INF else building.pos
		var deposit := Mining.nearest_deposit(sim, building.side, from, 2.0 if building.rally != Vector2.INF else Mining.SEARCH)
		if deposit != null:
			Mining.send(sim, unit, deposit)
			return true
	if building.rally != Vector2.INF:
		unit.order = {type = &"move", pos = building.rally}
		Movement.send(unit, building.rally)
	return true


static func can_train(sim: Sim, building: Entity, def_id: StringName) -> String:
	var side := sim.sides[building.side]
	var def := sim.defs.unit(def_id)
	if def.is_empty() or StringName(def.from) != building.def_id:
		return "That can't be trained here."
	if not building.finished:
		return "That building isn't finished."
	var missing := sim.missing_need(side.id, def.needs)
	if missing != "":
		return missing
	if building.queue.size() >= QUEUE_LIMIT:
		return "The queue is full."
	var is_worker: bool = def.pop == 0
	if is_worker and side.count_units(sim, true) >= WORKER_CAP:
		return "You have the most workers allowed."
	if not is_worker and side.no_room(sim, int(def.pop)) != "":
		return side.no_room(sim, int(def.pop))
	return side.cant_pay(def)


static func can_research(sim: Sim, building: Entity, upgrade_id: StringName) -> String:
	var side := sim.sides[building.side]
	var def := sim.defs.upgrade(upgrade_id)
	if def.is_empty() or def.race != String(side.race) or building.def.get("role") != def.get("at", "upgrade"):
		return "That can't be researched here."
	if not building.finished:
		return "That building isn't finished."
	if side.upgrades.has(upgrade_id):
		return "You already have that."
	for need: String in def.needs:
		if not side.upgrades.has(StringName(need)):
			return "Needs %s first." % sim.defs.upgrade(need).name
	if not building.queue.is_empty():
		return "Already researching."
	for e in sim.structures:
		if e.side == side.id and e.queue.any(func(job: Dictionary) -> bool: return job.def == upgrade_id):
			return "Already researching."
	return side.cant_pay(def)


static func enqueue(sim: Sim, building: Entity, def_id: StringName, def: Dictionary, is_upgrade: bool) -> void:
	sim.sides[building.side].pay(def)
	building.queue.append({def = def_id, left = float(def.time), upgrade = is_upgrade})


static func cancel(sim: Sim, building: Entity, index: int) -> void:
	var job: Dictionary = building.queue.pop_at(index)
	var def := sim.defs.upgrade(job.def) if job.upgrade else sim.defs.unit(job.def)
	sim.sides[building.side].get_back(def)
