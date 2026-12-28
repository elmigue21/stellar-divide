class_name MapData
extends RefCounted
## The fixed parts of a map. The ground is a square, `size` metres a side.

var size := 0
var starts: Array[Vector2] = []
var deposits: Array[Vector2] = []
## Deposits guarded by aliens. The last one is the big camp in the middle.
var camps: Array[Vector2] = []
var blocked: Array[Vector2i] = []
