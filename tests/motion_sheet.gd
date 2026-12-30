extends SceneTree
## Draws one unit's movements as a sheet of frames, a row for each: walking, attacking, being hit
## and dying. godot --path . -s tests/motion_sheet.gd -- <picture.png> <unit> [unit ...]

const ACROSS := 9
const DT := 1.0 / 60.0


func _initialize() -> void:
	_draw_all.call_deferred()


func _draw_all() -> void:
	var words := OS.get_cmdline_user_args()
	root.size = Vector2i(1800, 1200)
	var stage := Node3D.new()
	root.add_child(stage)
	var lamp := DirectionalLight3D.new()
	lamp.rotation_degrees = Vector3(-45, 35, 0)
	lamp.shadow_enabled = true
	stage.add_child(lamp)
	var air := WorldEnvironment.new()
	air.environment = Environment.new()
	air.environment.background_mode = Environment.BG_COLOR
	air.environment.background_color = Color("6b7a62")
	air.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	air.environment.ambient_light_color = Color("b8c0d8")
	air.environment.ambient_light_energy = 0.6
	stage.add_child(air)
	var camera := Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	stage.add_child(camera)
	camera.rotation_degrees = Vector3(-12, 0, 0)
	for unit in words.slice(1):
		var defs := Defs.load_all()
		var views: Array[Node] = []
		var tall := 1.0
		for row in 4:
			for i in ACROSS:
				var view := EntityView.make(StringName(unit), defs, row)
				stage.add_child(view)
				views.append(view)
				tall = maxf(view.height, 1.0)
				_play(view, row, i, defs.unit(StringName(unit)).speed)
				view.position = Vector3(i * tall * 1.35, -row * tall * 1.45, 0)
		camera.size = ACROSS * tall * 1.35 / 1.5
		camera.position = Vector3(ACROSS * tall * 1.35 / 2.0 - tall * 0.6, -tall * 1.7 + 6.0, 28)
		for i in 6:
			await process_frame
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png(words[0].replace(".png", "_%s.png" % unit))
		for view in views:
			view.queue_free()
	quit()


func _play(view: EntityView, row: int, i: int, speed: float) -> void:
	match row:
		0:
			_run(view, 1.0 + i * 0.045 * (1.0 + 1.5 * view.motion.weight), speed)
		1:
			_run(view, 0.3, 0.0)
			view.attacked()
			_run(view, i * 0.06 * (1.0 + 0.7 * view.motion.weight), 0.0)
		2:
			_run(view, 1.0, speed)
			_run(view, i * 0.06, 0.0)
		3:
			_run(view, 0.3, 0.0)
			view.die()
			_run(view, i * 0.13 * (1.0 + 0.6 * view.motion.weight), 0.0)


func _run(view: EntityView, seconds: float, speed: float) -> void:
	for step in roundi(seconds / DT):
		view.position.x += speed * DT
		view.animate(DT, 0.0)
