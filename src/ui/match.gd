extends Node3D
## The match on screen: draws what ClientState knows and turns input into orders.

const DRAG_START := 6.0

var state: ClientState
var defs: Defs
var selection: Selection
var rig := CameraRig.new()
var hud: Hud
var _views: Dictionary[int, EntityView] = {}
var _mode: StringName = &""
var _mode_def: StringName = &""
var _ghost: MeshInstance3D
var _vines: VineView
var _drag_from := Vector2.INF


func _ready() -> void:
	state = Session.state
	defs = Defs.load_all()
	selection = Selection.new(state, defs, Session.info.sides, Session.my_side())
	var map := MapGen.generate(Session.info.map_seed, Session.info.sides.size())
	_make_world(map)
	rig.map_size = map.size
	add_child(rig)
	rig.look_at_spot(map.starts[Session.my_side()])
	var fog := FogView.new(state)
	rig.camera.add_child(fog)
	fog.position.z = -1.0
	_vines = VineView.new(state, defs, Session.info.sides, Session.my_side())
	add_child(_vines)
	hud = Hud.new(selection)
	hud.minimap.state = state
	hud.minimap.rig = rig
	hud.minimap.fog = fog.texture
	add_child(hud)
	hud.wants_spot.connect(_begin)
	hud.order.connect(Session.send_order)
	hud.leave.connect(_leave.bind(""))
	hud.overlay.draw.connect(_draw_overlay)
	Session.session_ended.connect(_leave)
	state.shown.connect(_show)
	state.gone.connect(_hide)
	state.fired.connect(func(id: int) -> void:
		if _views.has(id):
			_views[id].flash())
	selection.changed.connect(_mark_selected)
	for id in state.entities:
		_show(id)


func _process(delta: float) -> void:
	for id in _views:
		var view := _views[id]
		var e := state.entities[id]
		var at := state.position_at(id, state.now)
		view.position = Vector3(at.x, 0, at.y)
		view.set_facing(e.facing, delta)
		var progress := 1.0
		if not e.finished:
			var known: Dictionary = state.own.get("buildings", {}).get(id, {})
			progress = clampf(known.get("progress", (e.hp - 0.1) / 0.9), 0.0, 0.99)
		view.set_progress(progress)
		view.set_arrival(e, state.now)
		view.walk(Vector2(view.position.x, view.position.z), delta)
	_move_ghost()
	hud.overlay.queue_redraw()


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		_on_mouse_button(event)
	elif event is InputEventKey and event.pressed and not event.echo:
		_on_key(event)


func _on_mouse_button(event: InputEventMouseButton) -> void:
	match event.button_index:
		MOUSE_BUTTON_WHEEL_UP:
			rig.zoom(-1)
		MOUSE_BUTTON_WHEEL_DOWN:
			rig.zoom(1)
		MOUSE_BUTTON_RIGHT when event.pressed:
			if _mode != &"":
				_end_mode()
			else:
				var order := selection.order_for_click(entity_at(event.position), rig.ground_at(event.position))
				if not order.is_empty():
					Session.send_order(order)
		MOUSE_BUTTON_LEFT when event.pressed:
			if _mode != &"":
				_use_spot(event.position, event.shift_pressed)
			else:
				_drag_from = event.position
		MOUSE_BUTTON_LEFT:
			if _drag_from != Vector2.INF:
				_finish_select(event.position, event.shift_pressed)
				_drag_from = Vector2.INF


func _on_key(event: InputEventKey) -> void:
	match event.keycode:
		KEY_ESCAPE:
			_end_mode()
		KEY_A when not selection.my_units().is_empty():
			_begin(&"attack_move", &"")
		KEY_S when not selection.my_units().is_empty():
			Session.send_order({type = &"stop", units = selection.my_units()})
		_:
			if event.keycode >= KEY_0 and event.keycode <= KEY_9:
				if event.ctrl_pressed:
					selection.save_group(event.keycode - KEY_0)
				else:
					selection.recall_group(event.keycode - KEY_0)


func _finish_select(to: Vector2, adding: bool) -> void:
	if _drag_from.distance_to(to) < DRAG_START:
		var id := entity_at(to)
		if adding and id >= 0 and selection.is_mine(id):
			selection.add([id])
		elif not adding:
			selection.pick([id] if id >= 0 else [])
		return
	var box := Rect2(_drag_from, to - _drag_from).abs()
	var inside := _views.keys().filter(func(id: int) -> bool: return box.has_point(_on_screen(id)))
	selection.pick_box(inside)


# --- Picking a spot on the ground ---

func _begin(mode: StringName, def_id: StringName) -> void:
	_end_mode()
	_mode = mode
	_mode_def = def_id
	if mode == &"build":
		_ghost = MeshInstance3D.new()
		var box := BoxMesh.new()
		box.size = Vector3(defs.building(def_id).size, 0.5, defs.building(def_id).size)
		_ghost.mesh = box
		_ghost.material_override = EntityView.material(Color(1, 1, 1, 0.45), true)
		add_child(_ghost)
	_vines.show_reach(mode in [&"build", &"sprout"])
	var what := {&"build": "Choose where to build.", &"flag": "Choose where to plant the flag.",
			&"sprout": "Choose where to plant the sprout.", &"paratroop": "Choose where to drop them.",
			&"attack_move": "Choose where to attack."}
	hud.say(what[mode] + " Esc cancels.")


func _end_mode() -> void:
	_mode = &""
	_vines.show_reach(false)
	if _ghost != null:
		_ghost.queue_free()
		_ghost = null


func _use_spot(screen: Vector2, again: bool) -> void:
	var pos := rig.ground_at(screen)
	match _mode:
		&"build":
			Session.send_order({type = &"build", units = selection.my_units(), def = _mode_def, pos = _snap(pos)})
		&"flag":
			Session.send_order({type = &"flag", pos = pos})
		&"sprout":
			Session.send_order({type = &"sprout", pos = pos})
		&"paratroop":
			Session.send_order({type = &"paratroop", units = selection.can_drop(), pos = pos})
		&"attack_move":
			var target := entity_at(screen)
			if target >= 0 and selection.is_enemy(target):
				Session.send_order({type = &"attack", units = selection.my_units(), target = target,
						pos = state.entities[target].pos})
			else:
				Session.send_order({type = &"attack_move", units = selection.my_units(), pos = pos})
	if not again:
		_end_mode()


func _move_ghost() -> void:
	if _ghost != null:
		var pos := _snap(rig.ground_at(get_viewport().get_mouse_position()))
		_ghost.position = Vector3(pos.x, 0.25, pos.y)


func _snap(pos: Vector2) -> Vector2:
	var def := defs.building(_mode_def)
	if def.role == "resource":
		for e: ClientState.Seen in state.entities.values():
			if e.def_id == &"deposit" and e.pos.distance_to(pos) < 2.0:
				return e.pos
	return NavGrid.snapped_center(pos, int(def.size))


# --- Things on the map ---

## What is drawn under a point on the screen, or -1.
func entity_at(screen: Vector2) -> int:
	var best := -1
	var best_score := 1.0
	var right := rig.camera.global_basis.x
	for id in _views:
		var view := _views[id]
		var middle := view.position + Vector3.UP * view.height * 0.4
		var reach := view.radius * 1.15 + 0.15
		var edge := rig.camera.unproject_position(middle + right * reach)
		var score := _on_screen(id).distance_to(screen) / maxf(edge.distance_to(_on_screen(id)), 1.0)
		if score < best_score:
			best = id
			best_score = score
	return best


func _on_screen(id: int) -> Vector2:
	var view := _views[id]
	return rig.camera.unproject_position(view.position + Vector3.UP * view.height * 0.4)


func _show(id: int) -> void:
	if _views.has(id):
		_views[id].queue_free()
	var e := state.entities[id]
	var view := EntityView.make(e.def_id, defs, e.side)
	view.position = Vector3(e.pos.x, 0, e.pos.y)
	add_child(view)
	if not e.finished:
		view.add_site(e.pos, state.map_size)
	_views[id] = view
	view.set_selected(selection.ids.has(id))


func _hide(id: int, _died: bool) -> void:
	if _views.has(id):
		_views[id].queue_free()
		_views.erase(id)


func _mark_selected() -> void:
	for id in _views:
		_views[id].set_selected(selection.ids.has(id))


func _draw_overlay() -> void:
	var canvas := hud.overlay
	for id in _views:
		var e := state.entities[id]
		if e.def_id == &"deposit" or e.remembered or (e.hp >= 0.999 and not selection.ids.has(id)):
			continue
		var view := _views[id]
		var at := rig.camera.unproject_position(view.position + Vector3.UP * (view.height + 0.5))
		var width := 24.0 + 12.0 * view.radius
		var bar := Rect2(at - Vector2(width / 2, 2), Vector2(width, 4))
		canvas.draw_rect(bar, Color(0, 0, 0, 0.7))
		canvas.draw_rect(Rect2(bar.position, Vector2(width * e.hp, 4)), Color.GREEN.lerp(Color.RED, 1.0 - e.hp))
		if e.shield > 0.0:
			canvas.draw_rect(Rect2(bar.position - Vector2(0, 3), Vector2(width * e.shield, 2)), Color.SKY_BLUE)
	for id: int in selection.my_buildings():
		var rally: Vector2 = state.own.get("buildings", {}).get(id, {}).get("rally", Vector2.INF)
		if rally != Vector2.INF:
			canvas.draw_line(_on_screen(id), rig.camera.unproject_position(Vector3(rally.x, 0, rally.y)), Color.WHITE)
	if _drag_from != Vector2.INF:
		var to := canvas.get_viewport().get_mouse_position()
		if _drag_from.distance_to(to) >= DRAG_START:
			canvas.draw_rect(Rect2(_drag_from, to - _drag_from).abs(), Color.WHITE, false)


func _make_world(map: MapData) -> void:
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-55, -40, 0)
	sun.shadow_enabled = true
	add_child(sun)
	var sky := WorldEnvironment.new()
	sky.environment = Environment.new()
	sky.environment.background_mode = Environment.BG_COLOR
	sky.environment.background_color = Color.BLACK
	sky.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	sky.environment.ambient_light_color = Color.WHITE
	sky.environment.ambient_light_energy = 0.4
	add_child(sky)
	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2.ONE * map.size
	ground.mesh = plane
	ground.material_override = EntityView.material(Color(0.32, 0.36, 0.28))
	ground.position = Vector3(map.size / 2.0, 0, map.size / 2.0)
	add_child(ground)
	var rocks := MultiMeshInstance3D.new()
	rocks.multimesh = MultiMesh.new()
	rocks.multimesh.transform_format = MultiMesh.TRANSFORM_3D
	rocks.multimesh.mesh = BoxMesh.new()
	rocks.multimesh.instance_count = map.blocked.size()
	for i in map.blocked.size():
		var cell := map.blocked[i]
		var tall := 1.0 + 0.6 * fposmod(sin(cell.x * 12.9 + cell.y * 78.2) * 43758.5, 1.0)
		rocks.multimesh.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3(1, tall, 1)),
				Vector3(cell.x + 0.5, tall / 2, cell.y + 0.5)))
	rocks.material_override = EntityView.material(Color(0.42, 0.38, 0.34))
	add_child(rocks)


func _leave(message: String) -> void:
	Session.leave()
	preload("res://src/ui/menu.gd").notice = message
	get_tree().change_scene_to_file.call_deferred("res://src/ui/menu.tscn")
