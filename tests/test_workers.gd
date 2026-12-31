extends RefCounted
## What each kind of worker can and can't do, repairs, and Bio-seeds.


func _side(race: StringName) -> Sim:
	var sim := World.make(1, [0], [race])
	sim.sides[0].ore = 5000.0
	sim.sides[0].corepower = 5000.0
	return sim


func _build(sim: Sim, crew: StringName, count: int, def_id: StringName, pos: Vector2) -> Entity:
	var ids: Array[int] = []
	for i in count:
		ids.append(sim.spawn(crew, 0, pos + Vector2(-3.0, i * 0.9 - 1.0)).id)
	sim.issue(0, {type = &"build", units = ids, def = def_id, pos = pos})
	return sim.structures[-1]


func test_orcs_start_with_workers_and_no_free_salvage(t: T) -> void:
	var sim := World.make(1, [0], [&"orc"])
	t.eq(World.of(sim, 0, &"orc_worker").size(), 4, "four Scrap Runners")
	World.run(sim, 10.0)
	t.near(sim.sides[0].ore, 310.0, 0.1, "one a second, like everyone")


func test_haulers_carry_more_and_dont_build(t: T) -> void:
	for id: StringName in [&"dwarf_ore_mule", &"orc_grot_hauler"]:
		var sim := _side(Defs.load_all().unit(id).race)
		var ore := sim.spawn_deposit(Vector2(24.5, 16.5))
		var mule := sim.spawn(id, 0, Vector2(24.5, 19.0))
		t.eq(sim.issue(0, {type = &"gather", units = [mule.id], target = ore.id}), "", "%s mines" % id)
		World.run(sim, 5.5)
		t.eq(mule.carrying, 0.0, "%s: takes its time" % id)
		World.run(sim, 1.5)
		t.eq(mule.carrying, 15.0, "%s: three loads in one" % id)
	var sim := _side(&"dwarf")
	var mule := sim.spawn(&"dwarf_ore_mule", 0, Vector2(24, 24))
	t.eq(sim.issue(0, {type = &"build", units = [mule.id], def = &"dwarf_supply_cavern", pos = Vector2(28, 28)}),
			"A worker has to build that.", "a mule is no builder")


func test_builders_dont_dig(t: T) -> void:
	var sim := _side(&"human")
	var ore := sim.spawn_deposit(Vector2(24.5, 16.5))
	for id: StringName in [&"human_engineer_drone", &"human_survey_scout"]:
		var one := sim.spawn(id, 0, Vector2(24.5, 22.0))
		t.eq(sim.issue(0, {type = &"gather", units = [one.id], target = ore.id}), "Only workers that carry Ore can mine.", String(id))
	t.eq(sim.spawn(&"human_survey_scout", 0, Vector2(30, 30)).sight, 18.0, "a scout sees far")


func test_strong_builders(t: T) -> void:
	for pair: Array in [[&"human_worker", &"human_engineer_drone", &"human_supply_relay", 1.5],
			[&"dwarf_worker", &"dwarf_build_rig", &"dwarf_supply_cavern", 1.5],
			[&"elf_worker", &"elf_grove_tender", &"elf_verdant_spreader", 2.0]]:
		var done: Array[float] = []
		for crew: StringName in [pair[0], pair[1]]:
			var sim := _side(Defs.load_all().unit(crew).race)
			var site := _build(sim, crew, 1, pair[2], Vector2(23, 23))
			while site.progress <= 0.0 and sim.tick < 400:
				sim.step()
			var from := site.progress
			World.run(sim, 5.0)
			done.append(site.progress - from)
		t.near(done[1] / done[0], pair[3], 0.03, "%s against %s" % [pair[1], pair[0]])


func test_a_grove_tender_can_come_later(t: T) -> void:
	var sim := _side(&"elf")
	var site := _build(sim, &"elf_worker", 1, &"elf_verdant_spreader", Vector2(23, 23))
	World.run(sim, 5.0)
	t.ok(site.self_building, "growing")
	var tender := sim.spawn(&"elf_grove_tender", 0, Vector2(25, 26))
	t.eq(sim.issue(0, {type = &"join", units = [World.of(sim, 0, &"elf_worker")[0].id], target = site.id}), "That is growing by itself.", "no use for a harvester")
	t.eq(sim.issue(0, {type = &"join", units = [tender.id], target = site.id}), "", "but for a tender")
	World.run(sim, 1.0)
	t.ok(tender.working, "it stays")


func test_orc_workers_hurry_what_falls(t: T) -> void:
	var took: Array[float] = []
	for crew: StringName in [&"", &"orc_worker", &"orc_boma_rig"]:
		var sim := _side(&"orc")
		var ids: Array[int] = []
		if crew != &"":
			ids.append(sim.spawn(crew, 0, Vector2(22.0, 24.0)).id)
		t.eq(sim.issue(0, {type = &"build", units = ids, def = &"orc_supply_yard", pos = Vector2(24, 24)}), "", "needs nobody")
		while World.of(sim, 0, &"orc_supply_yard").is_empty() or not World.of(sim, 0, &"orc_supply_yard")[0].finished:
			sim.step()
		took.append(sim.tick * Sim.DT)
	t.ok(took[1] < took[0] * 0.75, "a Scrap Runner helps: %.1f s and %.1f s" % [took[0], took[1]])
	t.ok(took[2] < took[1] * 0.75, "a Boma Rig more: %.1f s" % took[2])


func test_repairs_cost_a_fifth(t: T) -> void:
	var sim := _side(&"human")
	var tank := sim.spawn(&"human_atlas", 0, Vector2(30, 30))
	var worker := sim.spawn(&"human_worker", 0, Vector2(27, 30))
	t.eq(sim.issue(0, {type = &"repair", units = [worker.id], target = tank.id}), "That is not damaged.", "as good as new")
	tank.hp = tank.max_hp / 2.0
	var before := Vector2(sim.sides[0].ore, sim.sides[0].corepower)
	t.eq(sim.issue(0, {type = &"repair", units = [worker.id], target = tank.id}), "", "accepted")
	World.run(sim, 1.0)
	var from := tank.hp
	World.run(sim, 2.0)
	t.near(tank.hp - from, 24.0, 0.7, "12 a second")
	World.run(sim, tank.max_hp / 2.0 / 12.0)
	t.eq(tank.hp, tank.max_hp, "whole again")
	var spent := before - Vector2(sim.sides[0].ore - sim.tick * Sim.DT, sim.sides[0].corepower)
	t.near(spent.x, tank.def.cost * 0.1, 0.5, "half its health costs a tenth in Ore")
	t.near(spent.y, tank.def.core * 0.1, 0.5, "and in Corepower")
	t.ok(worker.order.is_empty(), "done")


func test_what_can_be_repaired(t: T) -> void:
	var sim := World.make(2)
	sim.sides[0].ore = 1000.0
	var worker := sim.spawn(&"human_worker", 0, Vector2(30, 30))
	var scout := sim.spawn(&"human_survey_scout", 0, Vector2(31, 30))
	var refusal := func(e: Entity, by: Entity) -> String:
		e.hp = e.max_hp * 0.5
		return sim.issue(0, {type = &"repair", units = [by.id], target = e.id})
	t.eq(refusal.call(sim.spawn(&"human_supply_relay", 0, Vector2(34, 34)), worker), "", "a building")
	t.eq(refusal.call(sim.spawn(&"human_interceptor", 0, Vector2(34, 30)), worker), "", "an aircraft")
	t.eq(refusal.call(sim.spawn(&"human_vanguard", 0, Vector2(34, 28)), worker), "Only buildings and machines can be repaired.", "no doctor")
	t.eq(refusal.call(sim.spawn(&"human_atlas", 1, Vector2(37, 28)), worker), "Only buildings and machines can be repaired.", "not an enemy")
	t.eq(refusal.call(sim.spawn(&"human_supply_relay", 0, Vector2(38, 34)), scout), "Nothing there can do that.", "a scout has no tools")
	t.eq(refusal.call(worker, worker), "Nothing there can do that.", "nor can it reach its own back")


func test_repairs_stop_without_ore(t: T) -> void:
	var sim := World.make(1)
	var tank := sim.spawn(&"human_atlas", 0, Vector2(30, 30))
	tank.hp = 10.0
	var worker := sim.spawn(&"human_worker", 0, Vector2(28, 30))
	sim.sides[0].corepower = 0.0
	sim.issue(0, {type = &"repair", units = [worker.id], target = tank.id})
	World.run(sim, 3.0)
	t.eq(tank.hp, 10.0, "nothing to mend it with")
	t.ok(worker.order.is_empty(), "so it stops")


func test_seed_carriers_become_seeds(t: T) -> void:
	var sim := _side(&"elf")
	var carrier := sim.spawn(&"elf_seed_carrier", 0, Vector2(44, 44))
	var spot := Vector2(48, 48)
	t.eq(sim.issue(0, {type = &"build", units = [World.of(sim, 0, &"elf_worker")[0].id], def = &"elf_bio_seed", pos = spot}),
			"Only a Seed Carrier can plant that.", "not everyone")
	World.run(sim, 0.3)
	var id := carrier.id
	t.eq(sim.issue(0, {type = &"build", units = [id], def = &"elf_bio_seed", pos = spot}), "", "far from any roots")
	World.run(sim, 3.0)
	t.eq(carrier.def_id, &"elf_bio_seed", "it has become the seed")
	t.ok(sim.entities.has(id) and carrier.kind == Entity.Kind.BUILDING and not carrier.finished, "a young one")
	World.run(sim, carrier.def.time)
	t.ok(carrier.finished and carrier.connected, "grown without an Elderheart")
	var ore := sim.sides[0].ore
	World.run(sim, 10.0)
	t.near(sim.sides[0].ore, ore + 20.0, 0.2, "one more Ore a second")
	World.run(sim, 30.0)
	t.eq(carrier.roots, 80, "8 m of roots")
	t.eq(Construction.can_place(sim, 0, &"elf_verdant_spreader", spot + Vector2(4, 0)), "", "to build on")


func test_a_seed_needs_ground_when_it_gets_there(t: T) -> void:
	var sim := _side(&"elf")
	var carrier := sim.spawn(&"elf_seed_carrier", 0, Vector2(40, 48))
	World.run(sim, 0.3)
	sim.issue(0, {type = &"build", units = [carrier.id], def = &"elf_bio_seed", pos = Vector2(48, 48)})
	sim.spawn(&"elf_verdant_spreader", 0, Vector2(48, 48))
	World.run(sim, 5.0)
	t.eq(carrier.def_id, &"elf_seed_carrier", "taken in the meantime")
	t.ok(carrier.order.is_empty(), "so it waits")


func test_everyday_workers_are_trained_at_the_hall(t: T) -> void:
	for race: StringName in [&"human", &"elf", &"dwarf", &"orc"]:
		var sim := _side(race)
		var hall := sim.structures.filter(func(e: Entity) -> bool: return e.def.get("role") == "town_hall")[0] as Entity
		var ids: Array = sim.defs.ids_for(race, &"unit").filter(func(id: StringName) -> bool: return sim.defs.unit(id)["class"] == "worker")
		t.eq(ids.size(), 3, "%s: three kinds" % race)
		t.eq(Production.can_train(sim, hall, StringName("%s_worker" % race)), "", "%s: the first at once" % race)
		t.ok(Production.can_train(sim, hall, ids[1]).begins_with("Needs a "), "%s: the others later" % race)
