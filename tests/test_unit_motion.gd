extends RefCounted

const DT := 1.0 / 60.0


func _view(def_id: StringName) -> EntityView:
	return EntityView.make(def_id, Defs.load_all(), 0)


func _part(view: EntityView, part: String) -> Node3D:
	return view.find_child(part, true, false)


func _run(view: EntityView, seconds: float, speed: float, each := Callable()) -> void:
	for i in roundi(seconds / DT):
		view.position.x += speed * DT
		view.animate(DT, 0.0)
		if each.is_valid():
			each.call()


func test_the_whole_body_walks(t: T) -> void:
	for def_id: StringName in [&"human_vanguard", &"orc_gorefang", &"dwarf_ironguard", &"elf_thornling", &"human_paladin"]:
		var view := _view(def_id)
		var low := {}
		var high := {}
		_run(view, 1.0, 3.5)
		_run(view, 1.5, 3.5, func() -> void:
			var now := {leg = _part(view, "LegL").rotation.z, arm = _part(view, "ArmR").rotation.z, twist = view.motion.torso.x,
					bob = _part(view, "Body").get_parent().position.y}
			for key: String in now:
				low[key] = minf(low.get(key, INF), now[key])
				high[key] = maxf(high.get(key, -INF), now[key]))
		for key: String in low:
			t.ok(high[key] - low[key] > (0.03 if key == "bob" else 0.1), "%s: %s moves, %.2f" % [def_id, key, high[key] - low[key]])
		t.ok(view.motion.torso.y < -0.02, "%s leans into it" % def_id)
		view.free()


func test_planted_feet_stay_put(t: T) -> void:
	var view := _view(&"human_vanguard")
	var motion: UnitMotion = view.motion
	var reach := 0.3
	var planted := 0.4
	var speed := 3.0
	var at := 0.05
	var began := motion.foot_at(at, planted, reach).x
	var ground := 0.0
	while at < 0.35:
		t.near(motion.foot_at(at, planted, reach).x + ground, began, 0.001, "the foot stays where it landed")
		t.eq(motion.foot_at(at, planted, reach).y, 0.0, "on the ground")
		at += speed * DT * planted / (2.0 * reach)
		ground += speed * DT
	view.free()


func test_attacks_wind_up_strike_and_follow_through(t: T) -> void:
	for def_id: StringName in [&"human_vanguard", &"orc_gorefang", &"human_paladin"]:
		var view := _view(def_id)
		_run(view, 0.5, 0.0)
		view.attacked()
		var pushes: Array[float] = []
		var model: Node3D = _part(view, "Body").get_parent()
		_run(view, 0.6, 0.0, func() -> void: pushes.append(model.position.x))
		var back := pushes.find(pushes.min())
		var forward := pushes.find(pushes.max())
		t.ok(pushes.min() < -0.03 and pushes.max() > 0.1, "%s draws back, then lunges" % def_id)
		t.ok(back < forward, "%s in that order" % def_id)
		var landing: int = range(pushes.size()).filter(func(i: int) -> bool: return pushes[i] > pushes.max() * 0.9)[0]
		t.ok(landing * DT < 0.35, "%s lands soon after the hit, %.2f s" % [def_id, landing * DT])
		view.free()
	var light := _view(&"human_vanguard")
	var mech := _view(&"human_paladin")
	t.ok(mech.motion.timing().x > light.motion.timing().x * 1.4, "heavy things wind up for longer")
	light.free()
	mech.free()


func test_steady_attacks_wind_up_ahead(t: T) -> void:
	var view := _view(&"human_vanguard")
	var model: Node3D = _part(view, "Body").get_parent()
	view.attacked()
	_run(view, 0.98, 0.0)
	t.ok(model.position.x < -0.04, "drawn back just before the next blow is due")
	view.attacked()
	_run(view, 0.13, 0.0)
	t.ok(model.position.x > 0.1, "so it lands on time")
	_run(view, 3.0, 0.0)
	t.near(model.position.x, 0.0, 0.01, "and rests when the fight is over")
	view.free()


func test_shooting_kicks_back(t: T) -> void:
	var view := _view(&"human_rifleman")
	var model: Node3D = _part(view, "Body").get_parent()
	view.attacked()
	var least := [0.0]
	_run(view, 0.5, 0.0, func() -> void: least[0] = minf(least[0], model.position.x))
	t.ok(least[0] < -0.05, "recoil")
	view.free()


func test_stopping_overshoots(t: T) -> void:
	var view := _view(&"human_vanguard")
	_run(view, 1.0, 4.0)
	var running: float = view.motion.torso.y
	var furthest := [0.0]
	_run(view, 0.6, 0.0, func() -> void: furthest[0] = minf(furthest[0], view.motion.torso.y))
	t.ok(furthest[0] < running - 0.02, "is thrown forward when it stops")
	_run(view, 2.0, 0.0)
	t.ok(absf(view.motion.torso.y) < 0.06, "then settles")
	view.free()


func test_dying(t: T) -> void:
	for def_id: StringName in [&"human_vanguard", &"human_paladin", &"human_war_academy"]:
		var view := _view(def_id)
		_run(view, 0.2, 0.0)
		view.die()
		t.ok(not view.is_gone(), "%s takes its time" % def_id)
		_run(view, 5.0, 0.0)
		t.ok(view.is_gone(), "%s goes in the end" % def_id)
		view.free()


func test_every_model_can_move(t: T) -> void:
	var defs := Defs.load_all()
	for id: StringName in defs.units.keys() + defs.buildings.keys() + defs.specials.keys():
		var view := EntityView.make(id, defs, 0)
		view.attacked()
		_run(view, 0.3, 2.0)
		view.hurt(0.3)
		_run(view, 0.2, 0.0)
		var sane := true
		for part: Node3D in view.find_children("*", "Node3D", true, false):
			sane = sane and part.transform.is_finite() and part.position.length() < 80.0
		t.ok(sane, "%s" % id)
		view.free()


func test_dwarves_heave_on_a_rope(t: T) -> void:
	var view := _view(&"dwarf_worker")
	view.motion.hauling = true
	var slack := {lean = 0.0, tension = 1.0}
	var taut := {lean = 0.0, tension = 0.0}
	for i in roundi(4.0 / DT):
		view.animate(DT, 0.0, true)
		var pull := view.motion.tension()
		if pull <= slack.tension:
			slack = {lean = view.motion.torso.y, tension = pull}
		if pull >= taut.tension:
			taut = {lean = view.motion.torso.y, tension = pull}
	t.ok(slack.tension < 0.05 and taut.tension > 0.95, "lets out and hauls in")
	t.ok(slack.lean < -0.1, "reaching towards the building, %.2f" % slack.lean)
	t.ok(taut.lean > 0.2, "leaning right back into the pull, %.2f" % taut.lean)
	view.free()
