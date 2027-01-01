class_name RootView
extends Node3D
## The elves' roots: a living mat that creeps over the ground, with thick roots crawling out of
## every building in it. It dries up when they are cut off and shrinks away when they fall.

const REFRESH_SECONDS := 0.1
## The mat is painted less often than the roots move: its edge is soft anyway.
const PAINT_EVERY := 3
## Metres a second the picture may lag behind by: roots of something that fell draw back this fast.
const RETREAT := 5.0
## Metres over which the mat fades at its edge.
const SOFT := 4.0
const MAIN_ROOTS := 10

## Around one building.
class Patch:
	var pos: Vector2
	var side: int
	var radius: float
	var reach := 0.0
	var target := 0.0
	## [direction, share of the reach, thickness, where it forks off along its parent, parent's direction]
	var strands: Array[Array] = []


var _state: ClientState
var _defs: Defs
var _sides: Array
var _my_side: int
var _patches: Dictionary[int, Patch] = {}
var _strands := MultiMeshInstance3D.new()
var _soils: Array[ShaderMaterial]
var _picture: ImageTexture
var _cells: int
var _wait := 0.0
var _turn := 0
var _stale := false


## `soils` are the paints of the ground and its grass, which show the mat.
func _init(state: ClientState, defs: Defs, sides: Array, my_side: int, soils: Array[ShaderMaterial]) -> void:
	_state = state
	_defs = defs
	_sides = sides
	_my_side = my_side
	_soils = soils
	_cells = state.map_size
	_picture = ImageTexture.create_from_image(_paint())
	for soil in soils:
		soil.set_shader_parameter("roots", _picture)
	var mesh := CylinderMesh.new()
	mesh.top_radius = 1.0
	mesh.bottom_radius = 1.0
	mesh.height = 1.0
	mesh.radial_segments = 6
	mesh.rings = 32
	_strands.multimesh = MultiMesh.new()
	_strands.multimesh.transform_format = MultiMesh.TRANSFORM_3D
	_strands.multimesh.mesh = mesh
	_strands.material_override = EntityView.root_paint()
	_strands.extra_cull_margin = 2.0
	add_child(_strands)


## Shows another side's roots as your own.
func play_as(side: int) -> void:
	_my_side = side
	_stale = true


## Marks the edge of your own roots while you choose where to build.
func show_reach(on: bool) -> void:
	for soil in _soils:
		soil.set_shader_parameter("edge_shown", 1.0 if on else 0.0)


func _process(delta: float) -> void:
	_wait += delta
	if _wait < REFRESH_SECONDS:
		return
	var moved := _follow(_wait)
	_wait = 0.0
	if moved:
		_stale = true
		_lay_strands()
	_turn += 1
	if _stale and _turn % PAINT_EVERY == 0:
		_stale = false
		_picture.update(_paint())


## Brings the picture up to date with what this player can see. Returns whether anything changed.
func _follow(delta: float) -> bool:
	for id in _patches:
		_patches[id].target = 0.0
	for e: ClientState.Seen in _state.entities.values():
		if e.side < 0 or StringName(_sides[e.side].race) != &"elf" or not e.finished or not _defs.unit(e.def_id).is_empty():
			continue
		if not _patches.has(e.id):
			_patches[e.id] = _new_patch(e)
			# What comes into view has been growing all along.
			_patches[e.id].reach = Network.reach(e.roots)
			_stale = true
		_patches[e.id].target = Network.reach(e.roots)
	var moved := _stale
	for id: int in _patches.keys():
		var patch := _patches[id]
		if patch.reach != patch.target:
			patch.reach = move_toward(patch.reach, patch.target, RETREAT * delta)
			moved = true
		if patch.reach <= 0.0 and patch.target <= 0.0 and not _state.entities.has(id):
			_patches.erase(id)
	return moved


func _new_patch(e: ClientState.Seen) -> Patch:
	var patch := Patch.new()
	patch.pos = e.pos
	patch.side = e.side
	patch.radius = _defs.building(e.def_id).get("size", 0.6) / 2.0
	var rng := RandomNumberGenerator.new()
	rng.seed = e.id
	var turn := rng.randf() * TAU
	for i in MAIN_ROOTS:
		var along := Vector2.from_angle(turn + (i + rng.randf_range(-0.3, 0.3)) * TAU / MAIN_ROOTS)
		var share := rng.randf_range(0.6, 0.98)
		patch.strands.append([along, share, rng.randf_range(0.1, 0.22), 0.0, along])
		for sign: float in [-1.0, 1.0]:
			patch.strands.append([along.rotated(sign * rng.randf_range(0.4, 0.8)), share * rng.randf_range(0.8, 1.0),
					rng.randf_range(0.05, 0.1), rng.randf_range(0.2, 0.55), along])
	return patch


func _lay_strands() -> void:
	var places: Array[Transform3D] = []
	for patch: Patch in _patches.values():
		for strand in patch.strands:
			var from: Vector2 = patch.pos + strand[4] * maxf(patch.radius * 0.7, Network.REACH * strand[3])
			# It goes on until it is as far from the middle as its share of the roots' reach.
			var length: float = patch.reach * strand[1] - from.distance_to(patch.pos)
			if length < 0.3:
				continue
			var to: Vector2 = from + strand[0] * length
			places.append(EntityView.tube_between(Vector3(from.x, 0.02, from.y), Vector3(to.x, 0.02, to.y), strand[2]))
	var mesh := _strands.multimesh
	mesh.instance_count = places.size()
	for i in places.size():
		mesh.set_instance_transform(i, places[i])


## A pixel per square metre: how deep in roots it is, half being the very edge. Red for anyone's
## and green for your own.
func _paint() -> Image:
	var bytes := PackedByteArray()
	bytes.resize(_cells * _cells * 2)
	for patch: Patch in _patches.values():
		if patch.reach <= 0.0:
			continue
		var far := patch.reach + SOFT / 2.0
		var low := Vector2i((patch.pos - Vector2.ONE * far).floor()).maxi(0)
		var high := Vector2i((patch.pos + Vector2.ONE * far).ceil()).mini(_cells)
		var mine := patch.side == _my_side
		for y in range(low.y, high.y):
			for x in range(low.x, high.x):
				var depth := (far - patch.pos.distance_to(Vector2(x + 0.5, y + 0.5))) / SOFT
				if depth > 0.0:
					var value := int(minf(depth, 1.0) * 255.0)
					var at := (y * _cells + x) * 2
					if value > bytes[at]:
						bytes[at] = value
					if mine and value > bytes[at + 1]:
						bytes[at + 1] = value
	return Image.create_from_data(_cells, _cells, false, Image.FORMAT_RG8, bytes)
