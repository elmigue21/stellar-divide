class_name WallGhost
extends Node3D
## The see-through wall that stretches from where the mouse went down to where it is now.

## How many pieces can go where they are and be paid for.
var good := 0
## Why none can, or "".
var problem := ""

var _def_id: StringName
var _defs: Defs
var _side: int
var _pieces: Array[Placement] = []
var _shown := 0


func _init(def_id: StringName, defs: Defs, side: int) -> void:
	_def_id = def_id
	_defs = defs
	_side = side


## Lays it out. `judge` says why a piece can't go somewhere, or "".
func stretch(from: Vector2, to: Vector2, judge: Callable, ore: float) -> void:
	var line := Construction.wall_line(from, to)
	var cells := {}
	for pos in line:
		cells[Vector2i(pos.floor())] = true
	var price: float = _defs.building(_def_id).cost
	good = 0
	problem = ""
	_shown = line.size()
	for i in line.size():
		if i == _pieces.size():
			_pieces.append(Placement.new(_def_id, _defs, _side))
			add_child(_pieces[i])
		var piece := _pieces[i]
		var wrong: String = judge.call(line[i])
		if wrong == "" and ore < price * (good + 1):
			wrong = "You need more Ore."
		good += 1 if wrong == "" else 0
		problem = wrong if problem == "" else problem
		piece.position = Vector3(line[i].x, 0, line[i].y)
		piece.show_allowed(wrong == "")
		piece.view.join(WallJoins.sides(cells, Vector2i(line[i].floor())))
		piece.show()
	for i in range(line.size(), _pieces.size()):
		_pieces[i].hide()
	if good > 0:
		problem = ""


func pieces() -> int:
	return _shown


## What it comes to.
func note() -> String:
	return "%d pieces, %d Ore" % [good, good * _defs.building(_def_id).cost]
