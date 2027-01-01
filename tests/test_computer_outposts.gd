extends RefCounted
## What the computer opponent does with ground away from home: digging there, guarding it, and raiding others'.

const RACES: Array[StringName] = [&"human", &"elf", &"dwarf", &"orc"]


## A real map on which the Ore at home is gone and a second refinery stands further away.
func _dug_out(race: StringName, level: StringName = &"normal") -> Dictionary:
	var sides: Array[Side] = [Side.make(0, 0, race, "A"), Side.make(1, 1, &"human", "B")]
	var sim := Sim.new(Defs.load_all(), MapGen.generate(3, 2), sides)
	var home := sim.map.starts[0]
	var home_ore := Mining.nearest_deposit(sim, 0, home)
	home_ore.stock = 0.0
	sim.spawn(sim.defs.building_for(race, "resource"), 0, home_ore.pos)
	# The closest Ore that isn't on anyone's doorstep, without the camp that guards it.
	var spots := sim.map.deposits.filter(func(p: Vector2) -> bool: return sim.map.starts.all(func(s: Vector2) -> bool: return s.distance_to(p) > Computer.HOME))
	spots.sort_custom(func(a: Vector2, b: Vector2) -> bool: return a.distance_to(home) < b.distance_to(home))
	for e: Entity in sim.entities.values():
		if e.team == Aliens.TEAM:
			sim.remove(e.id)
	if race == &"elf":
		sim.spawn(&"elf_bio_seed", 0, sim.nav.nearest_free(spots[0] + Vector2(4, 0)))
	sim.spawn(sim.defs.building_for(race, "resource"), 0, spots[0])
	for i in 400:
		sim.step()
	return {sim = sim, spot = spots[0], brain = Computer.new(sim, 0, level)}


func _play(sim: Sim, brain: Computer, seconds: float) -> void:
	for i in roundi(seconds / Sim.DT):
		sim.step()
		brain.step()


func _near(sim: Sim, role: String, spot: Vector2, distance: float) -> int:
	return sim.structures.filter(func(e: Entity) -> bool:
		return e.side == 0 and e.kind in [Entity.Kind.BUILDING, Entity.Kind.DROP] and e.def.role == role and e.pos.distance_to(spot) < distance).size()


func test_workers_go_where_there_is_ore_left(t: T) -> void:
	for race in RACES:
		var it := _dug_out(race)
		it.sim.sides[0].ore = 0  # Or some of them would be building.
		_play(it.sim, it.brain, 5.0)
		var far := Mining.nearest_deposit(it.sim, 0, it.spot, 2.0)
		var digging := (it.sim as Sim).units.filter(func(e: Entity) -> bool: return e.side == 0 and e.order.get("target") == far.id)
		t.ok(digging.size() >= 3, "%s: %d go to the other refinery" % [race, digging.size()])


func test_it_moves_house_when_the_ore_at_home_is_gone(t: T) -> void:
	for race in RACES:
		var it := _dug_out(race)
		var sim: Sim = it.sim
		sim.sides[0].ore = 1500
		for i in 8:
			sim.spawn(sim.defs.ids_for(race, &"unit").filter(func(id: StringName) -> bool: return sim.defs.unit(id).role == "melee_1")[0], 0, sim.nav.nearest_free(it.spot + Vector2(i % 4, 5)))
		_play(sim, it.brain, 60.0)
		t.eq(_near(sim, "town_hall", it.spot, 16.0), 1, "%s: one town hall by the other refinery" % race)


func test_no_second_hall_while_there_is_ore_at_home(t: T) -> void:
	var it := _dug_out(&"human")
	for e in (it.sim as Sim).structures:
		if e.kind == Entity.Kind.DEPOSIT and e.pos.distance_to(it.sim.map.starts[0]) < 15.0 and e.def_id == &"deposit":
			e.stock = 2000.0
	it.sim.sides[0].ore = 1500
	_play(it.sim, it.brain, 40.0)
	t.eq(World.of(it.sim, 0, &"human_command_nexus").size(), 1, "home will do")


func test_towers_guard_its_other_bases(t: T) -> void:
	for race in RACES:
		for level: StringName in Computer.LEVELS:
			var it := _dug_out(race, level)
			var sim: Sim = it.sim
			for i in 8:
				sim.spawn(sim.defs.ids_for(race, &"unit").filter(func(id: StringName) -> bool: return sim.defs.unit(id).role == "melee_1")[0], 0, sim.nav.nearest_free(it.spot + Vector2(i % 4, 5)))
			sim.spawn(sim.defs.building_for(race, "melee"), 0, sim.nav.nearest_free(sim.map.starts[0] + Vector2(5, 5)))
			sim.sides[0].ore = 3000
			sim.sides[0].corepower = 500
			_play(sim, it.brain, 100.0)
			t.eq(_near(sim, "ground_tower", it.spot, Computer.GUARDED), Computer.LEVELS[level].towers, "%s, %s: towers at the other refinery" % [race, level])


func test_raiders_go_for_someones_ore(t: T) -> void:
	for level: StringName in Computer.LEVELS:
		var sides: Array[Side] = [Side.make(0, 0, &"human", "A"), Side.make(1, 1, &"human", "B")]
		var sim := Sim.new(Defs.load_all(), MapGen.generate(3, 2), sides)
		var many: int = Computer.LEVELS[level].raiders
		for i in many + Computer.STAY_HOME:
			sim.spawn(&"human_vanguard", 0, sim.nav.nearest_free(sim.map.starts[0] + Vector2(i % 5, 7)))
		var brain := Computer.new(sim, 0, level)
		brain._take_stock()
		brain._command()
		t.eq(brain._raid, [] as Array[int], "%s: not in the first minutes" % level)
		sim.tick = int(Computer.LEVELS[level].raid / Sim.DT)
		brain._wave_began = sim.tick  # Everyone was out just now: the next big attack is a while off.
		brain._take_stock()
		brain._command()
		t.eq(brain._raid.size(), many, "%s: then a few set out" % level)
		var goal := brain._digging_place(sim.map.starts[0])
		t.ok(goal.distance_to(sim.map.starts[1]) < Computer.HOME, "%s: to where someone else digs" % level)
		var raid: Array[Entity] = []
		for id in brain._raid:
			raid.append(sim.entities[id])
		var from := Computer._middle(raid)
		var legs := 0
		while from.distance_to(goal) > 1.0 and legs < 5:
			var to := brain._around(from, goal)
			for camp in sim.map.camps:
				t.ok(Geometry2D.get_closest_point_to_segment(camp, from, to).distance_to(camp) > 12.0, "%s: well clear of the aliens, leg %d" % [level, legs])
			if legs == 0:
				t.ok(sim.entities[brain._raid[0]].order.pos.distance_to(to) < 3.0, "%s: and they take that way" % level)
			from = to
			legs += 1
		t.ok(legs in [1, 2, 3], "%s: it gets there" % level)
		for id in brain._raid.slice(1):
			sim.remove(id)
		brain._take_stock()
		brain._command()
		t.eq(brain._raid, [] as Array[int], "%s: a beaten raid is called off" % level)
		brain._take_stock()
		brain._command()
		t.eq(brain._raid, [] as Array[int], "%s: and the next one waits" % level)


func test_a_wave_goes_for_people_before_aliens(t: T) -> void:
	var sides: Array[Side] = [Side.make(0, 0, &"human", "A"), Side.make(1, 1, &"human", "B")]
	var sim := Sim.new(Defs.load_all(), MapGen.generate(3, 2), sides)
	var brain := Computer.new(sim, 0)
	t.ok(brain._next_target().distance_to(sim.map.starts[1]) < Computer.HOME, "first to where someone started")
	for spot in brain._looked:
		if spot.distance_to(sim.map.starts[1]) < Computer.HOME:
			brain._looked[spot] = 10
	t.ok(brain._next_target().distance_to(sim.map.starts[1]) > Computer.HOME, "then it looks elsewhere")


func test_a_first_attack_comes_early(t: T) -> void:
	t.ok(Computer.LEVELS[&"easy"].attack <= 300.0, "easy")
	t.ok(Computer.LEVELS[&"normal"].attack <= 210.0, "normal")
