extends RefCounted
## A great hammer is held in both hands with its head over the shoulder. The hands go first, the head comes round after
## them, and it lands with its face.

const DT := 1.0 / 120.0
const OWNERS: Array[StringName] = [&"human_juggernaut", &"dwarf_mountainbreaker", &"dwarf_runewarden", &"orc_warbrute"]


## Goes through one blow and calls each(hold, motion) at every step.
func _blow(def_id: StringName, move: String, each: Callable) -> void:
	var view := EntityView.make(def_id, Defs.load_all(), 0)
	var motion: UnitMotion = view.motion
	for i in 60:
		view.animate(DT, 0.0)
	motion._begin_attack()
	while motion.move() != move:
		motion._begin_attack()
	motion._let_go = true
	motion._since_strike = 0.0
	while motion._act >= 0.0:
		view.animate(DT, 0.0)
		each.call(motion.hammer, motion)
	view.free()


func test_both_hands_stay_on_the_handle(t: T) -> void:
	for def_id in OWNERS:
		for move: String in Defs.load_all().weapon(def_id).moves:
			var off := [0.0]
			_blow(def_id, move, func(hold: TwoHands, motion: UnitMotion) -> void:
				off[0] = maxf(off[0], hold.slip() / motion._tall))
			t.ok(off[0] < 0.03, "%s keeps hold through a %s, off by %.3f" % [def_id, move, off[0]])


func test_the_head_is_carried_over_the_right_shoulder(t: T) -> void:
	for def_id in OWNERS:
		for fighting: bool in [false, true]:
			var view := EntityView.make(def_id, Defs.load_all(), 0)
			if fighting:
				view.attacked()
			for i in 260 if fighting else 60:
				view.animate(DT, 0.0)
			var motion := view.motion
			if fighting:
				motion._since_strike = 0.0
				for i in 60:
					motion._act = -1.0
					view.animate(DT, 0.0)
			var hold := motion.hammer
			var head := hold.head()
			t.ok(head.y > motion._shoulder * 0.95, "%s: up at the shoulder, %.2f of %.2f" % [def_id, head.y, motion._shoulder])
			t.ok(head.z > 0.05 * motion._tall, "%s: on the right" % def_id)
			t.ok(head.x < hold.grip().x, "%s: behind the hands, not pointed at the enemy" % def_id)
			view.free()


func test_a_swing_starts_with_the_head_on_the_right(t: T) -> void:
	for def_id in OWNERS:
		var last := [Vector3.ZERO, Vector3.ZERO]
		_blow(def_id, "slash", func(hold: TwoHands, motion: UnitMotion) -> void:
			if motion._act >= 0.0 and motion._act < motion.timing().x:
				last[0] = hold.head() / motion._tall
			elif motion.is_swinging() and motion._act < motion.timing().x + motion.timing().y:
				last[1] = hold.head() / motion._tall)
		t.ok(last[0].z > 0.35, "%s: drawn back on its right, %.2f" % [def_id, last[0].z])
		t.ok(last[0].x < 0.2, "%s: not in front, %.2f" % [def_id, last[0].x])
		t.ok(last[1].x > 0.4, "%s: and lands in front, %.2f" % [def_id, last[1].x])


func test_a_slam_comes_from_behind_the_head(t: T) -> void:
	for def_id in OWNERS:
		var seen := [Vector3.ZERO, Vector3.ZERO, 0.0]
		_blow(def_id, "chop", func(hold: TwoHands, motion: UnitMotion) -> void:
			if motion._act < 0.0:
				return
			seen[2] = maxf(seen[2], hold.head().y / motion._tall)
			if motion._act < motion.timing().x:
				seen[0] = hold.head() / motion._tall
			elif motion._act < motion.timing().x + motion.timing().y:
				seen[1] = hold.head() / motion._tall)
		t.ok(seen[0].x < -0.1, "%s: hanging behind, %.2f" % [def_id, seen[0].x])
		t.ok(seen[2] > 1.0, "%s: over its head, %.2f" % [def_id, seen[2]])
		t.ok(seen[1].x > 0.4 and seen[1].y < 0.4, "%s: down in front, %s" % [def_id, seen[1]])


func test_the_face_leads_and_the_hands_go_first(t: T) -> void:
	for def_id in OWNERS:
		for move: String in Defs.load_all().weapon(def_id).moves:
			var heads: Array[Vector3] = []
			var faces: Array[Vector3] = []
			var hands: Array[Vector3] = []
			_blow(def_id, move, func(hold: TwoHands, motion: UnitMotion) -> void:
				if motion.is_swinging() and motion._act < motion.timing().x + motion.timing().y:
					heads.append(hold.head())
					faces.append(hold.face())
					hands.append(hold.grip()))
			var all := 0.0
			var led := 0.0
			for i in range(1, heads.size()):
				var step := heads[i] - heads[i - 1]
				all += step.length()
				led += step.dot(faces[i])
			t.ok(led / all > 0.75, "%s: a %s leads with the face, %.2f" % [def_id, move, led / all])
			var half := heads.size() / 2
			var gone := func(path: Array[Vector3]) -> float: return path[half].distance_to(path[0]) / path[-1].distance_to(path[0])
			t.ok(gone.call(hands) > gone.call(heads), "%s: in a %s the head trails the hands, %.2f to %.2f" % [def_id, move, gone.call(heads), gone.call(hands)])


func test_it_never_goes_through_its_owner(t: T) -> void:
	for def_id in OWNERS:
		for move: String in Defs.load_all().weapon(def_id).moves:
			var near := [INF]
			_blow(def_id, move, func(hold: TwoHands, motion: UnitMotion) -> void:
				var head := hold.head()
				var off := Vector2(head.x - motion.torso.y * -head.y * 0.5, head.z).length() if head.y < motion._tall * 0.9 else INF
				near[0] = minf(near[0], off / motion._tall))
			t.ok(near[0] > 0.14, "%s: a %s keeps clear of its own body, %.2f" % [def_id, move, near[0]])


## How deep the deepest part of the hammer is inside the body, in metres.
static func sunk(motion: UnitMotion) -> float:
	var body := motion._body.mesh
	var points := PackedVector3Array()
	var normals := PackedVector3Array()
	for i in body.get_surface_count():
		var arrays := body.surface_get_arrays(i)
		points.append_array(arrays[Mesh.ARRAY_VERTEX])
		normals.append_array(arrays[Mesh.ARRAY_NORMAL])
	# A beard is in the way as much as a chest.
	for part in motion.loose.parts:
		if String(part.node.name).contains("Beard"):
			var hair := (part.node as MeshInstance3D).mesh.surface_get_arrays(0)
			for point: Vector3 in hair[Mesh.ARRAY_VERTEX]:
				points.append(part.rest * point)
			for normal: Vector3 in hair[Mesh.ARRAY_NORMAL]:
				normals.append(part.rest.basis * normal)
	var hold := motion.hammer
	var box := hold._hammer.mesh.get_aabb()
	var spots := PackedVector3Array()
	for k in 25:
		spots.append(Vector3(0, lerpf(box.position.y, box.end.y, k / 24.0), 0))
	for x in 3:
		for y in 3:
			for z in 3:
				spots.append(Vector3(lerpf(box.position.x, box.end.x, x / 2.0), hold._long + (y - 1) * (box.end.y - hold._long) * 0.8, lerpf(box.position.z, box.end.z, z / 2.0)))
	var upper := Basis(Vector3.BACK, motion.torso.y) * Basis(Vector3.RIGHT, motion.torso.z) * Basis(Vector3.UP, motion.torso.x)
	var waist := Vector3(0, motion._waist, 0)
	# Shoulder plates turn with the arms.
	for arm in motion._arms:
		var place := Transform3D(upper, waist - upper * waist).affine_inverse() * arm.transform
		var plate := (arm as MeshInstance3D).mesh
		for i in plate.get_surface_count():
			var arrays := plate.surface_get_arrays(i)
			for k in arrays[Mesh.ARRAY_VERTEX].size():
				if arrays[Mesh.ARRAY_VERTEX][k].length() < hold._reach * 0.45:
					points.append(place * arrays[Mesh.ARRAY_VERTEX][k])
					normals.append(place.basis * arrays[Mesh.ARRAY_NORMAL][k])
	var deepest := 0.0
	for spot in spots:
		var at := upper.inverse() * (hold._hammer.transform * spot - waist) + waist
		var nearest := INF
		var out := 0.0
		for i in points.size():
			var far := at.distance_squared_to(points[i])
			if far < nearest:
				nearest = far
				out = (at - points[i]).dot(normals[i])
		deepest = maxf(deepest, -out)
	return deepest


func test_a_resting_hammer_stays_outside_its_owner(t: T) -> void:
	for def_id in OWNERS:
		for speed: float in [0.0, 3.0]:
			for fighting: bool in [false, true]:
				var view := EntityView.make(def_id, Defs.load_all(), 0)
				var deepest := 0.0
				for i in 90:
					if fighting:
						view.motion._since_strike = 0.0
						view.motion._act = -1.0
					view.motion.update(DT * 4.0, speed, 0.0, false)
					if i > 40 and i % 16 == 0:
						deepest = maxf(deepest, sunk(view.motion))
				t.ok(deepest < 0.03, "%s at speed %d%s: %.2f m deep in its body" % [def_id, speed, " on guard" if fighting else "", deepest])
				view.free()


func test_the_fallen_keep_their_hammer(t: T) -> void:
	for def_id in OWNERS:
		var view := EntityView.make(def_id, Defs.load_all(), 0)
		for i in 60:
			view.animate(DT, 0.0)
		view.die()
		for i in 200:
			view.animate(DT, 0.0)
		t.ok(view.motion.hammer.slip(1) < 0.05 * view.motion._tall, "%s has not let go, %.2f" % [def_id, view.motion.hammer.slip(1)])
		view.free()
