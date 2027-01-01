class_name Combat
extends RefCounted
## Picking targets, attacking, and what happens on a hit.

const SPLASH := 2.0
## What those beside the target take of it.
const SPLASH_SHARE := 0.6
## What each kind of attack does to each kind of target, as a share of its damage. What isn't named takes all of it.
const VERSUS: Dictionary[String, Dictionary] = {
	"plain": {"heavy": 0.85, "mech": 0.7, "building": 0.8, "wall": 0.5},
	"crowd": {"light": 1.3, "heavy": 0.9, "mech": 0.6, "building": 0.6, "wall": 0.35},
	"piercing": {"light": 0.75, "heavy": 1.4, "mech": 1.6, "building": 0.8, "wall": 0.5},
	"siege": {"light": 0.7, "heavy": 0.9, "air": 0.7, "building": 2.25, "wall": 3.0},
	"flak": {"light": 0.8, "heavy": 0.7, "mech": 0.7, "air": 2.0, "building": 0.5, "wall": 0.3},
	"even": {},
}
const SLOW_SECONDS := 2.0
const POISON_SECONDS := 4.0
const POISON_DAMAGE := 3.0
const ROOT_SECONDS := 1.5
const ROOT_AGAIN := 6.0
const SHIELD_DELAY := 5.0
const SHIELD_REGROWTH := 0.1
const SCAN_STEPS := 5
const CHASE_SPARE := 2.0
## Added to the distance of targets that can't fight back, so they come last.
const HARMLESS := 100.0
const CLOSE := 3.0
const AVOID_SECONDS := 4.0
## How long someone who found no way in looks for a wall to break.
const BREACH_SECONDS := 12.0
const PROVOKED_SECONDS := 6.0
const PROVOKED_REACH := 20.0
## How near someone has to be to help a unit under fire.
const HELP_DISTANCE := 6.0
## Someone with no friend this near is easy prey.
const COMPANY := 5.0
## How far from its post or from whoever it guards a unit goes after an enemy.
const ZONE := 10.0
## A guard lets its ward get this far away before it follows, and stops this close to it.
const GUARD_GAP := 2.0
const GUARD_CLOSE := 1.0


static func step(sim: Sim) -> void:
	for e: Entity in sim.units + sim.structures:
		if not sim.entities.has(e.id) or e.is_landmark():
			continue
		e.since_hit += Sim.DT
		if e.def_id == Practice.DUMMY:
			Practice.mend(e)
		e.slow_left = maxf(0.0, e.slow_left - Sim.DT)
		e.root_left = maxf(0.0, e.root_left - Sim.DT)
		e.avoid_left = maxf(0.0, e.avoid_left - Sim.DT)
		e.breach_left = maxf(0.0, e.breach_left - Sim.DT)
		e.provoked_left = maxf(0.0, e.provoked_left - Sim.DT)
		e.root_wait = maxf(0.0, e.root_wait - Sim.DT)
		if e.poison_left > 0.0:
			e.poison_left -= Sim.DT
			hurt(sim, e, POISON_DAMAGE * Sim.DT, e.poison_side)
			if not sim.entities.has(e.id):
				continue
		if e.max_shield > 0.0 and e.since_hit > SHIELD_DELAY:
			e.shield = minf(e.max_shield, e.shield + e.max_shield * SHIELD_REGROWTH * Sim.DT)
		if e.def.has("damage") and e.kind != Entity.Kind.SPECIAL and e.finished and e.can_act():
			e.cooldown_left = maxf(0.0, e.cooldown_left - Sim.DT)
			_fight(sim, e)


static func _fight(sim: Sim, e: Entity) -> void:
	var type: Variant = e.order.get("type")
	var on_command: bool = type == &"attack"
	if type == &"move" or type == &"build" or type == &"repair" or (not on_command and e.def.get("class") == "worker"):
		return
	var scanning := (sim.tick + e.id) % SCAN_STEPS == 0
	if on_command and not _keep_track(sim, e, scanning):
		return
	if type == &"guard" and not sim.entities.has(e.order.target):
		e.go_idle()
		return
	var target: Entity = sim.entities.get(e.target_id)
	if target != null and not can_hit(e, target):
		target = null  # It has landed, taken off or changed shape.
	var reach: float = e.def.range
	var notice := reach if e.is_structure() or e.anchored or type == &"hold" else maxf(reach + 3.0, 8.0)
	var leash := maxf(notice + CHASE_SPARE, PROVOKED_REACH if e.provoked_left > 0.0 else 0.0)
	var gap := e.gap_to(target) if target != null else INF
	if target != null and not on_command and (gap > leash or not _may_go_for(sim, e, target)
			or (scanning and not sim.can_see(e.side, target))):
		target = null
	if on_command and target == null:
		e.go_idle()
		return
	if not on_command and scanning and (target == null or gap > reach):
		var found := _find_target(sim, e, notice)
		# Something harmless nearby is no reason to forget who is shooting.
		if target == null or e.provoked_left <= 0.0 or (found != null and not _harmless(found)):
			target = found
			gap = e.gap_to(target) if target != null else INF
	if e.breach_left > 0.0 and gap > reach and not _is_wall(target):
		var goal: Vector2 = target.pos if target != null else e.order.get("spot", e.order.get("pos", e.pos))
		var wall := _wall_in_the_way(sim, e, goal, notice)
		if wall != null:
			target = wall
			gap = e.gap_to(wall)
	if target == null:
		if e.target_id >= 0:
			e.target_id = -1
			e.halt()
		match type:
			&"attack_move", &"patrol" when e.path.is_empty():
				Movement.send(e, e.order.get("spot", e.order.pos))
			&"defend" when scanning and e.path.is_empty() and e.pos.distance_to(e.order.spot) > 1.5:
				Movement.send(e, e.order.spot)
			&"guard":
				_stay_close(e, sim.entities[e.order.target], scanning)
		return
	if e.target_id != target.id:
		e.target_id = target.id
		e.path_short = false
		e.halt()
	if gap <= reach:
		e.halt()
		e.facing = (target.pos - e.pos).angle()
		if e.cooldown_left <= 0.0:
			e.cooldown_left = pause_between_attacks(e)
			e.fired = true
			hit(sim, e, target)
	elif not e.is_structure() and not e.anchored:
		_chase(sim, e, target)


## Follows the target of an attack order. Returns whether it is in sight; if not, the unit walks to
## where it was last seen. Whether it still exists must make no difference until that spot is in view.
static func _keep_track(sim: Sim, e: Entity, scanning: bool) -> bool:
	var target: Entity = sim.entities.get(e.order.target)
	if scanning or target == null or not e.order.seen:
		e.order.seen = target != null and sim.can_see(e.side, target)
	if e.order.seen:
		e.order.pos = target.pos
		if e.breach_left <= 0.0 or not _is_wall(sim.entities.get(e.target_id)):
			e.target_id = target.id
		return true
	e.target_id = -1
	if e.anchored or sim.is_visible(e.side, e.order.pos) or (e.path.is_empty() and e.path_short):
		e.go_idle()
	elif e.path.is_empty():
		Movement.send(e, e.order.pos)
	return false


static func _chase(sim: Sim, e: Entity, target: Entity) -> void:
	if e.path.is_empty() and e.path_short:
		# There is no way to it. Leave it for a while; something else may be in the way.
		e.path_short = false
		e.avoid_id = target.id
		e.avoid_left = AVOID_SECONDS
		e.provoked_left = 0.0
	if e.avoid_id == target.id and e.avoid_left > 0.0:
		return
	var goal := target.pos
	if target.kind == Entity.Kind.BUILDING:
		var margin := Vector2.ONE * (target.radius + 0.5)
		goal = e.pos.clamp(target.pos - margin, target.pos + margin)
	if not e.path.is_empty() and e.path[-1].distance_to(goal) < 1.5:
		return
	if e.flies or e.pos.distance_to(goal) < 15.0 and sim.nav.line_clear(e.pos, goal):
		if e.path.is_empty():
			Movement.set_off(e)
		Movement.follow(e, PackedVector2Array([goal]))
		e.needs_path = false
		e.path_short = false
	elif not e.needs_path:
		Movement.send(e, goal)


## Whether going for this enemy fits its orders: whoever holds, defends or guards has a place to be.
static func _may_go_for(sim: Sim, e: Entity, other: Entity) -> bool:
	match e.order.get("type"):
		&"hold":
			return e.gap_to(other) <= e.def.range
		&"defend":
			return other.edge_distance(e.order.pos) <= ZONE or e.gap_to(other) <= e.def.range
		&"guard":
			return sim.entities[e.order.target].gap_to(other) <= ZONE or e.gap_to(other) <= e.def.range
	return true


## Keeps a guard beside whoever it guards.
static func _stay_close(e: Entity, ward: Entity, scanning: bool) -> void:
	var gap := e.gap_to(ward)
	if not e.path.is_empty() and gap <= GUARD_CLOSE:
		e.halt()
	elif scanning and gap > GUARD_GAP and (e.path.is_empty() or ward.pos.distance_to(e.order.at) > 1.5):
		e.order.at = ward.pos
		Movement.send(e, ward.pos)


## The closest enemy it can hit. Things that fight back come before things that don't.
static func _find_target(sim: Sim, e: Entity, distance: float) -> Entity:
	# In a crowd the answer is usually right here, which saves looking through everyone.
	var close := _closest(sim, e, CLOSE, HARMLESS)
	return close if close != null else _closest(sim, e, distance, INF)


static func _closest(sim: Sim, e: Entity, distance: float, limit: float) -> Entity:
	var best: Entity = null
	var best_score := limit
	var nearby := sim.enemy_units_near(e.team, e.pos, distance + e.radius)
	nearby.append_array(sim.structures_near(e.pos, distance + e.radius))
	for other in nearby:
		if other.team == e.team or other.def_id == Practice.DUMMY or not can_hit(e, other):
			continue
		if _is_wall(other):
			continue  # Only worth it when it is in the way.
		var score := e.gap_to(other)
		if other.id == e.avoid_id and e.avoid_left > 0.0 and score > e.def.range:
			continue
		if _harmless(other):
			score += HARMLESS
		if score < best_score and _may_go_for(sim, e, other) and sim.can_see(e.side, other):
			best = other
			best_score = score
	return best


static func _is_wall(e: Entity) -> bool:
	return e != null and e.def.get("role") == "wall"


## The enemy wall to break on the way to somewhere: the one that is the least of a detour.
static func _wall_in_the_way(sim: Sim, e: Entity, goal: Vector2, distance: float) -> Entity:
	var best: Entity = null
	var least := INF
	for other in sim.structures_near(e.pos, distance + e.radius):
		if _is_wall(other) and can_hit(e, other) and sim.can_see(e.side, other):
			var detour := e.pos.distance_to(other.pos) + other.pos.distance_to(goal)
			if detour < least:
				best = other
				least = detour
	return best


static func _harmless(other: Entity) -> bool:
	return not other.def.has("damage") or other.def.get("class") == "worker" or other.kind == Entity.Kind.SPECIAL


static func can_hit(e: Entity, other: Entity) -> bool:
	if other.is_landmark() or other.team == e.team or other.kind == Entity.Kind.DROP:
		return false
	return e.def.targets == "both" or (e.def.targets == "air") == other.in_air()


## Said on a unit's card.
static func good_against(kind: String) -> String:
	return {"plain": "Good against light troops, weak against machines.",
			"crowd": "Strong against light troops, weak against machines and buildings.",
			"piercing": "Strong against heavy troops and machines, weak against light troops.",
			"siege": "Destroys buildings, weak against light troops.",
			"flak": "Strong against aircraft, weak against everything else.",
			"even": "Equally good against everything."}.get(kind, "")


static func kind_of(victim: Entity) -> String:
	return "wall" if _is_wall(victim) else "building" if victim.kind == Entity.Kind.BUILDING else victim.def.get("class", "")


static func damage(sim: Sim, e: Entity, victim: Entity) -> float:
	var amount: float = e.def.damage * VERSUS[e.def.get("attack", "even")].get(kind_of(victim), 1.0)
	if e.side >= 0:
		amount *= 1.0 + sim.sides[e.side].upgrade_total(sim, "air_weapons" if e.flies else "weapons")
	if e.flagged:
		amount *= 1.0 + sim.defs.special(&"human_rally_flag").damage
	match e.def.get("effect", ""):
		"ambush" when victim.kind == Entity.Kind.UNIT and _is_alone(sim, victim):
			amount *= 1.5
	if victim.kind == Entity.Kind.UNIT and victim.side >= 0:
		amount *= 1.0 - sim.sides[victim.side].upgrade_total(sim, "air_armor" if victim.flies else "armor")
	if victim.side >= 0:
		amount *= 1.0 - Side.FORGE_ARMOR * sim.sides[victim.side].forge_level()
	if victim.def.get("effect") == "tough":
		amount *= 0.8
	if victim.anchored:
		amount *= 0.5
	if e.def.has("penalty") and sim.sides[e.side].upgrade_total(sim, "mobile_damage") == 0.0:
		amount *= 1.0 - e.def.penalty
	return amount


static func _is_alone(sim: Sim, e: Entity) -> bool:
	return not sim.units_near(e.pos, COMPANY).any(func(other: Entity) -> bool: return other != e and other.team == e.team)


static func hit(sim: Sim, e: Entity, victim: Entity) -> void:
	var struck: Array[Entity] = [victim]
	if e.def.get("effect") == "splash":
		for other in sim.near(victim.pos, SPLASH):
			if other != victim and can_hit(e, other):
				struck.append(other)
	for other in struck:
		if other.kind == Entity.Kind.UNIT:
			_afflict(e, other)
			_provoke(sim, other, e)
		hurt(sim, other, damage(sim, e, other) * (1.0 if other == victim else SPLASH_SHARE), e.side)


## Sends a unit, and friends close by, after whoever is shooting at it, unless they have something to do.
static func _provoke(sim: Sim, victim: Entity, by: Entity) -> void:
	if victim.target_id == by.id:
		victim.provoked_left = PROVOKED_SECONDS
	elif _free_to_answer(sim, victim, by):
		for e in sim.units_near(victim.pos, HELP_DISTANCE):
			if e.team == victim.team and e.def.has("damage") and _free_to_answer(sim, e, by):
				e.target_id = by.id
				e.path_short = false
				e.halt()
				e.provoked_left = PROVOKED_SECONDS


static func _free_to_answer(sim: Sim, e: Entity, by: Entity) -> bool:
	return e.target_id < 0 and e.can_act() and not e.anchored and e.def["class"] != "worker" \
			and e.order.get("type", &"attack_move") in [&"attack_move", &"patrol"] \
			and not (e.avoid_id == by.id and e.avoid_left > 0.0) and can_hit(e, by) and sim.can_see(e.side, by)


static func _afflict(e: Entity, victim: Entity) -> void:
	match e.def.get("effect", ""):
		"slow":
			victim.slow_left = SLOW_SECONDS
		"poison":
			victim.poison_left = POISON_SECONDS
			victim.poison_side = e.side
		"root" when victim.root_wait <= 0.0:
			victim.root_left = ROOT_SECONDS
			victim.root_wait = ROOT_AGAIN


static func pause_between_attacks(e: Entity) -> float:
	var frenzied: bool = e.def.get("effect") == "frenzy" and e.hp < e.max_hp / 2.0
	return e.def.cooldown / 1.3 if frenzied else e.def.cooldown


static func _count(sim: Sim, victim: Entity, by_side: int) -> void:
	if victim.kind == Entity.Kind.UNIT and victim.side >= 0:
		sim.sides[victim.side].tally.lost += 1.0
	if by_side >= 0 and victim.kind == Entity.Kind.UNIT:
		sim.sides[by_side].tally.felled += 1.0
	elif by_side >= 0 and victim.kind == Entity.Kind.BUILDING:
		sim.sides[by_side].tally.razed += 1.0


## Takes health away. `by_side` gets any reward for a kill.
static func hurt(sim: Sim, victim: Entity, amount: float, by_side := -1) -> void:
	victim.since_hit = 0.0
	var absorbed := minf(victim.shield, amount)
	victim.shield -= absorbed
	victim.hp -= amount - absorbed
	if victim.def_id == Practice.DUMMY:
		Practice.mend(victim)
	if victim.hp <= 0.0:
		Network.absorb(sim, victim)
		Drops.pillage(sim, victim, by_side)
		Aliens.pay_bounty(sim, victim, by_side)
		_count(sim, victim, by_side)
		sim.remove(victim.id)
