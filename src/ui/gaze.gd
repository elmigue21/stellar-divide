class_name Gaze
extends RefCounted
## Turns a head on its neck. It glances about when there is nothing to do, keeps its eyes on whoever it fights
## however the body twists, leads the way into a turn, and rolls loosely when its owner falls.
## The head is a part of the body's mesh, so figure.gdshaderinc bends the neck.

## How far a neck goes: to the side, up and down, and over to a shoulder.
const FURTHEST := Vector3(1.1, 0.55, 0.45)
## How much of the body's twist, lean and tilt the neck makes up for.
const STEADY := Vector3(0.85, 0.65, 0.7)
## Over how much of the neck it bends, as a share of the whole height.
const SOFT := 0.03

## Which way it looks: to the left, up, and tilted.
var look := Vector3.ZERO
## The same without what makes up for the body, and how fast it is turning.
var _turned := Vector3.ZERO
var _pace := Vector3.ZERO
var _limp := false
## Its neck, how far it leans forwards, and how far the head reaches from there. From data/heads.json.
var _neck := Vector2.ZERO
var _slant := 0.0
var _size := 0.0
var _soft := 0.05
var _weight := 0.0
var _body: MeshInstance3D
## Where it glances, and seconds until it glances elsewhere.
var _glance := Vector2.ZERO
var _left := 0.0
var _chance := RandomNumberGenerator.new()


func _init(body: MeshInstance3D, from: Vector3, spot: Array, tall: float, weight: float, seed_value: int) -> void:
	_weight = weight
	_soft = SOFT * tall
	_chance.seed = seed_value
	_left = _chance.randf_range(0.2, 2.5)
	if body == null or spot.is_empty():
		return
	_body = body
	_neck = Vector2(spot[0] - from.x, spot[1] - from.y)
	_slant = spot[2]
	_size = spot[3]
	_body.set_instance_shader_parameter("head", Vector4(_neck.x, _neck.y, _slant, _size))


func has_head() -> bool:
	return _size > 0.0


## How much a spot of the body goes with the head, just as figure.gdshaderinc has it.
func share_at(spot: Vector3) -> float:
	if _size <= 0.0:
		return 0.0
	var way := Vector2(sin(_slant), cos(_slant))
	var off := Vector2(spot.x, spot.y) - _neck
	var from := Vector3(off.x - way.x * _size, off.y - way.y * _size, spot.z)
	# Horns, hats and crests above it belong to it too.
	var above := lerpf(1.0, 0.35, smoothstep(-0.3 * _size, 0.3 * _size, from.y))
	from *= Vector3(1.0, above, above)
	return smoothstep(-_soft, _soft, off.dot(way)) * (1.0 - smoothstep(_size, _size * 1.2, from.length()))


func turn() -> Basis:
	return Basis(Vector3.BACK, look.y) * Basis(Vector3.RIGHT, look.z) * Basis(Vector3.UP, look.x)


## Where something that sits on the head is once that has turned. A beard grows below the neck, but on the chin.
func carry(place: Transform3D, on_chin := false) -> Transform3D:
	var share := 1.0 if on_chin and has_head() else share_at(place.origin)
	# With the chin down a beard hangs straight, as the chest is in its way.
	var nod := maxf(look.y, 0.0) if on_chin else look.y
	var by := Basis(Vector3.BACK, nod * share) * Basis(Vector3.RIGHT, look.z * share) * Basis(Vector3.UP, look.x * share)
	var neck := Vector3(_neck.x, _neck.y, 0)
	return Transform3D(by * place.basis, neck + by * (place.origin - neck))


## torso is how the body bends, busy how much it has to watch what it does, going how much it walks and turning how fast
## it turns. extra is what the attack or the work adds.
func update(delta: float, torso: Vector3, busy: float, going: float, turning: float, stride: float, extra := Vector3.ZERO) -> void:
	_left -= delta
	if _left <= 0.0:
		# Now and then it looks straight ahead again.
		var ahead := _chance.randf() < 0.35
		_glance = Vector2.ZERO if ahead else Vector2(_chance.randf_range(0.35, 0.85) * (-1.0 if _chance.randf() < 0.5 else 1.0), _chance.randf_range(-0.16, 0.14))
		_left = _chance.randf_range(1.1, 3.4) * lerpf(1.0, 1.5, _weight)
	var free := 1.0 - maxf(busy, 0.75 * going)
	var goal := extra
	goal.x += _glance.x * free - clampf(turning * 0.12, -0.5, 0.5) * going
	goal.y += _glance.y * free + sin(stride * TAU * 2.0) * 0.05 * going
	# The chin dips as it swings from one side to the other.
	goal.y -= 0.12 * minf(1.0, absf(goal.x - _turned.x) * 1.5) * free
	_swing(goal, delta, lerpf(210.0, 90.0, _weight), lerpf(24.0, 15.0, _weight))
	# Eyes hold on to what they look at at once, however quickly the body turns.
	_show(_turned - torso * STEADY)


## It has been hit.
func jolt(strength: float) -> void:
	_pace += Vector3(_chance.randf_range(-4.0, 4.0), 5.0, _chance.randf_range(-3.0, 3.0)) * strength


## Nothing holds it up any more: it falls back or to its chest, and to one side.
func drop(delta: float, side: float) -> void:
	if not _limp:
		_limp = true
		_turned = look
	_swing(Vector3(0.45 * side, -0.4 * side, 0.3 * side), delta, 60.0, 9.0)
	_show(_turned)


func _swing(goal: Vector3, delta: float, stiff: float, damp: float) -> void:
	# Small steps keep it steady when the picture stutters.
	var left := minf(delta, 0.1)
	while left > 0.0:
		var dt := minf(left, 0.016)
		_pace += ((goal - _turned) * stiff - _pace * damp) * dt
		_turned += _pace * dt
		left -= dt


func _show(to: Vector3) -> void:
	look = to.clamp(-FURTHEST, FURTHEST)
	if _body != null:
		_body.set_instance_shader_parameter("look", Vector4(look.x, look.y, look.z, _soft))
