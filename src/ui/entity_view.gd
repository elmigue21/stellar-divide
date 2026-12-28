class_name EntityView
extends Node3D
## Placeholder model for one thing: shape shows its role, size its tier, colour its side.

var height := 1.0
var radius := 0.5
var _body := Node3D.new()
var _scaffold: Node3D
var _ring: MeshInstance3D
var _flash: MeshInstance3D
var _flash_left := 0.0


static func color_of(side: int) -> Color:
	return Color.from_hsv(fmod(0.6 + side * 0.381966, 1.0), 0.75, 0.9) if side >= 0 else Color(0.35, 0.8, 0.85)


static func make(def_id: StringName, defs: Defs, side: int) -> EntityView:
	var view := EntityView.new()
	var paint := material(color_of(side))
	var gray := material(Color(0.45, 0.47, 0.5))
	view.add_child(view._body)
	if not defs.unit(def_id).is_empty():
		view._make_unit(defs.unit(def_id), paint, gray)
	elif not defs.building(def_id).is_empty():
		view._make_building(defs.building(def_id), paint, gray)
	elif def_id == &"human_rally_flag":
		view.radius = 0.3
		view.height = 3.0
		view._part(_cylinder(0.06, 0.06, 3.0), gray, Vector3(0, 1.5, 0))
		view._part(_box(Vector3(1.1, 0.7, 0.05)), paint, Vector3(0.6, 2.6, 0))
	else:
		view.radius = 1.5
		view.height = 0.8
		for i in 7:
			var spot := Vector2.from_angle(i * 2.4) * sqrt(i) * 0.5
			view._part(_cylinder(0.0, 0.35, 0.9), paint, Vector3(spot.x, 0.45, spot.y))
	view._ring = view._extra(_ring_mesh(view.radius + 0.15), material(Color.WHITE, true), Vector3(0, 0.06, 0))
	view._flash = view._extra(_sphere(0.22), material(Color(1.0, 0.85, 0.3), true),
			Vector3(view.radius + 0.4, view.height * 0.6, 0))
	return view


static func material(color: Color, bright := false) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = color
	if color.a < 1.0:
		m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	if bright:
		m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	return m


func set_selected(selected: bool) -> void:
	_ring.visible = selected


func flash() -> void:
	_flash.visible = true
	_flash_left = 0.1


## Shows how far a building has risen out of the ground, inside its scaffold.
func set_progress(progress: float) -> void:
	var done := progress >= 1.0
	_body.position.y = 0.0 if done else -height * (1.0 - progress)
	if _scaffold != null:
		_scaffold.visible = not done


func set_facing(angle: float, delta: float) -> void:
	_body.rotation.y = lerp_angle(_body.rotation.y, -angle, minf(1.0, delta * 12.0))
	_flash.position = Vector3(radius + 0.4, height * 0.6, 0).rotated(Vector3.UP, _body.rotation.y)
	if _flash_left > 0.0:
		_flash_left -= delta
		if _flash_left <= 0.0:
			_flash.visible = false


## Front is +X, matching a facing of 0.
func _make_unit(def: Dictionary, paint: Material, gray: Material) -> void:
	radius = Entity.RADIUS[def["class"]]
	var tier := int(String(def.role).get_slice("_", 1)) if String(def.role).contains("_") else 1
	var size := 0.85 + 0.15 * tier
	match String(def.role).get_slice("_", 0):
		"worker":
			height = 0.8
			_part(_sphere(0.35), paint, Vector3(0, 0.4, 0))
			_part(_box(Vector3(0.3, 0.12, 0.12)), gray, Vector3(0.4, 0.4, 0))
		"melee":
			height = 1.3 * size
			_part(_box(Vector3(0.45, 1.2, 0.6) * size), paint, Vector3(0, 0.6 * size, 0))
			_part(_box(Vector3(0.7, 0.08, 0.1) * size), gray, Vector3(0.45, 0.7, 0.3) * size)
		"ranged":
			height = 1.3 * size
			_part(_cylinder(0.15 * size, 0.35 * size, 1.2 * size), paint, Vector3(0, 0.6 * size, 0))
			_part(_box(Vector3(0.9, 0.1, 0.1) * size), gray, Vector3(0.45, 0.8, 0) * size)
		"heavy":
			height = 1.6 * size
			_part(_box(Vector3(0.8, 1.2, 1.1) * size), paint, Vector3(0, 0.6 * size, 0))
			_part(_sphere(0.3 * size), gray, Vector3(0, 1.35 * size, 0))
			_part(_box(Vector3(0.8, 0.25, 0.25) * size), gray, Vector3(0.6, 0.7, 0) * size)
		"mech":
			height = 3.0 * size
			for z: float in [-0.5, 0.5]:
				_part(_box(Vector3(0.45, 1.5, 0.4) * size), gray, Vector3(0, 0.75, z) * size)
				_part(_cylinder(0.14 * size, 0.14 * size, 1.5 * size), gray, Vector3(0.8, 2.1, z * 1.5) * size, true)
			_part(_box(Vector3(1.2, 1.1, 1.6) * size), paint, Vector3(0, 2.05, 0) * size)


func _make_building(def: Dictionary, paint: Material, gray: Material) -> void:
	var size := float(def.size)
	radius = size / 2.0
	var base := 0.5 if String(def.role).ends_with("tower") else 1.4
	_part(_box(Vector3(size - 0.2, base, size - 0.2)), gray, Vector3(0, base / 2, 0))
	var top := Vector3(0, base, 0)
	height = base + 1.6
	match def.role:
		"town_hall":
			height = base + 4.0
			_part(_cylinder(0.9, 1.5, 4.0), paint, top + Vector3(0, 2.0, 0))
		"resource":
			_part(_cylinder(0.8, 0.8, 1.6), paint, top + Vector3(0, 0.8, 0))
			_part(_cylinder(0.2, 0.2, 2.6), gray, top + Vector3(1.0, 1.3, 1.0))
		"melee":
			_part(_box(Vector3(1.6, 1.6, 1.6)), paint, top + Vector3(0, 0.8, 0))
		"ranged":
			_part(_cylinder(0.0, 1.2, 1.8), paint, top + Vector3(0, 0.9, 0))
		"upgrade":
			_part(_sphere(1.1), paint, top + Vector3(0, 0.6, 0))
		"heavy":
			_part(_box(Vector3(2.4, 1.2, 1.4)), paint, top + Vector3(0, 0.6, 0))
			_part(_box(Vector3(1.2, 0.8, 1.0)), gray, top + Vector3(0, 1.6, 0))
		"mech":
			var roof := PrismMesh.new()
			roof.size = Vector3(3.4, 1.8, 3.4)
			_part(roof, paint, top + Vector3(0, 0.9, 0))
		"ground_tower":
			_part(_cylinder(0.6, 0.7, 1.4), paint, top + Vector3(0, 0.7, 0))
			_part(_cylinder(0.18, 0.18, 1.6), gray, top + Vector3(0.9, 1.0, 0), true)
		"air_tower":
			_part(_cylinder(0.6, 0.7, 1.0), paint, top + Vector3(0, 0.5, 0))
			for z: float in [-0.3, 0.3]:
				_part(_cylinder(0.12, 0.12, 1.5), gray, top + Vector3(0, 1.6, z))
	_scaffold = Node3D.new()
	add_child(_scaffold)
	var wood := material(Color(0.75, 0.6, 0.3))
	for x: float in [-radius, radius]:
		for z: float in [-radius, radius]:
			_part(_box(Vector3(0.12, height, 0.12)), wood, Vector3(x, height / 2, z), false, _scaffold)
	for level: float in [0.5, 1.0]:
		for side: float in [-radius, radius]:
			_part(_box(Vector3(size, 0.1, 0.1)), wood, Vector3(0, height * level, side), false, _scaffold)
			_part(_box(Vector3(0.1, 0.1, size)), wood, Vector3(side, height * level, 0), false, _scaffold)
	_scaffold.visible = false


func _part(mesh: Mesh, paint: Material, at: Vector3, lying := false, parent: Node3D = null) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.material_override = paint
	node.position = at
	if lying:
		node.rotation.z = PI / 2
	(parent if parent != null else _body).add_child(node)
	return node


func _extra(mesh: Mesh, paint: Material, at: Vector3) -> MeshInstance3D:
	var node := _part(mesh, paint, at, false, self)
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.visible = false
	return node


static func _box(size: Vector3) -> BoxMesh:
	var mesh := BoxMesh.new()
	mesh.size = size
	return mesh


static func _cylinder(top: float, bottom: float, tall: float) -> CylinderMesh:
	var mesh := CylinderMesh.new()
	mesh.top_radius = top
	mesh.bottom_radius = bottom
	mesh.height = tall
	mesh.radial_segments = 16
	return mesh


static func _sphere(size: float) -> SphereMesh:
	var mesh := SphereMesh.new()
	mesh.radius = size
	mesh.height = size * 2
	mesh.radial_segments = 16
	mesh.rings = 8
	return mesh


static func _ring_mesh(size: float) -> TorusMesh:
	var mesh := TorusMesh.new()
	mesh.inner_radius = size
	mesh.outer_radius = size + 0.12
	return mesh
