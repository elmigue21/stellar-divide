class_name Upkeep
extends RefCounted
## What buildings do for hurt aircraft near them.

const REACH := 8.0
const REFRESH_STEPS := 5


static func step(sim: Sim) -> void:
	if sim.tick % REFRESH_STEPS != 0:
		return
	for e in sim.units:
		if not e.flies or e.hp >= e.max_hp or e.side < 0:
			continue
		for home in sim.structures_near(e.pos, REACH + e.radius):
			if home.team == e.team and home.def.has("maintains") and home.finished and home.connected:
				e.hp = minf(e.max_hp, e.hp + home.def.maintains * REFRESH_STEPS * Sim.DT)
				break
