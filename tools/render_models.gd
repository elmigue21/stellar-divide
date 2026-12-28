## Renders labelled contact sheets of every model into tools/out. Needs a window:
## godot --path . --position 6000,6000 -s tools/render_models.gd [-- <race> ...]
extends SceneTree

const DIR := "res://assets/models/"
const OUT := "res://tools/out/"
const CELL := Vector2i(480, 440)
const COLUMNS := 4
const GAME_SIZE := Vector2i(1920, 1080)
const TEAMS: Array[Color] = [Color("2f6fe0"), Color("d8342c"), Color("2fa84a"), Color("e0b020")]

var view: SubViewport
var camera: Camera3D
var stage: Node3D
var labels: Control


func _initialize() -> void:
	root.set_flag(Window.FLAG_NO_FOCUS, true)
	view = SubViewport.new()
	view.own_world_3d = true
	view.msaa_3d = Viewport.MSAA_4X
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(view)
	camera = Camera3D.new()
	view.add_child(camera)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-52, -38, 0)
	sun.light_energy = 1.2
	sun.shadow_enabled = true
	view.add_child(sun)
	var world := WorldEnvironment.new()
	world.environment = Environment.new()
	world.environment.background_mode = Environment.BG_COLOR
	world.environment.background_color = Color("2a2d30")
	world.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	world.environment.ambient_light_color = Color("b9c6d6")
	world.environment.ambient_light_energy = 0.55
	view.add_child(world)
	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(200, 200)
	var soil := StandardMaterial3D.new()
	soil.albedo_color = Color("5d6148")
	soil.roughness = 1.0
	plane.material = soil
	ground.mesh = plane
	view.add_child(ground)
	stage = Node3D.new()
	view.add_child(stage)
	var layer := CanvasLayer.new()
	view.add_child(layer)
	labels = Control.new()
	layer.add_child(labels)
	_render()


func _render() -> void:
	await process_frame
	var list := preload("model_list.gd").new()
	for race in list.races:
		var units := list.unit_ids(race)
		var buildings: Array = list.building_ids(race) + list.EXTRAS[race]
		await _close_ups(race, units, "units")
		await _close_ups(race, buildings, "buildings")
		await _game_view(race, list, units, buildings)
	if list.races.size() > 1:
		await _line_up(list)
	quit()


func _place(id: String, pos: Vector3, yaw: float, color: Color) -> void:
	var node: Node3D = (load(DIR + id + ".glb") as PackedScene).instantiate()
	node.position = pos
	node.rotation_degrees.y = yaw
	stage.add_child(node)
	for part: MeshInstance3D in node.find_children("*", "MeshInstance3D", true, false):
		for s in part.mesh.get_surface_count():
			var mat := part.mesh.surface_get_material(s) as StandardMaterial3D
			if mat.resource_name == "Team":
				var tinted := mat.duplicate() as StandardMaterial3D
				tinted.albedo_color = color
				part.set_surface_override_material(s, tinted)


func _label(text: String, at: Vector2, size: int) -> void:
	var label := Label.new()
	label.text = text
	label.add_theme_font_size_override("font_size", size)
	label.add_theme_constant_override("outline_size", 6)
	label.add_theme_color_override("font_outline_color", Color.BLACK)
	label.position = at
	labels.add_child(label)


func _clear() -> void:
	for node in stage.get_children() + labels.get_children():
		node.free()


func _shot() -> Image:
	for i in 3:
		await process_frame
	await RenderingServer.frame_post_draw
	var image := view.get_texture().get_image()
	image.convert(Image.FORMAT_RGB8)
	return image


func _aim(target: Vector3, pitch: float, yaw: float, distance: float) -> void:
	camera.rotation_degrees = Vector3(pitch, yaw, 0)
	camera.position = target + camera.basis.z * distance


## Three angles of each model: low front, the game's pitch from the front, and the same from behind.
func _close_ups(race: String, ids: Array, sheet_name: String) -> void:
	view.size = CELL
	camera.fov = 30
	for angle: Array in [["front", -22.0, 55.0], ["above", -55.0, 60.0], ["back", -40.0, 235.0]]:
		var rows := ceili(ids.size() / float(COLUMNS))
		var sheet := Image.create(CELL.x * COLUMNS, CELL.y * rows, false, Image.FORMAT_RGB8)
		for i in ids.size():
			_clear()
			_place(ids[i], Vector3.ZERO, 0, TEAMS[0])
			_label(String(ids[i]).trim_prefix(race + "_"), Vector2(10, 6), 24)
			var box := AABB()
			for part: MeshInstance3D in stage.find_children("*", "MeshInstance3D", true, false):
				box = box.merge(part.global_transform * part.mesh.get_aabb())
			_aim(box.get_center(), angle[1], angle[2], box.size.length() * 1.85)
			var image: Image = await _shot()
			sheet.blit_rect(image, Rect2i(Vector2i.ZERO, CELL), Vector2i(i % COLUMNS, i / COLUMNS) * CELL)
		sheet.save_png(OUT + "%s_%s_%s.png" % [race, sheet_name, angle[0]])


## Everything as the player sees it: pitch -55, fov 45, 34 m away, at 1080p.
func _game_view(race: String, list: RefCounted, units: Array, buildings: Array) -> void:
	_clear()
	view.size = GAME_SIZE
	camera.fov = 45
	_aim(Vector3.ZERO, -55, 0, 34)
	var tags: Array = []
	for i in buildings.size():
		var row := i / 6
		var pos := Vector3(-16.5 + (i % 6) * 6.6 - row * 1.5, 0, -12.0 + row * 7.0)
		_place(buildings[i], pos, -60, TEAMS[0])
		tags.append([buildings[i], pos + Vector3(-1.2, 0, 2.3)])
	var x := -16.5
	for id: String in units:
		var kind: String = list.units[id]["class"]
		var room: float = {"heavy": 3.0, "mech": 4.4}.get(kind, 2.4)
		x += room / 2
		for k in 4:
			if kind != "mech" or k % 2 == 0:
				_place(id, Vector3(x, 0, 1.6 + k * 2.7), [-90.0, -30.0, 180.0, 60.0][k], TEAMS[k])
		tags.append([id, Vector3(x - 0.7, 0, 11.2)])
		x += room / 2
	await process_frame
	for tag: Array in tags:
		_label(String(tag[0]).trim_prefix(race + "_").replace("_", " "), camera.unproject_position(tag[1]), 13)
	var image: Image = await _shot()
	image.save_png(OUT + race + "_game_view.png")


## All races side by side in one team colour, to see whether they differ by shape alone.
func _line_up(list: RefCounted) -> void:
	_clear()
	view.size = GAME_SIZE
	camera.fov = 45
	_aim(Vector3.ZERO, -55, 0, 34)
	for r in list.races.size():
		var x := -16.5
		var roles: Array = list.unit_ids(list.races[r])
		if list.races[r] == "orc":
			x += 2.4
		for id: String in roles:
			var room: float = {"heavy": 3.0, "mech": 4.4}.get(list.units[id]["class"], 2.4)
			_place(id, Vector3(x + room / 2, 0, -9.0 + r * 6.0), -60, TEAMS[0])
			x += room
	(await _shot()).save_png(OUT + "all_races.png")
