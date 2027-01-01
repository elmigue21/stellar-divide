extends RefCounted
## Which troops the computer opponent trains against what it has seen.


func _after_seeing(foes: Array, count := 8) -> Computer:
	var sim := World.make(2, [], [], true)
	sim.spawn(&"human_vanguard", 0, Vector2(60, 60))
	for i in count:
		for id: StringName in foes:
			sim.spawn(id, 1, Vector2(63 + i % 3, 57 + i))
	var brain := Computer.new(sim, 0)
	brain._take_stock()
	return brain


func test_it_trains_what_beats_what_it_has_seen(t: T) -> void:
	var brain := _after_seeing([&"human_vanguard"])
	t.ok(brain.worth(&"human_hailstorm") > brain.worth(&"human_howitzer"), "crowds are swept away")
	t.ok(brain.worth(&"human_suppressor") > brain.worth(&"human_marksman"), "by ranged troops too")
	brain = _after_seeing([&"human_atlas"])
	t.ok(brain.worth(&"human_marksman") > brain.worth(&"human_suppressor"), "machines are pierced")
	brain = _after_seeing([&"human_war_academy"])
	t.ok(brain.worth(&"human_howitzer") > brain.worth(&"human_hailstorm"), "a base is shelled")


func test_guns_that_only_shoot_up_wait_for_aircraft(t: T) -> void:
	t.eq(_after_seeing([&"human_vanguard"]).worth(&"human_skyguard"), 0.0, "nothing to shoot at")
	var brain := _after_seeing([&"human_interceptor"])
	t.ok(brain.worth(&"human_skyguard") > brain.worth(&"human_howitzer"), "until something flies")


func test_it_remembers_for_a_while(t: T) -> void:
	var brain := _after_seeing([&"human_atlas"])
	var seen := brain.worth(&"human_marksman")
	for e in brain._sim.units.duplicate():
		if e.side == 1:
			brain._sim.remove(e.id)
	brain._take_stock()
	t.near(brain.worth(&"human_marksman"), seen, 0.1, "they are out there somewhere")
	for i in 2000:
		brain._take_stock()
	t.ok(brain.worth(&"human_marksman") < seen - 0.1, "but not forever")


func test_every_race_builds_its_vehicle_works(t: T) -> void:
	t.ok(Computer.BUILD_ORDER.any(func(item: Array) -> bool: return item[0] == "vehicle"), "it is in the plan")


func test_the_works_train_what_is_needed(t: T) -> void:
	for flying: bool in [false, true]:
		var sim := World.make(2, [], [], true)
		sim.sides[0].ore = 100000
		sim.sides[0].corepower = 100000
		sim.spawn(&"human_command_nexus", 0, Vector2(30.5, 30.5))
		sim.spawn(&"human_military_research_complex", 0, Vector2(38.5, 30.5))
		var works := sim.spawn(&"human_motor_pool", 0, Vector2(30.5, 40.0))
		for i in 6:
			sim.spawn(&"human_interceptor" if flying else &"human_vanguard", 1, Vector2(33 + i, 36))
		var brain := Computer.new(sim, 0)
		var picked := {}
		for i in 40:
			works.queue.clear()
			brain._take_stock()
			brain._train(Vector2.ZERO)
			for order: Dictionary in works.queue:
				picked[order.def] = picked.get(order.def, 0) + 1
		t.ok(not picked.is_empty(), "it trains")
		t.eq(picked.get(&"human_skyguard", 0) > 10, flying, "%s" % picked)


## Cheap troops must not drink up the Corepower for ever that the best buildings wait for.
func test_it_saves_corepower_for_its_best_buildings(t: T) -> void:
	var sim := World.make(1, [0], [&"dwarf"])
	var side := sim.sides[0]
	var jet := sim.defs.unit(&"dwarf_stormwing")
	var at := 0
	for role: String in ["melee", "ranged", "upgrade", "heavy", "air"]:
		sim.spawn(sim.defs.building_for(&"dwarf", role), 0, Vector2(30 + 6 * at, 40))
		at += 1
	var anvil := World.of(sim, 0, StringName(sim.defs.unit(&"dwarf_siegebreaker").from))[0]
	var hangar := World.of(sim, 0, StringName(jet.from))[0]
	side.ore = 5000.0
	side.corepower = jet.core - 10.0
	var brain := Computer.new(sim, 0)
	brain._take_stock()
	brain._train(Vector2.ZERO)
	t.ok(anvil.queue.is_empty(), "nothing that would eat into it")
	t.ok(hangar.queue.is_empty(), "not enough yet")
	t.ok(sim.structures.any(func(e: Entity) -> bool: return e.side == 0 and not e.queue.is_empty()), "troops that take only Ore go on")
	side.corepower = jet.core + 5.0
	brain._train(Vector2.ZERO)
	t.ok(not hangar.queue.is_empty(), "then it flies")
