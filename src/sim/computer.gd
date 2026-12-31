class_name Computer
extends RefCounted
## Plays one side with ordinary orders. It knows only what its team can see and what it remembers.

## How well it plays. Every level keeps to the same rules, prices and sight as a person; the easier ones are only slower:
## steps between thoughts, the largest army, workers, deposits, things in each queue, the size of its first wave, seconds before that,
## and whether it researches and uses its race's own trick.
const LEVELS: Dictionary[StringName, Dictionary] = {
	&"easy": {think = 80, army = 14, workers = 5, deposits = 2, queue = 1, wave = 10, attack = 420.0, clever = false},
	&"normal": {think = 60, army = 24, workers = 6, deposits = 2, queue = 1, wave = 12, attack = 270.0, clever = true},
	&"hard": {think = 20, army = 1000, workers = 8, deposits = 4, queue = 2, wave = 26, attack = 0.0, clever = true},
}
## [role, how many, army size to have first], in the order it wants them.
const BUILD_ORDER := [["resource", 1, 0], ["melee", 1, 0], ["ranged", 1, 2], ["ground_tower", 1, 4],
		["resource", 2, 8], ["upgrade", 1, 10], ["heavy", 1, 12], ["resource", 3, 16], ["mech", 1, 18],
		["melee", 2, 20], ["ground_tower", 2, 22], ["ranged", 2, 24], ["resource", 4, 28], ["mech", 2, 32]]
const WORKERS := {&"human": 8, &"elf": 7, &"dwarf": 7, &"orc": 0}
const WAVE_GROWTH := 6
const LARGEST_WAVE := 50
const CLEARING_ARMY := 8
## The camp in the middle of the map is twice as strong.
const MIDDLE_ARMY := 16
const ALARM_DISTANCE := 22.0
const NEAR := 10.0
const ERRAND_SECONDS := 150.0
const SPROUTS := 4
const WAITING := -1.0

var known_enemies: Dictionary[int, Vector2] = {}

var _sim: Sim
var _side: Side
var _level: Dictionary
var _rng := RandomNumberGenerator.new()
## Where it lives, and where the army waits.
var _home := Vector2.ZERO
var _camp := Vector2.ZERO
var _wave: Array[int] = []
var _wave_goal := Vector2.ZERO
var _wave_began := 0
var _wave_strength := 0
var _next_wave := 0
## The deposit it is trying to take, or INF, and since when.
var _claim := Vector2.INF
var _claim_began := 0
## Deposits it gave up on, and when to try again.
var _given_up: Dictionary[Vector2, int] = {}
## When it last had a look at each deposit, for finding the enemy.
var _looked: Dictionary[Vector2, int] = {}

# Gathered afresh each time it thinks.
var _army: Array[Entity] = []
var _workers: Array[Entity] = []
var _buildings: Array[Entity] = []
var _threats: Array[Entity] = []


func _init(sim: Sim, side_id: int, level: StringName = &"hard") -> void:
	_level = LEVELS[level]
	_next_wave = _level.wave
	_sim = sim
	_side = sim.sides[side_id]
	_rng.seed = side_id + 1 + sim.map.size
	_home = sim.map.starts[side_id]
	for spot in sim.map.deposits:
		_looked[spot] = -1


## Call after every step of the simulation.
func step() -> void:
	if not _side.alive or _sim.winner_team != -1 or (_sim.tick + _side.id * 3) % int(_level.think) != 0:
		return
	_take_stock()
	if _buildings.is_empty():
		return
	var saving := _build()
	_train(saving)
	_research(saving)
	_command()
	if _level.clever:
		_use_specialty()


func _order(order: Dictionary) -> bool:
	return _sim.issue(_side.id, order) == ""


static func _ids(list: Array[Entity]) -> Array[int]:
	var ids: Array[int] = []
	for e in list:
		ids.append(e.id)
	return ids


func _take_stock() -> void:
	_army.clear()
	_workers.clear()
	_buildings.clear()
	_threats.clear()
	for e in _sim.units:
		if e.side == _side.id:
			(_workers if e.def["class"] == "worker" else _army).append(e)
	for e in _sim.structures:
		if e.side == _side.id and e.kind in [Entity.Kind.BUILDING, Entity.Kind.DROP]:
			_buildings.append(e)
		elif e.kind == Entity.Kind.BUILDING and e.team != _side.team and _sim.can_see(_side.id, e):
			known_enemies[e.id] = e.pos
	for id: int in known_enemies.keys():
		if _sim.is_visible(_side.id, known_enemies[id]) and not _sim.entities.has(id):
			known_enemies.erase(id)
	for spot in _looked:
		if _sim.is_visible(_side.id, spot):
			_looked[spot] = _sim.tick
	for e in _buildings:
		if e.def.role == "town_hall":
			_home = e.pos
			break
	_camp = _sim.nav.nearest_free(_home + _home.direction_to(Vector2.ONE * _sim.map.size / 2.0) * 9.0)
	for e in _sim.units:
		if e.team != _side.team and e.team != Aliens.TEAM and _sim.can_see(_side.id, e) \
				and _buildings.any(func(b: Entity) -> bool: return b.pos.distance_to(e.pos) < ALARM_DISTANCE):
			_threats.append(e)


# --- Building ---

## Works on the next thing in the build order. Returns the minerals to leave alone for it.
func _build() -> float:
	_man_sites()
	if not _sim.has_town_hall(_side.id):
		return _raise("town_hall", _home)
	if _buildings.any(func(e: Entity) -> bool: return not e.finished and e.def.role != "ground_tower"):
		return 0.0
	var wanted := BUILD_ORDER.duplicate()
	if _sim.sides.any(func(s: Side) -> bool: return s.team != _side.team and s.race == &"orc"):
		wanted.insert(6, ["air_tower", 1, 12])
	var strength := _side.population(_sim)
	for item: Array in wanted:
		var def_id := _sim.defs.building_for(_side.race, item[0])
		if (item[0] == "resource" and item[1] > _level.deposits) or (item[0] == "upgrade" and not _level.clever):
			continue
		if _count(item[0]) >= item[1] or _sim.missing_need(_side.id, _sim.defs.building(def_id).needs) != "":
			continue
		if strength < item[2]:
			return 0.0
		if item[0] == "resource":
			if _claim == Vector2.INF:
				_choose_claim()
			if _claim == Vector2.INF:
				continue
			var price := _take_claim(def_id)
			if price == WAITING:
				continue  # The army is still on it.
			return price
		return _raise(item[0], _camp if item[0].ends_with("tower") else _home)
	return 0.0


## How many it has, sites included. Worked-out refineries don't count.
func _count(role: String) -> int:
	return _buildings.filter(func(e: Entity) -> bool:
		if e.def.role != role:
			return false
		var deposit: Entity = _sim.entities.get(e.deposit_id)
		return role != "resource" or not e.finished or (deposit != null and deposit.stock > 0.0)).size()


## Builds something near a spot. Returns its cost while it can't yet pay for it.
func _raise(role: String, around: Vector2) -> float:
	var def_id := _sim.defs.building_for(_side.race, role)
	var def := _sim.defs.building(def_id)
	if _side.minerals < def.cost:
		return def.cost
	var size := int(def.size)
	for i in 260:
		var spot := NavGrid.snapped_center(around + Vector2.from_angle(i * 2.39996) * (3.0 + sqrt(i) * 1.1), size)
		# Room to walk all around it, so nothing gets walled in.
		if _sim.nav.is_free(NavGrid.corner(spot, size + 2), size + 2) and _place(def_id, spot):
			return 0.0
	return 0.0


func _place(def_id: StringName, spot: Vector2) -> bool:
	return Construction.can_place(_sim, _side.id, def_id, spot) == "" \
			and _order({type = &"build", units = _builders(spot), def = def_id, pos = spot})


## The workers to send: several for humans, who build faster together, else the nearest.
func _builders(spot: Vector2) -> Array[int]:
	var free := _workers.filter(func(e: Entity) -> bool: return e.order.get("type") != &"build")
	free.sort_custom(func(a: Entity, b: Entity) -> bool:
		return a.pos.distance_squared_to(spot) < b.pos.distance_squared_to(spot))
	return _ids(free.slice(0, 3 if _side.race == &"human" else 1))


## Sends someone to sites whose builder has died or been called away.
func _man_sites() -> void:
	for e in _workers:
		var deposit := Mining.nearest_deposit(_sim, _side.id, _home) if e.order.is_empty() else null
		if deposit != null:
			_order({type = &"gather", units = [e.id], target = deposit.id})
	for site in _buildings:
		if site.finished or site.self_building or site.kind == Entity.Kind.DROP:
			continue
		if not _workers.any(func(e: Entity) -> bool: return e.order.get("target") == site.id):
			var crew := _builders(site.pos)
			if not crew.is_empty():
				_order({type = &"join", units = crew, target = site.id})


## Picks the closest deposit that looks free.
func _choose_claim() -> void:
	var strength := _side.population(_sim)
	for spot in _sim.map.deposits:
		if _given_up.get(spot, 0) > _sim.tick or _taken(spot):
			continue
		if strength < MIDDLE_ARMY and not _sim.map.camps.is_empty() and spot == _sim.map.camps[-1]:
			continue
		if _claim == Vector2.INF or spot.distance_to(_home) < _claim.distance_to(_home):
			_claim = spot
	_claim_began = _sim.tick


func _taken(spot: Vector2) -> bool:
	return _buildings.any(func(e: Entity) -> bool: return e.pos.distance_to(spot) < 2.0) \
			or known_enemies.values().any(func(p: Vector2) -> bool: return p.distance_to(spot) < 15.0) \
			or _sim.structures.any(func(e: Entity) -> bool:
				return e.team == _side.team and e.kind == Entity.Kind.BUILDING and e.pos.distance_to(spot) < 2.0)


## Returns what to save for it, or WAITING while the place isn't safe.
func _take_claim(def_id: StringName) -> float:
	var def := _sim.defs.building(def_id)
	if _taken(_claim):
		_claim = Vector2.INF
		return 0.0
	if _sim.tick - _claim_began > ERRAND_SECONDS / Sim.DT:
		_given_up[_claim] = _sim.tick + int(ERRAND_SECONDS / Sim.DT)
		_claim = Vector2.INF
		return 0.0
	# _command() sends the army there first; nobody builds in front of a camp.
	if not _sim.is_visible(_side.id, _claim) or _enemies_at(_claim, NEAR):
		return WAITING
	if _side.race == &"elf" and not Network.covers(_sim, _side.id, _claim, int(def.size)):
		if Network.covers(_sim, _side.id, _claim, int(def.size), true):
			return def.cost  # Its roots will be there in seconds: nothing else goes first.
		var before := _side.minerals
		var saving := _raise("town_hall", _claim)
		if _side.minerals < before:
			_claim_began = _sim.tick  # Planted. Growing takes a while, so the errand starts over.
		return saving
	if _side.minerals < def.cost:
		return def.cost
	if _place(def_id, _claim):
		_claim = Vector2.INF
	return 0.0


func _enemies_at(spot: Vector2, distance: float) -> bool:
	return _sim.near(spot, distance).any(_is_enemy)


func _is_enemy(e: Entity) -> bool:
	return e.team != _side.team and e.kind != Entity.Kind.DEPOSIT and _sim.can_see(_side.id, e)


# --- Training ---

func _train(saving: float) -> void:
	var worker := StringName("%s_worker" % _side.race)
	if _side.count_units(_sim, true) < mini(WORKERS[_side.race], _level.workers):
		for e in _buildings:
			if e.def.role == "town_hall" and e.finished and e.queue.is_empty():
				_order({type = &"train", target = e.id, def = worker})
				break
	if _side.population(_sim) >= _level.army:
		return
	for e in _buildings:
		if not e.finished or e.queue.size() >= _level.queue or not e.connected:
			continue
		var choices := _sim.defs.ids_for(_side.race, &"unit").filter(func(id: StringName) -> bool:
			var def := _sim.defs.unit(id)
			return def.from == String(e.def_id) and def.pop > 0 and _sim.missing_need(_side.id, def.needs) == "")
		if choices.is_empty():
			continue
		var pick: StringName = choices[_rng.randi() % choices.size()]
		if _side.minerals >= saving + _sim.defs.unit(pick).cost:
			_order({type = &"train", target = e.id, def = pick})


func _research(saving: float) -> void:
	if _army.size() < CLEARING_ARMY or not _level.clever:
		return
	for e in _buildings:
		if e.def.role != "upgrade" or not e.finished or not e.queue.is_empty():
			continue
		for id in _sim.defs.ids_for(_side.race, &"upgrade"):
			if _side.minerals >= saving + _sim.defs.upgrade(id).cost + 100 \
					and _order({type = &"research", target = e.id, def = id}):
				return


# --- The army ---

func _command() -> void:
	var here: Array[Entity] = []
	var wave: Array[Entity] = []
	for e in _army:
		(wave if _wave.has(e.id) else here).append(e)
	if not _threats.is_empty():
		# Everyone at home helps, and so does a wave that hasn't got far.
		var goal := _threats[0].pos
		var near_home := wave.filter(func(e: Entity) -> bool: return e.pos.distance_to(_home) < 45.0)
		here.append_array(near_home)
		_send(here, goal)
		wave = wave.filter(func(e: Entity) -> bool: return not near_home.has(e))
	elif _claim != Vector2.INF and here.size() >= mini(CLEARING_ARMY, maxi(_side.population(_sim) / 2, 1)) \
			and _side.population(_sim) >= CLEARING_ARMY:
		_send(here, _claim)
	else:
		# A small army doesn't wait to become bigger than it may.
		if _weigh(here) >= mini(_next_wave, _level.army * 3 / 4) and wave.is_empty() and _sim.tick * Sim.DT >= _level.attack:
			begin_wave(here, _next_target())
			return
		_send(here, _camp)
	_lead(wave)


static func _weigh(list: Array[Entity]) -> int:
	var total := 0
	for e in list:
		total += int(e.def.pop)
	return total


## Sends troops off to attack a place.
func begin_wave(troops: Array[Entity], goal: Vector2) -> void:
	_wave = _ids(troops)
	_wave_strength = _weigh(troops)
	_wave_goal = goal
	_wave_began = _sim.tick
	_next_wave = mini(_next_wave + WAVE_GROWTH, LARGEST_WAVE)
	_send(troops, goal)


func _lead(wave: Array[Entity]) -> void:
	_wave = _ids(wave)
	if wave.is_empty():
		return
	if _weigh(wave) * 3 < _wave_strength:
		_wave = []  # Too few left; they walk back to the others.
		return
	var middle := _middle(wave)
	if middle.distance_to(_wave_goal) < NEAR and not _enemies_at(_wave_goal, NEAR) \
			or not known_enemies.is_empty() and not known_enemies.values().has(_wave_goal):
		_wave_goal = _next_target(middle)
	_send(wave, _wave_goal)


static func _middle(list: Array[Entity]) -> Vector2:
	var sum := Vector2.ZERO
	for e in list:
		sum += e.pos
	return sum / list.size()


## The closest enemy building it knows of, else the deposit it has looked at least lately.
func _next_target(from := _home) -> Vector2:
	var best := Vector2.INF
	for pos: Vector2 in known_enemies.values():
		if best == Vector2.INF or pos.distance_squared_to(from) < best.distance_squared_to(from):
			best = pos
	if best != Vector2.INF:
		return best
	for spot in _looked:
		if best == Vector2.INF or _looked[spot] < _looked[best] \
				or (_looked[spot] == _looked[best] and spot.distance_squared_to(from) < best.distance_squared_to(from)):
			best = spot
	return best


## Attack-moves whoever isn't already there or on the way.
func _send(list: Array[Entity], goal: Vector2) -> void:
	var idle := list.filter(func(e: Entity) -> bool:
		if not e.can_act() or e.anchored:
			return false
		if e.order.get("type") == &"attack_move" and e.order.pos.distance_to(goal) < 4.0:
			return false
		return e.pos.distance_to(goal) > 7.0 and (e.target_id < 0 or not e.order.is_empty()))
	if not idle.is_empty():
		_order({type = &"attack_move", units = _ids(idle), pos = goal})


# --- One simple use of each race's own trick ---

func _use_specialty() -> void:
	var fighting := _army.filter(func(e: Entity) -> bool: return e.target_id >= 0)
	match _side.race:
		&"human":
			if fighting.size() >= 4:
				_plant_flag(_middle(fighting))
			elif _army.size() >= 6 and _side.minerals > 150:
				_plant_flag(_camp)
		&"elf":
			var sprouts := _sim.specials.filter(func(e: Entity) -> bool: return e.side == _side.id)
			if sprouts.size() < SPROUTS and _army.size() >= 4 and _side.minerals > 120:
				_order({type = &"sprout", pos = _camp + Vector2.from_angle(sprouts.size() * TAU / SPROUTS) * 3.0})
		&"dwarf":
			_dig_in()
		&"orc":
			_drop_reinforcements()


func _plant_flag(spot: Vector2) -> void:
	var flags := _sim.specials.filter(func(e: Entity) -> bool: return e.side == _side.id)
	if flags.any(func(e: Entity) -> bool: return e.pos.distance_to(spot) < e.def.radius):
		return
	if flags.size() >= _sim.defs.special(&"human_rally_flag").limit:
		_order({type = &"cancel", target = flags[0].id})
	_order({type = &"flag", pos = _sim.nav.nearest_free(spot)})


## Iron Golems anchor once they are at someone's throat, and get up when nobody is left to hit.
func _dig_in() -> void:
	for e in _army:
		if e.def_id != &"dwarf_iron_golem" or e.change_left > 0.0:
			continue
		var reach: float = e.def.range + (0.5 if e.anchored else 0.0)
		var busy := _sim.near(e.pos, reach + e.radius + 5.0).any(func(o: Entity) -> bool:
			return _is_enemy(o) and e.gap_to(o) <= reach)
		if busy != e.anchored:
			_order({type = &"detach" if e.anchored else &"anchor", units = [e.id]})


## Drops the troops waiting at home onto a wave that has reached the enemy.
func _drop_reinforcements() -> void:
	if _side.drop_wait > 0.0 or _side.minerals < Drops.SQUAD_COST or _wave.is_empty():
		return
	var wave := _army.filter(func(e: Entity) -> bool: return _wave.has(e.id))
	if wave.is_empty() or not wave.any(func(e: Entity) -> bool: return e.target_id >= 0):
		return
	var spot := _middle(wave)
	if spot.distance_to(_home) < 30.0:
		return
	var halls := _buildings.filter(func(b: Entity) -> bool: return b.def.role == "town_hall" and b.finished)
	var squad := _army.filter(func(e: Entity) -> bool:
		return not _wave.has(e.id) and e.def["class"] == "light" \
				and halls.any(func(b: Entity) -> bool: return b.edge_distance(e.pos) < Drops.SQUAD_REACH))
	if squad.size() < 4:
		return
	squad = squad.slice(0, Drops.SQUAD)
	if _order({type = &"paratroop", units = _ids(squad), pos = _sim.nav.nearest_free(spot)}):
		_wave.append_array(_ids(squad))
