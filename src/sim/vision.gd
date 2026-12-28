class_name Vision
extends RefCounted
## What each team sees now and has ever seen, in 2 m cells.

const CELL := 2.0
const REFRESH_STEPS := 4

var width: int
## One byte per cell for each team: 1 if seen.
var visible: Dictionary[int, PackedByteArray] = {}
var explored: Dictionary[int, PackedByteArray] = {}
var teams: Array[int] = []


func _init(sim: Sim) -> void:
	width = ceili(sim.map.size / CELL)
	for side in sim.sides:
		if not teams.has(side.team):
			teams.append(side.team)
			visible[side.team] = _blank()
			explored[side.team] = _blank()


## Refreshes the teams whose turn it is, so the work is spread over several steps.
func step(sim: Sim) -> void:
	for i in teams.size():
		if (sim.tick + i) % REFRESH_STEPS == 0:
			refresh(sim, teams[i])


func refresh(sim: Sim, team: int) -> void:
	visible[team].fill(0)
	var done: Dictionary[int, float] = {}
	for list: Array[Entity] in [sim.units, sim.structures]:
		for e in list:
			if e.team != team or e.kind == Entity.Kind.DEPOSIT:
				continue
			# Units packed into one cell all see the same.
			var index := _index(e.pos)
			if done.get(index, 0.0) < e.sight:
				done[index] = e.sight
				reveal(team, e.pos, e.sight)


func reveal(team: int, pos: Vector2, sight: float) -> void:
	var now := visible[team]
	var ever := explored[team]
	var center := (pos / CELL).floor()
	var reach := sight / CELL
	for dy in range(-int(reach), int(reach) + 1):
		var y := int(center.y) + dy
		if y < 0 or y >= width:
			continue
		var half := int(sqrt(reach * reach - dy * dy))
		var from := y * width + maxi(0, int(center.x) - half)
		var to := y * width + mini(width - 1, int(center.x) + half)
		for i in range(from, to + 1):
			now[i] = 1
			ever[i] = 1


## 0 unexplored, 1 explored, 2 visible.
func level(team: int, pos: Vector2) -> int:
	var index := _index(pos)
	if visible[team][index]:
		return 2
	return explored[team][index]


func _index(pos: Vector2) -> int:
	var cell := Vector2i((pos / CELL).floor()).clamp(Vector2i.ZERO, Vector2i.ONE * (width - 1))
	return cell.y * width + cell.x


func _blank() -> PackedByteArray:
	var grid := PackedByteArray()
	grid.resize(width * width)
	return grid
