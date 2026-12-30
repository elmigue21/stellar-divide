extends RefCounted


func _entry(rank := 4, most := 4, gap := 0.05) -> Dictionary:
	return {rank = rank, most = most, gap = gap}


func test_one_sound_is_not_repeated_too_soon(t: T) -> void:
	var gate := SoundGate.new(8)
	t.ok(gate.ask(&"a", _entry(), 0.0, 1.0, 0.5) >= 0, "the first plays")
	t.eq(gate.ask(&"a", _entry(), 0.0, 1.02, 0.5), -1, "too soon")
	t.ok(gate.ask(&"b", _entry(), 0.0, 1.02, 0.5) >= 0, "another sound is no problem")
	t.ok(gate.ask(&"a", _entry(), 0.0, 1.06, 0.5) >= 0, "a moment later it is fine")


func test_only_so_many_of_one_sound_at_once(t: T) -> void:
	var gate := SoundGate.new(8)
	for i in 4:
		t.ok(gate.ask(&"a", _entry(4, 4), 0.0, i * 0.1, 5.0) >= 0, "number %d" % i)
	t.eq(gate.ask(&"a", _entry(4, 4), 0.0, 0.5, 5.0), -1, "no fifth")
	t.ok(gate.ask(&"a", _entry(4, 4), 0.0, 5.2, 5.0) >= 0, "until one has ended")


func test_important_sounds_push_out_small_ones(t: T) -> void:
	var gate := SoundGate.new(3)
	var step := gate.ask(&"step", _entry(1), -3.0, 0.0, 9.0)
	gate.ask(&"gun", _entry(4), 0.0, 0.0, 9.0)
	gate.ask(&"gun2", _entry(4), 0.0, 0.0, 9.0)
	t.eq(gate.ask(&"step2", _entry(1), -5.0, 0.1, 9.0), -1, "a quieter step does not get in")
	t.eq(gate.ask(&"death", _entry(5), 0.0, 0.1, 9.0), step, "a death takes the step's place")
	t.eq(gate.ask(&"hit", _entry(3), 0.0, 0.2, 9.0), -1, "nothing less important is left")


func test_rockets_landing_together_are_heard_over_a_battle(t: T) -> void:
	var book := SoundBook.new(Defs.load_all())
	var gate := SoundGate.new(32)
	for i in 32:
		gate.ask(StringName("gun%d" % i), book.entry(&"human_atlas"), 0.0, 0.0, 9.0)
	var landed := 0
	for i in 5:
		landed += 1 if gate.ask(&"impact_fire", book.entry(&"impact_fire"), -6.0, 1.0 + i * 0.05, 2.0) >= 0 else 0
	t.eq(landed, 5, "five in a quarter of a second push guns aside")
	t.eq(gate.ask(&"impact_fire", book.entry(&"impact_fire"), 0.0, 1.3, 2.0), -1, "a sixth would only be mud")


func test_a_huge_fight_stays_within_bounds(t: T) -> void:
	var gate := SoundGate.new(32)
	var played := 0
	for frame in 60:
		for i in 300:
			if gate.ask(StringName("s%d" % (i % 40)), _entry(1 + i % 6), -float(i % 9), frame / 60.0, 0.6) >= 0:
				played += 1
	t.ok(gate.busy(59.0 / 60.0) <= 32, "never more than there are voices")
	t.ok(played < 1200, "18000 wishes became %d sounds" % played)
	t.ok(played > 60, "but the fight is heard")


func test_distance_and_zoom_make_it_quieter(t: T) -> void:
	t.near(SoundGate.fade(0.0, 1.0), 0.0, 0.1, "full where the camera looks")
	t.ok(SoundGate.fade(20.0, 1.0) < SoundGate.fade(8.0, 1.0), "further is quieter")
	t.ok(SoundGate.fade(0.0, 1.7) < -3.0, "zoomed out is quieter")
	t.ok(SoundGate.fade(0.0, 0.5) > 0.0, "zoomed in is louder")
	t.eq(SoundGate.fade(200.0, 1.0), SoundGate.SILENT, "far off is silent")
