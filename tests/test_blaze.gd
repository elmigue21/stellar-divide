extends RefCounted
## Orc exhausts burn: real fire that lives by itself, not a painted shape.

const DT := 1.0 / 60.0


func _killa() -> EntityView:
	return EntityView.make(&"orc_stomper", Defs.load_all(true), 0)


func test_orc_exhausts_burn(t: T) -> void:
	for def_id: StringName in [&"orc_stomper", &"orc_dreadmaw"]:
		var view := EntityView.make(def_id, Defs.load_all(true), 0)
		t.eq(view.blazes.size(), 2, "%s has a fire in each pipe" % def_id)
		view.animate(DT, 0.0)
		for fire in view.blazes:
			t.ok(fire.position.y > view.height * 0.8 and fire.position.x < -0.5, "behind its head, at %s of %.1f m" % [fire.position, view.height])
		t.ok(view.blazes[0].position.z * view.blazes[1].position.z < 0.0, "one on each side")
		view.free()
	var other := EntityView.make(&"orc_gorefang", Defs.load_all(true), 0)
	t.ok(other.blazes.is_empty(), "no pipes, no fire")
	other.free()


func test_orc_vehicles_burn_at_their_pipes(t: T) -> void:
	for def_id: StringName in [&"orc_fire_hog", &"orc_sky_basher"]:
		var view := EntityView.make(def_id, Defs.load_all(true), 0)
		view.animate(DT, 0.0)
		var pipes := view.blazes.filter(func(fire: Blaze) -> bool: return not fire.steady)
		t.eq(pipes.size(), 2, "%s has a fire in each pipe" % def_id)
		if pipes.size() == 2:
			t.ok(pipes[0].position.z * pipes[1].position.z < 0.0 and pipes[0].position.y > view.height * 0.6, "one on each side, up at the top: %s" % pipes[0].position)
		view.free()


func test_flames_trail_behind_and_swing_back(t: T) -> void:
	var view := _killa()
	view.animate(DT, 0.0)
	for i in 60:
		view.position.x += 2.5 * DT
		view.animate(DT, 0.0)
	var trailing := view.blazes[0].drift.x
	t.ok(trailing < -0.15, "running east blows them west, %.2f" % trailing)
	var most := -1.0
	for i in 180:
		view.animate(DT, 0.0)
		most = maxf(most, view.blazes[0].drift.x)
	t.ok(most > 0.01, "stopping throws them forwards")
	t.near(view.blazes[0].drift.length(), 0.0, 0.03, "and they come upright again")
	view.free()


func test_the_fire_dies_with_it(t: T) -> void:
	var view := _killa()
	view.animate(DT, 0.0)
	view.die()
	for i in 90:
		view.animate(DT, 0.0)
	t.near(view.blazes[0].strength, 0.0, 0.01, "out")
	view.free()


func test_the_incinerators_flames_are_alive(t: T) -> void:
	var view := EntityView.make(&"human_incinerator", Defs.load_all(true), 0)
	view.animate(DT, 0.0)
	t.eq(view.blazes.size(), 3, "two tanks and a pilot flame")
	t.ok(view.blazes[0].position.x < 0.0, "on its back")
	var pilot := view.blazes[2]
	var low := INF
	var high := -INF
	for i in 180:
		view.animate(DT, 0.0)
		if i > 30:
			low = minf(low, pilot.strength)
			high = maxf(high, pilot.strength)
	t.ok(low > 0.4, "the pilot flame never goes out, %.2f" % low)
	t.ok(high - low > 0.2, "but flickers, %.2f to %.2f" % [low, high])
	t.ok(pilot.position.distance_to(view._body.transform.affine_inverse() * (view.transform.affine_inverse() * view.muzzle())) < 0.02, "at the nozzle")
	view.free()


func test_fires_burst_from_time_to_time(t: T) -> void:
	var view := _killa()
	var lit := 0
	var bursts := 0
	var apart := 0
	var before := false
	for i in 60 * 60:
		view.animate(DT, 0.0)
		var now := view.blazes[0].strength > 0.5
		lit += int(now)
		bursts += int(now and not before)
		apart += int(now != (view.blazes[1].strength > 0.5))
		before = now
	t.ok(bursts >= 6 and bursts <= 30, "%d bursts in a minute" % bursts)
	t.ok(lit > 60 and lit < 60 * 60 * 0.35, "out most of the time, lit for %.1f s" % (lit * DT))
	t.ok(apart > 60, "each pipe in its own time")
	view.free()


func test_a_blow_sets_the_fires_off(t: T) -> void:
	var fire := _killa().blazes[0]
	var motion := _killa().motion
	fire.strength = 0.0
	for i in 12:
		fire.follow(DT, motion, Vector3.ZERO, true)
	t.ok(fire.strength > 0.8, "roaring at %.2f" % fire.strength)
