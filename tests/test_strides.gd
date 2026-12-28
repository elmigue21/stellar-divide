extends RefCounted


## Everything a mech tells while it goes at one speed for some seconds.
func _go(strides: Strides, share: float, seconds: float) -> Array:
	var told: Array = []
	for i in roundi(seconds * 60.0):
		var now := strides.tell(1, share, 1.0 / 60.0)
		if now != 0:
			told.append(now)
	return told


func test_a_mech_sets_off_once_and_rests_once(t: T) -> void:
	var strides := Strides.new()
	t.eq(_go(strides, 0.15, 0.5), [], "shuffling is not setting off")
	t.eq(_go(strides, 1.0, 1.0), [1], "it sets off once")
	t.eq(_go(strides, 0.0, 0.1) + _go(strides, 1.0, 0.5), [], "a moment's hesitation is no stop")
	t.eq(_go(strides, 0.0, 1.0), [-1], "then it comes to rest once")
	_go(strides, 1.0, 0.5)
	strides.forget(1)
	t.eq(_go(strides, 0.0, 1.0), [], "the dead don't come to rest")


## The orcs get theirs with their final models.
func test_only_machines_clunk(t: T) -> void:
	var defs := Defs.load_all()
	var book := SoundBook.new(defs)
	for id: StringName in defs.units:
		var alive: bool = defs.unit(id).race in ["elf", "orc"] or id == &"dwarf_iron_golem" or defs.unit(id)["class"] != "mech"
		for going: bool in [true, false]:
			var sound := book.gear(id, going)
			t.ok(sound == &"" if alive else book.sounds.has(sound), "%s: '%s'" % [id, sound])


func test_nothing_runs_while_a_mech_walks(t: T) -> void:
	var book := SoundBook.new(Defs.load_all())
	for id: StringName in book.sounds:
		t.ok(not String(id).ends_with("_engine"), "%s is no engine" % id)
