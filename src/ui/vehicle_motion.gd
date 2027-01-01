class_name VehicleMotion
extends MachineMotion
## Moves siege vehicles: they drive like the workers' machines and carry a weapon that turns on the hull. A gun kicks back
## along its barrel and creeps home; a throwing arm strains, whips over, shudders and is wound down again; a living sac
## swells and squeezes. Elven ones crawl on six legs.

## How far back a gun slides, as a share of the vehicle's height, and seconds until it is home.
const KICK := {"howitzer": [0.16, 1.1], "volley": [0.045, 0.16], "spew": [0.0, 1.0]}
## How hard the shot rocks the hull.
const ROCK := {"howitzer": 1.7, "volley": 0.35, "catapult": -1.5, "spew": 1.2}
## Radians an arm swings over, and how much further down it strains before.
const THROW := 1.55
const STRAIN := 0.1
## How far a gun without a crew sinks.
const LIMP := 0.34

var _gun: Node3D
var _feet: InsectLegs
var _pose := "volley"
## Seconds since the last round went off, and how many of them have.
var _since_round := 1000.0
var _rounds := 0


static func suits(model: Node3D) -> bool:
	return (MachineMotion.suits(model) or InsectLegs.suits(model)) and model.find_child("Turret", true, false) != null


func _init(model: Node3D, def: Dictionary, height: float, seed_value: int, weapon := {}) -> void:
	super(model, def, height, seed_value, weapon)
	_pose = weapon.get("pose", "volley") if ROCK.has(weapon.get("pose", "volley")) else "volley"
	_throws = _pose == "catapult"
	_gun = model.find_child("Barrel", true, false)
	if _gun != null:
		_rest[_gun] = _gun.transform
	if InsectLegs.suits(model):
		_feet = InsectLegs.new(model)
		if _body is MeshInstance3D:
			_drop = maxf(0.0, _rest[_body].origin.y + (_body as MeshInstance3D).get_aabb().position.y)


func _begin_attack() -> void:
	super()
	_attack = _aiming


func update(delta: float, speed: float, turn: float, working: bool, aim := 0.0) -> void:
	super(delta, speed, turn, working)
	_count_rounds(delta)
	if _feet != null:
		var fallen := clampf((_death - 0.15) / 0.55, 0.0, 1.0) if dead else 0.0
		_feet.update(delta, speed, turn, _going, _frame, _model.position * Vector3(1, 0, 1), smoothstep(0.0, 1.0, fallen))
	var glance := 0.0 if dead or _alert > 0.0 else (sin(_age * 0.43) + sin(_age * 0.27 + 2.0)) * 0.16 * (1.0 - _going)
	_mount(_turret, Basis(Vector3.UP, aim + glance))
	if _gun == null:
		return
	var rest := _rest[_gun]
	if dead:
		var sunk := clampf((_death - 0.2) / 0.5, 0.0, 1.0)
		var droop := LIMP * (sunk * sunk - 0.15 * sin(PI * clampf((_death - 0.7) / 0.25, 0.0, 1.0)))
		_bend(_gun, Basis(Vector3.BACK, droop * (1.0 if _throws else -1.0)))
	elif _pose == "spew":
		_gun.transform = Transform3D(rest.basis.scaled_local(Vector3.ONE * _swollen()), rest.origin)
	elif _throws:
		_bend(_gun, Basis(Vector3.BACK, _arm_at()))
	else:
		var kick: Array = KICK[_pose]
		var u := _since_round / float(kick[1])
		# Back in a blink, held by its own weight, then home slowly.
		var slid: float = smoothstep(0.0, 0.06, _since_round) * (1.0 - smoothstep(0.12, 1.0, u)) * float(kick[0]) * _tall
		_gun.transform = Transform3D(rest.basis, rest.origin - _along() * slid)


## Which way the gun points, seen from the turret.
func _along() -> Vector3:
	var end := _gun.find_child("Muzzle_*", true, false) as Node3D
	return (_rest[_gun].basis * end.position).normalized() if end != null and end.position.length() > 0.01 else Vector3.RIGHT


func gun_way() -> Vector3:
	return (_model.transform.basis * _turret.transform.basis * _along()).normalized() if _gun != null else Vector3.RIGHT


## Notices each round as it leaves, and lets the hull feel it.
func _count_rounds(delta: float) -> void:
	_since_round += delta
	var spans := timing()
	if _act < 0.0 or not _let_go:
		_rounds = 0
		return
	var since := _act - spans.x - (spans.y if _throws else 0.0)
	var gone := 0 if since < 0.0 else 1 + (mini(int(since / _gap), roundi(_hold / _gap)) if _gap > 0.0 else 0)
	if gone > _rounds:
		_rounds = gone
		_since_round = 0.0
		_lean.y += ROCK[_pose]
		_squash.y -= absf(ROCK[_pose]) * 0.4


## How large the sac is: it breathes, fills before it spits, squeezes empty and quivers.
func _swollen() -> float:
	var full := 1.0 + 0.02 * sin(_age * 1.9)
	var spans := timing()
	if _act >= 0.0 and _act < spans.x:
		full += 0.15 * smoothstep(0.0, 1.0, _act / spans.x)
	elif _since_round < 2.0:
		full += 0.15 * exp(-_since_round * 30.0) - 0.16 * smoothstep(0.0, 0.07, _since_round) * exp(-_since_round * 2.6) * (1.0 + 0.35 * sin(_since_round * 26.0))
	return full


## How far over its arm is, in radians: 0 lying back, loaded.
func _arm_at() -> float:
	var spans := timing()
	if _act >= 0.0 and _act < spans.x + spans.y:
		var u := clampf(_act / spans.x, 0.0, 1.0)
		if _act < spans.x:
			return STRAIN * (1.0 - (1.0 - u) * (1.0 - u)) + (0.008 * sin(_age * 50.0) * u)
		var v := (_act - spans.x) / spans.y
		return lerpf(STRAIN, -THROW, v * v)
	var home := maxf(0.6, _cooldown - 2.0 * spans.x - 0.3)
	if _since_round > home:
		return 0.0
	# It slams into the stop and shudders, then the winch takes it down, click by click.
	var shudder := 0.16 * exp(-_since_round * 7.0) * sin(_since_round * 32.0)
	var wound := clampf((_since_round - 0.35) / (home - 0.35), 0.0, 1.0)
	var clicks := 9.0
	var click := floorf(wound * clicks)
	wound = (click + smoothstep(0.0, 0.6, wound * clicks - click)) / clicks
	return -THROW * (1.0 - wound) + shudder
