class_name MatchSound
extends Node
## Listens to a match and decides what is heard. It knows only what the screen knows: the player's own
## ClientState and the views drawn from it, so nothing hidden by the fog can be heard.

const SCAN_SECONDS := 0.1
## Things already there when the match opens arrive without a sound.
const QUIET_START := 1.5
const ALERT_WAIT := 12.0
## How long fighting counts towards the battle music.
const FIGHT_SECONDS := 3.0
const BUILD_REACH := 6.5
const PACE := 0.8
const ORC_FALL_SECONDS := 1.6

var state: ClientState
var defs: Defs
var selection: Selection
var rig: CameraRig
var hud: Hud
var views: Dictionary[int, EntityView]
var _clock := 0.0
var _next_scan := 0.0
## Sounds waiting for their moment: [when, sound, spot, decibels].
var _due: Array[Array] = []
## When each blow near the camera was struck.
var _fights: Array[float] = []
## Fighters whose blow is on its way.
var _swinging: Array[int] = []
## The last half step of everything that walks.
var _steps: Dictionary[int, int] = {}
## [where it was, how far it has gone] of those without a model.
var _walked: Dictionary[int, Array] = {}
## Steps heard lately, fading within a second.
var _marching := 0.0
var _strides := Strides.new()
## [where it was, how fast it goes] of every mech.
var _rolled: Dictionary[int, Array] = {}
var _winding: Dictionary[int, bool] = {}
var _tools: Dictionary[int, bool] = {}
## What each thing looked like at the last scan.
var _before: Dictionary[int, Dictionary] = {}
var _met: Dictionary[int, bool] = {}
var _growing: Dictionary[int, float] = {}
## Where the last thing worth knowing happened: an attack, or something finished. INF before the first.
var alert_at := Vector2.INF
var _alerted: Dictionary[StringName, float] = {}
var _picked: Array[int] = []
var _picking := false
var _lost := false
var _menu_was_open := false
var _upgrades := -1
## The side that was being played when its numbers last came in.
var _played := -1
var _idle := 0
var _hold_refusal := -1.0


func _init(state_: ClientState, defs_: Defs, selection_: Selection, rig_: CameraRig, hud_: Hud, views_: Dictionary[int, EntityView]) -> void:
	state = state_
	defs = defs_
	selection = selection_
	rig = rig_
	hud = hud_
	views = views_


func _ready() -> void:
	var groups: Array = ["alien", "combat", "economy", "alerts", "interface"]
	for side: Dictionary in selection.sides:
		if not groups.has(String(side.race)):
			groups.append(String(side.race))
	Sound.warm(groups)
	for id in state.entities:
		_meet(id)
	Sound.score.play(&"match")
	Sound.score.hush(4.0)
	Sound.play(StringName("sting_%s" % selection.sides[selection.my_side].race))
	state.shown.connect(_on_shown)
	state.gone.connect(_on_gone)
	state.fired.connect(_on_fired)
	state.refused.connect(_on_refused)
	state.own_changed.connect(_on_own)
	state.ended.connect(_on_ended)
	state.side_defeated.connect(_on_defeated)
	selection.changed.connect(func() -> void: _picking = true)
	hud.page_turned.connect(func(open: bool) -> void: Sound.play(&"ui_page_open" if open else &"ui_page_back"))


func _exit_tree() -> void:
	Sound.score.play(&"menu")


func _process(delta: float) -> void:
	_clock += delta
	Sound.listen(Vector2(rig.position.x, rig.position.z), rig.zoom_share(), rig.camera)
	if hud.menu_open() != _menu_was_open:
		_menu_was_open = not _menu_was_open
		Sound.play(&"ui_menu_open" if _menu_was_open else &"ui_menu_close")
	if not _due.is_empty():
		for job in _due:
			if job[0] <= _clock:
				Sound.play(job[1], job[2], job[3])
		_due = _due.filter(func(job: Array) -> bool: return job[0] > _clock)
	_marching *= exp(-delta * 2.0)
	_hear_moves()
	_hear_mechs(delta)
	if _picking:
		_answer_pick()
	if _clock >= _next_scan:
		_next_scan = _clock + SCAN_SECONDS
		_scan()


# --- Fighting ---

func _on_fired(id: int) -> void:
	if views.has(id) and views[id].motion != null and views[id].motion.melee and not _swinging.has(id):
		_swinging.append(id)


## A blow lands or a shot leaves right now, aimed at a point.
func struck(id: int, to: Vector3) -> void:
	var def_id := state.entities[id].def_id
	var at := _spot(id)
	if _swinging.has(id):
		_swing(id)
	Sound.play(Sound.book.attack(def_id), at)
	if SoundGate.fade(Sound.focus.distance_to(at), Sound.zoom) > -20.0:
		_fights.append(_clock)
	var there := Vector2(to.x, to.z)
	if SoundGate.fade(Sound.focus.distance_to(there), Sound.zoom) <= SoundGate.SILENT:
		return
	var victim := _whoever_is_at(to)
	for arrival in Sound.book.arrivals(def_id, state.entities[victim].def_id if victim >= 0 else &"",
			victim >= 0 and state.entities[victim].shield > 0.0, views[id].muzzle(), to):
		_later(arrival[0], arrival[1], there, arrival[2])


## The one whose middle is where a shot was aimed, or -1 when it hits nothing that is still there.
func _whoever_is_at(to: Vector3) -> int:
	for id in views:
		if absf(views[id].position.x - to.x) < 0.01 and absf(views[id].position.z - to.z) < 0.01 and state.entities.has(id):
			return id
	return -1


func _swing(id: int) -> void:
	_swinging.erase(id)
	Sound.play(Sound.book.swing(state.entities[id].def_id, views[id].motion.move()), _spot(id))


## Swings, wind-ups, tools and footsteps, all taken from the motion that is on the screen.
func _hear_moves() -> void:
	for id: int in _swinging.duplicate():
		if not views.has(id):
			_swinging.erase(id)
		elif views[id].motion.is_swinging():
			_swing(id)
	for id in _steps:
		if not views.has(id):
			continue
		var motion := views[id].motion
		var half := int(motion.phase * 2.0) if motion != null else _paces(id)
		if half != _steps[id]:
			_steps[id] = half
			_tread(id)
		if motion != null and motion.melee and motion.is_winding_up() != _winding.get(id, false):
			_winding[id] = not _winding.get(id, false)
			if _winding[id]:
				Sound.play(Sound.book.windup(state.entities[id].def_id), _spot(id))
	for id in _tools:
		if not views.has(id) or views[id].motion == null:
			continue
		var down := state.entities[id].working and views[id].motion.is_tool_down()
		if down and not _tools[id]:
			var building := _site_near(id)
			Sound.play(&"dig" if building == "" else StringName("%s_build" % building), _spot(id))
		_tools[id] = down


## Speeds come from the ground covered: views off the screen don't move their legs, but are still heard.
func _hear_mechs(delta: float) -> void:
	for id in _rolled:
		if not views.has(id):
			continue
		var at := _spot(id)
		var rolled := _rolled[id]
		var speed := at.distance_to(rolled[0]) / maxf(delta, 0.001)
		rolled[0] = at
		if speed < 25.0:  # Faster is a jump, not a walk.
			rolled[1] = lerpf(rolled[1], speed, 1.0 - exp(-delta * 10.0))
		var def_id := state.entities[id].def_id
		var told := _strides.tell(id, rolled[1] / float(defs.unit(def_id).speed), delta)
		if told != 0:
			Sound.play(Sound.book.gear(def_id, told > 0), at)


## A foot comes down. The more are on the march, the quieter each of them is.
func _tread(id: int) -> void:
	_marching += 1.0
	Sound.play(Sound.book.step(state.entities[id].def_id), _spot(id), -minf(10.0, 3.0 * log(maxf(1.0, _marching / 6.0)) / log(2.0)))


## Counts the steps of something without a model of its own to watch, by the ground it covers.
func _paces(id: int) -> int:
	var at := _spot(id)
	var walked: Array = _walked.get_or_add(id, [at, 0.0])
	walked[1] += minf(at.distance_to(walked[0]), 1.0)
	walked[0] = at
	return int(walked[1] / PACE) % 2


## Whose unfinished building a worker is working on, or "".
func _site_near(id: int) -> String:
	for other in _growing:
		if state.entities.has(other) and state.entities[other].side == state.entities[id].side \
				and _spot(other).distance_to(_spot(id)) < BUILD_REACH:
			return _race_of(other)
	return ""


# --- Coming and going ---

func _meet(id: int) -> void:
	_met[id] = true
	var e := state.entities[id]
	_before[id] = _look(e)
	var def := defs.unit(e.def_id)
	if not defs.building(e.def_id).is_empty() and not e.finished:
		_growing[id] = _clock + randf_range(0.3, 1.0)
	if def.get("class", "") == "worker":
		_tools[id] = false
	if not def.is_empty():
		_steps[id] = 0
	if def.get("class", "") == "mech":
		_rolled.get_or_add(id, [_spot(id), 0.0])
	elif _rolled.erase(id):
		_strides.forget(id)  # A walking tower has dug in: the same thing, but a building now.


func _on_shown(id: int) -> void:
	var known := _met.has(id)
	_meet(id)
	var e := state.entities[id]
	if not e.fresh or _clock < QUIET_START:
		return
	if e.airborne:
		Sound.play(&"orc_pod_fall", e.pos)
	if e.def_id == &"human_rally_flag":
		Sound.play(&"rally_flag", e.pos)
	elif e.def_id == &"elf_lifebloom":
		Sound.play(&"lifebloom", e.pos)
	elif _race_of(id) == "orc" and e.finished and not defs.building(e.def_id).is_empty():
		# What fell from the sky is replaced by the building it brought.
		Sound.play(&"orc_building_land", e.pos)
		if e.side == selection.my_side:
			alert_at = e.pos
			Sound.play(&"orc_built")
	elif e.side == selection.my_side and not known and not defs.unit(e.def_id).is_empty() \
			and not defs.unit(e.def_id).get("hidden", false):
		alert_at = e.pos
		Sound.play(StringName("%s_trained" % _race_of(id)))


func _on_gone(id: int, died: bool) -> void:
	var e := state.entities[id]
	_lost = _lost or _picked.has(id)
	# A tower that gets up or digs in, or a building that lands, is replaced by another thing. That is no death.
	var replaced := e.changing and e.hp > 0.05 or not e.finished and _race_of(id) == "orc" and e.hp > 0.9
	if died and not replaced:
		Sound.play(Sound.book.death(e.def_id), _spot(id), 0.0 if e.finished else -6.0)
	_strides.forget(id)
	for memory: Dictionary in [_steps, _rolled, _walked, _winding, _tools, _before, _growing]:
		memory.erase(id)


static func _look(e: ClientState.Seen) -> Dictionary:
	return {left = e.hp + e.shield, finished = e.finished, airborne = e.airborne, changing = e.changing,
			anchored = e.anchored, carrying = e.carrying}


## A wall is many small buildings. Only the last one of them is worth a word.
func _more_wall_to_come(e: ClientState.Seen) -> bool:
	return _is_wall(e) and state.entities.values().any(func(other: ClientState.Seen) -> bool:
		return other.side == e.side and not other.finished and _is_wall(other))


func _is_wall(e: ClientState.Seen) -> bool:
	return defs.building(e.def_id).get("role") == "wall"


## Ten times a second: compares everything in sight with how it was.
func _scan() -> void:
	while not _fights.is_empty() and _fights[0] < _clock - FIGHT_SECONDS:
		_fights.pop_front()
	Sound.score.fights = _fights.size()
	for id in _before:
		var e := state.entities[id]
		if e.remembered:
			continue
		var was := _before[id]
		var mine := e.side == selection.my_side
		if mine and e.connected and e.hp + e.shield < was.left - 0.0005:
			_warn(id)
		if e.finished and not was.finished:
			_growing.erase(id)
			if mine and not _more_wall_to_come(e):
				alert_at = e.pos
				Sound.play(StringName("%s_built" % _race_of(id)))
		if was.airborne and not e.airborne:
			Sound.play(&"orc_pod_land", e.pos)
		if e.changing and not was.changing:
			Sound.play(&"detach" if e.anchored or not defs.building(e.def_id).is_empty() else &"anchor", e.pos)
		if mine and was.carrying and not e.carrying:
			Sound.play(&"deliver", e.pos)
		_before[id] = _look(e)
	for id in _growing:
		_hear_growing(id)


## Buildings nobody hammers at: elven ones grow, dwarven ones are lowered in, and orcish ones fall.
func _hear_growing(id: int) -> void:
	var e := state.entities[id]
	if e.remembered or _clock < _growing[id]:
		return
	match _race_of(id):
		"elf", "dwarf":
			_growing[id] = _clock + randf_range(0.9, 1.5)
			Sound.play(StringName("%s_build" % _race_of(id)), e.pos)
		"orc":
			var known: Dictionary = state.own.get("buildings", {}).get(id, {})
			var progress: float = known.get("progress", e.hp)
			if (1.0 - progress) * float(defs.building(e.def_id).get("time", 0.0)) < ORC_FALL_SECONDS:
				_growing[id] = INF
				Sound.play(&"orc_build", e.pos)


# --- What the player is told ---

## Warns of an attack the player can't see happening, but not over and over.
func _warn(id: int) -> void:
	alert_at = state.entities[id].pos
	if rig.camera.is_position_in_frustum(views[id].position + Vector3.UP):
		return
	var alarm := &"under_attack" if defs.building(state.entities[id].def_id).is_empty() else &"base_attack"
	if _clock - _alerted.get(alarm, -INF) > ALERT_WAIT:
		_alerted[alarm] = _clock
		Sound.play(alarm)


func _on_own() -> void:
	if _played != selection.my_side:
		_played = selection.my_side
		_upgrades = -1
		_idle = state.own.get("idle", []).size()
	var upgrades: int = state.own.get("upgrades", []).size()
	if _upgrades >= 0 and upgrades > _upgrades:
		Sound.play(StringName("%s_researched" % selection.sides[selection.my_side].race))
	_upgrades = upgrades
	var idle: int = state.own.get("idle", []).size()
	if idle > _idle and _clock > QUIET_START and _clock - _alerted.get(&"idle_worker", -INF) > ALERT_WAIT:
		_alerted[&"idle_worker"] = _clock
		Sound.play(&"idle_worker")
	_idle = idle


func _on_refused(reason: String) -> void:
	if _clock > _hold_refusal:
		Sound.play(Sound.book.refusal(reason))


func _on_ended(team: int) -> void:
	_finish(&"victory" if selection.sides[selection.my_side].team == team else &"defeat")


func _on_defeated(side: int) -> void:
	if side != selection.my_side:
		Sound.play(&"side_out")
	elif state.winner_team == -1:
		_finish(&"defeat")


func _finish(sting: StringName) -> void:
	Sound.score.hush(7.0)
	Sound.play(sting)


# --- Picking and ordering ---

## Whoever was picked answers, but not because one of them just died.
func _answer_pick() -> void:
	var quiet := _lost and selection.ids.all(func(id: int) -> bool: return _picked.has(id))
	_picking = false
	_lost = false
	_picked = selection.ids.duplicate()
	if quiet or _picked.is_empty():
		return
	var lead := _costliest(_picked)
	if Defs.DEPOSITS.has(state.entities[lead].def_id) or state.entities[lead].def_id == Beacons.ID:
		Sound.play(&"deposit_select")
	elif selection.is_unit(lead):
		if selection.is_mine(lead) or _race_of(lead) == "alien":
			Sound.play(Sound.book.answer(state.entities[lead].def_id, &"select"))
	else:
		Sound.play(&"building_select")


## The player has just given an order. `problem` is why a building can't stand there, or "".
func ordered(order: Dictionary, problem: String) -> void:
	match order.type:
		&"build":
			Sound.play(Sound.book.placed(selection.sides[selection.my_side].race) if problem == "" else &"ui_spot_bad")
			if problem != "":
				_hold_refusal = _clock + 0.6
		&"flag", &"sprout", &"dummy":
			Sound.play(&"ui_spot_good")
		&"rally":
			Sound.play(&"ui_rally")
		&"paratroop":
			Sound.play(&"paratroop")
		&"move", &"gather", &"join", &"defend", &"patrol", &"guard", &"repair":
			_acknowledge(order.units, &"move")
		&"attack", &"attack_move":
			_acknowledge(order.units, &"attack")


func _acknowledge(ids: Array, mood: StringName) -> void:
	if not ids.is_empty():
		Sound.play(Sound.book.answer(state.entities[_costliest(ids)].def_id, mood))


func _costliest(ids: Array) -> int:
	var best: int = ids[0]
	for id: int in ids:
		if defs.unit(state.entities[id].def_id).get("cost", 0) > defs.unit(state.entities[best].def_id).get("cost", 0):
			best = id
	return best


func _later(seconds: float, sound: StringName, at: Vector2, extra := 0.0) -> void:
	_due.append([_clock + seconds, sound, at, extra])


func _spot(id: int) -> Vector2:
	return Vector2(views[id].position.x, views[id].position.z) if views.has(id) else state.entities[id].pos


func _race_of(id: int) -> String:
	var def_id := state.entities[id].def_id
	return defs.unit(def_id).get("race", defs.building(def_id).get("race", ""))
