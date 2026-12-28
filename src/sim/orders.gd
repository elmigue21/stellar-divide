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
		&"move":
			return _move(sim, side_id, order)
		&"stop":
			return _stop(sim, side_id, order)
	return "Unknown order."


static func _move(sim: Sim, side_id: int, order: Dictionary) -> String:
	var group := _units(sim, side_id, order)
	if group.is_empty():
		return "Nothing there can do that."
	if not _has_pos(sim, order):
		return "That is not on the map."
	for e in group:
		e.go_idle()
		e.order = {type = &"move", pos = order.pos}
	Movement.send_group(sim, group, order.pos)
	return ""


static func _stop(sim: Sim, side_id: int, order: Dictionary) -> String:
	var group := _units(sim, side_id, order)
	if group.is_empty():
		return "Nothing there can do that."
	for e in group:
		e.go_idle()
	return ""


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
