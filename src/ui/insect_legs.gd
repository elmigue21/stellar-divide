class_name InsectLegs
extends RefCounted
## Six jointed legs under a body. Three at a time stand still on the ground while the body passes over them, and the other
## three reach ahead. Each is a Leg_* whose origin is the hip, with a Shin_* at the knee and an empty Foot_* at its tip.

## How high a foot is lifted, and how far it steps in a whole cycle, as shares of a leg's length.
const LIFT := 0.24
const STEP := 1.0
## Those that step together.
const TRIPODS := {"L1": 0.0, "R2": 0.0, "L3": 0.0, "R1": 0.5, "L2": 0.5, "R3": 0.5}

## [hip, shin, where the hip is, where the knee is, where the foot is, when it steps]
var _legs: Array[Array] = []
var _reach := 1.0
var _wide := 0.5
var _cycle := 0.0
var _way := Vector2.ZERO


static func suits(model: Node3D) -> bool:
	return model.find_child("Shin_L1", true, false) != null


func _init(model: Node3D) -> void:
	for hand: String in TRIPODS:
		var hip := model.find_child("Leg_" + hand, true, false) as Node3D
		var shin := model.find_child("Shin_" + hand, true, false) as Node3D
		var foot := model.find_child("Foot_" + hand, true, false) as Node3D
		if hip == null or shin == null or foot == null:
			continue
		var knee := hip.position + shin.position
		_legs.append([hip, shin, hip.position, knee, knee + foot.position, TRIPODS[hand]])
		_reach = shin.position.length() + foot.position.length()
		_wide = maxf(_wide, absf(knee.z + foot.position.z))


## seat is where the body has moved to, shift how far the whole model stands from its place, going how much it walks,
## and fallen how dead it is, both from 0 to 1. turn is in radians a second.
func update(delta: float, speed: float, turn: float, going: float, seat: Transform3D, shift: Vector3, fallen := 0.0) -> void:
	var pace := maxf(speed, absf(turn) * _wide * 0.7)
	var step := STEP * _reach
	if pace > 0.05 and fallen == 0.0:
		_cycle = fposmod(_cycle + pace * delta / step, 1.0)
		_way = Vector2(speed, turn) / pace * step
	var stride := maxf(going, clampf(absf(turn) * 2.0, 0.0, 1.0))
	for leg in _legs:
		var home: Vector3 = leg[4]
		# How far this foot has to come in one cycle, which is different for each when it turns.
		var far := Vector3(_way.x - _way.y * home.z, 0, _way.y * home.x)
		var at := fposmod(_cycle + float(leg[5]), 1.0)
		var foot := home - shift
		if at < 0.5:
			foot += far * (0.25 - at) * stride
		else:
			var u := (at - 0.5) * 2.0
			foot += far * lerpf(-0.25, 0.25, smoothstep(0.0, 1.0, u)) * stride
			foot.y += sin(PI * u) * LIFT * _reach * stride
		var hip := seat * (leg[2] as Vector3)
		if fallen > 0.0:
			# They fold in and up over its belly.
			var out := ((leg[4] as Vector3) - (leg[2] as Vector3)) * Vector3(0.42, 0, 0.42)
			foot = foot.lerp(hip + out + Vector3.UP * _reach * 0.12, fallen)
		_reach_for(leg, hip, foot, seat.basis)


## Bends the knee so that the foot gets there, with the knee on the side it was modelled on.
func _reach_for(leg: Array, hip: Vector3, foot: Vector3, lean: Basis) -> void:
	var thigh: Vector3 = (leg[3] as Vector3) - (leg[2] as Vector3)
	var shank: Vector3 = (leg[4] as Vector3) - (leg[3] as Vector3)
	var a := thigh.length()
	var b := shank.length()
	var line := foot - hip
	var d := clampf(line.length(), absf(a - b) + 0.01, a + b - 0.001)
	var ahead := line.normalized()
	var along := (a * a - b * b + d * d) / (2.0 * d)
	var side := lean * thigh
	side = (side - ahead * side.dot(ahead)).normalized()
	var knee := hip + ahead * along + side * sqrt(maxf(0.0, a * a - along * along))
	var end := hip + ahead * d
	var upper := _turn(thigh, shank, knee - hip, end - knee)
	(leg[0] as Node3D).transform = Transform3D(upper, hip)
	var lower := _turn(shank, thigh, end - knee, knee - hip)
	(leg[1] as Node3D).transform = Transform3D(upper.transposed() * lower, thigh)


## The turn that takes one pair of directions onto another.
static func _turn(from: Vector3, beside: Vector3, to: Vector3, beside_now: Vector3) -> Basis:
	return _frame(to, beside_now) * _frame(from, beside).transposed()


static func _frame(ahead: Vector3, beside: Vector3) -> Basis:
	var x := ahead.normalized()
	var z := x.cross(beside).normalized()
	return Basis(x, z.cross(x), z)
