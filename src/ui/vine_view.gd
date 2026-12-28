class_name VineView
extends Node3D
## The elves' vines between things that are connected, and how far they reach while placing something.

const REFRESH_SECONDS := 0.4

var _state: ClientState
var _defs: Defs
var _sides: Array
var _my_side: int
var _vines := MultiMeshInstance3D.new()
var _reach := MultiMeshInstance3D.new()
var _wait := 0.0


func _init(state: ClientState, defs: Defs, sides: Array, my_side: int) -> void:
	_state = state
	_defs = defs
	_sides = sides
	_my_side = my_side
	var vine := BoxMesh.new()
	vine.size = Vector3(1.0, 0.16, 0.3)
	_prepare(_vines, vine, EntityView.material(Color(0.2, 0.6, 0.25)))
	var disc := CylinderMesh.new()
	disc.top_radius = Network.REACH
	disc.bottom_radius = Network.REACH
	disc.height = 0.04
	_prepare(_reach, disc, EntityView.material(Color(0.3, 1.0, 0.4, 0.12), true))
	_reach.visible = false


func show_reach(on: bool) -> void:
	_reach.visible = on


func _prepare(node: MultiMeshInstance3D, mesh: Mesh, paint: Material) -> void:
	node.multimesh = MultiMesh.new()
	node.multimesh.transform_format = MultiMesh.TRANSFORM_3D
	node.multimesh.mesh = mesh
	node.material_override = paint
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(node)


func _process(delta: float) -> void:
	_wait -= delta
	if _wait > 0.0:
		return
	_wait = REFRESH_SECONDS
	var vines: Array[Transform3D] = []
	var discs: Array[Transform3D] = []
	for side in _sides.size():
		if StringName(_sides[side].race) != &"elf":
			continue
		var nodes: Array[Dictionary] = []
		for e: ClientState.Seen in _state.entities.values():
			if e.side == side and e.finished and _defs.unit(e.def_id).is_empty():
				nodes.append({id = e.id, pos = e.pos, root = _defs.building(e.def_id).get("role") == "town_hall"})
		var links := Network.links(nodes)
		for id in links:
			var to := _state.entities[id].pos
			if side == _my_side:
				discs.append(Transform3D(Basis(), Vector3(to.x, 0.05 + discs.size() * 0.002, to.y)))
			if links[id] >= 0:
				var from := _state.entities[links[id]].pos
				var middle := (from + to) / 2.0
				var turn := Basis(Vector3.UP, -(to - from).angle()) * Basis.from_scale(Vector3(from.distance_to(to), 1, 1))
				vines.append(Transform3D(turn, Vector3(middle.x, 0.08, middle.y)))
	_fill(_vines.multimesh, vines)
	_fill(_reach.multimesh, discs)


func _fill(mesh: MultiMesh, places: Array[Transform3D]) -> void:
	mesh.instance_count = places.size()
	for i in places.size():
		mesh.set_instance_transform(i, places[i])
