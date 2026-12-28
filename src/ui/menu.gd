extends Control
## The first screen: host a match or join one.

## Shown once when returning here, such as after the host leaves.
static var notice := ""

var _name := LineEdit.new()
var _ip := LineEdit.new()
var _status := Label.new()
var _buttons: Array[Button] = []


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
	box.add_child(_label("Host's IP address"))
	_ip.text = "127.0.0.1"
	_ip.text_submitted.connect(func(_text: String) -> void: _on_join())
	box.add_child(_ip)
	box.add_child(_button("Join", _on_join))
	box.add_child(Style.note("To play over the internet, the host must forward UDP port 7777\n"
			+ "or everyone must use a virtual network such as ZeroTier."))
	_status.add_theme_color_override("font_color", Style.WARNING)
	_status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_status.text = notice
	notice = ""
	box.add_child(_status)
	_add_volumes()
	Session.failed.connect(_on_failed)
	Session.lobby_changed.connect(_on_lobby)


func _add_volumes() -> void:
	var panel := PanelContainer.new()
	panel.custom_minimum_size.x = 340
	panel.set_anchors_preset(PRESET_BOTTOM_RIGHT)
	panel.grow_horizontal = GROW_DIRECTION_BEGIN
	panel.grow_vertical = GROW_DIRECTION_BEGIN
	panel.offset_right = -16.0
	panel.offset_bottom = -16.0
	panel.add_child(VolumeSliders.new())
	add_child(panel)


func _on_host() -> void:
	var problem: String = Session.host(_name.text)
	if problem != "":
		_on_failed(problem)


func _on_join() -> void:
	var problem: String = Session.join(_ip.text, _name.text)
	if problem != "":
		_on_failed(problem)
		return
	_status.text = "Joining..."
	_set_enabled(false)


func _on_failed(message: String) -> void:
	_status.text = message
	_set_enabled(true)


func _on_lobby(_players: Array) -> void:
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
