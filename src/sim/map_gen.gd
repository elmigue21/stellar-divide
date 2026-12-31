class_name MapGen
extends RefCounted
## Builds a map from a seed. The same seed and side count give the same map.

const START_CLEARING := 14.0
const DEPOSIT_CLEARING := 5.0
const DEPOSIT_DISTANCE := 9.0
const CORE_DISTANCE := 11.0
const CORE_TURN := 1.2
## How far the two deposits of one place lie from its middle.
const PAIR := 4.5


static func generate(map_seed: int, sides: int) -> MapData:
	var rng := RandomNumberGenerator.new()
	rng.seed = map_seed
	var map := MapData.new()
	map.size = maxi(96, 96 + 24 * (sides - 2))
	var middle := Vector2.ONE * map.size / 2.0
	var turn := rng.randf() * TAU
	var rich_in_core := rng.randf() < 0.5
	for i in sides:
		var outward := Vector2.from_angle(turn + TAU * i / sides)
		var between := Vector2.from_angle(turn + TAU * (i + 0.5) / sides)
		var start := NavGrid.snapped_center(middle + outward * map.size * 0.36, 4)
		map.starts.append(start)
		map.deposits.append(NavGrid.snapped_center(start + outward * DEPOSIT_DISTANCE, 3))
		map.cores.append(NavGrid.snapped_center(start + outward.rotated(CORE_TURN) * CORE_DISTANCE, 3))
		var place := middle + between * map.size * 0.36
		map.camps.append(place)
		map.deposits.append(NavGrid.snapped_center(place + between.orthogonal() * PAIR, 3))
		(map.cores if rich_in_core else map.deposits).append(NavGrid.snapped_center(place - between.orthogonal() * PAIR, 3))
	map.worldcore = NavGrid.snapped_center(middle, 3)
	map.camps.append(map.worldcore)
	_scatter_obstacles(map, rng)
	_connect(map)
	return map


static func _scatter_obstacles(map: MapData, rng: RandomNumberGenerator) -> void:
	var cells: Dictionary[Vector2i, bool] = {}
	for i in map.size * map.size / 250:
		var rect := Rect2i(rng.randi_range(0, map.size - 5), rng.randi_range(0, map.size - 5),
				rng.randi_range(2, 5), rng.randi_range(2, 5))
		var center := Vector2(rect.get_center())
		var near_start := map.starts.any(func(p: Vector2) -> bool: return p.distance_to(center) < START_CLEARING)
		var near_deposit := map.all_deposits().any(func(p: Vector2) -> bool: return p.distance_to(center) < DEPOSIT_CLEARING)
		if near_start or near_deposit:
			continue
		for y in rect.size.y:
			for x in rect.size.x:
				cells[rect.position + Vector2i(x, y)] = true
	map.blocked.assign(cells.keys())


## Clears a straight lane to any start or deposit the first start can't reach.
static func _connect(map: MapData) -> void:
	var nav := NavGrid.new(map)
	for goal in map.starts + map.all_deposits():
		if nav.path(map.starts[0], goal)[-1].distance_to(goal) < 1.0:
			continue
		map.blocked = map.blocked.filter(func(cell: Vector2i) -> bool:
			var center := Vector2(cell) + Vector2(0.5, 0.5)
			return Geometry2D.get_closest_point_to_segment(center, map.starts[0], goal).distance_to(center) > 2.0)
		nav = NavGrid.new(map)
