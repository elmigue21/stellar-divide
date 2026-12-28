extends RefCounted

const ATLAS := &"human_atlas_engine"
const HERE := Vector2.ZERO


func _shed() -> Engines:
	var engines := Engines.new(SoundBook.new(Defs.load_all()))
	(Engine.get_main_loop() as SceneTree).root.add_child(engines)
	return engines


## Runs for some seconds in small frames.
func _run(engines: Engines, seconds: float) -> void:
	for i in roundi(seconds * 60.0):
		engines.run(1.0 / 60.0, HERE, 1.0)


func test_every_mech_has_a_machine_of_its_own(t: T) -> void:
	var defs := Defs.load_all()
	var book := SoundBook.new(defs)
	var owners := {}
	for id: StringName in defs.units:
		var sound := book.engine(id)
		if defs.unit(id)["class"] != "mech":
			t.eq(sound, &"", "%s has no engine" % id)
			continue
		t.ok(book.sounds.has(sound), "%s runs on %s" % [id, sound])
		if defs.unit(id).has("tower"):
			t.eq(sound, &"dwarf_tower_engine", "%s grinds its gears" % id)
		else:
			t.ok(not owners.has(sound), "%s doesn't sound like %s" % [id, owners.get(sound, "")])
			owners[sound] = id


func test_steam_hisses_with_the_steps_of_the_dwarven_ones(t: T) -> void:
	var book := SoundBook.new(Defs.load_all())
	t.eq(book.puff(&"dwarf_behemoth"), &"dwarf_steam", "the Behemoth")
	t.eq(book.puff(&"dwarf_stonebreaker_cannon_mobile"), &"dwarf_steam", "a walking tower")
	t.eq(book.puff(&"dwarf_iron_golem"), &"", "a golem has no boiler")
	t.eq(book.puff(&"human_atlas"), &"", "nor has the Atlas")
	t.eq(book.puff(&"dwarf_ironguard"), &"", "nor someone on foot")


func test_engines_loop_without_an_end(t: T) -> void:
	var book := SoundBook.new(Defs.load_all())
	for id: StringName in book.sounds:
		if book.entry(id).kind != "engine":
			continue
		var stream := Engines.looped(book.files(id)[0])
		t.eq(stream.loop_mode, AudioStreamWAV.LOOP_FORWARD, "%s goes round" % id)
		t.near(stream.loop_end / float(stream.mix_rate), stream.get_length(), 0.001, "%s goes round at its very end" % id)


func test_an_engine_revs_up_runs_and_winds_down(t: T) -> void:
	var engines := _shed()
	engines.drive(1, ATLAS, HERE, 1.0)
	_run(engines, 0.1)
	var early := engines.playing(1)
	t.ok(early != null, "it starts at once")
	var low := early.pitch_scale
	var soft := early.volume_db
	_run(engines, 3.0)
	t.ok(early.pitch_scale > low * 1.2, "the pitch climbs from %.2f to %.2f" % [low, early.pitch_scale])
	t.ok(early.volume_db > soft + 3.0, "and it grows louder")
	var full := early.pitch_scale
	engines.drive(1, ATLAS, HERE, 0.0)
	_run(engines, 0.4)
	t.ok(engines.playing(1) != null and engines.playing(1).pitch_scale < full, "it winds down instead of stopping dead")
	_run(engines, 4.0)
	t.eq(engines.playing(1), null, "and is silent in the end")
	engines.free()


func test_the_dead_wind_down_too(t: T) -> void:
	var engines := _shed()
	engines.drive(1, ATLAS, HERE, 1.0)
	_run(engines, 2.0)
	engines.stop(1)
	_run(engines, 0.2)
	t.ok(engines.playing(1) != null, "not cut off")
	_run(engines, 4.0)
	t.eq(engines.playing(1), null, "but gone soon")
	engines.free()


func test_a_crowd_stays_quiet(t: T) -> void:
	var engines := _shed()
	engines.drive(1, ATLAS, HERE, 1.0)
	_run(engines, 3.0)
	var alone := db_to_linear(engines.playing(1).volume_db)
	var sounds: Array[StringName] = [ATLAS, &"human_paladin_engine", &"orc_stomper_engine", &"dwarf_behemoth_engine"]
	for i in range(2, 60):
		engines.drive(i, sounds[i % 4], Vector2(i * 0.3, 0), 1.0)
	_run(engines, 3.0)
	var many := 0
	var power := 0.0
	var alike := 0
	for i in range(1, 60):
		var player := engines.playing(i)
		if player != null:
			many += 1
			power += db_to_linear(player.volume_db) ** 2
			alike += 1 if i == 1 or i % 4 == 0 else 0
	t.eq(many, Engines.PLAYERS, "only so many at once")
	t.ok(alike <= 2, "and only two of a kind")
	t.ok(sqrt(power) < alone * 1.6, "together %.1f times as loud as one" % (sqrt(power) / alone))
	engines.free()


func test_the_nearest_are_heard_and_they_take_turns_smoothly(t: T) -> void:
	var engines := _shed()
	var sounds: Array[StringName] = [ATLAS, &"human_paladin_engine", &"orc_stomper_engine"]
	for i in 6:
		engines.drive(i, sounds[i % 3], Vector2(20.0 + i, 0), 1.0)
	_run(engines, 2.0)
	t.ok(engines.playing(5) != null, "far ones are heard when nothing is nearer")
	engines.drive(9, ATLAS, HERE, 1.0)
	engines.run(1.0 / 60.0, HERE, 1.0)
	t.eq(engines.playing(9), null, "the one it replaces fades out first")
	_run(engines, 1.0)
	t.ok(engines.playing(9) != null, "then the near one is heard")
	engines.drive(20, ATLAS, Vector2(300, 0), 1.0)
	_run(engines, 1.0)
	t.eq(engines.playing(20), null, "one out of earshot is not")
	engines.free()
