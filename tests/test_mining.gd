extends RefCounted

const SPOT := Vector2(24.5, 16.5)


func _worker(sim: Sim, race := "human") -> Entity:
	return World.of(sim, 0, StringName("%s_worker" % race))[0]


func test_workers_carry_minerals_home(t: T) -> void:
	for race: StringName in [&"human", &"elf", &"dwarf"]:
		var sim := World.make(2, [], [race, &"human"])
		var deposit := sim.spawn_deposit(SPOT)
		var worker := _worker(sim, race)
		t.eq(sim.issue(0, {type = &"gather", units = [worker.id], target = deposit.id}), "", "%s can mine" % race)
		var loaded := false
		var worked := false
		for i in 500:
			sim.step()
			loaded = loaded or worker.carrying > 0.0
			worked = worked or worker.working
		t.ok(worked and loaded, "%s digs, then carries" % race)
		var trips := (deposit.stock - 3000.0) / -Mining.LOAD
		t.ok(trips >= 2.0, "%s keeps going, %.0f loads in 25 s" % [race, trips])
		t.near(sim.sides[0].minerals, 300.0 + 25.0 + 3000.0 - deposit.stock - worker.carrying, 0.01, "%s: all of it arrives" % race)


func test_who_and_what_can_be_mined(t: T) -> void:
	var sim := World.make()
	var deposit := sim.spawn_deposit(SPOT)
	var soldier := sim.spawn(&"human_vanguard", 0, Vector2(20, 24))
	t.ok(sim.issue(0, {type = &"gather", units = [soldier.id], target = deposit.id}) != "", "soldiers don't mine")
	t.ok(sim.issue(0, {type = &"gather", units = [_worker(sim).id], target = soldier.id}) != "", "only deposits")
	t.ok(sim.issue(0, {type = &"gather", units = [_worker(sim).id]}) != "", "needs a target")
	t.ok(sim.issue(1, {type = &"gather", units = [_worker(sim).id], target = deposit.id}) != "", "not someone else's worker")
	sim.spawn(&"human_extraction_refinery", 1, SPOT)
	t.ok(sim.issue(0, {type = &"gather", units = [_worker(sim).id], target = deposit.id}) != "", "an enemy refinery claims it")


func test_empty_deposits(t: T) -> void:
	var sim := World.make()
	var first := sim.spawn_deposit(SPOT)
	var second := sim.spawn_deposit(Vector2(24.5, 24.5))
	first.stock = 3.0
	var worker := _worker(sim)
	sim.issue(0, {type = &"gather", units = [worker.id], target = first.id})
	World.run(sim, 30.0)
	t.eq(first.stock, 0.0, "takes the last bit")
	t.ok(second.stock < 3000.0, "then moves on to the next one nearby")
	second.stock = 0.0
	World.run(sim, 15.0)
	t.ok(worker.order.is_empty(), "stops when nothing is left")
	t.eq(worker.carrying, 0.0, "after bringing home the last load")


func test_other_orders_interrupt(t: T) -> void:
	var sim := World.make()
	var deposit := sim.spawn_deposit(SPOT)
	var worker := _worker(sim)
	sim.issue(0, {type = &"gather", units = [worker.id], target = deposit.id})
	World.run(sim, 1.0)
	sim.issue(0, {type = &"stop", units = [worker.id]})
	World.run(sim, 10.0)
	t.eq(deposit.stock, 3000.0, "stop means stop")
	sim.issue(0, {type = &"gather", units = [worker.id], target = deposit.id})
	World.run(sim, 0.5)
	sim.sides[0].minerals = 1000
	t.eq(sim.issue(0, {type = &"build", units = [worker.id], def = &"human_war_academy", pos = Vector2(26.5, 26.5)}), "", "can be called away")
	World.run(sim, 40.0)
	t.eq(worker.order.get("type"), &"gather", "goes back to mining after building")


func test_new_workers_start_mining(t: T) -> void:
	var sim := World.make()
	var deposit := sim.spawn_deposit(SPOT)
	var hall := World.of(sim, 0, &"human_command_nexus")[0]
	sim.issue(0, {type = &"train", target = hall.id, def = &"human_worker"})
	World.run(sim, 11.0)
	var fresh: Entity = World.of(sim, 0, &"human_worker")[-1]
	t.eq(fresh.order.get("target"), deposit.id, "trained workers mine nearby")
	sim.issue(0, {type = &"rally", units = [hall.id], pos = Vector2(40, 40)})
	sim.issue(0, {type = &"train", target = hall.id, def = &"human_worker"})
	World.run(sim, 11.0)
	t.eq(World.of(sim, 0, &"human_worker")[-1].order.get("type"), &"move", "unless sent elsewhere")
	sim.issue(0, {type = &"rally", units = [hall.id], pos = SPOT})
	sim.issue(0, {type = &"train", target = hall.id, def = &"human_worker"})
	World.run(sim, 11.0)
	t.eq(World.of(sim, 0, &"human_worker")[-1].order.get("type"), &"gather", "a rally point on a deposit means mine it")


func test_match_starts_mining(t: T) -> void:
	var sides: Array[Side] = [Side.make(0, 0, &"human", "A"), Side.make(1, 1, &"orc", "B")]
	var sim := Sim.new(Defs.load_all(), MapGen.generate(3, 2), sides)
	World.run(sim, 20.0)
	t.ok(sim.sides[0].minerals > 330.0, "the first workers mine at once, %d" % sim.sides[0].minerals)
	t.near(sim.sides[1].minerals, 300.0 + 20.0 * (1.0 + Construction.ORC_SALVAGE), 0.01, "orcs, without workers, salvage instead")


func test_no_town_hall(t: T) -> void:
	var sim := World.make()
	var deposit := sim.spawn_deposit(SPOT)
	sim.spawn(&"human_war_academy", 0, Vector2(30.5, 30.5))
	var worker := _worker(sim)
	worker.carrying = 5.0
	sim.remove(World.of(sim, 0, &"human_command_nexus")[0].id)
	sim.issue(0, {type = &"gather", units = [worker.id], target = deposit.id})
	World.run(sim, 5.0)
	t.eq(worker.carrying, 5.0, "holds on to its load")
	sim.spawn(&"human_command_nexus", 0, Vector2(16, 28))
	World.run(sim, 6.0)
	t.ok(deposit.stock < 3000.0 or worker.carrying == 0.0, "and delivers once there is a new hall")


func test_screen_is_told(t: T) -> void:
	var sim := World.make()
	var worker := _worker(sim)
	worker.carrying = 5.0
	worker.working = true
	var seen: Dictionary = Snapshot.decode(Snapshot.encode(1, [worker] as Array[Entity], 96)[0], 96).entries[0]
	t.ok(seen.carrying and seen.working, "carrying and working are sent")
	worker.carrying = 0.0
	worker.working = false
	seen = Snapshot.decode(Snapshot.encode(1, [worker] as Array[Entity], 96)[0], 96).entries[0]
	t.ok(not seen.carrying and not seen.working, "and so is their end")
