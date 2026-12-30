extends RefCounted
## Hold, defend, patrol and guard, and building one thing after another.

const VANGUARD := &"human_vanguard"
const RIFLEMAN := &"human_rifleman"
const WORKER := &"human_worker"
const HERE := Vector2(45, 45)


## An enemy that stands still and lasts.
func _enemy(sim: Sim, pos: Vector2) -> Entity:
	var e := sim.spawn(VANGUARD, 1, pos)
	e.def = e.def.duplicate()
	e.def.erase("damage")
	e.max_hp = 100000.0
	e.hp = e.max_hp
	return e


func test_hold_never_chases(t: T) -> void:
	var sim := World.make()
	var mine := sim.spawn(VANGUARD, 0, HERE)
	var enemy := _enemy(sim, HERE + Vector2(5, 0))
	t.eq(sim.issue(0, {type = &"hold", units = [mine.id]}), "", "accepted")
	World.run(sim, 3.0)
	t.ok(mine.pos.distance_to(HERE) < 0.1, "stays though an enemy is near")
	Combat.hit(sim, enemy_with_gun(sim), mine)
	World.run(sim, 2.0)
	t.ok(mine.pos.distance_to(HERE) < 0.1, "stays though it is shot at")
	enemy.pos = HERE + Vector2(1.2, 0)
	World.run(sim, 3.0)
	t.ok(enemy.hp < enemy.max_hp, "hits what comes within reach")
	t.eq(mine.order.get("type"), &"hold", "keeps holding")


func enemy_with_gun(sim: Sim) -> Entity:
	return sim.spawn(RIFLEMAN, 1, HERE + Vector2(9, 0))


func test_defend_goes_there_fights_and_returns(t: T) -> void:
	var sim := World.make()
	var mine := sim.spawn(VANGUARD, 0, HERE - Vector2(8, 0))
	t.eq(sim.issue(0, {type = &"defend", units = [mine.id], pos = HERE}), "", "accepted")
	World.run(sim, 6.0)
	t.ok(mine.pos.distance_to(HERE) < 1.0, "went there")
	t.eq(mine.order.get("type"), &"defend", "keeps defending")
	var enemy := _enemy(sim, HERE + Vector2(6, 0))
	World.run(sim, 4.0)
	t.ok(enemy.hp < enemy.max_hp, "goes for an enemy near the spot")
	enemy.pos = HERE + Vector2(Combat.ZONE + 6.0, 0)
	World.run(sim, 8.0)
	t.ok(mine.pos.distance_to(HERE) < 2.0, "comes back instead of following it away")


func test_patrol_goes_back_and_forth(t: T) -> void:
	var sim := World.make()
	var mine := sim.spawn(VANGUARD, 0, HERE)
	var far := HERE + Vector2(8, 0)
	t.eq(sim.issue(0, {type = &"patrol", units = [mine.id], pos = far}), "", "accepted")
	var ends: Array[int] = []
	for i in 400:
		sim.step()
		var at := 1 if mine.pos.distance_to(far) < 1.0 else 0 if mine.pos.distance_to(HERE) < 1.0 else -1
		if at >= 0 and (ends.is_empty() or ends[-1] != at):
			ends.append(at)
	t.ok(ends.size() >= 4 and ends.slice(0, 4) == [0, 1, 0, 1], "both ends in turn: %s" % [ends])
	var enemy := _enemy(sim, HERE + Vector2(4, 3))
	World.run(sim, 6.0)
	t.ok(enemy.hp < enemy.max_hp, "fights on the way")
	sim.remove(enemy.id)
	World.run(sim, 1.0)
	t.ok(not mine.path.is_empty(), "then walks on")


func test_patrol_to_where_it_stands_ends(t: T) -> void:
	var sim := World.make()
	var mine := sim.spawn(VANGUARD, 0, HERE)
	sim.issue(0, {type = &"patrol", units = [mine.id], pos = HERE})
	World.run(sim, 1.0)
	t.ok(mine.order.is_empty(), "there is nowhere to go back and forth to")


func test_guard_follows_and_protects(t: T) -> void:
	var sim := World.make()
	var ward := sim.spawn(WORKER, 0, HERE)
	var mine := sim.spawn(VANGUARD, 0, HERE - Vector2(3, 0))
	t.eq(sim.issue(0, {type = &"guard", units = [mine.id, ward.id], target = ward.id}), "", "accepted")
	t.ok(ward.order.is_empty(), "nobody guards themselves")
	sim.issue(0, {type = &"move", units = [ward.id], pos = HERE + Vector2(15, 0)})
	World.run(sim, 10.0)
	t.ok(mine.gap_to(ward) < 4.0, "keeps up with it")
	var enemy := _enemy(sim, ward.pos + Vector2(4, 0))
	World.run(sim, 4.0)
	t.ok(enemy.hp < enemy.max_hp, "fights whoever comes near it")
	enemy.pos = ward.pos + Vector2(Combat.ZONE + 6.0, 0)
	World.run(sim, 6.0)
	t.ok(mine.gap_to(ward) < 4.0, "comes back to it")
	sim.remove(ward.id)
	World.run(sim, 0.5)
	t.ok(mine.order.is_empty(), "free once it is gone")


func test_guard_a_building(t: T) -> void:
	var sim := World.make()
	var hall := World.of(sim, 0, &"human_command_nexus")[0]
	var mine := sim.spawn(VANGUARD, 0, hall.pos + Vector2(15, 0))
	t.eq(sim.issue(0, {type = &"guard", units = [mine.id], target = hall.id}), "", "accepted")
	World.run(sim, 10.0)
	t.ok(mine.gap_to(hall) < 4.0, "stands beside it")


func test_refusals(t: T) -> void:
	var sim := World.make()
	var mine := sim.spawn(VANGUARD, 0, HERE)
	var enemy := _enemy(sim, HERE + Vector2(30, 30))
	var worker := World.of(sim, 0, WORKER)[0]
	var deposit := sim.spawn_deposit(Vector2(70, 40))
	t.ok(sim.issue(0, {type = &"guard", units = [mine.id], target = enemy.id}) != "", "an enemy can't be guarded")
	t.ok(sim.issue(0, {type = &"guard", units = [mine.id], target = 99999}) != "", "nor someone who isn't there")
	t.eq(sim.issue(0, {type = &"guard", units = [mine.id], target = enemy.id}),
			sim.issue(0, {type = &"guard", units = [mine.id], target = 99999}), "the answer gives nothing away")
	t.ok(sim.issue(0, {type = &"guard", units = [mine.id], target = deposit.id}) != "", "nor a deposit")
	t.ok(sim.issue(0, {type = &"guard", units = [mine.id], target = mine.id}) != "", "nor itself")
	for type: StringName in [&"defend", &"patrol"]:
		t.ok(sim.issue(0, {type = type, units = [mine.id]}) != "", "%s needs a spot" % type)
		t.ok(sim.issue(0, {type = type, units = [worker.id], pos = HERE}) != "", "workers don't %s" % type)
	t.ok(sim.issue(0, {type = &"hold", units = [enemy.id]}) != "", "not your unit")
	t.ok(mine.order.is_empty(), "nothing was ordered")


func test_queued_building(t: T) -> void:
	for race: StringName in [&"human", &"elf", &"dwarf"]:
		var sim := World.make(2, [], [race, &"human"])
		sim.sides[0].minerals = 100000
		var worker := World.of(sim, 0, StringName("%s_worker" % race))[0]
		var def_id := sim.defs.building_for(race, "town_hall")
		var spots := [Vector2(26, 16), Vector2(16, 26)]
		for i in 2:
			t.eq(sim.issue(0, {type = &"build", units = [worker.id], def = def_id, pos = spots[i], queued = true}), "", "%s placed" % race)
		var sites := World.of(sim, 0, def_id).filter(func(e: Entity) -> bool: return not e.finished)
		t.eq(sites.size(), 2, "%s: two sites" % race)
		t.eq(worker.order.get("target"), sites[0].id, "%s: starts with the first" % race)
		sites[0].progress = 0.999
		World.run(sim, 12.0)
		t.ok(sites[0].finished or sites[0].self_building, "%s: the first gets built" % race)
		t.ok(sites[1].progress > 0.0, "%s: then it goes on to the second" % race)


func test_queued_building_forgets_cancelled_sites(t: T) -> void:
	var sim := World.make()
	sim.sides[0].minerals = 100000
	var worker := World.of(sim, 0, WORKER)[0]
	var def_id := &"human_command_nexus"
	for pos: Vector2 in [Vector2(26, 16), Vector2(16, 26), Vector2(26, 26)]:
		sim.issue(0, {type = &"build", units = [worker.id], def = def_id, pos = pos, queued = true})
	var sites := World.of(sim, 0, def_id).filter(func(e: Entity) -> bool: return not e.finished)
	sim.issue(0, {type = &"cancel", target = sites[1].id})
	sim.issue(0, {type = &"cancel", target = sites[0].id})
	World.run(sim, 1.0)
	t.eq(worker.order.get("target"), sites[2].id, "goes on to the one that is left")
