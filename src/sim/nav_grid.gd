class_name NavGrid
extends RefCounted
## Which 1 m cells are blocked, and paths around them.

var size: int
var _astar := AStarGrid2D.new()


func _init(map: MapData) -> void:
	size = map.size
	_astar.region = Rect2i(0, 0, size, size)
	_astar.offset = Vector2(0.5, 0.5)
	_astar.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	_astar.default_compute_heuristic = AStarGrid2D.HEURISTIC_OCTILE
	_astar.default_estimate_heuristic = AStarGrid2D.HEURISTIC_OCTILE
	_astar.update()
	for cell in map.blocked:
		_astar.set_point_solid(cell)


## The corner cell of a `footprint` metre square centred on `pos`.
static func corner(pos: Vector2, footprint: int) -> Vector2i:
	return Vector2i((pos - Vector2.ONE * footprint / 2.0).round())


## `pos` moved so a square centred on it lines up with the cells.
static func snapped_center(pos: Vector2, footprint: int) -> Vector2:
	return Vector2(corner(pos, footprint)) + Vector2.ONE * footprint / 2.0


func set_rect(cell: Vector2i, footprint: int, is_blocked: bool) -> void:
	_astar.fill_solid_region(Rect2i(cell, Vector2i.ONE * footprint), is_blocked)


func is_free(cell: Vector2i, footprint: int) -> bool:
	if not _astar.region.encloses(Rect2i(cell, Vector2i.ONE * footprint)):
		return false
	for y in footprint:
		for x in footprint:
			if _astar.is_point_solid(cell + Vector2i(x, y)):
				return false
	return true


func is_walkable(pos: Vector2) -> bool:
	var cell := Vector2i(pos.floor())
	return _astar.is_in_boundsv(cell) and not _astar.is_point_solid(cell)


## Whether a straight walk between two points stays on open cells.
func line_clear(from: Vector2, to: Vector2) -> bool:
	var steps := ceili(from.distance_to(to) / 0.4)
	for i in range(1, steps + 1):
		if not is_walkable(from.lerp(to, float(i) / steps)):
			return false
	return true


## `pos` itself if it is walkable, else the centre of the closest cell that is.
func nearest_free(pos: Vector2) -> Vector2:
	if is_walkable(pos):
		return pos
	var home := Vector2i(pos.floor()).clamp(Vector2i.ZERO, Vector2i.ONE * (size - 1))
	for radius in size:
		var best := Vector2.INF
		for cell in _ring(home, radius):
			var center := Vector2(cell) + Vector2(0.5, 0.5)
			if is_walkable(center) and center.distance_squared_to(pos) < best.distance_squared_to(pos):
				best = center
		if best != Vector2.INF:
			return best
	return pos


## Points to walk through, ending at `to` or the closest reachable place. Never empty.
func path(from: Vector2, to: Vector2) -> PackedVector2Array:
	var goal := nearest_free(to)
	var points := _astar.get_point_path(Vector2i(nearest_free(from).floor()), Vector2i(goal.floor()), true)
	if points.is_empty():
		return PackedVector2Array([from])
	if Vector2i(points[-1].floor()) == Vector2i(goal.floor()):
		points[-1] = goal
	if points.size() > 1:
		points.remove_at(0)
	return points


static func _ring(center: Vector2i, radius: int) -> Array[Vector2i]:
	if radius == 0:
		return [center]
	var cells: Array[Vector2i] = []
	for i in range(-radius, radius):
		cells.append(center + Vector2i(i, -radius))
		cells.append(center + Vector2i(radius, i))
		cells.append(center + Vector2i(-i, radius))
		cells.append(center + Vector2i(-radius, -i))
	return cells
