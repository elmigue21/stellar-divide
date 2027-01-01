extends RefCounted

const CANNON := &"dwarf_stonebreaker_cannon"
const WALKER := &"dwarf_stonebreaker_cannon_mobile"
const SPOT := Vector2(30, 30)


func _dwarves() -> Sim:
	var sim := World.make(2, [], [&"dwarf", &"human"])
	sim.sides[0].ore = 5000
	return sim


func test_building(t: T) -> void:
	var sim := _dwarves()
	var crew: Array[Entity] = []
	for i in 3:
		crew.append(sim.spawn(&"dwarf_worker", 0, Vector2(28 + i, 32.6)))
	var before := sim.sides[0].ore
	t.eq(sim.issue(0, {type = &"build", units = World.ids(crew), def = &"dwarf_runebound_hall", pos = Vector2(30.5, 30.5)}), "", "accepted")
	t.eq(sim.sides[0].ore, before - 180, "20% dearer")
	var hall := World.of(sim, 0, &"dwarf_runebound_hall")[0]
	World.run(sim, 12.0)
	t.ok(not hall.finished, "extra workers don't help")
	World.run(sim, 1.2)
	t.ok(hall.finished, "half the usual 25 s")


func test_workers_stand_back_to_haul(t: T) -> void:
	var sim := _dwarves()
	var close := sim.spawn(&"dwarf_worker", 0, Vector2(30, 32.6))
	var coming := sim.spawn(&"dwarf_worker", 0, Vector2(42, 30))
	sim.issue(0, {type = &"build", units = [close.id, coming.id], def = &"dwarf_runebound_hall", pos = Vector2(30.5, 30.5)})
	World.run(sim, 5.0)
	var hall := World.of(sim, 0, &"dwarf_runebound_hall")[0]
	for worker: Entity in [close, coming]:
		t.ok(worker.working, "hauling")
		t.ok(worker.gap_to(hall) > 1.8 and worker.gap_to(hall) <= Construction.HAUL_REACH, "with room for a rope: %.1f m" % worker.gap_to(hall))


func test_worker_must_stay(t: T) -> void:
	var sim := _dwarves()
	var worker := sim.spawn(&"dwarf_worker", 0, Vector2(30, 32.6))
	sim.issue(0, {type = &"build", units = [worker.id], def = &"dwarf_runebound_hall", pos = Vector2(30.5, 30.5)})
	World.run(sim, 3.0)
	sim.issue(0, {type = &"stop", units = [worker.id]})
	var hall := World.of(sim, 0, &"dwarf_runebound_hall")[0]
	var at := hall.progress
	World.run(sim, 2.0)
	t.eq(hall.progress, at, "paused")


func test_devour(t: T) -> void:
	var sim := _dwarves()
	for x: float in [40.5, 50.5]:
		sim.spawn_deposit(Vector2(x, 40.5))
		sim.spawn(&"dwarf_deepcore_extractor", 0, Vector2(x, 40.5))
	var before := sim.sides[0].ore
	World.run(sim, 10.0)
	t.near(sim.sides[0].ore - before, 135.0, 0.05, "2 x 6.25 + 1 per second, no human bonus")


func test_detach_walk_and_anchor(t: T) -> void:
	var sim := _dwarves()
	var tower := sim.spawn(CANNON, 0, SPOT)
	tower.hp = 300.0
	t.ok(sim.issue(0, {type = &"move", units = [tower.id], pos = Vector2(40, 30)}) != "", "a planted tower can't walk")
	t.eq(sim.issue(0, {type = &"detach", units = [tower.id]}), "", "starts detaching")
	World.run(sim, 2.8)
	t.eq(tower.def_id, CANNON, "takes 3 s")
	World.run(sim, 0.4)
	t.eq(tower.def_id, WALKER, "now it is a walker")
	t.eq(tower.hp, 300.0, "same health")
	t.eq(sim.sides[0].population(sim), 3, "uses 3 population")
	t.ok(sim.nav.is_free(Vector2i(29, 29), 2), "its ground is free")
	t.eq(sim.issue(0, {type = &"move", units = [tower.id], pos = Vector2(40, 30)}), "", "walks")
	World.run(sim, 5.0)
	t.ok(tower.pos.distance_to(Vector2(40, 30)) < 0.5, "arrives")
	t.eq(sim.issue(0, {type = &"anchor", units = [tower.id]}), "", "starts anchoring")
	World.run(sim, 3.2)
	t.eq(tower.def_id, CANNON, "a tower again")
	t.ok(not sim.nav.is_walkable(tower.pos), "blocks the ground")
	t.eq(sim.sides[0].population(sim), 0, "population is freed")


func test_mobile_damage(t: T) -> void:
	var sim := _dwarves()
	var walker := sim.spawn(WALKER, 0, SPOT)
	var target := sim.spawn(&"human_vanguard", 1, Vector2(60, 60))
	t.near(Combat.damage(sim, walker, target), 17.5, 0.001, "30% less on the move")
	sim.sides[0].upgrades[&"dwarf_mobile_damage"] = true
	t.near(Combat.damage(sim, walker, target), 25.0, 0.001, "full after the upgrade")


func test_detach_refusals(t: T) -> void:
	var sim := _dwarves()
	var tower := sim.spawn(CANNON, 0, SPOT)
	var hall := World.of(sim, 0, &"dwarf_worldforge_citadel")[0]
	t.ok(sim.issue(0, {type = &"detach", units = [hall.id]}) != "", "only towers")
	t.ok(sim.issue(1, {type = &"detach", units = [tower.id]}) != "", "not someone else's")
	for i in 58:
		sim.spawn(&"dwarf_ironguard", 0, Vector2(50 + i % 8, 50 + i / 8))
	t.ok(sim.issue(0, {type = &"detach", units = [tower.id]}) != "", "no room under the cap")
	for e in World.of(sim, 0, &"dwarf_ironguard"):
		sim.remove(e.id)
	sim.remove(hall.id)
	sim.sides[0].helps[&"money"] = true  # Room for troops without a hall.
	t.ok(sim.issue(0, {type = &"detach", units = [tower.id]}) != "", "never the last building")
	var second := sim.spawn(CANNON, 0, Vector2(36, 30))
	t.eq(sim.issue(0, {type = &"detach", units = [tower.id, second.id]}), "", "one of the last two may go")
	World.run(sim, 3.5)
	t.eq(World.of(sim, 0, CANNON).size(), 1, "the other stays")
	t.ok(sim.sides[0].alive, "still in the match")


func test_cannot_anchor_without_room(t: T) -> void:
	var sim := _dwarves()
	for y in 4:
		for x in 4:
			if not (x in [1, 2] and y in [1, 2]):
				sim.spawn(CANNON, 0, Vector2(29 + x * 2, 29 + y * 2))
	var walker := sim.spawn(WALKER, 0, Vector2(32, 32))
	t.eq(sim.issue(0, {type = &"anchor", units = [walker.id]}), "", "fits in a 4 m yard")
	sim.nav.set_rect(Vector2i(30, 30), 4, true)
	World.run(sim, 3.5)
	t.eq(walker.def_id, WALKER, "gives up if the spot was taken meanwhile")
	t.ok(sim.issue(0, {type = &"anchor", units = [walker.id]}) != "", "and is refused with no room")


func test_iron_golem(t: T) -> void:
	var sim := _dwarves()
	var golem := sim.spawn(&"dwarf_iron_golem", 0, SPOT)
	var enemy := sim.spawn(&"human_vanguard", 1, Vector2(60, 60))
	var before := Combat.damage(sim, enemy, golem)
	t.eq(sim.issue(0, {type = &"anchor", units = [golem.id]}), "", "anchors")
	t.near(Combat.damage(sim, enemy, golem), before, 0.001, "not before 3 s are up")
	World.run(sim, 3.2)
	t.near(Combat.damage(sim, enemy, golem), before / 2, 0.001, "half damage")
	t.ok(sim.issue(0, {type = &"move", units = [golem.id], pos = Vector2(40, 30)}) != "", "can't move")
	t.eq(sim.issue(0, {type = &"detach", units = [golem.id]}), "", "lets go")
	World.run(sim, 3.2)
	t.eq(sim.issue(0, {type = &"move", units = [golem.id], pos = Vector2(40, 30)}), "", "moves again")


func test_busy_while_changing(t: T) -> void:
	var sim := _dwarves()
	var tower := sim.spawn(CANNON, 0, SPOT)
	var target := sim.spawn(&"human_worker", 1, SPOT + Vector2(6, 0))
	sim.issue(0, {type = &"detach", units = [tower.id]})
	World.run(sim, 2.5)
	t.eq(target.hp, 60.0, "doesn't shoot while detaching")
	t.ok(sim.issue(0, {type = &"detach", units = [tower.id]}) != "", "one change at a time")


func test_the_paladin_and_the_golem_fight_up_close(t: T) -> void:
	for id: StringName in [&"human_paladin", &"dwarf_iron_golem"]:
		var sim := World.make(2, [], [Defs.load_all().unit(id).race, &"human"])
		var giant := sim.spawn(id, 0, Vector2(40, 40))
		var enemy := sim.spawn(&"human_bastion_turret", 1, Vector2(48, 40))
		sim.issue(0, {type = &"attack", units = [giant.id], target = enemy.id})
		World.run(sim, 1.0)
		t.eq(enemy.hp, enemy.max_hp, "%s can't reach from afar" % id)
		World.run(sim, 5.0)
		t.ok(giant.gap_to(enemy) <= 1.2, "%s walks up, %.1f m away" % [id, giant.gap_to(enemy)])
		t.ok(enemy.hp < enemy.max_hp, "%s then hits it" % id)


func test_heavy_dwarves_need_little_more_room_than_the_rest(t: T) -> void:
	var defs := Defs.load_all()
	for id: StringName in [&"dwarf_bulwark", &"dwarf_siegebreaker", &"dwarf_runewarden"]:
		t.near(Entity.radius_of(defs.unit(id)), 0.45, 0.001, id)
	t.near(Entity.radius_of(defs.unit(&"human_aegis")), Entity.RADIUS.heavy, 0.001, "others go by their class")
