class_name UnitTile
extends Button
## One selected unit in the group grid, or one job in a production queue.

const SIZE := 44.0

## Share of full health, or below 0 to leave the bar out.
var health := -1.0:
	set(value):
		if value != health:
			health = value
			queue_redraw()
var _tier := ""


func _init(def: Dictionary) -> void:
	focus_mode = FOCUS_NONE
	custom_minimum_size = Vector2.ONE * SIZE
	expand_icon = true
	icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
	icon = Style.icon_for(def)
	tooltip_text = def.name
	_tier = Style.tier_of(def)
	for state in ["normal", "hover", "pressed", "disabled"]:
		add_theme_stylebox_override(state, Style.framed("button" if state == "normal" else "button_" + state, 14, 6))


func _draw() -> void:
	if _tier != "":
		var face := get_theme_default_font()
		var at := Vector2(0, 15)
		draw_string_outline(face, at, _tier, HORIZONTAL_ALIGNMENT_RIGHT, size.x - 7.0, 12, 5, Style.NIGHT)
		draw_string(face, at, _tier, HORIZONTAL_ALIGNMENT_RIGHT, size.x - 7.0, 12, Style.CYAN)
	if health >= 0.0:
		var bar := Rect2(7, size.y - 9, size.x - 14, 4)
		draw_rect(bar.grow(1), Style.NIGHT)
		draw_rect(Rect2(bar.position, Vector2(bar.size.x * health, bar.size.y)), Style.health_color(health))
