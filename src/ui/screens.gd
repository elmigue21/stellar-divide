class_name Screens
extends CenterContainer
## The objectives, the scoreboard and the list of shortcuts, shown one at a time over the battle.

const TITLES := {&"goals": "Objectives", &"scores": "Scoreboard", &"help": "Shortcuts"}
const TALLY := {trained = "Trained", lost = "Lost", felled = "Felled", built = "Built", razed = "Razed", mined = "Minerals"}

var _selection: Selection
var _shown: StringName = &""
var _title := Style.heading("", 30)
var _body := VBoxContainer.new()


func _init(selection: Selection) -> void:
	_selection = selection
	set_anchors_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_IGNORE
	var panel := PanelContainer.new()
	add_child(panel)
	var box := VBoxContainer.new()
	panel.add_child(box)
	box.add_child(_title)
	box.add_child(_body)
	var close := Button.new()
	close.text = "Close (Esc)"
	close.focus_mode = FOCUS_NONE
	close.size_flags_horizontal = SIZE_SHRINK_CENTER
	close.pressed.connect(hide)
	box.add_child(close)
	hide()
	selection.state.own_changed.connect(func() -> void:
		if visible and _shown == &"scores":
			_fill())


## Shows a screen, or hides it if it is already the one on show.
func toggle(which: StringName) -> void:
	visible = not (visible and _shown == which)
	_shown = which
	if visible:
		_title.text = TITLES[which]
		_fill()


func _fill() -> void:
	for child in _body.get_children():
		_body.remove_child(child)
		child.queue_free()
	match _shown:
		&"goals":
			_show_goals()
		&"scores":
			_show_scores()
		&"help":
			_show_help()


func _show_goals() -> void:
	var rivals := _selection.sides.filter(func(side: Dictionary) -> bool: return side.team != _my_team())
	var lines: Array[String] = ["Destroy every finished building of every enemy. The last team standing wins."]
	if rivals.is_empty():
		lines = ["There is nobody to beat here: this match goes on until you leave."]
	lines.append("You are out when your own last finished building falls.")
	lines.append("Whoever has no town hall for %d minutes is revealed to everyone." % int(Victory.REVEAL_SECONDS / 60.0))
	for line in lines:
		var label := _text(line, Style.TEXT, 17)
		label.custom_minimum_size.x = 520
		label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		_body.add_child(label)
	for i in _selection.sides.size():
		if _selection.sides[i].team != _my_team():
			var out: bool = _selection.state.defeated.has(i)
			_body.add_child(_text("%s: %s" % [_selection.sides[i].name, "out" if out else "still standing"], Style.MUTED if out else Style.WARNING, 17))


func _show_scores() -> void:
	var table := GridContainer.new()
	table.columns = 3 + TALLY.size()
	table.add_theme_constant_override("h_separation", 22)
	_body.add_child(table)
	for title: String in ["Player", "Race", "Team"] + TALLY.values():
		table.add_child(_text(title, Style.MUTED, 14))
	var scores: Array = _selection.state.own.get("scores", [])
	for i in _selection.sides.size():
		var side: Dictionary = _selection.sides[i]
		var out: bool = _selection.state.defeated.has(i)
		var name_ := String(side.name) + (" (you)" if i == _selection.my_side else "") + (" - out" if out else "")
		table.add_child(_text(name_, Style.MUTED if out else EntityView.color_of(i), 17))
		table.add_child(_text(String(side.race).capitalize(), Style.TEXT, 17))
		table.add_child(_text(str(side.team + 1), Style.TEXT, 17))
		var score: Dictionary = scores[i] if i < scores.size() else {}
		for what in TALLY:
			table.add_child(_text(str(int(score[what])) if score.has(what) else "?", Style.TEXT, 17))
	if scores.any(func(score: Dictionary) -> bool: return score.is_empty()):
		_body.add_child(Style.note("Enemy numbers are shown when the match is over."))


func _show_help() -> void:
	var columns := HBoxContainer.new()
	columns.add_theme_constant_override("separation", 30)
	_body.add_child(columns)
	for pair: Array in [[0, 4], [1], [2], [3]]:
		var column := VBoxContainer.new()
		column.add_theme_constant_override("separation", 3)
		columns.add_child(column)
		for index: int in pair:
			column.add_child(_text(Shortcuts.HELP[index][0], Style.GOLD_BRIGHT, 17))
			for line: Array in Shortcuts.HELP[index][1]:
				column.add_child(_text(line[0], Style.CYAN, 14))
				column.add_child(_text("   " + line[1], Style.TEXT, 14))


func _my_team() -> int:
	return _selection.sides[_selection.my_side].team


static func _text(text: String, color: Color, size_: int) -> Label:
	var label := Label.new()
	label.text = text
	label.add_theme_color_override("font_color", color)
	label.add_theme_font_size_override("font_size", size_)
	return label
