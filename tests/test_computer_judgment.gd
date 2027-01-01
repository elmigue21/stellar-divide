extends RefCounted
## What the computer opponent makes of what it has seen: who would win a fight, and where there is Ore left.

const THERE := Vector2(60, 60)


func _troops(sim: Sim, side: int, count: int, at: Vector2) -> Array[Entity]:
	var list: Array[Entity] = []
	for i in count:
		list.append(sim.spawn(&"human_vanguard", side, at + Vector2(i % 5, i / 5)))
	return list


func _think(brain: Computer) -> void:
	brain._take_stock()
	brain._command()


func test_a_losing_attack_turns_back(t: T) -> void:
	for foes: int in [4, 30]:
		var sim := World.make()
		var wave := _troops(sim, 0, 10, THERE)
		_troops(sim, 1, foes, THERE + Vector2(6, 0))
		var brain := Computer.new(sim, 0)
		brain.begin_wave(wave, THERE + Vector2(6, 0))
		_think(brain)
		t.eq(brain._wave.is_empty(), foes == 30, "against %d" % foes)
		if foes == 30:
			t.ok(wave.all(func(e: Entity) -> bool: return e.order.get("type") == &"move" and e.order.pos.distance_to(brain._camp) < 3.0), "they run for home")
			_think(brain)
			t.ok(wave.all(func(e: Entity) -> bool: return e.order.get("type") == &"move"), "and keep running")


func test_towers_count(t: T) -> void:
	var sim := World.make()
	var wave := _troops(sim, 0, 6, THERE)
	for i in 5:
		sim.spawn(&"human_bastion_turret", 1, THERE + Vector2(6, i * 2 - 4))
	var brain := Computer.new(sim, 0)
	brain.begin_wave(wave, THERE + Vector2(6, 0))
	_think(brain)
	t.ok(brain._wave.is_empty(), "six don't run into five towers")


func test_a_beaten_raid_runs(t: T) -> void:
	var sim := World.make()
	var raid := _troops(sim, 0, 5, THERE)
	_troops(sim, 1, 25, THERE + Vector2(5, 0))
	var brain := Computer.new(sim, 0)
	brain._raid = World.ids(raid)
	_think(brain)
	t.eq(brain._raid, [] as Array[int], "called off")
	t.ok(raid.all(func(e: Entity) -> bool: return e.order.get("type") == &"move"), "they don't stay to die")


func test_it_waits_until_it_can_win(t: T) -> void:
	for count: int in [20, 40]:
		var sim := World.make()
		_troops(sim, 0, count, Vector2(24, 22))
		var brain := Computer.new(sim, 0)
		brain._met = Computer.power(_troops(sim, 1, 30, THERE))
		brain._met_at = sim.tick
		brain._next_raid = 1000000
		_think(brain)
		t.eq(brain._wave.is_empty(), count == 20, "%d against the 30 it met" % count)
		sim.tick += int(Computer.MEMORY / Sim.DT) + 1
		_think(brain)
		t.ok(not brain._wave.is_empty(), "what it saw long ago doesn't hold %d back" % count)


func _map(seed_ := 3) -> Sim:
	var sides: Array[Side] = [Side.make(0, 0, &"human", "A"), Side.make(1, 1, &"human", "B")]
	return Sim.new(Defs.load_all(), MapGen.generate(seed_, 2), sides)


func test_it_remembers_which_ore_is_gone(t: T) -> void:
	var sim := _map()
	sim.spawn(&"human_extraction_refinery", 0, sim.map.deposits[0])
	var brain := Computer.new(sim, 0)
	brain._take_stock()
	brain._choose_claim("resource")
	var first := brain._claim
	for e in sim.structures:
		if e.kind == Entity.Kind.DEPOSIT and e.pos.distance_to(first) < 1.0:
			e.stock = 0.0
	brain._claim = Vector2.INF
	brain._take_stock()
	brain._choose_claim("resource")
	t.eq(brain._claim, first, "nobody has been there, so it can't know")
	sim.spawn(&"human_interceptor", 0, first + Vector2(3, 0))
	for i in 20:
		sim.step()
	brain._claim = Vector2.INF
	brain._take_stock()
	brain._choose_claim("resource")
	t.ok(brain._claim != first, "once it has seen that, it goes elsewhere")


func test_with_no_ore_left_to_take_it_attacks_someone_who_has(t: T) -> void:
	var sim := _map()
	var brain := Computer.new(sim, 0)
	brain._take_stock()
	t.ok(not brain._hungry(), "there is plenty of free Ore")
	t.eq(brain._richest_enemy(), Vector2.INF, "and it knows of no enemy refinery")
	var rich := sim.map.deposits[3]
	for spot in sim.map.deposits:
		brain._left[spot] = 0.0
	for e in sim.structures:
		if e.kind == Entity.Kind.DEPOSIT and e.pos.distance_to(sim.map.deposits[0]) < 1.0:
			e.stock = 0.0
	brain._left[rich] = 2500.0
	brain._left[sim.map.deposits[2]] = 300.0
	for spot: Vector2 in [sim.map.deposits[2], rich]:
		var well := sim.spawn(&"human_extraction_refinery", 1, spot)
		brain.known_enemies[well.id] = spot
		brain._known_wells[well.id] = true
	t.ok(brain._hungry(), "all that is left is taken")
	t.eq(brain._richest_enemy(), rich, "it wants the one with the most")
	t.eq(brain._next_target(), rich, "and that is where it attacks")


func test_the_way_to_new_ore_leads_around_other_camps(t: T) -> void:
	var sim := World.make()
	sim.map.camps = [Vector2(48, 30)] as Array[Vector2]
	var brain := Computer.new(sim, 0)
	var army := _troops(sim, 0, 11, Vector2(24, 29))
	brain._claim = Vector2(76, 31)
	brain._claim_role = "resource"
	_think(brain)
	t.ok(army.all(func(e: Entity) -> bool: return e.order.get("type") == &"move"), "they don't fight what is in between")
	t.ok(army[0].order.pos.distance_to(Vector2(48, 30)) > 15.0, "but pass it at a distance, by %s" % army[0].order.get("pos"))


func test_it_leaves_a_camp_that_is_too_strong(t: T) -> void:
	for beasts: int in [1, 9]:
		var sim := World.make()
		var brain := Computer.new(sim, 0)
		var army := _troops(sim, 0, 11, THERE)
		for i in beasts:
			Aliens.spawn(sim, &"alien_large", THERE + Vector2(8, i - 4))
		brain._claim = THERE + Vector2(8, 0)
		brain._claim_role = "resource"
		_think(brain)
		t.eq(brain._claim == Vector2.INF, beasts == 9, "%d of them" % beasts)
		t.eq(army[0].order.get("type"), &"move" if beasts == 9 else &"attack_move", "%d: runs or fights" % beasts)
		t.ok(brain._dares(army), "which says nothing about the enemy")


func test_a_way_around_one_camp_does_not_lead_into_another(t: T) -> void:
	var sim := World.make()
	var brain := Computer.new(sim, 0)
	# The shorter way around the first camp runs into the second.
	sim.map.camps = [Vector2(20, 45), Vector2(40, 46)] as Array[Vector2]
	var way := brain._around(Vector2(24, 20), Vector2(22, 72))
	t.ok(way.distance_to(Vector2(40, 46)) > Computer.CLEAR, "past the other one too: %s" % way)
	t.ok(way.x < 20.0, "on the free side")


func test_it_does_not_cut_the_corner_of_a_detour(t: T) -> void:
	var sim := World.make()
	var brain := Computer.new(sim, 0)
	sim.map.camps = [Vector2(48.5, 48.5)] as Array[Vector2]
	var at := Vector2(31, 47)
	var goal := Vector2(76, 80)
	var nearest := INF
	for i in 200:
		var way := brain._around(at, goal)
		at = at.move_toward(way, 1.0)
		nearest = minf(nearest, at.distance_to(Vector2(48.5, 48.5)))
	t.near(at.distance_to(goal), 0.0, 0.5, "it gets there")
	t.ok(nearest > 14.0, "without waking anyone: %.1f m" % nearest)


func test_new_ore_comes_before_the_first_wave(t: T) -> void:
	for digging: bool in [true, false]:
		var sim := World.make()
		sim.map.camps = [] as Array[Vector2]
		var brain := Computer.new(sim, 0)
		_troops(sim, 0, 30, Vector2(24, 29))
		sim.tick = int(brain._level.attack / Sim.DT) + 20
		if digging:
			brain._claim = Vector2(60, 31)
			brain._claim_role = "resource"
			brain._claim_began = sim.tick
		_think(brain)
		t.eq(brain._wave.is_empty(), digging, "digging: %s" % digging)
