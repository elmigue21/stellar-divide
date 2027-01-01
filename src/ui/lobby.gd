extends Control
## Everyone in the lobby, with their race and team.

const RACE_NAMES := {&"human": "Humans", &"elf": "Elves", &"dwarf": "Dwarves", &"orc": "Orcs"}
const LEVEL_NAMES := {&"easy": "Easy", &"normal": "Normal", &"hard": "Hard"}

var _rows := GridContainer.new()
var _scroll := ScrollContainer.new()
var _start := Button.new()
## Only there when nobody else has joined.
var _sandbox := Button.new()
var _add := Button.new()
## Lets friends in from the internet, and shows the address to send them.
var _invite := Button.new()
var _copy := Button.new()
## For those who opened the port themselves.
var _list := Button.new()
var _reach := Label.new()
var _listing := Label.new()
var _online_problem := ""


func _ready() -> void:
	add_child(Style.backdrop())
	var center := CenterContainer.new()
	center.set_anchors_preset(PRESET_FULL_RECT)
	add_child(center)
	var panel := PanelContainer.new()
	panel.custom_minimum_size.x = 860
	center.add_child(panel)
	var box := VBoxContainer.new()
	panel.add_child(box)
	box.add_child(Style.heading("Lobby", 40))
	box.add_child(HSeparator.new())
	_rows.columns = 6
	# Any number can play, so a long list scrolls.
	_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_rows.size_flags_horizontal = SIZE_EXPAND_FILL
	_scroll.add_child(_rows)
	box.add_child(_scroll)
	box.add_child(HSeparator.new())
	if not Session.is_host():
		box.add_child(Style.note("Waiting for the host to start."))
	else:
		_add_invite(box)
	var buttons := HBoxContainer.new()
	box.add_child(buttons)
	var leave := Button.new()
	leave.text = "Leave"
	leave.pressed.connect(func() -> void:
		Session.leave()
		_go("res://src/ui/menu.tscn"))
	var exit := Button.new()
	exit.text = "Exit game"
	exit.pressed.connect(Session.exit_game)
	_add.text = "Add computer"
	_add.pressed.connect(Session.add_computer)
	_add.visible = Session.is_host()
	_start.text = "Start match"
	_start.pressed.connect(Session.start_match)
	_start.visible = Session.is_host()
	_sandbox.text = "Start sandbox"
	_sandbox.tooltip_text = "A base of every race, all yours to play against each other, with one of each building, unlimited resources, instant building and instant training"
	_sandbox.pressed.connect(Session.start_match.bind(true))
	for button: Button in [exit, leave, _add, _sandbox, _start]:
		button.size_flags_horizontal = SIZE_EXPAND_FILL
		buttons.add_child(button)
	Session.lobby_changed.connect(_show_players)
	Session.match_started.connect(func(_info: Dictionary) -> void: _go("res://src/ui/match.tscn"))
	Session.session_ended.connect(func(message: String) -> void:
		preload("res://src/ui/menu.gd").notice = message
		_go("res://src/ui/menu.tscn"))
	_show_players(Session.players)
	if Session.state != null:
		# The host started before this screen was up.
		_go("res://src/ui/match.tscn")


func _process(_delta: float) -> void:
	# The list can stop answering at any time.
	var problem: String = Session.online.problem
	if problem != _online_problem:
		_online_problem = problem
		_listing.text = "" if problem == "" else "Not in the online list: %s" % problem
		_listing.visible = problem != ""


func _add_invite(box: Control) -> void:
	var row := HBoxContainer.new()
	box.add_child(row)
	_invite.text = "Invite over the internet"
	_invite.tooltip_text = "Asks your router to let friends reach this game until you leave it"
	if Session.online.enabled():
		_invite.tooltip_text += ".\nEveryone who plays then sees it in their list, with your name and address"
	_invite.pressed.connect(func() -> void:
		_invite.disabled = true
		_reach.text = "Asking your router..."
		Session.opener.open(Session.port))
	row.add_child(_invite)
	_reach.size_flags_horizontal = SIZE_EXPAND_FILL
	_reach.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_reach.text = "Friends on your network see this game in their list."
	row.add_child(_reach)
	_copy.text = "Copy"
	_copy.visible = false
	row.add_child(_copy)
	_list.text = "List it anyway"
	_list.tooltip_text = "If you have forwarded the port yourself"
	_list.visible = false
	_list.pressed.connect(func() -> void:
		Session.list_online()
		_list.visible = false
		_reach.text = "Your game is in everyone's list.")
	row.add_child(_list)
	_listing.visible = false
	_listing.add_theme_color_override("font_color", Style.WARNING)
	box.add_child(_listing)
	Session.opener.finished.connect(show_reach)


## What came of asking the router: the address to send, or why there is none.
func show_reach(address: String, problem: String) -> void:
	_invite.disabled = address != ""
	_copy.visible = address != ""
	_list.visible = address == "" and Session.online.enabled()
	_reach.text = problem if address == "" else ("In everyone's list now. The address, if a friend needs it: %s" if Session.online.enabled() else "Send your friend this address: %s") % address
	if address != "":
		_copy.pressed.connect(func() -> void:
			DisplayServer.clipboard_set(address)
			_copy.text = "Copied")


func _show_players(players: Array) -> void:
	for child in _rows.get_children():
		child.queue_free()
	for heading: String in ["", "Player", "Race", "Team", "Level", ""]:
		_rows.add_child(Style.note(heading))
	_sandbox.visible = Session.is_host() and players.all(func(p: Dictionary) -> bool: return p.id < 0 or p.id == Session.HOST)
	_scroll.custom_minimum_size.y = minf(30.0 + 56.0 * players.size(), 310.0)
	for p: Dictionary in players:
		var is_me: bool = p.id == multiplayer.get_unique_id()
		var is_mine: bool = is_me or (p.id < 0 and Session.is_host())
		_rows.add_child(Style.picture(Style.crest(p.race), 48))
		var player := Label.new()
		player.size_flags_horizontal = SIZE_EXPAND_FILL
		if is_me:
			player.add_theme_color_override("font_color", Style.GOLD_BRIGHT)
		player.text = p.name + (" (you)" if is_me else "")
		_rows.add_child(player)
		var race := OptionButton.new()
		for id: StringName in Session.RACES:
			race.add_item(RACE_NAMES[id])
		race.selected = Session.RACES.find(p.race)
		race.disabled = not is_mine
		_rows.add_child(race)
		var team := OptionButton.new()
		for i in maxi(maxi(players.size(), 2), p.team + 1):
			team.add_item("Team %d" % (i + 1))
		team.selected = p.team
		team.disabled = not is_mine
		_rows.add_child(team)
		var send := func(_index: int) -> void:
			if is_me:
				Session.set_choice(Session.RACES[race.selected], team.selected)
			else:
				Session.set_computer_choice(p.id, Session.RACES[race.selected], team.selected)
		race.item_selected.connect(send)
		team.item_selected.connect(send)
		if p.id < 0:
			var level := OptionButton.new()
			for id: StringName in Computer.LEVELS:
				level.add_item(LEVEL_NAMES[id])
			level.selected = Computer.LEVELS.keys().find(p.level)
			level.disabled = not is_mine
			level.tooltip_text = "Every level plays by your rules. Easier ones think slower, keep a smaller army and attack later."
			level.item_selected.connect(func(index: int) -> void: Session.set_computer_level(p.id, Computer.LEVELS.keys()[index]))
			_rows.add_child(level)
		else:
			_rows.add_child(Control.new())
		if p.id < 0 and Session.is_host():
			var remove := Button.new()
			remove.text = "Remove"
			remove.pressed.connect(Session.remove_computer.bind(p.id))
			_rows.add_child(remove)
		else:
			_rows.add_child(Control.new())


func _go(scene: String) -> void:
	get_tree().change_scene_to_file.call_deferred(scene)
