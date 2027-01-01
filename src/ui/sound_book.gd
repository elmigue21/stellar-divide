class_name SoundBook
extends RefCounted
## Which sound belongs to what, read from data/sounds.json. Sounds of one kind share their loudness,
## importance and limits; an entry can differ from its kind.

## Hits of one attack come no faster than this, in seconds.
const HIT_GAP := 0.09
const FILES := "res://assets/sounds/%s/%s%s.%s"

var kinds: Dictionary = {}
var sounds: Dictionary = {}
var units: Dictionary = {}
var buildings: Dictionary = {}
var refusals: Dictionary = {}
var _defs: Defs
var _entries: Dictionary[StringName, Dictionary] = {}


func _init(defs: Defs) -> void:
	_defs = defs
	var all: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/sounds.json"))
	kinds = all.kinds
	refusals = all.refusals
	for id: String in all.sounds:
		sounds[StringName(id)] = all.sounds[id]
	for id: String in all.units:
		units[StringName(id)] = all.units[id]
	for id: String in all.buildings:
		buildings[StringName(id)] = all.buildings[id]


## Everything about a sound, its kind's settings included.
func entry(id: StringName) -> Dictionary:
	if not _entries.has(id):
		var own: Dictionary = sounds[id]
		_entries[id] = kinds[own.kind].merged(own, true)
	return _entries[id]


## The files that hold a sound. Common ones have several versions.
func files(id: StringName) -> Array[String]:
	var e := entry(id)
	var list: Array[String] = []
	for i in int(e.takes):
		list.append(FILES % [e.group, id, "" if e.takes == 1 else "_%d" % (i + 1), e.get("ext", "wav")])
	return list


## What a unit says when it is picked (select) or sent (move, attack). Empty until its recordings are there.
func answer(def_id: StringName, mood: StringName) -> StringName:
	var def := _defs.unit(def_id)
	if def.is_empty():
		return &""
	if def.race == "alien":
		return &"alien_select"
	var line := StringName("%s_%s" % [def_id, mood])
	return line if sounds.has(line) else &""


## What leaves a weapon: its shot. Empty for those who fight up close.
func attack(def_id: StringName) -> StringName:
	if not _defs.weapon(def_id).has("shot"):
		return &""
	return StringName(_about(def_id).get("attack", def_id))


## A fighter's weapon on its way. Each of its moves sounds different.
func swing(def_id: StringName, move: String) -> StringName:
	return StringName(_about(def_id).get("attack", "%s_%s" % [def_id, move]))


## What is heard where an attack lands: how depends on the weapon, and the rest on what the victim is made of.
func landing(def_id: StringName, victim: StringName, shielded: bool) -> Array[StringName]:
	var weapon := _defs.weapon(def_id)
	var shot: String = weapon.get("shot", "")
	var heard: Array[StringName] = []
	if weapon.get("hit") == "smash":
		heard.append(&"burst_rock")
	elif shot == "rocket" or weapon.get("burst", "") in ["fire", "plasma", "rock"]:
		heard.append(_impact(weapon))
	elif weapon.has("burst"):
		heard.append(StringName("burst_%s" % weapon.burst))
	elif shot in ["beam", "rail", "bolt", "flak"]:
		heard.append(StringName("burst_%s" % shot))
	if victim == &"":
		return heard
	var body: String = _about(victim).get("body", "wood")
	# Swords and giants' weapons ring out over whatever they strike, even a dummy.
	var blade: String = _about(def_id).get("hit", "")
	if blade != "":
		heard.append(StringName("hit_%s_%s" % [blade, "metal" if shielded or victim == Practice.DUMMY else body]))
	if shielded:
		heard.append(&"hit_shield")
	elif blade != "":
		pass
	elif victim == Practice.DUMMY:
		heard.append(&"hit_dummy")
	elif shot == "flames":
		heard.append(&"hit_flames")
	elif heard.is_empty():
		var how: String = {"bullet": "bullet", "pellets": "pellets", "musket": "ball", "thorns": "thorn", "arrow": "thorn"}.get(
				shot, "blunt" if _about(def_id).get("blunt", false) else "sharp")
		heard.append(StringName("hit_%s_%s" % [how, body]))
		if shot == "arrow":
			heard.append(&"hit_vine")
	return heard


## Rockets, bombs and shells hit harder the bigger they are. Only bombs are small.
static func _impact(weapon: Dictionary) -> StringName:
	var kind: String = weapon.get("burst", "fire")
	var size: float = weapon.get("size", 1.0)
	if kind == "fire" and size < 0.95 and weapon.shot == "lob":
		return &"impact_fire_small"
	return &"impact_fire_big" if kind == "fire" and size > 1.25 else StringName("impact_%s" % kind)


## Everything heard where an attack lands: [seconds after it was let go, sound, decibels]. Nothing is heard
## before the round is there. In a volley each round is a little quieter.
func arrivals(def_id: StringName, victim: StringName, shielded: bool, from: Vector3, to: Vector3) -> Array[Array]:
	var weapon := _defs.weapon(def_id)
	var travel := Shots.travel(weapon, from, to) if weapon.has("shot") else 0.0
	var times := landing_times(def_id)
	var all: Array[Array] = []
	for sound in landing(def_id, victim, shielded):
		var quieter := -3.0 * log(times.size()) / log(10.0) if sounds[sound].kind == "impact" else 0.0
		for after in times:
			all.append([travel + after, sound, quieter])
	return all


## When the rounds of one attack land, in seconds after the first. Not every bullet of a stream is heard.
func landing_times(def_id: StringName) -> Array[float]:
	var weapon := _defs.weapon(def_id)
	var moments: Array[float] = [0.0]
	if weapon.get("shot") != "flames":
		for i in range(1, int(weapon.get("rounds", 1))):
			if i * weapon.gap - moments[-1] >= HIT_GAP:
				moments.append(i * weapon.gap)
	return moments


func death(def_id: StringName) -> StringName:
	var own := StringName("%s_death" % def_id)
	if sounds.has(own):
		return own
	var def := _defs.unit(def_id)
	if not def.is_empty():
		return StringName("%s_%s_death" % [def.race, "light" if def["class"] == "worker" else def["class"]])
	if not _defs.building(def_id).is_empty():
		return StringName("%s_collapse" % _defs.building(def_id).race)
	if _defs.special(def_id).is_empty():
		return &""
	return &"hit_dummy" if def_id == Practice.DUMMY else &"hit_blunt_wood"


## Footsteps. Some walk unlike the rest of their kind.
func step(def_id: StringName) -> StringName:
	var def := _defs.unit(def_id)
	if def.is_empty():
		return &""
	var own := StringName("%s_step" % def_id)
	if def.has("tower"):
		own = &"dwarf_tower_step"
	if String(def.get("role", "")).begins_with("vehicle"):
		own = StringName("%s_vehicle_%s" % [def.race, "step" if def.race == "elf" else "roll"])
	return own if sounds.has(own) else StringName("%s_%s_step" % [def.race, def["class"]])


## A machine setting off or coming to rest. What is alive has no gears.
func gear(def_id: StringName, going: bool) -> StringName:
	var def := _defs.unit(def_id)
	if def.get("class", "") != "mech" or def_id == &"dwarf_iron_golem":
		return &""
	var id := StringName("%s_mech_%s" % [def.race, "start" if going else "stop"])
	return id if sounds.has(id) else &""


## What marks the spot of a new building.
func placed(race: String) -> StringName:
	var own := StringName("%s_place" % race)
	return own if sounds.has(own) else &"ui_spot_good"


## Heavy things can be heard drawing back for a blow.
func windup(def_id: StringName) -> StringName:
	var def := _defs.unit(def_id)
	var id := StringName("%s_windup" % def.get("race", ""))
	return id if def.get("class", "") in ["heavy", "mech"] and sounds.has(id) else &""


func refusal(reason: String) -> StringName:
	return StringName(refusals.get(reason, "ui_refused"))


func _about(def_id: StringName) -> Dictionary:
	return units.get(def_id, buildings.get(def_id, {}))
