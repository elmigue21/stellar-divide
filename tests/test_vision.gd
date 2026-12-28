extends RefCounted

const VANGUARD := &"human_vanguard"
const FAR := Vector2(50, 50)


func test_visible_then_explored(t: T) -> void:
	var sim := World.make()
	t.eq(sim.vision.level(0, FAR), 0, "unexplored")
	var scout := sim.spawn(VANGUARD, 0, FAR)
	World.run(sim, 0.3)
	t.eq(sim.vision.level(0, FAR), 2, "visible")
	t.eq(sim.vision.level(0, FAR + Vector2(10, 0)), 2, "10 m away too")
	t.eq(sim.vision.level(0, FAR + Vector2(15, 0)), 0, "15 m is too far")
	sim.remove(scout.id)
	World.run(sim, 0.3)
	t.eq(sim.vision.level(0, FAR), 1, "explored")
	t.ok(sim.is_explored(0, FAR) and not sim.is_visible(0, FAR), "same through the sim")


func test_allies_share_sight(t: T) -> void:
	var sim := World.make(3, [0, 1, 0])
	sim.spawn(VANGUARD, 2, FAR)
	World.run(sim, 0.3)
	t.ok(sim.is_visible(0, FAR), "ally sees for me")
	t.ok(not sim.is_visible(1, FAR), "enemy doesn't")


func test_can_see(t: T) -> void:
	var sim := World.make()
	var enemy := sim.spawn(VANGUARD, 1, FAR)
	t.ok(not sim.can_see(0, enemy), "hidden")
	t.ok(sim.can_see(1, enemy), "owner sees it")
	sim.spawn(VANGUARD, 0, FAR + Vector2(8, 0))
	World.run(sim, 0.3)
	t.ok(sim.can_see(0, enemy), "seen")


func test_unseen_ground_and_targets(t: T) -> void:
	var sim := World.make()
	sim.sides[0].minerals = 1000
	var crew := World.ids(World.of(sim, 0, &"human_worker"))
	var hidden := sim.spawn(VANGUARD, 1, FAR)
	t.ok(sim.issue(0, {type = &"build", units = crew, def = &"human_war_academy", pos = FAR}) != "", "can't build")
	t.ok(sim.issue(0, {type = &"flag", pos = FAR}) != "", "can't plant a flag")
	t.ok(sim.issue(0, {type = &"attack", units = crew, target = hidden.id}) != "", "can't target")
