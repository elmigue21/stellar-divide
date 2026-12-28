class_name Hud
extends CanvasLayer
## Everything drawn flat over the battlefield: numbers, buttons, queue, minimap, messages.

## The player pressed a button that needs a spot on the ground: build, flag, sprout, paratroop or attack_move.
signal wants_spot(mode: StringName, def_id: StringName)
signal order(order: Dictionary)
signal leave

const MESSAGE_SECONDS := 4.0
const COLUMNS := 6
const BUTTON := 56
## The order that plants each race's special.
const PLANTS := {&"human_rally_flag": &"flag", &"elf_lifebloom": &"sprout"}

var overlay := Control.new()
var minimap := Minimap.new()
var _selection: Selection
var _state: ClientState
var _minerals := Label.new()
var _army := Label.new()
var _workers := Label.new()
var _message := Label.new()
var _message_left := 0.0
var _portrait := Style.picture(null, 72)
var _name := Style.heading("", 22)
var _health := ProgressBar.new()
var _details := Label.new()
## Says what the button under the mouse does.
var _hint := Label.new()
var _queue := HBoxContainer.new()
var _commands := GridContainer.new()
var _ending := PanelContainer.new()
var _ending_text := Style.heading("", 40)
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
	# A theme does not pass through a CanvasLayer by itself.
	layout.theme = Style.theme()
	add_child(layout)
	layout.add_child(_make_top())
	var space := Control.new()
	space.size_flags_vertical = Control.SIZE_EXPAND_FILL
	space.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layout.add_child(space)
	_message.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_message.add_theme_font_size_override("font_size", 20)
	_message.add_theme_color_override("font_color", Style.GOLD_BRIGHT)
	_message.add_theme_color_override("font_outline_color", Style.NIGHT)
	_message.add_theme_constant_override("outline_size", 8)
	layout.add_child(_message)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 0)
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layout.add_child(row)
	_panel(row).add_child(minimap)
	var about := HBoxContainer.new()
	var middle_panel := _panel(row)
	middle_panel.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	middle_panel.add_child(about)
	_portrait.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
	about.add_child(_portrait)
	var middle := VBoxContainer.new()
	middle.add_theme_constant_override("separation", 5)
	middle.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	about.add_child(middle)
	_name.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	middle.add_child(_name)
	_health.show_percentage = false
	_health.custom_minimum_size = Vector2(220, 8)
	_health.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	middle.add_child(_health)
	middle.add_child(_details)
	middle.add_child(_queue)
	_queue.size_flags_vertical = Control.SIZE_EXPAND | Control.SIZE_SHRINK_END
	# A big mixed army must not push the panel up over the battlefield.
	_details.autowrap_mode = TextServer.AUTOWRAP_WORD
	_details.max_lines_visible = 6
	_queue.clip_contents = true
	_commands.columns = COLUMNS
	_commands.add_theme_constant_override("h_separation", 5)
	_commands.add_theme_constant_override("v_separation", 5)
	_commands.custom_minimum_size = Vector2(COLUMNS * (BUTTON + 5) - 5, 3 * (BUTTON + 5) - 5)
	_hint.add_theme_font_size_override("font_size", 14)
	_hint.add_theme_color_override("font_color", Style.GOLD)
	_hint.clip_text = true
	var right := VBoxContainer.new()
	right.add_theme_constant_override("separation", 4)
	right.add_child(_hint)
	right.add_child(_commands)
	_panel(row).add_child(right)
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
	_minerals.text = str(int(_state.own.get("minerals", 0)))
	_army.text = "%d/%d" % [_state.own.get("army", 0), Production.ARMY_CAP]
	_workers.text = "%d/%d" % [_state.own.get("workers", 0), Production.WORKER_CAP]
	_show_details()
	_show_queue()
	var what := _what_to_offer()
	if str(what) != _shown:
		_shown = str(what)
		_make_buttons(what)
	for item in _priced:
		var reason := _selection.why_not_drop() if item[1] == &"paratroop" else _selection.why_not(item[1])
		item[0].disabled = reason != ""
		item[0].set_meta("reason", reason)


func _show_details() -> void:
	var lines: Array[String] = []
	var counts: Dictionary[String, int] = {}
	for id in _selection.ids:
		var def := _def(_state.entities[id].def_id)
		counts[def.name] = counts.get(def.name, 0) + 1
	_portrait.visible = not _selection.ids.is_empty()
	_health.visible = false
	_name.text = ""
	if not _selection.ids.is_empty():
		_portrait.texture = Style.icon_for(_def(_state.entities[_selection.ids[0]].def_id))
	if _selection.ids.size() > 1:
		_name.text = "%d selected" % _selection.ids.size()
	for def_name in counts:
		lines.append(def_name if counts[def_name] == 1 else "%s x%d" % [def_name, counts[def_name]])
	if _selection.ids.size() == 1:
		var e := _state.entities[_selection.ids[0]]
		var def := _def(e.def_id)
		_name.text = lines.pop_back()
		if def.has("hp"):
			_health.visible = true
			_health.value = e.hp * 100.0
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
			button.add_theme_font_size_override("font_size", 14)
			button.add_theme_constant_override("icon_max_width", 26)
			button.icon = Style.icon_for(_def(jobs[i].def))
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
	return offer


func _offer_buildings(offer: Array) -> void:
	for id in _selection.defs.ids_for(_race(), &"building"):
		offer.append([&"build", id])


func _make_buttons(offer: Array) -> void:
	for child in _commands.get_children():
		_commands.remove_child(child)
		child.queue_free()
	_priced.clear()
	_hint.text = ""
	for item: Array in offer:
		var button := CommandButton.new()
		_commands.add_child(button)
		button.mouse_entered.connect(_show_hint.bind(button))
		button.mouse_exited.connect(func() -> void: _hint.text = "")
		match item[0]:
			&"stop":
				button.set_up("Stop (S)", Style.icon("stop"))
				button.pressed.connect(func() -> void: order.emit({type = &"stop", units = _selection.my_units()}))
			&"attack_move":
				button.set_up("Attack-move (A)", Style.icon("attack"))
				button.pressed.connect(func() -> void: wants_spot.emit(&"attack_move", &""))
			&"cancel":
				button.set_up("Remove" if _state.entities[item[1]].finished else "Cancel construction", Style.icon("cancel"))
				button.pressed.connect(func() -> void: order.emit({type = &"cancel", target = item[1]}))
			&"detach":
				button.set_up("Detach", Style.icon("detach"))
				button.pressed.connect(func() -> void: order.emit({type = &"detach", units = _selection.can_detach()}))
			&"anchor":
				button.set_up("Anchor", Style.icon("anchor"))
				button.pressed.connect(func() -> void: order.emit({type = &"anchor", units = _selection.can_anchor()}))
			&"paratroop":
				button.set_up("Death from Above (%d)" % Drops.SQUAD_COST, Style.icon("drop"), Drops.SQUAD_COST)
				_priced.append([button, item[1]])
				button.pressed.connect(func() -> void: wants_spot.emit(&"paratroop", &""))
			_:
				var def := _def(item[1])
				var picture := Style.icon(String(item[0])) if item[0] in PLANTS.values() else Style.icon_for(def)
				button.set_up("%s (%d)" % [def.name, def.cost], picture, def.cost, Style.tier_of(def))
				_priced.append([button, item[1]])
				if item[0] in [&"train", &"research"]:
					button.pressed.connect(func() -> void:
						order.emit({type = item[0], target = _producer(), def = item[1]}))
				else:
					button.pressed.connect(func() -> void: wants_spot.emit(item[0], item[1]))


func _show_hint(button: CommandButton) -> void:
	var reason: String = button.get_meta("reason", "")
	_hint.text = button.label + ("  -  " + reason if reason != "" else "")


func _panel(row: HBoxContainer) -> PanelContainer:
	var panel := PanelContainer.new()
	panel.add_theme_stylebox_override("panel", Style.framed("panel", 34, 17))
	row.add_child(panel)
	return panel


func _make_top() -> Control:
	var top := HBoxContainer.new()
	top.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var left := Control.new()
	left.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	left.mouse_filter = Control.MOUSE_FILTER_IGNORE
	top.add_child(left)
	var plate := PanelContainer.new()
	plate.add_theme_stylebox_override("panel", Style.framed("button", 14, 4, 22))
	top.add_child(plate)
	var counts := HBoxContainer.new()
	plate.add_child(counts)
	for item: Array in [["minerals", _minerals, "Minerals"], ["melee", _army, "Army"], ["worker", _workers, "Workers"]]:
		var picture := Style.picture(Style.icon(item[0]), 28)
		picture.mouse_filter = Control.MOUSE_FILTER_STOP
		picture.tooltip_text = item[2]
		counts.add_child(picture)
		item[1].custom_minimum_size.x = 74
		counts.add_child(item[1])
	var right := HBoxContainer.new()
	right.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	right.alignment = BoxContainer.ALIGNMENT_END
	right.mouse_filter = Control.MOUSE_FILTER_IGNORE
	top.add_child(right)
	var give_up := Button.new()
	give_up.focus_mode = Control.FOCUS_NONE
	give_up.icon = Style.icon("surrender")
	give_up.text = "Surrender"
	give_up.add_theme_font_size_override("font_size", 14)
	give_up.add_theme_constant_override("icon_max_width", 22)
	give_up.pressed.connect(_confirm_surrender)
	right.add_child(give_up)
	return top


func _confirm_surrender() -> void:
	var ask := ConfirmationDialog.new()
	ask.theme = Style.theme()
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
	center.theme = Style.theme()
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
	_ending_text.add_theme_font_size_override("font_size", 40)
	_ending.custom_minimum_size.x = 340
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
