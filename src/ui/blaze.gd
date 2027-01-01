class_name Blaze
extends MeshInstance3D
## A fire that burns on someone, such as the ones in an orc's exhaust pipes. The shader makes the flames lick and climb by themselves; this
## makes them burst out now and then, roar with every blow and trail behind whoever wears them.

const SHADER := preload("res://src/ui/blaze.gdshader")
## Who burns: how wide the mouth is from its middle and how high the flames climb, in metres, which way the mouth points,
## and where on the model the middle of each one is. The pipes are the chimneys in tools/models/orc_warband.py.
const FIRES := {&"orc_stomper": [Vector2(0.1, 1.25), Vector3(-0.23, 0.97, 0.0), Vector3(-0.95, 3.48, 0.275), Vector3(-0.95, 3.48, -0.275)],
	&"orc_dreadmaw": [Vector2(0.098, 1.15), Vector3(-0.23, 0.97, 0.0), Vector3(-0.93, 3.38, 0.273), Vector3(-0.93, 3.38, -0.273)],
	&"orc_worker": [Vector2(0.023, 0.35), Vector3(-0.25, 0.97, 0.0), Vector3(-0.365, 0.95, 0.145), Vector3(-0.365, 0.95, -0.145)],
	&"orc_grot_hauler": [Vector2(0.024, 0.4), Vector3.UP, Vector3(0.125, 1.0, 0.235), Vector3(0.125, 1.0, -0.235)],
	&"orc_boma_rig": [Vector2(0.03, 0.45), Vector3.UP, Vector3(-0.42, 1.06, 0.15)],
	&"orc_dreadzepplin": [Vector2(0.073, 0.9), Vector3(-0.18, 0.98, 0.0), Vector3(-0.842, 2.372, 1.275), Vector3(-0.842, 2.372, -1.275)],
	&"orc_fire_hog": [Vector2(0.063, 0.7), Vector3(-0.45, 0.89, 0.0), Vector3(-1.408, 1.98, 0.726), Vector3(-1.408, 1.98, -0.726)],
	&"orc_sky_basher": [Vector2(0.06, 0.7), Vector3(-0.12, 0.99, 0.0), Vector3(0.132, 1.892, 0.737), Vector3(0.132, 1.892, -0.737)],
	&"human_incinerator": [Vector2(0.042, 0.3), Vector3.UP, Vector3(-0.31, 1.40, 0.127), Vector3(-0.31, 1.40, -0.127)]}

## How far the tips are blown aside, in metres.
var drift := Vector3.ZERO
var strength := 0.0
## A small flame that keeps burning, such as the one that lights a flamethrower.
var steady := false
## An engine that never stops while it flies.
var burns_on := false
var _age := randf() * 50.0
## How long until the next burst, and how much longer this one burns, in seconds.
var _wait := randf_range(0.3, 3.5)
var _burn := 0.0
var _rush := Vector3.ZERO
var _spot := Vector3.ZERO
var _way := Vector3.UP
var _last := Vector3.INF
static var _paint: ShaderMaterial


static func on(def_id: StringName) -> Array[Blaze]:
	var fires: Array[Blaze] = []
	var its: Array = FIRES.get(def_id, [Vector2.ZERO, Vector3.UP])
	for spot: Vector3 in its.slice(2):
		fires.append(_lit(spot, its[0], its[1]))
	return fires


## The little flame at the end of a flamethrower. Whoever holds it keeps it there with `sit`.
static func pilot() -> Blaze:
	var fire := _lit(Vector3.ZERO, Vector2(0.045, 0.34), Vector3.UP)
	fire.steady = true
	return fire


## The flames of an aircraft's engines, wherever its model has a Jet_*: as wide as that is scaled.
static func jets(model: Node3D, race: String) -> Array[Blaze]:
	var fires: Array[Blaze] = []
	for spot: Node3D in model.find_children("Jet_*", "Node3D", true, false):
		var wide := maxf(0.06, spot.transform.basis.get_scale().x if spot.transform.basis.get_scale().x < 0.95 else 0.24)
		var holder := spot.get_parent() as Node3D
		var at := spot.position + (holder.position if holder != model else Vector3.ZERO)
		var fire := _lit(at, Vector2(wide * 0.5, wide * (3.2 if race == "orc" else 2.4)), Vector3.LEFT)
		fire.burns_on = true
		fires.append(fire)
	return fires


## Puts a steady flame at the end of a nozzle, given in the same space it lives in.
func sit(at: Vector3, way: Vector3) -> void:
	_spot = at
	# It wants to climb, whichever way the nozzle points.
	_way = (way.normalized() + Vector3.UP * 0.7).normalized()


static func _lit(spot: Vector3, size: Vector2, way: Vector3) -> Blaze:
	var fire := Blaze.new()
	fire._spot = spot
	fire._way = way.normalized()
	var sheet := QuadMesh.new()
	fire.mesh = sheet
	# It turns to the camera in the shader, so the room it needs is a box.
	fire.custom_aabb = AABB(Vector3(-size.y, -0.3, -size.y), Vector3(size.y * 2.0, size.y + 0.6, size.y * 2.0))
	fire.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if _paint == null:
		_paint = ShaderMaterial.new()
		_paint.shader = SHADER
	fire.material_override = _paint
	fire.set_instance_shader_parameter("size", size)
	fire.set_instance_shader_parameter("seed", fmod(fire.get_instance_id() * 1.618, 50.0))
	return fire


## `world` is where its wearer stands. The air holds the tips back, and they swing past upright when it stops.
func follow(delta: float, motion: UnitMotion, world: Vector3, struck: bool) -> void:
	position = _spot if steady else motion.on_body(_spot)
	var out := _way if steady else motion.on_body(_spot + _way) - position
	if is_inside_tree():
		out = global_transform.basis * out
	set_instance_shader_parameter("axis", out.normalized())
	var speed := (world - _last) / maxf(delta, 0.001) if _last != Vector3.INF else Vector3.ZERO
	_last = world
	if speed.length() > 25.0:
		speed = Vector3.ZERO  # It has jumped, not walked.
	var target := (speed * -0.16).limit_length(0.7)
	var left := minf(delta, 0.1)
	while left > 0.0:
		var dt := minf(left, 0.016)
		_rush += ((target - drift) * 60.0 - _rush * 6.0) * dt
		drift += _rush * dt
		left -= dt
	if motion.dead:
		strength = maxf(0.0, strength - delta / 0.9)
	else:
		_age += delta
		_wait -= delta
		_burn -= delta
		if steady or burns_on:
			_burn = 1.0
		elif _wait <= 0.0:
			_burn = randf_range(0.35, 0.9)
			_wait = _burn + randf_range(1.8, 4.5)
		if struck:
			_burn = maxf(_burn, 0.25)
		var full := 1.35 if struck else 1.0
		if steady or burns_on:
			full *= 0.85 + 0.22 * sin(_age * 9.0) * sin(_age * 5.3 + 1.0) + 0.14 * sin(_age * 23.0)
		# It shoots out at once and dies down slower.
		strength = lerpf(strength, full, 1.0 - exp(-delta * 16.0)) if _burn > 0.0 else lerpf(strength, 0.0, 1.0 - exp(-delta * 6.0))
	visible = strength > 0.01
	set_instance_shader_parameter("drift", Vector4(drift.x, drift.y, drift.z, strength))
