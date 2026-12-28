extends RefCounted


func test_start_forces(t: T) -> void:
	var sim := World.make()
	for side in sim.sides:
		t.eq(World.of(sim, side.id, &"human_command_nexus").size(), 1, "town hall")
		t.eq(World.of(sim, side.id, &"human_worker").size(), 4, "workers")
		t.eq(side.minerals, 300.0, "minerals")


func test_move_arrives(t: T) -> void:
	var sim := World.make()
	var worker := World.of(sim, 0, &"human_worker")[0]
	var goal := worker.pos + (Vector2(48, 48) - sim.map.starts[0]).normalized() * 8.0
	worker.pos = sim.map.starts[0] + Vector2(4, 4)
	goal = worker.pos + Vector2(8, 0)
	t.eq(sim.issue(0, {type = &"move", units = [worker.id], pos = goal}), "", "accepted")
	World.run(sim, 1.0)
	t.ok(worker.pos.distance_to(goal) > 3.0, "takes time")
	World.run(sim, 1.5)
	t.ok(worker.pos.distance_to(goal) < 0.5, "arrived")


func test_group_does_not_stack(t: T) -> void:
	var sim := World.make()
	var group: Array[Entity] = []
	for i in 20:
		group.append(sim.spawn(&"human_vanguard", 0, Vector2(30 + i % 5, 30 + i / 5)))
	sim.issue(0, {type = &"move", units = World.ids(group), pos = Vector2(50, 50)})
	World.run(sim, 10.0)
	var closest := INF
	var farthest := 0.0
	for a in group:
		farthest = maxf(farthest, a.pos.distance_to(Vector2(50, 50)))
		for b in group:
			if a != b:
				closest = minf(closest, a.pos.distance_to(b.pos))
	t.ok(closest >= 0.6, "no pair overlaps, closest %.2f" % closest)
	t.ok(farthest < 6.0, "all arrived, farthest %.2f" % farthest)


func test_walks_around_buildings(t: T) -> void:
	var sim := World.make()
	for i in 5:
		sim.spawn(&"human_war_academy", 0, Vector2(40.5, 30.5 + 3 * i))
	var group: Array[Entity] = []
	for i in 10:
		group.append(sim.spawn(&"human_vanguard", 0, Vector2(32 + i % 2, 34 + i / 2)))
	sim.issue(0, {type = &"move", units = World.ids(group), pos = Vector2(50, 36)})
	for i in 300:
		sim.step()
		for e in group:
			if not sim.nav.is_walkable(e.pos):
				t.ok(false, "unit inside a building")
				return
	for e in group:
		t.ok(e.pos.distance_to(Vector2(50, 36)) < 5.0, "got around: %s" % e.pos)


func test_stop(t: T) -> void:
	var sim := World.make()
	var unit := sim.spawn(&"human_vanguard", 0, Vector2(40, 40))
	sim.issue(0, {type = &"move", units = [unit.id], pos = Vector2(60, 40)})
	World.run(sim, 1.0)
	sim.issue(0, {type = &"stop", units = [unit.id]})
	var at := unit.pos
	World.run(sim, 1.0)
	t.ok(unit.pos.distance_to(at) < 0.1, "stays put")
