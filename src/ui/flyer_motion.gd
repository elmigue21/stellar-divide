class_name FlyerMotion
extends UnitMotion
## Moves aircraft and winged creatures by the principles of animation: they bank into turns, nose down to
## hurry and up to brake, hang in the air on a slow bob, get kicked back by their own guns, and tumble down when they die.
## docs/animation-standard.md lists the parts a model needs.

## How high above the ground they fly.
const HEIGHT := 5.0
const CLIMB_SECONDS := 1.4
## Radians of bank for each radian a second of turning, and the most.
const BANK := 0.3
const MOST_BANK := 0.65

## How far there is to fall.
var lift := HEIGHT
var _wings: Array[Node3D] = [null, null]
var _fans: Array[Node3D] = []
var _props: Array[Node3D] = []
var _alive := false
## A creature in one piece, whose sides are bent instead.
var _soft := false
var _beat := 0.0
var _spun := 0.0
var _turn_rate := 1.0
var _frame := Transform3D.IDENTITY
var _middle := Vector3.ZERO
var _hit := false
var _told := false


func _init(model: Node3D, def: Dictionary, height: float, seed_value: int, weapon := {}) -> void:
	super(model, def, height, seed_value, weapon)
	weight = clampf((Entity.radius_of(def) - 0.8) / 0.8, 0.1, 1.0)
	_alive = def.race in ["elf", "alien"]
	_wings = [model.find_child("WingL", true, false), model.find_child("WingR", true, false)]
	_fans.assign(model.find_children("Rotor_*", "Node3D", true, false))
	_props.assign(model.find_children("Prop_*", "Node3D", true, false))
	for part: Node3D in _wings + _fans + _props:
		if part != null:
			_rest[part] = part.transform
	_soft = _alive and _wings[0] == null
	_middle = Vector3(0, height * 0.45, 0)
	_beat = _seed


func is_falling() -> bool:
	return dead and not _hit


## How far it has come down since it was hit.
func fallen() -> Vector3:
	return _model.position


## True once, as it hits the ground.
func has_crashed() -> bool:
	if not _hit or _told:
		return false
	_told = true
	return true


func on_body(spot: Vector3) -> Vector3:
	return _model.transform * (_frame * spot)


func update(delta: float, speed: float, turn: float, working: bool, aim := 0.0) -> void:
	_age += delta
	if dead:
		_crash(delta)
		_carry(aim, delta)
		return
	var push := clampf((speed - _speed) / maxf(delta, 0.001), -12.0, 12.0)
	_speed = speed
	phase = fposmod(phase + delta * 0.2 * _going, 1.0)  # For what is heard as it passes.
	_going += (minf(1.0, speed / 2.0) - _going) * (1.0 - exp(-delta * 6.0))
	_alert = maxf(0.0, _alert - delta)
	var idle := 1.0 - _going
	var pose := _action(delta, working)
	_lean = _spring(_lean, lerpf(-0.16, -0.07, weight) * _going - push * 0.012, delta)
	_sway = _spring(_sway, clampf(turn * BANK, -MOST_BANK, MOST_BANK) * lerpf(1.0, 0.45, weight) * _going, delta)
	_squash = _spring(_squash, 0.0, delta)
	_beat += delta * TAU * lerpf(1.5, 0.75, weight) * lerpf(1.0, 1.25, _going)
	var slow := lerpf(1.5, 0.8, weight)
	var bob := sin(_age * slow) * 0.13 * lerpf(0.4, 1.0, idle)
	if _alive:
		bob -= cos(_beat) * 0.1  # Each stroke lifts it.
	torso = Vector3(pose[2] * 0.4 + sin(_age * 0.4) * 0.05 * idle,
			pose[3] + clampf(_lean.x, -0.35, 0.35),
			_sway.x + sin(_age * slow * 0.7 + 1.0) * 0.05 * idle)
	_model.position = Vector3(pose[4] * _tall * 0.45, 0, sin(_age * slow * 0.5) * 0.1 * idle)
	_seat(bob + _squash.x * 0.25)
	_carry(aim, delta)


func _seat(up: float) -> void:
	var tilt := Basis(Vector3.UP, torso.x) * Basis(Vector3.BACK, torso.y) * Basis(Vector3.RIGHT, torso.z)
	_frame = Transform3D(tilt, _middle + Vector3.UP * up - tilt * _middle)
	if _body != null:
		_mount(_body)


func _mount(part: Node3D, own := Basis.IDENTITY) -> void:
	var rest := _rest[part]
	part.transform = Transform3D(_frame.basis * own * rest.basis, _frame * rest.origin)


## Everything that rides on the body and moves by itself.
func _carry(aim: float, delta: float) -> void:
	var alive := 0.0 if dead else 1.0
	for i in 2:
		if _wings[i] != null:
			_mount(_wings[i], Basis(Vector3.RIGHT, flap() * (1.0 if i == 0 else -1.0)))
	if _soft and _body != null:
		# The tips come after the rest.
		_body.set_instance_shader_parameter("bend", Vector4(_stroke_at(_beat) * alive, _stroke_at(_beat - 1.1) * alive, _tall * 0.25, 7.0))
	_turn_rate = lerpf(_turn_rate, lerpf(0.75, 1.0, _going) if not dead else 0.0, 1.0 - exp(-delta * 2.0))
	_spun += delta * 34.0 * _turn_rate
	for i in _fans.size():
		_mount(_fans[i], Basis(Vector3.UP, _spun * (1.0 if i % 2 == 0 else -1.0)))
	for i in _props.size():
		_mount(_props[i], Basis(Vector3.RIGHT, _spun * 0.7 * (1.0 if i % 2 == 0 else -1.0)))
	if _turret != null:
		_mount(_turret, Basis(Vector3.UP, aim))
	loose.update(delta, _age, _ground() - lift)


## How far up its wings are, in radians.
func flap() -> float:
	if dead:
		return 0.9 * smoothstep(0.0, 0.3, _death) * (1.0 - smoothstep(FALL, FALL + 0.15, _death)) if _alive else 0.0
	if _alive:
		return _stroke_at(_beat)
	# Metal gives a little under the load of a turn.
	return 0.03 * sin(_age * 3.0) - _lean.y * 0.015 + absf(_sway.x) * 0.08


## Down fast, up slower, and shallower while it glides along.
func _stroke_at(at: float) -> float:
	return (sin(at + 0.35 * sin(at)) * lerpf(0.42, 0.28, _going) + 0.12) * lerpf(1.0, 0.75, weight)


## It loses its lift, rolls over with its nose down, hits the ground, bounces and lies still, then sinks.
func _crash(delta: float) -> void:
	_death += delta
	var u := clampf(_death / FALL, 0.0, 1.0)
	var since := _death - FALL
	var down := u * u
	if since >= 0.0:
		_hit = true
		down -= 0.07 * absf(sin(PI * clampf(since / 0.3, 0.0, 1.0)))
	var sunk := clampf((since - 0.6) / (SINK - 0.6), 0.0, 1.0)
	_model.position = Vector3(0, -(lift + _tall * 0.12) * down - sunk * sunk * _tall * 1.3, 0)
	var flat := smoothstep(0.0, 0.18, since)
	var spin := lerpf(2.2, 0.7, weight)
	torso = Vector3(spin * u * _fall_side,
			lerpf(lerpf(-0.75, -0.35, weight) * sin(u * PI * 0.5), -0.06, flat),
			lerpf(spin * 0.55 * u, 0.22, flat) * _fall_side)
	_seat(0.0)


## A plain shape with every part one could have, for what has no model yet.
static func stand_in(def: Dictionary, paint: Material, gray: Material) -> Node3D:
	var model := Node3D.new()
	var r := Entity.radius_of(def)
	var middle := r * 0.6
	var hull := EntityView._sphere(r * 0.5)
	hull.height = r * 0.8
	var body := _add(model, "Body", hull, paint, Vector3(0, middle, 0))
	_add(body, "Nose", EntityView._cylinder(0.0, r * 0.35, r * 1.2), gray, Vector3(r * 0.8, 0, 0)).rotation.z = -PI / 2
	for side: float in [-1.0, 1.0]:
		var hand := "L" if side < 0.0 else "R"
		var wing := _add(model, "Wing%s" % hand, null, paint, Vector3(0, middle, r * 0.35 * side))
		_add(wing, "Blade", EntityView._box(Vector3(r * 0.8, 0.06, r)), paint, Vector3(-r * 0.2, 0, r * 0.5 * side))
		var muzzle := Node3D.new()
		muzzle.name = "Muzzle_%d" % (1 if side < 0.0 else 2)
		muzzle.position = Vector3(r * 1.1, middle, r * 0.25 * side)
		model.add_child(muzzle)
	if def.race == "human" and r > 1.0:
		for i in 4:
			var fan := _add(model, "Rotor_%d" % (i + 1), null, gray, Vector3(r * (0.7 if i < 2 else -0.7), middle, r * (0.8 if i % 2 == 0 else -0.8)))
			_add(fan, "Blade", EntityView._box(Vector3(r * 0.8, 0.04, 0.12)), gray, Vector3.ZERO)
	elif def.race == "orc" and r > 1.0:
		_add(_add(model, "Prop_1", null, gray, Vector3(-r, middle, 0)), "Blade", EntityView._box(Vector3(0.04, r, 0.14)), gray, Vector3.ZERO)
	return model


static func _add(to: Node3D, title: String, mesh: Mesh, paint: Material, at: Vector3) -> Node3D:
	var node := Node3D.new() if mesh == null else MeshInstance3D.new()
	node.name = title
	if mesh != null:
		node.mesh = mesh
		node.material_override = paint
	node.position = at
	to.add_child(node)
	return node
