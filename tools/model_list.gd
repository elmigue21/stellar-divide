## Which models should exist, for the checking and rendering scripts.
##
## Both take races after a "--" (default: all) and, to use definitions from elsewhere, "data=<folder>".
extends RefCounted

const RACES: Array[String] = ["human", "elf", "dwarf", "orc", "alien"]
## Models with no unit or building entry of their own.
const EXTRAS := {
	"human": ["human_rally_flag", "deposit", "deposit_2", "deposit_1", "deposit_0",
			"core_deposit", "core_deposit_2", "core_deposit_1", "core_deposit_0",
			"worldcore", "worldcore_2", "worldcore_1", "worldcore_0", "ancient_beacon"],
	"elf": ["elf_lifebloom"],
	"dwarf": [],
	"orc": ["orc_drop_pod"],
	"alien": ["alien_small", "alien_large", "alien_wraith", "alien_hive", "alien_ray"],
}

var races: Array[String] = []
var units := {}
var buildings := {}


func _init() -> void:
	var folder := "res://data"
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("data="):
			folder = arg.trim_prefix("data=")
		else:
			races.append(arg)
	if races.is_empty():
		races = RACES
	units = JSON.parse_string(FileAccess.get_file_as_string(folder + "/units.json"))
	buildings = JSON.parse_string(FileAccess.get_file_as_string(folder + "/buildings.json"))
	# Models of what is kept out of the game for now are looked after too.
	if FileAccess.file_exists(folder + "/shelved.json"):
		var shelved: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(folder + "/shelved.json"))
		units.merge(shelved.units)
		buildings.merge(shelved.buildings)


func unit_ids(race: String) -> Array:
	return units.keys().filter(func(id: String) -> bool: return units[id].race == race and not id.ends_with("_mobile"))


## Buildings, then the walking form of any that can move.
func building_ids(race: String) -> Array:
	var ids := buildings.keys().filter(func(id: String) -> bool: return buildings[id].race == race)
	return ids + units.keys().filter(func(id: String) -> bool: return units[id].race == race and id.ends_with("_mobile"))


func all_ids(race: String) -> Array:
	var ids := unit_ids(race) + building_ids(race)
	return ids + EXTRAS[race].filter(func(id: String) -> bool: return id not in ids)
