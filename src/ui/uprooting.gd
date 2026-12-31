class_name Uprooting
extends Node3D
## A dwarven tower getting up or digging in: its gun kneels on its legs inside the stone footing, heaves
## itself out in three goes while the stones sink away, or shoves them back up and lowers itself between them.

## Moments of the change, as [share of the time, how far up it is]. It braces, slips back between heaves and settles.
const UP := [[0.0, 0.0], [0.12, -0.12], [0.22, 0.38], [0.34, 0.27], [0.45, 0.72], [0.56, 0.6], [0.69, 1.4], [0.8, 0.84], [0.9, 1.06], [1.0, 1.0]]
const DOWN := [[0.0, 1.0], [0.14, 1.12], [0.3, 0.96], [0.42, 1.0], [0.56, 0.52], [0.66, 0.6], [0.8, -0.1], [0.9, 0.04], [1.0, 0.0]]
## When the ground shakes: as each heave tears it loose, or as the stones break through and the weight comes down.
const UP_SHOCKS: Array[float] = [0.14, 0.36, 0.58]
const DOWN_SHOCKS: Array[float] = [0.18, 0.52, 0.78]

## How far the stones have sunk after each heave, and how far it tips over as it works one leg loose, then the other.
const SINKS: Array[float] = [0.18, 0.5, 1.0]
const TIPS: Array[float] = [0.17, -0.2, 0.09]

var walker: Node3D
var footing: Node3D
var motion: UnitMotion
var _stand := Node3D.new()
var _up := true
var _kneel := 0.0
var _depth := 0.0
var _slide := Vector3.ZERO
var _age := 0.0


## `slide` is where the tower will stand, seen from the walker.
func _init(tower: Node3D, walker_: Node3D, def: Dictionary, weapon: Dictionary, up: bool, slide := Vector3.ZERO) -> void:
	footing = tower
	walker = walker_
	_up = up
	_slide = slide
	var gun: Node3D = tower.find_child("Turret", true, false)
	var carried: Node3D = walker.find_child("Turret", true, false)
	_kneel = carried.position.y - gun.position.y
	gun.get_parent().remove_child(gun)
	gun.free()
	for part: MeshInstance3D in tower.find_children("*", "MeshInstance3D", true, false):
		_depth = maxf(_depth, part.position.y + part.get_aabb().end.y + 0.1)
	motion = UnitMotion.new(walker, def, carried.position.y * 1.7, 0, weapon)
	add_child(footing)
	add_child(_stand)
	_stand.add_child(walker)
	step(0.0, 0.0)


## How far up it is at a share of the change, from 0 dug in to 1 standing.
static func lift(share: float, up: bool) -> float:
	var keys := UP if up else DOWN
	for i in range(1, keys.size()):
		if share <= keys[i][0]:
			return lerpf(keys[i - 1][1], keys[i][1], smoothstep(keys[i - 1][0], keys[i][0], share))
	return keys[-1][1]


## How hard the ground shakes as the change goes from one share to another. 0 for not at all.
static func shock(before: float, after: float, up: bool) -> float:
	for at in (UP_SHOCKS if up else DOWN_SHOCKS):
		if before < at and after >= at:
			return 0.7 + 0.5 * at
	return 0.0


## Moves on and gives how hard the ground shakes right now.
func step(delta: float, heading: float) -> float:
	var before := minf(1.0, _age / Fortress.CHANGE_SECONDS)
	_age += delta
	var share := minf(1.0, _age / Fortress.CHANGE_SECONDS)
	var shake := shock(before, share, _up)
	if shake > 0.0:
		motion.flinch(shake)
	motion.kneel = _kneel * (1.0 - lift(share, _up))
	motion.update(delta, 0.0, 0.0, false)
	_stand.rotation.y = -heading
	_stand.position = _slide * smoothstep(0.1, 0.5, share)
	footing.position = _slide
	if _up:
		# The stones jump with every heave, and give way under the last.
		var tip := 0.0
		var sunk := 0.0
		for i in UP_SHOCKS.size():
			var at := UP_SHOCKS[i]
			footing.position.y += 0.05 * sin(PI * clampf((share - at) / 0.07, 0.0, 1.0))
			sunk = lerpf(sunk, SINKS[i], smoothstep(at + 0.03, at + 0.14 + 0.05 * i, share))
			tip += TIPS[i] * sin(PI * clampf((share - at) / 0.2, 0.0, 1.0))
		footing.position.y -= _depth * sunk
		walker.rotation.x = tip
		footing.rotation.x = -0.25 * tip
	else:
		# They come a little too high and drop into place before the gun sits down.
		var risen := smoothstep(0.14, 0.44, share)
		footing.position.y = -_depth * (1.0 - risen) + 0.06 * sin(PI * clampf((share - 0.38) / 0.14, 0.0, 1.0))
	return shake
