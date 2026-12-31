class_name Bow
extends Node3D
## The string of a bow and the arrow on it. The bow itself is part of the arm that holds it; its limbs flex in
## figure.gdshaderinc as the string is drawn, and spring back when it is let go.

const STRING := Color("e6ffb0")
const SHAFT := Color("efe3c4")
const HEAD := Color("a8e05a")
const THICK := 0.007
## Seconds it takes a new arrow to grow on the string.
const GROWS := 0.16

## Seen from the shoulder of the arm that holds it: the grip, the end of the upper limb, and where the string is
## drawn to while that arm is held out straight. From data/weapons.json.
var grip := Vector3.ZERO
var tip := Vector3.ZERO
var cheek := Vector3.ZERO
## How far the ends of the limbs come back at full draw.
var flex := 0.0
## How far the archer has pulled, 0 to 1, and [how far the string is drawn, speed]: they part when it is let go.
var pull := 0.0
var drawn := Vector2.ZERO
var loosed := false
## [how firmly the other hand is at the string, speed].
var held := Vector2.ZERO
## How much of the next arrow there is.
var arrow := 0.0
## Where the string is held now, in the archer's own space.
var nock := Vector3.ZERO
var _parts: Array[MeshInstance3D] = []


func _init(from: Dictionary) -> void:
	grip = _spot(from.grip)
	tip = _spot(from.tip)
	cheek = _spot(from.cheek)
	flex = from.get("flex", 0.08)
	var point := CylinderMesh.new()
	point.top_radius = 0.0
	point.bottom_radius = 1.0
	point.height = 1.0
	point.radial_segments = 6
	for look: Array in [[EntityView.tube(), EntityView.material(STRING, true)], [EntityView.tube(), EntityView.material(STRING, true)],
			[EntityView.tube(), EntityView.material(SHAFT)], [point, EntityView.material(HEAD, true)]]:
		var part := MeshInstance3D.new()
		part.mesh = look[0]
		part.material_override = look[1]
		add_child(part)
		_parts.append(part)


static func _spot(at: Array) -> Vector3:
	return Vector3(at[0], at[1], at[2])


## `act` is how far into the attack the archer is, or -1, and `spans` its wind-up, release and recovery in seconds.
func update(delta: float, fighting: bool, act: float, spans: Vector3) -> void:
	held = _spring(held, 1.0 if fighting or act >= 0.0 else 0.0, delta, 900.0, 54.0)
	if act >= 0.0 and act <= spans.x:
		# First the hand goes to the string, then it pulls: quickly at first and slower as the bow fights back.
		var u := clampf((act / spans.x - 0.22) / 0.62, 0.0, 1.0)
		var far := (1.0 - (1.0 - u) * (1.0 - u) * (1.0 - u)) * smoothstep(0.7, 0.98, held.x)  # Not before it has hold.
		pull = 0.0 if loosed else maxf(pull, far)
		loosed = false
		drawn = Vector2(pull, 0.0)
	elif act > spans.x:
		if not loosed:
			loosed = true
			arrow = 0.0
		pull = 1.0 - smoothstep(0.25, 0.9, (act - spans.x) / (spans.y + spans.z))
	else:
		loosed = false
		pull = move_toward(pull, 0.0, delta * 3.0)
	if loosed:
		drawn = _spring(drawn, 0.0, delta, 5200.0, 26.0)
	elif act < 0.0:
		drawn = Vector2(pull, 0.0) if pull > 0.0 else _spring(drawn, 0.0, delta, 5200.0, 26.0)
	var ready := held.x > 0.8 and not loosed
	arrow = move_toward(arrow, 1.0 if ready else 0.0, delta / GROWS)


## Where the string's middle is when nobody pulls it, seen from the shoulder.
func brace() -> Vector3:
	return Vector3(tip.x - _bent(), grip.y, tip.z)


func _bent() -> float:
	return flex * drawn.x


## Strings the bow between the ends of its limbs and the hand, or straight if nothing holds it, and lays the arrow on it.
func lay(arm: Node3D, at: Vector3) -> void:
	nock = at
	var bent := _bent()
	var long := (tip - grip).length()
	arm.set_instance_shader_parameter("bend", Vector4(bent, absf(tip.y - grip.y), 0.0, 6.0))
	arm.set_instance_shader_parameter("build", Vector4(grip.x, grip.y, grip.z, 0.35))
	for i in 2:
		var side := 1.0 if i == 0 else -1.0
		var end := Vector3(tip.x - bent, grip.y + (tip.y - grip.y - 0.35 * bent) * side, tip.z)
		_parts[i].transform = EntityView.tube_between(arm.transform * end, nock, THICK)
	_parts[2].visible = arrow > 0.02
	_parts[3].visible = _parts[2].visible
	if _parts[2].visible:
		var rest := arm.transform * (grip + Vector3(0.0, 0.03, 0.03))
		var way := nock.direction_to(rest)
		var end := nock + way * long * 1.55 * arrow
		_parts[2].transform = EntityView.tube_between(nock, end, 0.011)
		_parts[3].transform = EntityView.tube_between(end - way * 0.02, end + way * 0.13 * arrow, 0.032)


static func _spring(now: Vector2, target: float, delta: float, stiff: float, damp: float) -> Vector2:
	var left := minf(delta, 0.1)
	while left > 0.0:
		var dt := minf(left, 0.004)
		now.y += ((target - now.x) * stiff - now.y * damp) * dt
		now.x += now.y * dt
		left -= dt
	return now
