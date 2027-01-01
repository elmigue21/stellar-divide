class_name Mining
extends RefCounted
## Workers digging at deposits and carrying the ore to a town hall.

const DIG_SECONDS := 3.0
const REACH := 1.2
## How far a worker looks for another deposit when its own runs out, and for its first one.
const SEARCH := 25.0


static func step(sim: Sim) -> void:
	for e in sim.units:
		if e.order.get("type") == &"gather" and e.can_act():
			_work(sim, e)


static func _work(sim: Sim, e: Entity) -> void:
	if e.carrying > 0.0:
		var hall := _nearest_hall(sim, e)
		if hall == null:
			e.halt()
		elif e.gap_to(hall) <= REACH:
			sim.sides[e.side].ore += e.carrying
			sim.sides[e.side].tally.mined += e.carrying
			sim.tell_gain(hall, e.carrying, false)
			e.carrying = 0.0
			e.halt()
		else:
			_walk_to(e, hall)
		return
	var deposit: Entity = sim.entities.get(e.order.target)
	if deposit == null or not can_mine(sim, e.side, deposit):
		send(sim, e, nearest_deposit(sim, e.side, e.pos if deposit == null else deposit.pos))
		return
	if e.gap_to(deposit) > REACH:
		e.dig_left = e.def.get("dig", DIG_SECONDS)
		_walk_to(e, deposit)
		return
	e.halt()
	e.facing = (deposit.pos - e.pos).angle()
	e.working = true
	e.dig_left -= Sim.DT
	if e.dig_left <= 0.0001:
		e.carrying = minf(e.def.load, deposit.stock)
		deposit.stock -= e.carrying
		e.dig_left = e.def.get("dig", DIG_SECONDS)


static func _walk_to(e: Entity, place: Entity) -> void:
	if e.path.is_empty():
		Movement.send(e, place.pos)


## Puts a worker to work on a deposit, or leaves it idle if there is none.
static func send(_sim: Sim, e: Entity, deposit: Entity) -> void:
	e.go_idle()
	e.mines_id = -1
	if deposit != null and e.def.get("load", 0) > 0:
		e.order = {type = &"gather", target = deposit.id}
		e.mines_id = deposit.id
		e.dig_left = e.def.get("dig", DIG_SECONDS)


## Sends a worker back to what it was mining before it was called away.
static func resume(sim: Sim, e: Entity) -> void:
	var deposit: Entity = sim.entities.get(e.mines_id)
	if deposit == null:
		e.go_idle()
	else:
		send(sim, e, deposit)


## An enemy's refinery keeps everyone else off a deposit.
static func can_mine(sim: Sim, side_id: int, deposit: Entity) -> bool:
	return deposit.kind == Entity.Kind.DEPOSIT and deposit.def.holds == "resource" and deposit.stock > 0.0 \
			and not sim.structures_near(deposit.pos, 0.5).any(func(e: Entity) -> bool:
				return e.kind == Entity.Kind.BUILDING and e.team != sim.sides[side_id].team)


static func nearest_deposit(sim: Sim, side_id: int, pos: Vector2, reach := SEARCH) -> Entity:
	var best: Entity = null
	for e in sim.structures_near(pos, reach):
		if e.kind == Entity.Kind.DEPOSIT and can_mine(sim, side_id, e) \
				and (best == null or e.pos.distance_squared_to(pos) < best.pos.distance_squared_to(pos)):
			best = e
	return best


static func _nearest_hall(sim: Sim, worker: Entity) -> Entity:
	var best: Entity = null
	for e in sim.structures:
		if e.side == worker.side and e.kind == Entity.Kind.BUILDING and e.finished and e.def.role == "town_hall" \
				and (best == null or worker.gap_to(e) < worker.gap_to(best)):
			best = e
	return best
