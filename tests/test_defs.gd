extends RefCounted


func test_human_roster(t: T) -> void:
	var d := Defs.load_all()
	t.eq(d.ids_for(&"human", &"building").size(), 14, "buildings")
	t.eq(d.ids_for(&"human", &"unit").size(), 19, "11 on foot, 3 vehicles, 2 in the air, 3 workers")
	t.eq(d.unit(&"human_vanguard").cost, 50, "cost")
	t.eq(d.unit(&"human_marksman").attack, "piercing", "what it is good against")
	t.eq(d.building(&"human_skywatch_battery").targets, "air", "air tower")


func test_every_race_is_complete(t: T) -> void:
	var d := Defs.load_all()
	for race: StringName in [&"human", &"elf", &"dwarf", &"orc"]:
		t.eq(d.ids_for(race, &"building").size(), 16 if race == &"dwarf" else 14, "%s buildings" % race)
		t.eq(d.ids_for(race, &"unit").size(), 19, "%s units" % race)
		t.eq(d.ids_for(race, &"upgrade").size(), 7, "%s upgrades" % race)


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


## The orcs' models follow the picture in Game Mechanics, so they go by the names in it, as docs/model-descriptions.md has them.
func test_orcs_go_by_the_names_of_their_models(t: T) -> void:
	var defs := Defs.load_all()
	var heading := RegEx.create_from_string("(?m)^### `(orc_\\w+)`, (.+?)\\r?$")
	var found := 0
	for line in heading.search_all(FileAccess.get_file_as_string("res://docs/model-descriptions.md")):
		var id := StringName(line.get_string(1))
		var def := defs.unit(id) if defs.units.has(id) else defs.building(id)
		if not def.is_empty():
			found += 1
			t.eq(def.name, line.get_string(2), line.get_string(1))
	t.eq(found, 33, "19 units and 14 buildings")
