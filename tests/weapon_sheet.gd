extends SceneTree
## Draws units attacking a dummy, a row for each and a column for each moment.
## godot --path . -s tests/weapon_sheet.gd -- <picture.png> <unit> [unit ...]

const MOMENTS: Array[float] = [0.1, 0.2, 0.32, 0.5, 0.75]
const LANE := 5.5
const DT := 1.0 / 60.0


func _initialize() -> void:
	_draw.call_deferred()


func _draw() -> void:
	var words := OS.get_cmdline_user_args()
	var units := words.slice(1)
	root.size = Vector2i(420, 190 * units.size())
	var stage := Node3D.new()
	root.add_child(stage)
	var lamp := DirectionalLight3D.new()
	lamp.rotation_degrees = Vector3(-50, 35, 0)
	stage.add_child(lamp)
	var air := WorldEnvironment.new()
	air.environment = Environment.new()
	air.environment.background_mode = Environment.BG_COLOR
	air.environment.background_color = Color("39452f")
	air.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	air.environment.ambient_light_color = Color("93a9e6")
	air.environment.ambient_light_energy = 0.7
	air.environment.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	air.environment.glow_enabled = true
	air.environment.glow_intensity = 0.5
	stage.add_child(air)
	var tall := 4.6
	var camera := Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = tall * units.size()
	camera.rotation_degrees = Vector3(-25, 0, 0)
	camera.position = Vector3(3.0, -tall * (units.size() - 1) / 2.0 - 0.2 + 30.0 * sin(deg_to_rad(25)), 30.0 * cos(deg_to_rad(25)))
	stage.add_child(camera)
	var defs := Defs.load_all()
	var shots := Shots.new()
	stage.add_child(shots)
	shots.set_process(false)
	var views: Array[EntityView] = []
	for row in units.size():
		var view := EntityView.make(StringName(units[row]), defs, 0)
		view.position = Vector3(0, -row * tall / cos(deg_to_rad(25)), 0)
		stage.add_child(view)
		var dummy := EntityView.make(Practice.DUMMY, defs, -1)
		dummy.position = view.position + Vector3(LANE, 0, 0)
		stage.add_child(dummy)
		view.animate(DT, 0.0)
		view.attacked()
		views.append(view)
	var sheet := Image.create(root.size.x * MOMENTS.size(), root.size.y, false, Image.FORMAT_RGB8)
	var now := 0.0
	for i in MOMENTS.size():
		while now < MOMENTS[i]:
			now += DT
			for view in views:
				view.animate(DT, 0.0)
				if view.loose(true):
					shots.fire(view, view.weapon, view.position + Vector3(LANE, 1.0, 0))
			shots.step(DT)
		for frame in 3:
			await process_frame
		await RenderingServer.frame_post_draw
		var picture := root.get_texture().get_image()
		picture.convert(Image.FORMAT_RGB8)
		sheet.blit_rect(picture, Rect2i(Vector2i.ZERO, root.size), Vector2i(i * root.size.x, 0))
	sheet.save_png(words[0])
	quit()
