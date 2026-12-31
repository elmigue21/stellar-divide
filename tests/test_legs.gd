extends RefCounted
## Legs bend at the knees and ankles their models really have: skin doesn't tear and feet don't slide.

const DT := 1.0 / 60.0
## Their planted feet are measured too; tearing is measured on everything with legs.
const WALKERS: Array[StringName] = [&"human_vanguard", &"elf_thornling", &"dwarf_ironguard", &"orc_gretchin_raider",
		&"human_rifleman", &"orc_gorefang", &"human_paladin", &"dwarf_thunderer"]


## Every corner of a leg as figure.gdshaderinc bends it, standing on the view's ground.
func _bent(view: EntityView, leg: MeshInstance3D, points: PackedVector3Array) -> PackedVector3Array:
	var bend: Vector4 = leg.get_instance_shader_parameter("bend")
	var build: Vector4 = leg.get_instance_shader_parameter("build")
	var knee := Vector3(build.y, build.w, 0)
	var ankle := Vector3(build.z, bend.z, 0)
	var soft := build.x
	var place: Transform3D = view.motion._model.transform * leg.transform
	var out := PackedVector3Array()
	if bend.w > 3.5:
		for p in points:
			var grip := smoothstep(absf(build.w) * 0.16, absf(build.w), Vector2(p.x, p.z).length())
			var way := atan2(absf(p.z), p.x)
			var at := fposmod(bend.x + ((0.0 if p.x > 0.0 else 0.5) if build.w < 0.0 else 0.0 if way < 0.75 else 1.0 / 3.0 if way < 2.0 else 2.0 / 3.0), 1.0)
			var u := maxf(0.0, at * 2.0 - 1.0)
			var step := Vector3(bend.y * (1.0 - 4.0 * at if at < 0.5 else lerpf(-1.0, 1.0, u * u * (3.0 - 2.0 * u))), bend.z * sin(PI * u), 0)
			out.append(place * (p + (step + Vector3(build.x, build.y, build.z)) * grip))
		return out
	for p in points:
		var foot := Basis(Vector3.BACK, bend.y * (1.0 - smoothstep(ankle.y - soft * 0.4, ankle.y + soft * 0.6, p.y)))
		var shin := Basis(Vector3.BACK, bend.x * (1.0 - smoothstep(knee.y - soft, knee.y + soft, p.y)))
		out.append(place * (shin * (foot * (p - ankle) + ankle - knee) + knee))
	return out


func test_legs_neither_tear_nor_slide(t: T) -> void:
	for def_id: StringName in Defs.load_all().units:
		var view := EntityView.make(def_id, Defs.load_all(), 0)
		if view.find_child("LegL", true, false) == null:
			view.free()
			continue
		var speed: float = Defs.load_all().unit(def_id).speed
		var leg: MeshInstance3D = view.find_child("LegL", true, false)
		var arrays := leg.mesh.surface_get_arrays(0)
		var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var corners: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
		var low := leg.mesh.get_aabb().position.y
		var sole := range(points.size()).filter(func(i: int) -> bool: return points[i].y < low + 0.02)
		for i in 60:
			view.position.x += speed * DT
			view.animate(DT, 0.0)
		var torn := 0
		var edges := 0
		var before := INF
		var slid := 0.0
		var steps := 0
		for i in 45:
			view.position.x += speed * DT
			view.animate(DT, 0.0)
			var bent := _bent(view, leg, points)
			if i % 6 == 0:
				for j in range(0, corners.size(), 3):
					var a := corners[j]
					var b := corners[j + 1]
					var was := points[a].distance_to(points[b])
					edges += 1
					if bent[a].distance_to(bent[b]) > was * 2.0 + 0.03:
						torn += 1
			var at: float = view.position.x + sole.reduce(func(sum: float, k: int) -> float: return sum + bent[k].x, 0.0) / sole.size()
			var planted := lerpf(0.34, 0.6, view.motion.weight)
			if view.motion.phase > 0.03 and view.motion.phase < planted - 0.03:
				if before != INF:
					slid += absf(at - before)
					steps += 1
				before = at
			else:
				before = INF
		t.ok(torn < edges * 0.004, "%s: %d of %d edges torn" % [def_id, torn, edges])
		if def_id in WALKERS:
			t.ok(slid / maxi(1, steps) < speed * DT * 0.12, "%s: planted foot slides %.1f mm a frame, body %.1f" % [def_id, 1000.0 * slid / maxi(1, steps), 1000.0 * speed * DT])
		view.free()


## Roots don't fold like a leg: each reaches, takes hold and pulls in its turn, and what holds stays put.
func test_roots_creep(t: T) -> void:
	var view := EntityView.make(&"elf_carnivora", Defs.load_all(), 0)
	var speed: float = Defs.load_all().unit(&"elf_carnivora").speed
	var leg: MeshInstance3D = view.find_child("LegR", true, false)
	var points: PackedVector3Array = leg.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
	var far := 0.0
	for p in points:
		far = maxf(far, Vector2(p.x, p.z).length())
	var low := leg.mesh.get_aabb().position.y
	# Where the front, the side and the back root touch the ground.
	var soles := [[], [], []]
	for i in points.size():
		var p := points[i]
		if p.y < low + 0.06 and Vector2(p.x, p.z).length() > far * 0.6:
			var way := atan2(absf(p.z), p.x)
			soles[0 if way < 0.75 else 1 if way < 2.0 else 2].append(i)
	for i in 60:
		view.position.x += speed * DT
		view.animate(DT, 0.0)
	var before := [null, null, null]
	var slid := 0.0
	var held := 0
	var most := 0
	var fewest := 3
	var lowest := INF
	for i in 60:
		view.position.x += speed * DT
		view.animate(DT, 0.0)
		var bent := _bent(view, leg, points)
		var holding := 0
		for k in 3:
			var sum := Vector3.ZERO
			for j: int in soles[k]:
				sum += bent[j]
				lowest = minf(lowest, bent[j].y)
			sum = sum / soles[k].size() + view.position
			if sum.y < 0.07:
				holding += 1
				if before[k] != null:
					slid += absf(sum.x - before[k].x)
					held += 1
				before[k] = sum
			else:
				before[k] = null
		most = maxi(most, holding)
		fewest = mini(fewest, holding)
	t.ok(held > 20 and slid / held < speed * DT * 0.2, "roots that hold slide %.1f mm a frame, body %.1f" % [1000.0 * slid / maxi(1, held), 1000.0 * speed * DT])
	t.ok(fewest < 3 and most > fewest, "they take turns: %d to %d of 3 hold" % [fewest, most])
	t.ok(lowest > -0.06, "none goes under the ground: %.2f" % lowest)
	view.free()
