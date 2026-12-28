extends RefCounted


func test_human_roster(t: T) -> void:
	var d := Defs.load_all()
	t.eq(d.ids_for(&"human", &"building").size(), 9, "buildings")
	t.eq(d.ids_for(&"human", &"unit").size(), 12, "11 army units + worker")
	t.eq(d.unit(&"human_vanguard").cost, 50, "cost")
	t.eq(d.unit(&"human_marksman").effect, "anti_armor", "effect")
	t.eq(d.building(&"human_skywatch_battery").targets, "air", "air tower")


func test_references_exist(t: T) -> void:
	var d := Defs.load_all()
	for id in d.ids_for(&"human", &"unit"):
		t.ok(not d.building(d.unit(id).from).is_empty(), "%s trains somewhere real" % id)
		for need in d.unit(id).needs:
			t.ok(not d.building(need).is_empty(), "%s needs %s" % [id, need])
	for id in d.ids_for(&"human", &"building"):
		for need in d.building(id).needs:
			t.ok(not d.building(need).is_empty(), "%s needs %s" % [id, need])
