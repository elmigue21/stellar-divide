extends RefCounted
## The Ancient Beacons: taking them, losing them, and what they give.


func _make() -> Sim:
	var sim := World.make(2)
	sim.spawn_beacon(Vector2(48.5, 48.5))
	return sim


func _beacon(sim: Sim) -> Entity:
	return sim.structures.filter(func(e: Entity) -> bool: return e.kind == Entity.Kind.BEACON)[0]


func test_standing_there_takes_it(t: T) -> void:
	var sim := _make()
	var beacon := _beacon(sim)
	t.eq(beacon.side, -1, "nobody's at first")
	var man := sim.spawn(&"human_vanguard", 0, Vector2(48.5, 53))
	World.run(sim, 7.0)
	t.eq(beacon.side, -1, "not yet")
	t.ok(beacon.hp < 0.2, "but nearly")
	World.run(sim, 1.5)
	t.eq([beacon.side, beacon.team], [0, 0], "taken after 8 s")
	t.eq(beacon.hp, beacon.max_hp, "and settled")
	sim.remove(man.id)
	World.run(sim, 10.0)
	t.eq(beacon.side, 0, "it stays taken")
	t.ok(sim.is_visible(0, Vector2(48.5, 40)), "and keeps watch")


func test_nobody_takes_it_under_dispute(t: T) -> void:
	var sim := _make()
	sim.spawn(&"human_vanguard", 0, Vector2(48.5, 53)).order = {type = &"hold"}
	var foe := sim.spawn(&"human_worker", 1, Vector2(48.5, 43.5))
	World.run(sim, 12.0)
	t.eq(_beacon(sim).side, -1, "someone else is there")
	sim.remove(foe.id)
	World.run(sim, 8.5)
	t.eq(_beacon(sim).side, 0, "now it is free to take")


func test_walking_off_starts_it_over(t: T) -> void:
	var sim := _make()
	var man := sim.spawn(&"human_vanguard", 0, Vector2(48.5, 53))
	World.run(sim, 5.0)
	man.pos = Vector2(48.5, 70)
	World.run(sim, 1.0)
	t.eq(_beacon(sim).hp, 1.0, "back to nothing")


func test_it_pays(t: T) -> void:
	var sim := _make()
	sim.sides[1].race = &"human"
	Beacons.give(sim, _beacon(sim), 0)
	var before := [sim.sides[0].ore, sim.sides[0].corepower]
	World.run(sim, 10.0)
	t.near(sim.sides[0].ore, before[0] + 20.0, 0.1, "an Ore a second more")
	t.near(sim.sides[0].corepower, before[1] + 5.0, 0.1, "and half a Corepower")


func test_nothing_harms_it(t: T) -> void:
	var sim := _make()
	var beacon := _beacon(sim)
	var man := sim.spawn(&"human_rifleman", 0, Vector2(48.5, 55))
	Beacons.give(sim, beacon, 1)
	t.ok(not Combat.can_hit(man, beacon), "can't be shot")
	t.eq(sim.issue(0, {type = &"attack", units = [man.id], target = beacon.id, pos = beacon.pos}), "That can't be attacked.", "or attacked")
	t.eq(Construction.can_place(sim, 0, &"human_supply_relay", beacon.pos), "Something is in the way.", "or built over")


func test_a_beaten_side_leaves_it(t: T) -> void:
	var sim := World.make(3)
	sim.spawn_beacon(Vector2(48.5, 48.5))
	Beacons.give(sim, _beacon(sim), 0)
	Victory.defeat(sim, sim.sides[0])
	t.eq([_beacon(sim).side, _beacon(sim).team], [-1, -1], "nobody's again")


func test_elven_roots_ignore_it(t: T) -> void:
	var sim := World.make(1, [0], [&"elf"])
	sim.spawn_beacon(Vector2(24.5, 24.5))
	Beacons.give(sim, _beacon(sim), 0)
	World.run(sim, 5.0)
	t.eq(_beacon(sim).roots, 0, "it is no plant")


func test_every_map_has_one_a_side(t: T) -> void:
	for map_seed in 10:
		for sides: int in [2, 4, 7]:
			var map := MapGen.generate(map_seed, sides)
			t.eq(map.beacons.size(), sides, "one each")
			var nav := NavGrid.new(map)
			for i in sides:
				var here: Vector2 = map.beacons[i]
				var away := map.starts.map(func(p: Vector2) -> float: return p.distance_to(here))
				t.eq(away.find(away.min()), i, "nearest to its own start")
				t.ok(nav.is_free(NavGrid.corner(here, 5), 5), "open ground around it, seed %d" % map_seed)


func test_ground_of_three_kinds(t: T) -> void:
	var found := {}
	for map_seed in 12:
		var map := MapGen.generate(map_seed, 2 + map_seed % 4)
		var blocked := {}
		for cell in map.blocked:
			blocked[cell] = true
		for cell in map.woods + map.water:
			if not blocked.has(cell):
				t.ok(false, "woods and water are obstacles, seed %d" % map_seed)
				break
		for cell in map.woods:
			if map.water.has(cell):
				t.ok(false, "not both, seed %d" % map_seed)
				break
		found.woods = found.get("woods", 0) + int(map.woods.size() > 20)
		found.water = found.get("water", 0) + int(map.water.size() > 40)
		found.rock = found.get("rock", 0) + int(map.blocked.size() - map.woods.size() - map.water.size() > 20)
	for kind: String in ["woods", "water", "rock"]:
		t.ok(found.get(kind, 0) >= 10, "%s on nearly every map: %d of 12" % [kind, found.get(kind, 0)])
