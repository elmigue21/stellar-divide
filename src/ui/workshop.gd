class_name Workshop
extends RefCounted
## What shows that a building is training: it moves to its race's own beat, its lamps and fires pulse with it, and steam,
## sparks, spores or flames come out. It winds up and down smoothly and leaves the building exactly as it was.

## Roles that train or research.
const ROLES := ["town_hall", "melee", "ranged", "upgrade", "heavy", "mech", "air", "hangar", "vehicle"]
## Seconds from one beat to the next.
const BEATS := {"human": 1.5, "elf": 3.0, "dwarf": 1.1, "orc": 1.3}
const WIND_UP := 0.6
## Where things come out, on each model: the roof or its vents, and last the door or the forge.
const SPOTS := {
	&"human_command_nexus": [Vector3(-0.62, 1.13, 0.85), Vector3(0.94, 1.09, 0.82), Vector3(-0.09, 0.64, 1.45)],
	&"human_war_academy": [Vector3(-0.37, 1.47, -0.73), Vector3(-0.57, 1.81, 0.46), Vector3(1.16, 0.13, 0.01)],
	&"human_ballistics_foundry": [Vector3(-0.68, 2.23, 0.7), Vector3(-0.89, 1.8, 0.99), Vector3(-0.27, 0.64, 1.2)],
	&"human_military_research_complex": [Vector3(-0.02, 1.0, -0.87), Vector3(-0.8, 0.71, 0.95), Vector3(0.16, 0.45, 1.29)],
	&"human_armored_operations_center": [Vector3(-1.04, 2.14, 0.84), Vector3(-0.66, 0.99, 0.52), Vector3(-0.99, 0.57, 1.2)],
	&"human_mechanized_assembly_plant": [Vector3(-1.27, 1.12, 1.59), Vector3(1.03, 1.0, 1.49), Vector3(0.04, 1.82, 0.68)],
	&"human_aerospace_command": [Vector3(-1.28, 1.78, 1.28), Vector3(-0.76, 1.72, -0.68), Vector3(-1.4, 1.42, -0.68), Vector3(0.6, 0.6, -0.68)],
	&"human_motor_pool": [Vector3(-1.48, 1.98, -1.0), Vector3(-1.48, 1.98, -0.52), Vector3(1.3, 0.4, 0.5)],
	&"elf_elderheart": [Vector3(-0.01, 3.63, -0.2), Vector3(0.29, 1.16, 1.05), Vector3(-1.11, 2.06, -0.98)],
	&"elf_thorn_sanctuary": [Vector3(-0.16, 0.75, -0.36), Vector3(0.15, 2.41, 0.07)],
	&"elf_spore_enclave": [Vector3(-0.07, 2.23, -0.2), Vector3(-0.81, 1.22, 0.5), Vector3(0.06, 1.48, 1.07)],
	&"elf_genesis_bloom": [Vector3(-0.02, 2.23, -0.19), Vector3(-0.47, 0.71, 0.68)],
	&"elf_briar_cathedral": [Vector3(-0.12, 2.36, 0.13), Vector3(0.86, 0.21, 0.79)],
	&"elf_colossus_grove": [Vector3(-0.37, 4.07, -0.15), Vector3(-0.7, 3.41, 1.22), Vector3(0.7, 0.33, 0.57)],
	&"elf_skybloom": [Vector3(0.5, 1.3, 0.0), Vector3(-0.36, 0.85, 1.06), Vector3(-0.36, 0.85, -1.06), Vector3(0.0, 3.1, 0.0)],
	&"elf_brood_hollow": [Vector3(-0.36, 2.5, 0.0), Vector3(0.2, 1.5, 1.62), Vector3(0.2, 1.5, -1.62), Vector3(1.2, 0.5, 0.04)],
	&"dwarf_worldforge_citadel": [Vector3(-0.16, 3.17, -1.27), Vector3(0.01, 3.18, 1.27), Vector3(-0.9, 3.31, -0.12), Vector3(0.09, 3.72, 0.16)],
	&"dwarf_runebound_hall": [Vector3(-0.09, 2.84, -0.98), Vector3(-0.09, 2.74, 1.16), Vector3(1.07, 1.28, 0.47)],
	&"dwarf_thunderforge_arsenal": [Vector3(-0.24, 2.16, 0.63), Vector3(-0.32, 1.1, 0.64)],
	&"dwarf_grand_anvil": [Vector3(-0.34, 2.56, -0.49), Vector3(-0.47, 2.37, 0.74), Vector3(0.98, 0.61, -0.95)],
	&"dwarf_ironclad_bastion": [Vector3(0.17, 2.22, -0.61), Vector3(1.06, 0.75, 0.13)],
	&"dwarf_titanforge": [Vector3(-0.24, 3.23, -0.96), Vector3(0.86, 1.47, 0.91), Vector3(-1.35, 0.97, -0.55)],
	&"dwarf_aeroforge": [Vector3(-1.62, 2.16, -0.42), Vector3(-1.62, 2.16, 0.42), Vector3(-1.15, 0.6, 0.0)],
	&"dwarf_skyforge_hangar": [Vector3(0.0, 2.5, 0.27), Vector3(-1.14, 1.35, -0.65), Vector3(0.0, 2.5, -0.27), Vector3(0.5, 0.4, 0.0)],
	&"dwarf_siegewright_yard": [Vector3(-1.3, 4.0, -1.1), Vector3(-0.72, 0.5, -1.02), Vector3(0.24, 0.8, 0.0)],
	&"orc_warlords_landing": [Vector3(-0.21, 2.31, -0.16), Vector3(-1.24, 1.97, 0.72)],
	&"orc_bloodpit": [Vector3(-0.3, 1.55, -0.42), Vector3(1.16, 0.21, 0.06)],
	&"orc_ravagers_den": [Vector3(-0.27, 2.07, -0.41), Vector3(1.09, 2.36, -0.06)],
	&"orc_warboss_foundry": [Vector3(0.19, 2.5, 0.01), Vector3(0.93, 0.36, 0.72)],
	&"orc_warcrusher_depot": [Vector3(-0.25, 1.63, 0.04), Vector3(1.22, 0.8, 0.56)],
	&"orc_scrapworks": [Vector3(0.04, 2.07, 0.12), Vector3(1.19, 1.24, 0.82), Vector3(1.6, 0.45, -1.23)],
	&"orc_wreck_garage": [Vector3(-1.5, 3.88, -1.18), Vector3(-1.5, 3.55, -0.61), Vector3(1.3, 0.55, 0.15)],
	&"orc_flight_pit": [Vector3(-1.1, 1.23, 0.0), Vector3(-1.44, 1.2, -0.6), Vector3(1.1, 0.4, 1.5)],
}

## How far it is into its work, from 0 (quiet) to 1, and how much brighter its lights are right now.
var strength := 0.0
var glow := 0.0
var _race: String
var _spots: Array
var _model: Node3D
var _rest: Transform3D
var _age := 0.0
var _beat := 0.0
var _smoke := 0.0
var _turn := 0
## Its lit surfaces while it works: [part, surface, what was on it before, its own copy, how bright that was].
var _lamps: Array[Array] = []
## What has come out since anyone last asked: [&"steam", &"sparks", &"spores", &"smoke" or &"flames", where on the model].
var _out: Array[Array] = []


## Null for buildings that train nobody.
static func of(def_id: StringName, def: Dictionary, model: Node3D) -> Workshop:
	return Workshop.new(def_id, def, model) if def.get("role", "") in ROLES and SPOTS.has(def_id) else null


func _init(def_id: StringName, def: Dictionary, model: Node3D) -> void:
	_race = def.race
	_spots = SPOTS[def_id]
	_model = model
	_rest = model.transform


func is_busy() -> bool:
	return strength > 0.0


func update(delta: float, working: bool) -> void:
	var before := strength
	strength = move_toward(strength, 1.0 if working else 0.0, delta / WIND_UP)
	if strength == 0.0:
		if before > 0.0:
			_rest_now()
		return
	if before == 0.0:
		_light_up()
		_beat = 0.0
	_age += delta
	_beat += delta / float(BEATS[_race])
	if _beat >= 1.0:
		_beat = fmod(_beat, 1.0)
		_strike()
	_smoke -= delta
	if _smoke <= 0.0:
		_smoke = {"human": 0.45, "elf": 0.3, "dwarf": 0.4, "orc": 0.35}[_race]
		_turn += 1
		_let_out({"human": &"steam", "elf": &"spores", "dwarf": &"smoke", "orc": &"smoke"}[_race], _spots[_turn % maxi(1, _spots.size() - 1)])
	var firm := smoothstep(0.0, 1.0, strength)
	_move(firm)
	for lamp in _lamps:
		lamp[3].emission_energy_multiplier = lamp[4] * (1.0 + 1.6 * glow)


## Hands over everything that has come out since the last time.
func take() -> Array[Array]:
	var all := _out
	_out = []
	return all


func _let_out(what: StringName, spot: Vector3) -> void:
	if _out.size() < 8:  # Nobody may be asking.
		_out.append([what, spot])


## What happens on the beat.
func _strike() -> void:
	match _race:
		"human", "dwarf":
			_let_out(&"sparks", _spots[-1])
		"orc":
			_let_out(&"flames", _spots[0])


func _move(firm: float) -> void:
	var spot := Vector3.ZERO
	var turn := Vector3.ZERO
	var size := Vector3.ONE
	match _race:
		"human":
			# A press comes down inside, over a steady hum. The lamps swell and fade.
			var press := pow(maxf(0.0, 1.0 - _beat * 5.0), 2.0)
			spot.y = -0.018 * press + 0.003 * sin(_age * 60.0)
			size += Vector3(0.004, -0.008, 0.004) * press
			glow = firm * (0.5 - 0.5 * cos(_beat * TAU))
		"elf":
			# It breathes, slowly and all the way down.
			var breath := 0.5 - 0.5 * cos(_beat * TAU)
			size += Vector3(-0.007, 0.02, -0.007) * breath
			turn.x = 0.006 * sin(_age * 0.9)
			glow = firm * breath
		"dwarf":
			# Every blow of the great hammer goes through the whole house and the forge flares.
			var blow := exp(-_beat * 7.0)
			spot.y = -0.03 * blow * absf(cos(_beat * 26.0))
			size += Vector3(0.006, -0.012, 0.006) * blow
			glow = firm * (0.15 + 0.85 * exp(-_beat * 3.5))
		"orc":
			# Badly bolted together: it rattles, and jumps with every backfire.
			var bang := exp(-_beat * 6.0)
			turn = Vector3(sin(_age * 47.0), 0.0, sin(_age * 41.0 + 1.0)) * (0.003 + 0.008 * bang)
			spot = Vector3(sin(_age * 53.0) * 0.004, absf(sin(_age * 31.0)) * 0.006 + 0.03 * bang * (1.0 - bang), 0.0)
			glow = firm * clampf(0.35 + 0.9 * bang + 0.2 * sin(_age * 17.0) * sin(_age * 7.3), 0.0, 1.0)
	size = Vector3.ONE.lerp(size, firm)
	_model.transform = _rest * Transform3D(Basis.from_euler(turn * firm).scaled(size), spot * firm)


## Gives it lamps of its own: everyone else shares theirs.
func _light_up() -> void:
	for part: MeshInstance3D in _model.find_children("*", "MeshInstance3D", true, false):
		for i in part.mesh.get_surface_count():
			var paint := part.get_active_material(i) as BaseMaterial3D
			if paint != null and paint.emission_enabled:
				var own := paint.duplicate() as BaseMaterial3D
				_lamps.append([part, i, part.get_surface_override_material(i), own, paint.emission_energy_multiplier])
				part.set_surface_override_material(i, own)


func _rest_now() -> void:
	glow = 0.0
	_out.clear()
	_model.transform = _rest
	for lamp in _lamps:
		lamp[0].set_surface_override_material(lamp[1], lamp[2])
	_lamps.clear()
