class_name Movement
extends RefCounted
## Walks units along paths and keeps them from standing on each other.

const PATHS_PER_STEP := 8
const SHARE_DISTANCE := 12.0
## How far apart the spots of a group are, as a share of the room the widest of them wants.
const SPACING := 1.25
## How firmly friends make room for each other. Bodies that touch push harder.
const NUDGE := 0.15
## Room too little to be worth a step.
const CLOSE_ENOUGH := 0.08
const STUCK_CHECK_STEPS := 20
const SHORT := 1.5


static func step(sim: Sim) -> void:
	_find_paths(sim)
	for e in sim.units:
		if not e.path.is_empty() and not e.needs_path and e.move_speed() > 0.0:
			_walk(sim, e)
	# Half the units each step: spacing doesn't need to be exact, and this is costly in crowds.
	for e in sim.units:
		if (sim.tick + e.id) % 2 == 0:
			_separate(sim, e)


## Works out a few of the paths asked for, carrying on next step where it left off so everyone gets a turn.
static func _find_paths(sim: Sim) -> void:
	var budget := PATHS_PER_STEP
	var count := sim.units.size()
	var first := sim.path_turn
	for i in count:
		var at := (first + i) % count
		var e := sim.units[at]
		if not e.needs_path:
			continue
		var goal := e.path[-1]
		e.needs_path = false
		follow(e, sim.nav.path(e.pos, goal))
		_note_end(e, goal)
		budget -= 1
		if budget == 0:
			sim.path_turn = at + 1
			return


## Notices when a path stops short of where it should go.
static func _note_end(e: Entity, goal: Vector2) -> void:
	e.path_short = e.path[-1].distance_to(goal) > SHORT
	if e.path_short:
		e.breach_left = Combat.BREACH_SECONDS


## Sends one unit somewhere. The path is worked out within the next few steps.
static func send(e: Entity, goal: Vector2) -> void:
	e.path = PackedVector2Array([goal])
	e.path_index = 0
	e.needs_path = not e.flies
	e.path_short = false
	set_off(e)


## Starts watching afresh for getting stuck.
static func set_off(e: Entity) -> void:
	e.repaths = 0
	e.check_pos = e.pos
	e.walked = 0


## Sends a group, spread out around the goal. Units close together share a path.
static func send_group(sim: Sim, group: Array[Entity], goal: Vector2) -> void:
	if group.size() == 1:
		send(group[0], goal)
		return
	var middle := Vector2.ZERO
	var widest := 0.0
	for e in group:
		middle += e.pos / group.size()
		widest = maxf(widest, e.room)
	var leader := group[0]
	for e in group:
		if e.pos.distance_squared_to(middle) < leader.pos.distance_squared_to(middle):
			leader = e
	var walkers := group.filter(func(e: Entity) -> bool: return not e.flies)
	if walkers.is_empty():
		_fly_group(group, middle, goal, widest)
		return
	if walkers.size() < group.size():
		# Those above need no way round, and nobody has to wait for them.
		send_group(sim, group.filter(func(e: Entity) -> bool: return e.flies), goal)
		send_group(sim, walkers, goal)
		return
	var shared := sim.nav.path(leader.pos, goal)
	var center := shared[-1]
	if center.distance_to(goal) > SHORT:
		for e in walkers:
			e.breach_left = Combat.BREACH_SECONDS
	# Outer units take outer spots, so they cross each other less.
	var ordered := group.duplicate()
	ordered.sort_custom(func(a: Entity, b: Entity) -> bool:
		return a.pos.distance_squared_to(middle) < b.pos.distance_squared_to(middle))
	for i in ordered.size():
		var e: Entity = ordered[i]
		var ring := sqrt(float(i)) * SPACING * widest
		var spot := sim.nav.nearest_free(center + Vector2.from_angle(i * 2.39996) * ring)
		send(e, spot)
		e.order.spot = spot
		if e.pos.distance_to(leader.pos) < SHARE_DISTANCE and sim.nav.line_clear(e.pos, shared[0]):
			# Side by side as they will stand, instead of in single file.
			var own := shared.duplicate()
			for k in own.size():
				var beside := own[k] + spot - center
				if sim.nav.is_walkable(beside) and sim.nav.line_clear(own[k], beside) \
						and sim.nav.line_clear(own[k - 1] if k > 0 else e.pos, beside):
					own[k] = beside
			own[-1] = spot
			follow(e, own)
			e.needs_path = false


static func _fly_group(group: Array[Entity], middle: Vector2, goal: Vector2, widest: float) -> void:
	var ordered := group.duplicate()
	ordered.sort_custom(func(a: Entity, b: Entity) -> bool:
		return a.pos.distance_squared_to(middle) < b.pos.distance_squared_to(middle))
	for i in ordered.size():
		var spot := goal + Vector2.from_angle(i * 2.39996) * sqrt(float(i)) * SPACING * widest
		send(ordered[i], spot)
		ordered[i].order.spot = spot


static func follow(e: Entity, points: PackedVector2Array) -> void:
	e.path = points
	e.path_index = 0


static func _walk(sim: Sim, e: Entity) -> void:
	var last := e.path.size() - 1
	var point := e.path[e.path_index]
	var stride := e.move_speed() * Sim.DT
	# Cut corners as soon as the next point is in plain view.
	while e.path_index < last and (e.pos.distance_to(point) <= stride
			or (e.pos.distance_to(point) < 3.0 and sim.nav.line_clear(e.pos, e.path[e.path_index + 1]))):
		e.path_index += 1
		point = e.path[e.path_index]
	var to_point := point - e.pos
	if e.path_index == last and to_point.length() <= stride:
		move_by(sim, e, to_point)
		_arrive(e)
		return
	e.facing = to_point.angle()
	move_by(sim, e, to_point.normalized() * stride)
	e.walked += 1
	if e.walked % STUCK_CHECK_STEPS == 0:
		_check_stuck(e)


static func _check_stuck(e: Entity) -> void:
	var moved := e.pos.distance_to(e.check_pos)
	e.check_pos = e.pos
	if moved > e.speed * Sim.DT * STUCK_CHECK_STEPS * 0.25:
		return
	e.repaths += 1
	if e.pos.distance_to(e.path[-1]) < 3.0 or e.repaths > 4:
		_arrive(e)
	else:
		e.needs_path = not e.flies


static func _arrive(e: Entity) -> void:
	e.halt()
	if e.target_id >= 0:
		return
	match e.order.get("type"):
		&"move", &"attack_move":
			e.go_idle()
		&"defend":
			e.order.spot = e.pos
		&"patrol" when e.order.spot.distance_to(e.order.back) < 1.0:
			e.go_idle()
		&"patrol":
			var reached: Vector2 = e.order.spot
			e.order.spot = e.order.back
			e.order.back = reached


## Moves without entering blocked cells, sliding along their edges instead.
static func move_by(sim: Sim, e: Entity, offset: Vector2) -> void:
	var to := e.pos + offset
	if e.flies:
		e.pos = to.clamp(Vector2.ZERO, Vector2.ONE * (sim.map.size - 0.01))
		return
	if sim.nav.is_walkable(to) or not sim.nav.is_walkable(e.pos):
		e.pos = to
	elif sim.nav.is_walkable(Vector2(to.x, e.pos.y)):
		e.pos.x = to.x
	elif sim.nav.is_walkable(Vector2(e.pos.x, to.y)):
		e.pos.y = to.y


static func _separate(sim: Sim, e: Entity) -> void:
	if e.anchored or not e.can_act() or e.def.speed == 0:
		return
	var push := Vector2.ZERO
	var nudge := Vector2.ZERO
	for other in sim.units_near(e.pos, e.room + Entity.MOST_ELBOW_ROOM):
		if other == e or other.airborne or other.flies != e.flies:
			continue
		var away := e.pos - other.pos
		var overlap := e.radius + other.radius - away.length()
		if away == Vector2.ZERO:
			away = Vector2.from_angle(e.id * 2.39996)
		if overlap > 0.0:
			push += away.normalized() * overlap * 0.5
		var short := e.room + other.room - away.length()
		if other.team == e.team and short > CLOSE_ENOUGH:
			nudge += away.normalized() * (short - CLOSE_ENOUGH) * NUDGE
	var enemy: Entity = sim.entities.get(e.target_id)
	if enemy != null and e.path.is_empty():
		# Someone in a fight only steps aside, or it would have to come back for its next blow.
		nudge = nudge.slide((enemy.pos - e.pos).normalized()) if enemy.pos != e.pos else Vector2.ZERO
	push += nudge
	if push != Vector2.ZERO:
		move_by(sim, e, push.limit_length(0.3))
