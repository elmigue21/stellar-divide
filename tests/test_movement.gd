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


## How far each is from whoever is nearest to it, on average, and for the two that are closest.
func _spacing(group: Array[Entity]) -> Vector2:
	var sum := 0.0
	var least := INF
	for a in group:
		var nearest := INF
		for b in group:
			if a != b:
				nearest = minf(nearest, a.pos.distance_to(b.pos))
		sum += nearest / group.size()
		least = minf(least, nearest)
	return Vector2(sum, least)


func test_those_who_stand_leave_room_for_their_models(t: T) -> void:
	for pair: Array in [[&"human_vanguard", 1.2], [&"dwarf_siegebreaker", 1.35], [&"orc_stomper", 2.9]]:
		var sim := World.make()
		var group: Array[Entity] = []
		for i in 15:
			group.append(sim.spawn(pair[0], 0, Vector2(48 + 0.2 * (i % 5), 48 + 0.2 * (i / 5))))
		World.run(sim, 5.0)
		var spread := _spacing(group)
		t.ok(spread.y > pair[1], "%s: a heap comes apart, %.2f" % [pair[0], spread.y])
		var was := group.map(func(e: Entity) -> Vector2: return e.pos)
		World.run(sim, 1.0)
		for i in group.size():
			t.ok(group[i].pos.distance_to(was[i]) < 0.12, "%s stands still, %.2f" % [pair[0], group[i].pos.distance_to(was[i])])


func test_a_group_on_the_march_keeps_its_width(t: T) -> void:
	var sim := World.make()
	var group: Array[Entity] = []
	for i in 15:
		group.append(sim.spawn(&"human_vanguard", 0, Vector2(28 + 1.5 * (i % 5), 45 + 1.5 * (i / 5))))
	sim.issue(0, {type = &"move", units = World.ids(group), pos = Vector2(66, 48)})
	for i in 5:
		World.run(sim, 1.0)
		var spread := _spacing(group)
		t.ok(spread.x > 1.05, "after %d s they walk %.2f apart" % [i + 1, spread.x])
	World.run(sim, 9.0)
	t.ok(_spacing(group).y > 1.15, "and stop %.2f apart" % _spacing(group).y)


func test_shooters_do_not_shuffle_while_they_fire(t: T) -> void:
	var sim := World.make()
	var group: Array[Entity] = []
	for i in 12:
		group.append(sim.spawn(&"human_rifleman", 0, Vector2(40 + 0.7 * (i % 3), 44 + 0.7 * (i / 3))))
	var target := sim.spawn(&"orc_stomper", 1, Vector2(48, 45))
	target.hp = 1000000.0
	target.speed = 0.0
	sim.issue(0, {type = &"attack", units = World.ids(group), target = target.id})
	World.run(sim, 6.0)
	var walked := 0.0
	for i in 40:
		var was := group.map(func(e: Entity) -> Vector2: return e.pos)
		sim.step()
		for k in group.size():
			if sim.entities.has(group[k].id):
				walked += group[k].pos.distance_to(was[k]) / group.size()
	t.ok(walked < 0.15, "they hold their places, %.2f m in 2 s" % walked)
	t.ok(_spacing(group).x > 1.0, "%.2f apart" % _spacing(group).x)
