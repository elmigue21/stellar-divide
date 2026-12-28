extends SceneTree
## Times the simulation with 8 sides of 60 army units fighting in the middle, two of each race.

const SECONDS := 40
## Stop early on a slow machine; the numbers are still valid for the part that ran.
const MOST_REAL_SECONDS := 45


func _initialize() -> void:
	var defs := Defs.load_all()
	var races: Array[StringName] = [&"human", &"elf", &"dwarf", &"orc"]
	var armies: Array[Array] = []
	for race in races:
		armies.append(defs.ids_for(race, &"unit").filter(func(id: StringName) -> bool: return defs.unit(id).pop == 1))
	var sides: Array[Side] = []
	for i in 8:
		sides.append(Side.make(i, i, races[i % 4], str(i)))
	var sim := Sim.new(defs, MapGen.generate(1, 8), sides)
	var middle := Vector2.ONE * sim.map.size / 2.0
	var times: Array[int] = []
	var began := Time.get_ticks_msec()
	for tick in int(SECONDS / Sim.DT):
		if Time.get_ticks_msec() - began > MOST_REAL_SECONDS * 1000:
			break
		if tick % 20 == 0:
			for side in sides:
				var fresh: Array[int] = []
				var army := armies[side.id % 4]
				for i in 60 - side.population(sim):
					var spot := sim.map.starts[side.id].lerp(middle, 0.45) + Vector2(i % 8, i / 8) * 1.2
					fresh.append(sim.spawn(army[i % army.size()], side.id, sim.nav.nearest_free(spot)).id)
				sim.issue(side.id, {type = &"attack_move", units = fresh, pos = middle})
		var start := Time.get_ticks_usec()
		sim.step()
		times.append(Time.get_ticks_usec() - start)
	times.sort()
	var total := 0
	for time in times:
		total += time
	print("%d steps, units %d, average %.1f ms, 95%% under %.1f ms, worst %.1f ms (budget 50 ms)" % [times.size(), sim.units.size(),
			total / 1000.0 / times.size(), times[int(times.size() * 0.95)] / 1000.0, times[-1] / 1000.0])
	quit()
