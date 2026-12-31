class_name Repair
extends RefCounted
## Workers mending buildings and machines, for a fifth of what they cost.

const HEALTH := 12.0
const PRICE := 0.2
const REACH := 1.2


static func can_mend(side: Side, target: Entity) -> bool:
	return target.team == side.team and (target.kind == Entity.Kind.BUILDING and target.finished
			or target.kind == Entity.Kind.UNIT and is_machine(target.def))


## Machines, which includes everything that flies and every worker.
static func is_machine(def: Dictionary) -> bool:
	return def.get("class") in ["mech", "air", "worker"]


static func step(sim: Sim) -> void:
	for e in sim.units:
		if e.order.get("type") == &"repair" and e.can_act():
			_work(sim, e)


static func _work(sim: Sim, e: Entity) -> void:
	var target: Entity = sim.entities.get(e.order.target)
	if target == null or target.hp >= target.max_hp or not can_mend(sim.sides[e.side], target):
		Mining.resume(sim, e)
		return
	if e.gap_to(target) > REACH:
		if e.path.is_empty() or e.path[-1].distance_to(target.pos) > target.radius + 3.0:
			Movement.send(e, target.pos)
		return
	e.halt()
	var gain := minf(HEALTH * e.def.repairs * Sim.DT, target.max_hp - target.hp)
	var share := PRICE * gain / target.max_hp
	var side := sim.sides[e.side]
	if side.ore < target.def.cost * share or side.corepower < target.def.get("core", 0) * share:
		e.go_idle()
		return
	side.get_back(target.def, -share)
	target.hp += gain
	e.facing = (target.pos - e.pos).angle()
	e.working = true
