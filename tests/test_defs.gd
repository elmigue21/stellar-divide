extends RefCounted


func test_human_roster(t: T) -> void:
	var d := Defs.load_all()
	t.eq(d.ids_for(&"human", &"building").size(), 9, "buildings")
	t.eq(d.ids_for(&"human", &"unit").size(), 12, "11 army units + worker")
	t.eq(d.unit(&"human_vanguard").cost, 50, "cost")
	t.eq(d.unit(&"human_marksman").effect, "anti_armor", "effect")
	t.eq(d.building(&"human_skywatch_battery").targets, "air", "air tower")


func test_every_race_is_complete(t: T) -> void:
	var d := Defs.load_all()
	for race: StringName in [&"human", &"elf", &"dwarf", &"orc"]:
		t.eq(d.ids_for(race, &"building").size(), 9, "%s buildings" % race)
		t.eq(d.ids_for(race, &"unit").size(), 11 if race == &"orc" else 12, "%s units" % race)
		t.eq(d.ids_for(race, &"upgrade").size(), 5, "%s upgrades" % race)


func test_references_exist(t: T) -> void:
	var d := Defs.load_all()
	for race: StringName in [&"human", &"elf", &"dwarf", &"orc"]:
		for id in d.ids_for(race, &"unit"):
			t.eq(d.building(d.unit(id).from).race, String(race), "%s trains at home" % id)
			for need in d.unit(id).needs:
				t.ok(not d.building(need).is_empty(), "%s needs %s" % [id, need])
		for id in d.ids_for(race, &"building"):
			for need in d.building(id).needs:
				t.ok(not d.building(need).is_empty(), "%s needs %s" % [id, need])
