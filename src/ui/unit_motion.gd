class_name UnitMotion
extends RefCounted
## Moves a unit's model by the principles of animation: it winds up before it strikes, plants its
## feet, leans into a run and overshoots when it stops, breathes when idle, and heavier things
## move slower. Models face +x, with the left at -z.

const FIGURE := preload("res://src/ui/figure.gdshader")
const LEAF := preload("res://src/ui/figure_leaf.gdshader")
## How heavily each class moves, from 0 to 1.
const WEIGHT := {"worker": 0.0, "light": 0.05, "heavy": 0.45, "mech": 1.0}
const MELEE_REACH := 2.5
const ALERT_SECONDS := 1.6
const FALL := 1.0
const SINK := 1.4
## How far over something on all fours rolls when it dies.
const ROLL := 1.4
## How far over a limp stalk hangs.
const WILT := 1.15
## The share of a root's cycle that it holds the ground, as figure.gdshaderinc has it.
const ROOT_HOLD := 0.5

## Poses are [arm raise, arm sweep, twist, lean, push, crouch, other arm]; push and crouch are
## shares of the leg. Each attack is a wind-up pose and a strike pose. An eighth number rolls the
## wrist of an arm with a blade, so that the edge leads: a lot for a sideways blow, hardly for one from above.
const CHOP := [[2.5, -0.25, -0.55, 0.22, -0.16, 0.1, -0.5, 0.28], [0.25, 0.3, 0.5, -0.42, 0.42, 0.24, 0.45, -0.04]]
const SLASH := [[1.35, -1.25, -0.75, 0.08, -0.1, 0.12, 0.5, 0.9], [1.15, 1.0, 0.75, -0.24, 0.36, 0.18, -0.55, 1.0]]
const THRUST := [[-0.75, -0.1, -0.6, 0.1, -0.2, 0.16, 0.6], [1.35, 0.15, 0.65, -0.32, 0.48, 0.16, -0.4]]
const BITE := [[0.35, 0.0, 0.0, 0.34, -0.34, 0.16, 0.35], [-0.3, 0.0, 0.0, -0.5, 0.62, 0.05, -0.3]]
## Hauling on a rope: reaching out along it, and leaning back with all its weight.
const HAUL := [[1.45, 0.0, 0.25, -0.34, 0.3, 0.12, 1.3], [0.7, 0.0, -0.3, 0.42, -0.5, 0.34, 0.6]]
const HAUL_SECONDS := 1.7
const MOVES := {"chop": CHOP, "slash": SLASH, "thrust": THRUST, "bite": BITE}
## Ways to shoot: the wind-up pose, the pose as it goes off, seconds of wind-up and of recovery,
## how much it shakes while firing, and how much the body swells first.
const AIMS := {
	"rifle": [[-0.05, 0.0, -0.05, -0.05, 0.03, 0.06, 0.0], [0.17, 0.0, 0.08, 0.16, -0.2, 0.05, -0.08], 0.14, 0.4, 0.3, 0.0],
	"snipe": [[-0.03, 0.0, -0.16, -0.16, 0.08, 0.2, 0.0], [0.2, 0.0, 0.16, 0.18, -0.34, 0.1, -0.15], 0.3, 0.6, 0.0, 0.0],
	"stream": [[0.05, 0.0, -0.1, 0.08, -0.1, 0.16, 0.05], [0.04, 0.0, 0.05, -0.14, 0.05, 0.2, 0.04], 0.18, 0.4, 1.0, 0.0],
	"pump": [[-0.12, 0.0, -0.2, -0.12, 0.1, 0.12, 0.1], [0.4, 0.0, 0.3, 0.2, -0.3, 0.08, -0.3], 0.16, 0.45, 0.0, 0.0],
	"hose": [[0.1, 0.0, -0.3, 0.2, -0.22, 0.12, 0.0], [0.0, 0.0, 0.0, -0.2, 0.24, 0.2, 0.0], 0.22, 0.4, 0.35, 0.0],
	"launch": [[0.05, 0.0, -0.12, -0.14, 0.08, 0.26, 0.2], [0.15, 0.0, 0.12, 0.22, -0.4, 0.12, -0.3], 0.24, 0.55, 0.0, 0.0],
	"lob": [[-0.5, 0.0, -0.35, -0.2, -0.05, 0.32, -0.4], [0.9, 0.0, 0.4, 0.24, 0.08, -0.05, 0.6], 0.24, 0.5, 0.0, 0.1],
	"puff": [[-0.4, 0.0, 0.0, 0.3, -0.22, 0.05, -0.4], [0.6, 0.0, 0.0, -0.36, 0.3, 0.16, 0.6], 0.26, 0.45, 0.0, 0.16],
	"bow": [[0.06, 0.0, -0.2, 0.12, -0.12, 0.16, 0.06], [-0.7, -0.5, 0.16, 0.08, -0.2, 0.06, -0.14], 0.32, 0.5, 0.0, 0.0],
	"cast": [[1.9, -0.6, -0.7, 0.24, -0.2, 0.08, -0.6], [1.2, 0.3, 0.6, -0.3, 0.34, 0.14, 0.7], 0.28, 0.5, 0.0, 0.0],
	"cannon": [[-0.05, 0.0, 0.0, -0.08, 0.06, 0.1, -0.05], [0.16, 0.0, 0.05, 0.1, -0.34, 0.12, 0.16], 0.16, 0.55, 0.0, 0.0],
	"barrage": [[-0.1, 0.0, 0.0, -0.14, 0.05, 0.22, -0.1], [0.3, 0.0, 0.0, 0.2, -0.22, 0.14, 0.3], 0.22, 0.5, 0.7, 0.05],
}

static var _paints: Dictionary[Material, ShaderMaterial] = {}

var weight := 0.0
var melee := false
## Where in the step cycle it is: 0 is the left foot landing.
var phase := 0.0
## The upper body's bend: twist, lean and tilt.
var torso := Vector3.ZERO
var dead := false
## Its work is pulling on a rope instead of swinging a tool.
var hauling := false
## Its cape, beard and the like.
var loose: LooseParts

var _model: Node3D
var _body: MeshInstance3D
var _arms: Array[Node3D] = [null, null]
var _turret: Node3D
var _legs: Array[MeshInstance3D] = [null, null]
var _bends: Array[LegJoints] = [null, null]
var _rest: Dictionary[Node3D, Transform3D] = {}
var _leg := 0.5
var _tall := 1.0
var _waist := 0.5
var _shoulder := 0.8
## How far forwards each leg reaches, as an angle.
var _swings: Array[float] = [0.0, 0.0]
var _seed := 0.0
var _age := 0.0
var _cooldown := 1.0
var _has_legs := false
## How much it is walking, 0 to 1, and its speed at the last update.
var _going := 0.0
var _speed := 0.0
var _alert := 0.0
## [value, speed] pairs that overshoot and settle.
var _lean := Vector2.ZERO
var _sway := Vector2.ZERO
var _squash := Vector2.ZERO
## The attack under way: seconds into it, or -1. `_let_go` once the blow has really been struck.
var _act := -1.0
var _let_go := false
var _loosed := false
var _attack: Array = CHOP
## How it swings the tool it digs and builds with.
var _labour: Array = CHOP
var _moves: Array = ["chop", "slash", "thrust"]
## How it shoots, from AIMS, or empty for blades and fists.
var _aiming: Array = []
## Seconds it goes on shooting, for weapons that fire many rounds, and seconds between them.
var _hold := 0.0
var _gap := 0.0
var _sweeps := false
var _throws := false
## A blade in each hand.
var _pair := false
var _main_arm := 1
## Holds its weapon in the right hand only.
var _armed := false
## How far its wrist turns for the edge to lead a slash: more for a blade that points down.
var _wrist := 1.0
## Mesh of an arm -> its far end.
static var _tips := {}
var _strikes := 0
var _since_strike := 100.0
var _work := 0.0
var _landed := 0
var _death := 0.0
var _fall_side := 1.0
## Walks on its hands too, so it falls onto its side.
var _on_fours := false
## How high it has to lie for nothing to stick through the ground.
var _lying := 0.0
## Creeps on roots instead of walking: how far out they hold the ground, or 0 for legs.
var _roots := 0.0
## How far what it carries turns as it falls, so as to lie on the ground instead of in it.
var _droop := 0.4
static var _droops := {}


func _init(model: Node3D, def: Dictionary, height: float, seed_value: int, weapon := {}) -> void:
	_model = model
	_tall = height
	_seed = fmod(seed_value * 1.618, 10.0)
	_age = _seed
	weight = WEIGHT.get(def.get("class", ""), 0.3)
	_moves = weapon.get("moves", _moves)
	_pair = weapon.get("pair", false)
	# Some reach far with a blade or a fist, and some shoot from close by.
	melee = weapon.has("moves") or not weapon.has("pose") and def.get("range", 1.0) <= MELEE_REACH
	if not melee:
		_aiming = AIMS[weapon.get("pose", "rifle")]
		_gap = weapon.get("gap", 0.0)
		_hold = _gap * (weapon.get("rounds", 1) - 1)
		_sweeps = weapon.get("pose") == "hose"
		_throws = weapon.get("pose") in ["cast", "lob", "puff"]
	_cooldown = def.get("cooldown", 1.0)
	_body = model.find_child("Body", true, false)
	_turret = model.find_child("Turret", true, false)
	_arms = [model.find_child("ArmL", true, false), model.find_child("ArmR", true, false)]
	if melee and _arms[0] is MeshInstance3D and _arms[1] is MeshInstance3D:
		_armed = not _pair and _tip_of(_arms[1]).length() > _tip_of(_arms[0]).length() * 1.3
	if melee and _arms[1] is MeshInstance3D:
		_wrist = clampf(1.3 - 0.9 * _tip_of(_arms[1]).normalized().y, 1.0, 1.7)
	_legs = [model.find_child("LegL", true, false), model.find_child("LegR", true, false)]
	_has_legs = _legs[0] != null and _legs[1] != null
	for part: Node3D in [_body, _turret, _arms[0], _arms[1], _legs[0], _legs[1]]:
		if part != null:
			_rest[part] = part.transform
	_leg = maxf(0.2, _rest[_legs[0]].origin.y) if _has_legs else height * 0.35
	_waist = _leg * 1.02
	var shoulder := height * 0.75
	for part: Node3D in [_arms[0], _arms[1], _turret]:
		if part != null:
			shoulder = minf(shoulder, _rest[part].origin.y)
	shoulder = maxf(shoulder * 0.97, _waist + height * 0.06)
	_shoulder = shoulder
	for part in model.find_children("*", "MeshInstance3D", true, false):
		for i: int in part.mesh.get_surface_count():
			part.set_surface_override_material(i, _figure_paint(part.get_active_material(i)))
	if _body != null:
		_body.set_instance_shader_parameter("build", Vector4(_waist, shoulder, height * 0.24, _rest[_body].origin.y))
	_on_fours = _has_legs and _arms[1] is MeshInstance3D and _rest[_arms[1]].origin.y + _arms[1].mesh.get_aabb().position.y < height * 0.05
	loose = LooseParts.new(model)
	if _has_legs:
		# Legs stand; roots spread much wider than they are high.
		var box: AABB = _legs[0].mesh.get_aabb()
		if box.size.x > box.size.y * 2.0:
			_roots = 0.6 * maxf(-box.position.x, box.end.x)
	for i in 2:
		if _legs[i] != null:
			_bends[i] = LegJoints.of(_legs[i].mesh)
			_legs[i].set_instance_shader_parameter("build", Vector4(_bends[i].soft, _bends[i].knee.x, _bends[i].ankle.x, _bends[i].knee.y))


## The same look as a material from a model file, but able to bend.
static func _figure_paint(from: Material) -> Material:
	if not from is StandardMaterial3D:
		return from
	if not _paints.has(from):
		var look := from as StandardMaterial3D
		var paint := ShaderMaterial.new()
		paint.shader = LEAF if look.cull_mode == BaseMaterial3D.CULL_DISABLED else FIGURE
		paint.set_shader_parameter("albedo", look.albedo_color)
		paint.set_shader_parameter("albedo_map", look.albedo_texture)
		paint.set_shader_parameter("metallic", look.metallic)
		paint.set_shader_parameter("roughness", look.roughness)
		paint.set_shader_parameter("orm_map", look.roughness_texture)
		if look.normal_enabled:
			paint.set_shader_parameter("normal_map", look.normal_texture)
			paint.set_shader_parameter("bump", look.normal_scale)
		if look.emission_enabled:
			# A picture alone glows in its own colours.
			paint.set_shader_parameter("glow", look.emission if look.emission != Color.BLACK or look.emission_texture == null else Color.WHITE)
			paint.set_shader_parameter("glow_map", look.emission_texture)
			paint.set_shader_parameter("glow_energy", look.emission_energy_multiplier)
		if look.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED:
			paint.set_shader_parameter("cutoff", look.alpha_scissor_threshold)
		_paints[from] = paint
	return _paints[from]


# --- What happens to it ---

## It has just attacked. A wind-up that was already under way goes straight into the blow.
func strike() -> void:
	if _act < 0.0:
		_begin_attack()
	_let_go = true
	_since_strike = 0.0
	_alert = ALERT_SECONDS


## It has just been hit.
func flinch(strength: float) -> void:
	var give := clampf(strength, 0.15, 1.0) * (1.0 - 0.65 * weight)
	_lean.y += 3.2 * give
	_sway.y += 2.5 * give * (1.0 if fmod(_age * 7.0, 2.0) < 1.0 else -1.0)
	_squash.y -= 1.2 * give


func die() -> void:
	dead = true
	_fall_side = 1.0 if fmod(_seed * 3.0, 2.0) < 1.3 else -1.0
	if _on_fours:
		_lying = -_lowest(Basis(Vector3.RIGHT, ROLL * _fall_side))
	elif _turret is MeshInstance3D:
		_droop = _find_droop()


## The least turn of what it carries that keeps it out of the ground once it has fallen. A limp head comes right down to it.
func _find_droop() -> float:
	var key := [_turret.mesh, _fall_side, _seed > 5.0]
	if not _droops.has(key):
		var points := PackedVector3Array()
		for i: int in _turret.mesh.get_surface_count():
			var all: PackedVector3Array = _turret.mesh.surface_get_arrays(i)[Mesh.ARRAY_VERTEX]
			for k in range(0, all.size(), 3):
				points.append(all[k])
		var was := _death
		_death = FALL
		var best := 0.4
		var least := INF
		for k in 31:
			# Outwards from its usual turn, to one side and the other.
			_droop = 0.4 + 0.1 * ceilf(k * 0.5) * (1.0 if k % 2 == 1 else -1.0)
			_fall()
			var at := _model.transform * _turret.transform
			var low := INF
			for p in points:
				low = minf(low, (at * p).y)
			var off := absf(low - 0.02) if _roots > 0.0 else maxf(0.0, -0.03 - low)
			if off < least - 0.001:
				least = off
				best = _droop
		_droops[key] = best
		_death = was
		_droop = best
		_fall()
	return _droops[key]


## The lowest point of the whole model once it is turned this way.
func _lowest(turned: Basis) -> float:
	var low := INF
	for part: Node3D in _rest:
		if part is MeshInstance3D:
			var at := Transform3D(turned) * _rest[part]
			for i: int in part.mesh.get_surface_count():
				for p: Vector3 in part.mesh.surface_get_arrays(i)[Mesh.ARRAY_VERTEX]:
					low = minf(low, (at * p).y)
	return low


## The far end of whatever an arm holds, from the shoulder.
static func _tip_of(arm: MeshInstance3D) -> Vector3:
	if not _tips.has(arm.mesh):
		var tip := Vector3.ZERO
		for i in arm.mesh.get_surface_count():
			for p: Vector3 in arm.mesh.surface_get_arrays(i)[Mesh.ARRAY_VERTEX]:
				if p.length_squared() > tip.length_squared():
					tip = p
		_tips[arm.mesh] = tip
	return _tips[arm.mesh]


## Whether it has fallen and sunk away.
func is_gone() -> bool:
	return _death >= FALL + SINK


func _begin_attack() -> void:
	_act = 0.0
	_let_go = false
	_strikes += 1
	_main_arm = 1
	_loosed = false
	_attack = _aiming
	if melee:
		var both := _arms[0] != null and _arms[1] != null
		_attack = MOVES[_moves[(_strikes + int(_seed)) % _moves.size()]]
		# Three moves and every third blow would always fall together.
		var turn := 4 if _moves.size() % 3 == 0 else 3
		_main_arm = 0 if both and not _armed and _strikes % turn == 0 else 1


## Whether the blow lands or the shot goes off right now. True once for each attack.
func lets_fly() -> bool:
	if _loosed or not _let_go:
		return false
	var spans := timing()
	# Guns go off as the kick begins, but whatever is swung or thrown leaves at the end of the swing.
	if _act >= 0.0 and _act < spans.x + (spans.y if melee or _throws else 0.0):
		return false
	_loosed = true
	return true


## What can be heard of its motion: drawing back, the blow itself, and a worker's tool coming down.
func is_winding_up() -> bool:
	return _act >= 0.0 and _act < timing().x


func is_swinging() -> bool:
	return _let_go and _act >= timing().x


func is_tool_down() -> bool:
	return _work >= 0.34 if hauling else _work * 1.05 >= 0.58


## How hard it pulls on its rope, from 0 to 1: a quick heave, a moment's hold, then it lets out slowly.
func tension() -> float:
	if _work < 0.45:
		return smoothstep(0.22, 0.45, _work)
	return 1.0 - smoothstep(0.6, 0.98, _work)


## The move it is making, for fighters.
func move() -> String:
	return _moves[(_strikes + int(_seed)) % _moves.size()]


## Which way a sweeping nozzle points, from side to side, as it goes from 0 to 1.
static func sweep(share: float) -> float:
	return 0.26 * sin(TAU * share) * (1.0 - 0.3 * share)


## Seconds of wind-up, blow and recovery. Heavy things take longer over each.
func timing() -> Vector3:
	var spans := Vector3(0.3, 0.09, 0.4) + Vector3(0.22, 0.05, 0.35) * weight if melee \
			else Vector3(_aiming[2], 0.05, _aiming[3]) + Vector3(0.12, 0.03, 0.35) * weight
	return spans * minf(1.0, (_cooldown * 0.94 - _hold) / (spans.x + spans.y + spans.z))


# --- Every frame ---

func update(delta: float, speed: float, turn: float, working: bool, aim := 0.0) -> void:
	_age += delta
	if dead:
		_die_away(delta)
		_carry_loose(delta)
		return
	var push := clampf((speed - _speed) / maxf(delta, 0.001), -12.0, 12.0)
	_speed = speed
	_going += (minf(1.0, speed) - _going) * (1.0 - exp(-delta * 11.0))
	_alert = maxf(0.0, _alert - delta)
	var alert := smoothstep(0.0, 0.5, _alert) * (1.0 - _going)
	var easy := 1.0 - 0.6 * weight
	# Starting drags the body back and stopping throws it forward, then it settles.
	_lean = _spring(_lean, lerpf(0.24, 0.1, weight) * -_going + push * 0.012 * easy, delta)
	_sway = _spring(_sway, clampf(turn * 0.05, -0.25, 0.25) * _going, delta)
	_squash = _spring(_squash, 0.0, delta)
	var pose := _action(delta, working)

	# Steps are as long as the ground covered, so planted feet stay put.
	var reach := _leg * lerpf(0.55, 0.42, weight) if _roots == 0.0 else _roots * 0.5
	var planted := lerpf(0.34, 0.6, weight) if _roots == 0.0 else ROOT_HOLD
	var before := phase
	phase = fposmod(phase + speed * delta * planted / (2.0 * reach), 1.0)
	if speed > 0.3 and int(before * 2.0) != int(phase * 2.0):
		_squash.y -= lerpf(0.35, 0.55, weight)
	var lowest := planted * 0.5 if planted < 0.5 else 0.1
	var bounce := -cos((phase - lowest) * TAU * 2.0) * _leg * lerpf(0.09, 0.045, weight) * _going
	var breath := sin(_age * lerpf(2.1, 1.2, weight))
	var idle := (1.0 - _going) * (1.0 - alert * 0.7)
	var crouch := (0.1 * _going + 0.07 * alert + 0.015 * (1.0 - breath) * idle + pose[5]) * _leg
	var shift := -cos((phase - planted * 0.5) * TAU) * _leg * lerpf(0.05, 0.13, weight) * _going \
			+ sin(_age * 0.45) * _leg * 0.05 * idle
	var hips := Vector3(pose[4] * _leg, bounce - crouch, shift)
	if not _has_legs:
		hips = Vector3(pose[4] * _leg, (0.12 + 0.1 * sin(_age * 2.2)) * _leg * 0.6, 0)
	_model.position = hips
	var stretch := clampf(_squash.x, -0.14, 0.14) + breath * 0.008 * idle
	_model.scale = Vector3(1.0 - stretch * 0.5, 1.0 + stretch, 1.0 - stretch * 0.5)

	var stride := cos(phase * TAU)
	torso = Vector3(
			pose[2] + stride * lerpf(0.26, 0.12, weight) * _going + (sin(_age * 0.6) + sin(_age * 0.37 + 2.0)) * 0.09 * idle,
			pose[3] + _lean.x - 0.07 * alert + breath * 0.015 * idle,
			_sway.x + shift / _leg * 0.5)
	if _body != null:
		_body.set_instance_shader_parameter("bend", Vector4(torso.x, torso.y, torso.z, 1.0))
	var upper := Basis(Vector3.BACK, torso.y) * Basis(Vector3.RIGHT, torso.z) * Basis(Vector3.UP, torso.x)
	# Arms trail a little behind the legs.
	var late := cos((phase - 0.07) * TAU) * _going * (0.75 if melee or _on_fours else 0.22) * easy
	# Hands that carry weight stay on the ground while the body dips.
	var planted_hands := Vector3(0.0 if melee else -hips.x, -hips.y, 0) if _on_fours else Vector3.ZERO
	for i in 2:
		if _arms[i] != null:
			var sign := 1.0 if i == 1 else -1.0
			var mine := i == _main_arm or _arms[_main_arm] == null
			var raise: float = (pose[0] if mine else pose[6]) + late * sign + breath * 0.035 * idle - _lean.y * 0.03
			var sweep: float = pose[1] * sign if mine else 0.0
			var roll: float = pose[7] * (_wrist if _attack == SLASH else 1.0) * sign if mine and (i == 1 or _pair) else 0.0
			_place(_arms[i], upper, Basis(Vector3.UP, sweep) * Basis(Vector3.BACK, raise) * Basis(Vector3.DOWN, roll), planted_hands)
	if _turret != null:
		var kick := Vector3((pose[4] * 0.6 if not melee else 0.0) * _leg, 0, 0)
		var pitch: float = pose[3] * 1.2 if melee else pose[0] * 0.35
		_place(_turret, upper, Basis(Vector3.UP, aim) * Basis(Vector3.BACK, pitch), Basis(Vector3.UP, aim) * kick)
	if _has_legs:
		for i in 2:
			if _roots > 0.0:
				_creep(i, fposmod(phase + 0.5 * i, 1.0), reach, hips)
			else:
				_step(i, fposmod(phase + 0.5 * i, 1.0), planted, reach, hips, alert)
	_carry_loose(delta)


## Loose things hang on the body, so they go wherever it bends to before they swing.
func _carry_loose(delta: float) -> void:
	var waist := Vector3(0, _waist, 0)
	for part in loose.parts:
		if part.node.get_parent() == _body:
			var share := _share_at(part.rest.origin)
			var bent := Basis(Vector3.BACK, torso.y * share) * Basis(Vector3.RIGHT, torso.z * share) * Basis(Vector3.UP, torso.x * share)
			var up := waist - _rest[_body].origin
			part.node.transform = Transform3D(bent * part.rest.basis, up + bent * (part.rest.origin - up))
			# Knees push cloth out of the way.
			var ahead := signf(part.outwards.x)
			part.pushed = 0.0 if dead else maxf(0.0, maxf(_swings[0] * ahead, _swings[1] * ahead)) * (0.8 if part.rest.origin.y < _waist * 1.15 else 0.3)
	loose.update(delta, _age, _ground())


## How high the ground under it is.
func _ground() -> float:
	return LooseParts.place_of(_model.get_parent() as Node3D).origin.y if _model.get_parent() is Node3D else 0.0


## How much of the body's bend reaches a spot, just as figure.gdshaderinc has it.
func _share_at(spot: Vector3) -> float:
	var y := spot.y + _rest[_body].origin.y
	return maxf(smoothstep(_waist, _shoulder, y), smoothstep(_tall * 0.24, _tall * 0.312, Vector2(spot.x, spot.z).length()))


## Hangs something on the bent upper body.
func _place(part: Node3D, upper: Basis, own: Basis, offset := Vector3.ZERO) -> void:
	var rest := _rest[part]
	var waist := Vector3(0, _waist, 0)
	part.transform = Transform3D(upper * own * rest.basis, waist + upper * (rest.origin - waist + offset))


## Puts one foot where it belongs and bends the leg to reach it.
func _step(i: int, at: float, planted: float, reach: float, hips: Vector3, alert: float) -> void:
	var foot := foot_at(at, planted, reach) * _going
	# Feet apart when fighting, a little when standing.
	foot.x += (0.22 * alert + 0.05 * (1.0 - _going)) * _leg * (1.0 if i == 0 else -1.0)
	var joints := _bends[i]
	var far := (joints.thigh + joints.shin) * 0.998
	var to := joints.ankle + Vector2(foot.x - hips.x, foot.y - hips.y)
	if to.length() > far and absf(to.x) < far:
		# Too far for a flat foot: it rolls up onto its ball behind the body and lands heel first ahead of it.
		var up := maxf(0.0, -sqrt(far * far - to.x * to.x) - to.y)
		to.y += up
		foot.z += -asin(minf(0.7, up / joints.ball)) if to.x < joints.ankle.x else asin(minf(0.4, up / (joints.ball + joints.heel)))
	var reached := clampf(to.length(), absf(joints.thigh - joints.shin) + 0.02 * _leg, far)
	var bent := acos(clampf((joints.thigh * joints.thigh + reached * reached - joints.shin * joints.shin) / (2.0 * joints.thigh * reached), -1.0, 1.0))
	var way := _from_down(to)
	var thigh := way + bent
	var shin := _from_down(to.normalized() * reached - Vector2(sin(thigh), -cos(thigh)) * joints.thigh)
	# How far each has turned from the way the model stands.
	var swing := thigh - _from_down(joints.knee)
	var fold := shin - _from_down(joints.ankle - joints.knee) - swing
	_swings[i] = way
	var leg := _legs[i]
	leg.transform = Transform3D(Basis(Vector3.RIGHT, hips.z / _leg) * Basis(Vector3.BACK, swing) * _rest[leg].basis, _rest[leg].origin)
	leg.set_instance_shader_parameter("bend", Vector4(fold, foot.z - swing - fold, joints.ankle.y, 2.0))


## Lets the three roots of one side reach out, take hold and pull in turn. They hold on while the body dips and lunges.
func _creep(i: int, at: float, reach: float, hips: Vector3) -> void:
	_legs[i].transform = _rest[_legs[i]]
	_legs[i].set_instance_shader_parameter("bend", Vector4(at, reach * _going, _leg * 0.6 * _going, 4.0))
	_legs[i].set_instance_shader_parameter("build", Vector4(-hips.x, -hips.y, -hips.z, _roots))


## The angle forwards from straight down.
static func _from_down(way: Vector2) -> float:
	return atan2(way.x, -way.y)


## Where a foot is in its step: forward, up, and how far the toes tip up.
func foot_at(at: float, planted: float, reach: float) -> Vector3:
	if at < planted:
		return Vector3(reach * (1.0 - 2.0 * at / planted), 0, 0)
	var u := (at - planted) / (1.0 - planted)
	return Vector3(lerpf(-reach, reach, u * u * (3.0 - 2.0 * u)), sin(PI * u) * _leg * lerpf(0.42, 0.24, weight),
			lerpf(-0.9, 0.35, smoothstep(0.0, 0.9, u)) * sin(PI * minf(1.0, u * 1.02)))


## The pose the attack or the work adds on top of everything else.
func _action(delta: float, working: bool) -> Array[float]:
	_since_strike += delta
	if working:
		_act = -1.0
		if hauling:
			_work = fmod(_work + delta / HAUL_SECONDS, 1.0)
			return _haul()
		_work = fmod(_work + delta / 1.05, 1.0)
		return _blend(_labour, _work * 1.05, Vector3(0.48, 0.1, 0.47))
	_work = 0.0
	var spans := timing()
	# In a fight the next blow is due soon, so the wind-up starts ahead of it.
	if _act < 0.0 and _since_strike < ALERT_SECONDS + _cooldown and _going < 0.3 \
			and _since_strike >= _cooldown - spans.x and _since_strike < _cooldown + 0.1:
		_begin_attack()
	if _act < 0.0:
		return _blend(_attack, 1000.0, spans)
	if _let_go:
		# Late to the wind-up: hurry it along.
		_act += delta * (3.0 if _act < spans.x else 1.0)
	else:
		_act = minf(_act + delta, spans.x)
		if _since_strike > _cooldown + 0.35:
			_act = -1.0
	if _act >= spans.x + spans.y and _act - delta < spans.x + spans.y and melee:
		_squash.y -= 0.6
	if _act >= spans.x + spans.y + _hold + spans.z:
		_act = -1.0
	var pose := _blend(_attack, _act if _act >= 0.0 else 1000.0, spans, _hold)
	if not melee and _act >= 0.0:
		_add_shooting(pose, spans)
		if _on_fours:
			# It stands on its hands, so they stay down while the rest of it heaves.
			pose[0] = -pose[3]
			pose[6] = -pose[3]
	return pose


func _haul() -> Array[float]:
	var pose: Array[float] = [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
	var pull := tension()
	# It dips forward a little before it throws itself back.
	var dip := sin(PI * clampf((_work - 0.08) / 0.2, 0.0, 1.0)) * 0.18
	for i in 7:
		pose[i] = lerpf(HAUL[0][i], HAUL[1][i], pull - dip)
	return pose


## What firing itself does to the body: each round jolts it, a hose swings, and a bellows swells.
func _add_shooting(pose: Array[float], spans: Vector3) -> void:
	if _act < spans.x:
		_squash.x += (float(_aiming[5]) * sin(PI * 0.5 * _act / spans.x) - _squash.x) * 0.4
	elif _hold > 0.0 and _act < spans.x + spans.y + _hold:
		var since := _act - spans.x
		var jolt := (1.0 - fmod(since, _gap) / _gap) * float(_aiming[4])
		pose[4] -= 0.1 * jolt
		pose[3] += 0.05 * jolt
		pose[0] += 0.07 * jolt
		pose[6] += 0.07 * jolt
		if _sweeps:
			pose[2] += sweep(clampf(since / _hold, 0.0, 1.0)) * smoothstep(0.0, 0.1, since)


## Eases into the wind-up, snaps through the blow, holds it a moment and swings back past rest.
static func _blend(attack: Array, at: float, spans: Vector3, hold := 0.0) -> Array[float]:
	var pose: Array[float] = [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
	var ready := 0.0
	var struck := 0.0
	if at < spans.x:
		var u := at / spans.x
		ready = 1.0 - (1.0 - u) * (1.0 - u)
	elif at < spans.x + spans.y:
		var u := (at - spans.x) / spans.y
		struck = u * u
		ready = 1.0 - struck
	elif at < spans.x + spans.y + hold:
		struck = 1.0
	elif at < spans.x + spans.y + hold + spans.z:
		var u := (at - spans.x - spans.y - hold) / spans.z
		struck = 1.0 + 0.06 * u / 0.2 if u < 0.2 else 1.06 * _settle((u - 0.2) / 0.8)
	for i in attack[0].size():
		pose[i] = attack[0][i] * ready + attack[1][i] * struck
	return pose


## From 1 to 0, going a little past it on the way.
static func _settle(u: float) -> float:
	return (1.0 - smoothstep(0.0, 0.75, u)) - 0.1 * sin(PI * clampf((u - 0.6) / 0.4, 0.0, 1.0))


func _spring(now: Vector2, target: float, delta: float) -> Vector2:
	var stiff := lerpf(190.0, 70.0, weight)
	var damp := lerpf(11.0, 7.5, weight)
	# Small steps keep it steady when the picture stutters.
	var left := minf(delta, 0.1)
	while left > 0.0:
		var dt := minf(left, 0.016)
		now.y += ((target - now.x) * stiff - now.y * damp) * dt
		now.x += now.y * dt
		left -= dt
	return now


## Knees give way, it topples faster and faster, bounces once, lies still, then sinks.
func _die_away(delta: float) -> void:
	_death += delta / lerpf(0.85, 1.5, weight) if _death < FALL else delta
	_fall()


## How it lies at this moment of its death.
func _fall() -> void:
	if _on_fours:
		_roll_over()
		return
	if _roots > 0.0:
		_wilt()
		return
	var buckle := smoothstep(0.0, 0.3, _death)
	var u := clampf((_death - 0.18) / 0.55, 0.0, 1.0)
	var fallen := u * u * u
	if _death > 0.73:
		fallen -= 0.07 * sin(PI * clampf((_death - 0.73) / 0.2, 0.0, 1.0))
	_model.rotation.z = 1.5 * fallen * _fall_side
	_model.rotation.x = 0.25 * fallen * (1.0 if _seed > 5.0 else -1.0)
	var fold := 0.75 * buckle * (1.0 - 0.6 * fallen)
	var drop := _leg * (1.0 - cos(fold)) * (1.0 - fallen)
	var sunk := clampf((_death - FALL - 0.6) / (SINK - 0.6), 0.0, 1.0)
	_model.position = Vector3(-0.25 * _tall * fallen * -_fall_side, _tall * 0.1 * fallen - drop - sunk * sunk * _tall * 0.6, 0)
	_model.scale = Vector3.ONE
	torso = Vector3((0.5 - 0.3 * fallen) * buckle * -_fall_side, 0.4 * buckle * (1.0 - fallen) * _fall_side, 0.2 * buckle * (1.0 - fallen))
	if _body != null:
		_body.set_instance_shader_parameter("bend", Vector4(torso.x, torso.y, torso.z, 1.0))
	var upper := Basis(Vector3.BACK, torso.y) * Basis(Vector3.RIGHT, torso.z) * Basis(Vector3.UP, torso.x)
	# Arms are flung out and land after the body does.
	var flung := smoothstep(0.1, 0.55, _death)
	var landed := smoothstep(0.7, 0.95, _death)
	for i in 2:
		if _arms[i] != null:
			var sign := 1.0 if i == 1 else -1.0
			_place(_arms[i], upper, Basis(Vector3.RIGHT, -(0.5 + 0.6 * landed) * flung * sign) * Basis(Vector3.BACK, lerpf((1.5 + 0.4 * sign) * flung, 0.25 * sign, landed)))
		if _legs[i] != null and _has_legs:
			var bent := fold * (1.0 if i == 0 else 0.7)
			_legs[i].transform = Transform3D(Basis(Vector3.BACK, bent) * _rest[_legs[i]].basis, _rest[_legs[i]].origin)
			_legs[i].set_instance_shader_parameter("bend", Vector4(-2.0 * bent, bent, _bends[i].ankle.y, 2.0))
	if _turret != null:
		_place(_turret, upper, Basis(Vector3.BACK, _droop * flung))


## Its stalk jerks up, goes limp and drops to one side; the head comes down after it. The roots let go where they lie.
func _wilt() -> void:
	var jerk := sin(PI * clampf(_death / 0.3, 0.0, 1.0))
	var u := clampf((_death - 0.2) / 0.5, 0.0, 1.0)
	var fallen := u * u
	if _death > 0.7:
		fallen -= 0.06 * sin(PI * clampf((_death - 0.7) / 0.2, 0.0, 1.0))
	var late := smoothstep(0.3, 0.8, _death)
	var sunk := clampf((_death - FALL - 0.6) / (SINK - 0.6), 0.0, 1.0)
	_model.rotation = Vector3.ZERO
	_model.scale = Vector3.ONE
	_model.position = Vector3(0, -sunk * sunk * _tall * 0.9, 0)
	torso = Vector3(0, 0.25 * jerk - 0.3 * fallen, WILT * fallen * _fall_side)
	if _body != null:
		_body.set_instance_shader_parameter("bend", Vector4(torso.x, torso.y, torso.z, 1.0))
	var upper := Basis(Vector3.BACK, torso.y) * Basis(Vector3.RIGHT, torso.z)
	if _turret != null:
		_place(_turret, upper, Basis(Vector3.RIGHT, _droop * late * _fall_side) * Basis(Vector3.BACK, 0.2 * jerk))
	for leg in _legs:
		leg.transform = _rest[leg]
		leg.set_instance_shader_parameter("bend", Vector4(0, 0, 0, 4.0))
		leg.set_instance_shader_parameter("build", Vector4(0, 0, 0, _roots))


## All four legs give way, its chest drops, and it rolls onto its side and lies there.
func _roll_over() -> void:
	var buckle := smoothstep(0.0, 0.3, _death)
	var u := clampf((_death - 0.22) / 0.5, 0.0, 1.0)
	var fallen := u * u
	if _death > 0.72:
		fallen -= 0.05 * sin(PI * clampf((_death - 0.72) / 0.2, 0.0, 1.0))
	var slack := buckle * (1.0 - fallen)
	var sunk := clampf((_death - FALL - 0.6) / (SINK - 0.6), 0.0, 1.0)
	_model.rotation = Vector3(ROLL * fallen * _fall_side, 0, -0.14 * slack)
	_model.scale = Vector3.ONE
	_model.position = Vector3(0, _lying * fallen - 0.22 * _leg * slack - sunk * sunk * _tall * 0.8, -0.35 * _tall * fallen * _fall_side)
	torso = Vector3(0, -0.22 * slack, 0)
	if _body != null:
		_body.set_instance_shader_parameter("bend", Vector4(torso.x, torso.y, torso.z, 1.0))
	var upper := Basis(Vector3.BACK, torso.y)
	for i in 2:
		var sign := 1.0 if i == 1 else -1.0
		if _arms[i] != null:
			_place(_arms[i], upper, Basis(Vector3.BACK, 0.7 * slack + (0.25 + 0.15 * sign) * fallen))
		if _legs[i] != null:
			_legs[i].transform = Transform3D(Basis(Vector3.BACK, 0.5 * slack - (0.2 - 0.15 * sign) * fallen) * _rest[_legs[i]].basis, _rest[_legs[i]].origin)
			_legs[i].set_instance_shader_parameter("bend", Vector4(-0.9 * slack, 0.4 * slack, _bends[i].ankle.y, 2.0))
