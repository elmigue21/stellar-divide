extends RefCounted


func test_rejects_bad_orders(t: T) -> void:
	var sim := World.make()
	var mine := World.of(sim, 0, &"human_worker")[0]
	var theirs := World.of(sim, 1, &"human_worker")[0]
	var dead := sim.spawn(&"human_vanguard", 0, Vector2(40, 40))
	sim.remove(dead.id)
	var here := Vector2(40, 40)
	var bad: Dictionary[String, Dictionary] = {
		"empty": {},
		"unknown type": {type = &"dance", units = [mine.id], pos = here},
		"type not text": {type = 7, units = [mine.id], pos = here},
		"units not a list": {type = &"move", units = "all", pos = here},
		"unit ids not numbers": {type = &"move", units = ["1", null], pos = here},
		"no units": {type = &"move", units = [], pos = here},
		"enemy unit": {type = &"move", units = [theirs.id], pos = here},
		"dead unit": {type = &"move", units = [dead.id], pos = here},
		"no position": {type = &"move", units = [mine.id]},
		"position not a number": {type = &"move", units = [mine.id], pos = Vector2(NAN, 1)},
		"off the map": {type = &"move", units = [mine.id], pos = Vector2(-5, 200)},
		"building told to walk": {type = &"move", units = World.ids(World.of(sim, 0, &"human_command_nexus")), pos = here},
	}
	for label in bad:
		t.ok(sim.issue(0, bad[label]) != "", label)
	t.ok(sim.issue(9, {type = &"move", units = [mine.id], pos = here}) != "", "unknown side")
	t.ok(mine.order.is_empty() and theirs.order.is_empty(), "nothing was ordered")


func test_dead_members_do_not_void_group_order(t: T) -> void:
	var sim := World.make()
	var mine := World.of(sim, 0, &"human_worker")[0]
	t.eq(sim.issue(0, {type = &"move", units = [mine.id, 99999], pos = Vector2(40, 40)}), "", "accepted")
	t.eq(mine.order.get("type"), &"move", "living unit goes")
