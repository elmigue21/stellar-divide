extends RefCounted
## Heads look around, watch whoever they fight, stay steady on the march and go limp in death.

const DT := 1.0 / 60.0


func _fighters(defs: Defs) -> Array:
	# Aircraft look where they fly, and a nest has nothing to look with.
	return defs.units.keys().filter(func(id: StringName) -> bool: return not defs.unit(id).get("class") in ["worker", "air"] and defs.unit(id).speed > 0)


func test_everyone_has_a_head_that_turns(t: T) -> void:
	var defs := Defs.load_all()
	for id: StringName in _fighters(defs):
		var view := EntityView.make(id, defs, 0)
		var gaze := view.motion.gaze
		if view._turret != null and not gaze.has_head():
			view.free()  # What sits on top looks around as a whole.
			continue
		t.ok(gaze.has_head(), "%s has a head" % id)
		var body := view.motion._body
		var inside := 0
		var all := 0
		for i in body.mesh.get_surface_count():
			for p: Vector3 in body.mesh.surface_get_arrays(i)[Mesh.ARRAY_VERTEX]:
				all += 1
				inside += 1 if gaze.share_at(p) > 0.9 else 0
		var share := inside / float(all)
		t.ok(share > 0.04 and share < 0.75, "%s: its head is where its neck says, %.2f of its body" % [id, share])
		view.free()


func test_the_idle_look_around(t: T) -> void:
	var defs := Defs.load_all()
	for id: StringName in [&"human_rifleman", &"orc_warbrute", &"dwarf_thunderer", &"elf_ironbark", &"human_atlas"]:
		var view := EntityView.make(id, defs, 0)
		var least := INF
		var most := -INF
		var still := 0
		var was := 0.0
		for k in 1200:
			view.animate(DT, 0.0)
			var yaw := view.motion.gaze.look.x
			still += 1 if absf(yaw - was) < 0.002 else 0
			was = yaw
			least = minf(least, yaw)
			most = maxf(most, yaw)
		t.ok(most - least > 0.6, "%s looks both ways, %.2f" % [id, most - least])
		t.ok(still > 400, "%s rests its eyes in between, %d frames" % [id, still])
		view.free()


func test_eyes_stay_on_the_enemy(t: T) -> void:
	var defs := Defs.load_all()
	for id: StringName in [&"human_vanguard", &"orc_gorefang", &"dwarf_ironguard", &"elf_vineweaver"]:
		var view := EntityView.make(id, defs, 0)
		for k in 30:
			view.animate(DT, 0.0)
		var body := 0.0
		var face := 0.0
		for blow in 3:
			view.attacked()
			for k in 60:
				view.animate(DT, 0.0)
				if blow > 0:
					body = maxf(body, absf(view.motion.torso.x))
					face = maxf(face, absf(view.motion.torso.x + view.motion.gaze.look.x))
		t.ok(face < body * 0.6, "%s: the body turns %.2f and the face only %.2f" % [id, body, face])
		view.free()


func test_a_head_leads_the_turn_and_is_steady_on_the_march(t: T) -> void:
	var view := EntityView.make(&"human_rifleman", Defs.load_all(), 0)
	var gaze := view.motion.gaze
	gaze._left = INF  # No glances aside, which would come at random.
	for k in 60:
		view.motion.update(DT, 3.0, 0.0, false)
	t.ok(absf(gaze.look.x + view.motion.torso.x) < 0.2, "faces where it goes")
	for k in 20:
		view.motion.update(DT, 3.0, 4.0, false)
	t.ok(gaze.look.x + view.motion.torso.x < -0.1, "looks into the turn, %.2f" % gaze.look.x)
	view.free()


func test_a_beard_goes_with_its_chin(t: T) -> void:
	var view := EntityView.make(&"dwarf_ironguard", Defs.load_all(), 0)
	view.animate(DT, 0.0)
	for part: LooseParts.Part in view.motion.loose.parts:
		if not String(part.node.name).contains("Beard"):
			continue
		var at := part.node.transform.basis.x
		view.motion.gaze.look = Vector3(0.8, 0, 0)
		view.motion._carry_loose(0.0)
		t.ok(at.angle_to(part.node.transform.basis.x) > 0.3, "turns with it")
	view.free()


func test_a_beard_stays_in_front_of_the_chest(t: T) -> void:
	var view := EntityView.make(&"dwarf_ironguard", Defs.load_all(), 0)
	view.animate(DT, 0.0)
	var gaze: Gaze = view.motion.gaze
	var chin := Transform3D(Basis(), Vector3(0.2, 0.95, 0))
	gaze.look = Vector3(0, -0.5, 0)
	var hangs := gaze.carry(chin, true).basis * Vector3.DOWN
	t.ok(hangs.x > -0.01, "chin down, it hangs straight instead of into the chest, %.2f" % hangs.x)
	gaze.look = Vector3(0, 0.5, 0)
	t.ok((gaze.carry(chin, true).basis * Vector3.DOWN).x > 0.3, "chin up, it lifts")
	view.free()


## How much the longest edge in a body grows when its head turns.
static func torn(view: EntityView) -> float:
	var gaze: Gaze = view.motion.gaze
	var mesh := view.motion._body.mesh
	var worst := 0.0
	for side: float in [-0.85, 0.85]:
		gaze.look = Vector3(side, 0.1, 0)
		for i in mesh.get_surface_count():
			var arrays := mesh.surface_get_arrays(i)
			var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var corners: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
			var turned := PackedVector3Array()
			for point in points:
				turned.append(gaze.carry(Transform3D(Basis(), point)).origin)
			for k in range(0, corners.size(), 3):
				for j in 3:
					var a := corners[k + j]
					var b := corners[k + (j + 1) % 3]
					worst = maxf(worst, turned[a].distance_to(turned[b]) - points[a].distance_to(points[b]))
	return worst / view.motion._tall


func test_nothing_on_a_head_tears(t: T) -> void:
	var defs := Defs.load_all()
	for id: StringName in defs.heads:
		var view := EntityView.make(id, defs, 0)
		var much := torn(view)
		# The thick neck of a beast gives more than a helmet with horns may.
		t.ok(much < (0.1 if view.motion.gaze._slant == 0.0 else 0.17), "%s: a turned head stretches it by %.2f of its height" % [id, much])
		view.free()


func test_the_dead_go_limp(t: T) -> void:
	var view := EntityView.make(&"human_vanguard", Defs.load_all(), 0)
	view.animate(DT, 0.0)
	view.die()
	for k in 60:
		view.animate(DT, 0.0)
	var gaze := view.motion.gaze
	t.ok(gaze.look.length() > 0.3, "its head drops, %.2f" % gaze.look.length())
	for k in 30:
		view.animate(DT, 0.0)
	var was := gaze.look
	view.animate(DT, 0.0)
	t.ok(was.distance_to(gaze.look) < 0.01, "and lies still")
	view.free()
