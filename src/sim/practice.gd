class_name Practice
extends RefCounted
## Attack dummies, for trying out units when no other person is playing.

const DUMMY := &"training_dummy"
## Nobody is on this team, so anyone can be told to attack it.
const TEAM := -3
const RECOVER_SECONDS := 1.5


## Stands a dummy somewhere. Past the limit, the oldest one goes.
static func place(sim: Sim, pos: Vector2) -> String:
	if not sim.practice:
		return "Attack dummies are only for matches without other people."
	if not sim.nav.is_walkable(pos):
		return "That can't stand there."
	var others := sim.specials.filter(func(e: Entity) -> bool: return e.def_id == DUMMY)
	if others.size() >= sim.defs.special(DUMMY).limit:
		sim.remove(others[0].id)
	sim.spawn_special(DUMMY, -1, pos).team = TEAM
	return ""


## Dummies never fall. Left alone for a moment, they are as good as new.
static func mend(e: Entity) -> void:
	e.hp = e.max_hp if e.since_hit > RECOVER_SECONDS else maxf(e.hp, 1.0)
