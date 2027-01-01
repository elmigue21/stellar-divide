class_name Entity
extends RefCounted
## Anything that stands on the map.

enum Kind { UNIT, BUILDING, SPECIAL, DEPOSIT, DROP, BEACON }

const RADIUS := { "worker": 0.4, "light": 0.4, "heavy": 0.6, "mech": 1.0, "air": 1.0 }
## How far beyond that they keep friends away: arms, shields and weapons stick out. Workers hurry past each other.
const ELBOW_ROOM := { "worker": 0.0, "light": 0.3, "heavy": 0.3, "mech": 0.6, "air": 0.4 }
const MOST_ELBOW_ROOM := 0.6
## The widest unit there is.
const MOST_RADIUS := 1.6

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
## The radius friends stay out of when they can.
var room := 0.0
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
## What an extractor has brought in since its owner was last told.
var gained := 0.0
var deposit_id := -1
## Ore a worker has on it, how long until the next load is dug, and the deposit it goes back to.
var carrying := 0.0
var dig_left := 0.0
var mines_id := -1
## Digging or building this very step, or for a building: training or researching.
var working := false
## How much longer a building is seen working, however fast it was.
var busy_left := 0.0

## Units and upgrades on order: {def, left, upgrade}.
var queue: Array[Dictionary] = []
var rally := Vector2.INF
## Falling from the sky, for a moment.
var airborne := false
## At home in the air: over the ground's obstacles, and out of reach of most things there.
var flies := false
var landing_left := 0.0
## When it was made, and how often it has jumped somewhere or changed shape.
var born := 0
var arrivals := 0
var poison_left := 0.0
var poison_side := -1
var root_left := 0.0
## Until it can be rooted again.
var root_wait := 0.0
## Where an alien belongs.
var home := Vector2.ZERO
## Until a nest's next hatchling.
var hatch_left := 0.0
## Dug in: can't move, takes half damage.
var anchored := false
## Busy detaching or anchoring, and what it turns into ("" to switch `anchored`).
var change_left := 0.0
var change_to: StringName = &""
## Joined to an Elderheart. Always true for other races.
var connected := true
## How far its roots have crept, in tenths of a metre. Only for elves.
var roots := 0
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
## The last path stopped well short of where it was meant to go.
var path_short := false
var repaths := 0
## For noticing that it is stuck: where it was at the last check, and steps walked since setting off.
var check_pos := Vector2.ZERO
var walked := 0
## A target it couldn't get to, and how long to leave it alone.
var avoid_id := -1
var avoid_left := 0.0
## There was no way to where it is going, so for this long walls are fair game.
var breach_left := 0.0
## Shot at recently, so it goes after enemies from further away.
var provoked_left := 0.0


## How much room a unit takes: that of its class, unless it has its own.
static func radius_of(def: Dictionary) -> float:
	return def.get("radius", RADIUS[def["class"]])


## Whether it can move and fight at the moment.
func can_act() -> bool:
	return change_left <= 0.0 and not airborne


## Whether only what shoots upwards can hit it.
func in_air() -> bool:
	return airborne or flies


func move_speed() -> float:
	if root_left > 0.0 or anchored or not can_act():
		return 0.0
	return speed * (1.15 if flagged else 1.0) * (0.7 if slow_left > 0.0 else 1.0)


func is_structure() -> bool:
	return kind != Kind.UNIT


## Part of the land, which nothing can harm.
func is_landmark() -> bool:
	return kind in [Kind.DEPOSIT, Kind.BEACON]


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
	path_short = false
	halt()


func halt() -> void:
	path = PackedVector2Array()
	path_index = 0
	needs_path = false
	repaths = 0
