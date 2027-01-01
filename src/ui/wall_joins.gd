class_name WallJoins
extends RefCounted
## Which parts of a piece of wall show, so that it runs on into its neighbours.

const WAYS: Dictionary[String, Vector2i] = {"Side_E": Vector2i(1, 0), "Side_W": Vector2i(-1, 0), "Side_S": Vector2i(0, 1), "Side_N": Vector2i(0, -1)}
## A post every so often along a straight run.
const POST_EVERY := 4


## The parts to show for a cell, given all cells with a wall of the same owner.
static func sides(cells: Dictionary, cell: Vector2i) -> Array[String]:
	var shown: Array[String] = []
	for side in WAYS:
		if cells.has(cell + WAYS[side]):
			shown.append(side)
	var straight := shown == ["Side_E", "Side_W"] or shown == ["Side_S", "Side_N"]
	if not straight or posmod(cell.x + cell.y, POST_EVERY) == 0:
		shown.append("Post")
	return shown
