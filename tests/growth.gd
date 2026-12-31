class_name Growth
extends RefCounted
## A long game of the computer opponent, for test_computer_growth_*.gd, which are apart so they can run side by side.


static func _real_map(race: StringName, other: StringName) -> Sim:
	var sides: Array[Side] = [Side.make(0, 0, race, "A"), Side.make(1, 1, other, "B")]
	return Sim.new(Defs.load_all(), MapGen.generate(3, 2), sides)


static func check(t: T, race: StringName) -> void:
	var sim := _real_map(race, &"human")
	var brain := Computer.new(sim, 0)
	brain._next_wave = 1000
	for e in sim.structures:
		if e.side == 1:
			e.max_hp = 1e9  # It has to outlast the test.
			e.hp = 1e9
	sim.sides[0].ore = 6000.0
	var seen := {}
	var largest := 0
	for i in roundi(620.0 / Sim.DT):
		sim.step()
		brain.step()
		sim.sides[0].ore = maxf(sim.sides[0].ore, 600.0)
		largest = maxi(largest, sim.sides[0].population(sim))
		if sim.sides[0].population(sim) >= 70:
			# It holds no attacks here, so losses have to come from somewhere.
			for e: Entity in brain._army.slice(0, 25):
				sim.remove(e.id)
		if i % 20 == 0:
			for e: Entity in sim.entities.values():
				if e.side == 0 and e.finished:
					seen[e.def.get("role", "beacon")] = seen.get(e.def.get("role", "beacon"), 0) + 1
	t.ok(seen.has("core"), "%s: draws Corepower" % race)
	t.ok(seen.has("supply"), "%s: makes room" % race)
	t.ok(largest > 35, "%s: for an army of %d" % [race, largest])
	t.ok(seen.has("air") and (seen.has("air_1") or seen.has("air_2")), "%s: takes to the air" % race)
	t.ok(seen.has("beacon"), "%s: holds a beacon" % race)
	t.ok(seen.has("worker_2") or seen.has("worker_3"), "%s: trains better workers" % race)
	if race == &"elf":
		t.ok(seen.has("seed"), "elf: plants seeds")
	if race == &"dwarf":
		t.ok(seen.has("reactor"), "dwarf: builds a Reactor")
