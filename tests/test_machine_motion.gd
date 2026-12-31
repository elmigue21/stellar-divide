extends RefCounted

const DT := 1.0 / 60.0


func _part(view: EntityView, title: String) -> Node3D:
	return view.find_child(title, true, false)


## Drives straight on, or turning by `turn` radians a second.
func _run(view: EntityView, seconds: float, speed: float, each := Callable(), working := false, turn := 0.0) -> void:
	var facing := 0.0
	for i in roundi(seconds / DT):
		facing += turn * DT
		view.position += Vector3(cos(facing), 0, sin(facing)) * speed * DT
		view.animate(DT, facing, working)
		if each.is_valid():
			each.call()


## The least and most that something reaches while it runs.
func _range(view: EntityView, seconds: float, speed: float, what: Callable, working := false) -> Vector2:
	var span := [INF, -INF]
	_run(view, seconds, speed, func() -> void:
		var now: float = what.call()
		span[0] = minf(span[0], now)
		span[1] = maxf(span[1], now), working)
	return Vector2(span[0], span[1])


## Where a spot on a part is, seen from the view.
func _at(view: EntityView, title: String, spot := Vector3.ZERO) -> Vector3:
	var part := _part(view, title)
	while part != view:
		spot = part.transform * spot
		part = part.get_parent()
	return spot


func test_people_keep_their_legs(t: T) -> void:
	var view := EntityView.make(&"human_vanguard", Defs.load_all(), 0)
	t.ok(not view.motion is MachineMotion, "a soldier walks")
	view.free()
	for race: String in ["human", "dwarf", "elf"]:
		view = Machines.view(race)
		t.ok(view.motion is MachineMotion, "%s machine" % race)
		view.free()


func test_wheels_roll_without_sliding(t: T) -> void:
	var view := Machines.view("human")
	_run(view, 1.0, 1.0)
	var wheel := _part(view, "Wheel_BL")
	var before := wheel.basis
	var from: float = view.position.x + _part(view, "Body").get_parent().position.x
	_run(view, 0.1, 1.0)
	var gone: float = view.position.x + _part(view, "Body").get_parent().position.x - from
	var turned := (before.inverse() * wheel.basis).get_euler().z
	t.near(turned, -gone / 0.2, 0.02, "turns by the ground it covers, rolling forwards")
	view.free()


func test_front_wheels_steer(t: T) -> void:
	var view := Machines.view("human")
	_run(view, 1.0, 3.0)
	_run(view, 0.5, 3.0, Callable(), false, 1.5)
	# The axle shows where a wheel points, however far it has rolled.
	t.ok(_part(view, "Wheel_FR").basis.z.x < -0.1, "turned to the right, %.2f" % _part(view, "Wheel_FR").basis.z.x)
	t.near(_part(view, "Wheel_BR").basis.z.x, 0.0, 0.01, "the back wheels don't")
	t.ok(_part(view, "Body").basis.y.z < -0.01, "and the body rolls outwards")
	view.free()


func test_tracks_turn_against_each_other(t: T) -> void:
	var view := Machines.view("dwarf")
	var left: float = view.motion.rolled(-0.34)
	var right: float = view.motion.rolled(0.34)
	_run(view, 0.6, 0.0, Callable(), false, 2.0)
	t.ok(view.motion.rolled(-0.34) > left + 0.1, "the outer one goes forwards")
	t.ok(view.motion.rolled(0.34) < right - 0.1, "the inner one goes back")
	view.free()


func test_springs_carry_the_body(t: T) -> void:
	for race: String in ["human", "dwarf"]:
		var view := Machines.view(race)
		var nose := func() -> float: return _part(view, "Body").rotation.z
		var off := _range(view, 0.4, 4.0, nose)
		t.ok(off.y > 0.02, "%s squats back as it pulls away, %.3f" % [race, off.y])
		_run(view, 1.0, 4.0)
		var stop := _range(view, 0.5, 0.0, nose)
		t.ok(stop.x < -0.02, "%s dives as it stops, %.3f" % [race, stop.x])
		_run(view, 2.5, 0.0)
		t.near(nose.call(), 0.0, 0.01, "%s settles" % race)
		view.free()


func test_arms_dig(t: T) -> void:
	for race: String in ["human", "dwarf"]:
		var view := Machines.view(race)
		_run(view, 0.5, 0.0)
		var raise := _range(view, 3.0, 0.0, func() -> float: return _at(view, "Tool").y, true)
		var reach := _range(view, 3.0, 0.0, func() -> float: return _at(view, "Tool").x, true)
		t.ok(raise.y - raise.x > 0.12, "%s lifts its tool and brings it down, %.2f" % [race, raise.y - raise.x])
		t.ok(reach.y - reach.x > 0.08, "%s pushes it in, %.2f" % [race, reach.y - reach.x])
		t.ok(_range(view, 2.0, 0.0, func() -> float: return _at(view, "Tool", Vector3(0.2, 0, 0)).y, true).x > -0.03, "%s stays above the ground" % race)
		view.free()


func test_claws_open_and_close(t: T) -> void:
	var view := Machines.view("human")
	var gap := _range(view, 2.2, 0.0, func() -> float:
		return _at(view, "ClawR", Vector3(0.2, 0, 0)).z - _at(view, "ClawL", Vector3(0.2, 0, 0)).z, true)
	t.ok(gap.y > gap.x + 0.1, "opens wide, %.2f to %.2f" % [gap.x, gap.y])
	t.ok(gap.x > 0.0, "and never crosses over")
	view.free()


func test_the_real_rover(t: T) -> void:
	var view := EntityView.make(&"human_worker", Defs.load_all(), 0)
	t.ok(view.motion is MachineMotion, "drives")
	_run(view, 0.5, 0.0)
	# From the middle of one claw to the middle of the other.
	var apart := func() -> float:
		var middles: Array[Vector3] = []
		for title: String in ["ClawL", "ClawR"]:
			middles.append(_at(view, title, (_part(view, title) as MeshInstance3D).get_aabb().get_center()))
		return middles[0].distance_to(middles[1])
	var gap := _range(view, 2.2, 0.0, apart, true)
	t.ok(gap.y > gap.x + 0.08, "opens its claw, %.2f to %.2f" % [gap.x, gap.y])
	t.ok(_range(view, 2.2, 0.0, _lowest.bind(view), true).x > -0.06, "and doesn't dig into the ground it stands on")
	view.free()


func test_drills_spin_up_and_run_down(t: T) -> void:
	var view := Machines.view("dwarf")
	var motion: MachineMotion = view.motion
	_run(view, 1.0, 0.0)
	t.near(motion.spin, 0.0, 0.01, "still")
	_run(view, 0.1, 0.0, Callable(), true)
	var early := motion.spin
	_run(view, 1.0, 0.0, Callable(), true)
	t.ok(motion.spin > early * 1.5, "takes a moment to spin up")
	_run(view, 0.1, 0.0)
	t.ok(motion.spin > 1.0, "and to run down")
	_run(view, 3.0, 0.0)
	t.near(motion.spin, 0.0, 0.1, "then stops")
	view.free()


func test_crawlers_haul_with_a_winch(t: T) -> void:
	var view := Machines.view("dwarf")
	view.motion.hauling = true
	var model: Node3D = _part(view, "Body").get_parent()
	var slack := 0.0
	var taut := 0.0
	var least := 1.0
	var most := 0.0
	var wound := _part(view, "Winch").basis
	var body := _part(view, "Body")
	var level := 0.0
	var strained := 0.0
	var trembling := [INF, -INF]
	var rolled: float = view.motion.rolled(0.0)
	for i in roundi(4.0 / DT):
		view.animate(DT, 0.0, true)
		var pull := view.motion.tension()
		if pull <= least:
			least = pull
			slack = model.position.x
			level = body.rotation.z
		if pull >= most:
			most = pull
			taut = model.position.x
			strained = body.rotation.z
		if pull > 0.97:
			trembling[0] = minf(trembling[0], body.rotation.z)
			trembling[1] = maxf(trembling[1], body.rotation.z)
	t.ok(least < 0.05 and most > 0.95, "lets out and hauls in")
	t.ok(taut < slack - 0.25, "backing away from the building, %.2f to %.2f" % [slack, taut])
	t.ok(not wound.is_equal_approx(_part(view, "Winch").basis), "and the drum turns")
	t.ok(strained < level - 0.1, "the rope drags its back up and its nose down, %.2f to %.2f" % [level, strained])
	t.ok(trembling[1] - trembling[0] > 0.015, "it trembles against the pull, %.3f" % (trembling[1] - trembling[0]))
	t.ok(view.motion.rolled(0.0) < rolled - 0.3, "and its tracks slip backwards, %.2f" % (view.motion.rolled(0.0) - rolled))
	t.ok(view.has_winch(), "the rope ends there")
	t.ok(view.hand().distance_to(_at(view, "Winch")) < 0.01, "right on the drum")
	view.free()


func test_drones_hang_on_their_fans(t: T) -> void:
	var view := Machines.view("drone")
	t.ok(view.motion is MachineMotion, "a machine")
	var fan := _part(view, "Rotor_1")
	_run(view, 0.5, 0.0)
	var was := fan.basis
	_run(view, DT, 0.0)
	t.ok(was.x.angle_to(fan.basis.x) > 0.2, "its fans spin")
	t.near(fan.basis.y.normalized().y, 1.0, 0.05, "flat")
	var bob := _range(view, 3.0, 0.0, func() -> float: return _at(view, "Body", Vector3(0, 0.7, 0)).y)
	t.ok(bob.y - bob.x > 0.03 and bob.y - bob.x < 0.3, "it bobs, %.2f" % (bob.y - bob.x))
	_run(view, 1.0, 4.0)
	t.ok(_part(view, "Body").basis.x.y < -0.05, "it tips into its flight")
	t.near(_at(view, "Body", Vector3(0, 0.7, 0)).y, 0.7, 0.15, "without dropping")
	var arm := _range(view, 2.0, 0.0, func() -> float: return _part(view, "Arm").basis.x.y, true)
	t.ok(arm.y - arm.x > 0.2, "it works with its arm, %.2f" % (arm.y - arm.x))
	view.die()
	_run(view, 1.2, 0.0)
	var low := _at(view, "Body", Vector3(0, 0.5, 0)).y
	t.ok(low < 0.2 and low > -0.15, "and drops when it dies, %.2f" % low)
	var spun := fan.basis
	_run(view, DT, 0.0)
	t.ok(spun.x.angle_to(fan.basis.x) < 0.25, "its fans run down")
	view.free()


func test_wisps_hover(t: T) -> void:
	var view := Machines.view("elf")
	_run(view, 1.0, 0.0)
	var tall := func() -> float: return _at(view, "Body").y
	var bob := _range(view, 4.0, 0.0, tall)
	t.ok(bob.y - bob.x > 0.03 and bob.x > 0.35, "bobs above the ground, %.2f to %.2f" % [bob.x, bob.y])
	var fins := _range(view, 1.0, 4.0, func() -> float: return _at(view, "Fin_R1", Vector3(0, 0, 0.4)).y)
	t.ok(fins.y - fins.x > 0.08, "beats its fins, %.2f" % (fins.y - fins.x))
	t.ok(_part(view, "Body").rotation.z < -0.08, "leans into its flight")
	var flare := _range(view, 0.5, 0.0, func() -> float: return _part(view, "Body").rotation.z)
	t.ok(flare.y > 0.02, "and rears up to stop, %.2f" % flare.y)
	view.free()


func test_wisps_drink_through_a_beam(t: T) -> void:
	var view := Machines.view("elf")
	_run(view, 0.5, 0.0)
	t.ok(not view.beam_shows(), "no beam at rest")
	_run(view, 1.0, 0.0, Callable(), true)
	t.ok(view.beam_shows(), "a beam while it gathers")
	_run(view, 1.0, 0.0)
	t.ok(not view.beam_shows(), "gone when it stops")
	view.free()


func test_the_load_rides_on_the_bed(t: T) -> void:
	for race: String in ["human", "dwarf", "elf"]:
		var view := Machines.view(race)
		view.set_carrying(true)
		_run(view, 0.7, 3.0)
		t.eq(view._load.get_parent(), _part(view, "Bed"), "%s bed" % race)
		view.free()


func test_they_can_fight_and_die(t: T) -> void:
	for race: String in ["human", "dwarf", "elf"]:
		var view := Machines.view(race)
		_run(view, 0.5, 0.0)
		view.attacked()
		var model: Node3D = _part(view, "Body").get_parent()
		var lunge := _range(view, 0.7, 0.0, func() -> float: return model.position.x)
		t.ok(lunge.x < -0.03 and lunge.y > 0.05, "%s draws back and lunges, %.2f to %.2f" % [race, lunge.x, lunge.y])
		view.hurt(1.0)
		_run(view, 0.3, 0.0)
		view.die()
		var low := _range(view, 0.9, 0.0, func() -> float: return _at(view, "Body").y)
		t.ok(low.x > 0.03, "%s comes to rest on the ground, %.2f" % [race, low.x])
		t.ok(not view.is_gone(), "%s lies there a while" % race)
		_run(view, 5.0, 0.0)
		t.ok(view.is_gone(), "%s goes in the end" % race)
		view.free()


## The lowest any corner of its parts gets.
func _lowest(view: EntityView) -> float:
	var least := INF
	for part: MeshInstance3D in _part(view, "Body").get_parent().find_children("*", "MeshInstance3D", true, false):
		var points: PackedVector3Array = part.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
		var place := Transform3D.IDENTITY
		var above: Node3D = part
		while above != view:
			place = above.transform * place
			above = above.get_parent()
		for point in points:
			least = minf(least, (place * point).y)
	return least


func test_wrecks_lie_on_the_ground(t: T) -> void:
	for race: String in ["human", "dwarf", "elf"]:
		for i in 4:
			var view := Machines.view(race)
			view.motion._seed = i * 2.4
			view.die()
			var least := 1.0
			# Until it starts to sink away.
			for step in 16:
				_run(view, 0.1, 0.0)
				if view.motion._death < 1.5:
					least = minf(least, _lowest(view))
			t.ok(least > -0.05, "%s, falling its way %d: %.2f" % [race, i, least])
			view.free()


func test_steady_when_the_picture_stutters(t: T) -> void:
	for race: String in ["human", "dwarf", "elf"]:
		var view := Machines.view(race)
		for i in 100:
			view.position.x += 0.4 if i % 20 < 10 else 0.0
			view.animate(0.1, 0.0, i % 20 >= 10)
			for part: Node3D in view.find_children("*", "Node3D", true, false):
				if not part.transform.is_finite() or part.position.length() > 3.0:
					t.ok(false, "%s: %s flew off" % [race, part.name])
		t.ok(true, race)
		view.free()
