extends RefCounted


func test_dummies_take_a_beating(t: T) -> void:
	var sim := World.make()
	t.ok(sim.issue(0, {type = &"dummy", pos = Vector2(40, 40)}) != "", "not while others are playing")
	sim.practice = true
	t.eq(sim.issue(0, {type = &"dummy", pos = Vector2(40, 40)}), "", "fine alone")
	var dummy: Entity = sim.specials[-1]
	var soldier := sim.spawn(&"human_vanguard", 0, Vector2(37, 40))
	World.run(sim, 3.0)
	t.eq(dummy.hp, dummy.max_hp, "nobody attacks it unasked")
	t.eq(sim.issue(0, {type = &"attack", units = [soldier.id], target = dummy.id}), "", "can be attacked")
	World.run(sim, 5.0)
	t.ok(dummy.hp < dummy.max_hp, "takes damage")
	World.run(sim, 100.0)
	t.ok(sim.entities.has(dummy.id) and dummy.hp >= 1.0, "never falls")
	t.eq(soldier.target_id, dummy.id, "so the attack goes on")
	sim.issue(0, {type = &"stop", units = [soldier.id]})
	World.run(sim, 3.0)
	t.eq(dummy.hp, dummy.max_hp, "recovers when left alone")


func test_dummy_limit(t: T) -> void:
	var sim := World.make()
	sim.practice = true
	for i in 7:
		sim.issue(0, {type = &"dummy", pos = Vector2(40 + i, 40)})
	t.eq(sim.specials.size(), 5, "the oldest ones make room")
	t.eq(sim.specials[0].pos.x, 42.0, "oldest first")
	t.ok(sim.issue(0, {type = &"dummy"}) != "", "needs a spot")


func test_only_when_alone(t: T) -> void:
	var sim := World.make()
	var host := MatchHost.new(sim)
	t.ok(host.submit(0, {type = &"dummy", pos = Vector2(40, 40)}) != "", "two people: no")
	host.take_over(1)
	t.eq(host.submit(0, {type = &"dummy", pos = Vector2(40, 40)}), "", "one person and a computer: yes")
