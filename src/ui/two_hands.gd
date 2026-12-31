class_name TwoHands
extends RefCounted
## A great hammer in both hands. The hammer itself follows the blow and the arms follow the hammer: the right hand sits
## near the head, the left one further down the handle. Its model stands upright with the right hand at its origin and
## its face forwards.

## Places are seen from between the shoulders, in arm lengths: x ahead, y up, z to the right.
## A turn is how far the hammer is tipped over from upright (up over the head, or round the body).
## The handle runs across the front of the chest, never through it, with the head up beside the right shoulder.
const REST_HANDS := Vector3(0.75, -0.2, 0.5)
const REST_WAY := Vector3(-0.3, 0.8, 0.35)
const GUARD_HANDS := Vector3(0.8, -0.2, 0.5)
const GUARD_WAY := Vector3(-0.24, 0.86, 0.3)
## Overhead: hands above the crown with the head hanging behind, then down in front.
const SLAM_HANDS := [Vector3(0.2, 0.95, 0.1), Vector3(0.7, -0.72, 0.0), Vector3(0.6, -0.85, 0.0)]
## How high the hands stay on the way over, for the head to pass above its owner.
const LIFT := 1.0
const SLAM_TURNS := [1.95, -2.0, -2.08]
## Round from the right: the head far out on that side, through the enemy and on to the left.
const SWING_HANDS := [Vector3(0.4, -0.3, 0.6), Vector3(0.85, -0.32, 0.15), Vector3(0.6, -0.35, -0.4)]
const SWING_TURNS := [-0.35, 1.5, 2.45]
const SWING_TILTS := [0.35, -0.05, 0.1]

## Where it rests and is held on guard, [hands, way] for each.
var carried := [REST_HANDS, REST_WAY]
var guarded := [GUARD_HANDS, GUARD_WAY]

var _hammer: MeshInstance3D
var _arms: Array[MeshInstance3D] = []
var _joints: Array[ArmJoint] = []
var _shoulders: Array[Vector3] = []
var _bases: Array[Basis] = []
## Metres between the hands, and from the right one to the middle of the head.
var _gap: float
var _long: float
var _reach := 0.0
var _firm := Vector2.ZERO
var _held := Transform3D.IDENTITY


func _init(hammer: MeshInstance3D, left: MeshInstance3D, right: MeshInstance3D, gap: float) -> void:
	_hammer = hammer
	_gap = gap
	_long = hammer.mesh.get_aabb().end.y * 0.8
	for arm: MeshInstance3D in [left, right]:
		_arms.append(arm)
		_joints.append(ArmJoint.of(arm.mesh))
		_shoulders.append(arm.position)
		_bases.append(arm.basis)
		var joint := _joints[-1]
		var long := joint.hand_at(joint.bend_for(INF)).length() * 0.98
		_reach = long if _reach == 0.0 else minf(_reach, long)


## Another hold between blows, for a body the usual one would go through: the place of the hands, then which way the
## handle points. On guard it stays there: there is no room for more.
func carry(hold: Array) -> void:
	carried = [Vector3(hold[0], hold[1], hold[2]), Vector3(hold[3], hold[4], hold[5])]
	guarded = carried


## Where the hammer is at a moment of a blow (at < 0 between blows), and both arms with it. ready goes from 0, resting
## it on the shoulder, to 1, on guard.
func update(move: String, at: float, spans: Vector3, upper: Basis, waist: Vector3, ready: float) -> void:
	var hands := (carried[0] as Vector3).lerp(guarded[0], ready)
	var guard := upper * _upright((carried[1] as Vector3).lerp(guarded[1], ready))
	var turn := guard
	if at >= 0.0:
		var spots: Array = SLAM_HANDS if move == "chop" else SWING_HANDS
		if at < spans.x:
			# Up with a heave, then its weight carries it a little further back.
			var u := at / spans.x
			var up := 1.0 - pow(1.0 - minf(u / 0.8, 1.0), 2.0)
			hands = hands.lerp(spots[0], up)
			turn = _between(guard, _turned(move, 0.0, 0.12 * smoothstep(0.6, 1.0, u)), up)
		elif at < spans.x + spans.y:
			# The hands pull first and the head whips round after them.
			var u := (at - spans.x) / spans.y
			hands = (spots[0] as Vector3).lerp(spots[1], sin(u * PI / 2.0))
			if move == "chop":
				hands += Vector3(0.3, LIFT, 0.0) * sin(u * PI)  # Over the top, not straight through.
			turn = _turned(move, pow(u, 1.9), 0.12 * (1.0 - u))
		else:
			var u := clampf((at - spans.x - spans.y) / spans.z, 0.0, 1.0)
			var past := 1.0 - pow(1.0 - minf(u / 0.3, 1.0), 2.0)
			var back := smoothstep(0.4, 1.0, u)
			hands = (spots[1] as Vector3).lerp(spots[2], past).lerp(hands, back)
			turn = _between(_turned(move, 1.0 + past, 0.0), guard, back)
	var middle := (_shoulders[0] + _shoulders[1]) / 2.0
	var spot := waist + upper * (middle + hands * _reach - waist)
	_held = Transform3D(turn, spot)
	# Never further than both hands can follow.
	for i in 6:
		for k in 2:
			var off := _on_handle(k) - _shoulder(k, upper, waist)
			if off.length() > _reach:
				_held.origin -= off.normalized() * (off.length() - _reach)
	for k in 2:
		_follow(k, upper, waist)
	_hammer.transform = _held


## Lets it fall with the right hand once its owner is dead.
func drop() -> void:
	var grip := _joints[1].hand_at(_bend(1))
	if _firm == Vector2.ZERO:
		_firm = Vector2.ONE
		_held = (_arms[1].transform * Transform3D(Basis.IDENTITY, grip)).affine_inverse() * _hammer.transform
	_hammer.transform = _arms[1].transform * Transform3D(Basis.IDENTITY, grip) * Transform3D(_held.basis, Vector3.ZERO)


## Where the right hand holds it, the middle of its head and the way its face looks, all in the model.
func grip() -> Vector3:
	return _hammer.position


func head() -> Vector3:
	return _hammer.transform * Vector3(0, _long, 0)


func face() -> Vector3:
	return _hammer.basis.x.normalized()


## How far a hand is off the handle: the left one (0), the right one (1) or the worse of the two.
func slip(which := -1) -> float:
	var most := 0.0
	for k in ([0, 1] if which < 0 else [which]):
		var hand := _arms[k].transform * _joints[k].hand_at(_bend(k))
		var foot := _hammer.transform * Vector3(0, -_gap * 1.5, 0)
		most = maxf(most, Geometry3D.get_closest_point_to_segment(hand, foot, head()).distance_to(hand))
	return most


func _bend(k: int) -> float:
	var set_to: Variant = _arms[k].get_instance_shader_parameter("bend")
	return set_to.x if set_to != null else 0.0


func _on_handle(k: int) -> Vector3:
	return _held * Vector3(0, -_gap if k == 0 else 0.0, 0)


func _shoulder(k: int, upper: Basis, waist: Vector3) -> Vector3:
	return waist + upper * (_shoulders[k] - waist)


## Puts a hand on the handle, its elbow down and out.
func _follow(k: int, upper: Basis, waist: Vector3) -> void:
	var from := _shoulder(k, upper, waist)
	var at := upper.inverse() * (_on_handle(k) - from)
	var bend := _joints[k].bend_for(at.length())
	var own := UnitMotion._reaching(_joints[k], bend, at, Vector3(-0.3, -0.7, 0.7 if k == 1 else -0.7))
	_arms[k].transform = Transform3D(upper * own * _bases[k], from)
	UnitMotion.bend_elbow(_arms[k], _joints[k], bend)


## How it lies at a point of its arc: 0 drawn back, 1 as it lands, 2 at the end of its way. more is further back still.
static func _turned(move: String, share: float, more: float) -> Basis:
	var part := 0 if share < 1.0 else 1
	var on := share - part
	if move == "chop":
		return Basis(Vector3.BACK, lerpf(SLAM_TURNS[part], SLAM_TURNS[part + 1], on) + more)
	# Lying out to the right with its face ahead, and then round the body.
	var flat := Basis(Vector3.RIGHT, Vector3.BACK, Vector3.DOWN) * Basis(Vector3.RIGHT, -lerpf(SWING_TILTS[part], SWING_TILTS[part + 1], on))
	return Basis(Vector3.UP, lerpf(SWING_TURNS[part], SWING_TURNS[part + 1], on) - more) * flat


## Held up along way with its face as far ahead as that allows.
static func _upright(way: Vector3) -> Basis:
	var up := way.normalized()
	var ahead := Vector3.RIGHT.slide(up).normalized()
	return Basis(ahead, up, ahead.cross(up))


static func _between(a: Basis, b: Basis, share: float) -> Basis:
	return Basis(a.get_rotation_quaternion().slerp(b.get_rotation_quaternion(), share))
