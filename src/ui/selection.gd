class_name Selection
extends RefCounted
## What the player has selected, and what a click means for it.

signal changed
## Another of the player's races is being played now.
signal side_taken(side: int)

var state: ClientState
var defs: Defs
var sides: Array
var my_side: int
## The sides the player can take over: all of them in a sandbox, none in an ordinary match.
var hands: Array = []
var ids: Array[int] = []
## The one kind that leads after cycling through them, or "" while the costliest does.
var kind: StringName = &""
var _groups: Dictionary[int, Array] = {}
var _last_base := -1


func _init(state_: ClientState, defs_: Defs, sides_: Array, my_side_: int) -> void:
	state = state_
	defs = defs_
	sides = sides_
	my_side = my_side_
	state.gone.connect(_forget)
	state.shown.connect(_let_go_under)


## Picking something of another side the player has takes that side over.
func pick(list: Array) -> void:
	if not list.is_empty() and not list.any(is_mine):
		reach_for(list[0])
	ids.assign(list)
	kind = &""
	changed.emit()


## Takes over the side this belongs to, if the player has it.
func reach_for(id: int) -> void:
	if state.entities.has(id) and hands.has(state.entities[id].side):
		take(state.entities[id].side)


func take(side: int) -> void:
	if side == my_side or not hands.has(side):
		return
	my_side = side
	ids.clear()
	kind = &""
	side_taken.emit(side)
	changed.emit()


## Selects the player's units among these, or their buildings if there are no units.
func pick_box(list: Array) -> void:
	if not list.any(is_mine):
		for id: int in list:
			if hands.has(state.entities[id].side):
				reach_for(id)
				break
	var mine := list.filter(is_mine)
	var units := mine.filter(is_unit)
	pick(units if not units.is_empty() else mine.filter(is_building))


func add(list: Array) -> void:
	for id: int in list:
		if ids.has(id):
			ids.erase(id)
		else:
			ids.append(id)
	changed.emit()


func save_group(number: int) -> void:
	_groups[number] = ids.duplicate()


## Adds the selection to a group.
func grow_group(number: int) -> void:
	var group: Array = _groups.get_or_add(number, [])
	group.append_array(ids.filter(func(id: int) -> bool: return not group.has(id)))


## Returns whether there was anyone in it.
func recall_group(number: int) -> bool:
	if _groups.get(number, []).is_empty():
		return false
	pick(_groups[number])
	return true


## Selects every fighter the player has.
func pick_army() -> void:
	pick(state.entities.keys().filter(func(id: int) -> bool: return is_mine(id) and is_unit(id) and not is_worker(id)))


## The selected thing worth showing first: the costliest, unless another kind has been cycled to.
func lead() -> int:
	var best := -1
	for id in ids:
		if _leads(id) and (best < 0 or _cost(id) > _cost(best)):
			best = id
	return best


## Lets the next kind in the selection lead, from the costliest down.
func next_kind() -> void:
	var kinds: Array[StringName] = []
	var costs: Dictionary[StringName, float] = {}
	for id in ids:
		costs[state.entities[id].def_id] = _cost(id)
	kinds.assign(costs.keys())
	if kinds.size() < 2:
		return
	kinds.sort_custom(func(a: StringName, b: StringName) -> bool:
		return String(a) < String(b) if costs[a] == costs[b] else costs[a] > costs[b])
	kind = kinds[(kinds.find(state.entities[lead()].def_id) + 1) % kinds.size()]
	changed.emit()


func _leads(id: int) -> bool:
	return kind == &"" or state.entities[id].def_id == kind


func _cost(id: int) -> float:
	var def_id := state.entities[id].def_id
	return defs.unit(def_id).get("cost", defs.building(def_id).get("cost", 0))


## Where the selection is: at whoever stands nearest to the middle of it, or INF when nothing is selected.
func middle() -> Vector2:
	var average := Vector2.ZERO
	for id in ids:
		average += state.entities[id].pos / ids.size()
	var best := Vector2.INF
	for id in ids:
		if best == Vector2.INF or state.entities[id].pos.distance_to(average) < best.distance_to(average):
			best = state.entities[id].pos
	return best


## Where the next of the player's town halls stands, or INF if there is none.
func next_base() -> Vector2:
	var halls := state.entities.keys().filter(func(id: int) -> bool:
		return is_mine(id) and defs.building(state.entities[id].def_id).get("role") == "town_hall")
	if halls.is_empty():
		return Vector2.INF
	halls.sort()
	_last_base = halls[(halls.find(_last_base) + 1) % halls.size()]
	return state.entities[_last_base].pos


func is_mine(id: int) -> bool:
	return state.entities.has(id) and state.entities[id].side == my_side


func is_unit(id: int) -> bool:
	return not defs.unit(state.entities[id].def_id).is_empty()


func is_building(id: int) -> bool:
	return not defs.building(state.entities[id].def_id).is_empty()


func is_worker(id: int) -> bool:
	return defs.unit(state.entities[id].def_id).get("class") == "worker"


func is_enemy(id: int) -> bool:
	var side := state.entities[id].side
	if state.entities[id].def_id == Beacons.ID:
		return false  # Nobody fights a beacon: standing there takes it.
	if state.entities[id].def_id == Practice.DUMMY:
		return true
	if defs.unit(state.entities[id].def_id).get("race") == "alien":
		return true
	return side >= 0 and sides[side].team != sides[my_side].team


## Units and buildings of the player's own team.
func can_guard(id: int) -> bool:
	if not state.entities.has(id) or not (is_unit(id) or is_building(id)):
		return false
	var side := state.entities[id].side
	return side >= 0 and sides[side].team == sides[my_side].team


func my_units() -> Array:
	return ids.filter(func(id: int) -> bool: return is_mine(id) and is_unit(id))


## The player's selected units that have a skill at work: "load", "builds" or "repairs".
func skilled(skill: String) -> Array:
	return my_units().filter(func(id: int) -> bool: return defs.unit(state.entities[id].def_id).get(skill, 0) > 0)


## Whether workers could mend this: a building or machine of the player's team that has lost some health.
func needs_mending(id: int) -> bool:
	if not can_guard(id) or not state.entities[id].finished or state.entities[id].hp >= 0.999:
		return false
	return is_building(id) or Repair.is_machine(defs.unit(state.entities[id].def_id))


func my_buildings() -> Array:
	return ids.filter(func(id: int) -> bool: return is_mine(id) and is_building(id))


## The obvious order for a right-click. `target_id` is -1 for open ground. Empty means do nothing.
func order_for_click(target_id: int, pos: Vector2) -> Dictionary:
	var units := my_units()
	if units.is_empty():
		var buildings := my_buildings()
		if buildings.is_empty():
			return {}
		if target_id >= 0 and is_mine(target_id) and state.entities[target_id].def_id == &"human_rally_flag":
			pos = state.entities[target_id].pos
		return {type = &"rally", units = buildings, pos = pos}
	if target_id >= 0:
		if is_enemy(target_id):
			return {type = &"attack", units = units, target = target_id, pos = state.entities[target_id].pos}
		var menders := skilled("repairs").filter(func(id: int) -> bool: return id != target_id)
		var mend := needs_mending(target_id) and not menders.is_empty()
		var deposit := _deposit_under(target_id)
		if deposit >= 0 and not skilled("load").is_empty() \
				and not (mend and Defs.DEPOSITS[state.entities[deposit].def_id].holds == "core"):
			return {type = &"gather", units = skilled("load"), target = deposit}
		if is_mine(target_id) and is_building(target_id) and not state.entities[target_id].finished \
				and not skilled("builds").is_empty():
			return {type = &"join", units = units, target = target_id}
		if mend:
			return {type = &"repair", units = menders, target = target_id}
	return {type = &"move", units = units, pos = pos}


## The deposit that was clicked, or that a clicked refinery of the player's team stands on, or -1.
func _deposit_under(id: int) -> int:
	var e := state.entities[id]
	if Defs.DEPOSITS.has(e.def_id):
		return id
	if can_guard(id) and e.finished and defs.building(e.def_id).get("role") in ["resource", "core"]:
		for other: ClientState.Seen in state.entities.values():
			if Defs.DEPOSITS.has(other.def_id) and other.pos.distance_to(e.pos) < 1.0:
				return other.id
	return -1


## The building that stands on a deposit, or -1. Such a deposit can't be selected: every click is for the building.
func cover_of(id: int) -> int:
	if not state.entities.has(id) or not Defs.DEPOSITS.has(state.entities[id].def_id):
		return -1
	for other: ClientState.Seen in state.entities.values():
		if other.pos.distance_to(state.entities[id].pos) < 1.0 and is_building(other.id):
			return other.id
	return -1


## What a click on something is for: the building, where a deposit sticks out from under it.
func meant(id: int) -> int:
	var cover := cover_of(id)
	return cover if cover >= 0 else id


## Why the player can't afford or unlock something yet, or "". The host has the final say.
func why_not(def_id: StringName) -> String:
	var def := {}
	for table: Dictionary in [defs.units, defs.buildings, defs.upgrades, defs.specials]:
		def = table.get(def_id, def)
	var upgrades: Array = state.own.get("upgrades", [])
	if defs.upgrades.has(def_id):
		if upgrades.has(def_id):
			return "You already have that."
		for need: String in def.needs:
			if not upgrades.has(StringName(need)):
				return "Needs %s first." % defs.upgrade(need).name
	elif not def.get("needs", []).is_empty():
		var owned := state.entities.values().any(func(e: ClientState.Seen) -> bool:
			return e.side == my_side and e.finished and def.needs.has(String(e.def_id)))
		if not owned:
			return "Needs a %s first." % " or ".join(def.needs.map(func(id: String) -> String: return defs.building(id).name))
	if def.get("pop", 0) > 0:
		var wanted: int = state.own.get("army", 0) + int(def.pop)
		if wanted > Production.ARMY_CAP:
			return "Your army is at its limit."
		if wanted > state.own.get("supply", Production.ARMY_CAP):
			return Side.no_supply(defs, StringName(def.race))
	return Side.short_of(def, state.own.get("ore", 0.0), state.own.get("corepower", 0.0))


## How many of a unit to queue at once: as many as fit in the queue and can be paid for, but always one.
func how_many(building: int, def_id: StringName) -> int:
	var def := defs.unit(def_id)
	var room: int = Production.QUEUE_LIMIT - state.own.get("buildings", {}).get(building, {}).get("queue", []).size()
	var paid := int(state.own.get("ore", 0.0) / maxf(def.cost, 1.0))
	if def.get("core", 0) > 0:
		paid = mini(paid, int(state.own.get("corepower", 0.0) / def.core))
	var places: int = Production.WORKER_CAP - state.own.get("workers", 0) if def.pop == 0 \
			else (state.own.get("supply", Production.ARMY_CAP) - state.own.get("army", 0)) / int(def.pop)
	return maxi(1, mini(room, mini(paid, places)))


func _let_go_under(id: int) -> void:
	if is_building(id):
		for other: int in state.entities:
			if cover_of(other) == id:
				_forget(other, false)


func _forget(id: int, _died: bool) -> void:
	for number in _groups:
		_groups[number].erase(id)
	if ids.has(id):
		ids.erase(id)
		if not ids.any(_leads):
			kind = &""
		changed.emit()


## What the dwarves' Fortress Protocol does with the selection: towers get up, walkers dig in. Empty if nobody can.
func fortress_order() -> Dictionary:
	if not can_detach().is_empty():
		return {type = &"detach", units = can_detach()}
	return {} if can_anchor().is_empty() else {type = &"anchor", units = can_anchor()}


## Standing towers that can get up, and anything dug in.
func can_detach() -> Array:
	return ids.filter(func(id: int) -> bool:
		if not is_mine(id) or not _leads(id):
			return false
		var e := state.entities[id]
		return not e.changing and e.finished and (e.anchored or defs.building(e.def_id).has("mobile")))


## Walking towers and the like that can dig in.
func can_anchor() -> Array:
	return my_units().filter(func(id: int) -> bool:
		var e := state.entities[id]
		return _leads(id) and not e.changing and not e.anchored and defs.unit(e.def_id).get("anchors", false))


## Who goes on a Death from Above drop: selected infantry, or else those nearest to a War Camp.
func can_drop() -> Array:
	var classes := ["light", "heavy"] if state.own.get("upgrades", []).has(&"orc_heavy_pods") else ["light"]
	var fits := func(id: int) -> bool: return classes.has(defs.unit(state.entities[id].def_id).get("class"))
	var chosen := my_units().filter(fits)
	if not chosen.is_empty():
		return chosen
	var halls := state.entities.values().filter(func(e: ClientState.Seen) -> bool:
		return is_mine(e.id) and e.finished and defs.building(e.def_id).get("role") == "town_hall")
	var away: Dictionary[int, float] = {}
	for id: int in state.entities:
		if is_mine(id) and not state.entities[id].airborne and fits.call(id):
			for hall: ClientState.Seen in halls:
				away[id] = minf(away.get(id, INF), hall.pos.distance_to(state.entities[id].pos))
	var near := away.keys().filter(func(id: int) -> bool: return away[id] <= Drops.SQUAD_REACH)
	near.sort_custom(func(a: int, b: int) -> bool: return away[a] < away[b])
	return near.slice(0, Drops.SQUAD)


func why_not_drop() -> String:
	if state.own.get("drop_wait", 0.0) > 0.0:
		return "The next drop is ready in %d s." % ceili(state.own.drop_wait)
	if can_drop().is_empty():
		return "No infantry is waiting beside a War Camp."
	if state.own.get("ore", 0.0) < Drops.SQUAD_COST:
		return "Not enough Ore."
	return ""
