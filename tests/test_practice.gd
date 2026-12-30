extends RefCounted


func test_dummies_take_a_beating(t: T) -> void:
	var sim := World.make()
	t.ok(sim.issue(0, {type = &"dummy", pos = Vector2(40, 40)}) != "", "not while others are playing")
	sim.practice = true
	t.eq(sim.issue(0, {type = &"dummy", pos = Vector2(40, 40)}), "", "fine alone")
	var dummy: Entity = sim.specials[-1]
	var soldier := sim.spawn(&"human_vanguard", 0, Vector2(37, 40))
	World.run(sim, 3.0)
	t.eq(dummy.hp, dummy.max_hp, "nobody attacks it unasked")
	t.eq(sim.issue(0, {type = &"attack", units = [soldier.id], target = dummy.id}), "", "can be attacked")
	World.run(sim, 5.0)
	t.ok(dummy.hp < dummy.max_hp, "takes damage")
	World.run(sim, 100.0)
	t.ok(sim.entities.has(dummy.id) and dummy.hp >= 1.0, "never falls")
	t.eq(soldier.target_id, dummy.id, "so the attack goes on")
	sim.issue(0, {type = &"stop", units = [soldier.id]})
	World.run(sim, 3.0)
	t.eq(dummy.hp, dummy.max_hp, "recovers when left alone")


func test_dummy_limit(t: T) -> void:
	var sim := World.make()
	sim.practice = true
	for i in 7:
		sim.issue(0, {type = &"dummy", pos = Vector2(40 + i, 40)})
	t.eq(sim.specials.size(), 5, "the oldest ones make room")
	t.eq(sim.specials[0].pos.x, 42.0, "oldest first")
	t.ok(sim.issue(0, {type = &"dummy"}) != "", "needs a spot")


func test_only_when_alone(t: T) -> void:
	var sim := World.make()
	var host := MatchHost.new(sim)
	t.ok(host.submit(0, {type = &"dummy", pos = Vector2(40, 40)}) != "", "two people: no")
	host.take_over(1)
	t.eq(host.submit(0, {type = &"dummy", pos = Vector2(40, 40)}), "", "one person and a computer: yes")


func _help(sim: Sim, what: StringName, on := true) -> String:
	return sim.issue(0, {type = &"help", what = what, on = on})


func test_shortcuts_only_when_alone(t: T) -> void:
	var sim := World.make()
	t.ok(_help(sim, &"money") != "", "not while others are playing")
	sim.practice = true
	t.ok(_help(sim, &"wings") != "", "only ones that exist")
	t.ok(sim.issue(0, {type = &"help"}) != "", "needs to say which")
	t.eq(_help(sim, &"money"), "", "fine alone")


func test_unlimited_minerals(t: T) -> void:
	var sim := World.make()
	sim.practice = true
	sim.sides[0].minerals = 120.0
	_help(sim, &"money")
	sim.sides[0].minerals -= 5000.0
	World.run(sim, 0.1)
	t.ok(sim.sides[0].minerals >= 99999.0, "never runs out")
	t.ok(sim.sides[1].minerals < 1000.0, "the other side has to earn it")
	_help(sim, &"money", false)
	t.eq(sim.sides[0].minerals, 120.0, "gets its own money back afterwards")


func test_instant_building_and_training(t: T) -> void:
	for race: StringName in [&"human", &"elf", &"dwarf", &"orc"]:
		var sim := World.make(2, [], [race, race])
		sim.practice = true
		for what in Practice.HELPS:
			_help(sim, what)
		var defs := sim.defs
		var hall := sim.spawn(defs.building_for(race, "town_hall"), 0, Vector2(20, 20))
		World.run(sim, 0.5)
		var melee := defs.building_for(race, "melee")
		var workers: Array[int] = []
		if race != &"orc":
			workers.append(sim.spawn(defs.ids_for(race, &"unit").filter(func(id: StringName) -> bool: return defs.unit(id)["class"] == "worker")[0], 0, Vector2(24, 24)).id)
		t.eq(sim.issue(0, {type = &"build", units = workers, def = melee, pos = Vector2(28, 20)}), "", "%s places it" % race)
		World.run(sim, 0.2)
		var built := World.of(sim, 0, melee)
		t.ok(built.size() == 1 and built[0].finished, "%s has it at once" % race)
		if built.is_empty():
			continue
		var kind: StringName = defs.ids_for(race, &"unit").filter(func(id: StringName) -> bool: return defs.unit(id).from == String(melee))[0]
		t.eq(sim.issue(0, {type = &"train", target = built[0].id, def = kind}), "", "%s trains" % race)
		World.run(sim, 0.2)
		t.eq(World.of(sim, 0, kind).size(), 1, "%s has the soldier at once" % race)
		t.ok(hall.finished, "nothing else changes")
