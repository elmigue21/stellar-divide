class_name Defs
extends RefCounted
## Every unit, building and upgrade, read from data/*.json.
## `needs` lists alternatives: owning any one of them is enough.

## What can be dug up: how much there is, how fast it comes out, and the role of the building that goes on it.
const DEPOSITS: Dictionary[StringName, Dictionary] = {
	&"deposit": {name = "Ore Deposit", stock = 3000.0, rich = 1.0, holds = "resource"},
	&"core_deposit": {name = "Corepower Deposit", stock = 2500.0, rich = 1.0, holds = "core"},
	&"worldcore": {name = "Worldcore", stock = 8000.0, rich = 2.0, holds = "core"},
}

var units: Dictionary = {}
var buildings: Dictionary = {}
var upgrades: Dictionary = {}
## Racial specialties that stand on the map, such as rally flags.
var specials: Dictionary = {}
## How each unit and tower attacks: how its body moves and what its weapon shoots. Only for show.
var weapons: Dictionary = {}
## Where each unit's neck is, seen from the side: forwards, up, how far it leans forwards, and how big the head is.
var heads: Dictionary = {}


static func load_all() -> Defs:
	var d := Defs.new()
	d.units = _read("res://data/units.json")
	d.buildings = _read("res://data/buildings.json")
	d.upgrades = _read("res://data/upgrades.json")
	d.specials = _read("res://data/specials.json")
	d.weapons = _read("res://data/weapons.json")
	d.heads = _read("res://data/heads.json")
	return d


func unit(id: StringName) -> Dictionary:
	return units.get(id, {})


func building(id: StringName) -> Dictionary:
	return buildings.get(id, {})


func upgrade(id: StringName) -> Dictionary:
	return upgrades.get(id, {})


func special(id: StringName) -> Dictionary:
	return specials.get(id, {})


func weapon(id: StringName) -> Dictionary:
	return weapons.get(id, {})


func head(id: StringName) -> Array:
	return heads.get(id, [])


## Ids in file order, without hidden ones such as walking towers. `kind` is unit, building or upgrade.
func ids_for(race: StringName, kind: StringName) -> Array[StringName]:
	var table: Dictionary = {&"unit": units, &"building": buildings, &"upgrade": upgrades}[kind]
	var ids: Array[StringName] = []
	for id: StringName in table:
		if table[id].race == String(race) and not table[id].get("hidden", false):
			ids.append(id)
	return ids


## The race's building with this role, such as town_hall.
func building_for(race: StringName, role: String) -> StringName:
	for id in ids_for(race, &"building"):
		if buildings[id].role == role:
			return id
	return &""


static func _read(path: String) -> Dictionary:
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
	assert(parsed is Dictionary, "%s is not valid JSON" % path)
	var table: Dictionary = {}
	for key: String in parsed:
		table[StringName(key)] = parsed[key]
	return table
