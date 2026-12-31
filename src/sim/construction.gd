class_name Construction
extends RefCounted
## Income, placing buildings, and raising them.

const BASE_INCOME := 1.0
const REFINERY_INCOME := 5.0
const CORE_INCOME := 2.5
const DEVOUR_SPEED := 1.5
const CONQUER_BONUS := 0.1
const CONQUER_LIMIT := 0.5
const MOST_WORKERS := 5
const START_HEALTH := 0.1
const WORK_REACH := 1.2
## Dwarves stand back and haul on a rope.
const HAUL_REACH := 3.5
const HAUL_ROOM := 2.2
const CANCEL_REFUND := 0.75


static func step(sim: Sim) -> void:
	_pay_income(sim)
	var crews: Dictionary[int, int] = {}
	for e in sim.units:
		if e.order.get("type") == &"build":
			_tend(sim, e, crews)
	for site in sim.structures.duplicate():
		if site.kind == Entity.Kind.BUILDING and not site.finished:
			_raise(sim, site, maxi(crews.get(site.id, 0), 1 if site.self_building else 0))


static func _pay_income(sim: Sim) -> void:
	var working: Array[int] = []
	var mined: Array[float] = []
	var drawn: Array[float] = []
	working.resize(sim.sides.size())
	mined.resize(sim.sides.size())
	drawn.resize(sim.sides.size())
	for e in sim.structures:
		if e.kind != Entity.Kind.BUILDING or not e.finished or not e.connected or not e.def.role in ["resource", "core"]:
			continue
		var deposit: Entity = sim.entities.get(e.deposit_id)
		if deposit == null or deposit.stock <= 0.0:
			continue
		var speed := DEVOUR_SPEED if sim.sides[e.side].race == &"dwarf" else 1.0
		var amount := minf((REFINERY_INCOME if e.def.role == "resource" else CORE_INCOME) * deposit.def.rich * speed * Sim.DT, deposit.stock)
		deposit.stock -= amount
		if deposit.stock < 0.0001:
			deposit.stock = 0.0
		working[e.side] += 1
		(mined if e.def.role == "resource" else drawn)[e.side] += amount
	for side in sim.sides:
		if side.alive:
			var bonus := 0.0
			if side.race == &"human":
				bonus = clampf(CONQUER_BONUS * (working[side.id] - 1), 0.0, CONQUER_LIMIT)
			var gained := BASE_INCOME * Sim.DT + mined[side.id] * (1.0 + bonus)
			side.corepower += drawn[side.id] * (1.0 + bonus)
			side.ore += gained
			side.tally.mined += gained
			side.forged += mined[side.id] + drawn[side.id]


## Counts a worker towards its site if it is close enough, else keeps it walking there.
static func _tend(sim: Sim, worker: Entity, crews: Dictionary[int, int]) -> void:
	var site: Entity = sim.entities.get(worker.order.target)
	if site == null or site.finished:
		_next_site(sim, worker)
	elif worker.gap_to(site) <= WORK_REACH and worker.def.race == "elf":
		# Planted. The vine does the rest.
		site.self_building = true
		_next_site(sim, worker)
	elif worker.gap_to(site) <= (HAUL_REACH if worker.def.race == "dwarf" else WORK_REACH):
		if worker.def.race == "dwarf" and _backs_off(sim, worker, site):
			crews[site.id] = crews.get(site.id, 0) + 1
			return
		worker.halt()
		worker.working = true
		worker.facing = (site.pos - worker.pos).angle()
		crews[site.id] = crews.get(site.id, 0) + 1
	elif worker.path.is_empty():
		Movement.send(worker, site.pos)


## Goes on to the next site it was given, or back to what it did before.
static func _next_site(sim: Sim, worker: Entity) -> void:
	var later: Array = worker.order.get("later", [])
	while not later.is_empty():
		var id: int = later.pop_front()
		if sim.entities.has(id) and not sim.entities[id].finished and not sim.entities[id].self_building:
			worker.go_idle()
			worker.order = {type = &"build", target = id, later = later}
			return
	Mining.resume(sim, worker)


## Sends a dwarf who stands too close back a few steps, once. Returns whether it is still going.
static func _backs_off(sim: Sim, worker: Entity, site: Entity) -> bool:
	if not worker.order.has("backed"):
		worker.order.backed = true
		worker.halt()
		var spot := worker.pos + site.pos.direction_to(worker.pos) * (HAUL_ROOM + 0.3 - worker.gap_to(site))
		if worker.gap_to(site) < HAUL_ROOM and sim.nav.is_walkable(spot):
			Movement.send(worker, spot)
	return not worker.path.is_empty() and worker.gap_to(site) < HAUL_ROOM


static func _raise(sim: Sim, site: Entity, crew: int) -> void:
	if crew == 0:
		return
	# Only humans build faster together.
	var rate := 1.0 + 0.5 * (mini(crew, MOST_WORKERS) - 1) if site.def.race == "human" else 1.0
	var gain := minf(rate * Sim.DT / site.def.time, 1.0 - site.progress)
	site.progress += gain
	site.hp = minf(site.hp + gain * (1.0 - START_HEALTH) * site.max_hp, site.max_hp)
	if site.progress >= 0.99999:
		site.progress = 1.0
		site.finished = true
		sim.sides[site.side].tally.built += 1.0


## Why this can't be built here, or "" if it can.
static func can_place(sim: Sim, side_id: int, def_id: StringName, pos: Vector2) -> String:
	var side := sim.sides[side_id]
	var def := sim.defs.building(def_id)
	if def.is_empty() or def.race != String(side.race):
		return "Unknown building."
	var missing := sim.missing_need(side_id, def.needs)
	if missing != "":
		return missing
	if side.cant_pay(def) != "":
		return side.cant_pay(def)
	var footprint := int(def.size)
	var spot := snap(sim, def, pos)
	var corner := NavGrid.corner(spot, footprint)
	if not Rect2i(0, 0, sim.map.size, sim.map.size).encloses(Rect2i(corner, Vector2i.ONE * footprint)):
		return "That is not on the map."
	if not sim.is_visible(side_id, spot):
		return "You can't see that spot."
	if side.race == &"elf" and def.role != "town_hall" and not Network.covers(sim, side_id, spot, footprint):
		return "Your roots haven't spread there."
	var deposit := deposit_at(sim, spot, footprint)
	if def.role in ["resource", "core"]:
		if deposit == null or deposit.def.holds != def.role:
			return wrong_ground(def)
		if not sim.nav.is_free(corner, footprint):
			return "That deposit is taken."
	elif deposit != null or not sim.nav.is_free(corner, footprint):
		return "Something is in the way."
	if side.race == &"orc":
		if Drops.aimed_at(sim, side_id, Rect2(corner, Vector2i.ONE * footprint)):
			return "Something is already falling there."
		var emergency: bool = def.role == "town_hall" and not sim.has_town_hall(side_id)
		if not emergency and not Drops.in_reach(sim, side_id, spot):
			return "That is too far from your orcs."
	return ""


static func wrong_ground(def: Dictionary) -> String:
	return "That has to go on %s deposit." % ("an Ore" if def.role == "resource" else "a Corepower")


## Lines a position up with the grid, or with the deposit for a resource building.
static func snap(sim: Sim, def: Dictionary, pos: Vector2) -> Vector2:
	if def.role in ["resource", "core"]:
		for e in sim.near(pos, 0.5):
			if e.kind == Entity.Kind.DEPOSIT:
				return e.pos
	return NavGrid.snapped_center(pos, int(def.size))


static func deposit_at(sim: Sim, pos: Vector2, footprint: int) -> Entity:
	var area := Rect2(pos - Vector2.ONE * footprint / 2.0, Vector2.ONE * footprint)
	for e in sim.near(pos, 4.0):
		if e.kind == Entity.Kind.DEPOSIT and area.intersects(Rect2(e.pos - Vector2.ONE * 1.5, Vector2.ONE * 3)):
			return e
	return null


static func place(sim: Sim, side_id: int, def_id: StringName, pos: Vector2) -> Entity:
	var def := sim.defs.building(def_id)
	sim.sides[side_id].pay(def)
	if def.race == "orc":
		return sim.spawn_drop(def_id, side_id, snap(sim, def, pos))
	var site := sim.spawn(def_id, side_id, snap(sim, def, pos), false)
	site.hp = site.max_hp * START_HEALTH
	clear_ground(sim)
	return site


## Nudges units off ground that has just been built on.
static func clear_ground(sim: Sim) -> void:
	for e in sim.units:
		if not e.flies and not sim.nav.is_walkable(e.pos):
			e.pos = sim.nav.nearest_free(e.pos)
