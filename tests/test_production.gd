extends RefCounted

const ACADEMY := &"human_war_academy"
const COMPLEX := &"human_military_research_complex"
const VANGUARD := &"human_vanguard"
const SPOT := Vector2(30.5, 30.5)


func _rich(sides := 2) -> Sim:
	var sim := World.make(sides)
	sim.sides[0].ore = 100000
	return sim


func test_train_and_rally(t: T) -> void:
	var sim := _rich()
	sim.sides[0].ore = 50
	var barracks := sim.spawn(ACADEMY, 0, SPOT)
	t.eq(sim.issue(0, {type = &"rally", units = [barracks.id], pos = Vector2(40, 30)}), "", "rally set")
	t.eq(sim.issue(0, {type = &"train", target = barracks.id, def = VANGUARD}), "", "queued")
	t.eq(sim.sides[0].ore, 0.0, "paid")
	World.run(sim, 9.8)
	t.eq(World.of(sim, 0, VANGUARD).size(), 0, "not yet")
	World.run(sim, 0.4)
	t.eq(World.of(sim, 0, VANGUARD).size(), 1, "ready after 10 s")
	World.run(sim, 4.0)
	t.ok(World.of(sim, 0, VANGUARD)[0].pos.distance_to(Vector2(40, 30)) < 0.5, "walked to the rally point")


func test_train_refusals(t: T) -> void:
	var sim := _rich()
	var barracks := sim.spawn(ACADEMY, 0, SPOT)
	var train := func(def_id: StringName) -> String:
		return sim.issue(0, {type = &"train", target = barracks.id, def = def_id})
	t.ok(train.call(&"human_rifleman") != "", "wrong building")
	t.ok(train.call(&"human_breacher") != "", "needs the research complex")
	t.ok(train.call(&"nonsense") != "", "unknown unit")
	var research := sim.spawn(COMPLEX, 0, Vector2(40.5, 30.5), false)
	t.ok(train.call(&"human_breacher") != "", "unfinished doesn't count")
	research.finished = true
	t.eq(train.call(&"human_breacher"), "", "allowed once it is finished")
	t.ok(sim.issue(1, {type = &"train", target = barracks.id, def = VANGUARD}) != "", "not your barracks")


func test_army_cap(t: T) -> void:
	var sim := _rich()
	var barracks := sim.spawn(ACADEMY, 0, SPOT)
	for i in 6:
		sim.spawn(&"human_supply_relay", 0, Vector2(60 + i * 3, 30))
	for i in 78:
		sim.spawn(VANGUARD, 0, Vector2(50 + i % 8, 50 + i / 8))
	var order := {type = &"train", target = barracks.id, def = VANGUARD}
	t.eq(sim.issue(0, order), "", "79th")
	t.eq(sim.issue(0, order), "", "80th")
	t.ok(sim.issue(0, order) != "", "81st refused, counting the queue")
	var hall := World.of(sim, 0, &"human_command_nexus")[0]
	t.eq(sim.issue(0, {type = &"train", target = hall.id, def = &"human_worker"}), "", "workers are separate")


func test_worker_cap(t: T) -> void:
	var sim := _rich()
	for i in 11:
		sim.spawn(&"human_worker", 0, Vector2(50 + i, 50))
	var order := {type = &"train", target = World.of(sim, 0, &"human_command_nexus")[0].id, def = &"human_worker"}
	t.eq(sim.issue(0, order), "", "16th")
	t.ok(sim.issue(0, order) != "", "17th refused")


func test_queue_limit_and_refund(t: T) -> void:
	var sim := _rich()
	var barracks := sim.spawn(ACADEMY, 0, SPOT)
	var order := {type = &"train", target = barracks.id, def = VANGUARD}
	for i in 5:
		t.eq(sim.issue(0, order), "", "queued")
	t.ok(sim.issue(0, order) != "", "sixth refused")
	var before := sim.sides[0].ore
	t.eq(sim.issue(0, {type = &"cancel", target = barracks.id, index = 0}), "", "cancelled")
	t.eq(sim.sides[0].ore, before + 50, "full refund")
	t.eq(barracks.queue.size(), 4, "one fewer")
	t.ok(sim.issue(0, {type = &"cancel", target = barracks.id, index = 9}) != "", "no such entry")
	t.ok(sim.issue(0, {type = &"cancel", target = barracks.id, index = "x"}) != "", "nonsense entry")


func test_walled_in_barracks_waits(t: T) -> void:
	var sim := _rich()
	var barracks := sim.spawn(ACADEMY, 0, SPOT)
	var walls: Array[Entity] = []
	for y in [-3, 0, 3]:
		for x in [-3, 0, 3]:
			if x != 0 or y != 0:
				walls.append(sim.spawn(ACADEMY, 0, SPOT + Vector2(x, y)))
	sim.issue(0, {type = &"train", target = barracks.id, def = VANGUARD})
	World.run(sim, 12.0)
	t.eq(World.of(sim, 0, VANGUARD).size(), 0, "held inside")
	sim.remove(walls[0].id)
	World.run(sim, 0.2)
	t.eq(World.of(sim, 0, VANGUARD).size(), 1, "out once there is room")


func test_research(t: T) -> void:
	var sim := _rich()
	sim.sides[0].ore = 1000
	sim.sides[0].corepower = 1000
	var lab := sim.spawn(COMPLEX, 0, SPOT)
	var other := sim.spawn(COMPLEX, 0, Vector2(40.5, 30.5))
	var research := func(where: Entity, id: StringName) -> String:
		return sim.issue(0, {type = &"research", target = where.id, def = id})
	t.ok(research.call(lab, &"human_weapons_2") != "", "level II needs level I")
	t.eq(research.call(lab, &"human_weapons_1"), "", "started")
	t.eq(sim.sides[0].ore, 850.0, "costs 150")
	t.ok(research.call(lab, &"human_armor_1") != "", "one at a time per building")
	t.ok(research.call(other, &"human_weapons_1") != "", "not twice at once")
	t.eq(research.call(other, &"human_armor_1"), "", "a second building can work on something else")
	World.run(sim, 40.2)
	t.ok(sim.sides[0].upgrades.has(&"human_weapons_1"), "done after 40 s")
	t.ok(research.call(lab, &"human_weapons_1") != "", "not again")
	sim.sides[0].ore = 250
	t.eq(research.call(lab, &"human_weapons_2"), "", "level II opens")
	t.eq(sim.sides[0].ore, 0.0, "costs 250")


func test_flags(t: T) -> void:
	var sim := _rich()
	sim.spawn(VANGUARD, 0, Vector2(50, 46))
	var before := sim.sides[0].ore
	t.eq(sim.issue(0, {type = &"flag", pos = Vector2(50, 50)}), "", "placed")
	t.eq(sim.sides[0].ore, before - 50, "costs 50")
	for i in 4:
		sim.issue(0, {type = &"flag", pos = Vector2(52 + i, 50)})
	t.ok(sim.issue(0, {type = &"flag", pos = Vector2(60, 50)}) != "", "at most 5")
	t.eq(sim.issue(0, {type = &"cancel", target = World.of(sim, 0, &"human_rally_flag")[4].id}), "", "can take one down")
	t.eq(sim.issue(0, {type = &"flag", pos = Vector2(60, 50)}), "", "and move it")


func test_flag_bonus(t: T) -> void:
	var sim := _rich()
	var near_flag := sim.spawn(VANGUARD, 0, Vector2(50, 44))
	sim.issue(0, {type = &"flag", pos = Vector2(50, 50)})
	sim.issue(0, {type = &"flag", pos = Vector2(50, 51)})
	var far := sim.spawn(VANGUARD, 0, Vector2(50, 38))
	var mech := sim.spawn(&"human_atlas", 0, Vector2(50, 46))
	var enemy := sim.spawn(&"human_worker", 1, Vector2(50, 47))
	t.ok(sim.flag_bonus(near_flag), "infantry in range")
	t.ok(not sim.flag_bonus(far), "too far")
	t.ok(not sim.flag_bonus(mech), "not mechs")
	t.ok(not sim.flag_bonus(enemy), "not enemies")
	World.run(sim, 0.5)
	t.near(near_flag.move_speed(), 4.5 * 1.15, 0.001, "15% faster, not stacked")
	t.near(far.move_speed(), 4.5, 0.001, "normal")
	sim.sides[0].upgrades[&"human_flag_radius"] = true
	t.ok(sim.flag_bonus(far), "in range after the upgrade")
