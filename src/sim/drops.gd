class_name Drops
extends RefCounted
## Everything orcs send from the sky: buildings, new troops and paratroopers.

const FALL_SECONDS := 3.0
const BUILD_REACH := 20.0
const CRUSH_DAMAGE := 50.0
const LANDED_HEALTH := 0.6
const PILLAGE := 0.25
const SQUAD := 8
const SQUAD_COST := 100.0
const SQUAD_WAIT := 60.0
const SQUAD_REACH := 15.0


static func step(sim: Sim) -> void:
	for side in sim.sides:
		side.drop_wait = maxf(0.0, side.drop_wait - Sim.DT)
	for e in sim.units:
		if e.airborne:
			e.landing_left -= Sim.DT
			if e.landing_left <= 0.0001:
				e.landing_left = 0.0
				e.airborne = false
				e.pos = sim.nav.nearest_free(e.pos)
	for e in sim.structures.duplicate():
		if e.kind == Entity.Kind.DROP:
			e.progress = minf(1.0, e.progress + Sim.DT / e.def.time)
			e.hp = e.max_hp * e.progress
			if e.progress >= 0.99999:
				_land(sim, e)


## Sends a unit falling towards where it stands.
static func launch(e: Entity) -> void:
	e.airborne = true
	e.landing_left = FALL_SECONDS


static func in_reach(sim: Sim, side_id: int, pos: Vector2) -> bool:
	return sim.near(pos, BUILD_REACH).any(func(e: Entity) -> bool:
		return e.side == side_id and not e.airborne and e.kind in [Entity.Kind.UNIT, Entity.Kind.BUILDING])


## Whether one of this side's own buildings is already falling onto part of an area.
static func aimed_at(sim: Sim, side_id: int, area: Rect2) -> bool:
	return sim.structures.any(func(e: Entity) -> bool:
		return e.kind == Entity.Kind.DROP and e.side == side_id and area.intersects(_area(e)))


static func _land(sim: Sim, drop: Entity) -> void:
	sim.remove(drop.id)
	var size := int(drop.def.size)
	if not sim.nav.is_free(NavGrid.corner(drop.pos, size), size):
		sim.sides[drop.side].minerals += drop.def.cost
		return
	for e in sim.near(drop.pos, drop.radius * 1.5):
		if e.kind != Entity.Kind.DEPOSIT and e.team != drop.team and not e.airborne and e.kind != Entity.Kind.DROP \
				and _area(drop).grow(e.radius).has_point(e.pos):
			Combat.hurt(sim, e, CRUSH_DAMAGE, drop.side)
	var building := sim.spawn(drop.def_id, drop.side, drop.pos)
	building.hp = building.max_hp * LANDED_HEALTH
	sim.sides[drop.side].tally.built += 1.0
	Construction.clear_ground(sim)


static func _area(e: Entity) -> Rect2:
	return Rect2(e.pos - Vector2.ONE * e.radius, Vector2.ONE * e.radius * 2)


static func pillage(sim: Sim, victim: Entity, by_side: int) -> void:
	if victim.kind == Entity.Kind.BUILDING and by_side >= 0 and sim.sides[by_side].race == &"orc":
		sim.sides[by_side].minerals += victim.def.cost * PILLAGE


## Death from Above: throws up to eight infantry from a Warlord's Landing to any explored spot.
static func paratroop(sim: Sim, side_id: int, list: Array[Entity], pos: Vector2) -> String:
	var side := sim.sides[side_id]
	if side.race != &"orc":
		return "Your race can't do that."
	if side.drop_wait > 0.0:
		return "The next drop is ready in %d s." % ceili(side.drop_wait)
	if not sim.is_explored(side_id, pos):
		return "You haven't explored that spot."
	if not sim.nav.is_walkable(pos):
		return "They can't land there."
	var heavies := side.upgrade_total(sim, "heavy_pods") > 0.0
	var refused := "Only infantry can be dropped."
	var squad: Array[Entity] = []
	for e in list:
		if not e.def["class"] in ["light", "heavy"] or not e.can_act():
			continue
		if e.def["class"] == "heavy" and not heavies:
			refused = "Heavy infantry need Reinforced Drop Pods."
		elif not sim.structures_near(e.pos, SQUAD_REACH).any(func(b: Entity) -> bool:
				return b.side == side_id and b.finished and b.def.get("role") == "town_hall"):
			refused = "They have to be near a Warlord's Landing."
		elif squad.size() < SQUAD:
			squad.append(e)
	if squad.is_empty():
		return refused
	if side.minerals < SQUAD_COST:
		return "Not enough minerals."
	side.minerals -= SQUAD_COST
	side.drop_wait = SQUAD_WAIT
	for i in squad.size():
		var e := squad[i]
		e.go_idle()
		e.pos = sim.nav.nearest_free(pos + Vector2.from_angle(i * 2.39996) * sqrt(float(i)) * 1.2)
		e.arrivals += 1
		launch(e)
	return ""
