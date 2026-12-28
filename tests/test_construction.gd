extends RefCounted

const ACADEMY := &"human_war_academy"
const REFINERY := &"human_extraction_refinery"
const SPOT := Vector2(30.5, 30.5)


## Orders `count` fresh workers standing at the spot's edge to build there. Returns the site.
func _site(sim: Sim, def_id: StringName, count: int, spot := SPOT) -> Entity:
	var crew: Array[Entity] = []
	for i in count:
		crew.append(sim.spawn(&"human_worker", 0, spot + Vector2(-2.5 + i, 2.6)))
	sim.sides[0].minerals = 1000
	var refused := sim.issue(0, {type = &"build", units = World.ids(crew), def = def_id, pos = spot})
	if refused != "":
		print("refused: ", refused)
		return null
	return World.of(sim, 0, def_id)[-1]


func _seconds_to_finish(count: int) -> float:
	var sim := World.make()
	var site := _site(sim, ACADEMY, count)
	while not site.finished and sim.tick < 1000:
		sim.step()
	return sim.tick * Sim.DT


func test_build_time_scales(t: T) -> void:
	t.near(_seconds_to_finish(1), 25.0, 0.6, "one worker")
	t.near(_seconds_to_finish(3), 12.5, 0.6, "three workers")
	t.near(_seconds_to_finish(5), 8.33, 0.6, "five workers")
	t.near(_seconds_to_finish(6), 8.33, 0.6, "a sixth adds nothing")


func test_pauses_without_workers(t: T) -> void:
	var sim := World.make()
	var site := _site(sim, ACADEMY, 1)
	World.run(sim, 5.0)
	var crew := World.of(sim, 0, &"human_worker")[-1]
	sim.issue(0, {type = &"stop", units = [crew.id]})
	var at := site.progress
	t.ok(at > 0.15, "started")
	World.run(sim, 5.0)
	t.eq(site.progress, at, "paused")
	t.eq(sim.issue(0, {type = &"join", units = [crew.id], target = site.id}), "", "can resume")
	World.run(sim, 2.0)
	t.ok(site.progress > at, "resumed")


func test_site_health_grows(t: T) -> void:
	var sim := World.make()
	var site := _site(sim, ACADEMY, 5)
	t.near(site.hp, 80.0, 0.1, "starts at 10%")
	World.run(sim, 10.0)
	t.near(site.hp, 800.0, 0.5, "ends full")


func test_refusals(t: T) -> void:
	var sim := World.make()
	sim.spawn(&"human_vanguard", 0, SPOT + Vector2(6, 0))
	var crew := World.ids(World.of(sim, 0, &"human_worker"))
	var build := func(def_id: StringName, pos: Vector2) -> String:
		return sim.issue(0, {type = &"build", units = crew, def = def_id, pos = pos})
	var reasons: Dictionary[String, bool] = {}
	for reason: String in [
		build.call(&"human_nonsense", SPOT),
		build.call(&"human_mechanized_assembly_plant", SPOT),
		build.call(ACADEMY, sim.map.starts[0]),
		build.call(ACADEMY, Vector2(0.5, 0.5)),
		build.call(REFINERY, SPOT),
	]:
		t.ok(reason != "", "refused")
		reasons[reason] = true
	sim.sides[0].minerals = 149
	var poor: String = build.call(ACADEMY, SPOT)
	reasons[poor] = true
	t.eq(reasons.size(), 6, "each refusal says something different: %s" % str(reasons.keys()))
	t.eq(sim.sides[0].minerals, 149.0, "nothing was charged")
	sim.sides[0].minerals = 150
	t.eq(build.call(ACADEMY, SPOT), "", "exact money is enough")
	t.eq(sim.sides[0].minerals, 0.0, "charged once")


func test_army_cannot_build(t: T) -> void:
	var sim := World.make()
	var soldier := sim.spawn(&"human_vanguard", 0, SPOT)
	t.ok(sim.issue(0, {type = &"build", units = [soldier.id], def = ACADEMY, pos = SPOT}) != "", "refused")


func test_refinery_needs_deposit(t: T) -> void:
	var sim := World.make()
	sim.spawn_deposit(SPOT)
	var site := _site(sim, REFINERY, 1, SPOT + Vector2(0.6, 0.4))
	t.eq(site.pos, SPOT, "snaps onto the deposit")
	var crew := World.ids(World.of(sim, 0, &"human_worker"))
	t.ok(sim.issue(0, {type = &"build", units = crew, def = REFINERY, pos = SPOT}) != "", "taken")
	sim.spawn_deposit(Vector2(40.5, 40.5))
	t.ok(sim.issue(0, {type = &"build", units = crew, def = ACADEMY, pos = Vector2(41.5, 41.5)}) != "",
			"other buildings keep off deposits")


func _income(refineries: int) -> float:
	var sim := World.make()
	for i in refineries:
		var spot := Vector2(30.5 + 6 * i, 40.5)
		sim.spawn_deposit(spot)
		sim.spawn(REFINERY, 0, spot)
	var before := sim.sides[0].minerals
	World.run(sim, 10.0)
	return (sim.sides[0].minerals - before) / 10.0


func test_income(t: T) -> void:
	t.near(_income(0), 1.0, 0.01, "base")
	t.near(_income(1), 6.0, 0.01, "one refinery")
	t.near(_income(2), 12.0, 0.01, "two: 10 x 1.1 + 1")
	t.near(_income(6), 46.0, 0.01, "six: 30 x 1.5 + 1")
	t.near(_income(7), 53.5, 0.01, "seven: bonus stays at 50%")


func test_deposit_runs_out(t: T) -> void:
	var sim := World.make()
	var deposit := sim.spawn_deposit(SPOT)
	t.eq(deposit.stock, 3000.0, "starting stock")
	sim.spawn(REFINERY, 0, SPOT)
	World.run(sim, 10.0)
	t.near(deposit.stock, 2950.0, 0.01, "drains 5 per second")
	deposit.stock = 10.0
	var before := sim.sides[0].minerals
	World.run(sim, 10.0)
	t.eq(deposit.stock, 0.0, "empty, not negative")
	t.near(sim.sides[0].minerals - before, 20.0, 0.01, "10 left plus the base trickle")


func test_bonus_does_not_drain_faster(t: T) -> void:
	var sim := World.make()
	var first := sim.spawn_deposit(SPOT)
	sim.spawn_deposit(Vector2(40.5, 40.5))
	sim.spawn(REFINERY, 0, SPOT)
	sim.spawn(REFINERY, 0, Vector2(40.5, 40.5))
	World.run(sim, 10.0)
	t.near(first.stock, 2950.0, 0.01, "still 5 per second")


func test_cancel_refunds_three_quarters(t: T) -> void:
	var sim := World.make()
	var site := _site(sim, ACADEMY, 1)
	t.eq(sim.sides[0].minerals, 850.0, "paid")
	t.eq(sim.issue(0, {type = &"cancel", target = site.id}), "", "cancelled")
	t.eq(sim.sides[0].minerals, 962.5, "75% back")
	t.ok(sim.nav.is_free(Vector2i(29, 29), 3), "ground is free again")
	t.ok(sim.issue(1, {type = &"cancel", target = World.of(sim, 0, &"human_command_nexus")[0].id}) != "", "not theirs")
	t.ok(sim.issue(0, {type = &"cancel", target = World.of(sim, 0, &"human_command_nexus")[0].id}) != "",
			"a finished building can't be cancelled")


func test_units_pushed_off_footprint(t: T) -> void:
	var sim := World.make()
	var bystander := sim.spawn(&"human_vanguard", 0, SPOT)
	_site(sim, ACADEMY, 1)
	World.run(sim, 0.5)
	t.ok(sim.nav.is_walkable(bystander.pos), "stands outside")
	t.ok(bystander.pos.distance_to(SPOT) < 4.0, "but close by")


func test_emergency_town_hall(t: T) -> void:
	var sim := World.make()
	sim.sides[0].minerals = 500
	var order := {type = &"build", units = [], def = &"human_command_nexus", pos = Vector2(36, 36)}
	t.ok(sim.issue(0, order) != "", "refused while one stands")
	for e in World.of(sim, 0, &"human_command_nexus") + World.of(sim, 0, &"human_worker"):
		sim.remove(e.id)
	sim.spawn(ACADEMY, 0, SPOT)
	t.eq(sim.issue(0, order), "", "allowed when it is gone")
	t.eq(sim.sides[0].minerals, 100.0, "full price")
	sim.sides[0].minerals = 500
	order.pos = Vector2(36, 26)
	t.ok(sim.issue(0, order) != "", "only one on the way")
	World.run(sim, 59.0)
	t.ok(not World.of(sim, 0, &"human_command_nexus")[0].finished, "takes as long as one worker")
	World.run(sim, 1.5)
	t.ok(World.of(sim, 0, &"human_command_nexus")[0].finished, "arrives")
