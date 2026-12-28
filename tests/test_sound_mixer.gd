extends RefCounted

const FILE := "user://test_sound.cfg"


func test_volumes_are_kept(t: T) -> void:
	SoundMixer.make_buses()
	for bus: String in SoundMixer.BUSES:
		t.ok(AudioServer.get_bus_index(bus) >= 0, "there is a %s bus" % bus)
	var before := SoundMixer.SLIDERS.map(func(bus: String) -> float: return SoundMixer.share(bus))
	SoundMixer.set_share("Music", 0.3)
	SoundMixer.set_share("Voices", 0.0)
	SoundMixer.save(FILE)
	SoundMixer.set_share("Music", 1.0)
	SoundMixer.set_share("Voices", 1.0)
	SoundMixer.restore(FILE)
	t.near(SoundMixer.share("Music"), 0.3, 0.01, "music comes back")
	t.near(SoundMixer.share("Voices"), 0.0, 0.01, "so does silence")
	t.ok(AudioServer.is_bus_mute(AudioServer.get_bus_index("Voices")), "nothing is really nothing")
	t.ok(AudioServer.get_bus_volume_db(AudioServer.get_bus_index("Music")) < -8.0, "and the bus follows")
	for i in before.size():
		SoundMixer.set_share(SoundMixer.SLIDERS[i], before[i])
	DirAccess.remove_absolute(FILE)


func test_a_missing_or_odd_file_changes_nothing(t: T) -> void:
	SoundMixer.make_buses()
	SoundMixer.set_share("Music", 0.5)
	SoundMixer.restore("user://no_such_file.cfg")
	t.near(SoundMixer.share("Music"), 0.5, 0.01, "still where it was")
	SoundMixer.set_share("Music", 7.0)
	t.near(SoundMixer.share("Music"), 1.0, 0.01, "never above full")


func test_interface_follows_the_effects_slider(t: T) -> void:
	SoundMixer.make_buses()
	t.eq(AudioServer.get_bus_send(AudioServer.get_bus_index("Interface")), &"Effects", "one slider for both")


func test_battle_music_grows_and_dies_away(t: T) -> void:
	var heat := 0.0
	for i in 60:
		heat = Score.warmer(heat, 20.0, 1.0 / 60)
	t.ok(heat > 0.2 and heat < 0.9, "after a second it is on its way, %.2f" % heat)
	for i in 180:
		heat = Score.warmer(heat, 20.0, 1.0 / 60)
	t.near(heat, 1.0, 0.01, "then in full")
	for i in 120:
		heat = Score.warmer(heat, 0.0, 1.0 / 60)
	t.ok(heat > 0.5, "it lingers after the last blow, %.2f" % heat)
	for i in 900:
		heat = Score.warmer(heat, 0.0, 1.0 / 60)
	t.near(heat, 0.0, 0.01, "and is gone in the end")
	t.near(Score.warmer(0.0, 1.0, 1.0), 0.0, 0.01, "one stray blow is not a battle")


func test_layers_cross_without_a_hole(t: T) -> void:
	for step in 11:
		var levels := Score.levels(step / 10.0)
		t.ok(db_to_linear(levels.x) > 0.6, "the calm layer never leaves")
	t.ok(Score.levels(0.0).y < -50.0, "no drums in peace")
	t.near(Score.levels(1.0).y, 0.0, 0.1, "all of them in battle")
