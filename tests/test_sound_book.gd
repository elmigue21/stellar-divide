extends RefCounted

const RACES := ["human", "elf", "dwarf", "orc"]


func test_every_sound_is_there_and_loads(t: T) -> void:
	var book := SoundBook.new(Defs.load_all())
	t.ok(book.sounds.size() > 150, "there are plenty")
	for id: StringName in book.sounds:
		var entry := book.entry(id)
		for key: String in ["bus", "rank", "gap", "most", "pitch", "title", "when"]:
			t.ok(entry.has(key), "%s has its %s" % [id, key])
		for path in book.files(id):
			t.ok(ResourceLoader.exists(path) and load(path) is AudioStream, "%s loads" % path)


const VICTIMS := [&"human_vanguard", &"elf_thornling", &"orc_gorefang", &"dwarf_titanforge", &"training_dummy", &""]


func test_every_unit_has_its_sounds(t: T) -> void:
	var defs := Defs.load_all()
	var book := SoundBook.new(defs)
	for id: StringName in defs.units:
		var def := defs.unit(id)
		if def.has("damage"):
			_check_attack(t, book, defs, id)
		t.ok(book.sounds.has(book.death(id)), "%s dies with %s" % [id, book.death(id)])
		t.ok(book.sounds.has(book.step(id)), "%s steps with %s" % [id, book.step(id)])
		if def["class"] in ["heavy", "mech"] and def.race != "alien":
			t.ok(book.sounds.has(book.windup(id)), "%s winds up" % id)
		if def.race != "alien":
			for mood: StringName in [&"select", &"move", &"attack"]:
				var line := book.answer(id, mood)
				t.ok(line == &"" or book.sounds.has(line), "%s answers %s with %s" % [id, mood, line])


func _check_attack(t: T, book: SoundBook, defs: Defs, id: StringName) -> void:
	var weapon := defs.weapon(id)
	if weapon.has("shot"):
		t.ok(book.sounds.has(book.attack(id)), "%s attacks with %s" % [id, book.attack(id)])
	else:
		for move: String in weapon.get("moves", ["chop"]):
			t.ok(book.sounds.has(book.swing(id, move)), "%s swings with %s" % [id, book.swing(id, move)])
	for victim: StringName in VICTIMS:
		for shielded: bool in [false, true]:
			for sound in book.landing(id, victim, shielded):
				t.ok(book.sounds.has(sound), "%s lands on %s with %s" % [id, victim, sound])
			t.ok(victim == &"" or not book.landing(id, victim, shielded).is_empty(), "%s is heard landing on %s" % [id, victim])


func test_no_two_units_attack_alike(t: T) -> void:
	var defs := Defs.load_all()
	var book := SoundBook.new(defs)
	var owners := {}
	for id: StringName in defs.weapons:
		if String(id).ends_with("_mobile"):
			continue  # It is the same tower, walking.
		var weapon := defs.weapon(id)
		var own: Array = weapon.get("moves", []).map(func(move: String) -> StringName: return book.swing(id, move))
		if book.attack(id) != &"":
			own.append(book.attack(id))
		for sound: StringName in own:
			t.ok(not owners.has(sound), "%s doesn't sound like %s" % [id, owners.get(sound, "")])
			owners[sound] = id


func test_long_attacks_are_heard_as_long_as_they_show(t: T) -> void:
	var defs := Defs.load_all()
	var book := SoundBook.new(defs)
	for id: StringName in defs.weapons:
		var weapon := defs.weapon(id)
		if weapon.get("rounds", 1) > 1:
			var stream: AudioStream = load(book.files(book.attack(id))[0])
			t.ok(stream.get_length() >= (weapon.rounds - 1) * weapon.gap + 0.1, "%s lasts %.2f s" % [id, stream.get_length()])


func test_every_building_has_its_sounds(t: T) -> void:
	var defs := Defs.load_all()
	var book := SoundBook.new(defs)
	for id: StringName in defs.buildings:
		var def := defs.building(id)
		t.ok(book.sounds.has(book.death(id)), "%s collapses" % id)
		if def.has("damage"):
			_check_attack(t, book, defs, id)
	for race: String in RACES:
		for what: String in ["build", "built", "trained", "researched"]:
			t.ok(book.sounds.has(StringName("%s_%s" % [race, what])), "%s %s" % [race, what])
		t.ok(book.sounds.has(StringName("sting_%s" % race)), "%s sting" % race)


func test_landings_suit_the_weapon_and_the_victim(t: T) -> void:
	var book := SoundBook.new(Defs.load_all())
	t.eq(book.landing(&"orc_warbrute", &"human_aegis", true), [&"hit_shield"], "a shield catches it")
	t.eq(book.landing(&"orc_warbrute", &"human_aegis", false), [&"hit_blunt_metal"], "then it reaches the armour")
	t.eq(book.landing(&"orc_warbrute", &"training_dummy", false), [&"hit_dummy"], "straw is straw")
	t.eq(book.landing(&"human_vanguard", &"orc_gorefang", false), [&"hit_glow_flesh"], "a blade of light sizzles")
	t.eq(book.landing(&"human_vanguard", &"training_dummy", false), [&"hit_glow_metal"], "on a dummy too")
	t.eq(book.landing(&"elf_sylvan_stalker", &"human_aegis", true), [&"hit_steel_metal", &"hit_shield"], "steel rings even on a shield")
	t.eq(book.landing(&"human_paladin", &"orc_gorefang", false), [&"hit_blazing_flesh"], "a great blade of light")
	t.eq(book.landing(&"human_incinerator", &"elf_thornling", false), [&"hit_flames"], "fire burns anything")
	t.eq(book.landing(&"elf_thornspire", &"orc_gorefang", false), [&"hit_thorn_flesh"], "thorns stick")
	t.eq(book.landing(&"elf_vineweaver", &"orc_gorefang", false), [&"hit_thorn_flesh", &"hit_vine"], "an arrow sticks and its vines take hold")
	t.eq(book.landing(&"human_atlas", &"orc_gorefang", false), [&"impact_plasma"], "plasma bursts")
	t.eq(book.landing(&"human_demolisher", &"orc_gorefang", false), [&"impact_fire"], "a rocket")
	t.eq(book.landing(&"dwarf_bombardier", &"orc_gorefang", false), [&"impact_fire_small"], "a bomb is smaller")
	t.eq(book.landing(&"dwarf_behemoth", &"orc_gorefang", false), [&"impact_fire_big"], "a great gun is bigger")
	t.eq(book.landing(&"dwarf_stonebreaker_cannon", &"orc_gorefang", false), [&"impact_rock"], "a boulder")
	t.eq(book.landing(&"dwarf_iron_golem", &"human_aegis", false), [&"burst_rock", &"hit_hammer_metal"], "the rune hammer falls and the ground breaks")
	t.eq(book.landing(&"dwarf_ironguard", &"orc_gorefang", false), [&"hit_iron_flesh"], "a dwarven axe is iron all through")
	t.eq(book.landing(&"dwarf_bulwark", &"training_dummy", false), [&"hit_anvil_metal"], "a dwarven shield falls like an anvil")
	t.eq(book.placed("dwarf"), &"dwarf_place", "dwarves drive in a stake")
	t.eq(book.placed("elf"), &"ui_spot_good", "others don't")
	t.eq(book.landing_times(&"human_incinerator"), [0.0], "a jet is one long sound")
	t.ok(book.landing_times(&"human_suppressor").size() > 3, "a machine gun hits again and again")


func test_missiles_are_heard_when_they_land(t: T) -> void:
	var defs := Defs.load_all()
	var book := SoundBook.new(defs)
	var from := Vector3(1, 1, 0)
	for id: StringName in defs.weapons:
		var weapon := defs.weapon(id)
		if weapon.get("shot") != "rocket" and not weapon.get("burst", "") in ["fire", "plasma", "rock"]:
			continue
		var before := 0.0
		for metres: float in [4.0, 8.0, 11.0]:
			var to := from + Vector3(metres, 0, 0)
			var impacts := book.arrivals(id, &"", false, from, to).filter(func(a: Array) -> bool: return book.entry(a[1]).kind == "impact")
			t.eq(impacts.size(), book.landing_times(id).size(), "%s: every round hits" % id)
			t.near(impacts[0][0], Shots.travel(weapon, from, to), 0.0001, "%s is heard as it is seen, %.0f m away" % [id, metres])
			t.ok(impacts[0][0] > 0.1, "%s is not heard when it is fired" % id)
			t.ok(impacts[0][0] > before or weapon.shot == "lob", "%s takes longer to go further" % id)
			before = impacts[0][0]
			if impacts.size() > 1:
				t.near(impacts[1][0] - impacts[0][0], weapon.gap, 0.0001, "%s: the second round follows the first" % id)


func test_impacts_outweigh_launches(t: T) -> void:
	var defs := Defs.load_all()
	var book := SoundBook.new(defs)
	for id: StringName in defs.weapons:
		for arrival in book.arrivals(id, &"", false, Vector3.ZERO, Vector3(8, 0, 0)):
			var hit := book.entry(arrival[1])
			if hit.kind == "impact":
				var launch := book.entry(book.attack(id))
				t.ok(hit.loud + hit.get("db", 0.0) + arrival[2] > launch.loud + launch.get("db", 0.0) + 1.0, "%s lands harder than it leaves" % id)
				t.ok(hit.rank > launch.rank, "%s: and it is more important" % id)


func test_refusals_have_a_reason_to_hear(t: T) -> void:
	var book := SoundBook.new(Defs.load_all())
	t.eq(book.refusal("Not enough Ore."), &"low_minerals", "money")
	t.eq(book.refusal("Your army is at its limit."), &"limit_reached", "the limit")
	t.eq(book.refusal("Something is in the way."), &"ui_refused", "anything else")


func test_every_unit_has_its_lines(t: T) -> void:
	var speakers: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/voices.json"))
	var defs := Defs.load_all()
	var book := SoundBook.new(defs)
	for id: StringName in defs.units:
		if defs.unit(id).race == "alien":
			continue
		if id == &"dwarf_iron_golem":
			t.ok(not speakers.has(id), "a golem has no words")
			for mood: StringName in [&"select", &"move", &"attack"]:
				t.eq(book.files(book.answer(id, mood)).size(), 3, "but it answers to %s" % mood)
			t.eq(book.death(id), &"dwarf_iron_golem_death", "and falls apart in its own way")
		else:
			for mood: String in ["select", "move", "attack"]:
				t.eq(speakers[id].lines[mood].size(), 3, "%s has something to say to %s" % [id, mood])
	for race: String in RACES:
		t.ok(speakers.has("%s_announcer" % race), "%s have an announcer" % race)


func test_vehicles_roll(t: T) -> void:
	var defs := Defs.load_all(true)
	var book := SoundBook.new(defs)
	for id: StringName in defs.units:
		if String(defs.unit(id).get("role", "")).begins_with("vehicle"):
			var race: String = defs.unit(id).race
			var sound := StringName("%s_vehicle_%s" % [race, "step" if race == "elf" else "roll"])
			t.eq(book.step(id), sound, "%s doesn't stomp" % id)
			t.ok(book.sounds.has(sound), "and they are heard")
			t.ok(book.sounds.has(id), "%s has its own shot" % id)
