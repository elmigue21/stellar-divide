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
## How far from the middle the beacons stand, as a share of the map.
const BEACON := 0.18
const DENS: Array[StringName] = [&"pack", &"wraiths", &"nest"]
const RIVER_WIDTH := 1.8
## Every so many metres a river can be waded, for so many metres.
const FORD_EVERY := 16.0
const FORD := 5.0


static func generate(map_seed: int, sides: int) -> MapData:
	var rng := RandomNumberGenerator.new()
	rng.seed = map_seed
	var map := MapData.new()
	map.size = maxi(96, 96 + 24 * (sides - 2))
	var middle := Vector2.ONE * map.size / 2.0
	var turn := rng.randf() * TAU
	var rich_in_core := rng.randf() < 0.5
	var first_den := rng.randi() % DENS.size()
	for i in sides:
		var outward := Vector2.from_angle(turn + TAU * i / sides)
		var between := Vector2.from_angle(turn + TAU * (i + 0.5) / sides)
		var start := NavGrid.snapped_center(middle + outward * map.size * 0.36, 4)
		map.starts.append(start)
		map.deposits.append(NavGrid.snapped_center(start + outward * DEPOSIT_DISTANCE, 3))
		map.cores.append(NavGrid.snapped_center(start + outward.rotated(CORE_TURN) * CORE_DISTANCE, 3))
		map.beacons.append(NavGrid.snapped_center(middle + outward * map.size * BEACON, 3))
		var place := middle + between * map.size * 0.36
		map.camps.append(place)
		map.dens.append(DENS[(first_den + i) % DENS.size()])
		map.deposits.append(NavGrid.snapped_center(place + between.orthogonal() * PAIR, 3))
		(map.cores if rich_in_core else map.deposits).append(NavGrid.snapped_center(place - between.orthogonal() * PAIR, 3))
	map.worldcore = NavGrid.snapped_center(middle, 3)
	map.camps.append(map.worldcore)
	map.dens.append(&"heart")
	var cells: Dictionary[Vector2i, StringName] = {}
	_scatter_obstacles(map, rng, cells)
	for i in maxi(1, sides / 2):
		_run_river(map, rng, cells)
	map.blocked.assign(cells.keys())
	_connect(map)
	for cell in map.blocked:
		if cells[cell] == &"woods":
			map.woods.append(cell)
		elif cells[cell] == &"water":
			map.water.append(cell)
	return map


static func _scatter_obstacles(map: MapData, rng: RandomNumberGenerator, cells: Dictionary[Vector2i, StringName]) -> void:
	for i in map.size * map.size / 250:
		var rect := Rect2i(rng.randi_range(0, map.size - 5), rng.randi_range(0, map.size - 5),
				rng.randi_range(2, 5), rng.randi_range(2, 5))
		var center := Vector2(rect.get_center())
		var kind := &"woods" if rng.randf() < 0.45 else &"rock"
		if _is_kept_clear(map, center):
			continue
		for y in rect.size.y:
			for x in rect.size.x:
				var cell := rect.position + Vector2i(x, y)
				if not _is_kept_clear(map, Vector2(cell) + Vector2(0.5, 0.5)):
					cells[cell] = kind


static func _is_kept_clear(map: MapData, spot: Vector2) -> bool:
	return map.starts.any(func(p: Vector2) -> bool: return p.distance_to(spot) < START_CLEARING) \
			or (map.all_deposits() + map.beacons).any(func(p: Vector2) -> bool: return p.distance_to(spot) < DEPOSIT_CLEARING)


## Winds a river from one edge to another, with fords. It keeps away from everything anyone needs to reach.
static func _run_river(map: MapData, rng: RandomNumberGenerator, cells: Dictionary[Vector2i, StringName]) -> void:
	var middle := Vector2.ONE * map.size / 2.0
	var along := Vector2.from_angle(rng.randf() * TAU)
	var across := along.orthogonal()
	var aside := rng.randf_range(-0.3, 0.3) * map.size
	var bend := rng.randf_range(4.0, 9.0)
	var length := rng.randf_range(24.0, 40.0)
	var phase := rng.randf() * TAU
	for i in map.size * 3:
		var gone := i * 0.5
		if fposmod(gone, FORD_EVERY) < FORD:
			continue
		var from_middle := gone - map.size * 0.75
		var spot := middle + along * from_middle + across * (aside + sin(from_middle / length * TAU + phase) * bend)
		for y in range(-2, 3):
			for x in range(-2, 3):
				var cell := Vector2i(spot.floor()) + Vector2i(x, y)
				var center := Vector2(cell) + Vector2(0.5, 0.5)
				if center.distance_to(spot) <= RIVER_WIDTH and Rect2i(0, 0, map.size, map.size).has_point(cell) \
						and not _is_kept_clear(map, center):
					cells[cell] = &"water"


## Clears a straight lane to any start or deposit the first start can't reach.
static func _connect(map: MapData) -> void:
	var nav := NavGrid.new(map)
	for goal in map.starts + map.all_deposits() + map.beacons:
		if nav.path(map.starts[0], goal)[-1].distance_to(goal) < 1.0:
			continue
		map.blocked = map.blocked.filter(func(cell: Vector2i) -> bool:
			var center := Vector2(cell) + Vector2(0.5, 0.5)
			return Geometry2D.get_closest_point_to_segment(center, map.starts[0], goal).distance_to(center) > 2.0)
		nav = NavGrid.new(map)
