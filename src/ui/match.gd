extends Node3D
## The match on screen: draws what ClientState knows and turns input into orders.

const GAIN_SECONDS := 1.1
const DRAG_START := 10.0
const CROWD := 160

var state: ClientState
var defs: Defs
var selection: Selection
var rig := CameraRig.new()
var hud: Hud
var _views: Dictionary[int, EntityView] = {}
## Fallen, but not gone yet.
var _dying: Array[EntityView] = []
var _shots := Shots.new()
var _sound: MatchSound
var _mode: StringName = &""
var _mode_def: StringName = &""
var _ghost: Placement
var _ghost_problem := ""
## A wall being laid, where it starts once the mouse is down, and what it was last worked out for.
var _wall: WallGhost
var _wall_from := Vector2.INF
var _wall_at: Array = []
var _walls_changed := false
## What the mouse is over, looked up a few times a second.
var _hovered := -1
var _mouse := Vector2.ZERO
var _hover_wait := 0.0
## Left-click ripples and earnings floating up: {at, age, text}.
var _ripples: Array[Dictionary] = []
## Sums rising from the buildings they came in at.
var _gains: Array[Dictionary] = []
var _loaded: Dictionary[int, bool] = {}
var _face := Style.font(700)
var _roots: RootView
var _ropes := Ropes.new()
var _soils: Array[ShaderMaterial] = []
var _map: MapData
var _drag_from := Vector2.INF
## Who was under the mouse as it went down: they may have walked on before it comes up.
var _pressed := -1
## Whether Shift has already placed a building since the current one was chosen, so the last one waits its turn too.
var _chained := false


func _ready() -> void:
	state = Session.state
	defs = Defs.load_all()
	selection = Selection.new(state, defs, Session.info.sides, Session.my_side())
	selection.hands = Session.info.hands
	selection.side_taken.connect(_play_as)
	_map = MapGen.generate(Session.info.map_seed, Session.info.sides.size())
	_make_world()
	rig.map_size = _map.size
	add_child(rig)
	rig.look_at_spot(_map.starts[Session.my_side()])
	var fog := FogView.new(state)
	rig.camera.add_child(fog)
	fog.position.z = -1.0
	_roots = RootView.new(state, defs, Session.info.sides, Session.my_side(), _soils)
	add_child(_roots)
	add_child(_ropes)
	add_child(_shots)
	hud = Hud.new(selection)
	hud.minimap.state = state
	hud.minimap.rig = rig
	hud.minimap.fog = fog.texture
	hud.minimap.ground = Terrain.chart(_map)
	add_child(hud)
	hud.wants_spot.connect(_begin)
	hud.order.connect(Session.send_order)
	hud.look.connect(_look_at)
	hud.leave.connect(_leave.bind(""))
	hud.overlay.draw.connect(_draw_overlay)
	Session.session_ended.connect(_leave)
	state.shown.connect(_show)
	state.gone.connect(_hide)
	state.mined.connect(func(id: int) -> void:
		_show(id)
		_shots.quake(_views[id].position, _views[id].radius * 0.8, 0.7))
	state.gained.connect(func(id: int, pos: Vector2, amount: int, core: bool) -> void:
		var high: float = _views[id].lift + _views[id].height * 0.8 if _views.has(id) else 2.0
		_gains.append({at = Vector3(pos.x, high, pos.y), age = 0.0, text = "+%d" % amount, color = Style.CORE if core else Style.GOLD_BRIGHT}))
	state.fired.connect(func(id: int) -> void:
		if _views.has(id):
			_views[id].attacked())
	selection.changed.connect(_mark_selected)
	for id in state.entities:
		_show(id)
	_sound = MatchSound.new(state, defs, selection, rig, hud, _views)
	add_child(_sound)


func _process(delta: float) -> void:
	var crowded := _views.size() > CROWD
	_shots.detail = 0.45 if crowded else 1.0
	for id in _views:
		var view := _views[id]
		var e := state.entities[id]
		var at := state.position_at(id, state.now)
		view.position = Vector3(at.x, 0, at.y)
		var progress := 1.0
		if not e.finished:
			var known: Dictionary = state.own.get("buildings", {}).get(id, {})
			progress = clampf(known.get("progress", (e.hp - 0.1) / 0.9), 0.0, 0.99)
		var shake := view.set_change(e.changing and not e.remembered, e.anchored, delta)
		view.set_progress(progress)
		view.set_arrival(e, state.now)
		view.feel(e.hp + e.shield)
		# Out of sight, out of mind: only what is on the screen gets animated.
		var on_screen := rig.camera.is_position_in_frustum(view.position + Vector3.UP) \
				or rig.camera.is_position_in_frustum(view.position + Vector3.UP * (view.lift + view.height))
		if on_screen:
			if shake > 0.0:
				_shots.quake(view.position, view.radius, shake)
			# In a big crowd each one moves every other frame, which nobody can see.
			var hauled := _hauled_by(id) if e.working and view.motion != null else -1
			if view.motion != null:
				view.motion.hauling = hauled >= 0
			if hauled >= 0:
				_ropes.pull(view, _views[hauled])
			if not crowded or (id + Engine.get_process_frames()) % 2 == 0:
				view.animate(delta * (2.0 if crowded else 1.0), e.facing, e.working and not e.remembered)
		if on_screen and view.workshop != null:
			for puff: Array in view.workshop.take():
				_shots.fume(puff[0], view.on_model(puff[1]))
		if view.loose(on_screen):
			var target := _aimed_at(id)
			_shots.fire(view, view.weapon, target)
			_sound.struck(id, target)
		if selection.is_unit(id):
			view.set_carrying(e.carrying)
			_watch_load(id, e.carrying)
	_ropes.tidy()
	for view in _dying:
		view.animate(delta, 0.0)
		if view.motion is FlyerMotion:
			if view.motion.is_falling() and (Engine.get_process_frames() + view.get_instance_id()) % 4 == 0:
				_shots.fume(&"spores" if view.is_alive() else &"smoke", view.chest() + view.motion.fallen())
			if view.motion.has_crashed():
				_shots.crash(view.position, view.radius, view.is_alive())
		if view.is_gone():
			view.queue_free()
	_dying = _dying.filter(func(view: EntityView) -> bool: return not view.is_gone())
	rig.at_play = not hud.menu_open()
	_move_ghost()
	if _walls_changed:
		_join_walls()
	_look_under_mouse(delta)
	for gain in _gains:
		gain.age += delta
	_gains = _gains.filter(func(gain: Dictionary) -> bool: return gain.age < GAIN_SECONDS)
	for ripple in _ripples:
		ripple.age += delta
	_ripples = _ripples.filter(func(ripple: Dictionary) -> bool: return ripple.age < (0.3 if ripple.text == "" else 1.2))
	hud.overlay.queue_redraw()


func _input(event: InputEvent) -> void:
	if event is InputEventMouse:
		_mouse = event.position
		# Seen here too when the mouse has moved over the console.
		rig.drag_to(_mouse)
		if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_MIDDLE and not event.pressed:
			rig.let_go()
		if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT and not event.pressed and _wall_from != Vector2.INF:
			_use_spot(event.position, event.shift_pressed)
			_wall_from = Vector2.INF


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
		MOUSE_BUTTON_MIDDLE when event.pressed:
			rig.grab(event.position)
		MOUSE_BUTTON_RIGHT when event.pressed:
			if _mode != &"":
				_end_mode()
			else:
				var target := entity_at(event.position)
				var order := selection.order_for_click(target, _ground(event.position))
				if not order.is_empty():
					Session.send_order(order)
					_show_order(order, target)
		MOUSE_BUTTON_LEFT when event.pressed:
			_ripples.append({at = event.position, age = 0.0, text = ""})
			if _wall != null:
				_wall_from = _snap(_ground(event.position))
			elif _mode != &"":
				_use_spot(event.position, event.shift_pressed)
			elif event.double_click or event.ctrl_pressed:
				_pick_kind(entity_at(event.position))
			else:
				_drag_from = event.position
				_pressed = entity_at(event.position)
		MOUSE_BUTTON_LEFT:
			if _drag_from != Vector2.INF:
				_finish_select(event.position, event.shift_pressed)
				_drag_from = Vector2.INF


func _on_key(event: InputEventKey) -> void:
	if event.alt_pressed or event.meta_pressed:
		return
	var number := event.keycode - KEY_0
	if number >= 0 and number <= 9:
		if event.ctrl_pressed and event.shift_pressed:
			selection.grow_group(number)
		elif event.ctrl_pressed:
			selection.save_group(number)
		elif selection.recall_group(number):
			rig.look_at_spot(selection.middle())
		return
	if event.keycode >= KEY_F1 and event.keycode <= KEY_F8:
		if event.ctrl_pressed:
			rig.save_spot(event.keycode - KEY_F1)
			hud.say("View saved. F%d brings you back." % (event.keycode - KEY_F1 + 1))
		else:
			rig.recall_spot(event.keycode - KEY_F1)
		return
	# Ctrl with the top row is for what a whole race can do. There is one of those so far.
	if event.ctrl_pressed and event.keycode in [KEY_Q, KEY_W, KEY_E, KEY_R, KEY_T]:
		if event.keycode == KEY_Q:
			hud.use_skill()
		return
	if event.keycode >= KEY_A and event.keycode <= KEY_Z \
			and hud.press_key(OS.get_keycode_string(event.keycode), event.shift_pressed or event.ctrl_pressed):
		return
	match event.keycode:
		KEY_ESCAPE:
			if _mode != &"":
				_end_mode()
			elif hud.close_screen():
				pass
			elif hud.menu_open() or not hud.close_build():
				hud.toggle_menu()
		KEY_I:
			hud.next_idle()
		KEY_QUOTELEFT, KEY_ASCIITILDE:
			selection.pick_army()
		KEY_TAB:
			selection.next_kind()
		KEY_SPACE:
			_look_at(selection.middle())
		KEY_BACKSPACE:
			_look_at(selection.next_base())
		KEY_N:
			_look_at(_sound.alert_at)
		KEY_F9:
			hud.toggle_screen(&"goals")
		KEY_F10:
			hud.toggle_menu()
		KEY_F11:
			hud.toggle_screen(&"scores")
		KEY_F12:
			hud.toggle_screen(&"help")


## Moves the camera, unless there is nowhere to go.
func _look_at(spot: Vector2) -> void:
	if spot != Vector2.INF:
		rig.look_at_spot(spot)


func _finish_select(to: Vector2, adding: bool) -> void:
	if _drag_from.distance_to(to) < DRAG_START:
		var id := _pressed if _views.has(_pressed) else entity_at(to)
		if adding and id >= 0 and selection.is_mine(id):
			selection.add([id])
		elif not adding:
			selection.pick([id] if id >= 0 else [])
		return
	var box := Rect2(_drag_from, to - _drag_from).abs()
	var inside := _views.keys().filter(func(id: int) -> bool: return Picking.touches(box, _outline(id)))
	selection.pick_box(inside)


## Where something is shooting. The host doesn't say, but it always faces its target, so it is
## whatever stands closest to that line.
func _aimed_at(id: int) -> Vector3:
	var view := _views[id]
	var e := state.entities[id]
	var def := defs.unit(e.def_id)
	if def.is_empty():
		def = defs.building(e.def_id)
	var from := Vector2(view.position.x, view.position.z)
	var ahead := Vector2.from_angle(e.facing)
	var best: EntityView = null
	var least := INF
	for other: EntityView in _views.values() + _dying:
		if other == view or not _fights(view.side, other.side):
			continue
		var gap := Vector2(other.position.x, other.position.z) - from
		var along := gap.dot(ahead)
		if along <= 0.0 or along > def.range + view.radius + other.radius + 1.5:
			continue
		var off := maxf(0.0, absf(gap.cross(ahead)) - other.radius * 0.5) + along * 0.03
		if off < least and off < other.radius + 0.8:
			best = other
			least = off
	if best != null:
		return best.chest()
	var spot: Vector2 = from + ahead * def.range * 0.8
	return Vector3(spot.x, 0.8, spot.y)


func _fights(side: int, other: int) -> bool:
	if side < 0 or other < 0:
		return side != other
	return selection.sides[side].team != selection.sides[other].team


# --- Picking a spot on the ground ---

func _begin(mode: StringName, def_id: StringName) -> void:
	_end_mode()
	_mode = mode
	_mode_def = def_id
	_chained = false
	if mode == &"build" and defs.building(def_id).role == "wall":
		_wall = WallGhost.new(def_id, defs, Session.my_side())
		add_child(_wall)
	elif mode == &"build":
		_ghost = Placement.new(def_id, defs, Session.my_side())
		add_child(_ghost)
	_roots.show_reach(mode in [&"build", &"sprout"])
	var what := {&"build": "Choose where to build.", &"flag": "Choose where to plant the flag.",
			&"sprout": "Choose where to plant the sprout.", &"paratroop": "Choose where to drop them.",
			&"attack_move": "Choose where to attack.", &"move": "Choose where to go.",
			&"defend": "Choose what place to defend.", &"patrol": "Choose where to patrol to.",
			&"guard": "Choose whom to guard.", &"repair": "Choose what to repair.", &"dummy": "Choose where to put the dummy."}
	hud.say(("Hold the mouse button and drag to lay a wall." if _wall != null else what[mode]) + " Esc cancels.")


func _end_mode() -> void:
	_mode = &""
	_roots.show_reach(false)
	if _ghost != null:
		_ghost.queue_free()
		_ghost = null
	if _wall != null:
		_wall.queue_free()
		_wall = null
	_wall_from = Vector2.INF
	_wall_at = []


func _use_spot(screen: Vector2, again: bool) -> void:
	var pos := _ground(screen)
	var order := {}
	match _mode:
		&"build":
			order = {type = &"build", units = selection.my_units(), def = _mode_def, pos = _snap(pos),
					queued = _chained or again}
			if _wall_from != Vector2.INF:
				order.pos = _wall_from
				order.to = _snap(pos)
			_chained = _chained or again
		&"dummy":
			order = {type = &"dummy", pos = pos}
		&"flag":
			order = {type = &"flag", pos = pos}
		&"sprout":
			order = {type = &"sprout", pos = pos}
		&"paratroop":
			order = {type = &"paratroop", units = selection.can_drop(), pos = pos}
		&"move", &"defend", &"patrol":
			order = {type = _mode, units = selection.my_units(), pos = pos}
		&"guard":
			var ward := entity_at(screen)
			if not selection.can_guard(ward):
				hud.say("Choose one of your own or an ally's.")
				return
			order = {type = &"guard", units = selection.my_units(), target = ward}
		&"repair":
			var broken := entity_at(screen)
			if broken < 0 or not selection.needs_mending(broken):
				hud.say("Choose a damaged building or machine.")
				return
			order = {type = &"repair", units = selection.skilled("repairs").filter(func(id: int) -> bool: return id != broken), target = broken}
		&"attack_move":
			var target := entity_at(screen)
			if target >= 0 and selection.is_enemy(target):
				order = {type = &"attack", units = selection.my_units(), target = target,
						pos = state.entities[target].pos}
			else:
				order = {type = &"attack_move", units = selection.my_units(), pos = pos}
	Session.send_order(order)
	_show_order(order)
	if not again:
		_end_mode()


func _move_ghost() -> void:
	if _wall != null:
		_move_wall()
	if _ghost != null:
		var pos := _snap(_ground(_mouse))
		_ghost.position = Vector3(pos.x, 0, pos.y)
		var me: Dictionary = Session.info.sides[Session.my_side()]
		_ghost_problem = Placement.problem(state, defs, _map, StringName(me.race), Session.my_side(), _mode_def, pos)
		_ghost.show_allowed(_ghost_problem == "")


## A wall takes some working out, so only when the mouse is over another metre, or once in a while.
func _move_wall() -> void:
	var to := _snap(_ground(_mouse))
	var from := _wall_from if _wall_from != Vector2.INF else to
	var now := [from, to, Time.get_ticks_msec() / 250]
	if now == _wall_at:
		return
	_wall_at = now
	var race := StringName(Session.info.sides[Session.my_side()].race)
	_wall.stretch(from, to, func(pos: Vector2) -> String:
		return Placement.problem(state, defs, _map, race, Session.my_side(), _mode_def, pos), state.own.get("ore", 0.0))
	_ghost_problem = _wall.problem


## Makes walls run on into each other. A wall of someone else's stands on its own.
func _join_walls() -> void:
	_walls_changed = false
	var cells: Dictionary[int, Dictionary] = {}
	var walls: Array[int] = []
	for id in _views:
		if defs.building(state.entities[id].def_id).get("role") == "wall":
			walls.append(id)
			cells.get_or_add(_views[id].side, {})[Vector2i(state.entities[id].pos.floor())] = true
	for id in walls:
		_views[id].join(WallJoins.sides(cells[_views[id].side], Vector2i(state.entities[id].pos.floor())))


# --- Showing what a click did ---

## Marks where an order went: green to move, red to attack, gold for work.
func _show_order(order: Dictionary, target := -1) -> void:
	_move_ghost()
	_sound.ordered(order, _ghost_problem)
	var color := ClickMarker.WORK
	match order.type:
		&"move", &"defend", &"patrol", &"guard":
			color = ClickMarker.MOVE
		&"attack", &"attack_move":
			color = ClickMarker.ATTACK
	var pos: Vector2 = order.get("pos", Vector2.INF)
	var size := 3.4 * rig.zoom_share()
	target = order.get("target", target if order.type == &"rally" else -1)
	target = selection.meant(target)
	if _views.has(target):
		pos = Vector2(_views[target].position.x, _views[target].position.z)
		size = maxf(size, _views[target].radius * 3.4)
		_views[target].blink()
	if pos != Vector2.INF:
		add_child(ClickMarker.make(pos, color, size))


## Everything of one kind on the screen, as a double-click asks for.
func _pick_kind(id: int) -> void:
	selection.reach_for(id)
	if id < 0 or not selection.is_mine(id):
		return
	var kind := state.entities[id].def_id
	var screen := get_viewport().get_visible_rect()
	selection.pick(_views.keys().filter(func(other: int) -> bool:
		return selection.is_mine(other) and state.entities[other].def_id == kind and screen.has_point(_on_screen(other))))


func _look_under_mouse(delta: float) -> void:
	_hover_wait -= delta
	if _hover_wait > 0.0:
		return
	_hover_wait = 0.08
	var over_ui := get_viewport().gui_get_hovered_control() != null
	var now := -1 if over_ui or _ghost != null or _wall != null else entity_at(_mouse)
	if now != _hovered:
		if _views.has(_hovered):
			_views[_hovered].set_hovered(false)
		_hovered = now
		if _views.has(_hovered):
			_views[_hovered].set_hovered(true)
	var kind := "arrow"
	if over_ui:
		pass
	elif _mode == &"attack_move":
		kind = "attack"
	elif _mode != &"":
		kind = "target"
	elif now >= 0 and not selection.my_units().is_empty():
		match selection.order_for_click(now, Vector2.ZERO).get("type"):
			&"attack":
				kind = "attack"
			&"gather", &"repair", &"join":
				kind = "gather"
	Style.point(kind)


## Floats the amount up when one of the player's workers hands in its load.
func _watch_load(id: int, carrying: bool) -> void:
	if _loaded.get(id, false) and not carrying and selection.is_mine(id):
		_ripples.append({at = _views[id].position + Vector3.UP * 1.6, age = 0.0, text = "+%d" % defs.unit(state.entities[id].def_id).get("load", 0)})
	_loaded[id] = carrying


func _snap(pos: Vector2) -> Vector2:
	var def := defs.building(_mode_def)
	if def.role in ["resource", "core"]:
		for e: ClientState.Seen in state.entities.values():
			if Defs.DEPOSITS.has(e.def_id) and e.pos.distance_to(pos) < 2.0:
				return e.pos
	return NavGrid.snapped_center(pos, int(def.size))


# --- Things on the map ---

## The spot on the map under a point on the screen, or the nearest one when that is past the edge.
func _ground(screen: Vector2) -> Vector2:
	return rig.ground_at(screen).clamp(Vector2.ONE * 0.5, Vector2.ONE * (_map.size - 0.5))


## What is drawn under a point on the screen, or -1.
func entity_at(screen: Vector2) -> int:
	var from := rig.camera.project_ray_origin(screen)
	var way := rig.camera.project_ray_normal(screen)
	return selection.meant(Picking.at(screen, _views.keys().map(func(id: int) -> Dictionary:
		var thing := _outline(id)
		if not thing.unit and _views[id].radius >= 1.0:
			thing.hit = _views[id].struck(from, way)
		return thing)))


## How something looks on the screen, for Picking.
func _outline(id: int) -> Dictionary:
	var view := _views[id]
	var side := view.position + Vector3.UP * (view.lift + view.height * 0.4) + rig.camera.global_basis.x * (view.radius * 1.15 + 0.15)
	return {
		id = id,
		feet = rig.camera.unproject_position(view.position + Vector3.UP * view.lift),
		head = rig.camera.unproject_position(view.position + Vector3.UP * (view.lift + view.height * 0.95)),
		half = rig.camera.unproject_position(side).distance_to(_on_screen(id)),
		unit = selection.is_unit(id),
	}


func _on_screen(id: int) -> Vector2:
	var view := _views[id]
	return rig.camera.unproject_position(view.position + Vector3.UP * (view.lift + view.height * 0.4))


func _show(id: int) -> void:
	var e := state.entities[id]
	var view := EntityView.make(e.def_id, defs, e.side, e.left)
	if _views.has(id):
		view.take_over(_views[id])
		_views[id].queue_free()
	view.position = Vector3(e.pos.x, 0, e.pos.y)
	add_child(view)
	if not e.finished:
		view.add_site()
	_views[id] = view
	_walls_changed = _walls_changed or defs.building(e.def_id).get("role") == "wall"
	_paint_ring(id)
	view.set_selected(selection.ids.has(id))


func _paint_ring(id: int) -> void:
	_views[id].set_ring_color(ClickMarker.MOVE if selection.is_mine(id) else ClickMarker.ATTACK if selection.is_enemy(id) else ClickMarker.WORK)


## In a sandbox: another race is the player's own from now on.
func _play_as(side: int) -> void:
	_end_mode()
	Session.play_as(side)
	_roots.play_as(side)
	for id in _views:
		_paint_ring(id)


func _hide(id: int, died: bool) -> void:
	if _views.has(id):
		if died and state.entities[id].finished:
			_views[id].die()
			_dying.append(_views[id])
		else:
			_views[id].queue_free()
		_views.erase(id)
		_loaded.erase(id)
		_walls_changed = _walls_changed or defs.building(state.entities[id].def_id).get("role") == "wall"


## The dwarven building this worker is pulling out of the ground, or -1.
func _hauled_by(id: int) -> int:
	var worker := state.entities[id]
	if selection.sides[worker.side].race != "dwarf":
		return -1
	var best := -1
	var least := Construction.HAUL_REACH + 1.0
	for other in _views:
		var site := state.entities[other]
		# One that digs beside it faces its crystals instead.
		if site.side == worker.side and not site.finished \
				and Vector2.from_angle(worker.facing).dot(worker.pos.direction_to(site.pos)) > 0.95:
			var gap := site.pos.distance_to(worker.pos) - _views[other].radius
			if gap < least:
				least = gap
				best = other
	return best


func _mark_selected() -> void:
	for id in _views:
		_views[id].set_selected(selection.ids.has(id))


func _draw_overlay() -> void:
	var canvas := hud.overlay
	for id in _views:
		var e := state.entities[id]
		if Defs.DEPOSITS.has(e.def_id) or e.remembered or (e.hp >= 0.999 and not selection.ids.has(id)):
			continue
		var view := _views[id]
		var at := rig.camera.unproject_position(view.position + Vector3.UP * (view.lift + view.height + 0.5))
		var width := 24.0 + 12.0 * view.radius
		var bar := Rect2(at - Vector2(width / 2, 2), Vector2(width, 4))
		canvas.draw_rect(bar.grow(1.5), Color(Style.NIGHT, 0.85))
		canvas.draw_rect(Rect2(bar.position, Vector2(width * e.hp, 4)), Style.health_color(e.hp))
		if e.shield > 0.0:
			canvas.draw_rect(Rect2(bar.position - Vector2(0, 3), Vector2(width * e.shield, 2)), Style.CYAN)
	for id: int in selection.my_buildings():
		var rally: Vector2 = state.own.get("buildings", {}).get(id, {}).get("rally", Vector2.INF)
		if rally != Vector2.INF:
			canvas.draw_line(_on_screen(id), rig.camera.unproject_position(Vector3(rally.x, 0, rally.y)), Color(Style.CYAN, 0.8), 2.0, true)
	_draw_stocks(canvas)
	for gain in _gains:
		# Shoots up, slows down and fades.
		var share: float = gain.age / GAIN_SECONDS
		var size := roundi(19.0 * (1.0 + 0.35 * sin(minf(share * 4.0, 1.0) * PI)))
		var spot := rig.camera.unproject_position(gain.at) - Vector2(40, 46.0 * (1.0 - pow(1.0 - share, 3.0)))
		_write(canvas, spot, gain.text, size, Color(gain.color, 1.0 - smoothstep(0.6, 1.0, share)))
	for ripple in _ripples:
		if ripple.text == "":
			var share: float = ripple.age / 0.3
			canvas.draw_arc(ripple.at, lerpf(3.0, 15.0, share), 0, TAU, 28, Color(Style.CYAN, 1.0 - share), 2.0, true)
		else:
			var spot := rig.camera.unproject_position(ripple.at) - Vector2(30, 34.0 * ripple.age)
			var fade := 1.0 - smoothstep(0.7, 1.2, ripple.age)
			canvas.draw_string_outline(_face, spot, ripple.text, HORIZONTAL_ALIGNMENT_CENTER, 60, 17, 6, Color(Style.NIGHT, fade))
			canvas.draw_string(_face, spot, ripple.text, HORIZONTAL_ALIGNMENT_CENTER, 60, 17, Color(Style.CYAN, fade))
	if _wall != null and _wall.problem == "" and _wall.pieces() > 1:
		canvas.draw_string_outline(_face, _mouse + Vector2(24, 8), _wall.note(), HORIZONTAL_ALIGNMENT_LEFT, -1, 16, 7, Style.NIGHT)
		canvas.draw_string(_face, _mouse + Vector2(24, 8), _wall.note(), HORIZONTAL_ALIGNMENT_LEFT, -1, 16, Style.GOLD_BRIGHT)
	if (_ghost != null or _wall != null) and _ghost_problem != "":
		var mouse := _mouse + Vector2(24, 8)
		canvas.draw_string_outline(_face, mouse, _ghost_problem, HORIZONTAL_ALIGNMENT_LEFT, -1, 16, 7, Style.NIGHT)
		canvas.draw_string(_face, mouse, _ghost_problem, HORIZONTAL_ALIGNMENT_LEFT, -1, 16, Style.WARNING)
	if _drag_from != Vector2.INF:
		var to := _mouse
		if _drag_from.distance_to(to) >= DRAG_START:
			canvas.draw_rect(Rect2(_drag_from, to - _drag_from).abs(), Color(Style.CYAN, 0.12))
			canvas.draw_rect(Rect2(_drag_from, to - _drag_from).abs(), Style.CYAN, false, 1.5)


## How much is left of each deposit, in front of it or of what stands on it.
func _draw_stocks(canvas: Control) -> void:
	var screen := canvas.get_viewport_rect().grow(40.0)
	for id in _views:
		var e := state.entities[id]
		if not Defs.DEPOSITS.has(e.def_id) or state.fog_level(e.pos) == 0:
			continue
		var at := rig.camera.unproject_position(_views[id].position + Vector3(0, 0, _views[id].radius + 0.9))
		if not screen.has_point(at):
			continue
		var full: int = Defs.DEPOSITS[e.def_id].stock
		var color := Style.CORE if Defs.DEPOSITS[e.def_id].holds == "core" else Style.GOLD
		_write(canvas, at + Vector2(-40, 5), stock_words(e.stock, full), 14, color if e.stock > 0 else Style.MUTED)


static func stock_words(stock: int, full: int) -> String:
	return "%d/%d" % [stock, full]


## Text with a dark edge, in the middle of 80 pixels from `spot`.
func _write(canvas: Control, spot: Vector2, text: String, size: int, color: Color) -> void:
	canvas.draw_string_outline(_face, spot, text, HORIZONTAL_ALIGNMENT_CENTER, 80, size, 6, Color(Style.NIGHT, color.a))
	canvas.draw_string(_face, spot, text, HORIZONTAL_ALIGNMENT_CENTER, 80, size, color)


func _make_world() -> void:
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-48, -40, 0)
	sun.light_color = Color("ffe6bf")
	sun.light_energy = 1.35
	sun.shadow_enabled = true
	add_child(sun)
	var sky := WorldEnvironment.new()
	var air := Environment.new()
	air.background_mode = Environment.BG_COLOR
	air.background_color = Color.BLACK
	air.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	air.ambient_light_color = Color("93a9e6")
	air.ambient_light_energy = 0.55
	air.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	air.glow_enabled = true
	air.glow_intensity = 0.5
	sky.environment = air
	add_child(sky)
	var ground := Terrain.new(_map)
	var meadow := Terrain.meadow(_map)
	add_child(ground)
	add_child(meadow)
	add_child(Terrain.trees(_map))
	_soils = [ground.material_override, meadow.multimesh.mesh.surface_get_material(0)]


func _leave(message: String) -> void:
	Style.point("arrow")
	Session.leave()
	preload("res://src/ui/menu.gd").notice = message
	get_tree().change_scene_to_file.call_deferred("res://src/ui/menu.tscn")
