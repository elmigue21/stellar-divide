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
		_run(view, 0.6, 0.0, func() -> void: pushes.append(view.motion.centre()))
		var back := pushes.find(pushes.min())
		var forward := pushes.find(pushes.max())
		t.ok(pushes.min() < -0.03 and pushes.max() > 0.1, "%s draws back, then lunges, %.2f to %.2f" % [def_id, pushes.min(), pushes.max()])
		t.ok(back < forward, "%s in that order" % def_id)
		var landing: int = range(pushes.size()).filter(func(i: int) -> bool: return pushes[i] > pushes.max() * 0.9)[0]
		t.ok(landing * DT < 0.42, "%s lands soon after the hit, %.2f s" % [def_id, landing * DT])
		view.free()
	var light := _view(&"human_vanguard")
	var mech := _view(&"human_paladin")
	t.ok(mech.motion.timing().x > light.motion.timing().x * 1.4, "heavy things wind up for longer")
	light.free()
	mech.free()


## Its saber does the cutting while the barrier stays up in front: a wall, not a blade.
func test_the_paladin_strikes_with_its_saber(t: T) -> void:
	var view := _view(&"human_paladin")
	t.eq(Defs.load_all().weapon(&"human_paladin").moves, ["slash", "chop"], "it cuts")
	var shield := _part(view, "ArmL") as MeshInstance3D
	var tilt := [0.0]
	for blow in 6:
		view.motion._act = -1.0
		view.attacked()
		_run(view, 1.8, 0.0, func() -> void:
			t.eq(view.motion._main_arm, 1, "always with the blade")
			tilt[0] = maxf(tilt[0], (view.motion._model.transform.basis * shield.basis * Vector3.UP).angle_to(Vector3.UP)))
	t.ok(tilt[0] < 0.75, "the barrier stays up, %.2f" % tilt[0])
	view.free()


## It carries a great axe, so it walks up to its enemy like anyone with a blade.
func test_the_wreckmaw_fights_with_its_axe(t: T) -> void:
	var defs := Defs.load_all()
	t.eq(defs.weapon(&"orc_dreadnought").moves, ["chop", "slash"], "an axe chops and slashes")
	t.eq(defs.unit(&"orc_dreadnought").range, 1.0, "within its reach")
	var view := _view(&"orc_dreadnought")
	t.ok(view.motion.melee, "it shoots nothing")
	view.free()


## A dwarf in heavier plate is still a dwarf.
func test_only_war_machines_tower_over_the_rest(t: T) -> void:
	var defs := Defs.load_all()
	var tallest := {}
	var heavies := {}
	for id: StringName in defs.units:
		var def := defs.unit(id)
		if def.get("class") not in ["light", "heavy"] or def.get("race") not in ["human", "elf", "orc", "dwarf"]:
			continue
		var view := EntityView.make(id, defs, 0)
		var top := (_part(view, "Body") as MeshInstance3D).get_aabb().end.y
		view.free()
		if def["class"] == "heavy":
			heavies[id] = [def.race, top]
		else:
			tallest[def.race] = maxf(tallest.get(def.race, 0.0), top)
	t.ok(heavies.size() >= 12, "every race has some")
	for id: StringName in heavies:
		var most: float = tallest[heavies[id][0]]
		# Crowns and packs may stick out.
		t.ok(heavies[id][1] < most * 1.12 or id == &"dwarf_runewarden", "%s is %.2f high beside %.2f" % [id, heavies[id][1], most])


func test_heavy_dwarves_stand_no_taller_than_the_rest(t: T) -> void:
	var defs := Defs.load_all()
	var body := func(id: StringName) -> float:
		var view := EntityView.make(id, defs, 0)
		var top := (_part(view, "Body") as MeshInstance3D).get_aabb().end.y
		view.free()
		return top
	var dwarf: float = body.call(&"dwarf_mountainbreaker")
	for id: StringName in [&"dwarf_bulwark", &"dwarf_siegebreaker", &"dwarf_runewarden"]:
		# The Runewarden's crown may stick out.
		t.ok(body.call(id) < dwarf * 1.25, "%s is %.2f high beside %.2f" % [id, body.call(id), dwarf])
	t.ok(body.call(&"elf_sylvan_stalker") > dwarf * 1.3, "and an elf looks down on them")


func test_steady_attacks_wind_up_ahead(t: T) -> void:
	for seed_value in 3:  # each of its moves
		var view := _view(&"human_vanguard")
		view.motion._seed = seed_value
		var model: Node3D = _part(view, "Body").get_parent()
		view.attacked()
		_run(view, 0.98, 0.0)
		t.ok(model.position.x < -0.04, "drawn back just before the next blow is due")
		view.attacked()
		_run(view, 0.13, 0.0)
		t.ok(model.position.x > 0.08, "so it lands on time %.3f" % model.position.x)
		_run(view, 3.0, 0.0)
		t.near(model.position.x, 0.0, 0.01, "and rests when the fight is over")
		view.free()


func test_a_kick_is_soaked_up_instead_of_pushing_it_away(t: T) -> void:
	for def_id: StringName in [&"human_rifleman", &"dwarf_longshot", &"dwarf_siegebreaker"]:
		var view := _view(def_id)
		_run(view, 0.5, 0.0)
		view.attacked()
		var span := [INF, -INF, -INF]
		_run(view, 1.2, 0.0, func() -> void:
			span[0] = minf(span[0], view.motion.centre())
			span[1] = maxf(span[1], view.motion.centre())
			span[2] = maxf(span[2], view.motion.torso.y))
		t.ok(span[2] > 0.1, "%s is rocked back by it, %.2f" % [def_id, span[2]])
		t.ok(span[0] > -view.height * 0.09, "%s keeps its weight over its feet, %.2f" % [def_id, span[0]])
		view.free()


func test_the_weight_stays_between_the_feet(t: T) -> void:
	for def_id: StringName in [&"human_vanguard", &"orc_gorefang", &"orc_dreadnought", &"dwarf_runewarden", &"human_suppressor"]:
		var view := _view(def_id)
		_run(view, 0.5, 0.0)
		var span := [INF, -INF]
		for blow in 3:
			view.attacked()
			_run(view, 1.0, 0.0, func() -> void:
				span[0] = minf(span[0], view.motion.centre())
				span[1] = maxf(span[1], view.motion.centre()))
		var half := view.motion.stance()
		t.ok(span[0] > -half and span[1] < half, "%s: %.2f to %.2f over feet %.2f apart" % [def_id, span[0], span[1], half * 2.0])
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


## The lowest point of everything it is made of, or of the parts named so, over the ground.
func _lowest(view: EntityView, named := "*") -> float:
	var low := INF
	for part: MeshInstance3D in view.find_children(named, "MeshInstance3D", true, false):
		var at := part.transform
		var above := part.get_parent()
		while above != view:
			if above is Node3D:
				at = above.transform * at
			above = above.get_parent()
		for i in part.mesh.get_surface_count():
			for p: Vector3 in part.mesh.surface_get_arrays(i)[Mesh.ARRAY_VERTEX]:
				low = minf(low, (at * p).y)
	return low


func test_what_walks_on_fours_falls_on_its_side(t: T) -> void:
	for def_id: StringName in [&"alien_small", &"alien_large", &"elf_spore_titan"]:
		for seed_value in [0, 1, 2, 3]:
			var view := EntityView.make(def_id, Defs.load_all(), 0)
			view.motion._seed = seed_value * 1.618
			_run(view, 0.2, 0.0)
			view.die()
			while view.motion._death < UnitMotion.FALL + 0.4:
				_run(view, DT, 0.0)
			t.ok(_lowest(view) > -0.12, "%s lies on the ground, not in it: %.2f" % [def_id, _lowest(view)])
			t.ok(absf(view.motion._model.rotation.x) > 1.2, "%s is on its side" % def_id)
			view.free()


## Its stalk goes limp and its head comes down beside its roots; what others carry comes to lie beside them.
func test_whoever_carries_a_load_falls_on_their_face(t: T) -> void:
	# Pylons, tanks and barrels on the back would be driven into the ground.
	for n in 6:
		var view := EntityView.make(&"human_aegis", Defs.load_all(), 0)
		view.animate(1.0 / 60.0, 0.0)
		view.die()
		for i in 70:
			view.animate(1.0 / 60.0, 0.0)
		var model: Node3D = view.motion._model
		t.ok((model.transform.basis * Vector3.RIGHT).y < -0.8, "face down")
		view.free()


func test_the_dead_lie_on_the_ground(t: T) -> void:
	for def_id: StringName in [&"elf_carnivora", &"human_demolisher"]:
		for seed_value in [0, 1, 2, 3]:
			var view := EntityView.make(def_id, Defs.load_all(), 0)
			view.motion._seed = seed_value * 1.618
			_run(view, 0.2, 0.0)
			view.die()
			while view.motion._death < UnitMotion.FALL + 0.4:
				_run(view, DT, 0.0)
			var low := _lowest(view, "Turret")
			t.ok(low > -0.08, "%s: what it carries lies on the ground, not in it: %.2f" % [def_id, low])
			if def_id == &"elf_carnivora":
				t.ok(low < 0.08, "its head is down: %.2f" % low)
				t.ok(_lowest(view, "Leg?") > -0.08 and absf(view.motion._model.rotation.z) < 0.3, "its roots stay on the ground")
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


func test_a_beast_on_all_fours_shoots_with_its_hands_down(t: T) -> void:
	var view := _view(&"elf_spore_titan")
	view.attacked()
	var span := [INF, -INF]
	_run(view, 1.5, 0.0, func() -> void:
		var low := _lowest(view, "ArmR")
		span[0] = minf(span[0], low)
		span[1] = maxf(span[1], low))
	# A giant's claws dig in a little.
	t.ok(span[0] > -0.06 * view.height and span[1] < 0.15, "its hand stays on the ground, between %.2f and %.2f" % span)
	view.free()


const HOLDERS: Array[StringName] = [&"human_rifleman", &"human_marksman", &"human_suppressor", &"human_breacher", &"human_incinerator",
		&"dwarf_thunderer", &"dwarf_longshot", &"dwarf_siegebreaker", &"orc_scrapshot", &"orc_boomshoota", &"orc_deadeye"]


## Attacks and runs until the shot leaves, and says whether one did.
func _shoot(view: EntityView) -> bool:
	view.attacked()
	for i in 90:
		view.animate(DT, 0.0)
		if view.motion.lets_fly():
			return true
	return false


func test_guns_are_aimed_before_they_go_off(t: T) -> void:
	for def_id in HOLDERS:
		var view := _view(def_id)
		_run(view, 0.5, 0.0)
		var carried := view.motion.gun_way().angle_to(Vector3.RIGHT)
		t.ok(_shoot(view), "%s shoots" % def_id)
		var off := view.motion.gun_way().angle_to(Vector3.RIGHT)
		t.ok(off < 0.2, "%s points at its target, %.2f off, from %.2f" % [def_id, off, carried])
		_run(view, 6.0, 0.0)
		t.near(view.motion.gun_way().angle_to(Vector3.RIGHT), carried, 0.32, "%s lowers it again" % def_id)
		view.free()


func test_a_gun_for_an_arm_is_thrust_out_and_the_other_swings_back(t: T) -> void:
	for def_id: StringName in [&"human_atlas", &"dwarf_behemoth", &"orc_dreadmaw"]:
		var view := _view(def_id)
		_run(view, 0.5, 0.0)
		var carried := view.motion.gun_way()
		t.ok(carried.y < -0.3, "%s carries it low, %.2f" % [def_id, carried.y])
		t.ok(_shoot(view), "%s shoots" % def_id)
		var out := view.motion.gun_way()
		t.ok(out.angle_to(Vector3.RIGHT) < 0.25, "%s points it at the target, %s" % [def_id, out])
		var other := _part(view, "ArmL").basis * Vector3.DOWN
		var bent: Variant = (_part(view, "ArmL") as MeshInstance3D).get_instance_shader_parameter("bend")
		t.ok(bent != null and bent.x > 0.9, "%s bends its elbow, %s" % [def_id, bent])
		t.ok(other.x < -0.4 and other.z < -0.2, "%s swings the other arm back and out to the side, %s" % [def_id, other])
		view.free()


func test_the_free_arm_swings_against_the_blow(t: T) -> void:
	for def_id: StringName in [&"elf_thornling", &"elf_sylvan_stalker", &"orc_gorefang", &"orc_stomper"]:
		var view := _view(def_id)
		_run(view, 0.5, 0.0)
		view.attacked()
		var raised := [-INF, INF]
		var bent := [0.0]
		_run(view, 1.5, 0.0, func() -> void:
			var arm := _part(view, "ArmL") as MeshInstance3D
			raised[0] = maxf(raised[0], arm.rotation.z)
			raised[1] = minf(raised[1], arm.rotation.z)
			bent[0] = maxf(bent[0], float(arm.get_instance_shader_parameter("bend").x)))
		t.ok(raised[0] > 0.35, "%s brings it forwards to wind up, %.2f" % [def_id, raised[0]])
		t.ok(raised[1] < -0.45, "%s throws it back with the blow, %.2f" % [def_id, raised[1]])
		t.ok(bent[0] > 0.8, "%s bends its elbow, %.2f" % [def_id, bent[0]])
		view.free()


func test_a_launcher_on_the_shoulder_stays_level(t: T) -> void:
	var view := _view(&"human_demolisher")
	_run(view, 0.5, 0.0)
	t.ok(_shoot(view), "it shoots")
	var way := _part(view, "Turret").basis.x.normalized()
	t.ok(absf(way.y) < 0.12, "not at the ground, %.2f" % way.y)
	view.free()


func test_no_free_arm_stays_stiff(t: T) -> void:
	for def_id: StringName in [&"elf_rootbound", &"elf_treant_colossus", &"elf_bloomcaster", &"orc_boomshoota"]:
		var view := _view(def_id)
		_run(view, 0.5, 0.0)
		view.attacked()
		var most := [0.0, 0.0]
		_run(view, 1.2, 0.0, func() -> void:
			for i in 2:
				var bent: Variant = (_part(view, ["ArmL", "ArmR"][i]) as MeshInstance3D).get_instance_shader_parameter("bend")
				if bent != null:
					most[i] = maxf(most[i], bent.x))
		t.ok(most[0] > 0.8, "%s bends its free arm, %.2f" % [def_id, most[0]])
		if view.weapon.has("moves"):
			t.ok(most[1] > 0.6, "%s cocks its fist, %.2f" % [def_id, most[1]])
		view.free()


func test_an_archer_draws_holds_and_lets_go(t: T) -> void:
	var view := _view(&"elf_vineweaver")
	_run(view, 0.5, 0.0)
	var bow := view.motion.bow
	t.ok(bow != null, "it has a string of its own")
	if bow == null:
		return
	t.ok(bow.drawn.x < 0.02 and bow.arrow == 0.0, "the bow rests with no arrow on it")
	var carried := _part(view, "ArmL").basis * bow.grip
	t.ok(carried.y < -0.2, "carried low, %.2f" % carried.y)
	view.attacked()
	view.loose(true)
	var most := 0.0
	var furthest := 0.0
	var back := 0.0
	var at := 0.0
	while not view.loose(true) and at < 1.0:
		var before := bow.drawn.x
		view.animate(DT, 0.0)
		at += DT
		t.ok(bow.drawn.x >= before - 0.001 or bow.loosed, "it only ever pulls")
		if not bow.loosed:
			most = maxf(most, bow.drawn.x)
			if bow.drawn.x > 0.1:
				furthest = maxf(furthest, view.motion.fingers_off())
	t.ok(most > 0.95, "drawn right back before the shot, %.2f" % most)
	t.ok(furthest < 0.01, "the string stays in its fingers, %.3f" % furthest)
	var line := bow.nock.direction_to(_part(view, "ArmL").transform * bow.grip)
	t.ok(line.angle_to(Vector3.RIGHT) < 0.2, "the arrow points at the target, %s" % line)
	_run(view, 0.12, 0.0)
	t.ok(absf(bow.drawn.x) < 0.35 and bow.arrow == 0.0, "the string snaps back and the arrow is gone, %.2f" % bow.drawn.x)
	var twang := [0.0]
	_run(view, 0.2, 0.0, func() -> void: twang[0] = minf(twang[0], bow.drawn.x))
	t.ok(twang[0] < -0.01, "and it twangs, %.2f" % twang[0])
	view.free()


func test_some_take_the_weapon_in_both_hands(t: T) -> void:
	for def_id: StringName in [&"orc_dreadnought"]:
		var view := _view(def_id)
		_run(view, 0.5, 0.0)
		view.attacked()
		_run(view, 0.35, 0.0)
		var worst := [0.0]
		for blow in 3:
			_run(view, 1.0, 0.0, func() -> void: worst[0] = maxf(worst[0], view.motion.hands_apart()))
			view.attacked()
		t.ok(worst[0] < view.height * 0.13, "%s keeps hold, %.2f off at worst for %.2f tall" % [def_id, worst[0], view.height])
		view.free()


func test_the_body_coils_before_it_strikes(t: T) -> void:
	for def_id: StringName in [&"human_vanguard", &"orc_dreadnought"]:
		var view := _view(def_id)
		_run(view, 0.5, 0.0)
		view.attacked()
		var least := [0.0]
		_run(view, 0.6, 0.0, func() -> void:
			if view.motion.is_winding_up():
				least[0] = minf(least[0], view.motion.torso.x))
		t.ok(least[0] < -0.6, "%s twists right back, %.2f" % [def_id, least[0]])
		view.free()
