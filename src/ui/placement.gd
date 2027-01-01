class_name Placement
extends Node3D
## The see-through building that follows the mouse: green where it can go, red where it can't.
## It judges from what the player can see; the host has the final say.

var _good := EntityView.material(Color(0.35, 1.0, 0.5, 0.5))
var _bad := EntityView.material(Color(1.0, 0.25, 0.2, 0.5))
var _parts: Array[MeshInstance3D] = []
var view: EntityView


func _init(def_id: StringName, defs: Defs, side: int) -> void:
	view = EntityView.make(def_id, defs, side)
	add_child(view)
	for part: MeshInstance3D in view.find_children("*", "MeshInstance3D", true, false):
		part.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		_parts.append(part)
	var base := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2.ONE * defs.building(def_id).size
	base.mesh = plane
	base.position.y = 0.07
	base.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(base)
	_parts.append(base)
	show_allowed(true)


func show_allowed(allowed: bool) -> void:
	for part in _parts:
		part.material_override = _good if allowed else _bad


## Why a building can't go here as far as the player knows, or "".
static func problem(state: ClientState, defs: Defs, map: MapData, race: StringName, my_side: int, def_id: StringName, pos: Vector2) -> String:
	var def := defs.building(def_id)
	var size := int(def.size)
	var area := Rect2(NavGrid.corner(pos, size), Vector2.ONE * size)
	if not Rect2(0, 0, map.size, map.size).encloses(area):
		return "That is not on the map."
	if state.fog_level(pos) < 2:
		return "You can't see that spot."
	var mine := state.entities.values().filter(func(e: ClientState.Seen) -> bool: return e.side == my_side)
	if race == &"elf" and not def.role in ["town_hall", "seed"]:
		var patches: Array[Vector3] = []
		for e: ClientState.Seen in mine:
			if e.finished and e.connected and defs.unit(e.def_id).is_empty():
				var at := _spot(e, defs)
				patches.append(Vector3(at.x, at.y, Network.reach(e.roots)))
		if not Network.holds(patches, pos, size):
			return "Your roots haven't spread there."
	var on_deposit := false
	var right := false
	var blocked := map.blocked.any(func(cell: Vector2i) -> bool: return area.has_point(Vector2(cell) + Vector2(0.5, 0.5)))
	for e: ClientState.Seen in state.entities.values():
		if Defs.DEPOSITS.has(e.def_id):
			var under := area.intersects(Rect2(e.pos - Vector2.ONE * 1.5, Vector2.ONE * 3.0))
			on_deposit = on_deposit or under
			right = right or under and Defs.DEPOSITS[e.def_id].holds == def.role
		elif e.def_id == Beacons.ID or not defs.building(e.def_id).is_empty():
			var across := Beacons.SIZE if e.def_id == Beacons.ID else int(defs.building(e.def_id).size)
			blocked = blocked or area.intersects(Rect2(NavGrid.corner(e.pos, across), Vector2.ONE * across))
	if def.role in ["resource", "core"]:
		if not right:
			return Construction.wrong_ground(def)
		if blocked:
			return "That deposit is taken."
	elif on_deposit or blocked:
		return "Something is in the way."
	if race == &"orc" and not (def.role == "town_hall" and state.own.get("no_hall", false)) \
			and not mine.any(func(e: ClientState.Seen) -> bool: return e.finished and not e.airborne and _spot(e, defs).distance_to(pos) <= Drops.BUILD_REACH):
		return "That is too far from your orcs."
	return ""


## Positions arrive slightly rounded; buildings always line up with the cells.
static func _spot(e: ClientState.Seen, defs: Defs) -> Vector2:
	var def := defs.building(e.def_id)
	return e.pos if def.is_empty() else NavGrid.snapped_center(e.pos, int(def.size))
