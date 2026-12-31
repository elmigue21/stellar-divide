class_name Side
extends RefCounted
## One player's standing in the match.

var id := 0
var team := 0
var race: StringName = &"human"
var name := ""
var ore := 300.0
var corepower := 100.0
var upgrades: Dictionary[StringName, bool] = {}
var alive := true
## Seconds until the next Death from Above.
var drop_wait := 0.0
## Seconds since it last had a finished town hall, and whether that has exposed it.
var without_hall := 0.0
var revealed := false
## Shortcuts from Practice that are switched on, and the money it had before it was unlimited.
var helps: Dictionary[StringName, bool] = {}
var own_money := Vector2.ZERO
## What the Worldforge has swallowed. Dwarves only.
var forged := 0.0
const FORGE_LEVELS: Array[float] = [1500.0, 4000.0, 8000.0]
const FORGE_ARMOR := 0.05
## For the scoreboard: units trained, lost and felled, buildings put up and razed, and ore gathered.
var tally: Dictionary[StringName, float] = {trained = 0.0, lost = 0.0, felled = 0.0, built = 0.0, razed = 0.0, mined = 0.0}


## Why something with this price can't be paid for, or "". The screen judges with this too.
static func short_of(def: Dictionary, ore_: float, corepower_: float) -> String:
	if ore_ < def.cost:
		return "Not enough Ore."
	return "Not enough Corepower." if corepower_ < def.get("core", 0) else ""


func cant_pay(def: Dictionary) -> String:
	return short_of(def, ore, corepower)


func pay(def: Dictionary) -> void:
	get_back(def, -1.0)


## Adds a share of a price.
func get_back(def: Dictionary, share := 1.0) -> void:
	ore += def.cost * share
	corepower += def.get("core", 0) * share


## The combined amount of every researched upgrade with this effect.
func upgrade_total(sim: Sim, effect: String) -> float:
	var total := 0.0
	for id in upgrades:
		var def := sim.defs.upgrade(id)
		if def.get("effect") == effect:
			total += def.amount
	return total


## How large an army it may have: what its finished buildings make room for.
func supply(sim: Sim) -> int:
	if helps.has(&"money"):
		return Production.ARMY_CAP
	var total := 0
	for e in sim.structures:
		if e.side == id and e.kind == Entity.Kind.BUILDING and e.finished and e.connected:
			total += int(e.def.get("supply", 0))
	return mini(total, Production.ARMY_CAP)


## Why it can't have `more` army units, or "".
func no_room(sim: Sim, more: int) -> String:
	var wanted := population(sim) + more
	if wanted > Production.ARMY_CAP:
		return "Your army is at its limit."
	return no_supply(sim.defs, race) if wanted > supply(sim) else ""


static func no_supply(defs: Defs, race_: StringName) -> String:
	return "You need a %s for more troops." % defs.building(defs.building_for(race_, "supply")).name


## How often the dwarves' Worldforge has grown.
func forge_level() -> int:
	return FORGE_LEVELS.filter(func(needed: float) -> bool: return forged >= needed).size() if race == &"dwarf" else 0


## Army units standing or in training.
func population(sim: Sim) -> int:
	return count_units(sim, false)


## Workers, or the population used by everything else.
func count_units(sim: Sim, workers: bool) -> int:
	var total := 0
	for e in sim.units:
		if e.side == id:
			total += _weight(e.def, workers)
	for e in sim.structures:
		if e.side == id:
			if e.change_to != &"":
				total += _weight(sim.defs.unit(e.change_to), workers)
			for job in e.queue:
				if not job.upgrade:
					total += _weight(sim.defs.unit(job.def), workers)
	return total


static func _weight(def: Dictionary, workers: bool) -> int:
	return int(def.pop == 0) if workers else int(def.pop)


static func make(id_: int, team_: int, race_: StringName, name_: String) -> Side:
	var side := Side.new()
	side.id = id_
	side.team = team_
	side.race = race_
	side.name = name_
	return side
