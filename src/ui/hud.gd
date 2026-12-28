class_name Hud
extends CanvasLayer
## Everything drawn flat over the battlefield: numbers, buttons, queue, minimap, messages.

## The player pressed a button that needs a spot on the ground: build, flag, sprout, paratroop or attack_move.
signal wants_spot(mode: StringName, def_id: StringName)
signal order(order: Dictionary)
signal leave

const MESSAGE_SECONDS := 4.0
## The order that plants each race's special.
const PLANTS := {&"human_rally_flag": &"flag", &"elf_lifebloom": &"sprout"}

var overlay := Control.new()
var minimap := Minimap.new()
var _selection: Selection
var _state: ClientState
var _numbers := Label.new()
var _message := Label.new()
var _message_left := 0.0
var _details := Label.new()
var _queue := HBoxContainer.new()
var _commands := GridContainer.new()
var _ending := PanelContainer.new()
var _ending_text := Label.new()
## [button, def_id] for buttons that depend on money and requirements.
var _priced: Array[Array] = []
var _shown := ""
var _queue_shown := ""


func _init(selection: Selection) -> void:
	_selection = selection
	_state = selection.state


func _ready() -> void:
	overlay.set_anchors_preset(Control.PRESET_FULL_RECT)
	overlay.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(overlay)
	var layout := VBoxContainer.new()
	layout.set_anchors_preset(Control.PRESET_FULL_RECT)
	layout.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(layout)
	var top := PanelContainer.new()
	top.add_child(_numbers)
	layout.add_child(top)
	var space := Control.new()
	space.size_flags_vertical = Control.SIZE_EXPAND_FILL
	space.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layout.add_child(space)
	_message.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	layout.add_child(_message)
	var bottom := PanelContainer.new()
	layout.add_child(bottom)
	var row := HBoxContainer.new()
	bottom.add_child(row)
	row.add_child(minimap)
	var middle := VBoxContainer.new()
	middle.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(middle)
	middle.add_child(_details)
	middle.add_child(_queue)
	_queue.size_flags_vertical = Control.SIZE_EXPAND | Control.SIZE_SHRINK_END
	# A big mixed army must not push the panel up over the battlefield.
	_details.autowrap_mode = TextServer.AUTOWRAP_WORD
	_details.max_lines_visible = 6
	_queue.clip_contents = true
	_commands.columns = 3
	row.add_child(_commands)
	_make_ending()
	_selection.changed.connect(_refresh)
	_state.own_changed.connect(_refresh)
	_state.refused.connect(say)
	_state.ended.connect(_on_ended)
	_state.side_defeated.connect(_on_defeated)
	_state.side_taken_over.connect(func(side: int) -> void:
		say("%s left. A computer plays on for them." % _selection.sides[side].name))
	_refresh()


func _process(delta: float) -> void:
	_message_left -= delta
	if _message_left <= 0.0:
		_message.text = ""


func say(text: String) -> void:
	_message.text = text
	_message_left = MESSAGE_SECONDS


func _refresh() -> void:
	_numbers.text = "Minerals %d    Army %d/%d    Workers %d/%d" % [_state.own.get("minerals", 0),
			_state.own.get("army", 0), Production.ARMY_CAP, _state.own.get("workers", 0), Production.WORKER_CAP]
	_show_details()
	_show_queue()
	var what := _what_to_offer()
	if str(what) != _shown:
		_shown = str(what)
		_make_buttons(what)
	for item in _priced:
		var reason := _selection.why_not_drop() if item[1] == &"paratroop" else _selection.why_not(item[1])
		item[0].disabled = reason != ""
		item[0].tooltip_text = reason


func _show_details() -> void:
	var lines: Array[String] = []
	var counts: Dictionary[String, int] = {}
	for id in _selection.ids:
		var def := _def(_state.entities[id].def_id)
		counts[def.name] = counts.get(def.name, 0) + 1
	for def_name in counts:
		lines.append(def_name if counts[def_name] == 1 else "%s x%d" % [def_name, counts[def_name]])
	if _selection.ids.size() == 1:
		var e := _state.entities[_selection.ids[0]]
		var def := _def(e.def_id)
		if def.has("hp"):
			lines.append("Health %d/%d" % [ceili(e.hp * def.hp), def.hp])
		if e.side >= 0:
			lines.append(_selection.sides[e.side].name)
		if not e.finished:
			lines.append("On its way down" if _race_of(e) == "orc" else "Under construction")
		elif e.airborne:
			lines.append("Falling")
		elif e.changing:
			lines.append("Changing")
		elif e.anchored:
			lines.append("Anchored: takes half damage, can't move")
		elif not e.connected:
			lines.append("Cut off from the vines")
	_details.text = ("\n" if _selection.ids.size() == 1 else ", ").join(lines)


func _show_queue() -> void:
	var building := _producer()
	var jobs: Array = _state.own.get("buildings", {}).get(building, {}).get("queue", [])
	var key := str(building, jobs.map(func(job: Dictionary) -> StringName: return job.def))
	if key != _queue_shown:
		_queue_shown = key
		for child in _queue.get_children():
			_queue.remove_child(child)
			child.queue_free()
		for i in jobs.size():
			var button := Button.new()
			button.focus_mode = Control.FOCUS_NONE
			button.tooltip_text = "Cancel"
			button.pressed.connect(func() -> void: order.emit({type = &"cancel", target = building, index = i}))
			_queue.add_child(button)
	for i in jobs.size():
		var left := " %ds" % ceili(jobs[i].left) if i == 0 else ""
		_queue.get_child(i).text = "%s%s" % [_def(jobs[i].def).name, left]


## The one selected building whose queue is shown and used: the least busy of its kind.
func _producer() -> int:
	var best := -1
	var least := INF
	for id: int in _selection.my_buildings():
		if _state.entities[id].finished and _state.entities[id].def_id == _state.entities[_selection.my_buildings()[0]].def_id:
			var waiting: int = _state.own.get("buildings", {}).get(id, {}).get("queue", []).size()
			if waiting < least:
				least = waiting
				best = id
	return best


func _what_to_offer() -> Array:
	var offer := []
	var units := _selection.my_units()
	if not units.is_empty():
		offer.append([&"stop"])
		offer.append([&"attack_move"])
		if units.any(_selection.is_worker):
			_offer_buildings(offer)
		if not _selection.can_drop().is_empty() and _race() == &"orc":
			offer.append([&"paratroop", &"paratroop"])
	else:
		var buildings := _selection.my_buildings()
		var producer := _producer()
		if producer >= 0:
			var def_id := _state.entities[producer].def_id
			for id in _selection.defs.ids_for(_race(), &"unit"):
				if _selection.defs.unit(id).from == String(def_id):
					offer.append([&"train", id])
			if _selection.defs.building(def_id).role == "upgrade":
				for id in _selection.defs.ids_for(_race(), &"upgrade"):
					offer.append([&"research", id])
		elif not buildings.is_empty() and _race() != &"orc":
			offer.append([&"cancel", buildings[0]])
		# Orcs have no workers: they call buildings down with nothing selected, or from their town hall.
		if _race() == &"orc" and (buildings.is_empty() or producer >= 0
				and _selection.defs.building(_state.entities[producer].def_id).role == "town_hall"):
			_offer_buildings(offer)
	if not _selection.can_detach().is_empty():
		offer.append([&"detach"])
	if not _selection.can_anchor().is_empty():
		offer.append([&"anchor"])
	for id in _selection.ids:
		if _selection.is_mine(id) and PLANTS.has(_state.entities[id].def_id):
			offer.append([&"cancel", id])
			break
	var hall := [&"build", _selection.defs.building_for(_race(), "town_hall")]
	if _state.own.get("no_hall", false) and not offer.has(hall):
		offer.append(hall)
	for id: StringName in PLANTS:
		if _selection.defs.special(id).race == String(_race()):
			offer.append([PLANTS[id], id])
	offer.append([&"surrender"])
	return offer


func _offer_buildings(offer: Array) -> void:
	for id in _selection.defs.ids_for(_race(), &"building"):
		offer.append([&"build", id])


func _make_buttons(offer: Array) -> void:
	for child in _commands.get_children():
		_commands.remove_child(child)
		child.queue_free()
	_priced.clear()
	for item: Array in offer:
		var button := Button.new()
		button.focus_mode = Control.FOCUS_NONE
		_commands.add_child(button)
		match item[0]:
			&"stop":
				button.text = "Stop (S)"
				button.pressed.connect(func() -> void: order.emit({type = &"stop", units = _selection.my_units()}))
			&"attack_move":
				button.text = "Attack-move (A)"
				button.pressed.connect(func() -> void: wants_spot.emit(&"attack_move", &""))
			&"cancel":
				button.text = "Remove" if _state.entities[item[1]].finished else "Cancel construction"
				button.pressed.connect(func() -> void: order.emit({type = &"cancel", target = item[1]}))
			&"detach":
				button.text = "Detach"
				button.pressed.connect(func() -> void: order.emit({type = &"detach", units = _selection.can_detach()}))
			&"anchor":
				button.text = "Anchor"
				button.pressed.connect(func() -> void: order.emit({type = &"anchor", units = _selection.can_anchor()}))
			&"paratroop":
				button.text = "Death from Above (%d)" % Drops.SQUAD_COST
				_priced.append([button, item[1]])
				button.pressed.connect(func() -> void: wants_spot.emit(&"paratroop", &""))
			&"surrender":
				button.text = "Surrender"
				button.pressed.connect(_confirm_surrender)
			_:
				var def := _def(item[1])
				button.text = "%s (%d)" % [def.name, def.cost]
				_priced.append([button, item[1]])
				if item[0] in [&"train", &"research"]:
					button.pressed.connect(func() -> void:
						order.emit({type = item[0], target = _producer(), def = item[1]}))
				else:
					button.pressed.connect(func() -> void: wants_spot.emit(item[0], item[1]))


func _confirm_surrender() -> void:
	var ask := ConfirmationDialog.new()
	ask.dialog_text = "Give up this match?"
	ask.confirmed.connect(func() -> void: order.emit({type = &"surrender"}))
	ask.visibility_changed.connect(func() -> void:
		if not ask.visible:
			ask.queue_free())
	add_child(ask)
	ask.popup_centered()


func _make_ending() -> void:
	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	center.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(center)
	center.add_child(_ending)
	var box := VBoxContainer.new()
	_ending.add_child(box)
	box.add_child(_ending_text)
	var watch := Button.new()
	watch.text = "Keep watching"
	watch.pressed.connect(_ending.hide)
	box.add_child(watch)
	var go := Button.new()
	go.text = "Leave"
	go.pressed.connect(leave.emit)
	box.add_child(go)
	_ending.hide()


func _on_ended(team: int) -> void:
	_ending_text.text = "Victory!" if _selection.sides[_selection.my_side].team == team else "Defeat."
	_ending.show()


func _on_defeated(side: int) -> void:
	say("%s is out." % _selection.sides[side].name)
	if side == _selection.my_side and _state.winner_team == -1:
		_ending_text.text = "You are out."
		_ending.show()


func _race() -> StringName:
	return StringName(_selection.sides[_selection.my_side].race)


func _race_of(e: ClientState.Seen) -> String:
	return _selection.sides[e.side].race if e.side >= 0 else ""


func _def(id: StringName) -> Dictionary:
	for table: Dictionary in [_selection.defs.units, _selection.defs.buildings, _selection.defs.upgrades, _selection.defs.specials]:
		if table.has(id):
			return table[id]
	return {name = "Mineral Deposit"}
