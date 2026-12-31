extends RefCounted


## Every race can put its first resource building on its nearest deposit, whatever the map.
func test_first_deposit_is_in_reach(t: T) -> void:
	var defs := Defs.load_all()
	var races: Array[StringName] = [&"human", &"elf", &"dwarf", &"orc"]
	for map_seed in 25:
		var sides: Array[Side] = []
		for i in 4:
			sides.append(Side.make(i, i, races[(i + map_seed) % 4], str(i)))
		var map := MapGen.generate(map_seed, 4)
		var sim := Sim.new(defs, map, sides)
		sim.step()
		for side in sides:
			var nearest := map.deposits[0]
			for spot in map.deposits:
				if spot.distance_to(map.starts[side.id]) < nearest.distance_to(map.starts[side.id]):
					nearest = spot
			side.ore = 1000
			var core := map.cores.filter(func(p: Vector2) -> bool: return p.distance_to(map.starts[side.id]) < 13.0)[0] as Vector2
			t.eq(Construction.can_place(sim, side.id, defs.building_for(side.race, "core"), core), "",
					"map %d, %s, Corepower" % [map_seed, side.race])
			t.eq(Construction.can_place(sim, side.id, defs.building_for(side.race, "resource"), nearest), "",
					"map %d, %s, %.2f m away" % [map_seed, side.race, nearest.distance_to(map.starts[side.id])])
