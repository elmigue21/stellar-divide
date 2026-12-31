extends RefCounted


func _state(sim: Sim) -> ClientState:
	var state := ClientState.new(sim.map.size)
	var host := MatchHost.new(sim)
	host.outgoing.connect(func(side: int, channel: StringName, payload: Variant) -> void:
		if side == 0:
			state.apply(channel, payload))
	for i in 20:
		host.advance(Sim.DT)
	return state


func test_agrees_with_the_host(t: T) -> void:
	for race: StringName in [&"human", &"elf", &"dwarf", &"orc"]:
		var sim := World.make(2, [], [race, &"human"])
		sim.map.blocked = [Vector2i(24, 24), Vector2i(25, 24)]
		sim.nav = NavGrid.new(sim.map)
		sim.nav.set_rect(Vector2i(14, 14), 4, true)
		sim.nav.set_rect(Vector2i(78, 14), 4, true)
		sim.spawn_deposit(Vector2(24.5, 16.5))
		sim.spawn_deposit(Vector2(30.5, 8.5), &"core_deposit")
		sim.spawn_beacon(Vector2(8.5, 26.5))
		sim.sides[0].ore = 5000
		sim.sides[0].corepower = 5000
		if race == &"elf":
			sim.spawn(&"elf_thorn_sanctuary", 0, Vector2(24.5, 26.5)).roots = 43
		var state := _state(sim)
		var checked := 0
		for role in ["melee", "resource", "core", "town_hall", "seed"]:
			var def_id := &"elf_bio_seed" if race == &"elf" and role == "seed" else sim.defs.building_for(race, role)
			if def_id == &"":
				continue
			if sim.missing_need(0, sim.defs.building(def_id).needs) != "":
				continue
			for y in range(1, 48, 2):
				for x in range(1, 48, 2):
					var pos := Construction.snap(sim, sim.defs.building(def_id), Vector2(x, y))
					var real := Construction.can_place(sim, 0, def_id, pos)
					var guess := Placement.problem(state, sim.defs, sim.map, race, 0, def_id, pos)
					if real != guess:
						t.eq(guess, real, "%s %s at %s" % [race, role, pos])
						return
					checked += 1
		t.ok(checked > 1000, "%s: %d spots agree" % [race, checked])
