extends RefCounted
## Long games of the computer opponent, apart from its other tests so they can run side by side.

func _real_map(race: StringName, other: StringName) -> Sim:
	var sides: Array[Side] = [Side.make(0, 0, race, "A"), Side.make(1, 1, other, "B")]
	var sim := Sim.new(Defs.load_all(), MapGen.generate(3, 2), sides)
	for e in sim.structures:
		if e.side == 1:
			e.max_hp = 1e9  # Nobody defends it, and a raid would end the match.
			e.hp = 1e9
	return sim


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
		var easy := _measure(&"easy", race, 420.0)
		var normal := _measure(&"normal", race, 420.0)
		var hard := _measure(&"hard", race, 420.0)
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
