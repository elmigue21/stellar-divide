extends RefCounted
## Room for an army: what gives it, and what happens when it runs out. Also the Reactor, the Spreader and the Worldforge.


func test_buildings_make_room(t: T) -> void:
	var sim := World.make(1)
	var side := sim.sides[0]
	t.eq(side.supply(sim), 20, "a town hall")
	var relay := sim.spawn(&"human_supply_relay", 0, Vector2(30, 30))
	t.eq(side.supply(sim), 30, "a Supply Relay")
	sim.spawn(&"human_supply_relay", 0, Vector2(34, 30), false)
	t.eq(side.supply(sim), 30, "not before it is finished")
	sim.remove(relay.id)
	t.eq(side.supply(sim), 20, "gone with it")
	for i in 9:
		sim.spawn(&"human_supply_relay", 0, Vector2(30 + 4 * i, 40))
	t.eq(side.supply(sim), 80, "but never more than 80")


func test_no_room_no_training(t: T) -> void:
	for race: StringName in [&"human", &"elf", &"dwarf", &"orc"]:
		var sim := World.make(1, [0], [race])
		var side := sim.sides[0]
		side.ore = 100000.0
		var barracks := sim.spawn(sim.defs.building_for(race, "melee"), 0, Vector2(26.5, 16.5))
		var soldier: StringName = sim.defs.ids_for(race, &"unit").filter(func(id: StringName) -> bool: return sim.defs.unit(id).role == "melee_1")[0]
		for i in 20:
			sim.spawn(soldier, 0, Vector2(20 + i, 40))
		var supply := sim.defs.building_for(race, "supply")
		t.eq(Production.can_train(sim, barracks, soldier), "You need a %s for more troops." % sim.defs.building(supply).name, "%s: says what to build" % race)
		t.eq(Production.can_train(sim, sim.structures.filter(func(e: Entity) -> bool: return e.def.get("role") == "town_hall")[0], StringName("%s_worker" % race)), "", "%s: workers need none" % race)
		sim.spawn(supply, 0, Vector2(20.5, 26.5))
		t.eq(Production.can_train(sim, barracks, soldier), "", "%s: room again" % race)


func test_eighty_is_the_end(t: T) -> void:
	var sim := World.make(1)
	sim.sides[0].ore = 100000.0
	var academy := sim.spawn(&"human_war_academy", 0, Vector2(26.5, 16.5))
	for i in 8:
		sim.spawn(&"human_supply_relay", 0, Vector2(20 + 4 * i, 50))
	for i in 80:
		sim.spawn(&"human_vanguard", 0, Vector2(20 + i % 20, 60 + i / 20))
	t.eq(Production.can_train(sim, academy, &"human_vanguard"), "Your army is at its limit.", "no more relays asked for")


func test_cut_off_elves_lose_the_room(t: T) -> void:
	var sim := World.make(1, [0], [&"elf"])
	sim.spawn(&"elf_verdant_spreader", 0, Vector2(70, 70))
	World.run(sim, 0.5)
	t.eq(sim.sides[0].supply(sim), 20, "a Spreader without a link")


func test_spreaders_spread_further(t: T) -> void:
	var sim := World.make(1, [0], [&"elf"])
	var spreader := sim.spawn(&"elf_verdant_spreader", 0, Vector2(24, 16), false)
	spreader.finished = true
	World.run(sim, 60.0)
	t.eq(spreader.roots, 180, "18 m")
	t.ok(Network.covers(sim, 0, Vector2(41, 16)), "and elves can build there")
	t.eq(World.of(sim, 0, &"elf_elderheart")[0].roots, 120, "others as before")


func test_reactors_hurry_everyone(t: T) -> void:
	var sim := World.make(1, [0], [&"dwarf"])
	sim.sides[0].ore = 5000.0
	var lodge := sim.spawn(&"dwarf_runebound_hall", 0, Vector2(26.5, 16.5))
	sim.spawn(&"dwarf_forgeheart_reactor", 0, Vector2(16.5, 26.5))
	sim.spawn(&"dwarf_forgeheart_reactor", 0, Vector2(26.5, 26.5))
	t.eq(sim.sides[0].supply(sim), 50, "15 each")
	sim.issue(0, {type = &"train", target = lodge.id, def = &"dwarf_ironguard"})
	World.run(sim, 7.9)
	t.eq(World.of(sim, 0, &"dwarf_ironguard").size(), 0, "not yet")
	World.run(sim, 0.2)
	t.eq(World.of(sim, 0, &"dwarf_ironguard").size(), 1, "10 s of work in 8, and a second Reactor adds nothing")


func test_worldforge(t: T) -> void:
	var sim := World.make(2, [], [&"dwarf", &"human"])
	var side := sim.sides[0]
	t.eq(side.forge_level(), 0, "cold at first")
	sim.spawn(&"dwarf_deepcore_extractor", 0, sim.spawn_deposit(Vector2(16.5, 26.5)).pos)
	World.run(sim, 10.0)
	t.near(side.forged, 62.5, 0.1, "what extractors dig up feeds it")
	var guard := sim.spawn(&"dwarf_ironguard", 0, Vector2(40, 40))
	var foe := sim.spawn(&"human_vanguard", 1, Vector2(41, 40))
	var before := Combat.damage(sim, foe, guard)
	var citadel := World.of(sim, 0, &"dwarf_worldforge_citadel")[0]
	var at_home := Combat.damage(sim, foe, citadel)
	side.forged = 1500.0
	t.eq(side.forge_level(), 1, "first level")
	t.near(Combat.damage(sim, foe, guard), before * 0.95, 0.001, "5% less")
	side.forged = 8000.0
	t.near(Combat.damage(sim, foe, citadel), at_home * 0.85, 0.001, "15%, buildings too")
	sim.sides[1].forged = 9000.0
	t.eq(sim.sides[1].forge_level(), 0, "dwarves only")


func test_unlimited_resources_make_room_too(t: T) -> void:
	var sim := World.make(1)
	sim.practice = true
	sim.issue(0, {type = &"help", what = &"money", on = true})
	World.run(sim, 0.1)
	t.eq(sim.sides[0].supply(sim), 80, "for trying things out")
	t.ok(sim.sides[0].corepower > 9999.0, "corepower as well")
