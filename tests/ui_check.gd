extends Node
## Plays the game through its real window with simulated clicks and keys.
## Run: godot --path . res://tests/ui_check.tscn -- <folder for screenshots>
## Add a race (elf, dwarf or orc) for a shorter run with that race's own abilities.
## It gives itself money and speeds up time so every building and unit fits in about a minute.

## Not the usual port, so a real game can stay open meanwhile.
var port := 7790
const LIMIT_MSEC := 110000
## What must have been heard by the end of each run.
const HEARD := {
	&"human": [&"ui_click", &"ui_start", &"dig", &"human_build", &"human_built",
			&"human_trained", &"rally_flag", &"ui_rally", &"ui_menu_open", &"ui_menu_close", &"ui_page_open", &"ui_page_back",
			&"hit_bullet_metal", &"human_light_death", &"victory"],
	&"elf": [&"elf_build", &"elf_built", &"elf_trained", &"lifebloom", &"ui_spot_good"],
	&"dwarf": [&"dwarf_build", &"dwarf_built", &"dwarf_trained", &"detach", &"anchor", &"dwarf_iron_golem_step", &"dwarf_tower_step", &"dwarf_mech_start", &"dwarf_place"],
	&"orc": [&"orc_build", &"orc_building_land", &"orc_built", &"orc_trained", &"orc_pod_fall", &"orc_pod_land", &"paratroop"],
	&"dummy": [&"human_marksman", &"human_incinerator", &"human_atlas", &"elf_vineweaver", &"dwarf_longshot", &"burst_beam", &"impact_plasma", &"impact_fire", &"hit_dummy", &"human_mech_start", &"human_mech_stop"],
	&"menus": [&"ui_join", &"dig", &"deliver"],
}

var folder := "user://"
var failures := 0
var race: StringName = &"human"

var _helpers: Array[int] = []
## Launches and their impacts, and the longest time between the two in seconds. A hitch can only shorten it.
const LANDINGS := {&"human_demolisher": &"impact_fire", &"human_atlas": &"impact_plasma"}
var _launched: Dictionary[StringName, Vector2] = {}
var _flown: Dictionary[StringName, float] = {}


func _ready() -> void:
	AudioServer.set_bus_mute(0, true)
	if not OS.get_cmdline_user_args().is_empty():
		folder = OS.get_cmdline_user_args()[0]
	if OS.get_cmdline_user_args().size() > 1:
		race = StringName(OS.get_cmdline_user_args()[1])
		# One each, so that two of these can run side by side.
		port += 5 if race == &"menus" else 1 + Session.RACES.find(race)
	_play.call_deferred()


func _process(_delta: float) -> void:
	for shot: StringName in LANDINGS:
		var last: Vector2 = _launched.get(shot, Vector2.ZERO)
		var hits: int = Sound.heard.get(LANDINGS[shot], 0)
		if Sound.heard.get(shot, 0) > last.x:
			_launched[shot] = Vector2(Sound.heard[shot], Time.get_ticks_msec() / 1000.0)
			set_meta(shot, hits)
		elif last.y > 0.0 and hits > get_meta(shot):
			_flown[shot] = maxf(_flown.get(shot, 0.0), Time.get_ticks_msec() / 1000.0 - last.y)
			_launched[shot] = Vector2(last.x, 0.0)
	if Time.get_ticks_msec() > LIMIT_MSEC:
		print("FAIL: ran out of time")
		_finish(1)


func _play() -> void:
	get_window().set_flag(Window.FLAG_NO_FOCUS, true)
	get_window().size = Vector2i(1600, 900)
	Session.port = port
	Session.finder = GameFinder.new(port + 200)
	# Edge panning holds the mouse in the window, which would take it from whoever is using this PC.
	get_tree().node_added.connect(func(node: Node) -> void:
		if node is CameraRig:
			node.edge_pan = false)
	get_tree().current_scene = null  # or changing scene would delete this node
	get_tree().change_scene_to_file("res://src/ui/menu.tscn")
	await _frames(5)
	await _shot("1_menu")
	if race == &"menus":
		await _find_online()
		await _join_as_guest()
		await _play_computer()
		_check_sounds()
		print("%d failed" % failures)
		_finish(1 if failures > 0 else 0)
		return
	await _press("Host a match")
	await _frames(5)
	if race == &"dummy":
		await _practise()
		_check_sounds()
		print("%d failed" % failures)
		_finish(1 if failures > 0 else 0)
		return
	_helpers.append(OS.create_process(OS.get_executable_path(), ["--headless", "--path", ProjectSettings.globalize_path("res://"),
			"-s", "tests/net_check.gd", "--", "guest", str(port)]))
	await _until(func() -> bool: return Session.players.size() == 2, "guest joined")
	await _frames(5)
	for choice: OptionButton in get_tree().root.find_children("*", "OptionButton", true, false):
		if not choice.disabled and choice.get_item_text(0) == "Humans":
			choice.select(Session.RACES.find(race))
			choice.item_selected.emit(choice.selected)
	await _until(func() -> bool: return Session.players[0].race == race, "race chosen")
	await _frames(5)
	await _shot("2_lobby")
	await _press("Start match")
	await _until(func() -> bool: return _scene() == "match" and not Session.state.own.is_empty(), "match opened")
	var game := get_tree().current_scene
	var sim: Sim = Session._host.sim
	game.rig.edge_pan = false
	await _frames(20)
	await _shot("3_start")
	await _build_everything(game, sim)
	await _sweep_extractors(game, sim)
	await _shot("4_base")
	await _train_everything(game, sim)
	await _shot("5_army")
	await _lay_wall(game, sim)
	if race != &"human":
		Engine.time_scale = 1.0
		await call("_try_%s" % race, game, sim)
		_check_sounds()
		print("%d failed" % failures)
		_finish(1 if failures > 0 else 0)
		return
	await _shortcuts(game, sim)
	await _click_all_over(game, sim)
	await _dig_out(game, sim)
	await _controls(game, sim)
	await _battle(game, sim)
	_check_sounds()
	print("%d failed" % failures)
	_finish(1 if failures > 0 else 0)


## Buildings can be clicked at every corner and on the roof, and not on the grass beside them.
func _click_all_over(game: Node, sim: Sim) -> void:
	for id: StringName in [&"human_command_nexus", &"human_war_academy", &"human_aerospace_command"]:
		var building: Entity = _own(sim, id)[0]
		game.rig.look_at_spot(building.pos)
		await _frames(3)
		var half: float = building.def.size / 2.0
		var middle := Vector3(building.pos.x, 0, building.pos.y)
		for corner: Vector2 in [Vector2(-1, 1), Vector2(1, 1), Vector2(-1, -1), Vector2(1, -1)]:
			var screen: Vector2 = game.rig.camera.unproject_position(middle + Vector3(corner.x, 0, corner.y) * half * 0.9)
			var under: int = game.entity_at(screen)
			# Something else may stand in front of it, or on it.
			var hidden: bool = under >= 0 and under != building.id and (game.selection.is_unit(under) \
					or _hit(game, under, screen) < _hit(game, building.id, screen))
			if hidden:
				print("%s hides the corner %s of %s" % [game.state.entities[under].def_id, corner, id])
			check(under == building.id or hidden, "%s at its corner %s, not %d" % [id, corner, under])
		var beside: int = game.entity_at(game.rig.camera.unproject_position(middle + Vector3(0, 0, half + 0.8)))
		check(beside != building.id, "%s ends where it ends" % id)
		var roof: Vector2 = game.rig.camera.unproject_position(middle + Vector3(0, game._views[building.id].height * 0.6, 0))
		game.selection.pick([])
		await _click(roof)
		check(game.selection.ids == [building.id] or game.selection.is_unit(game.selection.ids[0]), "a click on the roof of %s" % id)
	await _key(KEY_ESCAPE)
	await _shot("k7_menu")
	await _key(KEY_ESCAPE)


## Nowhere on an extractor does the mouse find the deposit under it.
func _sweep_extractors(game: Node, sim: Sim) -> void:
	var view: Vector3 = game.rig.position
	for role: String in ["resource", "core"]:
		var building: Entity = _own(sim, game.defs.building_for(race, role))[0]
		game.rig.look_at_spot(building.pos)
		await _frames(3)
		var middle: Vector2 = game._on_screen(building.id)
		var found := {}
		for x in range(-120, 121, 8):
			for y in range(-120, 121, 8):
				var under: int = game.entity_at(middle + Vector2(x, y))
				if under >= 0:
					found[game.state.entities[under].def_id] = found.get(game.state.entities[under].def_id, 0) + 1
		check(found.get(building.def_id, 0) > 20, "the mouse finds %s" % building.def_id)
		check(not found.keys().any(func(id: StringName) -> bool: return Defs.DEPOSITS.has(id)), "but nothing under it: %s" % found)
		game.selection.pick([])
		await _click(middle)
		check(game.selection.ids.size() == 1 and (game.selection.ids[0] == building.id or game.selection.is_unit(game.selection.ids[0])),
				"a click selects %s" % building.def_id)
		await _shot("4c_%s" % role)
	await _click_on_crystals(game, sim)
	game.selection.pick([])
	game.rig.look_at_spot(Vector2(view.x, view.z))
	await _frames(3)


## The Worldcore's crystals stick out from under an enemy's extractor. A click on them attacks the extractor.
func _click_on_crystals(game: Node, sim: Sim) -> void:
	var core: Entity = sim.entities.values().filter(func(e: Entity) -> bool: return e.def_id == &"worldcore")[0]
	var built := sim.spawn(&"human_core_extractor", 1, core.pos)
	var scout := sim.spawn(&"human_interceptor", 0, core.pos + Vector2(6, -6))
	scout.max_hp = 100000.0
	scout.hp = scout.max_hp
	game.rig.look_at_spot(core.pos)
	await _until(func() -> bool: return Session.state.entities.has(built.id), "an extractor on the Worldcore")
	await _frames(3)
	game.selection.pick([scout.id])
	var middle: Vector2 = game._on_screen(core.id)
	var found := {}
	for x in range(-120, 121, 8):
		for y in range(-120, 121, 8):
			if _hit(game, core.id, middle + Vector2(x, y)) < EntityView.ON_GROUND:
				var under: int = game.entity_at(middle + Vector2(x, y))
				if under < 0 or not game.selection.is_unit(under):
					var order: Dictionary = game.selection.order_for_click(under, core.pos)
					var what := "%s %d" % [order.type, order.get("target", -1)]
					found[what] = found.get(what, 0) + 1
	check(found.keys() == ["attack %d" % built.id], "every click on its crystals attacks the extractor: %s" % found)
	sim.remove(built.id)
	sim.remove(scout.id)


## A deposit looks emptier the more is taken, and can still be clicked when nothing is left.
func _dig_out(game: Node, sim: Sim) -> void:
	var free: Array = sim.entities.values().filter(func(e: Entity) -> bool: return e.def_id == &"deposit" \
			and not sim.structures.any(func(other: Entity) -> bool: return other != e and other.pos.distance_to(e.pos) < 1.0))
	var home: Vector2 = _own(sim, &"human_command_nexus")[0].pos
	free.sort_custom(func(a: Entity, b: Entity) -> bool: return a.pos.distance_to(home) < b.pos.distance_to(home))
	var deposit: Entity = free[0]
	var scout := sim.spawn(&"human_interceptor", 0, deposit.pos + Vector2(4, -3))
	scout.max_hp = 100000.0
	scout.hp = scout.max_hp
	var before := deposit.stock
	game.rig.look_at_spot(deposit.pos)
	for left in [2, 1, 0]:
		deposit.stock = deposit.def.stock * left / 3.0
		await _until(func() -> bool: return Session.state.entities[deposit.id].left == left, "%d thirds left" % left)
		await _frames(30)
		var under: int = game.entity_at(game.rig.camera.unproject_position(Vector3(deposit.pos.x, 0.2, deposit.pos.y)))
		check(under == deposit.id
				or game.selection.is_unit(under), "it can still be clicked")
		await _shot("k8_deposit_%d" % left)
	deposit.stock = before
	sim.remove(scout.id)


func _hit(game: Node, id: int, screen: Vector2) -> float:
	return game._views[id].struck(game.rig.camera.project_ray_origin(screen), game.rig.camera.project_ray_normal(screen))


## Alone in a match: puts up an attack dummy, attacks it, then times a big fight.
func _practise() -> void:
	await _press("Add computer")
	await _frames(5)
	await _shot("d_lobby")
	await _press("Start sandbox")
	await _until(func() -> bool: return _scene() == "match" and not Session.state.own.is_empty(), "match opened")
	var game := get_tree().current_scene
	var sim: Sim = Session._host.sim
	# The base fills the first view, so look for room beside it.
	for i in 400:
		var at := sim.map.starts[0] + Vector2.from_angle(i * 2.4) * (6.0 + i * 0.03)
		if sim.is_visible(0, at) and sim.nav.is_free(NavGrid.corner(at, 7), 7):
			game.rig.look_at_spot(at)
			break
	await _frames(3)
	var place := _open_ground(game, sim)
	game.rig.look_at_spot(place)
	game.rig.zoom(-5)
	await _frames(5)
	await _key(KEY_ESCAPE)
	await _until(func() -> bool: return Session.state.own.get("helps", []).size() == 3, "the sandbox starts with every shortcut on")
	check(sim.sides[4].helps.is_empty(), "the computer gets none")
	await _frames(3)
	var then := sim.tick
	var clock: float = Session.state.now
	await get_tree().create_timer(0.7).timeout
	check(sim.tick == then and Session.state.now == clock and get_tree().paused, "alone, the menu stops the match")
	check(Input.mouse_mode == Input.MOUSE_MODE_VISIBLE, "and lets go of the mouse")
	await _press("Shortcuts (F12)")
	await _frames(3)
	check(game.hud._screens.visible and sim.tick == then, "still while reading the shortcuts")
	await _key(KEY_ESCAPE)
	await _until(func() -> bool: return sim.tick > then, "it goes on after Escape")
	await _key(KEY_F12)
	await _frames(3)
	then = sim.tick
	await _until(func() -> bool: return sim.tick > then, "F12 by itself stops nothing")
	await _key(KEY_ESCAPE)
	await _key(KEY_ESCAPE)
	await _frames(3)
	check(get_tree().paused, "paused again")
	await _shot("d0_paused")
	await _press("Leave the sandbox")
	await _frames(3)
	then = sim.tick
	await _frames(10)
	check(sim.tick == then, "also while it asks about leaving")
	for ask: ConfirmationDialog in get_tree().root.find_children("*", "ConfirmationDialog", true, false):
		ask.hide()
	await _until(func() -> bool: return sim.tick > then, "no means go on")
	await _key(KEY_ESCAPE)
	await _press("Instant training: on")
	await _until(func() -> bool: return Session.state.own.get("helps", []).size() == 2, "one can be switched off")
	await _press("Instant training: off")
	await _until(func() -> bool: return Session.state.own.get("helps", []).size() == 3, "and on again")
	var hall := sim.structures.filter(func(e: Entity) -> bool: return e.side == 0)[0] as Entity
	var hands := sim.units.filter(func(e: Entity) -> bool: return e.side == 0).size()
	await _press("Return to the game")
	Session.send_order({type = &"train", target = hall.id, def = &"human_worker"})
	await _until(func() -> bool: return sim.units.filter(func(e: Entity) -> bool: return e.side == 0).size() == hands + 1, "a worker comes at once")
	check(hall.queue.is_empty() and sim.sides[0].ore > 90000.0, "without waiting or running out")
	await _key(KEY_ESCAPE)
	await _frames(3)
	await _shot("d0_menu")
	for id: StringName in sim.defs.buildings:
		if sim.defs.building(id).race == "human":
			check(_own(sim, id).size() == 1, "one %s stands ready" % id)
	var aliens := func() -> int: return sim.units.filter(func(e: Entity) -> bool: return e.team == Aliens.TEAM).size()
	var many: int = aliens.call()
	for e in sim.units.filter(func(e: Entity) -> bool: return e.team == Aliens.TEAM).slice(0, 4):
		sim.remove(e.id)
	await _press("Respawn the aliens")
	await _until(func() -> bool: return aliens.call() == many, "the aliens come back")
	await _key(KEY_ESCAPE)
	await _frames(3)
	await _key(KEY_ESCAPE)
	await _play_every_race(game, sim, place)
	await _key(KEY_ESCAPE)
	await _frames(3)
	await _press("Place an attack dummy")
	await _click(game.rig.camera.unproject_position(Vector3(place.x, 0, place.y)))
	await _until(func() -> bool: return not sim.specials.is_empty(), "a dummy stands there")
	var dummy: Entity = sim.specials[0]
	var army: Array[int] = []
	for id: StringName in [&"human_marksman", &"human_suppressor", &"human_incinerator", &"human_demolisher", &"human_atlas", &"human_paladin", &"elf_vineweaver", &"dwarf_longshot"]:
		army.append(sim.spawn(id, 0, sim.nav.nearest_free(place + Vector2(-6.0, army.size() * 1.6 - 4.0))).id)
	await _until(func() -> bool: return game._views.has(army[-1]) and game._views.has(dummy.id), "all on screen")
	await _frames(20)
	await _shot("d1_dummy")
	game.selection.pick(army)
	await _click(game._on_screen(dummy.id), MOUSE_BUTTON_RIGHT)
	await _frames(20)
	await _shot("d2_walking")
	await _until(func() -> bool: return dummy.hp < dummy.max_hp, "they hit it")
	await get_tree().create_timer(2.0).timeout
	for i in 4:
		await get_tree().create_timer(0.23).timeout
		await _shot("d3_attack_%d" % i)
	check(sim.entities.has(dummy.id), "it is still standing")
	check(game._shots.drawn > 100, "their shots show")
	for shot: StringName in LANDINGS:
		var late: float = _flown.get(shot, 0.0)
		print("%s is heard %.2f s after %s" % [LANDINGS[shot], late, shot])
		check(late > 0.06 and late < 0.7, "%s comes when the shot lands" % LANDINGS[shot])
	game._views[army[0]].die()
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	var ids: Array = game.defs.ids_for(&"human", &"unit")
	for i in 300:
		sim.spawn(ids[i % ids.size()], 0, sim.nav.nearest_free(place + Vector2(i % 20 - 10, i / 20 - 7) * 1.4))
	await get_tree().create_timer(2.0).timeout
	var crowd: Array = sim.units.map(func(e: Entity) -> int: return e.id)
	sim.issue(0, {type = &"attack_move", units = crowd, pos = place + Vector2(8, 0)})
	game.rig.zoom(6)
	await get_tree().create_timer(1.0).timeout
	var began := Time.get_ticks_usec()
	await _frames(120)
	print("frame time with %d units on the move: %.1f ms" % [crowd.size(), (Time.get_ticks_usec() - began) / 120000.0])
	print("  of which scripts %.1f ms, with %d draw calls" % [Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0,
			Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)])
	game.set_process(false)
	await _frames(5)
	began = Time.get_ticks_usec()
	await _frames(60)
	print("  drawing alone: %.1f ms" % ((Time.get_ticks_usec() - began) / 60000.0))
	game.set_process(true)
	await _shot("d4_crowd")


## In the sandbox: takes each race over by its button, one by a click, and sends it at another.
func _play_every_race(game: Node, sim: Sim, place: Vector2) -> void:
	for side: int in [1, 2, 3]:
		await _press(String(sim.sides[side].race).capitalize())
		await _frames(25)
		check(Session.my_side() == side and game.selection.my_side == side, "%s are taken over" % sim.sides[side].race)
		check(Session.state.own.buildings.has(World.of(sim, side, sim.defs.building_for(sim.sides[side].race, "town_hall"))[0].id), "and their buildings are known")
		await _shot("d0_race_%s" % sim.sides[side].race)
	var hall: Entity = World.of(sim, 1, sim.defs.building_for(&"orc", "town_hall"))[0]
	game.rig.look_at_spot(hall.pos)
	await _frames(10)
	await _click(game._on_screen(hall.id))
	await _frames(3)
	check(Session.my_side() == 1 and game.selection.ids.size() == 1, "a click takes over the orcs: playing %d, %s picked, %s under the mouse, which is over %s" % [Session.my_side(), game.selection.ids, game.entity_at(game._on_screen(hall.id)), get_viewport().gui_get_hovered_control()])
	game.rig.look_at_spot(place)
	var armies: Array[Array] = [[], [], [], []]
	for side in 4:
		for i in 6:
			var kinds := sim.defs.ids_for(sim.sides[side].race, &"unit").filter(func(id: StringName) -> bool: return sim.defs.unit(id)["class"] in ["light", "heavy"])
			armies[side].append(sim.spawn(kinds[i % kinds.size()], side, sim.nav.nearest_free(place + Vector2.from_angle(TAU * side / 4.0) * 7.0 + Vector2(i % 3, i / 3) * 1.5)))
	await _frames(20)
	var mine := armies[1].map(func(e: Entity) -> int: return e.id).filter(func(id: int) -> bool: return Session.state.entities.has(id))
	game.selection.pick(mine)
	var target: Entity = armies[0].filter(func(e: Entity) -> bool: return Session.state.entities.has(e.id))[0]
	await _click(game._on_screen(target.id), MOUSE_BUTTON_RIGHT)
	await _frames(10)
	check(sim.entities.values().any(func(e: Entity) -> bool: return e.side == 1 and e.order.get("target", -1) == target.id), "they are sent at the humans")
	await get_tree().create_timer(1.0).timeout
	await _shot("d0_race_fight")
	for e: Entity in armies[0] + armies[1] + armies[2] + armies[3]:
		if sim.entities.has(e.id):
			sim.remove(e.id)
	await _press("Human")
	await _frames(5)
	check(Session.my_side() == 0, "and back to the humans")
	game.rig.look_at_spot(place)
	await _frames(5)


func _build_everything(game: Node, sim: Sim) -> void:
	Engine.time_scale = 5.0 if race == &"human" else 10.0
	# Endless resources, and room for one of every unit.
	sim.sides[0].helps[&"money"] = true
	var home := sim.map.starts[0]
	game.rig.zoom(3)
	# Keeps the first deposit out from under the panel.
	game.rig.look_at_spot(home.lerp(sim.map.deposits[0], 0.7))
	await _frames(3)
	for id in game.defs.ids_for(race, &"building"):
		var def: Dictionary = game.defs.building(id)
		if def.get("hidden", false) or def.role == "wall":
			continue
		game.rig.look_at_spot(home.lerp((sim.map.cores if def.role == "core" else sim.map.deposits)[0], 0.7))
		await _select_workers(game)
		var spot := Vector2.INF
		for i in 400:
			var at := home + Vector2.from_angle(i * 2.4) * (4.0 + i * 0.02)
			if def.role == "resource":
				at = sim.map.deposits[0]
			elif def.role == "core":
				at = sim.map.cores[0]
			at = Construction.snap(sim, def, at)
			var screen: Vector2 = game.rig.camera.unproject_position(Vector3(at.x, 0, at.y))
			# Leave a walkway around it.
			var roomy: bool = def.role in ["resource", "core"] or sim.nav.is_free(NavGrid.corner(at, int(def.size) + 2), int(def.size) + 2)
			if roomy and Construction.can_place(sim, 0, id, at) == "" and Rect2(20, 50, 1240, 400).has_point(screen):
				spot = at
				break
		check(spot != Vector2.INF, "found room for %s" % def.name)
		await _press("Build (B)")
		if def.role == "melee":
			await _shot("3a_build_page")
		await _press("%s (%s)" % [def.name, Style.price(def)])
		check(game.hud._commands.get_children().any(func(b: Control) -> bool: return b is CommandButton and (b.label == "Build (B)" or race == &"orc")), "the page closes again")
		if def.role == "melee":
			await _mouse(game.rig.camera.unproject_position(Vector3(spot.x, 0, spot.y)), MOUSE_BUTTON_LEFT, false)
			await _frames(3)
			check(game._ghost_problem == "", "the preview says it fits: %s" % game._ghost_problem)
			await _shot("3c_preview")
		await _click(game.rig.camera.unproject_position(Vector3(spot.x, 0, spot.y)))
		await _until(func() -> bool: return _own(sim, id).any(func(e: Entity) -> bool: return e.pos == spot), "placed %s" % def.name)
		if def.role == "melee":
			await _until(func() -> bool: return _own(sim, id)[-1].progress > 0.4, "half built")
			await _shot("3b_building")
		await _until(func() -> bool: return _own(sim, id).all(func(e: Entity) -> bool: return e.finished), "finished %s" % def.name)


## Drags out a line with a corner's worth of a turn, lets it be built, and takes a piece down again.
func _lay_wall(game: Node, sim: Sim) -> void:
	var id: StringName = game.defs.building_for(race, "wall")
	var def: Dictionary = game.defs.building(id)
	var home := sim.map.starts[0]
	var from := Vector2.INF
	var to := Vector2.INF
	for i in 400:
		from = (home + Vector2.from_angle(i * 2.4) * (4.0 + i * 0.02)).floor() + Vector2(0.5, 0.5)
		to = from + Vector2(7, 3)
		if Construction.wall_line(from, to).all(func(pos: Vector2) -> bool: return Construction.can_place(sim, 0, id, pos) == ""):
			break
	game.rig.look_at_spot((from + to) / 2.0)
	await _frames(3)
	await _select_workers(game)
	await _press("%s (%s)" % [def.name, Style.price(def)])
	var ends: Array[Vector2] = []
	for spot: Vector2 in [from, to]:
		ends.append(game.rig.camera.unproject_position(Vector3(spot.x, 0, spot.y)))
	await _mouse(ends[0], MOUSE_BUTTON_LEFT, true)
	var move := InputEventMouseMotion.new()
	move.position = ends[1]
	_feed(move)
	await _frames(4)
	check(game._wall != null and game._wall.pieces() == 11 and game._wall.good == 11, "the preview follows the mouse")
	await _shot("4d_wall_preview")
	await _mouse(ends[1], MOUSE_BUTTON_LEFT, false)
	await _until(func() -> bool: return _own(sim, id).size() == 11, "a whole line is laid")
	check(game._wall == null and game._mode == &"", "and the mouse is free again")
	await _until(func() -> bool: return _own(sim, id).all(func(e: Entity) -> bool: return e.finished), "the wall gets built")
	game.selection.pick([])
	await _frames(10)
	await _shot("4e_wall")
	game.selection.pick([_own(sim, id)[5].id])
	await _frames(3)
	await _press("Remove")
	await _until(func() -> bool: return _own(sim, id).size() == 10, "a piece is taken down")


func _train_everything(game: Node, sim: Sim) -> void:
	for id in game.defs.ids_for(race, &"unit"):
		var def: Dictionary = game.defs.unit(id)
		var building: Entity = _own(sim, def.from)[-1]
		await _click(game._on_screen(building.id))
		check(game.selection.ids == [building.id], "clicking selects %s" % building.def.name)
		var before := building.queue.size()
		await _press("%s (%s)" % [def.name, Style.price(def)])
		await _until(func() -> bool: return building.queue.size() == before + 1, "queued %s" % def.name)
	await _shot("4b_queue")
	for id in game.defs.ids_for(race, &"unit"):
		await _until(func() -> bool: return not _own(sim, id).is_empty(), "trained %s" % id)


func _try_elf(game: Node, sim: Sim) -> void:
	await _press("Lifebloom (50)")
	await _frames(30)
	await _shot("6_reach")
	var at := _open_ground(game, sim)
	await _click(game.rig.camera.unproject_position(Vector3(at.x, 0, at.y)))
	await _until(func() -> bool: return sim.specials.size() == 1, "sprout planted")
	await get_tree().create_timer(1.5).timeout
	await _shot("7_sprout")
	var carrier: Entity = _own(sim, &"elf_seed_carrier")[0]
	game.selection.pick([carrier.id])
	await _frames(3)
	var ground := sim.nav.nearest_free(_side_hall(sim, 0).pos.lerp(Vector2.ONE * sim.map.size / 2, 0.55))
	Engine.time_scale = 5.0
	Session.send_order({type = &"move", units = [carrier.id], pos = ground})
	await _until(func() -> bool: return carrier.pos.distance_to(ground) < 2.0, "it hovers to new ground")
	Engine.time_scale = 1.0
	game.rig.look_at_spot(ground + Vector2(0, 3))
	await _frames(20)
	await _press("Bio-seed (25)")
	# The map is a different one each time, so there may be rocks right here.
	var spot := Vector2(640, 300)
	for i in 60:
		spot = Vector2(640, 300) + Vector2.from_angle(i * 2.4) * sqrt(i) * 20.0
		await _mouse(spot, MOUSE_BUTTON_LEFT, false)
		await _frames(2)
		if game._ghost_problem == "":
			break
	check(game._ghost_problem == "", "a seed needs no roots: %s" % game._ghost_problem)
	await _click(spot)
	Engine.time_scale = 5.0
	await _until(func() -> bool: return not _own(sim, &"elf_bio_seed").is_empty(), "a Bio-seed far from home")
	await _until(func() -> bool: return _own(sim, &"elf_bio_seed")[0].finished, "it grows")
	Engine.time_scale = 1.0
	await _frames(10)
	await _shot("8_seed")


func _try_dwarf(game: Node, sim: Sim) -> void:
	var golem: Entity = _own(sim, &"dwarf_iron_golem")[0]
	var goal := _open_ground(game, sim, golem.pos)
	Session.send_order({type = &"move", units = [golem.id], pos = goal})
	await _until(func() -> bool: return Sound.heard.has(&"dwarf_iron_golem_step"), "the golem is heard walking")
	var tower: Entity = _own(sim, &"dwarf_stonebreaker_cannon")[0]
	await _click(game._on_screen(tower.id))
	await _press("Detach")
	await _until(func() -> bool: return tower.kind == Entity.Kind.UNIT, "the tower gets up")
	await _frames(20)
	var from := tower.pos
	var there := _open_ground(game, sim, from)
	await _click(game.rig.camera.unproject_position(Vector3(there.x, 0, there.y)), MOUSE_BUTTON_RIGHT)
	await _until(func() -> bool: return tower.pos.distance_to(from) > 2.0, "and walks")
	await _shot("6_walking_tower")
	await _key(KEY_S)
	await _key(KEY_Q, true)
	await _until(func() -> bool: return tower.kind == Entity.Kind.BUILDING, "and settles down again")
	await _frames(20)
	await _shot("7_anchored")


func _try_orc(game: Node, sim: Sim) -> void:
	var squad: Array = sim.units.filter(func(e: Entity) -> bool: return e.side == 0 and e.def["class"] == "light")
	game.selection.pick(squad.map(func(e: Entity) -> int: return e.id))
	await _frames(3)
	var at := _open_ground(game, sim)
	game.selection.pick([])
	await _frames(3)
	await _key(KEY_Q, true)
	await _click(game.rig.camera.unproject_position(Vector3(at.x, 0, at.y)))
	await _until(func() -> bool: return squad.any(func(e: Entity) -> bool: return e.airborne), "dropped")
	await get_tree().create_timer(1.8).timeout
	await _shot("6_drop")
	await _until(func() -> bool: return squad.all(func(e: Entity) -> bool: return not e.airborne), "landed")
	await _frames(20)
	await _shot("7_landed")


## The keys from the shortcuts document, through the real window.
func _shortcuts(game: Node, sim: Sim) -> void:
	Engine.time_scale = 1.0
	var army: Array = sim.units.filter(func(e: Entity) -> bool: return e.side == 0 and e.def["class"] != "worker")
	var ordered := func(type: StringName) -> Callable:
		return func() -> bool: return army.all(func(e: Entity) -> bool: return e.order.get("type") == type)
	await _click(Vector2(1000, 60))
	await _key(KEY_QUOTELEFT)
	check(game.selection.ids.size() == army.size(), "~ selects the whole army")
	await _shot("k1_orders")
	var goal := _open_ground(game, sim)
	var there: Vector2 = game.rig.camera.unproject_position(Vector3(goal.x, 0, goal.y))
	for pair: Array in [[KEY_M, &"move"], [KEY_D, &"defend"], [KEY_Z, &"patrol"]]:
		await _key(pair[0])
		check(game._mode == pair[1], "%s asks for a spot" % pair[1])
		await _click(there)
		await _until(func() -> bool: return army.any(func(e: Entity) -> bool: return e.order.get("type") == pair[1]), "%s by key" % pair[1])
	await _key(KEY_X)
	await _until(ordered.call(&"hold"), "X holds")
	var hall: Entity = _own(sim, &"human_command_nexus")[0]
	await _key(KEY_G)
	var bare := Vector2(300, 120)
	while game.entity_at(bare) >= 0 and bare.x < 1100.0:
		bare.x += 40.0
	await _click(bare)
	check(game._mode == &"guard", "open ground can't be guarded, so it goes on asking")
	game.rig.look_at_spot(hall.pos)
	await _frames(3)
	await _click(game._on_screen(hall.id))
	await _until(ordered.call(&"guard"), "G guards the town hall")
	await _key(KEY_S)
	var lead: int = game.selection.lead()
	await _key(KEY_TAB)
	check(sim.entities[game.selection.lead()].def_id != sim.entities[lead].def_id, "Tab goes on to the next kind")
	await _shot("k2_next_kind")
	await _key(KEY_2, true)
	game.selection.pick([hall.id])
	await _key(KEY_2, true, true)
	game.rig.look_at_spot(Vector2(80, 80))
	await _key(KEY_2)
	check(game.selection.ids.size() == army.size() + 1, "Ctrl+Shift+2 adds to the group")
	check(Vector2(game.rig.position.x, game.rig.position.z).distance_to(Vector2(80, 80)) > 5.0, "and 2 goes there")
	var view: Vector3 = game.rig.position
	await _key(KEY_F3, true)
	game.rig.look_at_spot(Vector2(80, 80))
	await _key(KEY_F3)
	check(game.rig.position == view, "F3 goes back to a saved view")
	game.rig.look_at_spot(Vector2(80, 80))
	await _key(KEY_BACKSPACE)
	check(Vector2(game.rig.position.x, game.rig.position.z).distance_to(hall.pos) < 0.5, "Backspace goes to the base")
	game.rig.look_at_spot(Vector2(80, 80))
	await _key(KEY_SPACE)
	check(Vector2(game.rig.position.x, game.rig.position.z).distance_to(Vector2(80, 80)) > 5.0, "Space goes to the selection")
	game.rig.look_at_spot(Vector2(80, 80))
	await _key(KEY_N)
	check(Vector2(game.rig.position.x, game.rig.position.z).distance_to(Vector2(80, 80)) > 5.0, "N goes to the latest alert")
	var academy: Entity = _own(sim, &"human_war_academy")[0]
	game.selection.pick([academy.id])
	await _frames(2)
	await _key(KEY_Q)
	await _until(func() -> bool: return academy.queue.size() == 1, "Q trains the first unit")
	await _key(KEY_Q, false, true)
	await _until(func() -> bool: return academy.queue.size() == Production.QUEUE_LIMIT, "Shift+Q fills the queue")
	await _shot("k3_grid")
	for i in Production.QUEUE_LIMIT:
		sim.issue(0, {type = &"cancel", target = academy.id})
	for pair: Array in [[KEY_F9, "k4_goals"], [KEY_F11, "k5_scores"], [KEY_F12, "k6_help"]]:
		await _key(pair[0])
		check(game.hud._screens.visible, "%s opens" % pair[1])
		await _frames(3)
		var panel: Control = game.hud._screens.get_child(0)
		check(get_viewport().get_visible_rect().encloses(panel.get_global_rect()), "%s fits: %s" % [pair[1], panel.get_global_rect()])
		await _shot(pair[1])
	await _key(KEY_ESCAPE)
	check(not game.hud.menu_open(), "Escape closes them")
	await _key(KEY_Q, true)
	check(game._mode == &"flag", "Ctrl+Q is the race's own")
	await _key(KEY_ESCAPE)
	await _click(Vector2(1000, 60))
	game.rig.look_at_spot(hall.pos.lerp(sim.map.deposits[0], 0.7))
	await _frames(3)
	Engine.time_scale = 5.0


func _controls(game: Node, sim: Sim) -> void:
	var lab: Entity = _own(sim, &"human_military_research_complex")[0]
	game.rig.look_at_spot(lab.pos)
	await _frames(3)
	var there: int = game.entity_at(game._on_screen(lab.id))
	check(there == lab.id, "the lab is under the mouse, not %s" % (game.state.entities[there].def_id if there >= 0 else &"nothing"))
	await _click(game._on_screen(lab.id))
	await _press("Weapons I (150 + 75)")
	await _until(func() -> bool: return lab.queue.size() == 1, "researching")
	var drone: Entity = _own(sim, &"human_engineer_drone")[0]
	lab.hp *= 0.5
	game.selection.pick([drone.id])
	await _until(func() -> bool: return Session.state.entities[lab.id].hp < 0.9, "it is damaged")
	await _click(game._on_screen(lab.id), MOUSE_BUTTON_RIGHT)
	await _until(func() -> bool: return drone.order.get("type") == &"repair", "right-click on something damaged repairs it")
	await _until(func() -> bool: return lab.hp >= lab.max_hp, "until it is whole")
	var jet: Entity = _own(sim, &"human_interceptor")[0]
	game.rig.look_at_spot(jet.pos)
	await _frames(20)
	await _click(game._on_screen(jet.id))
	check(game.selection.ids == [jet.id], "aircraft are picked where they fly")
	check(not game.hud._commands.get_children().any(func(b: Control) -> bool: return b is CommandButton and b.label.begins_with("Repair")), "and can't repair anything")
	await _shot("5f_aircraft")
	# Out of the way: whoever hangs over a building is picked before it.
	for e in sim.units.filter(func(e: Entity) -> bool: return e.flies):
		sim.remove(e.id)
	game.rig.look_at_spot(_side_hall(sim, 0).pos.lerp(sim.map.deposits[0], 0.7))
	await _frames(3)
	var army: Array = sim.units.filter(func(e: Entity) -> bool: return e.side == 0 and e.def.pop == 1)
	var trooper: Entity = army[0]
	await _click(game._on_screen(trooper.id))
	await _mouse(game._on_screen(trooper.id), MOUSE_BUTTON_LEFT, true, true)
	await _mouse(game._on_screen(trooper.id), MOUSE_BUTTON_LEFT, false)
	check(game.selection.ids.size() >= 1 and game.selection.ids.all(func(id: int) -> bool: return sim.entities[id].def_id == sim.entities[game.selection.ids[0]].def_id), "double-click picks one kind")
	var digger: Entity = _own(sim, &"human_worker")[0]
	game.selection.pick([digger.id])
	sim.issue(0, {type = &"stop", units = [digger.id]})
	await _until(func() -> bool: return game.hud._idle.visible, "idle workers are pointed out")
	await _click(game._on_screen(_own(sim, &"human_extraction_refinery")[0].id), MOUSE_BUTTON_RIGHT)
	await _until(func() -> bool: return digger.order.get("type") == &"gather", "right-click on ore mines them")
	await _drag(Vector2(5, 45), Vector2(1275, 470))
	check(game.selection.ids.size() >= army.size(), "dragging a box selects the army")
	await _key(KEY_1, true)
	var chosen: Array = game.selection.ids.duplicate()
	var seen: Vector3 = game.rig.position
	await _mouse(Vector2(700, 300), MOUSE_BUTTON_MIDDLE, true)
	await _mouse(Vector2(620, 260), MOUSE_BUTTON_MIDDLE, false)
	check(game.rig.position.x > seen.x + 0.5, "the middle button drags the map")
	check(game.selection.ids == chosen, "and leaves the selection alone")
	await _click(Vector2(1000, 60))
	await _key(KEY_1)
	check(game.selection.ids == chosen, "Ctrl+1 then 1 brings the group back")
	var goal := _open_ground(game, sim)
	await _click(game.rig.camera.unproject_position(Vector3(goal.x, 0, goal.y)), MOUSE_BUTTON_RIGHT)
	check(not game.find_children("*", "ClickMarker", true, false).is_empty(), "a marker shows where")
	await _shot("5d_move_marker")
	await _until(func() -> bool: return army.any(func(e: Entity) -> bool: return e.order.get("type") == &"move"), "right-click moves")
	await _key(KEY_S)
	await _until(func() -> bool: return army.all(func(e: Entity) -> bool: return e.order.is_empty()), "S stops")
	await _key(KEY_A)
	await _click(Vector2(640, 330))
	await _shot("5e_attack_marker")
	await _until(func() -> bool: return army.any(func(e: Entity) -> bool: return e.order.get("type") == &"attack_move"), "A attack-moves")
	var some: int = game.hud._tiles.keys()[0]
	await _click(game.hud._tiles[some].get_global_rect().get_center())
	check(game.selection.ids == [some], "clicking a tile picks that unit")
	await _shot("5b_one")
	await _key(KEY_F10)
	await _shot("5c_menu")
	await _press("Return to the game")
	check(not game.hud.menu_open(), "the menu closes")
	await _key(KEY_ESCAPE)
	check(game.hud.menu_open(), "Escape opens the menu")
	await _frames(3)
	var then := sim.tick
	await get_tree().create_timer(0.5).timeout
	check(sim.tick > then and not get_tree().paused, "the match goes on while someone else is playing")
	await _key(KEY_ESCAPE)
	check(not game.hud.menu_open(), "and closes it")
	game.selection.pick([_own(sim, &"human_worker")[0].id])
	await _key(KEY_B)
	await _key(KEY_ESCAPE)
	check(not game.hud._building and not game.hud.menu_open(), "Escape only leaves the build page")
	await _press("Rally Flag (50)")
	await _key(KEY_ESCAPE)
	check(not game.hud.menu_open(), "Escape only cancels placing")
	await _click(Vector2(640, 300))
	await _frames(10)
	check(sim.specials.is_empty(), "Escape cancels")
	await _press("Rally Flag (50)")
	await _click(game.rig.camera.unproject_position(Vector3(goal.x, 0, goal.y)))
	await _until(func() -> bool: return sim.specials.size() == 1, "flag planted")
	var barracks: Entity = _own(sim, &"human_war_academy")[0]
	for attempt in 5:  # A soldier may be walking past in front of it.
		await _click(game._on_screen(barracks.id))
		if game.selection.ids == [barracks.id]:
			break
		await _frames(30)
	await _click(Vector2(500, 350), MOUSE_BUTTON_RIGHT)
	await _until(func() -> bool: return barracks.rally != Vector2.INF, "right-click sets a rally point")
	var map: Control = game.hud.minimap
	await _click(map.global_position + map.size * 0.5)
	check(Vector2(game.rig.position.x, game.rig.position.z).distance_to(Vector2.ONE * sim.map.size / 2) < 3.0, "minimap moves the camera")
	await _shot("6_minimap")
	var before: float = game.rig._distance
	await _click(Vector2(640, 300), MOUSE_BUTTON_WHEEL_UP)
	check(game.rig._distance < before, "wheel zooms")


func _battle(game: Node, sim: Sim) -> void:
	Engine.time_scale = 1.0
	var army: Array[Entity] = []
	army.assign(sim.units.filter(func(e: Entity) -> bool: return e.side == 0 and e.def.pop == 1))
	var place := sim.nav.nearest_free(sim.map.starts[0].lerp(Vector2.ONE * sim.map.size / 2, 0.45))
	var ids: Array = game.defs.ids_for(&"human", &"unit").filter(func(id: StringName) -> bool: return id != &"human_worker")
	for i in 22:
		sim.spawn(ids[i % ids.size()], 0, sim.nav.nearest_free(place + Vector2(-6 - i % 3, i / 3 * 1.5 - 5)))
		sim.spawn(ids[i % ids.size()], 1, sim.nav.nearest_free(place + Vector2(6 + i % 3, i / 3 * 1.5 - 5)))
	game.rig.look_at_spot(place)
	await get_tree().create_timer(2.0).timeout
	await _drag(Vector2(5, 45), Vector2(1275, 470))
	await _shot("7_battle")
	check(game.hud._tiles.size() > 10, "the group shows as tiles")
	for button: Button in game.hud.find_children("*", "Button", true, false):
		if button.is_visible_in_tree():
			check(get_viewport().get_visible_rect().encloses(button.get_global_rect()), "'%s' fits with a big army selected" % button.text)
	check(game.hud.minimap.get_global_rect().position.y > 460, "the panel stays low")
	check(sim.units.any(func(e: Entity) -> bool: return e.hp < e.max_hp), "they fight")
	print("frames per second in battle: %d" % Engine.get_frames_per_second())
	await _until(func() -> bool: return not game._dying.is_empty(), "the fallen fall over")
	await _shot("7b_falling")
	sim.remove(_side_hall(sim, 1).id)
	await _until(func() -> bool: return Session.state.winner_team == 0, "won")
	await _frames(5)
	await _shot("8_victory")
	await _press("Leave")
	await _until(func() -> bool: return _scene() == "menu", "back at the menu")


func _scene() -> String:
	return get_tree().current_scene.name if get_tree().current_scene != null else ""


## With the real list server, and a host that can't be found any other way.
func _find_online() -> void:
	var url := "http://127.0.0.1:%d" % (port + 100)
	OS.set_environment("PORT", str(port + 100))
	OS.set_environment("ALLOW_PRIVATE", "1")
	_helpers.append(OS.create_process("python", [ProjectSettings.globalize_path("res://server/list_server.py")]))
	await get_tree().create_timer(1.5).timeout
	_helpers.append(OS.create_process(OS.get_executable_path(), ["--headless", "--path", ProjectSettings.globalize_path("res://"),
			"-s", "tests/net_check.gd", "--", "online_host", str(port), url]))
	Session.online._url = url
	Session.search()
	await _until(func() -> bool: return Session.open_games().any(func(g: Dictionary) -> bool: return g.name == "Webby"), "a game on the internet is listed")
	await _frames(5)
	await _shot("7_online_games")
	await _press("Webby's game  (1 player, online)")
	await _until(func() -> bool: return _scene() == "lobby", "and joined with a click")
	await _until(func() -> bool: return _scene() == "menu", "back when its host leaves")
	await _until(func() -> bool: return not Session.open_games().any(func(g: Dictionary) -> bool: return g.name == "Webby"), "then it is off the list")
	Session.online._url = "http://127.0.0.1:1"
	Session.host("Lost")
	Session.list_online()
	await _until(func() -> bool: return Session.online.problem != "", "says when the list doesn't answer")
	await _frames(3)
	await _shot("7b_no_list")
	Session.leave()
	Session.online._url = ""
	get_tree().change_scene_to_file("res://src/ui/menu.tscn")
	await _frames(5)


func _join_as_guest() -> void:
	_helpers.append(OS.create_process(OS.get_executable_path(), ["--headless", "--path", ProjectSettings.globalize_path("res://"),
			"-s", "tests/net_check.gd", "--", "brief_host", str(port)]))
	await _until(func() -> bool: return Session.finder.games().any(func(g: Dictionary) -> bool: return g.name == "Brief"), "the open game is listed")
	await _frames(5)
	await _shot("8_open_games")
	await _press("Brief's game  (1 player)")
	await _until(func() -> bool: return _scene() == "match" and not Session.state.own.is_empty(), "joined and playing")
	check(Session.my_side() == 1, "as the second side")
	await _frames(30)
	await _shot("9_guest")
	await _until(func() -> bool: return _scene() == "menu", "sent back when the host leaves")
	await _frames(3)
	var texts := get_tree().root.find_children("*", "Label", true, false).map(func(l: Label) -> String: return l.text)
	check(texts.has("The host left, so the match has ended."), "and told why")


## A spot near the base that is on screen, free to stand on and, for elves, among the vines.
func _open_ground(game: Node, sim: Sim, away_from := Vector2.INF) -> Vector2:
	for i in 200:
		var screen := Vector2(640, 300) + Vector2.from_angle(i * 2.4) * sqrt(i) * 14.0
		var at: Vector2 = game.rig.ground_at(screen)
		if at.distance_to(away_from) < 5.0:
			continue
		if Rect2(20, 50, 1240, 400).has_point(screen) and game.entity_at(screen) < 0 and sim.is_visible(0, at) \
				and sim.nav.is_free(NavGrid.corner(at, 3), 3) and (race != &"elf" or Network.covers(sim, 0, at, 4)):
			return at
	check(false, "found open ground")
	return sim.map.starts[0]


func _play_computer() -> void:
	await _press("Host a match")
	await _until(func() -> bool: return _scene() == "lobby", "lobby again")
	await _frames(3)
	await _press("Add computer")
	await _until(func() -> bool: return Session.players.size() == 2, "computer added")
	await _frames(5)
	check(_scene() == "lobby" and get_tree().current_scene.find_children("*", "OptionButton", true, false).any(func(b: OptionButton) -> bool: return b.text == "Normal"), "its level can be chosen")
	await _shot("10_computer_lobby")
	# What the router would say; it isn't asked in tests.
	get_tree().current_scene.show_reach("", "Your router refused to open the port. Forward UDP port 7777 to this PC in its settings.")
	await _frames(3)
	await _shot("10_refused")
	get_tree().current_scene.show_reach("203.0.113.9", "")
	await _frames(3)
	await _shot("10_invited")
	await _press("Start match")
	await _until(func() -> bool: return _scene() == "match", "playing a computer")
	await get_tree().create_timer(6.5).timeout
	var fresh: Node = get_tree().current_scene
	var loaded := func() -> Array: return fresh.state.entities.values().filter(func(e: ClientState.Seen) -> bool: return e.carrying)
	fresh.rig.zoom(-6)
	if race != &"orc":
		await _until(func() -> bool: return loaded.call().size() >= 2, "workers carry ore")
		if loaded.call().size() > 0:
			fresh.rig.look_at_spot(loaded.call()[0].pos)
	await _frames(8)
	await _shot("10b_mining")
	fresh.rig.zoom(6)
	Engine.time_scale = 10.0
	var sim: Sim = Session._host.sim
	await _until(func() -> bool: return sim.sides[1].population(sim) >= 2, "it trains troops")
	Engine.time_scale = 1.0
	get_tree().current_scene.rig.look_at_spot(sim.map.camps[0])
	Session._host.sim.vision.reveal(0, sim.map.camps[0], 14.0)
	await _frames(6)
	await _shot("11_aliens")


func _own(sim: Sim, id: StringName) -> Array:
	return sim.entities.values().filter(func(e: Entity) -> bool: return e.side == 0 and e.def_id == id)


func _side_hall(sim: Sim, side: int) -> Entity:
	return sim.structures.filter(func(e: Entity) -> bool: return e.side == side and e.kind == Entity.Kind.BUILDING)[0]


## Selects by clicking a worker, then shift-clicking the rest.
func _select_workers(game: Node) -> void:
	game.selection.pick(Session.state.entities.values().filter(func(e: ClientState.Seen) -> bool:
		return e.side == 0 and e.def_id == StringName("%s_worker" % race)).map(func(e: ClientState.Seen) -> int: return e.id))
	await _frames(2)


func _press(text: String) -> void:
	for button: Button in get_tree().root.find_children("*", "Button", true, false):
		if (button.text == text or button is CommandButton and button.label == text) and button.is_visible_in_tree():
			check(not button.disabled, "'%s' is available" % text)
			check(get_viewport().get_visible_rect().encloses(button.get_global_rect()), "'%s' is on screen" % text)
			await _click(button.get_global_rect().get_center())
			return
	check(false, "there is a button '%s'" % text)


func _click(at: Vector2, which := MOUSE_BUTTON_LEFT) -> void:
	await _mouse(at, which, true)
	await _mouse(at, which, false)


func _drag(from: Vector2, to: Vector2) -> void:
	await _mouse(from, MOUSE_BUTTON_LEFT, true)
	await _mouse(to, MOUSE_BUTTON_LEFT, false)


func _mouse(at: Vector2, which: MouseButton, pressed: bool, double := false) -> void:
	var move := InputEventMouseMotion.new()
	move.position = at
	_feed(move)
	var event := InputEventMouseButton.new()
	event.position = at
	event.button_index = which
	event.pressed = pressed
	event.double_click = double
	_feed(event)
	await _frames(2)


## Goes in where the system's own mouse events do, in window pixels.
func _feed(event: InputEventMouse) -> void:
	event.position = get_window().get_final_transform() * event.position
	event.global_position = event.position
	Input.parse_input_event(event)
	Input.flush_buffered_events()


func _key(code: Key, ctrl := false, shift := false) -> void:
	var event := InputEventKey.new()
	event.keycode = code
	event.ctrl_pressed = ctrl
	event.shift_pressed = shift
	event.pressed = true
	get_viewport().push_input(event, true)
	await _frames(2)


func _until(condition: Callable, what: String) -> void:
	var limit := Time.get_ticks_msec() + 10000
	while not condition.call():
		if Time.get_ticks_msec() > limit:
			check(false, what)
			return
		await get_tree().process_frame


func _frames(count: int) -> void:
	for i in count:
		await get_tree().process_frame


func _shot(shot_name: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(folder.path_join(shot_name + ".png"))


func check(passed: bool, what: String) -> void:
	if not passed:
		failures += 1
		print("FAIL: ", what)


func _check_sounds() -> void:
	print("heard: %s" % Sound.heard)
	for id: StringName in HEARD[race]:
		check(Sound.heard.has(id), "%s is heard" % id)


func _finish(code: int) -> void:
	for pid in _helpers:
		if OS.is_process_running(pid):
			OS.kill(pid)
	Session.leave()
	get_tree().quit(code)
