extends SceneTree
## Lets computers play a whole match as fast as possible and says who won.
## Run: godot --headless --path . -s tests/computer_match.gd -- <race> <race> [seed] [log]

const MOST_MINUTES := 60
const MOST_REAL_SECONDS := 100


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	var races := [StringName(args[0]), StringName(args[1])]
	var map_seed := int(args[2]) if args.size() > 2 else 1
	var sides: Array[Side] = []
	for i in races.size():
		sides.append(Side.make(i, i, races[i], "%s %d" % [races[i], i]))
	var sim := Sim.new(Defs.load_all(), MapGen.generate(map_seed, sides.size()), sides)
	var brains: Array[Computer] = []
	for i in sides.size():
		brains.append(Computer.new(sim, i))
	var began := Time.get_ticks_msec()
	var worst := 0
	var thinking := 0
	while sim.winner_team == -1 and sim.tick < MOST_MINUTES * 1200 \
			and Time.get_ticks_msec() - began < MOST_REAL_SECONDS * 1000:
		sim.step()
		for brain in brains:
			var start := Time.get_ticks_usec()
			brain.step()
			var took := Time.get_ticks_usec() - start
			thinking += took
			worst = maxi(worst, took)
		if args.size() > 3 and sim.tick % 1200 == 0:
			print("%d min" % (sim.tick / 1200))
			for i in sides.size():
				var brain := brains[i]
				var roles := brain._buildings.map(func(e: Entity) -> String: return e.def.role + ("" if e.finished else "*"))
				print("  %s: %d minerals, army %d, wave %d of %s, claim %s, knows %d, %s" % [sides[i].name, sides[i].minerals,
						sides[i].population(sim), brain._wave.size(), brain._next_wave, brain._claim,
						brain.known_enemies.size(), " ".join(roles)])
	var seconds := (Time.get_ticks_msec() - began) / 1000.0
	print("%s vs %s, map %d: %s after %.1f min (%.0f s real, %.2f ms a step, worst thought %.1f ms)" % [races[0], races[1], map_seed,
			"NO WINNER" if sim.winner_team == -1 else sides[sim.winner_team].name + " won", sim.tick / 1200.0, seconds,
			seconds * 1000.0 / sim.tick, worst / 1000.0])
	quit(1 if sim.winner_team == -1 else 0)
