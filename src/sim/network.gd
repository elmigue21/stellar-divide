class_name Network
extends RefCounted
## The elves' vine network: what is connected, where they may build, and healing sprouts.

const REACH := 12.0
const REFRESH_STEPS := 5


static func step(sim: Sim) -> void:
	if sim.tick % REFRESH_STEPS != 0:
		return
	for side in sim.sides:
		if side.race == &"elf" and side.alive:
			_refresh(sim, side.id)
	for e in sim.specials:
		if e.def_id == &"elf_lifebloom" and e.connected:
			_heal(sim, e)


static func _refresh(sim: Sim, side_id: int) -> void:
	var nodes: Array[Dictionary] = []
	var members: Array[Entity] = []
	for e in sim.structures:
		if e.side == side_id:
			members.append(e)
			if e.finished:
				nodes.append({id = e.id, pos = e.pos, root = e.def.get("role") == "town_hall"})
	var vines := links(nodes)
	for e in members:
		e.connected = not e.finished or vines.has(e.id)


## Works out which nodes hang together: child id -> the id it grows from, -1 for an Elderheart.
## Nodes are {id, pos, root}. The screen uses this too, to draw the vines it can see.
static func links(nodes: Array[Dictionary]) -> Dictionary[int, int]:
	var found: Dictionary[int, int] = {}
	var edge: Array[Dictionary] = []
	for node in nodes:
		if node.root:
			found[node.id] = -1
			edge.append(node)
	while not edge.is_empty():
		var next: Array[Dictionary] = []
		for from in edge:
			for node in nodes:
				if not found.has(node.id) and node.pos.distance_to(from.pos) <= REACH:
					found[node.id] = from.id
					next.append(node)
		edge = next
	return found


## Whether a spot is within reach of anything connected.
static func covers(sim: Sim, side_id: int, pos: Vector2) -> bool:
	return sim.structures.any(func(e: Entity) -> bool:
		return e.side == side_id and e.finished and e.connected and e.pos.distance_to(pos) <= REACH)


## Pays each elf player for something that died among their vines.
static func absorb(sim: Sim, victim: Entity) -> void:
	if victim.kind != Entity.Kind.UNIT or victim.def["class"] == "mech":
		return
	for side in sim.sides:
		if side.race == &"elf" and side.alive and covers(sim, side.id, victim.pos):
			side.minerals += victim.def.cost * 0.2


static func _heal(sim: Sim, sprout: Entity) -> void:
	var hurt := sim.units_near(sprout.pos, sprout.def.radius).filter(func(e: Entity) -> bool:
		return e.team == sprout.team and e.hp < e.max_hp and not e.airborne)
	if sim.sides[sprout.side].upgrade_total(sim, "lifebloom_all") == 0.0:
		hurt.sort_custom(func(a: Entity, b: Entity) -> bool: return a.hp / a.max_hp < b.hp / b.max_hp)
		hurt = hurt.slice(0, int(sprout.def.patients))
	for e: Entity in hurt:
		e.hp = minf(e.max_hp, e.hp + sprout.def.heal * REFRESH_STEPS * Sim.DT)
