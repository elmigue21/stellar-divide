class_name Practice
extends RefCounted
## Attack dummies and shortcuts, for trying things out when no other person is playing.

const DUMMY := &"training_dummy"
## Nobody is on this team, so anyone can be told to attack it.
const TEAM := -3
const RECOVER_SECONDS := 1.5
## Shortcuts a player can switch on: endless ore, and no waiting for buildings or for training.
const HELPS: Array[StringName] = [&"money", &"build", &"train"]
const PLENTY := 99999.0
## The races of a sandbox. A side's place decides its colour: blue, red, green and purple.
const RACES: Array[StringName] = [&"human", &"orc", &"elf", &"dwarf"]


static func step(sim: Sim) -> void:
	for side in sim.sides:
		if side.helps.has(&"money"):
			side.ore = PLENTY
			side.corepower = PLENTY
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
			side.own_money = Vector2(side.ore, side.corepower)
		side.ore = PLENTY if on else side.own_money.x
		side.corepower = PLENTY if on else side.own_money.y
	return ""


## A side of every race, each against all the others. The one you begin as carries your name.
static func sides_for(race: StringName, player_name: String) -> Array[Side]:
	var sides: Array[Side] = []
	for i in RACES.size():
		sides.append(Side.make(i, i, RACES[i], player_name if RACES[i] == race else String(RACES[i]).capitalize()))
	return sides


## Puts up one of each of a side's buildings around its hall, ready to use, for a match that begins as a sandbox.
static func set_up(sim: Sim, side_id: int) -> void:
	var side := sim.sides[side_id]
	var home := sim.map.starts[side_id]
	var ore := _nearest(sim, home, &"deposit")
	var core := _nearest(sim, home, &"core_deposit")
	for id: StringName in sim.defs.buildings:
		var def := sim.defs.building(id)
		if def.race != String(side.race) or def.role == "town_hall":
			continue
		var under: Entity = {"resource": ore, "core": core}.get(def.role)
		var spot := under.pos if under != null else _room_for(sim, side, int(def.size), home, ore)
		if spot != Vector2.INF:
			sim.spawn(id, side_id, spot)
	Construction.clear_ground(sim)


static func _nearest(sim: Sim, home: Vector2, kind: StringName) -> Entity:
	var best: Entity = null
	for e in sim.near(home, 60.0):
		if e.def_id == kind and (best == null or e.pos.distance_to(home) < best.pos.distance_to(home)):
			best = e
	return best


## The nearest spot to its hall with room to walk all round it, clear of the way to the crystals.
static func _room_for(sim: Sim, side: Side, size: int, home: Vector2, ore: Entity) -> Vector2:
	var best := Vector2.INF
	for y in range(-18, 19):
		for x in range(-18, 19):
			var spot := NavGrid.snapped_center(home + Vector2(x, y), size)
			if spot.distance_squared_to(home) >= best.distance_squared_to(home) \
					or not sim.nav.is_free(NavGrid.corner(spot, size) - Vector2i.ONE, size + 2) \
					or Construction.deposit_at(sim, spot, size + 2) != null:
				continue
			if side.race == &"elf" and not Network.holds([Vector3(home.x, home.y, Network.REACH)], spot, size):
				continue
			if ore != null and Geometry2D.get_closest_point_to_segment(spot, home, ore.pos).distance_to(spot) < size / 2.0 + 1.0:
				continue
			best = spot
	return best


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
