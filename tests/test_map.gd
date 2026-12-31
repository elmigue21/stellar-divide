extends RefCounted


func test_same_seed_same_map(t: T) -> void:
	var a := MapGen.generate(7, 4)
	var b := MapGen.generate(7, 4)
	t.eq(a.starts, b.starts, "starts")
	t.eq(a.deposits, b.deposits, "deposits")
	t.eq(a.blocked, b.blocked, "obstacles")
	t.ok(a.blocked != MapGen.generate(8, 4).blocked, "another seed differs")


func test_counts(t: T) -> void:
	for sides: int in [1, 2, 3, 8, 16]:
		var map := MapGen.generate(1, sides)
		t.eq(map.size, maxi(96, 96 + 24 * (sides - 2)), "size for %d" % sides)
		t.eq(map.starts.size(), sides, "starts for %d" % sides)
		t.eq(map.deposits.size() + map.cores.size(), sides * 4, "deposits for %d" % sides)
		for start in map.starts:
			var close := map.deposits.filter(func(p: Vector2) -> bool: return p.distance_to(start) <= 9.5)
			t.eq(close.size(), 1, "one deposit beside each start")


func test_everything_connected(t: T) -> void:
	for map_seed in 20:
		var map := MapGen.generate(map_seed, 8)
		var nav := NavGrid.new(map)
		for goal in map.starts + map.deposits:
			var path := nav.path(map.starts[0], goal)
			t.ok(path[-1].distance_to(goal) < 1.0, "seed %d reaches %s" % [map_seed, goal])


func test_blocked_goal_goes_nearby(t: T) -> void:
	var map := MapData.new()
	map.size = 40
	var nav := NavGrid.new(map)
	nav.set_rect(Vector2i(20, 20), 4, true)
	var path := nav.path(Vector2(5, 5), Vector2(22, 22))
	t.ok(path[-1].distance_to(Vector2(22, 22)) <= 4.0, "ends beside the block")
	t.ok(nav.is_free(Vector2i(path[-1].floor()), 1), "ends on free ground")
	nav.set_rect(Vector2i(20, 20), 4, false)
	t.ok(nav.path(Vector2(5, 5), Vector2(22, 22))[-1].distance_to(Vector2(22, 22)) < 1.0, "reaches it once cleared")


func test_free_rejects_map_edge(t: T) -> void:
	var map := MapData.new()
	map.size = 40
	var nav := NavGrid.new(map)
	t.ok(nav.is_free(Vector2i(36, 36), 4), "fits in the corner")
	t.ok(not nav.is_free(Vector2i(37, 36), 4), "hangs over the edge")
	t.ok(not nav.is_free(Vector2i(-1, 0), 2), "starts off the map")
