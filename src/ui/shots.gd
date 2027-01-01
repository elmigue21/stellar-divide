class_name Shots
extends Node3D
## Draws what comes out of weapons: tracers, flames, beams, rockets, spores, vines and the rest, and
## what they do where they land. data/weapons.json says which weapon each unit has.
## Only for show: the host has already dealt the damage.

const SHADER := preload("res://src/ui/shots.gdshader")
## How many bits can be in the air. Past this the oldest vanish.
const ROOM := 6144
const LAMPS := 6
## The kinds of bit, as the shader numbers them.
const GLOW := 0
const STAR := 1
const SMOKE := 2
const FIRE := 3
const LEAF := 4
const RING := 5
const CRESCENT := 6
const STREAK := 7
const SOLID := 8
const THORN := 9
const BEAM := 10
const BOLT := 11
const VINE := 12

const SOOT := Color(0.16, 0.15, 0.15)
const HAZE := Color(0.55, 0.53, 0.5)
const DUST := Color(0.42, 0.33, 0.22)
## How sharply lobbed things fall.
const FALL := 16.0

## Turned down in big fights, to keep them smooth.
var detail := 1.0
## How many bits have been drawn so far.
var drawn := 0
var clock := 0.0
var _bits := MultiMesh.new()
var _paint := ShaderMaterial.new()
## Things to do later: [when, what].
var _due: Array[Array] = []
var _lamps: Array[OmniLight3D] = []
var _next_lamp := 0


func _init() -> void:
	_bits.transform_format = MultiMesh.TRANSFORM_3D
	_bits.use_colors = true
	_bits.use_custom_data = true
	_bits.mesh = QuadMesh.new()
	_bits.instance_count = ROOM
	_bits.custom_aabb = AABB(Vector3.ONE * -1000.0, Vector3.ONE * 2000.0)
	for i in ROOM:
		_bits.set_instance_transform(i, Transform3D(Vector3.ZERO, Vector3(-100, 1, 0), Vector3.ZERO, Vector3.ZERO))
	_paint.shader = SHADER
	var cloud := MultiMeshInstance3D.new()
	cloud.multimesh = _bits
	cloud.material_override = _paint
	cloud.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(cloud)
	for i in LAMPS:
		var lamp := OmniLight3D.new()
		lamp.visible = false
		_lamps.append(lamp)
		add_child(lamp)


func _process(delta: float) -> void:
	step(delta)


func step(delta: float) -> void:
	clock += delta
	_paint.set_shader_parameter("clock", clock)
	if not _due.is_empty():
		var now := _due.filter(func(job: Array) -> bool: return job[0] <= clock)
		_due = _due.filter(func(job: Array) -> bool: return job[0] > clock)
		for job in now:
			job[1].call()
	for lamp in _lamps:
		if lamp.visible:
			lamp.light_energy -= lamp.get_meta("fade") * delta
			lamp.visible = lamp.light_energy > 0.0


## Whether anything is still waiting to be fired.
func busy() -> bool:
	return not _due.is_empty()


## Fires a weapon from whoever holds it at a point.
func fire(view: EntityView, weapon: Dictionary, to: Vector3) -> void:
	if weapon.has("hit"):
		_strike(view, weapon, to)
	if not weapon.has("shot"):
		return
	var rounds: int = weapon.get("rounds", 1)
	_round(view, weapon, to, 0)
	for i in range(1, rounds):
		_later(i * float(weapon.gap), func() -> void:
			# Whoever falls stops shooting.
			if is_instance_valid(view) and not view.is_dying():
				_round(view, weapon, to, i))


func _later(seconds: float, what: Callable) -> void:
	_due.append([clock + seconds, what])


## Seconds until a round gets there. The damage is already done, so it never dawdles.
static func flight(weapon: Dictionary, distance: float) -> float:
	return clampf(distance / float(weapon.get("speed", 1000.0)), 0.02, 0.7)


## Seconds from the muzzle to where a round lands. Lobbed things sail for a while even over a short way.
static func travel(weapon: Dictionary, from: Vector3, to: Vector3) -> float:
	var time := flight(weapon, from.distance_to(to))
	if weapon.has("arc"):
		return clampf(from.distance_to(to) / float(weapon.speed), 0.35, weapon.arc)  # A siege shot climbs high and takes its time.
	return clampf(time, 0.25, 0.7) if weapon.get("shot") == "lob" else time


func _round(view: EntityView, weapon: Dictionary, target: Vector3, i: int) -> void:
	var from := view.muzzle(i)
	var ground := view.position.y
	var color := Color(weapon.get("color", "ffffff"))
	var size: float = weapon.get("size", 1.0)
	var spread: float = weapon.get("spread", 0.0)
	var to := target + (_scatter() * spread if i > 0 else Vector3.ZERO)
	var way := to - from
	var ahead := way.normalized()
	var time := travel(weapon, from, to)
	match weapon.shot:
		"bullet":
			_bit(STAR, from + ahead * 0.1, ahead, color, 0.06, 0.28 * size, 0.34 * size, {bright = 1.4})
			_bit(STREAK, from, way / time, color, time, 0.07 * size, 0.07 * size, {long = 0.65})
			_sparks(to, -ahead, color, 3, time)
			if i % 4 == 0:
				_shine(from, color, 1.2)
				_puff(to, HAZE, 0.3 * size, 1, time)
		"pellets":
			_bit(STAR, from + ahead * 0.2, ahead, color, 0.09, 0.5, 0.65, {bright = 1.6})
			for n in _some(int(weapon.count)):
				var stray := way + _scatter() * way.length() * 0.14
				_bit(STREAK, from, stray / time, color, time, 0.06, 0.05, {long = 0.35})
			_bit(FIRE, from, ahead * 5.0, color, 0.22, 0.15, 0.45, {drag = 5.0})
			_puff(from + ahead * 0.3, SOOT if weapon.has("smoke") else HAZE, 0.6, 3 if weapon.has("smoke") else 2)
			_sparks(to, -ahead, color, 6, time)
			_shine(from, color, 2.0)
		"musket":
			_bit(STAR, from + ahead * 0.15, ahead, color, 0.08, 0.45 * size, 0.55 * size, {bright = 1.6})
			_bit(STREAK, from, way / time, color, time, 0.1 * size, 0.1 * size, {long = 0.9 * size})
			# Black powder: a rolling cloud, and a thread of smoke along the way.
			for n in _some(4):
				_bit(SMOKE, from + ahead * 0.2 * n, ahead * (3.5 - n * 0.6) + _scatter() * 0.5, HAZE, 0.9, 0.16, 0.55 * size, {drag = 3.5})
			for n in _some(int(way.length() * size)):
				_bit(SMOKE, from + way * randf(), _scatter() * 0.15, HAZE, 0.6 * size, 0.05, 0.16, {})
			_sparks(to, -ahead, color, 5, time)
			_puff(to, DUST, 0.4 * size, 2, time)
			_shine(from, color, 2.2)
		"beam", "rail":
			_bit(BEAM, from, way, color, 0.28, 0.2 * size, 0.2 * size, {bright = 1.8})
			_bit(STAR, from, ahead, color, 0.12, 0.4 * size, 0.5 * size, {bright = 1.8})
			_bit(GLOW, to, Vector3.ZERO, color, 0.25, 0.7 * size, 0.3, {bright = 1.5})
			_sparks(to, -ahead, color, 7)
			if weapon.shot == "rail":
				# Rings of charge wind around where it went, drifting apart.
				var side := ahead.cross(Vector3.UP).normalized()
				var up := side.cross(ahead)
				var turns := _some(int(way.length() * 5.0))
				for n in turns:
					var a := n * 0.75
					var out := side * cos(a) + up * sin(a)
					_bit(GLOW, from + way * n / turns + out * 0.13, out * 0.5, color, 0.35 + 0.25 * n / turns, 0.13, 0.05, {drag = 2.0})
				_bit(RING, Vector3(to.x, ground + 0.08, to.z), Vector3.ZERO, color, 0.3, 0.2, 0.9, {})
			_shine(from, color, 2.0)
			_shine(to, color, 2.0)
		"flames":
			# The nozzle sweeps with the body.
			var swing := UnitMotion.sweep(float(i) / float(weapon.rounds))
			ahead = ahead.rotated(Vector3.UP, swing)
			var reach := maxf(way.length(), 2.0) + 0.8
			for n in maxi(1, roundi(3.0 * detail)):
				var life := randf_range(0.42, 0.6)
				var drag := 1.6
				var pace := reach * drag / (1.0 - exp(-drag * life))
				_bit(FIRE, from + ahead * randf() * 0.7, (ahead + _scatter() * 0.09) * pace, color, life, 0.16, randf_range(0.65, 1.0), {drag = drag, fall = -2.0, bright = 0.95})
			if i % 3 == 0:
				_bit(STREAK, from, (ahead + _scatter() * 0.15) * 13.0, color, 0.5, 0.04, 0.03, {long = 0.15, drag = 1.0, fall = 4.0})
				_shine(from + ahead * reach * 0.6, color, 1.6)
			if i % 6 == 3:
				_bit(SMOKE, to + _scatter() * 0.6, Vector3.UP * 1.6, SOOT, 1.0, 0.35, 0.9, {after = 0.3, drag = 1.0})
				_bit(FIRE, Vector3(to.x, ground + 0.15, to.z) + _scatter() * 0.7, Vector3.UP * 0.6, color, 0.7, 0.3, 0.45, {after = 0.35})
		"rocket":
			_bit(SOLID, from, way / time, Color("c9ccd2").lerp(color, 0.25), time, 0.11 * size, 0.11 * size, {long = 0.36 * size})
			_bit(GLOW, from - ahead * 0.35 * size, way / time, color, time, 0.45 * size, 0.45 * size, {bright = 1.8})
			_puff(from - ahead * 0.9, HAZE, 0.6 * size, 3)
			_bit(STAR, from, ahead, color, 0.1, 0.5 * size, 0.6 * size, {bright = 1.5})
			var wobble: float = weapon.get("wobble", 0.0)
			var steps := _some(int(way.length() * 2.6))
			for n in steps:
				var along := (n + randf()) / steps
				var off := (Vector3.UP * sin(along * 15.0) + ahead.cross(Vector3.UP) * cos(along * 15.0)) * wobble * 0.6
				_bit(SMOKE, from + way * along + off, _scatter() * 0.3, SOOT if wobble > 0.0 else HAZE, 0.75, 0.1 * size, 0.34 * size, {after = time * along})
				if n % 2 == 0:
					_bit(FIRE, from + way * along - ahead * 0.3 + off, -ahead, color, 0.18, 0.16 * size, 0.08, {after = time * along})
			_blast(to, ground, color, 1.0 * size, "fire", time)
		"shell":
			_bit(STAR, from + ahead * 0.2 * size, ahead, color, 0.1, 0.65 * size, 0.85 * size, {bright = 1.7})
			_bit(FIRE, from, ahead * 6.0, color, 0.25, 0.2 * size, 0.55 * size, {drag = 5.0})
			_puff(from + ahead * 0.4, HAZE, 0.6 * size, 3)
			_bit(STREAK, from, way / time, color, time, 0.2 * size, 0.2 * size, {long = 0.8 * size, bright = 1.3})
			_bit(GLOW, from, way / time, color, time, 0.38 * size, 0.38 * size, {bright = 1.4})
			_shine(from, color, 2.5)
			_blast(to, ground, color, 0.95 * size, weapon.burst, time)
		"lob":
			var toss := way / time + Vector3.UP * 0.5 * FALL * time
			var fiery: bool = weapon.burst == "fire"
			_bit(SOLID, from, toss, Color("3a3633") if fiery else color, time, 0.13 * size, 0.13 * size, {long = 0.15 * size, fall = FALL})
			_bit(GLOW, from, toss, color, time, 0.36 * size, 0.36 * size, {fall = FALL, bright = 0.9})
			_puff(from, HAZE if fiery else color.darkened(0.2), 0.45 * size, 2)
			for n in _some(8):
				var t := time * (n + 0.5) / 8.0
				var spot := from + toss * t + Vector3.DOWN * 0.5 * FALL * t * t
				if weapon.burst == "petal":
					_bit(LEAF, spot, _scatter(), color, 0.6, 0.09, 0.07, {after = t, fall = 1.5})
				else:
					_bit(SMOKE, spot, _scatter() * 0.2, HAZE if fiery else color, 0.45, 0.08 * size, 0.2 * size, {after = t})
			_blast(to, ground, color, 0.8 * size, weapon.burst, time)
		"arrow":
			_bit(THORN, from, way / time, color, time, 0.07 * size, 0.07 * size, {long = 0.75 * size, bright = 1.3})
			_bit(GLOW, from, way / time, color, time, 0.24 * size, 0.24 * size, {})
			for n in _some(int(way.length())):
				var along := randf()
				_bit(LEAF, from + way * along, _scatter() * 0.6, color.lightened(0.15), 0.6, 0.09, 0.06, {after = time * along, fall = 3.0})
			_sparks(to, -ahead, color, 4, time)
			# Vines spring up around whatever it hits and hold it back.
			var foot := Vector3(to.x, ground + 0.05, to.z)
			for n in 4:
				var out := Vector3.RIGHT.rotated(Vector3.UP, TAU * (n + randf() * 0.5) / 4.0)
				_bit(VINE, foot + out * 0.55, Vector3.UP * 1.1 * size - out * 0.4, color.darkened(0.25), 0.8, 0.26 * size, 0.2 * size, {after = time})
		"thorns":
			_bit(THORN, from, way / time, color, time, 0.09 * size, 0.09 * size, {long = 0.45 * size})
			_bit(LEAF, from, ahead * 2.0 + _scatter(), color, 0.5, 0.1, 0.08, {fall = 5.0})
			_sparks(to, -ahead, color, 2, time)
			_puff(to, DUST, 0.35, 1, time)
		"bolt":
			for n in 2:
				_bit(BOLT, from, way, color, 0.3, 0.7 * size, 0.7 * size, {bright = 1.6 - n * 0.7, after = n * 0.05})
			_bit(GLOW, from, Vector3.ZERO, color, 0.3, 0.8 * size, 0.4, {bright = 1.6})
			_bit(GLOW, to, Vector3.ZERO, color, 0.35, 1.1 * size, 0.4, {bright = 1.6})
			_sparks(to, Vector3.UP, color, 9)
			_shine(from, color, 2.5)
			_shine(to, color, 2.5)
		"flak":
			_bit(STAR, from + ahead * 0.1, ahead, color, 0.07, 0.4, 0.5, {bright = 1.5})
			_bit(STREAK, from, way / time, color, time, 0.09, 0.09, {long = 0.7})
			_bit(STAR, to, ahead, color, 0.12, 0.4, 0.8, {after = time, bright = 1.4})
			_puff(to, SOOT, 0.7, 3, time)
			_sparks(to, Vector3.UP, color, 5, time)


## The blow of a giant, seen where it lands.
func _strike(view: EntityView, weapon: Dictionary, to: Vector3) -> void:
	var color := Color(weapon.color)
	var size: float = weapon.size
	var ahead := Vector3(to.x - view.position.x, 0, to.z - view.position.z).normalized()
	if weapon.hit == "smash":
		_blast(to - ahead * 0.3, view.position.y, color, size, "rock", 0.0)
	elif weapon.hit == "shock":
		# The charge leaps over and crawls to the ground.
		for n in 3:
			_bit(BOLT, to + _scatter() * 0.15, (_scatter() + Vector3.DOWN) * 0.8 * size, color, 0.16, 0.4 * size, 0.4 * size, {bright = 1.7, after = n * 0.05})
		_bit(GLOW, to, Vector3.ZERO, color, 0.22, 1.0 * size, 0.4 * size, {bright = 1.6})
	else:
		_bit(CRESCENT, to - ahead * 0.7, ahead * 1.5, color, 0.16, size * 0.7, size, {bright = 1.4})
		_bit(STAR, to, ahead, color, 0.14, 0.5 * size, 0.8 * size, {bright = 1.4})
	_sparks(to, -ahead + Vector3.UP * 0.5, color, 9)
	_shine(to, color, 2.0)


## Something going off, in the way its kind does.
func _blast(at: Vector3, ground: float, color: Color, size: float, kind: String, after: float) -> void:
	var floor_ := Vector3(at.x, ground + 0.08, at.z)
	match kind:
		"spore":
			for n in _some(7):
				_bit(SMOKE, at, _scatter() * 3.0 * size, color.darkened(randf() * 0.35), randf_range(0.7, 1.2), 0.2 * size, 0.7 * size, {after = after, drag = 3.5, fall = -0.6})
			for n in _some(8):
				_bit(GLOW, at, _scatter() * 3.0, color, 0.9, 0.1, 0.05, {after = after, drag = 2.5, fall = -0.8, bright = 1.3})
			_bit(RING, floor_, Vector3.ZERO, color, 0.4, 0.2, 1.3 * size, {after = after, bright = 0.7})
		"petal":
			_bit(STAR, at, Vector3.ZERO, color, 0.16, 0.5 * size, 1.3 * size, {after = after, bright = 1.3})
			for n in _some(12):
				_bit(LEAF, at, _scatter() * 5.0 + Vector3.UP * 2.0, color.lightened(randf() * 0.4), randf_range(0.7, 1.1), 0.17 * size, 0.12 * size, {after = after, drag = 2.5, fall = 5.0})
			_puff(at, color.lightened(0.3), 0.8 * size, 3, after)
			_bit(RING, floor_, Vector3.ZERO, color, 0.35, 0.3, 1.8 * size, {after = after})
		"plasma":
			_bit(GLOW, at, Vector3.ZERO, color, 0.35, 1.5 * size, 0.5, {after = after, bright = 1.7})
			_bit(STAR, at, Vector3.ZERO, color, 0.16, 0.7 * size, 1.3 * size, {after = after, bright = 1.5})
			_bit(RING, floor_, Vector3.ZERO, color, 0.4, 0.3, 1.9 * size, {after = after, bright = 1.4})
			_sparks(at, Vector3.UP, color, 10, after)
			_puff(at, HAZE, 0.7 * size, 2, after)
		"rock":
			_bit(RING, floor_, Vector3.ZERO, color, 0.4, 0.3, 1.9 * size, {after = after, bright = 1.5})
			for n in _some(7):
				_bit(SOLID, floor_, _scatter() * 3.0 + Vector3.UP * 5.5, DUST, 0.7, 0.13, 0.1, {after = after, long = 0.14, fall = 16.0})
			_puff(floor_, DUST, 0.9 * size, 4, after)
			_sparks(floor_, Vector3.UP, color, 6, after)
		_:
			_bit(STAR, at, Vector3.ZERO, color, 0.12, 0.7 * size, 1.5 * size, {after = after, bright = 1.7})
			for n in _some(6):
				_bit(FIRE, at, _scatter() * 3.5 * size + Vector3.UP, color, randf_range(0.35, 0.6), 0.3 * size, 0.85 * size, {after = after, drag = 4.0, bright = 1.3})
			for n in _some(4):
				_bit(SMOKE, at, _scatter() * 1.5 + Vector3.UP * 1.8, SOOT, randf_range(0.9, 1.4), 0.3 * size, 0.95 * size, {after = after + 0.12, drag = 1.5})
			_bit(RING, floor_, Vector3.ZERO, color, 0.3, 0.3, 1.8 * size, {after = after})
			_sparks(at, Vector3.UP, color, 7, after)
	_later(after, _shine.bind(at, color, 1.5 + 1.5 * size))


## What comes out of a building at work: steam, smoke, sparks, spores or a burst of flame.
func fume(what: StringName, at: Vector3) -> void:
	match what:
		&"steam":
			_bit(SMOKE, at, Vector3(randf_range(-0.2, 0.3), 1.5, randf_range(-0.2, 0.2)), Color(0.82, 0.86, 0.9), 1.3, 0.18, 0.75, {drag = 0.9})
		&"smoke":
			_bit(SMOKE, at, Vector3(randf_range(0.0, 0.4), 1.3, randf_range(-0.2, 0.2)), SOOT, 1.9, 0.22, 0.95, {drag = 0.6})
		&"sparks":
			_sparks(at, Vector3.UP, Color(1.0, 0.72, 0.3), 8)
			_bit(GLOW, at, Vector3.ZERO, Color(1.0, 0.62, 0.25), 0.25, 0.8, 0.3, {bright = 1.5})
		&"spores":
			_bit(GLOW, at + _scatter() * 0.35, Vector3(randf_range(-0.3, 0.3), 0.6, randf_range(-0.3, 0.3)), Color(0.7, 1.0, 0.5), 2.2, 0.13, 0.05, {drag = 0.4, bright = 1.3})
		&"flames":
			for n in 4:
				_bit(FIRE, at, Vector3.UP * 2.4 + _scatter() * 0.5, Color(1.0, 0.5, 0.15), 0.45, 0.25, 0.6, {after = n * 0.05, drag = 1.5, bright = 1.3})
			_shine(at, Color(1.0, 0.5, 0.15), 1.6)


## An aircraft hits the ground: machines go up in fire, creatures in a cloud of light.
func crash(at: Vector3, radius: float, alive: bool) -> void:
	quake(at, radius, 1.0)
	_blast(at + Vector3.UP * 0.4, at.y, Color("b08cff") if alive else Color("ff8a3a"), radius * 1.3, "spore" if alive else "fire", 0.0)


## Something heavy tears loose or comes down: dirt flies up all around it and dust rolls away.
func quake(at: Vector3, radius: float, strength: float) -> void:
	for n in _some(roundi(14 * strength)):
		var way := Vector3.RIGHT.rotated(Vector3.UP, n * 2.4 + randf() * 0.5)
		var rim := at + way * radius * randf_range(0.8, 1.05) + Vector3.UP * 0.08
		if n % 2 == 0:
			_bit(SMOKE, rim, way * 1.6 * strength + Vector3.UP * 0.5, DUST.lightened(0.15), randf_range(0.7, 1.2), 0.25, 0.9 * strength, {drag = 2.2})
		else:
			_bit(SOLID, rim, way * randf_range(0.8, 2.0) + Vector3.UP * randf_range(2.5, 4.5) * strength, DUST, 0.6, 0.11, 0.09, {long = 0.12, fall = 13.0})


func _sparks(at: Vector3, way: Vector3, color: Color, count: int, after := 0.0) -> void:
	for n in _some(count):
		_bit(STREAK, at, (way + _scatter() * 0.9) * randf_range(3.0, 6.5), color, randf_range(0.2, 0.4), 0.05, 0.03, {after = after, long = 0.16, fall = 12.0, drag = 1.0})


func _puff(at: Vector3, color: Color, size: float, count: int, after := 0.0) -> void:
	for n in _some(count):
		_bit(SMOKE, at, _scatter() * 1.1 + Vector3.UP * 0.6, color, randf_range(0.6, 0.95), size * 0.35, size, {after = after, drag = 2.0})


## Lights up what is around for a moment.
func _shine(at: Vector3, color: Color, energy: float) -> void:
	var lamp := _lamps[_next_lamp]
	_next_lamp = (_next_lamp + 1) % LAMPS
	lamp.position = at + Vector3.UP * 0.4
	lamp.light_color = color
	lamp.omni_range = 3.0 + energy
	lamp.light_energy = energy
	lamp.set_meta("fade", energy / 0.16)
	lamp.visible = true


func _some(count: int) -> int:
	return maxi(1, ceili(count * detail))


static func _scatter() -> Vector3:
	return Vector3(randf_range(-1, 1), randf_range(-1, 1), randf_range(-1, 1))


## Adds one bit. `extra` may hold after, drag, fall, long and bright.
func _bit(kind: int, at: Vector3, velocity: Vector3, color: Color, life: float, size: float, end_size: float, extra: Dictionary) -> void:
	var i := drawn % ROOM
	drawn += 1
	_bits.set_instance_transform(i, Transform3D(velocity, Vector3(clock + extra.get("after", 0.0), life, kind),
			Vector3(size, end_size, extra.get("fall", 0.0)), at))
	_bits.set_instance_color(i, color.srgb_to_linear())
	_bits.set_instance_custom_data(i, Color(extra.get("drag", 0.0), randf(), extra.get("long", 0.2), extra.get("bright", 1.0)))
