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
	while motion.move() != move or motion._main_arm != 1 or motion._act < 0.0:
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
	for def_id: StringName in [&"human_vanguard", &"human_paladin", &"elf_sylvan_stalker", &"elf_thornling",
			&"dwarf_rune_berserker", &"orc_gretchin_raider", &"orc_gorefang"]:
		for move: String in Defs.load_all().weapon(def_id).moves:
			if move != "thrust":
				# No two of them sway alike, so the worst of a few counts.
				var share := 1.0
				for sway: float in [0.0, 1.7, 3.1, 4.9, 6.6, 8.3]:
					share = minf(share, _edge_share(def_id, move, sway))
				t.ok(share > 0.9, "%s leads a %s with the edge, %.2f" % [def_id, move, share])
