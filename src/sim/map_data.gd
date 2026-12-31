class_name MapData
extends RefCounted
## The fixed parts of a map. The ground is a square, `size` metres a side.

var size := 0
var starts: Array[Vector2] = []
var deposits: Array[Vector2] = []
## Where Corepower lies, and the great deposit of it in the middle (INF if there is none).
var cores: Array[Vector2] = []
var worldcore := Vector2.INF
## Places guarded by aliens. The last one is the big camp in the middle.
var camps: Array[Vector2] = []
var blocked: Array[Vector2i] = []


func all_deposits() -> Array[Vector2]:
	var all := deposits + cores
	if worldcore != Vector2.INF:
		all.append(worldcore)
	return all
