class_name Aliens
extends RefCounted
## The planet's own creatures: camps that guard deposits and go home when led away.

const TEAM := -3
const LEASH := 14.0
## How far from the middle of its camp an alien may live.
const CAMP := 8.0
const AT_HOME := 1.0
const CHECK_STEPS := 5


## Fills every camp. Aliens that are still alive keep their places, so later it only brings back those who fell.
static func populate(sim: Sim) -> void:
	var alive := sim.units.filter(func(e: Entity) -> bool: return e.team == TEAM)
	for camp in sim.map.camps:
		var small := 4 if camp == sim.map.camps[-1] else 3
		var large := 2 if camp == sim.map.camps[-1] else 1
		for i in small + large:
			var spot := camp + Vector2.from_angle(TAU * i / (small + large)) * 3.5
			var kind := &"alien_large" if i < large else &"alien_small"
			var mine := alive.find_custom(func(e: Entity) -> bool: return e.def_id == kind and e.home.distance_to(camp) < CAMP)
			if mine >= 0:
				alive.remove_at(mine)
			else:
				spawn(sim, kind, sim.nav.nearest_free(spot))


## Brings back the aliens who have fallen, for trying things out.
static func respawn(sim: Sim) -> String:
	if not sim.practice:
		return "Aliens only come back in matches without other people."
	populate(sim)
	return ""


static func spawn(sim: Sim, def_id: StringName, pos: Vector2) -> Entity:
	var e := sim.spawn(def_id, -1, pos)
	e.home = pos
	return e


static func step(sim: Sim) -> void:
	for e in sim.units:
		if e.team != TEAM or (sim.tick + e.id) % CHECK_STEPS != 0:
			continue
		var away := e.pos.distance_to(e.home)
		if away > LEASH or (away > AT_HOME and e.target_id < 0 and e.order.is_empty()):
			e.go_idle()
			e.provoked_left = 0.0
			e.order = {type = &"move", pos = e.home}
			Movement.send(e, e.home)


static func pay_bounty(sim: Sim, victim: Entity, by_side: int) -> void:
	if by_side >= 0:
		sim.sides[by_side].minerals += victim.def.get("bounty", 0)
