class_name Side
extends RefCounted
## One player's standing in the match.

var id := 0
var team := 0
var race: StringName = &"human"
var name := ""
var minerals := 300.0
var upgrades: Dictionary[StringName, bool] = {}
var alive := true


static func make(id_: int, team_: int, race_: StringName, name_: String) -> Side:
	var side := Side.new()
	side.id = id_
	side.team = team_
	side.race = race_
	side.name = name_
	return side
