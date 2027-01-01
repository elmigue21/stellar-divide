extends Control
## The first screen: host a match or join one.

## Shown once when returning here, such as after the host leaves.
static var notice := ""

var _name := LineEdit.new()
var _ip := LineEdit.new()
var _status := Label.new()
var _buttons: Array[Button] = []
## Open games nearby, and hosts joined before.
var _nearby := VBoxContainer.new()
var _shown := ""
var _recent := RecentGames.new()
var _joining := ""


func _ready() -> void:
	add_child(Style.backdrop())
	var center := CenterContainer.new()
	center.set_anchors_preset(PRESET_FULL_RECT)
	add_child(center)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 22)
	center.add_child(column)
	column.add_child(Style.heading("STELLAR DIVIDE", 76))
	var panel := PanelContainer.new()
	panel.size_flags_horizontal = SIZE_SHRINK_CENTER
	panel.custom_minimum_size.x = 460
	column.add_child(panel)
	var box := VBoxContainer.new()
	panel.add_child(box)
	box.add_child(_label("Your name"))
	_name.text = "Player"
	_name.max_length = 24
	box.add_child(_name)
	box.add_child(_button("Host a match", _on_host))
	box.add_child(HSeparator.new())
	box.add_child(_label("Open games"))
	box.add_child(_nearby)
	var before := _recent.list()
	if not before.is_empty():
		box.add_child(_label("Played before"))
		for game: Dictionary in before:
			var again := _button("%s  (%s)" % [game.name, game.ip], _join.bind(game.ip, Session.port))
			again.tooltip_text = "Join them again, if they are hosting"
			box.add_child(again)
	box.add_child(HSeparator.new())
	box.add_child(_label("Or type the host's address"))
	_ip.placeholder_text = "Such as 203.0.113.9"
	_ip.text_submitted.connect(func(_text: String) -> void: _on_join())
	box.add_child(_ip)
	box.add_child(_button("Join", _on_join))
	box.add_child(Style.note("Over the internet, the host presses \"Invite over the internet\"\n"
			+ ("in the lobby, and the game shows up in this list." if Session.online.enabled()
			else "in the lobby and sends you the address it shows.")))
	_status.add_theme_color_override("font_color", Style.WARNING)
	_status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_status.text = notice
	notice = ""
	box.add_child(_status)
	box.add_child(HSeparator.new())
	var exit := Button.new()
	exit.text = "Exit game"
	exit.pressed.connect(Session.exit_game)
	box.add_child(exit)
	_add_volumes()
	Session.failed.connect(_on_failed)
	Session.lobby_changed.connect(_on_lobby)
	Session.search()
	Session.opener.clean_up()
	_show_nearby()


func _add_volumes() -> void:
	var panel := PanelContainer.new()
	panel.custom_minimum_size.x = 340
	panel.set_anchors_preset(PRESET_BOTTOM_RIGHT)
	panel.grow_horizontal = GROW_DIRECTION_BEGIN
	panel.grow_vertical = GROW_DIRECTION_BEGIN
	panel.offset_right = -16.0
	panel.offset_bottom = -16.0
	var box := VBoxContainer.new()
	box.add_child(FullScreen.button())
	box.add_child(VolumeSliders.new())
	panel.add_child(box)
	add_child(panel)


func _process(_delta: float) -> void:
	_show_nearby()


func _show_nearby() -> void:
	var games: Array = Session.open_games()
	var now := str(games.map(func(g: Dictionary) -> Array: return [g.id, g.name, g.players, g.started]))
	if now == _shown:
		return
	_shown = now
	for child in _nearby.get_children():
		if child is Button:
			_buttons.erase(child)
		child.queue_free()
	if games.is_empty():
		_nearby.add_child(Style.note("Looking for open games..." if Session.online.enabled() else "Looking... Games on your Wi-Fi or virtual network show up here."))
	for game: Dictionary in games:
		var row := _button("%s's game  (%d %s%s)" % [game.name, game.players, "player" if game.players == 1 else "players", ", online" if game.has("online") else ""],
				_join.bind(game.ip, game.port))
		row.disabled = _joining != ""
		if game.started or game.version != Session.version:
			_buttons.erase(row)
			row.disabled = true
			row.tooltip_text = "Already started" if game.started else "They have version %s, you have %s" % [game.version, Session.version]
		_nearby.add_child(row)


func _on_host() -> void:
	var problem: String = Session.host(_name.text)
	if problem != "":
		_on_failed(problem)


func _on_join() -> void:
	_join(_ip.text, Session.port)


func _join(ip: String, port: int) -> void:
	var problem: String = Session.join(ip, _name.text, port)
	if problem != "":
		_on_failed(problem)
		return
	_joining = ip.strip_edges()
	_status.text = "Joining..."
	_set_enabled(false)


func _on_failed(message: String) -> void:
	_joining = ""
	_status.text = message
	_set_enabled(true)
	Session.search()


func _on_lobby(players: Array) -> void:
	if _joining != "" and _joining != "127.0.0.1":
		_recent.add(_joining, players[0].name)
	get_tree().change_scene_to_file.call_deferred("res://src/ui/lobby.tscn")


func _set_enabled(enabled: bool) -> void:
	for button in _buttons:
		button.disabled = not enabled


func _label(text: String) -> Label:
	var label := Label.new()
	label.text = text
	return label


func _button(text: String, action: Callable) -> Button:
	var button := Button.new()
	button.text = text
	button.pressed.connect(action)
	_buttons.append(button)
	return button
