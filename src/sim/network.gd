class_name Network
extends RefCounted
## The elves' roots: they creep over the ground around everything that hangs together with an
## Elderheart, and elves can only build on them. Also the healing sprouts.

## How far roots get, in metres, unless a building's `spread` says otherwise.
const REACH := 12.0
const REFRESH_STEPS := 5
## Tenths of a metre at every refresh: 0.4 m a second outward, three times that
## from an Elderheart, and four times when cut off.
const GROWTH := 1
const HEART_GROWTH := 3
const WITHER := 4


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
		if e.side == side_id and e.kind != Entity.Kind.BEACON:
			members.append(e)
			if e.finished:
				nodes.append({id = e.id, pos = e.pos, roots = e.roots, heart = e.def.get("role") in ["town_hall", "seed"]})
	var joined := _joined(nodes)
	for e in members:
		e.connected = not e.finished or joined.has(e.id)
		if not e.finished:
			continue
		if e.connected:
			# The first of them come up all around it.
			e.roots = mini(full(e.def), maxi(e.roots, roundi(e.radius * 10.0)) + (HEART_GROWTH if e.def.get("role") in ["town_hall", "seed"] else GROWTH))
		else:
			e.roots = maxi(0, e.roots - WITHER)


## The furthest something's roots get, in the tenths of a metre they are counted in.
static func full(def: Dictionary) -> int:
	return roundi(def.get("spread", REACH) * 10.0)


static func reach(roots: int) -> float:
	return roots * 0.1


## The ids of everything that stands on roots leading back to an Elderheart.
static func _joined(nodes: Array[Dictionary]) -> Dictionary[int, bool]:
	var found: Dictionary[int, bool] = {}
	var edge: Array[Dictionary] = []
	for node in nodes:
		if node.heart:
			found[node.id] = true
			edge.append(node)
	while not edge.is_empty():
		var next: Array[Dictionary] = []
		for from in edge:
			for node in nodes:
				if not found.has(node.id) and node.pos.distance_to(from.pos) <= reach(from.roots):
					found[node.id] = true
					next.append(node)
		edge = next
	return found


## Whether a spot, or all of a building `size` across, is on a side's roots.
## With `some_day` it is enough that they will get there.
static func covers(sim: Sim, side_id: int, pos: Vector2, size := 0, some_day := false) -> bool:
	var patches: Array[Vector3] = []
	for e in sim.structures:
		if e.side == side_id and e.kind != Entity.Kind.BEACON and e.finished and e.connected:
			patches.append(Vector3(e.pos.x, e.pos.y, reach(full(e.def)) if some_day else reach(e.roots)))
	return holds(patches, pos, size)


## The same for patches of roots given as x, y and reach. The screen judges with this too.
static func holds(patches: Array[Vector3], pos: Vector2, size: int) -> bool:
	for corner: Vector2 in [Vector2.ZERO, Vector2(1, 1), Vector2(1, -1), Vector2(-1, 1), Vector2(-1, -1)]:
		var spot := pos + corner * size / 2.0
		if not patches.any(func(p: Vector3) -> bool: return Vector2(p.x, p.y).distance_to(spot) <= p.z):
			return false
	return true


## Pays each elf player for something that died among their roots.
static func absorb(sim: Sim, victim: Entity) -> void:
	if victim.kind != Entity.Kind.UNIT or victim.def["class"] in ["mech", "air"]:
		return
	for side in sim.sides:
		if side.race == &"elf" and side.alive and covers(sim, side.id, victim.pos):
			side.get_back(victim.def, 0.2)


static func _heal(sim: Sim, sprout: Entity) -> void:
	var hurt := sim.units_near(sprout.pos, sprout.def.radius).filter(func(e: Entity) -> bool:
		return e.team == sprout.team and e.hp < e.max_hp and not e.airborne)
	if sim.sides[sprout.side].upgrade_total(sim, "lifebloom_all") == 0.0:
		hurt.sort_custom(func(a: Entity, b: Entity) -> bool: return a.hp / a.max_hp < b.hp / b.max_hp)
		hurt = hurt.slice(0, int(sprout.def.patients))
	for e: Entity in hurt:
		e.hp = minf(e.max_hp, e.hp + sprout.def.heal * REFRESH_STEPS * Sim.DT)
