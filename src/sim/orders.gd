class_name Orders
extends RefCounted
## Checks orders, which may come from anyone on the network, then applies them.


static func issue(sim: Sim, side_id: int, order: Dictionary) -> String:
	if side_id < 0 or side_id >= sim.sides.size() or not sim.sides[side_id].alive:
		return "You are not in this match."
	var type: Variant = order.get("type")
	if not (type is StringName or type is String):
		return "Unknown order."
	match StringName(type):
		&"move", &"attack_move", &"defend", &"patrol":
			return _move(sim, side_id, order)
		&"attack":
			return _attack(sim, side_id, order)
		&"surrender":
			Victory.defeat(sim, sim.sides[side_id])
			return ""
		&"stop":
			return _stop(sim, side_id, order)
		&"hold":
			return _hold(sim, side_id, order)
		&"guard":
			return _guard(sim, side_id, order)
		&"build":
			return _build(sim, side_id, order)
		&"gather":
			return _gather(sim, side_id, order)
		&"join":
			return _join(sim, side_id, order)
		&"repair":
			return _repair(sim, side_id, order)
		&"cancel":
			return _cancel(sim, side_id, order)
		&"train":
			return _train(sim, side_id, order)
		&"research":
			return _research(sim, side_id, order)
		&"rally":
			return _rally(sim, side_id, order)
		&"flag":
			return _plant(sim, side_id, order, &"human_rally_flag")
		&"dummy":
			return Practice.place(sim, order.pos) if _has_pos(sim, order) else "That is not on the map."
		&"aliens":
			return Aliens.respawn(sim)
		&"help":
			return Practice.help(sim, side_id, order.get("what"), order.get("on"))
		&"sprout":
			return _plant(sim, side_id, order, &"elf_lifebloom")
		&"detach":
			return Fortress.detach(sim, side_id, _owned(sim, side_id, order))
		&"paratroop":
			if not _has_pos(sim, order):
				return "That is not on the map."
			return Drops.paratroop(sim, side_id, _units(sim, side_id, order), order.pos)
		&"anchor":
			return Fortress.anchor(sim, _owned(sim, side_id, order))
	return "Unknown order."


static func _move(sim: Sim, side_id: int, order: Dictionary) -> String:
	var group := _units(sim, side_id, order)
	if group.is_empty():
		return "Nothing there can do that."
	group = group.filter(func(e: Entity) -> bool: return e.can_act() and not e.anchored)
	if group.is_empty():
		return "It can't move right now."
	var type := StringName(order.type)
	if type in [&"defend", &"patrol"]:
		group = _fighters(group)
		if group.is_empty():
			return "Workers can't do that."
	if not _has_pos(sim, order):
		return "That is not on the map."
	for e in group:
		e.go_idle()
		e.mines_id = -1
		e.order = {type = type, pos = order.pos, spot = order.pos}
		if type == &"patrol":
			e.order.back = e.pos
	Movement.send_group(sim, group, order.pos)
	return ""


static func _attack(sim: Sim, side_id: int, order: Dictionary) -> String:
	var target := _target(sim, order)
	# Something out of sight is attacked where the player last saw it. The answer mustn't depend on
	# what is really there, or it would give that away.
	var seen := target != null and sim.can_see(side_id, target)
	if seen and (target.is_landmark() or target.team == sim.sides[side_id].team) or not seen and not _has_pos(sim, order):
		return "That can't be attacked."
	var group := _units(sim, side_id, order).filter(func(e: Entity) -> bool:
		return e.can_act() and (not seen or Combat.can_hit(e, target)))
	if group.is_empty():
		return "Nothing there can do that."
	for e in group:
		e.go_idle()
		e.order = {type = &"attack", target = order.target, seen = seen, pos = target.pos if seen else order.pos}
		e.target_id = target.id if seen else -1
	return ""


static func _stop(sim: Sim, side_id: int, order: Dictionary) -> String:
	var group := _units(sim, side_id, order)
	if group.is_empty():
		return "Nothing there can do that."
	for e in group:
		e.go_idle()
		e.mines_id = -1
	return ""


## Stands its ground: hits what comes within reach, but follows nobody.
static func _hold(sim: Sim, side_id: int, order: Dictionary) -> String:
	var refused := _stop(sim, side_id, order)
	if refused == "":
		for e in _fighters(_units(sim, side_id, order)):
			e.order = {type = &"hold"}
	return refused


static func _guard(sim: Sim, side_id: int, order: Dictionary) -> String:
	var ward := _target(sim, order)
	if ward == null or ward.team != sim.sides[side_id].team or not ward.kind in [Entity.Kind.UNIT, Entity.Kind.BUILDING]:
		return "That can't be guarded."
	var group := _fighters(_units(sim, side_id, order)).filter(func(e: Entity) -> bool:
		return e != ward and e.can_act() and not e.anchored)
	if group.is_empty():
		return "Nothing there can do that."
	for e in group:
		e.go_idle()
		e.order = {type = &"guard", target = ward.id, at = ward.pos}
	return ""


static func _build(sim: Sim, side_id: int, order: Dictionary) -> String:
	var def_id := _def_id(order)
	if not _has_pos(sim, order):
		return "That is not on the map."
	if sim.defs.building(def_id).get("hidden", false):
		return _plant_self(sim, side_id, order, def_id)
	var crew := _workers(sim, side_id, order, "builds")
	var emergency: bool = sim.defs.building(def_id).get("role") == "town_hall" and not sim.has_town_hall(side_id)
	if crew.is_empty() and not emergency and sim.sides[side_id].race != &"orc":
		return "A worker has to build that."
	if order.has("to") and sim.defs.building(def_id).get("role") == "wall":
		return _build_wall(sim, side_id, order, crew)
	var refused := Construction.can_place(sim, side_id, def_id, order.pos)
	if refused != "":
		return refused
	var site := Construction.place(sim, side_id, def_id, order.pos)
	site.self_building = emergency
	_assign(crew, site, order.get("queued") is bool and order.queued)
	return ""


static func _build_wall(sim: Sim, side_id: int, order: Dictionary, crew: Array[Entity]) -> String:
	if not _has_pos(sim, {pos = order.to}):
		return "That is not on the map."
	var wall := Construction.place_line(sim, side_id, _def_id(order), order.pos, order.to)
	var queued: bool = order.get("queued") is bool and order.queued
	for piece: Entity in wall.laid:
		_assign(crew, piece, queued)
		queued = true
	return wall.refused


static func _gather(sim: Sim, side_id: int, order: Dictionary) -> String:
	var deposit := _target(sim, order)
	if deposit == null or deposit.kind != Entity.Kind.DEPOSIT:
		return "There is nothing to mine there."
	if deposit.def.holds == "core":
		for e: Entity in sim.entities.values():
			if e.deposit_id == deposit.id and e.kind == Entity.Kind.BUILDING:
				return "Your extractor brings in the Corepower by itself." if e.side == side_id else "That deposit is taken or empty."
		return "Build an extractor on the Corepower. It works by itself."
	if _workers(sim, side_id, order).is_empty():
		return "Only workers can mine."
	var crew := _workers(sim, side_id, order, "load")
	if crew.is_empty():
		return "Only workers that carry Ore can mine."
	if not Mining.can_mine(sim, side_id, deposit):
		return "That deposit is taken or empty."
	for e in crew:
		Mining.send(sim, e, deposit)
	return ""


static func _join(sim: Sim, side_id: int, order: Dictionary) -> String:
	var site := _target(sim, order)
	if site == null or site.side != side_id or not site.kind in [Entity.Kind.BUILDING, Entity.Kind.DROP] or site.finished:
		return "There is nothing to build there."
	var crew := _workers(sim, side_id, order, "builds")
	if site.self_building:
		crew = crew.filter(func(e: Entity) -> bool: return Construction.tends(e))
		if crew.is_empty():
			return "That is growing by itself."
	if crew.is_empty():
		return "A worker has to build that."
	_assign(crew, site)
	return ""


static func _repair(sim: Sim, side_id: int, order: Dictionary) -> String:
	var target := _target(sim, order)
	if target == null or not Repair.can_mend(sim.sides[side_id], target):
		return "Only buildings and machines can be repaired."
	var crew := _workers(sim, side_id, order, "repairs").filter(func(e: Entity) -> bool: return e != target and e.can_act())
	if crew.is_empty():
		return "Nothing there can do that."
	if target.hp >= target.max_hp:
		return "That is not damaged."
	for e in crew:
		e.go_idle()
		e.order = {type = &"repair", target = target.id}
	return ""


## Sends a worker that turns into a building to where it will stand.
static func _plant_self(sim: Sim, side_id: int, order: Dictionary, def_id: StringName) -> String:
	var able := _units(sim, side_id, order).filter(func(e: Entity) -> bool: return e.def.get("plants", "") == String(def_id))
	if able.is_empty():
		return "Only a Seed Carrier can plant that."
	var refused := Construction.can_place(sim, side_id, def_id, order.pos)
	if refused != "":
		return refused
	able.sort_custom(func(a: Entity, b: Entity) -> bool:
		return a.pos.distance_squared_to(order.pos) < b.pos.distance_squared_to(order.pos))
	able[0].go_idle()
	able[0].order = {type = &"build", target = -1, plants = def_id, pos = Construction.snap(sim, sim.defs.building(def_id), order.pos)}
	return ""


## Puts workers on a site. `queued` lets those already building something finish that first.
static func _assign(crew: Array[Entity], site: Entity, queued := false) -> void:
	for e in crew:
		if queued and e.order.get("type") == &"build":
			e.order.get_or_add("later", []).append(site.id)
			continue
		e.go_idle()
		e.order = {type = &"build", target = site.id}


## Cancels a construction site, one entry in a queue, or a flag.
static func _cancel(sim: Sim, side_id: int, order: Dictionary) -> String:
	var target := _target(sim, order)
	if target == null or target.side != side_id or not target.is_structure():
		return "There is nothing to cancel."
	if target.kind == Entity.Kind.DROP:
		return "It is already on its way down."
	if target.kind == Entity.Kind.SPECIAL:
		sim.remove(target.id)
		return ""
	if target.finished and target.def.get("role") == "wall":
		sim.remove(target.id)
		return ""
	if not target.finished:
		sim.sides[side_id].get_back(target.def, Construction.CANCEL_REFUND)
		sim.remove(target.id)
		return ""
	var index: Variant = order.get("index", target.queue.size() - 1)
	if not index is int or index < 0 or index >= target.queue.size():
		return "There is nothing to cancel."
	Production.cancel(sim, target, index)
	return ""


static func _train(sim: Sim, side_id: int, order: Dictionary) -> String:
	var building := _target(sim, order)
	if building == null or building.side != side_id or building.kind != Entity.Kind.BUILDING:
		return "That can't be trained here."
	var refused := Production.can_train(sim, building, _def_id(order))
	if refused == "":
		Production.enqueue(sim, building, _def_id(order), sim.defs.unit(_def_id(order)), false)
	return refused


static func _research(sim: Sim, side_id: int, order: Dictionary) -> String:
	var building := _target(sim, order)
	if building == null or building.side != side_id or building.kind != Entity.Kind.BUILDING:
		return "That can't be researched here."
	var refused := Production.can_research(sim, building, _def_id(order))
	if refused == "":
		Production.enqueue(sim, building, _def_id(order), sim.defs.upgrade(_def_id(order)), true)
	return refused


static func _rally(sim: Sim, side_id: int, order: Dictionary) -> String:
	if not _has_pos(sim, order):
		return "That is not on the map."
	var buildings := _owned(sim, side_id, order).filter(func(e: Entity) -> bool: return e.kind == Entity.Kind.BUILDING)
	if buildings.is_empty():
		return "Nothing there can do that."
	for e in buildings:
		e.rally = order.pos
	return ""


## Plants a rally flag or a sprout.
static func _plant(sim: Sim, side_id: int, order: Dictionary, def_id: StringName) -> String:
	var side := sim.sides[side_id]
	var def := sim.defs.special(def_id)
	if def.race != String(side.race):
		return "Your race can't do that."
	if not _has_pos(sim, order) or not sim.nav.is_walkable(order.pos):
		return "That can't stand there."
	if not sim.is_visible(side_id, order.pos):
		return "You can't see that spot."
	if side.race == &"elf" and not Network.covers(sim, side_id, order.pos):
		return "Your roots haven't spread there."
	if sim.specials.filter(func(e: Entity) -> bool: return e.side == side_id).size() >= def.limit:
		return "You have the most allowed."
	if side.cant_pay(def) != "":
		return side.cant_pay(def)
	side.pay(def)
	sim.spawn_special(def_id, side_id, order.pos)
	return ""


static func _target(sim: Sim, order: Dictionary) -> Entity:
	var id: Variant = order.get("target")
	return sim.entities.get(id) if id is int else null


static func _def_id(order: Dictionary) -> StringName:
	var id: Variant = order.get("def")
	return StringName(id) if id is StringName or id is String else &""


## The workers in an order, or only those who are any good at something: "load", "builds" or "repairs".
static func _workers(sim: Sim, side_id: int, order: Dictionary, skill := "") -> Array[Entity]:
	return _units(sim, side_id, order).filter(func(e: Entity) -> bool:
		return e.def["class"] == "worker" and (skill == "" or e.def.get(skill, 0) > 0))


static func _fighters(group: Array[Entity]) -> Array[Entity]:
	return group.filter(func(e: Entity) -> bool: return e.def["class"] != "worker")


## The living units in the order that belong to this side. Anything else is dropped.
static func _units(sim: Sim, side_id: int, order: Dictionary) -> Array[Entity]:
	return _owned(sim, side_id, order).filter(func(e: Entity) -> bool: return e.kind == Entity.Kind.UNIT)


static func _owned(sim: Sim, side_id: int, order: Dictionary) -> Array[Entity]:
	var found: Array[Entity] = []
	var listed: Variant = order.get("units")
	if not listed is Array:
		return found
	for id: Variant in listed:
		if id is int and sim.entities.has(id) and sim.entities[id].side == side_id and not found.has(sim.entities[id]):
			found.append(sim.entities[id])
	return found


static func _has_pos(sim: Sim, order: Dictionary) -> bool:
	var pos: Variant = order.get("pos")
	return pos is Vector2 and pos.is_finite() and Rect2(0, 0, sim.map.size, sim.map.size).has_point(pos)
