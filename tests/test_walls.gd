extends RefCounted
## Walls: laid in lines, in the way of everyone on foot, and broken through only by those who have no other way.

const RACES: Array[StringName] = [&"human", &"elf", &"dwarf", &"orc"]
const MID := Vector2(48.5, 48.5)


func _world(race := &"human") -> Sim:
	var sim := World.make(2, [], [race, &"human"])
	sim.sides[0].ore = 5000
	return sim


## A closed square of finished walls around `center`, `half` metres each way.
func _ring(sim: Sim, side: int, center: Vector2, half: int) -> Array[Entity]:
	var ring: Array[Entity] = []
	for y in range(-half, half + 1):
		for x in range(-half, half + 1):
			if maxi(absi(x), absi(y)) == half:
				ring.append(sim.spawn(&"human_wall", side, center + Vector2(x, y)))
	return ring


func test_every_race_has_one(t: T) -> void:
	var d := Defs.load_all()
	for race in RACES:
		var wall := d.building(d.building_for(race, "wall"))
		t.ok(not wall.is_empty(), "%s has walls" % race)
		if wall.is_empty():
			continue
		t.eq(int(wall.size), 1, "%s: one metre each" % race)
		t.ok(wall.cost <= 20, "%s: cheap" % race)
		t.eq(wall.needs, [], "%s: from the start" % race)


func test_a_line_has_no_gaps(t: T) -> void:
	for to: Vector2 in [Vector2(20.5, 10.5), Vector2(10.5, 3.5), Vector2(17.5, 14.5), Vector2(4.5, 19.5), Vector2(10.5, 10.5)]:
		var line := Construction.wall_line(Vector2(10.5, 10.5), to)
		t.eq(line[0], Vector2(10.5, 10.5), "starts there")
		t.eq(line[-1], to, "ends there")
		for i in range(1, line.size()):
			t.eq(line[i].distance_to(line[i - 1]), 1.0, "each piece touches the last with a whole side")
	t.eq(Construction.wall_line(Vector2(0.5, 0.5), Vector2(90.5, 0.5)).size(), Construction.MOST_WALLS, "not endless")


func test_one_order_lays_a_line(t: T) -> void:
	var sim := _world()
	var worker := sim.spawn(&"human_worker", 0, Vector2(20, 24))
	var ore := sim.sides[0].ore
	var refused := sim.issue(0, {type = &"build", units = [worker.id], def = &"human_wall", pos = Vector2(20.5, 26.5), to = Vector2(25.5, 26.5)})
	t.eq(refused, "", "accepted")
	t.eq(World.of(sim, 0, &"human_wall").size(), 6, "six pieces")
	t.near(ore - sim.sides[0].ore, 6.0 * sim.defs.building(&"human_wall").cost, 0.01, "each paid for")
	World.run(sim, 40)
	t.ok(World.of(sim, 0, &"human_wall").all(func(e: Entity) -> bool: return e.finished), "one worker finishes them all")


func test_a_line_goes_around_what_is_in_the_way(t: T) -> void:
	var sim := _world()
	var worker := sim.spawn(&"human_worker", 0, Vector2(20, 30))
	sim.spawn(&"human_supply_relay", 0, Vector2(23, 27))
	var order := {type = &"build", units = [worker.id], def = &"human_wall", pos = Vector2(20.5, 26.5), to = Vector2(25.5, 26.5)}
	t.eq(sim.issue(0, order), "", "accepted")
	t.eq(World.of(sim, 0, &"human_wall").size(), 4, "pieces on both sides of it")
	t.ok(sim.issue(0, order) != "", "nothing left to place is refused")


func test_money_ends_a_line(t: T) -> void:
	var sim := _world()
	var worker := sim.spawn(&"human_worker", 0, Vector2(20, 24))
	sim.sides[0].ore = sim.defs.building(&"human_wall").cost * 2.5
	sim.issue(0, {type = &"build", units = [worker.id], def = &"human_wall", pos = Vector2(20.5, 26.5), to = Vector2(25.5, 26.5)})
	t.eq(World.of(sim, 0, &"human_wall").size(), 2, "as far as the Ore goes")


func test_nonsense_from_the_network_is_refused(t: T) -> void:
	var sim := _world()
	var worker := sim.spawn(&"human_worker", 0, Vector2(20, 24))
	for to: Variant in ["there", Vector2(INF, 3), Vector2(-50, 3), 7]:
		t.ok(sim.issue(0, {type = &"build", units = [worker.id], def = &"human_wall", pos = Vector2(20.5, 26.5), to = to}) != "", str(to))
	sim.issue(0, {type = &"build", units = [worker.id], def = &"human_supply_relay", pos = Vector2(20, 28), to = Vector2(30, 28)})
	t.eq(World.of(sim, 0, &"human_supply_relay").size(), 1, "only walls come in lines")


func test_they_stop_those_on_foot_but_not_flyers(t: T) -> void:
	var sim := _world()
	_ring(sim, 1, MID, 3)
	var walker := sim.spawn(&"human_vanguard", 1, MID + Vector2(-8, 0))
	var flyer := World.of(sim, 1, &"human_vanguard")[0]
	sim.issue(1, {type = &"move", units = [walker.id], pos = MID})
	World.run(sim, 12)
	t.ok(walker.pos.distance_to(MID) > 3.0, "outside")
	t.ok(flyer == walker, "only one")


func test_attackers_go_around_through_an_opening(t: T) -> void:
	var sim := _world()
	var ring := _ring(sim, 1, MID, 4)
	for e in ring:
		if e.pos == MID + Vector2(4, 0) or e.pos == MID + Vector2(4, 1):
			sim.remove(e.id)
	var inside := sim.spawn(&"human_supply_relay", 1, MID + Vector2(0.5, 0.5))
	var fighter := sim.spawn(&"human_vanguard", 0, MID + Vector2(-9, 0))
	sim.issue(0, {type = &"attack_move", units = [fighter.id], pos = MID})
	World.run(sim, 20)
	t.ok(inside.hp < inside.max_hp, "gets at what is inside")
	t.ok(World.of(sim, 1, &"human_wall").all(func(e: Entity) -> bool: return e.hp == e.max_hp), "without wasting time on walls")


func test_attackers_break_through_when_there_is_no_way(t: T) -> void:
	for count: int in [1, 6]:
		for type: StringName in [&"attack_move", &"attack"]:
			var sim := _world()
			_ring(sim, 1, MID, 4)
			var inside := sim.spawn(&"human_supply_relay", 1, MID + Vector2(0.5, 0.5))
			var crew: Array[int] = []
			for i in count:
				var fighter := sim.spawn(&"human_vanguard", 0, MID + Vector2(-10, i))
				fighter.max_hp = 9999
				crew.append(fighter.id)
			sim.issue(0, {type = type, units = crew, pos = MID, target = inside.id})
			World.run(sim, 150)
			t.ok(not sim.entities.has(inside.id) or inside.hp < inside.max_hp, "%d with %s get in" % [count, type])
			t.ok(World.of(sim, 1, &"human_wall").size() >= 26, "through a hole, not by clearing all of it: %d left" % World.of(sim, 1, &"human_wall").size())


func test_siege_units_break_them_best(t: T) -> void:
	var d := Defs.load_all()
	var sim := _world()
	var wall := sim.spawn(&"human_wall", 1, MID)
	for race in RACES:
		var siege := 0.0
		var rest := 0.0
		for id in d.ids_for(race, &"unit"):
			var unit := sim.spawn(id, 0, MID + Vector2(0, 20))
			if unit.def.get("damage", 0) > 0 and Combat.can_hit(unit, wall) and unit.def["class"] != "worker":
				var worth: float = Combat.damage(sim, unit, wall) / unit.def.cooldown / (unit.def.cost + unit.def.get("core", 0))
				if unit.def.role == "vehicle_2":
					siege = worth
				elif unit.def.attack != "siege":
					rest = maxf(rest, worth)
			sim.remove(unit.id)
		t.ok(siege > rest, "%s: %.4f against %.4f for the next best" % [race, siege, rest])


func test_walls_alone_do_not_keep_a_side_in_the_match(t: T) -> void:
	var sim := _world()
	sim.spawn(&"human_wall", 1, MID)
	for e in World.of(sim, 1, &"human_command_nexus"):
		sim.remove(e.id)
	World.run(sim, 0.5)
	t.eq(sim.winner_team, 0, "over")


func test_they_carry_neither_roots_nor_drops(t: T) -> void:
	var elf := _world(&"elf")
	World.run(elf, 1)
	var hedge := elf.spawn(&"elf_wall", 0, Vector2(28.5, 16.5))
	World.run(elf, 30)
	t.eq(hedge.roots, 0, "no roots of its own")
	var orc := _world(&"orc")
	orc.spawn(&"orc_wall", 0, MID)
	t.ok(not Drops.in_reach(orc, 0, MID + Vector2(2, 0)), "an orc wall is not a foothold")


func test_a_finished_one_can_be_taken_down(t: T) -> void:
	var sim := _world()
	var wall := sim.spawn(&"human_wall", 0, MID)
	var relay := sim.spawn(&"human_supply_relay", 0, MID + Vector2(5.5, 0.5))
	t.ok(sim.issue(1, {type = &"cancel", target = wall.id}) != "", "not by others")
	t.eq(sim.issue(0, {type = &"cancel", target = wall.id}), "", "by its owner")
	t.ok(not sim.entities.has(wall.id) and sim.nav.is_walkable(MID), "gone, and the way is open")
	t.ok(sim.issue(0, {type = &"cancel", target = relay.id}) != "", "other buildings stay")


func test_neighbours_join(t: T) -> void:
	var cells := {Vector2i(5, 5): true, Vector2i(6, 5): true, Vector2i(7, 5): true, Vector2i(7, 6): true}
	t.eq(WallJoins.sides(cells, Vector2i(5, 5)), ["Side_E", "Post"], "an end")
	t.eq(WallJoins.sides(cells, Vector2i(6, 5)), ["Side_E", "Side_W"], "a run")
	t.eq(WallJoins.sides(cells, Vector2i(7, 5)), ["Side_W", "Side_S", "Post"], "a corner")
	t.eq(WallJoins.sides({Vector2i(0, 0): true}, Vector2i(0, 0)), ["Post"], "alone")


func test_computers_march_on_what_matters(t: T) -> void:
	var sim := _world()
	var bot := Computer.new(sim, 0, &"hard")
	sim.spawn(&"human_vanguard", 0, MID)
	sim.spawn(&"human_wall", 1, MID + Vector2(3, 0))
	for i in 40:
		sim.step()
		bot.step()
	t.ok(not bot.known_enemies.values().has(MID + Vector2(3, 0)), "a wall is no target")
