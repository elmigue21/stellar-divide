extends RefCounted
## The Aegis's shock baton: electricity runs over it, and leaps when he strikes.

const DT := 1.0 / 60.0


func _guard() -> EntityView:
	return EntityView.make(&"human_aegis", Defs.load_all(), 0)


func test_only_the_baton_crackles(t: T) -> void:
	var guard := _guard()
	t.ok(guard.crackle != null, "the Aegis's baton does")
	guard.free()
	var other := EntityView.make(&"human_vanguard", Defs.load_all(), 0)
	t.ok(other.crackle == null, "the Vanguard's sword doesn't")
	other.free()


func test_it_sparks_now_and_then_and_blazes_in_a_blow(t: T) -> void:
	var guard := _guard()
	var lit := 0
	for i in 600:
		guard.animate(DT, 0.0)
		lit += int(guard.crackle.count > 0)
	t.ok(lit > 30 and lit < 420, "at rest it is lit for %d of 600 frames" % lit)
	guard.attacked()
	var most := 0
	var swinging := 0
	for i in 60:
		guard.animate(DT, 0.0)
		if guard.motion.is_swinging():
			swinging += 1
			t.ok(guard.crackle.count > 0, "always lit in a blow")
			most = maxi(most, guard.crackle.count)
	t.ok(swinging > 3, "it swings for %d frames" % swinging)
	t.ok(most >= 4, "with %d arcs at once" % most)
	guard.free()


func test_the_sparks_stay_on_the_baton(t: T) -> void:
	var guard := _guard()
	guard.attacked()
	for i in 90:
		guard.animate(DT, 0.0)
		var ends := guard.crackle.ends
		# In the fist's reach at one end, and at the prongs of the swung mesh at the other.
		t.near(ends[0].distance_to(ends[1]), 0.5, 0.06, "as long as the lit part")
		if guard.crackle.count > 0:
			var box := (guard.crackle.transform * guard.crackle.mesh.get_aabb()).grow(0.02)
			t.ok(box.intersects_segment(ends[0], ends[1]) != null, "around the baton")
			t.ok(box.size.length() < 1.3, "and no farther, %.2f" % box.size.length())
	guard.free()


func test_it_goes_dark_when_he_falls(t: T) -> void:
	var guard := _guard()
	guard.animate(DT, 0.0)
	guard.die()
	for i in 30:
		guard.animate(DT, 0.0)
	t.eq(guard.crackle.count, 0, "dark")
	guard.free()
