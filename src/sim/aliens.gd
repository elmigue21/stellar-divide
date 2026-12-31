class_name Aliens
extends RefCounted
## The planet's own creatures: camps that guard deposits and go home when led away.

const TEAM := -3
const LEASH := 14.0
## How far from the middle of its camp an alien may live.
const CAMP := 8.0
const AT_HOME := 1.0
const CHECK_STEPS := 5
## Who lives in which kind of camp. The big ones come first.
const DENS: Dictionary[StringName, Dictionary] = {
	&"pack": {&"alien_large": 1, &"alien_small": 3},
	&"wraiths": {&"alien_wraith": 2, &"alien_small": 1},
	&"nest": {&"alien_nest": 1, &"alien_hive": 4},
	&"heart": {&"alien_ray": 1, &"alien_large": 2, &"alien_small": 4},
}
const HATCH_SECONDS := 15.0
const MOST_HATCHED := 6


## Fills every camp. Aliens that are still alive keep their places, so later it only brings back those who fell.
static func populate(sim: Sim) -> void:
	var alive := sim.units.filter(func(e: Entity) -> bool: return e.team == TEAM)
	for at in sim.map.camps.size():
		var camp := sim.map.camps[at]
		var den := DENS[sim.map.dens[at] if at < sim.map.dens.size() else &"pack"]
		var kinds: Array[StringName] = []
		for id: StringName in den:
			for i in den[id]:
				kinds.append(id)
		for i in kinds.size():
			var kind := kinds[i]
			# A nest sits in the middle, the others around it.
			var spot := camp + (Vector2.ZERO if kind == &"alien_nest" else Vector2.from_angle(TAU * i / kinds.size()) * 3.5)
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
	e.hatch_left = HATCH_SECONDS
	return e


static func step(sim: Sim) -> void:
	for e in sim.units:
		if e.team != TEAM or (sim.tick + e.id) % CHECK_STEPS != 0:
			continue
		if e.def.has("hatches"):
			_hatch(sim, e)
			continue
		var away := e.pos.distance_to(e.home)
		if away > LEASH or (away > AT_HOME and e.target_id < 0 and e.order.is_empty()):
			e.go_idle()
			e.provoked_left = 0.0
			e.order = {type = &"move", pos = e.home}
			Movement.send(e, e.home)


## A nest sends out another of its brood every so often, as long as there aren't too many.
static func _hatch(sim: Sim, nest: Entity) -> void:
	var brood := sim.units.filter(func(e: Entity) -> bool:
		return e.team == TEAM and String(e.def_id) == nest.def.hatches and e.home.distance_to(nest.home) < CAMP)
	if brood.size() >= MOST_HATCHED:
		nest.hatch_left = HATCH_SECONDS
		return
	nest.hatch_left -= CHECK_STEPS * Sim.DT
	if nest.hatch_left <= 0.0001:
		nest.hatch_left = HATCH_SECONDS
		var spot := nest.pos + Vector2.from_angle(sim.tick * 2.39996) * (nest.radius + 0.6)
		spawn(sim, StringName(nest.def.hatches), sim.nav.nearest_free(spot))


static func pay_bounty(sim: Sim, victim: Entity, by_side: int) -> void:
	if by_side >= 0:
		sim.sides[by_side].ore += victim.def.get("bounty", 0)
		sim.sides[by_side].corepower += victim.def.get("bounty_core", 0)
