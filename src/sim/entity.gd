class_name Entity
extends RefCounted
## Anything that stands on the map.

enum Kind { UNIT, BUILDING, FLAG, DEPOSIT }

const RADIUS := { "worker": 0.4, "light": 0.4, "heavy": 0.6, "mech": 1.0 }

var id := 0
var side := -1
var team := -1
var def_id: StringName
var def: Dictionary
var kind := Kind.UNIT

var pos := Vector2.ZERO
var facing := 0.0
## Units are circles of this radius; buildings are squares of this half-width.
var radius := 0.0
var speed := 0.0
var sight := 12.0

var hp := 1.0
var max_hp := 1.0
var shield := 0.0
var max_shield := 0.0
var finished := true
var progress := 1.0
## Raises itself without workers, as an emergency town hall does.
var self_building := false
## What a deposit has left, and which deposit a resource building sits on.
var stock := 0.0
var deposit_id := -1

## Units and upgrades on order: {def, left, upgrade}.
var queue: Array[Dictionary] = []
var rally := Vector2.INF
var airborne := false
var cooldown_left := 0.0
var since_hit := 1000.0
var slow_left := 0.0
## Attacked since the last state update went out.
var fired := false
## Near a friendly rally flag, as last checked.
var flagged := false

## What the player asked for. Empty when idle.
var order: Dictionary = {}
var target_id := -1

var path := PackedVector2Array()
var path_index := 0
var needs_path := false
var repaths := 0
var check_pos := Vector2.ZERO


func move_speed() -> float:
	return speed * (1.15 if flagged else 1.0) * (0.7 if slow_left > 0.0 else 1.0)


func is_structure() -> bool:
	return kind != Kind.UNIT


## Distance between the edges of two things; 0 when touching.
func gap_to(other: Entity) -> float:
	if other.kind == Kind.BUILDING:
		return maxf(0.0, other.edge_distance(pos) - radius)
	if kind == Kind.BUILDING:
		return maxf(0.0, edge_distance(other.pos) - other.radius)
	return maxf(0.0, pos.distance_to(other.pos) - radius - other.radius)


## Distance from a point to this entity's edge.
func edge_distance(point: Vector2) -> float:
	if kind == Kind.BUILDING:
		var off := (point - pos).abs() - Vector2(radius, radius)
		return off.max(Vector2.ZERO).length()
	return maxf(0.0, pos.distance_to(point) - radius)


func go_idle() -> void:
	order = {}
	target_id = -1
	halt()


func halt() -> void:
	path = PackedVector2Array()
	path_index = 0
	needs_path = false
	repaths = 0
