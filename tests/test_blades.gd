extends RefCounted
## A blade cuts with its edge, never with its flat.

const DT := 1.0 / 240.0


## How a blade lies in the hand: the way it points, and the way its flat faces.
func _blade(arm: MeshInstance3D) -> Array[Vector3]:
	var points := PackedVector3Array()
	for i in arm.mesh.get_surface_count():
		points.append_array(arm.mesh.surface_get_arrays(i)[Mesh.ARRAY_VERTEX])
	var tip := Vector3.ZERO
	for p in points:
		if p.length() > tip.length():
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
	var blade := _blade(arm)
	var before := Vector3.INF
	var edge := 0.0
	var all := 0.0
	while motion._act >= 0.0 and motion._act < motion.timing().x + motion.timing().y:
		var swinging := motion.is_swinging()
		view.animate(DT, 0.0)
		var at: Transform3D = motion._model.transform * arm.transform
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
	# The Paladin is not here: since its new model it carries a gun and a barrier, with no edge to lead.
	for def_id: StringName in [&"human_vanguard", &"elf_sylvan_stalker", &"elf_thornling",
			&"dwarf_rune_berserker", &"orc_gretchin_raider", &"orc_gorefang"]:
		for move: String in Defs.load_all().weapon(def_id).moves:
			if move != "thrust":
				# No two of them sway alike, so the worst of a few counts.
				var share := 1.0
				for sway: float in [0.0, 1.7, 3.1, 4.9, 6.6, 8.3]:
					share = minf(share, _edge_share(def_id, move, sway))
				t.ok(share > 0.9, "%s leads a %s with the edge, %.2f" % [def_id, move, share])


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
	for moves: Array in [["slash", "chop"], ["slash", "thrust", "chop"]]:
		motion._moves = moves
		t.eq(_blows(motion).size(), moves.size() * 2, "%d moves with each arm" % moves.size())
	view.free()
