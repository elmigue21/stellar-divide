class_name Sim
extends RefCounted
## The whole match. Runs only on the host; knows nothing about drawing or networking.

const DT := 0.05
const UNIT_CELL := 2.0
const STRUCTURE_CELL := 8.0
const CROWD_CELL := 4.0
const MIXED := -2
const LARGEST_HALF_WIDTH := 2.0

var defs: Defs
var map: MapData
var nav: NavGrid
var sides: Array[Side] = []
var entities: Dictionary[int, Entity] = {}
var units: Array[Entity] = []
var structures: Array[Entity] = []
## Rally flags and healing sprouts.
var specials: Array[Entity] = []
## Whose turn it is to have a path worked out, as a place in `units`.
var path_turn := 0
var vision: Vision
var tick := 0
## Whether only one person is playing, which allows attack dummies.
var practice := false
## The sides one person plays by turns in a sandbox. They share what they see, and none of them wins or is out.
var hands: Array[int] = []
## What came in during this step, for the owners to see.
var gains: Array[Dictionary] = []
## The team that has won, or -1 while the match is on.
var winner_team := -1

var _next_id := 1
var _unit_cells: Dictionary[Vector2i, Array] = {}
## Units in larger cells, and the one team in each cell (or MIXED), for finding enemies fast.
var _crowd_cells: Dictionary[Vector2i, Array] = {}
var _crowd_teams: Dictionary[Vector2i, int] = {}
var _structure_cells: Dictionary[Vector2i, Array] = {}


func _init(defs_: Defs, map_: MapData, sides_: Array[Side]) -> void:
	defs = defs_
	map = map_
	sides = sides_
	nav = NavGrid.new(map)
	vision = Vision.new(self)
	for pos in map.deposits:
		spawn_deposit(pos)
	for pos in map.cores:
		spawn_deposit(pos, &"core_deposit")
	if map.worldcore != Vector2.INF:
		spawn_deposit(map.worldcore, &"worldcore")
	for pos in map.beacons:
		spawn_beacon(pos)
	for i in sides.size():
		spawn(defs.building_for(sides[i].race, "town_hall"), i, map.starts[i])
		if defs.unit(StringName("%s_worker" % sides[i].race)).is_empty():
			continue
		for w in 4:
			var spot := map.starts[i] + Vector2(-1.5 + w, 3.5)
			spawn(StringName("%s_worker" % sides[i].race), i, nav.nearest_free(spot))
	Aliens.populate(self)
	for e in units:
		if e.side >= 0:
			Mining.send(self, e, Mining.nearest_deposit(self, e.side, e.pos))
	_index_units()


## Tells an owner what came in at a place.
func tell_gain(e: Entity, amount: float, core: bool) -> void:
	gains.append({side = e.side, id = e.id, pos = e.pos, amount = roundi(amount), core = core})


func step() -> void:
	if winner_team != -1:
		return
	tick += 1
	gains.clear()
	_index_units()
	for e in units:
		e.working = false
		if (tick + e.id) % 5 == 0:
			e.flagged = flag_bonus(e)
	Practice.step(self)
	Drops.step(self)
	Fortress.step(self)
	Combat.step(self)
	Aliens.step(self)
	Movement.step(self)
	Mining.step(self)
	Repair.step(self)
	Construction.step(self)
	Production.step(self)
	Upkeep.step(self)
	Beacons.step(self)
	Network.step(self)
	vision.step(self)
	Victory.step(self)


## Carries out a player's order. Returns why it was refused, or "" if accepted.
func issue(side_id: int, order: Dictionary) -> String:
	return Orders.issue(self, side_id, order)


func spawn(def_id: StringName, side_id: int, pos: Vector2, finished := true) -> Entity:
	var e := _new_entity(side_id, pos)
	e.finished = finished
	e.progress = 1.0 if finished else 0.0
	_become(e, def_id)
	e.hp = e.max_hp
	e.shield = e.max_shield
	if finished and e.kind == Entity.Kind.BUILDING and e.def.race == "elf":
		e.roots = Network.full(e.def)
	_add(e)
	return e


## Turns one thing into another, such as a tower into a walker. It keeps its id and its health.
func transform(e: Entity, def_id: StringName, pos: Vector2) -> void:
	_take_off_map(e)
	e.pos = pos
	e.arrivals += 1
	e.queue.clear()
	e.rally = Vector2.INF
	e.go_idle()
	_become(e, def_id)
	_add(e)


func _new_entity(side_id: int, pos: Vector2) -> Entity:
	var e := Entity.new()
	e.id = _next_id
	_next_id += 1
	e.side = side_id
	e.team = sides[side_id].team if side_id >= 0 else -1  # _become() gives aliens their own.
	e.pos = pos
	e.born = tick
	return e


## Takes on a unit's or building's kind, size and strengths.
func _become(e: Entity, def_id: StringName) -> void:
	e.def_id = def_id
	e.def = defs.unit(def_id)
	if e.def.is_empty():
		e.kind = Entity.Kind.BUILDING
		e.def = defs.building(def_id)
		e.radius = e.def.size / 2.0
		e.sight = e.def.sight
		e.speed = 0.0
		if e.def.role in ["resource", "core"]:
			var deposit := Construction.deposit_at(self, e.pos, int(e.def.size))
			e.deposit_id = deposit.id if deposit else -1
	else:
		e.kind = Entity.Kind.UNIT
		if e.def.race == "alien":
			e.team = Aliens.TEAM
		e.flies = e.def.get("flies", false)
		e.radius = Entity.radius_of(e.def)
		e.room = e.radius + Entity.ELBOW_ROOM[e.def["class"]]
		e.sight = e.def.get("sight", 12.0)
		e.speed = e.def.speed * (1.25 if e.def.effect == "fast" else 1.0)
	e.max_hp = e.def.hp
	e.max_shield = e.max_hp * 0.3 if e.def.get("effect") == "shield" else 0.0


func spawn_deposit(pos: Vector2, def_id := &"deposit") -> Entity:
	var e := _new_entity(-1, pos)
	e.def_id = def_id
	e.def = Defs.DEPOSITS[def_id]
	e.kind = Entity.Kind.DEPOSIT
	e.radius = 1.5
	e.stock = e.def.stock
	_add(e)
	return e


func spawn_beacon(pos: Vector2) -> Entity:
	var e := _new_entity(-1, pos)
	e.def_id = Beacons.ID
	e.def = Beacons.DEF
	e.kind = Entity.Kind.BEACON
	e.radius = Beacons.SIZE / 2.0
	e.sight = Beacons.SIGHT
	nav.set_rect(NavGrid.corner(pos, Beacons.SIZE), Beacons.SIZE, true)
	_add(e)
	return e


## An orc building on its way down. It becomes a building when it lands.
func spawn_drop(def_id: StringName, side_id: int, pos: Vector2) -> Entity:
	var e := _new_entity(side_id, pos)
	e.def_id = def_id
	e.def = defs.building(def_id)
	e.kind = Entity.Kind.DROP
	e.radius = e.def.size / 2.0
	e.sight = 0.0
	e.max_hp = e.def.hp
	e.hp = 0.0
	e.finished = false
	e.progress = 0.0
	_add(e)
	return e


## Rally flags and sprouts: small things that stand on the map without blocking it.
func spawn_special(def_id: StringName, side_id: int, pos: Vector2) -> Entity:
	var e := _new_entity(side_id, pos)
	e.def_id = def_id
	e.def = defs.special(def_id)
	e.kind = Entity.Kind.SPECIAL
	e.radius = 0.3
	e.sight = e.def.sight
	e.max_hp = e.def.hp
	e.hp = e.max_hp
	_add(e)
	return e


## Whether a unit is human infantry close enough to an allied rally flag.
func flag_bonus(e: Entity) -> bool:
	if e.def.race != "human" or not e.def["class"] in ["light", "heavy"]:
		return false
	for flag in specials:
		if flag.team == e.team and flag.def_id == &"human_rally_flag":
			var reach: float = flag.def.radius * (1.5 if sides[flag.side].upgrades.has(&"human_flag_radius") else 1.0)
			if flag.pos.distance_squared_to(e.pos) <= reach * reach:
				return true
	return false


## Says what a side must build first, or "" if it owns any one of `needs`.
func missing_need(side_id: int, needs: Array) -> String:
	if needs.is_empty():
		return ""
	for e in structures:
		if e.side == side_id and e.finished and needs.has(String(e.def_id)):
			return ""
	return "Needs a %s first." % " or ".join(needs.map(func(id: String) -> String: return defs.building(id).name))


func has_town_hall(side_id: int, include_sites := true) -> bool:
	return structures.any(func(e: Entity) -> bool:
		return e.side == side_id and e.def.get("role") == "town_hall" and (e.finished or include_sites))


func is_visible(side_id: int, pos: Vector2) -> bool:
	return sees_all(side_id) or _sight(side_id, pos) == 2


func is_explored(side_id: int, pos: Vector2) -> bool:
	return sees_all(side_id) or _sight(side_id, pos) > 0


func _sight(side_id: int, pos: Vector2) -> int:
	var best := vision.level(sides[side_id].team, pos)
	if hands.has(side_id):
		for other in hands:
			best = maxi(best, vision.level(sides[other].team, pos))
	return best


## Players whose whole team is out watch the rest of the match without fog.
func sees_all(side_id: int) -> bool:
	return not sides[side_id].alive and not Victory.living_teams(self).has(sides[side_id].team)


## Aliens (side -1) see whatever comes near them; they never look further.
func can_see(side_id: int, e: Entity) -> bool:
	if side_id < 0 or e.is_landmark() or e.team == sides[side_id].team or is_visible(side_id, e.pos):
		return true
	if e.kind != Entity.Kind.BUILDING:
		return false
	if sides[e.side].revealed:
		return true
	for corner: Vector2 in [Vector2(1, 1), Vector2(1, -1), Vector2(-1, 1), Vector2(-1, -1)]:
		if is_visible(side_id, e.pos + corner * (e.radius - 0.1)):
			return true
	return false


func remove(id: int) -> void:
	if entities.has(id):
		_take_off_map(entities[id])


func _take_off_map(e: Entity) -> void:
	entities.erase(e.id)
	if not e.is_structure():
		units.erase(e)
		return
	structures.erase(e)
	specials.erase(e)
	_structure_cells[_cell(e.pos, STRUCTURE_CELL)].erase(e)
	if e.kind == Entity.Kind.BUILDING:
		nav.set_rect(NavGrid.corner(e.pos, int(e.def.size)), int(e.def.size), false)


## Everything whose edge is within `radius` of `pos`.
func near(pos: Vector2, radius: float) -> Array[Entity]:
	var found := units_near(pos, radius)
	found.append_array(structures_near(pos, radius))
	return found


func structures_near(pos: Vector2, radius: float) -> Array[Entity]:
	var found: Array[Entity] = []
	var low := _cell(pos - Vector2.ONE * (radius + LARGEST_HALF_WIDTH), STRUCTURE_CELL)
	var high := _cell(pos + Vector2.ONE * (radius + LARGEST_HALF_WIDTH), STRUCTURE_CELL)
	for y in range(low.y, high.y + 1):
		for x in range(low.x, high.x + 1):
			for e: Entity in _structure_cells.get(Vector2i(x, y), []):
				if e.edge_distance(pos) <= radius:
					found.append(e)
	return found


## Units whose edge is within `radius` of `pos`, as of the start of this step.
func units_near(pos: Vector2, radius: float) -> Array[Entity]:
	var found: Array[Entity] = []
	var low := _cell(pos - Vector2.ONE * (radius + Entity.MOST_RADIUS), UNIT_CELL)
	var high := _cell(pos + Vector2.ONE * (radius + Entity.MOST_RADIUS), UNIT_CELL)
	for y in range(low.y, high.y + 1):
		for x in range(low.x, high.x + 1):
			for e: Entity in _unit_cells.get(Vector2i(x, y), []):
				if e.pos.distance_to(pos) - e.radius <= radius and entities.has(e.id):
					found.append(e)
	return found


## Units of other teams whose edge is within `radius` of `pos`. Skips ground held only by `team`.
func enemy_units_near(team: int, pos: Vector2, radius: float) -> Array[Entity]:
	var found: Array[Entity] = []
	var low := _cell(pos - Vector2.ONE * (radius + Entity.MOST_RADIUS), CROWD_CELL)
	var high := _cell(pos + Vector2.ONE * (radius + Entity.MOST_RADIUS), CROWD_CELL)
	for y in range(low.y, high.y + 1):
		for x in range(low.x, high.x + 1):
			var cell := Vector2i(x, y)
			if _crowd_teams.get(cell, team) == team:
				continue
			for e: Entity in _crowd_cells[cell]:
				if e.team != team and e.pos.distance_to(pos) - e.radius <= radius and entities.has(e.id):
					found.append(e)
	return found


func _add(e: Entity) -> void:
	entities[e.id] = e
	if e.side >= 0:
		vision.reveal(e.team, e.pos, e.sight)
	if e.is_structure():
		structures.append(e)
		if e.kind == Entity.Kind.SPECIAL:
			specials.append(e)
		elif e.kind == Entity.Kind.BUILDING:
			nav.set_rect(NavGrid.corner(e.pos, int(e.def.size)), int(e.def.size), true)
		_structure_cells.get_or_add(_cell(e.pos, STRUCTURE_CELL), []).append(e)
	else:
		units.append(e)
		_index_unit(e)


func _index_units() -> void:
	_unit_cells.clear()
	_crowd_cells.clear()
	_crowd_teams.clear()
	for e in units:
		_index_unit(e)


func _index_unit(e: Entity) -> void:
	_unit_cells.get_or_add(_cell(e.pos, UNIT_CELL), []).append(e)
	var crowd := _cell(e.pos, CROWD_CELL)
	_crowd_cells.get_or_add(crowd, []).append(e)
	if _crowd_teams.get_or_add(crowd, e.team) != e.team:
		_crowd_teams[crowd] = MIXED


static func _cell(pos: Vector2, cell_size: float) -> Vector2i:
	return Vector2i((pos / cell_size).floor())
