extends RefCounted

const RACES: Array[StringName] = [&"human", &"elf", &"dwarf", &"orc"]


func _real_map(race: StringName, other: StringName) -> Sim:
	var sides: Array[Side] = [Side.make(0, 0, race, "A"), Side.make(1, 1, other, "B")]
	return Sim.new(Defs.load_all(), MapGen.generate(3, 2), sides)


func _roles(sim: Sim) -> Array:
	return sim.structures.filter(func(e: Entity) -> bool: return e.side == 0 and e.kind == Entity.Kind.BUILDING and e.finished) \
			.map(func(e: Entity) -> String: return e.def.role)


func _play(sim: Sim, brain: Computer, seconds: float) -> void:
	for i in roundi(seconds / Sim.DT):
		sim.step()
		brain.step()


func test_every_race_gets_going(t: T) -> void:
	for race in RACES:
		var sim := _real_map(race, &"human")
		_play(sim, Computer.new(sim, 0), 180.0)
		var roles := _roles(sim)
		t.ok(roles.has("resource"), "%s: has income" % race)
		t.ok(roles.has("melee"), "%s: has a barracks" % race)
		t.ok(sim.sides[0].population(sim) >= 4, "%s: trains, has %d" % [race, sim.sides[0].population(sim)])
		t.ok(sim.sides[0].minerals < 700, "%s: spends its money, has %d" % [race, sim.sides[0].minerals])


func test_plays_by_the_rules(t: T) -> void:
	var sim := _real_map(&"human", &"human")
	var brain := Computer.new(sim, 0)
	_play(sim, brain, 60.0)
	var known := brain.known_enemies.keys()
	t.eq(known, [], "knows no building it hasn't seen")
	sim.spawn(&"human_rifleman", 0, sim.map.starts[1] + Vector2(6, 0))
	_play(sim, brain, 1.5)
	t.ok(not brain.known_enemies.is_empty(), "remembers what it has seen")


func test_defends_its_base(t: T) -> void:
	var sim := World.make()
	var army: Array[Entity] = []
	for i in 5:
		army.append(sim.spawn(&"human_vanguard", 0, Vector2(30 + i, 16)))
	var raider := sim.spawn(&"human_rifleman", 1, Vector2(16, 28))
	raider.def = raider.def.duplicate()
	raider.def.damage = 0
	_play(sim, Computer.new(sim, 0), 8.0)
	t.ok(not sim.entities.has(raider.id), "the raider is dealt with")


func test_rebuilds_a_lost_town_hall(t: T) -> void:
	for race in RACES:
		var sim := World.make(2, [], [race, &"human"])
		var hall := sim.defs.building_for(race, "town_hall")
		sim.spawn(sim.defs.building_for(race, "melee"), 0, Vector2(26.5, 16.5))
		sim.remove(World.of(sim, 0, hall)[0].id)
		sim.sides[0].minerals = 500
		_play(sim, Computer.new(sim, 0), 5.0)
		t.eq(World.of(sim, 0, hall).size(), 1, "%s starts a new one" % race)


func test_finishes_abandoned_sites(t: T) -> void:
	for race: StringName in [&"human", &"elf", &"dwarf"]:
		var sim := World.make(2, [], [race, &"human"])
		var brain := Computer.new(sim, 0)
		sim.sides[0].minerals = 0
		var site := sim.spawn(sim.defs.building_for(race, "melee"), 0, Vector2(26.5, 16.5), false)
		_play(sim, brain, 40.0)
		t.ok(site.finished, "%s sends a worker" % race)


func test_expands_and_clears_camps(t: T) -> void:
	for race in RACES:
		var sim := _real_map(race, &"human")
		sim.sides[0].minerals = 3000
		var brain := Computer.new(sim, 0)
		brain._next_wave = 100  # Only expansion matters here.
		_play(sim, brain, 60.0)
		var barracks := World.of(sim, 0, sim.defs.building_for(race, "melee"))
		for i in 14:
			sim.spawn(sim.defs.ids_for(race, &"unit").filter(func(id: StringName) -> bool:
				return sim.defs.unit(id).role == "ranged_1")[0], 0, sim.nav.nearest_free(sim.map.starts[0] + Vector2(i % 5, 6)))
		_play(sim, brain, 150.0)
		var wells := World.of(sim, 0, sim.defs.building_for(race, "resource"))
		t.ok(barracks.size() > 0 and wells.size() >= 2, "%s has a second refinery, %d in all" % [race, wells.size()])


func test_specialties(t: T) -> void:
	for race in RACES:
		var sim := World.make(2, [], [race, &"human"])
		sim.sides[0].minerals = 2000
		var brain := Computer.new(sim, 0)
		var used := false
		var golem: Entity = null
		if race == &"dwarf":
			golem = sim.spawn(&"dwarf_iron_golem", 0, Vector2(24, 24))
			sim.spawn(&"human_bastion_turret", 1, Vector2(30, 24)).hp = 3000.0
		elif race == &"orc":
			for i in 20:
				sim.spawn(&"orc_scrapshot", 0, Vector2(20 + i % 5, 20 + i / 5))
			var front: Array[Entity] = []
			for i in 6:
				front.append(sim.spawn(&"orc_warbrute", 0, Vector2(70 + i, 60)))
			sim.spawn(&"human_war_academy", 1, Vector2(72.5, 66.5))
			brain.begin_wave(front, Vector2(72.5, 66.5))
		else:
			for i in 8:
				sim.spawn(sim.defs.ids_for(race, &"unit")[1], 0, Vector2(24 + i, 24))
		for i in 600:
			sim.step()
			brain.step()
			match race:
				&"human", &"elf": used = used or not sim.specials.is_empty()
				&"dwarf": used = used or golem.anchored
				&"orc": used = used or sim.units.any(func(e: Entity) -> bool: return e.airborne and e.pos.x > 55.0)
		t.ok(used, "%s uses its specialty" % race)


## The largest army a side had in a while, and when it first set off to attack.
func _measure(level: StringName, race: StringName, seconds: float) -> Dictionary:
	var sim := _real_map(race, &"human")
	var brain := Computer.new(sim, 0, level)
	var found := {army = 0, attack = INF, workers = 0}
	for i in roundi(seconds / Sim.DT):
		sim.step()
		brain.step()
		if i % 20 == 0:
			found.army = maxi(found.army, sim.sides[0].population(sim))
			found.workers = maxi(found.workers, sim.sides[0].count_units(sim, true))
			if not brain._wave.is_empty():
				found.attack = minf(found.attack, i * Sim.DT)
	return found


func test_levels_differ_in_army_and_patience(t: T) -> void:
	for race: StringName in [&"human", &"orc"]:
		var easy := _measure(&"easy", race, 300.0)
		var normal := _measure(&"normal", race, 300.0)
		var hard := _measure(&"hard", race, 300.0)
		t.ok(easy.army >= 4, "%s: easy still trains, %d" % [race, easy.army])
		t.ok(easy.army < normal.army and easy.army < hard.army, "%s: armies of %d, %d and %d" % [race, easy.army, normal.army, hard.army])
		t.ok(easy.attack > normal.attack or easy.attack == INF, "%s: easy waits longest, %.0f s and %.0f s" % [race, easy.attack, normal.attack])
		t.ok(normal.attack > hard.attack, "%s: normal waits longer than hard, %.0f s and %.0f s" % [race, normal.attack, hard.attack])


func test_every_level_attacks_in_the_end(t: T) -> void:
	for level: StringName in Computer.LEVELS:
		var sim := _real_map(&"human", &"human")
		var brain := Computer.new(sim, 0, level)
		var gone := false
		for i in roundi(660.0 / Sim.DT):
			sim.step()
			brain.step()
			gone = gone or not brain._wave.is_empty()
			if gone:
				break
		t.ok(gone, "%s sends a wave" % level)


func test_every_level_defends_itself(t: T) -> void:
	for level: StringName in Computer.LEVELS:
		var sim := World.make()
		for i in 5:
			sim.spawn(&"human_vanguard", 0, Vector2(30 + i, 16))
		var raider := sim.spawn(&"human_rifleman", 1, Vector2(16, 28))
		raider.def = raider.def.duplicate()
		raider.def.damage = 0
		_play(sim, Computer.new(sim, 0, level), 12.0)
		t.ok(not sim.entities.has(raider.id), "%s deals with a raider" % level)
