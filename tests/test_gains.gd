extends RefCounted
## Players see what comes in where, and how much is left to dig.

const HERE := Vector2(24.5, 16.5)


## Plays so many seconds and returns what side 0 is told came in, by id.
func _told(sim: Sim, seconds: int, side := 0) -> Array:
	var host := MatchHost.new(sim)
	var state := ClientState.new(sim.map.size)
	var told := []
	state.gained.connect(func(id: int, pos: Vector2, amount: int, core: bool) -> void: told.append([id, amount, core]))
	host.outgoing.connect(func(to: int, channel: StringName, payload: Variant) -> void:
		if to == side:
			state.apply(channel, payload))
	for i in roundi(seconds / Sim.DT):
		host.advance(Sim.DT)
	return told


func test_an_extractor_says_what_it_brings_in(t: T) -> void:
	for core: bool in [false, true]:
		var sim := World.make()
		sim.spawn_deposit(HERE, &"core_deposit" if core else &"deposit")
		var well := sim.spawn(&"human_core_extractor" if core else &"human_extraction_refinery", 0, HERE)
		var told := _told(sim, 10)
		t.ok(absi(told.size() - (5 if core else 10)) <= 1, "core %s: told %d times" % [core, told.size()])
		t.ok(told.all(func(one: Array) -> bool: return one == [well.id, 5, core]), "+5 each time: %s" % str(told.slice(0, 2)))


func test_the_sum_is_what_was_gained(t: T) -> void:
	var sim := World.make(2, [], [&"dwarf", &"human"])
	sim.spawn_deposit(HERE)
	sim.spawn(&"dwarf_deepcore_extractor", 0, HERE)
	var before := sim.sides[0].ore
	var sum := 0
	for one: Array in _told(sim, 20):
		sum += one[1]
	t.near(sum, sim.sides[0].ore - before - 20 * Construction.BASE_INCOME, 6.0, "nothing made up")


func test_others_arent_told(t: T) -> void:
	var sim := World.make()
	sim.spawn_deposit(HERE)
	sim.spawn(&"human_extraction_refinery", 0, HERE)
	sim.spawn(&"human_vanguard", 1, HERE + Vector2(4, 0))
	t.eq(_told(sim, 3, 1), [], "not even when they see it")


func test_a_worker_brings_its_load(t: T) -> void:
	var sim := World.make()
	var hall := sim.spawn(&"human_command_nexus", 0, Vector2(18, 18))
	var worker := sim.spawn(&"human_worker", 0, Vector2(22, 18))
	sim.spawn_deposit(Vector2(28.5, 18.5))
	worker.carrying = 5.0
	worker.order = {type = &"gather", target = sim.structures.back().id}
	t.eq(_told(sim, 4).slice(0, 1), [[hall.id, 5, false]], "where it drops it")


func test_how_much_is_left_is_known_while_in_sight(t: T) -> void:
	var sim := World.make()
	var near := sim.spawn_deposit(HERE)
	var far := sim.spawn_deposit(Vector2(48.5, 80.5))
	sim.spawn(&"human_vanguard", 0, HERE + Vector2(4, 0))
	var host := MatchHost.new(sim)
	var state := ClientState.new(sim.map.size)
	host.outgoing.connect(func(to: int, channel: StringName, payload: Variant) -> void:
		if to == 0:
			state.apply(channel, payload))
	for i in 25:
		host.advance(Sim.DT)
	t.eq(state.entities[near.id].stock, 3000, "full")
	near.stock = 2990.0
	far.stock = 100.0
	for i in 25:
		host.advance(Sim.DT)
	t.eq(state.entities[near.id].stock, 2990, "a little less")
	t.eq(state.entities[far.id].stock, 3000, "as far as anyone knows")
	t.eq(state.entities[near.id].left, 3, "still looks full")
