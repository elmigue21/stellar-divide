class_name Practice
extends RefCounted
## Attack dummies and shortcuts, for trying things out when no other person is playing.

const DUMMY := &"training_dummy"
## Nobody is on this team, so anyone can be told to attack it.
const TEAM := -3
const RECOVER_SECONDS := 1.5
## Shortcuts a player can switch on: endless minerals, and no waiting for buildings or for training.
const HELPS: Array[StringName] = [&"money", &"build", &"train"]
const PLENTY := 99999.0


static func step(sim: Sim) -> void:
	for side in sim.sides:
		if side.helps.has(&"money"):
			side.minerals = PLENTY
	for e in sim.structures:
		if e.side < 0 or sim.sides[e.side].helps.is_empty():
			continue
		var helps := sim.sides[e.side].helps
		if helps.has(&"build") and e.kind == Entity.Kind.DROP:
			e.progress = 1.0
		elif helps.has(&"build") and e.kind == Entity.Kind.BUILDING and not e.finished:
			e.progress = 1.0
			e.hp = e.max_hp
			e.finished = true
			sim.sides[e.side].tally.built += 1.0
		if helps.has(&"train"):
			for job in e.queue:
				job.left = 0.0


## Switches a shortcut on or off for one player.
static func help(sim: Sim, side_id: int, what: Variant, on: Variant) -> String:
	if not sim.practice:
		return "Shortcuts are only for matches without other people."
	if not (what is StringName or what is String) or not StringName(what) in HELPS or not on is bool:
		return "Unknown order."
	var side := sim.sides[side_id]
	if side.helps.has(StringName(what)) == on:
		return ""
	if on:
		side.helps[StringName(what)] = true
	else:
		side.helps.erase(StringName(what))
	if StringName(what) == &"money":
		if on:
			side.own_money = side.minerals
		side.minerals = PLENTY if on else side.own_money
	return ""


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
