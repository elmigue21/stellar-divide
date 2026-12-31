extends RefCounted
## The second resource: where it lies, who digs it up, and what it buys.


func test_everyone_starts_with_some(t: T) -> void:
	var sim := World.make()
	t.eq(sim.sides[0].ore, 300.0, "ore")
	t.eq(sim.sides[0].corepower, 100.0, "corepower")


func test_paying(t: T) -> void:
	var side := Side.make(0, 0, &"human", "")
	t.eq(side.cant_pay({cost = 301}), "Not enough Ore.", "too little ore")
	t.eq(side.cant_pay({cost = 50, core = 101}), "Not enough Corepower.", "too little corepower")
	t.eq(side.cant_pay({cost = 300, core = 100}), "", "just enough")
	side.pay({cost = 100, core = 40})
	t.eq([side.ore, side.corepower], [200.0, 60.0], "both paid")
	side.get_back({cost = 100, core = 40}, 0.5)
	t.eq([side.ore, side.corepower], [250.0, 80.0], "half of both back")
	side.pay({cost = 50})
	t.eq(side.corepower, 80.0, "ore alone is fine")


func test_extractors_go_on_their_own_deposits(t: T) -> void:
	var sim := World.make()
	sim.sides[0].ore = 1000.0
	var ore := sim.spawn_deposit(Vector2(24.5, 16.5))
	var core := sim.spawn_deposit(Vector2(16.5, 24.5), &"core_deposit")
	t.eq(core.def.name, "Corepower Deposit", "its name")
	t.eq(core.stock, 2500.0, "its stock")
	t.eq(Construction.can_place(sim, 0, &"human_core_extractor", core.pos), "", "on corepower")
	t.eq(Construction.can_place(sim, 0, &"human_extraction_refinery", ore.pos), "", "a refinery on ore")
	t.eq(Construction.can_place(sim, 0, &"human_core_extractor", ore.pos), "That has to go on a Corepower deposit.", "not on ore")
	t.eq(Construction.can_place(sim, 0, &"human_extraction_refinery", core.pos), "That has to go on an Ore deposit.", "not the other way round")
	t.eq(Construction.can_place(sim, 0, &"human_war_academy", core.pos), "Something is in the way.", "nothing else")


func test_extractors_dig(t: T) -> void:
	for race: StringName in [&"human", &"elf", &"dwarf", &"orc"]:
		var sim := World.make(1, [0], [race])
		var core := sim.spawn_deposit(Vector2(16.5, 24.5), &"core_deposit")
		sim.spawn(sim.defs.building_for(race, "core"), 0, core.pos)
		var ore := sim.sides[0].ore
		World.run(sim, 10.0)
		var share := 1.25 if race == &"dwarf" else 1.0
		t.near(sim.sides[0].corepower, 100.0 + 25.0 * share, 0.05, "%s: 2.5 a second" % race)
		t.near(core.stock, 2500.0 - 25.0 * share, 0.05, "%s: out of the ground" % race)
		t.near(sim.sides[0].ore, ore + 10.0, 0.05, "%s: no ore from it" % race)


func test_the_worldcore_is_rich(t: T) -> void:
	var sim := World.make(1)
	var core := sim.spawn_deposit(Vector2(16.5, 24.5), &"worldcore")
	t.eq(core.stock, 8000.0, "stock")
	t.eq(Construction.can_place(sim, 0, &"human_core_extractor", core.pos), "", "takes an extractor")
	sim.spawn(&"human_core_extractor", 0, core.pos)
	World.run(sim, 10.0)
	t.near(sim.sides[0].corepower, 150.0, 0.05, "twice as fast")


func test_workers_leave_it_alone(t: T) -> void:
	var sim := World.make(2)
	var core := sim.spawn_deposit(Vector2(16.5, 22.5), &"core_deposit")
	var worker := World.of(sim, 0, &"human_worker")[0]
	var send := func() -> String: return sim.issue(0, {type = &"gather", units = [worker.id], target = core.id})
	t.eq(send.call(), "Build an extractor on the Corepower. It works by itself.", "not by hand")
	t.eq(Mining.nearest_deposit(sim, 0, worker.pos), null, "nor by themselves")
	var bore := sim.spawn(&"human_core_extractor", 0, core.pos)
	t.eq(send.call(), "Your extractor brings in the Corepower by itself.", "nor once there is an extractor")
	sim.remove(bore.id)
	sim.spawn(&"human_core_extractor", 1, core.pos)
	t.eq(send.call(), "That deposit is taken or empty.", "someone else's")


func test_conquer_counts_both_kinds(t: T) -> void:
	var sim := World.make(1)
	for at: Vector2 in [Vector2(16.5, 26.5), Vector2(26.5, 16.5)]:
		sim.spawn(&"human_core_extractor", 0, sim.spawn_deposit(at, &"core_deposit").pos)
	World.run(sim, 10.0)
	t.near(sim.sides[0].corepower, 100.0 + 50.0 * 1.1, 0.05, "10% for the second")


func test_things_cost_both(t: T) -> void:
	var sim := World.make(1)
	var side := sim.sides[0]
	var academy := sim.spawn(&"human_war_academy", 0, Vector2(26.5, 26.5))
	sim.spawn(&"human_military_research_complex", 0, Vector2(32.5, 26.5))
	side.corepower = 19.0
	t.eq(Production.can_train(sim, academy, &"human_breacher"), "Not enough Corepower.", "a Breacher needs 20")
	side.corepower = 20.0
	t.eq(sim.issue(0, {type = &"train", target = academy.id, def = &"human_breacher"}), "", "now it can")
	t.eq(side.corepower, 0.0, "paid")
	sim.issue(0, {type = &"cancel", target = academy.id})
	t.eq(side.corepower, 20.0, "and back when cancelled")
	t.eq(Production.can_train(sim, academy, &"human_vanguard"), "", "a Vanguard needs none")


func test_buildings_cost_both(t: T) -> void:
	var sim := World.make(1)
	var side := sim.sides[0]
	side.corepower = 24.0
	t.eq(Construction.can_place(sim, 0, &"human_war_academy", Vector2(26.5, 26.5)), "Not enough Corepower.", "25 for a War Academy")
	side.corepower = 100.0
	var site := Construction.place(sim, 0, &"human_war_academy", Vector2(26.5, 22.5))
	t.eq(side.corepower, 75.0, "paid")
	sim.issue(0, {type = &"cancel", target = site.id})
	t.eq(side.corepower, 75.0 + 18.75, "75% back")


func test_pillage_and_absorb_take_both(t: T) -> void:
	var sim := World.make(2, [], [&"orc", &"human"])
	var prey := sim.spawn(&"human_war_academy", 1, Vector2(40.5, 40.5))
	var before := sim.sides[0].corepower
	Combat.hurt(sim, prey, 10000.0, 0)
	t.near(sim.sides[0].corepower, before + 6.25, 0.01, "a quarter of 25")
	sim = World.make(1, [0], [&"elf"])
	before = sim.sides[0].corepower
	Combat.hurt(sim, sim.spawn(&"elf_ironbark", 0, Vector2(20, 20)), 10000.0)
	t.near(sim.sides[0].corepower, before + 9.0, 0.01, "a fifth of 45")


func test_nobody_gets_stuck_without_it(t: T) -> void:
	var defs := Defs.load_all()
	for race: StringName in [&"human", &"elf", &"dwarf", &"orc"]:
		for role in ["town_hall", "resource", "core", "supply"]:
			t.ok(not defs.building(defs.building_for(race, role)).has("core"), "%s %s takes only ore" % [race, role])
		for id in defs.ids_for(race, &"unit"):
			if defs.unit(id)["class"] == "worker" or defs.unit(id).role.ends_with("e_1") or defs.unit(id).role == "ranged_1":
				t.ok(not defs.unit(id).has("core"), "%s takes only ore" % id)


func test_maps_have_it(t: T) -> void:
	var kinds := {}
	for map_seed in 12:
		for sides: int in [2, 5]:
			var map := MapGen.generate(map_seed, sides)
			for start in map.starts:
				t.eq(map.cores.filter(func(p: Vector2) -> bool: return p.distance_to(start) < 13.0).size(), 1, "one near each start")
			t.eq(map.worldcore, map.camps[-1], "the Worldcore in the middle, guarded")
			var extra: int = map.cores.size() - sides
			t.ok(extra in [0, sides], "either no place between has more, or all do: %d of %d" % [extra, sides])
			t.eq(map.deposits.size(), sides * 3 - extra, "two deposits at every place between")
			kinds[extra > 0] = true
			var all: Array[Vector2] = map.all_deposits()
			for i in all.size():
				for k in i:
					var off := (all[i] - all[k]).abs()
					t.ok(maxf(off.x, off.y) >= 5.0, "room to walk between deposits, seed %d" % map_seed)
				for start in map.starts:
					var gap := (all[i] - start).abs()
					t.ok(maxf(gap.x, gap.y) >= 5.5, "and round the town hall")
	t.eq(kinds.size(), 2, "two kinds of planet")
