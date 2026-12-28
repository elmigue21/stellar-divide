class_name Fortress
extends RefCounted
## The dwarves' Fortress Protocol: towers that get up and walk, and the Iron Golem that digs in.

const CHANGE_SECONDS := 3.0
const ANCHOR_SEARCH := 2.0


static func step(sim: Sim) -> void:
	for e: Entity in sim.units + sim.structures:
		if e.change_left <= 0.0 or not sim.entities.has(e.id):
			continue
		e.change_left -= Sim.DT
		if e.change_left <= 0.0001:
			e.change_left = 0.0
			_finish(sim, e)


static func detach(sim: Sim, side_id: int, list: Array[Entity]) -> String:
	var refused := "Nothing there can do that."
	var started := false
	for e in list:
		if e.change_left > 0.0:
			continue
		if e.anchored:
			_begin(e, &"")
			started = true
		elif e.kind == Entity.Kind.BUILDING and e.finished and e.def.has("mobile"):
			var pop: int = sim.defs.unit(e.def.mobile).pop
			if sim.sides[side_id].population(sim) + pop > Production.ARMY_CAP:
				refused = "Your army is at its limit."
			elif _standing(sim, side_id) <= 1:
				refused = "Your last building has to stay put."
			else:
				_begin(e, StringName(e.def.mobile))
				started = true
	return "" if started else refused


static func anchor(sim: Sim, list: Array[Entity]) -> String:
	var refused := "Nothing there can do that."
	var started := false
	for e in list:
		if e.change_left > 0.0 or e.anchored or not e.def.get("anchors", false):
			continue
		if e.def.has("tower") and _spot(sim, e) == Vector2.INF:
			refused = "There is no room to anchor here."
			continue
		_begin(e, StringName(e.def.get("tower", "")))
		started = true
	return "" if started else refused


## Buildings that will still count as standing once everything now detaching has left.
static func _standing(sim: Sim, side_id: int) -> int:
	return sim.structures.filter(func(e: Entity) -> bool:
		return e.side == side_id and e.kind == Entity.Kind.BUILDING and e.finished and e.change_left <= 0.0).size()


static func _begin(e: Entity, into: StringName) -> void:
	e.go_idle()
	e.change_left = CHANGE_SECONDS
	e.change_to = into


static func _finish(sim: Sim, e: Entity) -> void:
	var into := e.change_to
	e.change_to = &""
	if into == &"":
		e.anchored = not e.anchored
	elif e.kind == Entity.Kind.BUILDING:
		sim.transform(e, into, e.pos)
	else:
		var spot := _spot(sim, e)
		if spot != Vector2.INF:
			sim.transform(e, into, spot)
			Construction.clear_ground(sim)


## The nearest place within a couple of metres where the tower fits, or INF.
static func _spot(sim: Sim, e: Entity) -> Vector2:
	var size := int(sim.defs.building(e.def.tower).size)
	var best := Vector2.INF
	for y in range(-2, 3):
		for x in range(-2, 3):
			var spot := NavGrid.snapped_center(e.pos + Vector2(x, y), size)
			if spot.distance_to(e.pos) <= ANCHOR_SEARCH and spot.distance_to(e.pos) < best.distance_to(e.pos) \
					and sim.nav.is_free(NavGrid.corner(spot, size), size) \
					and Construction.deposit_at(sim, spot, size) == null:
				best = spot
	return best
