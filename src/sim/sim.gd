class_name Sim
extends RefCounted
## The whole match. Runs only on the host; knows nothing about drawing or networking.

const DT := 0.05
const UNIT_CELL := 2.0
const STRUCTURE_CELL := 8.0
const LARGEST_HALF_WIDTH := 2.0

var defs: Defs
var map: MapData
var nav: NavGrid
var sides: Array[Side] = []
var entities: Dictionary[int, Entity] = {}
var units: Array[Entity] = []
var structures: Array[Entity] = []
var flags: Array[Entity] = []
var tick := 0
## Things that happened since the reader last cleared this.
var events: Array[Dictionary] = []

var _next_id := 1
var _unit_cells: Dictionary[Vector2i, Array] = {}
var _structure_cells: Dictionary[Vector2i, Array] = {}


func _init(defs_: Defs, map_: MapData, sides_: Array[Side]) -> void:
	defs = defs_
	map = map_
	sides = sides_
	nav = NavGrid.new(map)
	for pos in map.deposits:
		spawn_deposit(pos)
	for i in sides.size():
		spawn(defs.building_for(sides[i].race, "town_hall"), i, map.starts[i])
		for w in 4:
			var spot := map.starts[i] + Vector2(-1.5 + w, 3.5)
			spawn(StringName("%s_worker" % sides[i].race), i, nav.nearest_free(spot))
	_index_units()


func step() -> void:
	tick += 1
	_index_units()
	for e in units:
		if (tick + e.id) % 5 == 0:
			e.flagged = flag_bonus(e)
	Movement.step(self)
	Construction.step(self)
	Production.step(self)


## Carries out a player's order. Returns why it was refused, or "" if accepted.
func issue(side_id: int, order: Dictionary) -> String:
	return Orders.issue(self, side_id, order)


func spawn(def_id: StringName, side_id: int, pos: Vector2, finished := true) -> Entity:
	var e := Entity.new()
	e.id = _next_id
	_next_id += 1
	e.def_id = def_id
	e.side = side_id
	e.team = sides[side_id].team if side_id >= 0 else -1
	e.pos = pos
	e.finished = finished
	e.progress = 1.0 if finished else 0.0
	e.def = defs.unit(def_id)
	if e.def.is_empty():
		e.kind = Entity.Kind.BUILDING
		e.def = defs.building(def_id)
		e.radius = e.def.size / 2.0
		e.sight = e.def.sight
		nav.set_rect(NavGrid.corner(pos, int(e.def.size)), int(e.def.size), true)
		if e.def.role == "resource":
			var deposit := Construction.deposit_at(self, pos, int(e.def.size))
			e.deposit_id = deposit.id if deposit else -1
	else:
		e.radius = Entity.RADIUS[e.def["class"]]
		e.speed = e.def.speed
	e.max_hp = e.def.hp
	e.hp = e.max_hp
	_add(e)
	return e


func spawn_deposit(pos: Vector2) -> Entity:
	var e := Entity.new()
	e.id = _next_id
	_next_id += 1
	e.def_id = &"deposit"
	e.def = {name = "Mineral Deposit"}
	e.kind = Entity.Kind.DEPOSIT
	e.pos = pos
	e.radius = 1.5
	e.stock = 3000.0
	_add(e)
	return e


func spawn_flag(side_id: int, pos: Vector2) -> Entity:
	var e := Entity.new()
	e.id = _next_id
	_next_id += 1
	e.def_id = &"human_rally_flag"
	e.def = defs.special(e.def_id)
	e.kind = Entity.Kind.FLAG
	e.side = side_id
	e.team = sides[side_id].team
	e.pos = pos
	e.radius = 0.3
	e.sight = e.def.sight
	e.max_hp = e.def.hp
	e.hp = e.max_hp
	flags.append(e)
	_add(e)
	return e


## Whether a unit is human infantry close enough to an allied rally flag.
func flag_bonus(e: Entity) -> bool:
	if e.def.race != "human" or not e.def["class"] in ["light", "heavy"]:
		return false
	for flag in flags:
		if flag.team == e.team:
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


func is_visible(_side_id: int, _pos: Vector2) -> bool:
	return true


func remove(id: int) -> void:
	var e: Entity = entities.get(id)
	if e == null:
		return
	entities.erase(id)
	if e.is_structure():
		structures.erase(e)
		flags.erase(e)
		_structure_cells[_cell(e.pos, STRUCTURE_CELL)].erase(e)
		if e.kind == Entity.Kind.BUILDING:
			nav.set_rect(NavGrid.corner(e.pos, int(e.def.size)), int(e.def.size), false)
	else:
		units.erase(e)
	events.append({type = &"died", id = id})


## Everything whose edge is within `radius` of `pos`.
func near(pos: Vector2, radius: float) -> Array[Entity]:
	var found := units_near(pos, radius)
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
	var low := _cell(pos - Vector2.ONE * (radius + 1.0), UNIT_CELL)
	var high := _cell(pos + Vector2.ONE * (radius + 1.0), UNIT_CELL)
	for y in range(low.y, high.y + 1):
		for x in range(low.x, high.x + 1):
			for e: Entity in _unit_cells.get(Vector2i(x, y), []):
				if e.pos.distance_to(pos) - e.radius <= radius and entities.has(e.id):
					found.append(e)
	return found


func _add(e: Entity) -> void:
	entities[e.id] = e
	if e.is_structure():
		structures.append(e)
		_structure_cells.get_or_add(_cell(e.pos, STRUCTURE_CELL), []).append(e)
	else:
		units.append(e)


func _index_units() -> void:
	_unit_cells.clear()
	for e in units:
		_unit_cells.get_or_add(_cell(e.pos, UNIT_CELL), []).append(e)


static func _cell(pos: Vector2, cell_size: float) -> Vector2i:
	return Vector2i((pos / cell_size).floor())
