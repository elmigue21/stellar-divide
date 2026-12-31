class_name MachineMotion
extends UnitMotion
## Moves workers that drive or hover, by the same principles as those that walk: wheels and tracks
## roll by exactly the ground they cover, the body squats, dives and rolls on its springs, and the
## arm trails behind. docs/animation-standard.md lists the parts a model needs.

## Poses are [shoulder, elbow, wrist, nose up, push, sink, claw open, sweep].
const CLAW := [[0.5, 0.45, 0.35, 0.07, -0.35, 0.0, 1.0, 0.12], [0.04, -0.08, -0.15, -0.08, 0.45, 0.05, 0.0, 0.0]]
const DRILL := [[0.42, 0.3, 0.15, 0.06, -0.4, 0.0, 0.0, 0.0], [-0.1, 0.1, 0.05, -0.08, 0.5, 0.08, 0.0, 0.0]]
const DIVE := [[0.0, 0.0, 0.0, 0.4, -0.5, -0.4, 0.0, 0.0], [0.0, 0.0, 0.0, -0.45, 0.9, 0.35, 0.0, 0.0]]
const DRINK := [[0.0, 0.0, 0.0, 0.05, -0.2, -0.15, 0.0, 0.0], [0.0, 0.0, 0.0, -0.18, 0.2, 0.2, 0.0, 0.0]]
const TRACK_WEIGHT := 0.35
const WHEEL_WEIGHT := 0.15
const HOVER_WEIGHT := 0.05
## Radians a second of a drill at work, and metres of rope each heave winds up.
const DRILL_SPEED := 22.0
const WOUND := 0.5
const FAN_SPEED := 34.0

## How fast the drill turns, in radians a second.
var spin := 0.0

var _wheels: Array[Node3D] = []
var _belts: Array[MeshInstance3D] = []
var _fins: Array[Node3D] = []
## Fans that carry it, and how far they have turned.
var _fans: Array[Node3D] = []
var _fanned := 0.0
var _fan_speed := FAN_SPEED
## What the body turns around, and how far down it has to go before it lies on the ground.
var _pivot := Vector3.ZERO
var _drop := 0.0
var _claws: Array[Node3D] = [null, null]
## What each claw turns around to open sideways, whichever way it points.
var _hinges: Array[Vector3] = [Vector3.UP, Vector3.UP]
## Shoulder, elbow and wrist.
var _joints: Array[Node3D] = [null, null, null]
var _drill: Node3D
var _winch: Node3D
## Things that ride on the body without moving by themselves.
var _riders: Array[Node3D] = []
var _hovers := false
var _unit := 0.3
var _wide := 0.3
var _axles := 0.6
var _forward := 0.0
var _turned := 0.0
var _steer := 0.0
var _pushed := 0.0
var _drilled := 0.0
var _reeled := 0.0
var _pull := 0.0
var _arm_lag := Vector2.ZERO
var _drinking := 0.0
var _beat := 0.0
## Where the body has moved to from its place at rest.
var _frame := Transform3D.IDENTITY


## Whether a model is one of these.
static func suits(model: Node3D) -> bool:
	return not model.find_children("Wheel_*", "Node3D", true, false).is_empty() \
			or not model.find_children("Track*", "Node3D", true, false).is_empty() \
			or not model.find_children("Fin_*", "Node3D", true, false).is_empty() \
			or not model.find_children("Rotor_*", "Node3D", true, false).is_empty()


func _init(model: Node3D, def: Dictionary, height: float, seed_value: int, weapon := {}) -> void:
	super(model, def, height, seed_value, weapon)
	_unit = height * 0.35
	_wheels.assign(model.find_children("Wheel_*", "Node3D", true, false))
	_belts.assign(model.find_children("Track*", "MeshInstance3D", true, false))
	_fins.assign(model.find_children("Fin_*", "Node3D", true, false))
	_fans.assign(model.find_children("Rotor_*", "Node3D", true, false))
	_hovers = not _fins.is_empty() or not _fans.is_empty()
	_joints = [model.find_child("Arm", true, false), model.find_child("Fore", true, false), model.find_child("Tool", true, false)]
	_claws = [model.find_child("ClawL", true, false), model.find_child("ClawR", true, false)]
	for i in 2:
		if _claws[i] is MeshInstance3D:
			var way := (_claws[i] as MeshInstance3D).get_aabb().get_center() * Vector3(1, 1, 0)
			_hinges[i] = way.normalized().cross(Vector3.FORWARD)
	_drill = model.find_child("Drill", true, false)
	_winch = model.find_child("Winch", true, false)
	for part: Node3D in [model.find_child("Bed", true, false), model.find_child("Siphon", true, false)]:
		if part != null:
			_riders.append(part)
	for part: Node3D in _wheels + _fins + _fans + _joints + _claws + _riders + [_drill, _winch]:
		if part != null:
			_rest[part] = part.transform
	weight = HOVER_WEIGHT if _hovers else WHEEL_WEIGHT if _belts.is_empty() else TRACK_WEIGHT
	_pivot = _rest[_body].origin
	_drop = _pivot.y - (0.24 if _hovers else _pivot.y * 0.78)
	if _pivot.y < 0.1 and _hovers and _body is MeshInstance3D:
		var hull: AABB = _body.mesh.get_aabb()
		_pivot += hull.get_center()
		_drop = maxf(0.0, _rest[_body].origin.y + hull.position.y)
	_labour = DRINK if _hovers and _joints[0] == null else CLAW if _drill == null else DRILL
	var front := -INF
	var back := INF
	for wheel in _wheels:
		front = maxf(front, _rest[wheel].origin.x)
		back = minf(back, _rest[wheel].origin.x)
		_wide = absf(_rest[wheel].origin.z)
	if front > back:
		_axles = front - back
	for belt in _belts:
		_wide = absf(_rest_of(belt).z)


func _rest_of(belt: MeshInstance3D) -> Vector3:
	# A belt may be modelled in place, with its own zero in the middle.
	return belt.position + belt.mesh.get_aabb().get_center()


func _begin_attack() -> void:
	super()
	_attack = DIVE if _hovers else _labour


## Metres the ground side of a wheel or belt has rolled that far out to the right.
func rolled(out: float) -> float:
	return _forward - _turned * out


## How strongly it draws on what is in front of it, from 0 to 1.
func draught() -> float:
	return 0.0 if dead else _drinking * (0.8 + 0.2 * sin(_age * 9.0))


func update(delta: float, speed: float, turn: float, working: bool, _toward := 0.0) -> void:
	_age += delta
	if dead:
		_die_away(delta)
		loose.update(delta, _age, _ground())
		return
	var push := clampf((speed - _speed) / maxf(delta, 0.001), -12.0, 12.0)
	_speed = speed
	_going += (minf(1.0, speed) - _going) * (1.0 - exp(-delta * 9.0))
	_alert = maxf(0.0, _alert - delta)
	phase = fposmod(phase + speed * delta / 1.6, 1.0)
	var idle := 1.0 - _going
	var pose := _action(delta, working)
	if working and not hauling and not _hovers:
		# The tool bites and shakes.
		var bite := smoothstep(0.5, 0.58, _work) * (1.0 - smoothstep(0.7, 0.85, _work))
		pose[3] += sin(_age * 61.0) * 0.012 * bite
		pose[4] += sin(_age * 47.0) * 0.03 * bite
	# Driven things rear up as they pull away, but those that fly tip into their flight.
	_lean = _spring(_lean, (-0.2 * _going - push * 0.02) if _hovers else push * 0.012, delta)
	_sway = _spring(_sway, clampf(turn * (0.09 if _hovers else -0.05), -0.3, 0.3) * _going, delta)
	_squash = _spring(_squash, 0.0, delta)
	_arm_lag = _spring(_arm_lag, 0.3 * _going - 0.02 * push, delta)
	if _hovers:
		_hover(delta, pose, idle, working)
	else:
		_drive(delta, speed, turn, pose)
	_use_arm(delta, pose, idle, working and not hauling)
	loose.update(delta, _age, _ground())


func _drive(delta: float, speed: float, turn: float, pose: Array[float]) -> void:
	var at := pose[4] * _unit
	_model.position = Vector3(at, 0, 0)
	_model.scale = Vector3.ONE
	_forward += speed * delta + at - _pushed
	_pushed = at
	if hauling:
		# The belts slip as it throws its weight into the rope.
		_forward -= 0.7 * maxf(0.0, tension() - 0.3) * delta
	_turned += turn * delta
	# Slow turns need more lock, and wheels straighten when it stands.
	var lock := atan(_axles * turn / maxf(speed, 1.0)) if speed > 0.3 else 0.0
	_steer += (clampf(lock, -0.55, 0.55) - _steer) * (1.0 - exp(-delta * 12.0))
	var front := 0.0
	var back := 0.0
	for wheel in _wheels:
		var rest := _rest[wheel]
		var rise := _bump(_forward + rest.origin.x + rest.origin.z * 3.0) * _going
		if rest.origin.x > 0.0:
			front += rise
		else:
			back += rise
		var own := Basis(Vector3.BACK, -rolled(rest.origin.z) / maxf(0.05, rest.origin.y))
		if String(wheel.name).begins_with("Wheel_F"):
			own = Basis(Vector3.UP, -_steer) * own
		wheel.transform = Transform3D(own * rest.basis, rest.origin + Vector3.UP * rise)
	if _wheels.is_empty():
		front = _bump(_forward + _axles) * _going
		back = _bump(_forward) * _going
	for belt in _belts:
		belt.set_instance_shader_parameter("bend", Vector4(fposmod(rolled(_rest_of(belt).z), 1.0), 0, 0, -1.0))
	var hum := sin(_age * 38.0) * 0.0015 * (1.0 - _going)
	torso = Vector3(0, pose[3] + clampf(_lean.x, -0.2, 0.2) + (front - back) * 0.5 / _axles, _sway.x)
	_seat((front + back) * 0.3 + hum - (maxf(0.0, pose[5]) * 0.4 - _squash.x * 0.3) * _unit)


## Small humps in the ground, always upwards.
static func _bump(at: float) -> float:
	return 0.006 * (2.0 + sin(at * 6.1) + sin(at * 10.7 + 1.0))


func _hover(delta: float, pose: Array[float], idle: float, working: bool) -> void:
	_model.scale = Vector3.ONE
	_model.position = Vector3(pose[4] * _unit, 0, sin(_age * 0.7) * 0.04 * idle)
	torso = Vector3(sin(_age * 0.5) * 0.12 * idle, pose[3] + clampf(_lean.x, -0.45, 0.35), _sway.x + sin(_age * 0.7 + 0.6) * 0.05 * idle)
	_seat(sin(_age * 2.1) * 0.035 - (pose[5] - _squash.x * 0.4) * _unit)
	_drinking = lerpf(_drinking, 1.0 if working else 0.0, 1.0 - exp(-delta * 7.0))
	_beat += delta * lerpf(2.4, 9.0, _going)
	_blow(delta)
	for fin in _fins:
		# They beat in a wave from front to back, and trail when it hurries.
		var rest := _rest[fin]
		var side := signf(rest.origin.z)
		var flap := sin(_beat + rest.origin.x * 4.0) * lerpf(0.14, 0.34, _going) + 0.2 * _drinking + _lean.y * 0.03
		_mount(fin, Basis(Vector3.UP, side * 0.35 * _going) * Basis(Vector3.RIGHT, -side * flap))


## Turns the fans, neighbours against each other.
func _blow(delta: float) -> void:
	_fanned = fposmod(_fanned + _fan_speed * delta, TAU)
	for i in _fans.size():
		_mount(_fans[i], Basis(Vector3.UP, _fanned * (1.0 if i % 2 == 0 else -1.0)))


## Sets the body on its springs, with everything that rides on it.
func _seat(lift: float) -> void:
	var upper := Basis(Vector3.UP, torso.x) * Basis(Vector3.BACK, torso.y) * Basis(Vector3.RIGHT, torso.z)
	_frame = Transform3D(upper, _pivot + Vector3.UP * lift - upper * _pivot)
	_mount(_body)
	for rider in _riders:
		_mount(rider)
	if _winch != null:
		_mount(_winch, Basis(Vector3.BACK, _reeled / 0.08))


func _mount(part: Node3D, own := Basis.IDENTITY) -> void:
	var rest := _rest[part]
	part.transform = Transform3D(_frame.basis * own * rest.basis, _frame * rest.origin)


func _use_arm(delta: float, pose: Array[float], idle: float, working: bool) -> void:
	var glance := (sin(_age * 0.6) + sin(_age * 0.37 + 2.0)) * 0.12 * idle * (0.0 if working or hauling else 1.0)
	if _joints[0] != null:
		_mount(_joints[0], Basis(Vector3.UP, pose[7] + glance) * Basis(Vector3.BACK, pose[0] + clampf(_arm_lag.x, -0.3, 0.6)))
	for i: int in [1, 2]:
		if _joints[i] != null:
			# Each joint follows the one before it.
			var late := _arm_lag.y * -0.02 * i
			_bend(_joints[i], Basis(Vector3.BACK, pose[i] + clampf(late, -0.2, 0.2)))
	for i in 2:
		if _claws[i] != null:
			var open := maxf(0.0, pose[6] + 0.12 * maxf(0.0, sin(_age * 1.3)) * idle * (0.0 if working else 1.0))
			_bend(_claws[i], Basis(_hinges[i], 0.6 * open * (1.0 if i == 0 else -1.0)))
	if _drill != null:
		var wanted := DRILL_SPEED if working or _act >= 0.0 else 0.0
		spin += (wanted - spin) * (1.0 - exp(-delta * (4.0 if wanted > spin else 2.0)))
		_drilled = fposmod(_drilled + spin * delta, TAU)
		_bend(_drill, Basis(Vector3.RIGHT, _drilled))
	if hauling:
		var pull := tension()
		_reeled += (pull - _pull) * (WOUND if pull > _pull else 0.6 * WOUND)
		_pull = pull


## Turns a part that hangs on another part.
func _bend(part: Node3D, own: Basis) -> void:
	var rest := _rest[part]
	part.transform = Transform3D(own * rest.basis, rest.origin)


## Backs away with all its weight, arm held high, trembling with the strain, then creeps up again while the rope slackens.
func _haul() -> Array[float]:
	var pull := tension()
	var dip := sin(PI * clampf((_work - 0.08) / 0.2, 0.0, 1.0)) * 0.18
	var u := pull - dip
	var shake := smoothstep(0.6, 1.0, u)
	return [0.45 + 0.35 * u, 0.3, 0.2, -0.14 * u + sin(_age * 53.0) * 0.014 * shake, 0.4 - 1.5 * u + sin(_age * 41.0) * 0.03 * shake, 0.15 * u, 0.0, 0.0]


## Wheels splay and it drops on its belly, or it loses its lift, rolls over and hits the ground.
func _die_away(delta: float) -> void:
	_death += delta / lerpf(0.85, 1.5, weight) if _death < FALL else delta
	var u := clampf((_death - (0.1 if _hovers else 0.15)) / (0.5 if _hovers else 0.3), 0.0, 1.0)
	var fallen := u * u
	var landed := 0.6 if _hovers else 0.45
	if _death > landed:
		fallen -= 0.14 * sin(PI * clampf((_death - landed) / 0.22, 0.0, 1.0))
	var sunk := clampf((_death - FALL - 0.6) / (SINK - 0.6), 0.0, 1.0)
	_model.position = Vector3(0, -sunk * sunk * _tall * 1.2, 0)
	var jolt := sin(_death * 40.0) * 0.06 * maxf(0.0, 1.0 - _death / 0.25)
	torso = Vector3((0.9 if _hovers else 0.15) * fallen * _fall_side, (-0.3 if _hovers else -0.1) * fallen + jolt, (0.3 if _hovers else 0.16) * fallen * _fall_side)
	_seat(-_drop * fallen)
	_fan_speed *= exp(-delta * 2.5)
	_blow(delta)
	for wheel in _wheels:
		var rest := _rest[wheel]
		wheel.transform = Transform3D(Basis(Vector3.RIGHT, 0.5 * fallen * signf(rest.origin.z)) * rest.basis, rest.origin * Vector3(1, 1.0 + 0.06 * fallen, 1.0 + 0.2 * fallen))
	# Fins stream upwards as it falls and lie folded over it.
	for fin in _fins:
		_mount(fin, Basis(Vector3.RIGHT, -signf(_rest[fin].origin.z) * (0.6 * sin(PI * u) + 0.65 * fallen)))
	# The arm is flung up and falls after the body does.
	var flung := smoothstep(0.05, 0.35, _death) * (1.0 - smoothstep(0.4, 0.75, _death))
	if _joints[0] != null:
		_mount(_joints[0], Basis(Vector3.BACK, 0.7 * flung + 0.12 * fallen))
	for i: int in [1, 2]:
		if _joints[i] != null:
			_bend(_joints[i], Basis(Vector3.BACK, 0.4 * flung + 0.3 * fallen))
	spin *= exp(-delta * 2.0)
	if _drill != null:
		_drilled = fposmod(_drilled + spin * delta, TAU)
		_bend(_drill, Basis(Vector3.RIGHT, _drilled))
