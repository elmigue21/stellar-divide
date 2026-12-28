extends RefCounted
## Situations from the stage 1 review: walled-in targets, short moves, being shot from afar, losing sight.

const POCKET := Vector2(60.5, 30.5)
const RIFLE := &"human_rifleman"
const VANGUARD := &"human_vanguard"
const BARRACKS := &"human_war_academy"


## An enemy rifleman with buildings all around it, and attackers next to them.
func _walled_in(attackers: int) -> Array:
	var sim := World.make(2)
	for x in 3:
		for y in 3:
			if x != 1 or y != 1:
				sim.spawn(BARRACKS, 1, POCKET + Vector2(x - 1, y - 1) * 3.0)
	var inside := sim.spawn(RIFLE, 1, POCKET)
	inside.max_hp = 100000.0
	inside.hp = inside.max_hp
	var squad: Array[Entity] = []
	for i in attackers:
		squad.append(sim.spawn(VANGUARD, 0, Vector2(52 - i / 8, 27 + i % 8)))
		squad[i].hp = 100000.0
	return [sim, inside, squad]


func test_unreachable_target_freezes_nobody(t: T) -> void:
	for type: StringName in [&"attack", &"attack_move"]:
		var made := _walled_in(24)
		var sim: Sim = made[0]
		sim.issue(0, {type = type, units = World.ids(made[2]), target = made[1].id, pos = POCKET})
		World.run(sim, 4.0)
		var walker := sim.spawn(RIFLE, 1, Vector2(80, 80))
		sim.issue(1, {type = &"move", units = [walker.id], pos = Vector2(80, 70)})
		World.run(sim, 4.0)
		t.ok(walker.pos.distance_to(Vector2(80, 70)) < 0.5, "%s: others still move" % type)


func test_path_requests_take_turns(t: T) -> void:
	var sim := World.make(2)
	for i in 30:
		sim.spawn(VANGUARD, 0, Vector2(30 + i % 6, 30 + i / 6))
	var last := sim.spawn(RIFLE, 1, Vector2(80, 80))
	for i in 5:
		for e in sim.units:
			if e.side == 0:
				Movement.send(e, Vector2(50, 50))
		if i == 0:
			Movement.send(last, Vector2(80, 70))
		Movement.step(sim)
	t.ok(not last.needs_path, "served although earlier units keep asking")


func test_attackers_break_the_wall(t: T) -> void:
	var made := _walled_in(12)
	var sim: Sim = made[0]
	sim.issue(0, {type = &"attack_move", units = World.ids(made[2]), pos = POCKET})
	World.run(sim, 15.0)
	var walls := World.of(sim, 1, BARRACKS)
	t.ok(walls.size() < 8 or walls.any(func(e: Entity) -> bool: return e.hp < e.max_hp), "the wall is attacked")


func test_short_moves_always_arrive(t: T) -> void:
	for distance: float in [1.5, 2.5, 2.9, 3.5]:
		var missed := 0
		for phase in 20:
			var sim := World.make(2)
			for i in phase:
				sim.step()
			var e := sim.spawn(VANGUARD, 0, Vector2(50, 50))
			sim.issue(0, {type = &"move", units = [e.id], pos = Vector2(50 + distance, 50)})
			World.run(sim, 2.0)
			if e.pos.distance_to(Vector2(50 + distance, 50)) > 0.2:
				missed += 1
		t.eq(missed, 0, "%.1f m moves that stop early" % distance)


func test_idle_units_answer_fire(t: T) -> void:
	var sim := World.make(2)
	var squad: Array[Entity] = []
	for i in 5:
		squad.append(sim.spawn(VANGUARD, 0, Vector2(50, 48 + i)))
	var away := sim.spawn(VANGUARD, 0, Vector2(50, 65))
	var worker := sim.spawn(&"human_worker", 0, Vector2(49, 50))
	var turret := sim.spawn(&"human_bastion_turret", 1, Vector2(61, 50))
	World.run(sim, 6.0)
	t.ok(turret.hp < turret.max_hp, "they go for the turret")
	t.ok(squad.filter(func(e: Entity) -> bool: return e.target_id == turret.id).size() >= 3, "together")
	t.ok(away.pos.distance_to(Vector2(50, 65)) < 0.5, "not the ones far off")
	t.ok(worker.pos.distance_to(Vector2(49, 50)) < 1.5, "nor workers")


func test_moving_units_keep_moving_under_fire(t: T) -> void:
	var sim := World.make(2)
	var runner := sim.spawn(&"human_juggernaut", 0, Vector2(50, 50))
	sim.spawn(&"human_bastion_turret", 1, Vector2(60, 50))
	sim.issue(0, {type = &"move", units = [runner.id], pos = Vector2(40, 50)})
	World.run(sim, 5.0)
	t.ok(runner.pos.distance_to(Vector2(40, 50)) < 0.5, "a move order comes first")


func _far_attack(gone: bool) -> Array:
	var sim := World.make(2)
	var target := sim.spawn(BARRACKS, 1, Vector2(60.5, 50.5))
	var scout := sim.spawn(RIFLE, 0, Vector2(52, 50))
	scout.def = scout.def.duplicate()
	scout.def.damage = 0
	var squad: Array[Entity] = []
	for i in 6:
		squad.append(sim.spawn(VANGUARD, 0, Vector2(20, 48 + i)))
	World.run(sim, 0.3)
	var refused := sim.issue(0, {type = &"attack", units = World.ids(squad), target = target.id, pos = target.pos})
	World.run(sim, 1.0)
	sim.remove(scout.id)
	World.run(sim, 0.5)
	if gone:
		sim.remove(target.id)
	return [sim, target, squad, refused]


func test_attack_goes_on_without_sight(t: T) -> void:
	var made := _far_attack(false)
	t.eq(made[3], "", "accepted")
	World.run(made[0], 14.0)
	t.ok(made[1].hp < made[1].max_hp, "reached and attacked")


func test_destroyed_target_is_not_given_away(t: T) -> void:
	var made := _far_attack(true)
	var squad: Array[Entity] = made[2]
	World.run(made[0], 3.0)
	t.ok(squad.all(func(e: Entity) -> bool: return e.order.get("type") == &"attack"), "still on the way")
	World.run(made[0], 12.0)
	t.ok(squad.all(func(e: Entity) -> bool: return e.order.is_empty()), "stop once they see the empty ground")
	t.ok(squad[0].pos.x > 40.0, "after walking there")


func test_attacking_something_remembered(t: T) -> void:
	var sim := World.make(2)
	var target := sim.spawn(BARRACKS, 1, Vector2(50.5, 50.5))
	var e := sim.spawn(VANGUARD, 0, Vector2(25, 50))
	World.run(sim, 0.3)
	t.eq(sim.issue(0, {type = &"attack", units = [e.id], target = target.id, pos = target.pos}), "", "accepted unseen")
	t.eq(sim.issue(0, {type = &"attack", units = [e.id], target = 99999, pos = target.pos}), "",
			"same answer for something that no longer exists")
	t.ok(sim.issue(0, {type = &"attack", units = [e.id], target = target.id}) != "", "needs a spot")
	sim.issue(0, {type = &"attack", units = [e.id], target = target.id, pos = target.pos})
	World.run(sim, 10.0)
	t.ok(target.hp < target.max_hp, "attacked")
