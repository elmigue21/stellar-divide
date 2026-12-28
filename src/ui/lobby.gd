extends Control
## Everyone in the lobby, with their race and team.

const RACE_NAMES := {&"human": "Humans", &"elf": "Elves", &"dwarf": "Dwarves", &"orc": "Orcs"}

var _rows := GridContainer.new()
var _start := Button.new()
var _add := Button.new()


func _ready() -> void:
	var center := CenterContainer.new()
	center.set_anchors_preset(PRESET_FULL_RECT)
	add_child(center)
	var box := VBoxContainer.new()
	center.add_child(box)
	var title := Label.new()
	title.text = "Lobby"
	box.add_child(title)
	_rows.columns = 4
	box.add_child(_rows)
	_add.text = "Add computer"
	_add.pressed.connect(Session.add_computer)
	_add.visible = Session.is_host()
	box.add_child(_add)
	_start.text = "Start match"
	_start.pressed.connect(Session.start_match)
	_start.visible = Session.is_host()
	box.add_child(_start)
	if not Session.is_host():
		var waiting := Label.new()
		waiting.text = "Waiting for the host to start."
		box.add_child(waiting)
	var leave := Button.new()
	leave.text = "Leave"
	leave.pressed.connect(func() -> void:
		Session.leave()
		_go("res://src/ui/menu.tscn"))
	box.add_child(leave)
	Session.lobby_changed.connect(_show_players)
	Session.match_started.connect(func(_info: Dictionary) -> void: _go("res://src/ui/match.tscn"))
	Session.session_ended.connect(func(message: String) -> void:
		preload("res://src/ui/menu.gd").notice = message
		_go("res://src/ui/menu.tscn"))
	_show_players(Session.players)
	if Session.state != null:
		# The host started before this screen was up.
		_go("res://src/ui/match.tscn")


func _show_players(players: Array) -> void:
	for child in _rows.get_children():
		child.queue_free()
	for heading: String in ["Player", "Race", "Team", ""]:
		var label := Label.new()
		label.text = heading
		_rows.add_child(label)
	for p: Dictionary in players:
		var is_me: bool = p.id == multiplayer.get_unique_id()
		var is_mine: bool = is_me or (p.id < 0 and Session.is_host())
		var player := Label.new()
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
		if p.id < 0 and Session.is_host():
			var remove := Button.new()
			remove.text = "Remove"
			remove.pressed.connect(Session.remove_computer.bind(p.id))
			_rows.add_child(remove)
		else:
			_rows.add_child(Control.new())


func _go(scene: String) -> void:
	get_tree().change_scene_to_file.call_deferred(scene)
