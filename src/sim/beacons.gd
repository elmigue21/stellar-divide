class_name Beacons
extends RefCounted
## The Ancient Beacons: whoever stands at one alone for a while takes it, and it pays them until someone else does.

const DEF := {name = "Ancient Beacon", ore = 1.0, core = 0.5}
const ID := &"ancient_beacon"
const REACH := 6.0
const SECONDS := 8.0
const SIGHT := 12.0
const SIZE := 3
const CHECK_STEPS := 5


## Its health is only a sign: it drains while someone is taking it.
static func step(sim: Sim) -> void:
	if sim.tick % CHECK_STEPS != 0:
		return
	for e in sim.structures:
		if e.kind != Entity.Kind.BEACON:
			continue
		if e.side >= 0:
			sim.sides[e.side].ore += DEF.ore * CHECK_STEPS * Sim.DT
			sim.sides[e.side].tally.mined += DEF.ore * CHECK_STEPS * Sim.DT
			sim.sides[e.side].corepower += DEF.core * CHECK_STEPS * Sim.DT
			sim.sides[e.side].forged += (DEF.ore + DEF.core) * CHECK_STEPS * Sim.DT
		var taker := _alone_there(sim, e)
		if taker < 0 or sim.sides[taker].team == e.team:
			e.hp = e.max_hp
			continue
		e.hp -= CHECK_STEPS * Sim.DT / SECONDS
		if e.hp <= 0.0001:
			give(sim, e, taker)


## The side with someone near it while nobody of another team is, or -1.
static func _alone_there(sim: Sim, beacon: Entity) -> int:
	var nearest: Entity = null
	for e in sim.units_near(beacon.pos, REACH):
		if e.airborne:
			continue
		if nearest != null and e.team != nearest.team:
			return -1
		if nearest == null or e.pos.distance_squared_to(beacon.pos) < nearest.pos.distance_squared_to(beacon.pos):
			nearest = e
	return nearest.side if nearest != null else -1


## Hands it to a side, or to nobody with -1.
static func give(sim: Sim, beacon: Entity, side_id: int) -> void:
	beacon.side = side_id
	beacon.team = sim.sides[side_id].team if side_id >= 0 else -1
	beacon.hp = beacon.max_hp
	beacon.arrivals += 1
