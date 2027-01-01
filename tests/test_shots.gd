extends RefCounted


func _shooters(defs: Defs) -> Array:
	return (defs.units.keys() + defs.buildings.keys()).filter(func(id: StringName) -> bool: return defs.weapon(id).has("shot"))


func _look(weapon: Dictionary) -> String:
	return "%s %s %s %s" % [weapon.get("shot"), weapon.get("color"), weapon.get("rounds", 1), weapon.get("burst", "")]


func test_everything_that_attacks_has_its_own_weapon(t: T) -> void:
	var defs := Defs.load_all(true)
	var looks := {}
	for table: Dictionary in [defs.units, defs.buildings]:
		for id: StringName in table:
			var def: Dictionary = table[id]
			if not def.has("damage") or def.get("class") == "worker":
				continue
			var weapon := defs.weapon(id)
			t.ok(weapon.has("moves") or weapon.has("shot"), "%s has a weapon" % id)
			if def.range > UnitMotion.MELEE_REACH:
				t.ok(weapon.has("shot"), "%s shoots something" % id)
				if not String(id).ends_with("_mobile"):
					t.ok(not looks.has(_look(weapon)), "%s doesn't shoot like %s" % [id, looks.get(_look(weapon))])
					looks[_look(weapon)] = id
			for move: String in weapon.get("moves", []):
				t.ok(UnitMotion.MOVES.has(move), "%s knows how to %s" % [id, move])
			if table == defs.units and weapon.has("shot") and not weapon.has("moves"):
				t.ok(UnitMotion.AIMS.has(weapon.get("pose")), "%s knows how to hold it" % id)
				if weapon.pose in ["rifle", "snipe", "pump", "hose", "blast"]:
					t.ok(weapon.has("barrel"), "%s takes aim" % id)
			t.ok(weapon.get("gap", 0.0) * weapon.get("rounds", 1) < def.cooldown * 0.75, "%s is done before the next attack" % id)
	for id: StringName in defs.weapons:
		t.ok(defs.units.has(id) or defs.buildings.has(id), "%s exists" % id)
	t.eq(defs.weapon(&"human_incinerator").shot, "flames", "the Incinerator throws fire")


func test_every_shot_shows(t: T) -> void:
	var defs := Defs.load_all(true)
	var shots := Shots.new()
	for id: StringName in _shooters(defs):
		var view := EntityView.make(id, defs, 0)
		var end := view.muzzle()
		# What is on top aims by itself, wherever it sits.
		var top := view.find_child("Turret", true, false) as Node3D
		var front := end.x - (minf(top.position.x, 0.0) if top != null else 0.0)
		# A throwing arm lies back at rest and lets go at the top, which test_vehicle_motion.gd looks at.
		t.ok(end.is_finite() and (front > 0.1 or view.weapon.get("from") == "back" or view.weapon.get("pose") in ["drop", "catapult"]) and end.y > view.lift - 0.2 + 0.4 * float(view.lift == 0.0) and end.y < view.lift + view.height * 1.1, "%s shoots from its front, %s" % [id, end])
		var before := shots.drawn
		shots.fire(view, view.weapon, Vector3(6, 1, 0))
		t.ok(shots.drawn > before, "%s shows at once" % id)
		var first := shots.drawn
		for i in 90:
			shots.step(1.0 / 60.0)
		t.ok(shots.drawn > first or view.weapon.get("rounds", 1) == 1, "%s keeps firing" % id)
		t.ok(not shots.busy(), "%s finishes" % id)
		view.free()
	shots.free()


func test_the_fallen_stop_shooting(t: T) -> void:
	var defs := Defs.load_all(true)
	var shots := Shots.new()
	var view := EntityView.make(&"human_incinerator", defs, 0)
	shots.fire(view, view.weapon, Vector3(6, 1, 0))
	shots.step(0.1)
	view.die()
	var before := shots.drawn
	for i in 60:
		shots.step(1.0 / 60.0)
	t.eq(shots.drawn, before, "no more flames")
	view.free()
	shots.free()


func test_shots_leave_with_the_blow(t: T) -> void:
	var defs := Defs.load_all(true)
	for id: StringName in [&"human_rifleman", &"human_incinerator", &"dwarf_behemoth", &"human_paladin"]:
		var view := EntityView.make(id, defs, 0)
		view.animate(1.0 / 60.0, 0.0)
		t.ok(not view.loose(true), "%s holds its fire" % id)
		view.attacked()
		var left := -1.0
		var times := 0
		for i in 60:
			view.animate(1.0 / 60.0, 0.0)
			if view.loose(true):
				times += 1
				left = i / 60.0
		t.eq(times, 1, "%s lets go once" % id)
		t.ok(left > 0.02 and left < 0.45, "%s after a short wind-up, %.2f s" % [id, left])
		view.attacked()
		t.ok(view.loose(false), "%s doesn't wait when nobody sees it" % id)
		view.free()


func test_a_flamethrower_sweeps_while_it_burns(t: T) -> void:
	var view := EntityView.make(&"human_incinerator", Defs.load_all(true), 0)
	view.attacked()
	var twist: Array[float] = []
	for i in 70:
		view.animate(1.0 / 60.0, 0.0)
		if view.motion.is_swinging():
			twist.append(view.motion.gun_way().z)
	t.ok(twist.max() > 0.12 and twist.min() < -0.12, "from side to side, %.2f to %.2f" % [twist.min(), twist.max()])
	view.free()


func test_elves_and_humans_attack_as_in_their_pictures(t: T) -> void:
	var defs := Defs.load_all(true)
	t.eq(defs.weapon(&"elf_vineweaver").shot, "arrow", "an archer")
	t.eq(defs.weapon(&"elf_vineweaver").pose, "bow", "who draws a bow")
	t.ok(not defs.weapon(&"elf_sylvan_stalker").has("pair"), "one blade")
	t.eq(defs.weapon(&"elf_sporeling").pose, "lob", "throws what it holds")
	t.ok(defs.weapon(&"human_atlas").rounds >= 5, "a rotary cannon")
	var view := EntityView.make(&"elf_spore_titan", defs, 0)
	var ends := range(3).map(func(i: int) -> Vector3: return view.muzzle(i))
	t.ok(ends.all(func(end: Vector3) -> bool: return end.y > view.height * 0.6), "spores leave the mushrooms on its back, %s" % [ends])
	t.ok(ends[1].distance_to(ends[2]) > 0.8, "each from its own")
	view.free()


## The models follow the owner's pictures, and what they fire follows the models.
func test_orcs_fire_what_they_carry(t: T) -> void:
	var defs := Defs.load_all(true)
	t.eq(defs.weapon(&"orc_deadeye").shot, "bolt", "a lightning gun")
	t.eq(defs.weapon(&"orc_boomshoota").shot, "rocket", "a rocket on the shoulder")
	t.eq(defs.weapon(&"orc_bombardier").shot, "rocket", "a rocket under the arm")


func test_a_quake_throws_up_dirt(t: T) -> void:
	var shots := Shots.new()
	shots.quake(Vector3.ZERO, 1.0, 1.0)
	t.ok(shots.drawn >= 10, "%d bits of dirt" % shots.drawn)
	shots.free()

func test_shots_leave_from_the_end_of_the_gun(t: T) -> void:
	var defs := Defs.load_all(true)
	for id: StringName in defs.weapons:
		if not defs.weapon(id).has("barrel"):
			continue
		var view := EntityView.make(id, defs, 0)
		for i in 30:
			view.animate(1.0 / 60.0, 0.0)
		view.attacked()
		for i in 60:
			view.animate(1.0 / 60.0, 0.0)
			if view.loose(true):
				break
		var arm := view.find_child("ArmR", true, false) as MeshInstance3D
		var way := view.motion.gun_way()
		var far := -INF
		var place := view.transform * (arm.get_parent() as Node3D).transform * arm.transform
		for surface in arm.mesh.get_surface_count():
			for p: Vector3 in arm.mesh.surface_get_arrays(surface)[Mesh.ARRAY_VERTEX]:
				far = maxf(far, (place * p).dot(way))
		var short := far - view.muzzle().dot(way)
		t.ok(short < view.height * 0.05, "%s: from the very end of its gun, not %.2f m behind it" % [id, short])
		view.free()
