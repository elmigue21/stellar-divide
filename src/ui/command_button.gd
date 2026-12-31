class_name CommandButton
extends Button
## A square icon button with its price below and its step (I, II, III) in the corner.

## The full wording, shown when the mouse is over it.
var label := ""
## The key that does the same, shown in the corner.
var key := ""
## What it does, for the box above the card.
var about := ""
## Seconds until it can be used again, written large across it.
var wait := 0:
	set(value):
		if value != wait:
			wait = value
			queue_redraw()
var _cost := 0
var _core := 0
var _tier := ""


func _init() -> void:
	focus_mode = FOCUS_NONE
	custom_minimum_size = Vector2.ONE * Hud.BUTTON
	expand_icon = true
	icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
	for state in ["normal", "hover", "pressed", "disabled"]:
		add_theme_stylebox_override(state, Style.framed("button" if state == "normal" else "button_" + state, 14, 9))


func set_up(label_: String, picture: Texture2D, cost := 0, tier := "", core := 0) -> void:
	label = label_
	icon = picture
	_cost = cost
	_core = core
	_tier = tier


func _draw() -> void:
	var face := get_theme_default_font()
	var shade := Style.MUTED if disabled else Style.GOLD_BRIGHT
	if _cost > 0:
		_write(face, str(_cost), size.y - 6.0, shade)
	if _core > 0:
		var at := Vector2(9, size.y - 6.0)
		draw_string_outline(face, at, str(_core), HORIZONTAL_ALIGNMENT_LEFT, -1, 13, 6, Style.NIGHT)
		draw_string(face, at, str(_core), HORIZONTAL_ALIGNMENT_LEFT, -1, 13, Style.MUTED if disabled else Style.CORE)
	if key != "":
		draw_string_outline(face, Vector2(9, 19), key, HORIZONTAL_ALIGNMENT_LEFT, -1, 13, 6, Style.NIGHT)
		draw_string(face, Vector2(9, 19), key, HORIZONTAL_ALIGNMENT_LEFT, -1, 13, shade)
	if wait > 0:
		draw_string_outline(face, Vector2(0, size.y * 0.5 + 10.0), str(wait), HORIZONTAL_ALIGNMENT_CENTER, size.x, 28, 8, Style.NIGHT)
		draw_string(face, Vector2(0, size.y * 0.5 + 10.0), str(wait), HORIZONTAL_ALIGNMENT_CENTER, size.x, 28, Style.CYAN)
	if _tier != "":
		_write(face, _tier, 19.0, Style.MUTED if disabled else Style.CYAN)


func _write(face: Font, text: String, y: float, color: Color) -> void:
	var at := Vector2(0, y)
	draw_string_outline(face, at, text, HORIZONTAL_ALIGNMENT_RIGHT, size.x - 9.0, 13, 6, Style.NIGHT)
	draw_string(face, at, text, HORIZONTAL_ALIGNMENT_RIGHT, size.x - 9.0, 13, color)
