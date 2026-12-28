class_name Aliens
extends RefCounted
## The planet's own creatures: camps that guard deposits and go home when led away.

const TEAM := -3
const LEASH := 14.0
const AT_HOME := 1.0
const CHECK_STEPS := 5


static func populate(sim: Sim) -> void:
	for camp in sim.map.camps:
		var small := 4 if camp == sim.map.camps[-1] else 3
		var large := 2 if camp == sim.map.camps[-1] else 1
		for i in small + large:
			var spot := camp + Vector2.from_angle(TAU * i / (small + large)) * 3.5
			spawn(sim, &"alien_large" if i < large else &"alien_small", sim.nav.nearest_free(spot))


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
