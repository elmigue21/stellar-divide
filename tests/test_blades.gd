extends RefCounted
## A blade cuts with its edge, never with its flat.

const DT := 1.0 / 240.0


## How a blade lies in the hand: the way it points, and the way its flat faces.
func _blade(arm: MeshInstance3D, tip := Vector3.ZERO) -> Array[Vector3]:
	var points := PackedVector3Array()
	for i in arm.mesh.get_surface_count():
		points.append_array(arm.mesh.surface_get_arrays(i)[Mesh.ARRAY_VERTEX])
	var known := tip != Vector3.ZERO
	for p in points:
		if not known and p.length() > tip.length():
			tip = p
	var end := Array(points).filter(func(p: Vector3) -> bool: return p.distance_to(tip) < tip.length() * 0.3)
	var middle: Vector3 = end.reduce(func(sum: Vector3, p: Vector3) -> Vector3: return sum + p, Vector3.ZERO) / end.size()
	var way := (tip - middle).normalized()
	var side := way.cross(Vector3.UP).normalized()
	var flat := side
	var least := INF
	for i in 36:
		var across := side.rotated(way, i * PI / 36.0)
		var thick := 0.0
		for p: Vector3 in end:
			thick += pow((p - middle).dot(across), 2)
		if thick < least:
			least = thick
			flat = across
	return [tip, way, flat]


## What the shader does to everything beyond a bent elbow.
func _fore(arm: MeshInstance3D) -> Transform3D:
	var bent: Variant = arm.get_instance_shader_parameter("bend")
	if bent == null or bent.w != 5.0:
		return Transform3D.IDENTITY
	var build: Vector4 = arm.get_instance_shader_parameter("build")
	var elbow := Vector3(build.x, build.y, build.z)
	var turn := Basis(Vector3.BACK, bent.x)
	return Transform3D(turn, elbow - turn * elbow)


## Everything that happens in one blow: calls each(tip, middle of the blade, motion) at every step, seen from the body.
func _through(def_id: StringName, move: String, each: Callable) -> void:
	var view := EntityView.make(def_id, Defs.load_all(), 0)
	var motion: UnitMotion = view.motion
	for i in 60:
		view.animate(1.0 / 60.0, 0.0)
	for i in 50:
		if motion.move() == move and motion._main_arm == 1 and motion._act >= 0.0:
			break
		motion._begin_attack()
	motion._let_go = true
	motion._since_strike = 0.0
	var arm: MeshInstance3D = view.find_child("ArmR", true, false)
	var end: Array = view.weapon.get("tip", [0, 0, 0])
	var blade := _blade(arm, Vector3(end[0], end[1], end[2]))
	for i in 55:
		view.animate(1.0 / 60.0, 0.0)
		var at := arm.transform * _fore(arm)
		each.call(at * blade[0], at * (blade[0] - blade[1] * blade[0].length() * 0.3), motion)
	view.free()


func test_no_sword_goes_through_its_owner(t: T) -> void:
	for def_id: StringName in [&"human_vanguard", &"human_paladin", &"elf_sylvan_stalker", &"elf_thornling", &"elf_briar_guardian",
			&"dwarf_rune_berserker", &"orc_gretchin_raider", &"orc_gorefang", &"orc_dreadnought"]:
		for move: String in Defs.load_all().weapon(def_id).moves:
			var nearest := [INF]
			_through(def_id, move, func(tip: Vector3, middle: Vector3, motion: UnitMotion) -> void:
				var upper := Basis(Vector3.BACK, motion.torso.y) * Basis(Vector3.RIGHT, motion.torso.z) * Basis(Vector3.UP, motion.torso.x)
				var waist := Vector3(0, motion._waist, 0)
				for k in 5:
					# The chest turns with the blow; the legs under it stay.
					var spot := middle.lerp(tip, k / 4.0)
					if spot.y > motion._waist:
						spot = upper.inverse() * (spot - waist) + waist
					if spot.y < motion._tall:
						nearest[0] = minf(nearest[0], Vector2(spot.x / 0.1, spot.z / 0.14).length() / motion._tall))
			t.ok(nearest[0] > 1.0, "%s keeps its blade off itself in a %s, %.2f" % [def_id, move, nearest[0]])


func _head(def_id: StringName) -> float:
	var view := EntityView.make(def_id, Defs.load_all(), 0)
	var body: MeshInstance3D = view.find_child("Body", true, false)
	var top := body.position.y + body.get_aabb().end.y
	view.free()
	return top


func test_a_hammer_in_one_hand_is_heaved_overhead_or_swung_wide(t: T) -> void:
	for def_id: StringName in [&"dwarf_ironguard"]:  # Great hammers are in test_hammers.gd.
		var weapon := Defs.load_all().weapon(def_id)
		t.ok(weapon.get("heavy", false) and weapon.moves == ["chop", "slash"], "%s slams and swings" % def_id)
		var seen := {}
		for move: String in weapon.moves:
			var high := [-INF, INF, INF, -INF]
			var head := _head(def_id)
			_through(def_id, move, func(tip: Vector3, _middle: Vector3, motion: UnitMotion) -> void:
				if motion._act >= 0.0 and motion._act < motion.timing().x + motion.timing().y + 0.05:
					high[0] = maxf(high[0], tip.y / head)
					var way := atan2(-tip.z, tip.x)
					if motion.is_swinging():
						high[1] = minf(high[1], tip.y / motion._tall)
						high[2] = minf(high[2], way)
						high[3] = maxf(high[3], way))
			seen[move] = high
		t.ok(seen.chop[0] > 0.85,  # The wings on its helmet stand higher than its head.
				 "%s raises it over its head, %.2f" % [def_id, seen.chop[0]])
		t.ok(seen.chop[1] < 0.35, "%s brings it down low, %.2f" % [def_id, seen.chop[1]])
		t.ok(seen.slash[3] - seen.slash[2] > 1.9, "%s swings wide, %.2f" % [def_id, seen.slash[3] - seen.slash[2]])


## How much of a blow is the edge going first, from 0 (all flat) to 1 (all edge).
func _edge_share(def_id: StringName, move: String, sway: float) -> float:
	var view := EntityView.make(def_id, Defs.load_all(), 0)
	var motion: UnitMotion = view.motion
	motion._seed = sway
	motion._age = sway
	for i in 50:
		if motion.move() == move and motion._main_arm == 1 and motion._act >= 0.0:
			break
		motion._begin_attack()
	motion._let_go = true
	var arm: MeshInstance3D = view.find_child("ArmR", true, false)
	var end: Array = view.weapon.get("tip", [0, 0, 0])
	var blade := _blade(arm, Vector3(end[0], end[1], end[2]))
	var before := Vector3.INF
	var edge := 0.0
	var all := 0.0
	while motion._act >= 0.0 and motion._act < motion.timing().x + motion.timing().y:
		var swinging := motion.is_swinging()
		view.animate(DT, 0.0)
		var at: Transform3D = motion._model.transform * arm.transform * _fore(arm)
		var tip := at * blade[0]
		var way := (at.basis * blade[1]).normalized()
		if swinging:
			var moved := (tip - before).slide(way)
			all += moved.length()
			edge += absf(moved.dot(way.cross(at.basis * blade[2]).normalized()))
		before = tip
	view.free()
	return edge / all


func test_the_edge_leads_the_blow(t: T) -> void:
	for def_id: StringName in [&"human_vanguard", &"human_paladin", &"elf_sylvan_stalker", &"elf_thornling",
			&"dwarf_rune_berserker", &"orc_gretchin_raider", &"orc_gorefang",
			&"dwarf_ironguard", &"orc_dreadnought"]:
		for move: String in Defs.load_all().weapon(def_id).moves:
			if move != "thrust":
				# No two of them sway alike, so the worst of a few counts.
				var share := 1.0
				for sway: float in [0.0, 1.7, 3.1, 4.9, 6.6, 8.3]:
					share = minf(share, _edge_share(def_id, move, sway))
				t.ok(share > 0.87, "%s leads a %s with the edge, %.2f" % [def_id, move, share])


## How often each arm makes each move, over many blows.
func _blows(motion: UnitMotion) -> Dictionary:
	var made := {}
	for i in 24:
		motion._begin_attack()
		var key := [motion.move(), motion._main_arm]
		made[key] = made.get(key, 0) + 1
	return made


func test_a_blade_in_one_hand_does_all_the_cutting(t: T) -> void:
	for def_id: StringName in [&"human_vanguard", &"elf_thornling", &"orc_gretchin_raider"]:
		var view := EntityView.make(def_id, Defs.load_all(), 0)
		for key: Array in _blows(view.motion):
			t.eq(key[1], 1, "%s's %s uses the blade" % [def_id, key[0]])
		view.free()


func test_both_fists_learn_every_move(t: T) -> void:
	var view := EntityView.make(&"orc_gorefang", Defs.load_all(), 0)
	var motion: UnitMotion = view.motion
	motion._armed = false
	motion._only = -1
	for moves: Array in [["slash", "chop"], ["slash", "thrust", "chop"]]:
		motion._moves = moves
		t.eq(_blows(motion).size(), moves.size() * 2, "%d moves with each arm" % moves.size())
	view.free()
