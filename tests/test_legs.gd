extends RefCounted
## Legs bend at the knees and ankles their models really have: skin doesn't tear and feet don't slide.

const DT := 1.0 / 60.0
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
	for p in points:
		var foot := Basis(Vector3.BACK, bend.y * (1.0 - smoothstep(ankle.y - soft * 0.4, ankle.y + soft * 0.6, p.y)))
		var shin := Basis(Vector3.BACK, bend.x * (1.0 - smoothstep(knee.y - soft, knee.y + soft, p.y)))
		out.append(place * (shin * (foot * (p - ankle) + ankle - knee) + knee))
	return out


func test_legs_neither_tear_nor_slide(t: T) -> void:
	for def_id in WALKERS:
		var view := EntityView.make(def_id, Defs.load_all(), 0)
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
		t.ok(slid / maxi(1, steps) < speed * DT * 0.12, "%s: planted foot slides %.1f mm a frame, body %.1f" % [def_id, 1000.0 * slid / maxi(1, steps), 1000.0 * speed * DT])
		view.free()
