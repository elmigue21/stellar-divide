extends RefCounted
## Siege vehicles: guns kick back along the barrel, arms throw.

const DT := 1.0 / 60.0


func _part(view: EntityView, title: String) -> Node3D:
	return view.find_child(title, true, false)


func _run(view: EntityView, seconds: float, each := Callable()) -> void:
	for i in roundi(seconds / DT):
		view.animate(DT, 0.0)
		if each.is_valid():
			each.call(i * DT)


func test_a_sac_swells_and_squeezes(t: T) -> void:
	var view := Machines.siege("spew", 3.0, true)
	_run(view, 0.5)
	view.attacked()
	var size := [0.0, INF]
	_run(view, 1.2, func(_now: float) -> void:
		size[0] = maxf(size[0], _part(view, "Barrel").scale.x)
		size[1] = minf(size[1], _part(view, "Barrel").scale.x))
	t.ok(size[0] > 1.1 and size[1] < 0.92, "%.2f to %.2f" % [size[1], size[0]])
	view.free()


## How far its gun has slid back.
func _slid(view: EntityView) -> float:
	return 0.1 - _part(view, "Barrel").position.x


func test_a_great_gun_kicks_back_and_creeps_home(t: T) -> void:
	var view := Machines.siege("howitzer")
	_run(view, 0.5)
	t.near(_slid(view), 0.0, 0.01, "at rest")
	view.attacked()
	var when := [0.0, 0.0]
	var flash := [-1.0]
	_run(view, 2.6, func(now: float) -> void:
		if view.loose(true):
			flash[0] = now
		if _slid(view) > when[1]:
			when[0] = now
			when[1] = _slid(view))
	t.ok(when[1] > 0.12 * view.height, "the barrel slides %.2f m" % when[1])
	t.ok(when[0] - flash[0] >= 0.0 and when[0] - flash[0] < 0.2, "at once, %.2f s after the shot" % (when[0] - flash[0]))
	t.near(_slid(view), 0.0, 0.02, "and is back for the next")
	view.free()


func test_the_hull_rocks_with_the_shot(t: T) -> void:
	var view := Machines.siege("howitzer")
	_run(view, 0.5)
	view.attacked()
	var most := [0.0]
	_run(view, 1.5, func(_now: float) -> void: most[0] = maxf(most[0], _part(view, "Body").transform.basis.x.y))
	t.ok(most[0] > 0.02, "its nose comes up, %.3f" % most[0])
	view.free()


func test_an_arm_winds_down_and_whips_over(t: T) -> void:
	var view := Machines.siege("catapult")
	_run(view, 0.5)
	var end := func() -> Vector3: return view.muzzle() - view.position
	var rest: Vector3 = end.call()
	t.ok(rest.x < -0.8, "it lies back")
	view.attacked()
	var left := [Vector3.ZERO]
	var low := [INF]
	_run(view, 1.0, func(_now: float) -> void:
		low[0] = minf(low[0], end.call().y)
		if view.loose(true):
			left[0] = end.call())
	t.ok(low[0] < rest.y - 0.03, "strains lower first")
	t.ok(left[0].x > -0.2 and left[0].y > rest.y + 0.7, "and lets go at the top, %s" % left[0])
	_run(view, 1.2)
	# It looks around meanwhile, so only how far out and how high the end is counts.
	var lies := func(at: Vector3) -> Vector2: return Vector2(Vector2(at.x, at.z).length(), at.y)
	t.ok(lies.call(end.call()).distance_to(lies.call(rest)) < 0.05, "it is wound back for the next")
	view.free()


func test_the_gun_goes_where_the_hull_goes(t: T) -> void:
	var view := Machines.siege("volley")
	var before := _part(view, "Turret").position
	_run(view, 0.3)
	view.motion._lean.y = 6.0
	_run(view, 0.1)
	t.ok(_part(view, "Turret").position.distance_to(before) > 0.005, "it rides on the springs")
	view.free()


func test_it_hangs_its_gun_when_it_dies(t: T) -> void:
	var view := Machines.siege("howitzer")
	_run(view, 0.3)
	var before := view.muzzle().y
	view.die()
	_run(view, 1.2)
	t.ok(view.muzzle().y < before - 0.25, "%.2f to %.2f" % [before, view.muzzle().y])
	view.free()


# --- What crawls on six legs ---

const LEGS := ["L1", "L2", "L3", "R1", "R2", "R3"]


func _foot(view: EntityView, leg: String) -> Vector3:
	return view.transform * _at(view, "Foot_" + leg)


func _at(view: EntityView, title: String) -> Vector3:
	var part := _part(view, title)
	var spot := Vector3.ZERO
	while part != view:
		spot = part.transform * spot
		part = part.get_parent()
	return spot


func _crawl(view: EntityView, seconds: float, speed: float, turn: float, each: Callable) -> void:
	var facing: float = view.get_meta("facing", 0.0)
	for i in roundi(seconds / DT):
		facing += turn * DT
		view.position += Vector3(cos(facing), 0, sin(facing)) * speed * DT
		view.set_meta("facing", facing)
		view.animate(DT, facing)
		each.call()


func test_feet_on_the_ground_stay_where_they_are(t: T) -> void:
	for turn: float in [0.0, 1.0]:
		var view := Machines.siege("volley", 3.0, true)
		_crawl(view, 1.0, 3.0, turn, func() -> void: pass)
		var last := {}
		var seen := {slid = 0.0, high = 0.0, most_up = 0, least_down = 6}
		_crawl(view, 1.5, 3.0, turn, func() -> void:
			var up := 0
			for leg: String in LEGS:
				var now := _foot(view, leg)
				seen.high = maxf(seen.high, now.y)
				if now.y > 0.001:
					up += 1
				elif last.has(leg) and last[leg].y <= 0.001:
					seen.slid = maxf(seen.slid, Vector2(now.x - last[leg].x, now.z - last[leg].z).length())
				last[leg] = now
			seen.most_up = maxi(seen.most_up, up))
		t.ok(seen.slid < 0.02, "no more than %.3f m a frame, where the body goes 0.05" % seen.slid)
		t.ok(seen.high > 0.08, "it lifts its feet, %.2f" % seen.high)
		t.eq(seen.most_up, 3, "three at a time")
		view.free()


func test_legs_bend_but_dont_stretch(t: T) -> void:
	var view := Machines.siege("howitzer", 3.0, true)
	var thigh := _at(view, "Leg_L1").distance_to(_at(view, "Shin_L1"))
	var knee := [INF, -INF]
	var worst := [0.0]
	_crawl(view, 1.5, 3.0, 0.0, func() -> void:
		var hip := _at(view, "Leg_L1")
		var bend := (_at(view, "Shin_L1") - hip).angle_to(_at(view, "Foot_L1") - _at(view, "Shin_L1"))
		knee[0] = minf(knee[0], bend)
		knee[1] = maxf(knee[1], bend)
		worst[0] = maxf(worst[0], absf(hip.distance_to(_at(view, "Shin_L1")) - thigh)))
	t.ok(knee[1] - knee[0] > 0.1, "its knees work, %.2f" % (knee[1] - knee[0]))
	t.ok(worst[0] < 0.001, "its bones keep their length")
	view.free()


func test_it_stands_still_and_braces(t: T) -> void:
	var view := Machines.siege("howitzer", 3.0, true)
	_run(view, 1.0)
	var feet := LEGS.map(func(leg: String) -> Vector3: return _foot(view, leg))
	var body := _at(view, "Body")
	view.attacked()
	var seen := {moved = 0.0, feet = 0.0}
	_run(view, 1.5, func(_now: float) -> void:
		seen.moved = maxf(seen.moved, _at(view, "Body").distance_to(body))
		for i in 6:
			seen.feet = maxf(seen.feet, _foot(view, LEGS[i]).distance_to(feet[i])))
	t.ok(seen.moved > 0.04, "the shot throws it back, %.3f" % seen.moved)
	t.ok(seen.feet < 0.01, "but its feet hold on, %.3f" % seen.feet)
	view.free()


func test_it_curls_up_when_it_dies(t: T) -> void:
	var view := Machines.siege("volley", 3.0, true)
	_run(view, 0.5)
	var wide := absf(_foot(view, "R2").z)
	view.die()
	_run(view, 1.3)
	t.ok(absf(_foot(view, "R2").z) < wide * 0.75, "its legs fold in")
	t.ok(_at(view, "Body").y < 0.16, "over a body on the ground, %.2f" % _at(view, "Body").y)
	view.free()


func test_the_fire_hogs_flame_points_where_its_gun_does(t: T) -> void:
	var view := EntityView.make(&"orc_fire_hog", Defs.load_all(true), 0)
	_run(view, 0.5)
	var fires := view.blazes.filter(func(fire: Blaze) -> bool: return fire.steady)
	t.eq(fires.size(), 1, "one pilot flame")
	t.ok(view.motion.gun_way().x > 0.9, "forwards, %s" % view.motion.gun_way())
	for i in 20:
		view.animate(DT, PI / 2.0)
	var gun := _part(view, "Turret").transform.basis * Vector3.RIGHT
	t.ok(view.motion.gun_way().dot(gun) > 0.9, "and turns with what is on top")
	t.ok(fires[0].position.x > 0.3, "it burns at the nozzle, %s" % fires[0].position)
	view.free()
