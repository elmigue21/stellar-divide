class_name Victory
extends RefCounted
## Who is out, who has won, and showing the last buildings of a side in hiding.

const CHECK_STEPS := 5
const REVEAL_SECONDS := 180.0


static func step(sim: Sim) -> void:
	if sim.tick % CHECK_STEPS != 0 or not sim.hands.is_empty():
		return
	var standing: Dictionary[int, bool] = {}
	var with_hall: Dictionary[int, bool] = {}
	for e in sim.structures:
		if e.kind == Entity.Kind.BUILDING and e.finished and e.def.role != "wall":
			standing[e.side] = true
			if e.def.role == "town_hall":
				with_hall[e.side] = true
	for side in sim.sides:
		if not side.alive or sim.winner_team != -1:
			continue
		side.without_hall = 0.0 if with_hall.has(side.id) else side.without_hall + CHECK_STEPS * Sim.DT
		side.revealed = side.without_hall >= REVEAL_SECONDS
		if not standing.has(side.id):
			defeat(sim, side)


static func defeat(sim: Sim, side: Side) -> void:
	side.alive = false
	for e: Entity in sim.entities.values():
		if e.side == side.id and e.kind == Entity.Kind.BEACON:
			Beacons.give(sim, e, -1)
		elif e.side == side.id:
			sim.remove(e.id)
	var left := living_teams(sim)
	if sim.vision.teams.size() > 1 and left.size() == 1:
		sim.winner_team = left[0]


static func living_teams(sim: Sim) -> Array[int]:
	var left: Array[int] = []
	for side in sim.sides:
		if side.alive and not left.has(side.team):
			left.append(side.team)
	return left
