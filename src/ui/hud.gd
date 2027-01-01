class_name Hud
extends CanvasLayer
## Everything drawn flat over the battlefield: numbers, buttons, queue, minimap, messages.

## The player pressed a button that needs a spot on the ground: build, flag, sprout, paratroop or an order.
signal wants_spot(mode: StringName, def_id: StringName)
signal order(order: Dictionary)
signal leave
## The camera should go to this place.
signal look(spot: Vector2)
## The page of buildings opened or closed.
signal page_turned(open: bool)

const MESSAGE_SECONDS := 4.0
const BUTTON := 62
const SKILL := 78
## The console: its size, and where its openings are. tools/console_art.py paints it to match.
const CONSOLE := 248.0
const LOW := 72.0
const LEFT := 400.0
const RIGHT := 380.0
## The order that plants each race's special.
## Orders on the command card: name, icon and what they do.
const ORDERS := {
	&"move": ["Move (M)", "move", "Goes somewhere without stopping to fight."],
	&"attack_move": ["Attack-move (A)", "attack", "Goes somewhere and fights whatever is on the way."],
	&"stop": ["Stop (S)", "stop", ""],
	&"defend": ["Defend (D)", "defend", "Goes to a place and stays there. Fights whoever comes near it, then returns."],
	&"hold": ["Hold (X)", "hold", "Stands still. Fights only what comes within reach."],
	&"patrol": ["Patrol (Z)", "patrol", "Walks back and forth between here and another place, and fights whatever it meets."],
	&"guard": ["Guard (G)", "guard", "Follows one of your units, or stays beside a building, and fights whoever comes near it."],
	&"repair": ["Repair (R)", "repair", "Mends a building or machine for a fifth of what it cost. A right-click does the same."],
}
const PLANTS := {&"human_rally_flag": &"flag", &"elf_lifebloom": &"sprout"}

var overlay := Control.new()
var minimap := Minimap.new()
var _selection: Selection
var _state: ClientState
var _ore := Label.new()
var _corepower := Label.new()
var _army := Label.new()
var _workers := Label.new()
var _message := Label.new()
var _message_left := 0.0
var _portrait: Portrait
var _health := Label.new()
var _name := Style.heading("", 21)
var _status := Label.new()
var _stats := HBoxContainer.new()
var _queue := HBoxContainer.new()
var _work := ProgressBar.new()
var _work_text := Style.note("")
var _single := VBoxContainer.new()
var _group := GridContainer.new()
var _group_shown: Array[int] = []
var _tiles: Dictionary[int, UnitTile] = {}
var _tip := PanelContainer.new()
var _tip_name := Style.heading("", 18)
var _tip_text := Label.new()
var _tip_reason := Label.new()
var _menu := PanelContainer.new()
var _screens: Screens
var _menu_title := Style.heading("Menu", 34)
## Whether the open screen was chosen in the menu, which keeps the match waiting.
var _from_menu := false
## Only there when nobody else is playing.
var _dummy := Button.new()
var _aliens := Button.new()
var _helps: Dictionary[StringName, Button] = {}
var _commands := GridContainer.new()
## The one thing only this race can do: a flag, a sprout, a drop, or towers that walk.
var _skill: CommandButton
## The three pieces of the console's picture, and the buttons that take over another race in a sandbox.
var _frame: Array[TextureRect] = []
var _races: Dictionary[int, Button] = {}
var _ending := PanelContainer.new()
var _ending_text := Style.heading("", 40)
## [button, def_id] for buttons that depend on money and requirements.
var _priced: Array[Array] = []
var _asking := false
## Whether the key that presses a button right now asks for a whole queue.
var _many := false
## Whether the command card shows the buildings to choose from.
var _building := false
var _idle := Button.new()
var _last_idle := -1
var _shown := ""
var _queue_shown := ""


func _init(selection: Selection) -> void:
	_selection = selection
	_state = selection.state


func _ready() -> void:
	process_mode = PROCESS_MODE_ALWAYS
	overlay.set_anchors_preset(Control.PRESET_FULL_RECT)
	overlay.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(overlay)
	# A theme does not pass through a CanvasLayer by itself.
	var screen := Control.new()
	screen.theme = Style.theme()
	screen.set_anchors_preset(Control.PRESET_FULL_RECT)
	screen.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(screen)
	_make_top(screen)
	_make_console(screen)
	_make_message(screen)
	_make_tip(screen)
	_make_idle(screen)
	_make_skill(screen)
	_make_races(screen)
	_make_menu(screen)
	_screens = Screens.new(_selection)
	screen.add_child(_screens)
	_make_ending()
	_selection.changed.connect(func() -> void:
		_building = false
		_refresh())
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
	var wait := Session.alone() and (_menu.visible or _asking or _screens.visible and _from_menu)
	_menu_title.text = "Paused" if wait else "Menu"
	# At the end of the frame, so that everyone still sees the menu open.
	get_tree().set_deferred("paused", wait)


## The battle hears no keys while it is paused.
func _unhandled_key_input(event: InputEvent) -> void:
	if get_tree().paused and event.is_pressed() and not event.is_echo() and event.keycode in [KEY_ESCAPE, KEY_F10]:
		get_viewport().set_input_as_handled()
		if not close_screen():
			toggle_menu()


func say(text: String) -> void:
	_message.text = text
	_message_left = MESSAGE_SECONDS


func _refresh() -> void:
	_ore.text = str(int(_state.own.get("ore", 0)))
	_corepower.text = str(int(_state.own.get("corepower", 0)))
	_army.text = "%d/%d" % [_state.own.get("army", 0), _state.own.get("supply", 0)]
	_workers.text = "%d/%d" % [_state.own.get("workers", 0), Production.WORKER_CAP]
	var idle: int = _state.own.get("idle", []).size()
	_idle.visible = idle > 0
	_idle.text = str(idle)
	_show_details()
	_show_queue()
	var what := _what_to_offer()
	if str(what) != _shown:
		_shown = str(what)
		_make_buttons(what)
	for item in _priced:
		_allow(item[0], _selection.why_not(item[1]))
	if _skill != null:
		match _race():
			&"orc":
				_allow(_skill, _selection.why_not_drop())
				_skill.wait = ceili(_state.own.get("drop_wait", 0.0))
			&"dwarf":
				_allow(_skill, "Select a tower or an Iron Golem first." if _selection.fortress_order().is_empty() else "")
			_:
				_allow(_skill, _selection.why_not(_plant()))


## Greys a button out when there is a reason it can't be used, and keeps the reason for its box.
func _allow(button: CommandButton, reason: String) -> void:
	button.disabled = reason != ""
	button.set_meta("reason", reason)


func _show_details() -> void:
	var lead := _selection.lead()
	_single.visible = _selection.ids.size() == 1
	_group.visible = _selection.ids.size() > 1
	_health.visible = lead >= 0
	if lead < 0:
		_portrait.show_one(&"", -1)
		_group_shown.clear()
		return
	var e := _state.entities[lead]
	var def := _def(e.def_id)
	_portrait.show_one(e.def_id, e.side)
	_health.visible = def.has("hp")
	if def.has("hp"):
		_health.text = "%d / %d" % [ceili(e.hp * def.hp), def.hp]
		_health.add_theme_color_override("font_color", Style.health_color(e.hp).lightened(0.35))
	if _single.visible:
		_show_single(e, def)
	else:
		_show_group()


func _show_single(e: ClientState.Seen, def: Dictionary) -> void:
	_group_shown.clear()
	_name.text = def.name
	_status.text = _status_of(e)
	_stats.visible = def.has("damage") and def.has("range")
	if _stats.visible:
		var values := [def["class"].capitalize() if def.has("class") else "Tower", str(int(def.damage)), str(int(def.range))]
		for i in values.size():
			_stats.get_child(i * 2 + 1).text = values[i]


func _status_of(e: ClientState.Seen) -> String:
	var words: Array[String] = []
	if e.def_id == Beacons.ID:
		words.append("Stand here alone to take it. Pays Ore and Corepower." if e.side < 0 else "Pays whoever holds it")
	if e.side >= 0 and e.side != _selection.my_side:
		words.append(_selection.sides[e.side].name)
	if not e.finished:
		words.append("On its way down" if _race_of(e) == "orc" else "Under construction")
	elif e.airborne:
		words.append("Falling")
	elif e.changing:
		words.append("Changing")
	elif e.anchored:
		words.append("Anchored: takes half damage, can't move")
	elif not e.connected:
		words.append("Cut off: its roots are withering")
	elif _def(e.def_id).get("role") == "town_hall" and _race_of(e) == "dwarf" and _selection.is_mine(e.id):
		words.append(_forge_words(_state.own.get("forged", 0.0)))
	return "  -  ".join(words)


static func _forge_words(forged: float) -> String:
	var level := Side.FORGE_LEVELS.filter(func(needed: float) -> bool: return forged >= needed).size()
	if level == Side.FORGE_LEVELS.size():
		return "Worldforge level %d, the highest" % level
	return "Worldforge level %d, next at %d%%" % [level, int(100.0 * forged / Side.FORGE_LEVELS[level])]


## Every selected thing as a small tile. Click one to pick it, Ctrl-click for all of its kind, Shift-click to drop it.
func _show_group() -> void:
	if _group_shown != _selection.ids:
		_group_shown = _selection.ids.duplicate()
		_tiles.clear()
		for child in _group.get_children():
			_group.remove_child(child)
			child.queue_free()
		_group.columns = maxi(int((_group.get_parent_control().size.x + 4.0) / (UnitTile.SIZE + 4.0)), 1)
		var order := _group_shown.duplicate()
		order.sort_custom(func(a: int, b: int) -> bool:
			var first := _def(_state.entities[a].def_id)
			var second := _def(_state.entities[b].def_id)
			return a < b if first == second else [first.get("cost", 0), first.name] > [second.get("cost", 0), second.name])
		var room := _group.columns * 3
		for i in mini(order.size(), room):
			if i == room - 1 and order.size() > room:
				var more := Style.note("+%d" % (order.size() - i))
				more.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
				_group.add_child(more)
				break
			var id: int = order[i]
			var tile := UnitTile.new(_def(_state.entities[id].def_id))
			tile.pressed.connect(_pick_tile.bind(id))
			_group.add_child(tile)
			_tiles[id] = tile
	for id in _tiles:
		_tiles[id].health = _state.entities[id].hp
		_tiles[id].modulate.a = 1.0 if _selection.kind in [&"", _state.entities[id].def_id] else 0.45


func _pick_tile(id: int) -> void:
	if Input.is_key_pressed(KEY_SHIFT):
		_selection.add([id])
	elif Input.is_key_pressed(KEY_CTRL):
		var kind := _state.entities[id].def_id
		_selection.pick(_selection.ids.filter(func(other: int) -> bool: return _state.entities[other].def_id == kind))
	else:
		_selection.pick([id])


func _show_queue() -> void:
	var building := _producer() if _single.visible else -1
	var known: Dictionary = _state.own.get("buildings", {})
	var jobs: Array = known.get(building, {}).get("queue", [])
	var key := str(building, jobs.map(func(job: Dictionary) -> StringName: return job.def))
	if key != _queue_shown:
		_queue_shown = key
		for child in _queue.get_children():
			_queue.remove_child(child)
			child.queue_free()
		for i in Production.QUEUE_LIMIT if not jobs.is_empty() else 0:
			if i < jobs.size():
				var tile := UnitTile.new(_def(jobs[i].def))
				tile.tooltip_text = "Cancel %s" % _def(jobs[i].def).name
				tile.pressed.connect(func() -> void: order.emit({type = &"cancel", target = building, index = i}))
				_queue.add_child(tile)
			else:
				var empty := Panel.new()
				empty.custom_minimum_size = Vector2.ONE * UnitTile.SIZE
				empty.add_theme_stylebox_override("panel", Style.framed("button_disabled", 14, 0))
				empty.modulate.a = 0.5
				_queue.add_child(empty)
	_work.visible = false
	_work_text.text = ""
	if not jobs.is_empty():
		var def := _def(jobs[0].def)
		_work.visible = true
		_work.value = clampf(1.0 - jobs[0].left / def.time, 0.0, 1.0) * 100.0
		_work_text.text = "%s  %ds" % [def.name, ceili(jobs[0].left)]
	elif _single.visible and not _state.entities[_selection.ids[0]].finished and known.has(_selection.ids[0]):
		_work.visible = true
		_work.value = known[_selection.ids[0]].progress * 100.0


## The one selected building whose queue is shown and used: the least busy of its kind.
func _producer() -> int:
	var best := -1
	var least := INF
	var buildings := _selection.my_buildings()
	var kind := _selection.kind
	if kind == &"" and not buildings.is_empty():
		kind = _state.entities[buildings[0]].def_id
	for id: int in buildings:
		if _state.entities[id].finished and _state.entities[id].def_id == kind:
			var waiting: int = _state.own.get("buildings", {}).get(id, {}).get("queue", []).size()
			if waiting < least:
				least = waiting
				best = id
	return best


func _what_to_offer() -> Array:
	var offer := []
	if _building:
		_offer_buildings(offer)
		offer.append([&"back"])
		return offer
	var units := _selection.my_units()
	if not units.is_empty():
		var fighters := not units.all(_selection.is_worker)
		for id: StringName in ORDERS:
			if fighters and id != &"repair" or id in [&"move", &"attack_move", &"stop"]:
				offer.append([id])
		if not _selection.skilled("builds").is_empty():
			offer.append([&"open_build"])
			offer.append(_wall())
		if not _selection.skilled("repairs").is_empty():
			offer.append([&"repair"])
		for id: int in units:
			var seed := [&"build", StringName(_selection.defs.unit(_state.entities[id].def_id).get("plants", ""))]
			if seed[1] != &"" and not offer.has(seed):
				offer.append(seed)
	else:
		var buildings := _selection.my_buildings()
		var producer := _producer()
		var walls := buildings.filter(func(id: int) -> bool: return _selection.defs.building(_state.entities[id].def_id).role == "wall")
		if not walls.is_empty():
			offer.append([&"cancel", walls[0]])
		elif producer >= 0:
			var def_id := _state.entities[producer].def_id
			for id in _selection.defs.ids_for(_race(), &"unit"):
				if _selection.defs.unit(id).from == String(def_id):
					offer.append([&"train", id])
			for id in _selection.defs.ids_for(_race(), &"upgrade"):
				if _selection.defs.building(def_id).role == _selection.defs.upgrade(id).get("at", "upgrade"):
					offer.append([&"research", id])
		elif not buildings.is_empty() and _race() != &"orc":
			offer.append([&"cancel", buildings[0]])
		# Orcs call buildings down with nothing selected too, or from their town hall.
		if _race() == &"orc" and (buildings.is_empty() or producer >= 0
				and _selection.defs.building(_state.entities[producer].def_id).role == "town_hall"):
			offer.append([&"open_build"])
			if producer < 0:
				offer.append(_wall())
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
	return offer


func _offer_buildings(offer: Array) -> void:
	var all := _selection.defs.ids_for(_race(), &"building")
	for id in all:
		# With no room for everything, the wall is the one left out: workers have it on their own card.
		if all.size() <= Shortcuts.LAST + 1 or _selection.defs.building(id).role != "wall":
			offer.append([&"build", id])


func _wall() -> Array:
	return [&"build", _selection.defs.building_for(_race(), "wall")]


func _make_buttons(offer: Array) -> void:
	for child in _commands.get_children():
		_commands.remove_child(child)
		child.queue_free()
	_priced.clear()
	_tip.hide()
	for laid in Shortcuts.lay_out(offer, not _building and not _selection.my_units().is_empty()):
		while _commands.get_child_count() < laid.slot:
			var gap := Control.new()
			gap.custom_minimum_size = Vector2.ONE * BUTTON
			gap.mouse_filter = Control.MOUSE_FILTER_IGNORE
			_commands.add_child(gap)
		var item: Array = laid.item
		var button := CommandButton.new()
		button.key = laid.key
		_commands.add_child(button)
		button.mouse_entered.connect(_show_tip.bind(button))
		button.mouse_exited.connect(_tip.hide)
		match item[0]:
			&"move", &"attack_move", &"stop", &"defend", &"hold", &"patrol", &"guard", &"repair":
				button.set_up(ORDERS[item[0]][0], Style.icon(ORDERS[item[0]][1]))
				button.about = ORDERS[item[0]][2]
				if item[0] in [&"stop", &"hold"]:
					button.pressed.connect(func() -> void: order.emit({type = item[0], units = _selection.my_units()}))
				else:
					button.pressed.connect(func() -> void: wants_spot.emit(item[0], &""))
			&"open_build":
				button.set_up("Build (B)", Style.icon("build"))
				button.about = "Shows every building you can put up."
				button.pressed.connect(open_build)
			&"back":
				button.set_up("Back (Esc)", Style.icon("back"))
				button.pressed.connect(close_build)
			&"cancel":
				button.set_up("Remove" if _state.entities[item[1]].finished else "Cancel construction", Style.icon("cancel"))
				button.pressed.connect(func() -> void:
					var role: String = _selection.defs.building(_state.entities[item[1]].def_id).get("role", "")
					# Walls come in many pieces, and all that are selected go together.
					for id: int in _selection.my_buildings() if role == "wall" else [item[1]]:
						if role != "wall" or _selection.defs.building(_state.entities[id].def_id).role == "wall":
							order.emit({type = &"cancel", target = id}))
			&"detach":
				button.set_up("Detach", Style.icon("detach"))
				button.pressed.connect(func() -> void: order.emit({type = &"detach", units = _selection.can_detach()}))
			&"anchor":
				button.set_up("Anchor", Style.icon("anchor"))
				button.pressed.connect(func() -> void: order.emit({type = &"anchor", units = _selection.can_anchor()}))
			_:
				var def := _def(item[1])
				button.set_up("%s (%s)" % [def.name, Style.price(def)], Style.icon_for(def), def.cost, Style.tier_of(def), int(def.get("core", 0)))
				button.about = _describe(def)
				_priced.append([button, item[1]])
				if item[0] == &"train":
					button.about += "\nShift or Ctrl fills the queue."
				if item[0] in [&"train", &"research"]:
					button.pressed.connect(func() -> void:
						var many := _many or Input.is_key_pressed(KEY_SHIFT) or Input.is_key_pressed(KEY_CTRL)
						var building := _producer()
						for i in _selection.how_many(building, item[1]) if many and item[0] == &"train" else 1:
							order.emit({type = item[0], target = building, def = item[1]}))
				else:
					button.pressed.connect(func() -> void:
						close_build()
						wants_spot.emit(item[0], item[1]))


## Does what the button with this key does. `many` fills a training queue. Returns whether there is such a button.
func press_key(key: String, many := false) -> bool:
	for button in _commands.get_children():
		if button is CommandButton and button.key == key:
			if button.disabled:
				say(button.get_meta("reason", ""))
			else:
				_many = many
				button.pressed.emit()
				_many = false
			return true
	return false


func _show_tip(button: CommandButton) -> void:
	_tip_name.text = button.label
	_tip_text.text = button.about
	_tip_text.visible = button.about != ""
	_tip_reason.text = button.get_meta("reason", "")
	_tip_reason.visible = _tip_reason.text != ""
	_tip.reset_size()
	_tip.show()


## What something is for, from its numbers.
func _describe(def: Dictionary) -> String:
	if def.get("class") == "worker":
		return _describe_worker(def)
	if def.has("class"):
		return "%s unit. Hits %s.\nHealth %d   Damage %d   Range %d\n%s" % [def["class"].capitalize(),
				{"ground": "ground targets", "air": "flying targets", "both": "ground and flying targets"}.get(def.targets, "targets"),
				def.hp, def.damage, def.range, Combat.good_against(def.get("attack", "even"))]
	if def.has("radius"):
		return "Strengthens your troops nearby." if def.has("damage") else "Heals your troops nearby."
	return {"town_hall": "The heart of your base.", "resource": "Digs up Ore. Goes on an Ore deposit.",
			"core": "Draws up Corepower by itself; nothing has to be carried. Goes on a Corepower deposit.",
			"melee": "Trains close fighters.", "supply": "Makes room for a larger army.", "reactor": "Makes room for a larger army and speeds up training and research.",
			"air": "Builds aircraft and mends those nearby.", "hangar": "Improves aircraft and mends those nearby.", "seed": "Spreads roots by itself and gathers a little Ore.", "ranged": "Trains ranged troops.", "heavy": "Trains heavy troops.",
			"mech": "Builds giant war machines.", "wall": "Keeps those on foot out. Hold the mouse button and drag to lay a line.", "vehicle": "Builds siege vehicles: against troops, buildings and aircraft.", "upgrade": "Researches upgrades.", "ground_tower": "Shoots ground targets.",
			"air_tower": "Shoots flying targets."}.get(def.get("role", ""), "Upgrade for your whole army.")


static func _describe_worker(def: Dictionary) -> String:
	var does: Array[String] = []
	if def.get("load", 0) > 0:
		does.append("Digs Ore, %d at a time." % def.load)
	if def.has("plants"):
		does.append("Turns into a Bio-seed, which spreads roots far from home.")
	if def.get("builds", 0) > 0:
		does.append("Builds structures" + (", much faster than others." if def.builds > 1 else "."))
	if def.get("repairs", 0) > 0:
		does.append("Repairs buildings and machines.")
	if def.has("sight"):
		does.append("Sees far.")
	return " ".join(does)


## A plain area that holds one part of the console. Offsets are from the bottom corners, `from_right` for the right one.
func _slot(console: Control, box: Rect2, from_right := false) -> Control:
	var slot := Control.new()
	console.add_child(slot)
	slot.set_anchors_preset(Control.PRESET_TOP_RIGHT if from_right else Control.PRESET_TOP_LEFT)
	slot.offset_left = box.position.x
	slot.offset_top = box.position.y
	slot.offset_right = box.end.x
	slot.offset_bottom = box.end.y
	return slot


func _make_console(screen: Control) -> void:
	var console := Control.new()
	console.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	console.offset_top = -CONSOLE
	console.mouse_filter = Control.MOUSE_FILTER_IGNORE
	screen.add_child(console)
	# The ends keep their shape on any screen; only the middle stretches.
	for part: Array in [[0.0, 0.0, 0.0, LEFT], [0.0, 1.0, LEFT, -RIGHT], [1.0, 1.0, -RIGHT, 0.0]]:
		var rect := Style.picture(null, 0)
		rect.stretch_mode = TextureRect.STRETCH_SCALE
		rect.anchor_left = part[0]
		rect.anchor_right = part[1]
		rect.anchor_bottom = 1.0
		rect.offset_left = part[2]
		rect.offset_right = part[3]
		console.add_child(rect)
		_frame.append(rect)
	_paint_console()
	# Clicks on the console must not reach the battlefield.
	_slot(console, Rect2(0, 6, 268, CONSOLE - 6))
	var middle := _slot(console, Rect2(268, LOW, 0, CONSOLE - LOW))
	middle.anchor_right = 1.0
	middle.offset_right = -RIGHT
	_slot(console, Rect2(-RIGHT, 6, RIGHT, CONSOLE - 6), true)

	_slot(console, Rect2(22, 28, 200, 200)).add_child(minimap)
	var face := _slot(console, Rect2(258, 92, 130, 140))
	_portrait = Portrait.new(_selection.defs)
	_portrait.set_anchors_preset(Control.PRESET_FULL_RECT)
	face.add_child(_portrait)
	_health.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	_health.offset_top = -24.0
	_health.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_health.add_theme_font_size_override("font_size", 15)
	_health.add_theme_color_override("font_outline_color", Style.NIGHT)
	_health.add_theme_constant_override("outline_size", 7)
	face.add_child(_health)

	var about := _slot(console, Rect2(410, 96, 0, 134))
	about.anchor_right = 1.0
	about.offset_right = -384.0
	about.clip_contents = true
	_single.set_anchors_preset(Control.PRESET_FULL_RECT)
	_single.add_theme_constant_override("separation", 3)
	about.add_child(_single)
	_single.add_child(_name)
	for label: Label in [_status, _work_text]:
		label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_status.add_theme_font_size_override("font_size", 15)
	_status.add_theme_color_override("font_color", Style.MUTED)
	_single.add_child(_status)
	_stats.alignment = BoxContainer.ALIGNMENT_CENTER
	for item: Array in [["heavy", "Class"], ["attack", "Damage"], ["ranged", "Range"]]:
		var icon := Style.picture(Style.icon(item[0]), 30)
		icon.mouse_filter = Control.MOUSE_FILTER_STOP
		icon.tooltip_text = item[1]
		_stats.add_child(icon)
		var value := Label.new()
		value.custom_minimum_size.x = 56
		_stats.add_child(value)
	_single.add_child(_stats)
	_queue.alignment = BoxContainer.ALIGNMENT_CENTER
	_queue.add_theme_constant_override("separation", 4)
	_single.add_child(_queue)
	_work.show_percentage = false
	_work.custom_minimum_size = Vector2(240, 8)
	_work.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	_single.add_child(_work)
	_single.add_child(_work_text)
	_group.add_theme_constant_override("h_separation", 4)
	_group.add_theme_constant_override("v_separation", 1)
	about.add_child(_group)

	_commands.columns = Shortcuts.COLUMNS
	_commands.add_theme_constant_override("h_separation", 4)
	_commands.add_theme_constant_override("v_separation", 4)
	_slot(console, Rect2(-344, 31, 326, 194), true).add_child(_commands)


## Gives the console the look of the race being played.
func _paint_console() -> void:
	var picture: Texture2D = load("res://assets/ui/console_%s.png" % _race())
	var zoom := picture.get_height() / CONSOLE
	var width := picture.get_width() / zoom
	var cuts := [0.0, LEFT, width - RIGHT, width]
	for i in _frame.size():
		var cut := AtlasTexture.new()
		cut.atlas = picture
		cut.region = Rect2(cuts[i] * zoom, 0, (cuts[i + 1] - cuts[i]) * zoom, picture.get_height())
		_frame[i].texture = cut


func _make_message(screen: Control) -> void:
	_message.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	# Clear of the skill button. Long ones go on upward.
	_message.offset_left = LEFT - 90.0
	_message.offset_right = -RIGHT - SKILL - 16.0
	_message.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_message.vertical_alignment = VERTICAL_ALIGNMENT_BOTTOM
	_message.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_message.offset_top = -CONSOLE + LOW - 44.0
	_message.offset_bottom = -CONSOLE + LOW - 14.0
	_message.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_message.add_theme_font_size_override("font_size", 20)
	_message.add_theme_color_override("font_color", Style.GOLD_BRIGHT)
	_message.add_theme_color_override("font_outline_color", Style.NIGHT)
	_message.add_theme_constant_override("outline_size", 8)
	screen.add_child(_message)


## The box above the command card that explains the button under the mouse.
func _make_tip(screen: Control) -> void:
	_tip.add_theme_stylebox_override("panel", Style.framed("inset", 12, 12, 14))
	_tip.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	_tip.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	_tip.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_tip.offset_right = -8.0
	_tip.offset_bottom = -CONSOLE - 6.0
	_tip.custom_minimum_size.x = 340
	_tip.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 3)
	box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_tip.add_child(box)
	_tip_name.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	_tip_text.add_theme_font_size_override("font_size", 15)
	_tip_reason.add_theme_font_size_override("font_size", 15)
	_tip_reason.add_theme_color_override("font_color", Style.WARNING)
	for label: Label in [_tip_name, _tip_text, _tip_reason]:
		box.add_child(label)
	_tip.hide()
	screen.add_child(_tip)


func _make_top(screen: Control) -> void:
	var open := Button.new()
	open.focus_mode = Control.FOCUS_NONE
	open.text = "Menu (Esc)"
	open.add_theme_font_size_override("font_size", 14)
	open.pressed.connect(toggle_menu)
	open.position = Vector2(4, 3)
	screen.add_child(open)
	var plate := PanelContainer.new()
	plate.add_theme_stylebox_override("panel", Style.framed("button", 14, 4, 22))
	plate.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	plate.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	plate.offset_right = -4.0
	plate.offset_top = 3.0
	screen.add_child(plate)
	var counts := HBoxContainer.new()
	plate.add_child(counts)
	for item: Array in [["ore", _ore, "Ore"], ["corepower", _corepower, "Corepower"], ["melee", _army, "Army"], ["worker", _workers, "Workers"]]:
		var picture := Style.picture(Style.icon(item[0]), 28)
		picture.mouse_filter = Control.MOUSE_FILTER_STOP
		picture.tooltip_text = item[2]
		counts.add_child(picture)
		item[1].custom_minimum_size.x = 64
		counts.add_child(item[1])


func _make_menu(screen: Control) -> void:
	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	center.mouse_filter = Control.MOUSE_FILTER_IGNORE
	screen.add_child(center)
	center.add_child(_menu)
	_menu.custom_minimum_size.x = 340
	var box := VBoxContainer.new()
	_menu.add_child(box)
	box.add_child(_menu_title)
	var back := Button.new()
	back.text = "Return to the game"
	back.pressed.connect(_menu.hide)
	box.add_child(back)
	_dummy.text = "Place an attack dummy"
	_dummy.pressed.connect(func() -> void:
		_menu.hide()
		wants_spot.emit(&"dummy", &""))
	box.add_child(_dummy)
	_aliens.text = "Respawn the aliens"
	_aliens.pressed.connect(func() -> void:
		_menu.hide()
		order.emit({type = &"aliens"}))
	box.add_child(_aliens)
	for what in Practice.HELPS:
		var help := Button.new()
		help.pressed.connect(func() -> void:
			order.emit({type = &"help", what = what, on = not _state.own.get("helps", []).has(what)}))
		_helps[what] = help
		box.add_child(help)
	for which: Array in [["Scoreboard (F11)", &"scores"], ["Shortcuts (F12)", &"help"]]:
		var open := Button.new()
		open.text = which[0]
		open.pressed.connect(func() -> void:
			_menu.hide()
			_from_menu = true
			_screens.toggle(which[1]))
		box.add_child(open)
	_state.own_changed.connect(_show_helps)
	_show_helps()
	box.add_child(FullScreen.button())
	box.add_child(VolumeSliders.new())
	var give_up := Button.new()
	give_up.text = "Surrender" if _selection.hands.is_empty() else "Leave the sandbox"
	give_up.pressed.connect(func() -> void:
		_menu.hide()
		_confirm_surrender())
	box.add_child(give_up)
	_menu.hide()


func open_build() -> void:
	if _what_to_offer().has([&"open_build"]):
		_building = true
		_refresh()
		page_turned.emit(true)


## Returns false if it wasn't open.
func close_build() -> bool:
	var was := _building
	_building = false
	_refresh()
	if was:
		page_turned.emit(false)
	return was


## Selects the next worker with nothing to do and goes to it.
func next_idle() -> void:
	var idle: Array = _state.own.get("idle", []).filter(func(id: int) -> bool: return _state.entities.has(id))
	if idle.is_empty():
		return
	_last_idle = idle[(idle.find(_last_idle) + 1) % idle.size()]
	_selection.pick([_last_idle])
	minimap.rig.look_at_spot(_state.entities[_last_idle].pos)


func _make_idle(screen: Control) -> void:
	_idle.focus_mode = Control.FOCUS_NONE
	_idle.icon = Style.icon("worker")
	_idle.tooltip_text = "Workers with nothing to do (I)"
	_idle.add_theme_constant_override("icon_max_width", 28)
	_idle.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	_idle.offset_left = 8.0
	_idle.offset_top = -CONSOLE - 50.0
	_idle.offset_bottom = -CONSOLE - 6.0
	_idle.pressed.connect(next_idle)
	_idle.hide()
	screen.add_child(_idle)


## What this race plants with its skill, or "".
func _plant() -> StringName:
	for id: StringName in PLANTS:
		if _selection.defs.special(id).race == String(_race()):
			return id
	return &""


## The race's own skill, always at hand beside the command card.
func _make_skill(screen: Control) -> void:
	var plant := _plant()
	_skill = CommandButton.new()
	_skill.key = "Ctrl Q"
	if _race() == &"dwarf":
		_skill.set_up("Fortress Protocol", Style.icon("detach"))
		_skill.about = "The selected towers get up and walk. Used again, they dig in where they stand, and so does an Iron Golem."
	elif plant == &"":
		_skill.set_up("Death from Above (%d)" % Drops.SQUAD_COST, Style.icon("drop"), int(Drops.SQUAD_COST))
		_skill.about = "Drops up to %d infantry on any spot you have explored: the selected ones, or those waiting beside a War Camp." % Drops.SQUAD
	else:
		var def := _selection.defs.special(plant)
		_skill.set_up("%s (%d)" % [def.name, def.cost], Style.icon(String(PLANTS[plant])), def.cost)
		_skill.about = _describe(def)
	_skill.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	_skill.offset_right = -RIGHT - 8.0
	_skill.offset_left = _skill.offset_right - SKILL
	_skill.offset_bottom = -CONSOLE + LOW - 6.0
	_skill.offset_top = _skill.offset_bottom - SKILL
	_skill.mouse_entered.connect(_show_tip.bind(_skill))
	_skill.mouse_exited.connect(_tip.hide)
	_skill.pressed.connect(use_skill)
	screen.add_child(_skill)


## In a sandbox, a button for each race: it takes that race over and goes to its base.
func _make_races(screen: Control) -> void:
	if _selection.hands.is_empty():
		return
	var row := HBoxContainer.new()
	row.position = Vector2(146, 3)
	row.add_theme_constant_override("separation", 2)
	screen.add_child(row)
	for side: int in _selection.hands:
		var race := String(_selection.sides[side].race)
		var button := Button.new()
		button.focus_mode = Control.FOCUS_NONE
		button.toggle_mode = true
		button.text = race.capitalize()
		button.icon = load("res://assets/ui/crest_%s.png" % race)
		button.add_theme_constant_override("icon_max_width", 24)
		button.add_theme_font_size_override("font_size", 15)
		for look_: String in ["font_color", "font_hover_color", "font_pressed_color", "font_hover_pressed_color"]:
			button.add_theme_color_override(look_, EntityView.color_of(side).lightened(0.55))
		button.tooltip_text = "Play this race. Clicking any of its units or buildings does the same."
		button.pressed.connect(func() -> void:
			_selection.take(side)
			_mark_race()
			look.emit(_selection.next_base()))
		row.add_child(button)
		_races[side] = button
	_mark_race()
	_selection.side_taken.connect(_on_side_taken.bind(screen))


func _mark_race() -> void:
	for side in _races:
		_races[side].set_pressed_no_signal(side == _selection.my_side)


func _on_side_taken(_side: int, screen: Control) -> void:
	_mark_race()
	_paint_console()
	var place := _skill.get_index()
	_skill.queue_free()
	_tip.hide()
	_make_skill(screen)
	screen.move_child(_skill, place)
	_building = false
	_shown = ""
	_refresh()


func use_skill() -> void:
	if _skill.disabled:
		say(_skill.get_meta("reason", ""))
		return
	close_build()
	if _race() == &"dwarf":
		order.emit(_selection.fortress_order())
		return
	var plant := _plant()
	wants_spot.emit(&"paratroop" if plant == &"" else PLANTS[plant], plant)


func _show_helps() -> void:
	_dummy.visible = _state.own.get("practice", false)
	_aliens.visible = _dummy.visible
	var names := {&"money": "Unlimited resources", &"build": "Instant building", &"train": "Instant training"}
	for what in _helps:
		_helps[what].visible = _dummy.visible
		_helps[what].text = "%s: %s" % [names[what], "on" if _state.own.get("helps", []).has(what) else "off"]


func toggle_menu() -> void:
	_screens.hide()
	_menu.visible = not _menu.visible


## Whether something is open that needs the mouse to be free. The battle goes on meanwhile, unless
## the player is alone and it is the menu.
func menu_open() -> bool:
	return _menu.visible or _ending.visible or _asking or _screens.visible


## Opens or closes the objectives, the scores or the help.
func toggle_screen(which: StringName) -> void:
	_menu.hide()
	_from_menu = false
	_screens.toggle(which)


## Returns false if none was open.
func close_screen() -> bool:
	var was := _screens.visible
	_screens.hide()
	return was


func _confirm_surrender() -> void:
	_asking = true
	var ask := ConfirmationDialog.new()
	ask.theme = Style.theme()
	var sandbox := not _selection.hands.is_empty()
	ask.dialog_text = "Leave the sandbox?" if sandbox else "Give up this match?"
	ask.confirmed.connect(func() -> void:
		if sandbox:
			leave.emit()
		else:
			order.emit({type = &"surrender"}))
	ask.visibility_changed.connect(func() -> void:
		if not ask.visible:
			_asking = false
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
	return Beacons.DEF if id == Beacons.ID else Defs.DEPOSITS.get(id, Defs.DEPOSITS[&"deposit"])
