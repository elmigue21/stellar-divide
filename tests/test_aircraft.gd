extends RefCounted
## What flies: how it gets about, what can hit it, and what looks after it.


## A map cut in two by a wall nothing on foot gets through.
func _walled() -> Sim:
	var map := MapData.new()
	map.size = 96
	map.starts.assign([Vector2(16, 16), Vector2(80, 80)])
	for y in 96:
		map.blocked.append(Vector2i(48, y))
		map.blocked.append(Vector2i(49, y))
	return Sim.new(Defs.load_all(), map, [Side.make(0, 0, &"human", ""), Side.make(1, 1, &"human", "")] as Array[Side])


func test_flies_straight_over_everything(t: T) -> void:
	var sim := _walled()
	var jet := sim.spawn(&"human_interceptor", 0, Vector2(38, 40))
	var ship := sim.spawn(&"human_thunderhawk", 0, Vector2(38, 44))
	sim.issue(0, {type = &"move", units = [jet.id, ship.id], pos = Vector2(60, 40)})
	World.run(sim, 1.0)
	t.near(jet.pos.x, 45.0, 0.6, "7 m a second, straight on")
	World.run(sim, 5.0)
	t.ok(jet.pos.distance_to(Vector2(60, 40)) < 3.0 and ship.pos.distance_to(Vector2(60, 40)) < 3.5, "both across")
	sim.issue(0, {type = &"move", units = [jet.id], pos = Vector2(48.5, 40.5)})
	World.run(sim, 4.0)
	t.near(jet.pos.x, 48.5, 0.1, "and it can wait over a cliff")
	sim.issue(0, {type = &"move", units = [jet.id], pos = Vector2(0.2, 0.2)})
	World.run(sim, 12.0)
	t.ok(Rect2(0, 0, 96, 96).has_point(jet.pos), "but never leaves the map")


func test_only_pushes_other_flyers(t: T) -> void:
	var sim := World.make(1)
	var man := sim.spawn(&"human_vanguard", 0, Vector2(40, 40))
	var jet := sim.spawn(&"human_interceptor", 0, Vector2(40.1, 40))
	World.run(sim, 1.0)
	t.eq(man.pos, Vector2(40, 40), "someone on the ground stays put")
	t.eq(jet.pos, Vector2(40.1, 40), "and so does the one above")
	var other := sim.spawn(&"human_interceptor", 0, Vector2(40.2, 40))
	World.run(sim, 2.0)
	t.ok(jet.pos.distance_to(other.pos) > 1.7, "two in the air make room, %.2f" % jet.pos.distance_to(other.pos))
	sim.spawn(&"human_supply_relay", 0, Vector2(40, 40))
	var over := jet.pos
	Construction.clear_ground(sim)
	t.eq(jet.pos, over, "a building below is no bother")


func test_who_can_hit_it(t: T) -> void:
	var sim := World.make(2)
	var jet := sim.spawn(&"human_interceptor", 0, Vector2(40, 40))
	var gunship := sim.spawn(&"human_thunderhawk", 0, Vector2(44, 40))
	var sword := sim.spawn(&"human_vanguard", 1, Vector2(41, 40))
	var rifle := sim.spawn(&"human_rifleman", 1, Vector2(42, 40))
	var rival := sim.spawn(&"human_interceptor", 1, Vector2(43, 40))
	t.ok(not Combat.can_hit(sword, jet), "not a sword")
	t.ok(Combat.can_hit(rifle, jet), "a rifle")
	t.ok(Combat.can_hit(sim.spawn(&"human_skywatch_battery", 1, Vector2(50, 50)), jet), "an air tower")
	t.ok(not Combat.can_hit(sim.spawn(&"human_bastion_turret", 1, Vector2(54, 50)), jet), "not a ground tower")
	t.ok(Combat.can_hit(jet, sword) and Combat.can_hit(jet, rival), "a fighter hits both")
	t.ok(Combat.can_hit(gunship, sword) and not Combat.can_hit(gunship, rival), "a gunship only the ground")
	t.near(Combat.damage(sim, jet, rival), jet.def.damage * 2.0, 0.001, "a fighter hurts flyers twice as much")
	t.ok(Combat.damage(sim, jet, sword) <= jet.def.damage, "and others not")


func test_bombs_leave_flyers_alone(t: T) -> void:
	var sim := World.make(2)
	var bomber := sim.spawn(&"elf_sporewing", 0, Vector2(40, 40))
	var below := sim.spawn(&"human_vanguard", 1, Vector2(41, 40))
	var above := sim.spawn(&"human_interceptor", 1, Vector2(41, 40.5))
	Combat.hit(sim, bomber, below)
	t.ok(below.hp < below.max_hp, "the ground")
	t.eq(above.hp, above.max_hp, "not the air")


func test_goes_after_what_it_should_attack(t: T) -> void:
	var sim := _walled()
	var ship := sim.spawn(&"human_thunderhawk", 0, Vector2(36, 40))
	var prey := sim.spawn(&"human_supply_relay", 1, Vector2(62, 40))
	sim.vision.reveal(0, prey.pos, 5.0)
	t.eq(sim.issue(0, {type = &"attack", units = [ship.id], target = prey.id, pos = prey.pos}), "", "accepted")
	World.run(sim, 8.0)
	t.ok(prey.hp < prey.max_hp, "over the wall and at it")


func test_falling_orcs_dont_crush_it(t: T) -> void:
	var sim := World.make(2, [], [&"orc", &"human"])
	sim.sides[0].ore = 5000.0
	var jet := sim.spawn(&"human_interceptor", 1, Vector2(24, 24))
	jet.order = {type = &"hold"}
	Construction.place(sim, 0, &"orc_supply_yard", Vector2(24, 24))
	for i in 400:
		sim.step()
		if jet.hp < jet.max_hp:
			break
	t.eq(jet.hp, jet.max_hp, "it is above all that")


func test_trained_and_counted(t: T) -> void:
	for race: StringName in [&"human", &"elf", &"dwarf", &"orc"]:
		var sim := World.make(1, [0], [race])
		var side := sim.sides[0]
		side.ore = 5000.0
		side.corepower = 5000.0
		var air := sim.spawn(sim.defs.building_for(race, "air"), 0, Vector2(28, 16))
		var flyers: Array = sim.defs.ids_for(race, &"unit").filter(func(id: StringName) -> bool: return sim.defs.unit(id).get("flies", false))
		t.eq(flyers.size(), 2, "%s: two aircraft" % race)
		for id: StringName in flyers:
			t.eq(sim.issue(0, {type = &"train", target = air.id, def = id}), "", "%s ordered" % id)
		var used: int = sim.defs.unit(flyers[0]).pop + sim.defs.unit(flyers[1]).pop
		t.eq(side.population(sim), used, "%s: takes up supply" % race)
		World.run(sim, 90.0)
		t.eq(sim.units.filter(func(e: Entity) -> bool: return e.flies).size(), 2, "%s: both came" % race)


func test_mends_at_home(t: T) -> void:
	for id: StringName in [&"human_aerospace_command", &"dwarf_skyforge_hangar"]:
		var sim := World.make(1)
		sim.spawn(id, 0, Vector2(40, 40))
		var near := sim.spawn(&"human_thunderhawk", 0, Vector2(48, 40))
		var far := sim.spawn(&"human_thunderhawk", 0, Vector2(60, 40))
		var man := sim.spawn(&"human_juggernaut", 0, Vector2(40, 45))
		for e: Entity in [near, far, man]:
			e.hp = 100.0
		World.run(sim, 5.0)
		t.near(near.hp, 150.0, 0.6, "%s: 10 a second" % id)
		t.eq(far.hp, 100.0, "not from afar")
		t.eq(man.hp, 100.0, "only aircraft")


func test_upgrades_for_the_air(t: T) -> void:
	for race: StringName in [&"human", &"dwarf"]:
		var sim := World.make(1, [0], [race])
		sim.sides[0].ore = 5000.0
		sim.sides[0].corepower = 5000.0
		var lab := sim.spawn(sim.defs.building_for(race, "upgrade"), 0, Vector2(30, 30))
		var home := sim.spawn(sim.defs.building_for(race, "hangar" if race == &"dwarf" else "air"), 0, Vector2(40, 30))
		var id := StringName("%s_air_weapons" % race)
		t.eq(Production.can_research(sim, lab, id), "That can't be researched here.", "%s: not with the others" % race)
		t.eq(Production.can_research(sim, home, StringName("%s_weapons_1" % race)), "That can't be researched here.", "%s: nor the others there" % race)
		var jet := sim.spawn(sim.defs.ids_for(race, &"unit").filter(func(u: StringName) -> bool: return sim.defs.unit(u).role == "air_1")[0], 0, Vector2(50, 50))
		var man := sim.spawn(&"human_vanguard", 0, Vector2(52, 50))
		var plain := [Combat.damage(sim, jet, man), Combat.damage(sim, man, man), Combat.damage(sim, man, jet)]
		t.eq(sim.issue(0, {type = &"research", target = home.id, def = id}), "", "%s: at home" % race)
		World.run(sim, 41.0)
		t.near(Combat.damage(sim, jet, man), plain[0] * 1.15, 0.001, "%s: 15%% more" % race)
		t.near(Combat.damage(sim, man, man), plain[1], 0.001, "%s: only in the air" % race)
		sim.sides[0].upgrades[StringName("%s_air_armor" % race)] = true
		t.near(Combat.damage(sim, man, jet), plain[2] * 0.85, 0.001, "%s: 15%% less to aircraft" % race)


func test_elves_dont_absorb_metal(t: T) -> void:
	var sim := World.make(1, [0], [&"elf"])
	var before := sim.sides[0].ore
	Combat.hurt(sim, sim.spawn(&"human_interceptor", 0, Vector2(20, 20)), 10000.0)
	t.eq(sim.sides[0].ore, before, "like mechs")
