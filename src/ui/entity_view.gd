class_name EntityView
extends Node3D
## What one thing looks like. Uses its model from assets/models if there is one, else simple shapes:
## shape shows its role, size its tier, colour its side.

const MODELS := "res://assets/models/%s.glb"
## A stand-in colour, unlike the crystals, until the aliens have models.
const ALIEN := Color(0.75, 0.3, 0.75)
const FALL_HEIGHT := 25.0
const DROP_HEIGHT := 60.0
const SPROUT_SECONDS := 0.8

var height := 1.0
var radius := 0.5
var _body := Node3D.new()
var _race := ""
## What stands around a building site: scaffold, vine, homeworld line or landing mark.
var _site: Node3D
var _pod: Node3D
var _turret: Node3D
var _legs: Array[Node3D] = []
var _stride := 0.0
var _last_at := Vector2.INF
static var _ring_paints: Dictionary[Color, Material] = {}
static var _team_paints: Dictionary[String, StandardMaterial3D] = {}
var _ring: MeshInstance3D
var _flash: MeshInstance3D
var _flash_left := 0.0
var _selected := false
var _hovered := false
var _ring_color := Color.WHITE
var _blink_left := 0.0
## The crystal a worker carries.
var _load: Node3D
var _swing := 0.0


static func color_of(side: int) -> Color:
	return Color.from_hsv(fmod(0.6 + side * 0.381966, 1.0), 0.75, 0.9) if side >= 0 else Color(0.35, 0.8, 0.85)


static func make(def_id: StringName, defs: Defs, side: int) -> EntityView:
	var view := EntityView.new()
	var paint := material(color_of(side))
	var gray := material(Color(0.45, 0.47, 0.5))
	view.add_child(view._body)
	var def := defs.unit(def_id)
	if def.is_empty():
		def = defs.building(def_id)
	view._race = def.get("race", "")
	var has_model := view._use_model(def_id, side)
	if def.has("class"):
		view.radius = Entity.RADIUS[def["class"]]
		if not has_model:
			view._make_unit(def, paint, gray)
	elif def.has("size"):
		view.radius = def.size / 2.0
		if not has_model:
			view._make_building(def, paint, gray)
	elif def_id == &"human_rally_flag":
		view.radius = 0.3
		if not has_model:
			view.height = 3.0
			view._part(_cylinder(0.06, 0.06, 3.0), gray, Vector3(0, 1.5, 0))
			view._part(_box(Vector3(1.1, 0.7, 0.05)), paint, Vector3(0.6, 2.6, 0))
	elif def_id == &"elf_lifebloom":
		view._race = "elf"
		view.radius = 0.3
		if not has_model:
			view.height = 1.0
			view._part(_cylinder(0.05, 0.12, 0.7), material(Color(0.2, 0.6, 0.25)), Vector3(0, 0.35, 0))
			view._part(_sphere(0.25), paint, Vector3(0, 0.8, 0))
	else:
		view.radius = 1.5
		if not has_model:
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
	_selected = selected
	_show_ring()


## Own things get green rings, enemies red, everything else gold.
func set_ring_color(color: Color) -> void:
	_ring_color = color
	_show_ring()


func set_hovered(hovered: bool) -> void:
	_hovered = hovered
	_show_ring()


## Flashes the ring a few times to show an order was aimed at this.
func blink() -> void:
	_blink_left = 0.75


func _show_ring() -> void:
	var on := _selected or _hovered
	if _blink_left > 0.0:
		on = fmod(_blink_left, 0.25) > 0.1
	_ring.visible = on
	if on:
		var faint := _hovered and not _selected and _blink_left <= 0.0
		_ring.material_override = _ring_paint(Color(_ring_color, 0.55) if faint else _ring_color)


static func _ring_paint(color: Color) -> Material:
	if not _ring_paints.has(color):
		_ring_paints[color] = material(color, true)
	return _ring_paints[color]


## Shows what a worker is up to: a crystal on its back, and swinging while it digs or builds.
func set_work(carrying: bool, working: bool, delta: float) -> void:
	if carrying and _load == null:
		_load = Node3D.new()
		_body.add_child(_load)
		var glow := material(Color(0.45, 0.9, 1.0))
		glow.emission_enabled = true
		glow.emission = Color(0.2, 0.7, 1.0)
		for i in 3:
			var shard := _part(_cylinder(0.0, 0.13, 0.5 - i * 0.08), glow, Vector3(-0.12 * i, 0, 0.16 * (i - 1)), false, _load)
			shard.rotation.x = 0.35 * (i - 1)
		_load.position = Vector3(-radius * 0.9, height * 0.75, 0)
	if _load != null:
		_load.visible = carrying
	if working:
		var before := _swing
		_swing += delta * 7.0
		_body.rotation.z = -0.28 * maxf(0.0, sin(_swing))
		if int(_swing / TAU) != int(before / TAU):
			flash()
	elif _swing > 0.0:
		_swing = 0.0
		_body.rotation.z = 0.0


func flash() -> void:
	_flash.visible = true
	_flash_left = 0.1


## Shows how far along a building is. Each race puts them up its own way.
func set_progress(progress: float) -> void:
	var done := progress >= 1.0
	if _site != null:
		_site.visible = not done
	match _race:
		"elf":
			_body.scale = Vector3.ONE * lerpf(0.1, 1.0, progress)
		"orc":
			_body.position.y = DROP_HEIGHT * (1.0 - progress)
		_:
			_body.position.y = 0.0 if done else -height * (1.0 - progress)


## Shows new troops arriving: orcs fall in pods, elves sprout.
func set_arrival(e: ClientState.Seen, now: float) -> void:
	var age := now - e.shown_at
	if e.airborne:
		if _pod == null:
			_pod = _make_pod(e.side)
		_pod.position.y = FALL_HEIGHT * maxf(0.0, 1.0 - age / Drops.FALL_SECONDS)
	elif _pod != null:
		_pod.queue_free()
		_pod = null
	_body.visible = _pod == null
	if _race == "elf" and e.fresh and e.finished:
		_body.scale = Vector3.ONE * clampf(age / SPROUT_SECONDS, 0.1, 1.0)


## Swings the legs of models that have them, as far as the unit has moved.
func walk(at: Vector2, delta: float) -> void:
	if _legs.is_empty():
		return
	var speed := at.distance_to(_last_at) / maxf(delta, 0.001) if _last_at != Vector2.INF else 0.0
	_last_at = at
	_stride += speed * delta * 3.0 / maxf(height * 0.6, 0.5)
	var swing := 0.5 * minf(1.0, speed)
	for i in _legs.size():
		_legs[i].rotation.z = sin(_stride + PI * i) * swing


func set_facing(angle: float, delta: float) -> void:
	var turning := _turret if _turret != null else _body
	turning.rotation.y = lerp_angle(turning.rotation.y, -angle, minf(1.0, delta * 12.0))
	_flash.position = Vector3(radius + 0.4, height * 0.6, 0).rotated(Vector3.UP, turning.rotation.y)
	if _blink_left > 0.0:
		_blink_left -= delta
		_show_ring()
	if _flash_left > 0.0:
		_flash_left -= delta
		if _flash_left <= 0.0:
			_flash.visible = false


## Front is +X, matching a facing of 0.
func _make_unit(def: Dictionary, paint: Material, gray: Material) -> void:
	var tier := maxi(1, int(String(def.role).get_slice("_", 1)))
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
		"alien":
			height = 0.9 * tier
			_part(_sphere(0.42 * tier), material(ALIEN), Vector3(0, 0.45 * tier, 0))
			for z: float in [-0.25, 0.25]:
				_part(_cylinder(0.0, 0.1 * tier, 0.6 * tier), gray, Vector3(0.45, 0.6, z) * tier, true)
		"mech", "mobile":
			height = 3.0 * size
			for z: float in [-0.5, 0.5]:
				_part(_box(Vector3(0.45, 1.5, 0.4) * size), gray, Vector3(0, 0.75, z) * size)
				_part(_cylinder(0.14 * size, 0.14 * size, 1.5 * size), gray, Vector3(0.8, 2.1, z * 1.5) * size, true)
			_part(_box(Vector3(1.2, 1.1, 1.6) * size), paint, Vector3(0, 2.05, 0) * size)


func _make_building(def: Dictionary, paint: Material, gray: Material) -> void:
	var size := float(def.size)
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


## Adds what is seen around a building on its way up. Vines and lines to the homeworld come in from
## beyond the nearest map edge.
func add_site(at: Vector2, map_size: float) -> void:
	_site = Node3D.new()
	add_child(_site)
	match _race:
		"elf":
			_from_edge(at, map_size, 0.35, 0.2, 0.2, material(Color(0.2, 0.6, 0.25)))
		"dwarf":
			_from_edge(at, map_size, 0.08, height, 14.0, material(Color(0.4, 0.8, 1.0), true))
		"orc":
			_part(_ring_mesh(radius), material(Color(1.0, 0.3, 0.1), true), Vector3(0, 0.06, 0), false, _site)
		_:
			_add_scaffold()


func _from_edge(at: Vector2, map_size: float, thick: float, near_height: float, far_height: float, paint: Material) -> void:
	var edge := Vector2(0.0 if at.x < map_size / 2.0 else map_size, at.y)
	if minf(at.y, map_size - at.y) < absf(edge.x - at.x):
		edge = Vector2(at.x, 0.0 if at.y < map_size / 2.0 else map_size)
	var out := edge + at.direction_to(edge) * 10.0 - at
	var from := Vector3(0, near_height, 0)
	var to := Vector3(out.x, far_height, out.y)
	var line := _part(_cylinder(thick, thick, from.distance_to(to)), paint, (from + to) / 2.0, false, _site)
	line.quaternion = Quaternion(Vector3.UP, from.direction_to(to))


func _add_scaffold() -> void:
	var size := radius * 2.0
	var wood := material(Color(0.75, 0.6, 0.3))
	for x: float in [-radius, radius]:
		for z: float in [-radius, radius]:
			_part(_box(Vector3(0.12, height, 0.12)), wood, Vector3(x, height / 2, z), false, _site)
	for level: float in [0.5, 1.0]:
		for side: float in [-radius, radius]:
			_part(_box(Vector3(size, 0.1, 0.1)), wood, Vector3(0, height * level, side), false, _site)
			_part(_box(Vector3(0.1, 0.1, size)), wood, Vector3(side, height * level, 0), false, _site)


func _make_pod(side: int) -> Node3D:
	var pod := _load_model(&"orc_drop_pod", side)
	if pod != null:
		add_child(pod)
		return pod
	return _part(_cylinder(0.3, 0.6, 2.0), material(color_of(side)), Vector3.ZERO, false, self)


func _use_model(def_id: StringName, side: int) -> bool:
	var model := _load_model(def_id, side)
	if model == null:
		return false
	_body.add_child(model)
	height = 0.5
	for part: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		var place := part.transform
		var above := part.get_parent()
		while above != model and above is Node3D:
			place = above.transform * place
			above = above.get_parent()
		height = maxf(height, (place * part.get_aabb()).end.y)
	_turret = model.find_child("Turret", true, false)
	for leg: String in ["LegL", "LegR"]:
		var found := model.find_child(leg, true, false)
		if found != null:
			_legs.append(found)
	return true


## A model in its side's colour, or null if there is none yet.
static func _load_model(def_id: StringName, side: int) -> Node3D:
	var path := MODELS % def_id
	if not ResourceLoader.exists(path):
		return null
	var scene := load(path) as PackedScene
	if scene == null:
		return null
	var model: Node3D = scene.instantiate()
	for part: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		for i in part.mesh.get_surface_count():
			var paint := part.mesh.surface_get_material(i)
			if paint != null and paint.resource_name == "Team":
				part.set_surface_override_material(i, team_paint(paint, def_id, side))
	return model


## A model's team material in its side's colour, shared by every unit of that kind.
static func team_paint(paint: StandardMaterial3D, def_id: StringName, side: int) -> StandardMaterial3D:
	# Plain ones look alike on every model, so those are shared to draw faster.
	var key := "%d %s" % [side, def_id if paint.albedo_texture != null else &""]
	if not _team_paints.has(key):
		_team_paints[key] = paint.duplicate()
		_team_paints[key].albedo_color = color_of(side)
	return _team_paints[key]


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
