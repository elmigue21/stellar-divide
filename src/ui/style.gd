class_name Style
extends RefCounted
## The look of every screen: midnight panels, aged gold and cyan energy. Pictures come from tools/ui_art.py.

const GOLD := Color("e9c98a")
const GOLD_BRIGHT := Color("ffe9b0")
const TEXT := Color("dbe4f5")
const MUTED := Color("8d9bb8")
const CYAN := Color("60dcff")
## Corepower, everywhere.
const CORE := Color("d58bff")
const WARNING := Color("ffb27a")
const NIGHT := Color("060914")
static var _pointer := ""

const TIERS := {"1": "I", "2": "II", "3": "III"}


static func theme() -> Theme:
	var look := Theme.new()
	look.default_font = font(500)
	look.default_font_size = 17
	look.set_color("font_color", "Label", TEXT)
	look.set_stylebox("panel", "PanelContainer", framed("panel", 34, 26, 36))
	look.set_stylebox("panel", "TooltipPanel", framed("inset", 12, 10))
	look.set_stylebox("panel", "PopupMenu", framed("inset", 12, 8))
	look.set_stylebox("hover", "PopupMenu", framed("button_hover", 14, 4))
	look.set_color("font_color", "PopupMenu", TEXT)
	look.set_color("font_hover_color", "PopupMenu", GOLD_BRIGHT)
	look.set_constant("v_separation", "PopupMenu", 8)
	for kind in ["Button", "OptionButton"]:
		look.set_stylebox("normal", kind, framed("button", 14, 8, 16))
		look.set_stylebox("hover", kind, framed("button_hover", 14, 8, 16))
		look.set_stylebox("pressed", kind, framed("button_pressed", 14, 8, 16))
		look.set_stylebox("disabled", kind, framed("button_disabled", 14, 8, 16))
		look.set_stylebox("focus", kind, StyleBoxEmpty.new())
		look.set_color("font_color", kind, GOLD)
		look.set_color("font_hover_color", kind, GOLD_BRIGHT)
		look.set_color("font_pressed_color", kind, Color.WHITE)
		look.set_color("font_focus_color", kind, GOLD)
		look.set_color("font_disabled_color", kind, MUTED)
		look.set_color("icon_disabled_color", kind, Color(0.42, 0.45, 0.55, 0.75))
	look.set_stylebox("normal", "LineEdit", framed("inset", 12, 8, 12))
	look.set_stylebox("focus", "LineEdit", framed("button_pressed", 14, 8, 12))
	look.set_color("font_color", "LineEdit", TEXT)
	look.set_color("caret_color", "LineEdit", CYAN)
	look.set_stylebox("background", "ProgressBar", _flat(NIGHT, 3))
	look.set_stylebox("fill", "ProgressBar", _flat(Color("4fc98a"), 3))
	var line := StyleBoxLine.new()
	line.color = Color(GOLD, 0.35)
	look.set_stylebox("separator", "HSeparator", line)
	look.set_constant("separation", "HSeparator", 14)
	look.set_constant("separation", "VBoxContainer", 8)
	look.set_constant("separation", "HBoxContainer", 10)
	look.set_constant("h_separation", "GridContainer", 12)
	look.set_constant("v_separation", "GridContainer", 8)
	look.set_stylebox("panel", "AcceptDialog", framed("inset", 12, 16))
	for state in ["embedded_border", "embedded_unfocused_border"]:
		var border := framed("panel", 34, 12)
		border.set_expand_margin_all(14)
		border.expand_margin_top = 44
		look.set_stylebox(state, "Window", border)
	look.set_color("title_color", "Window", GOLD)
	return look


static func font(weight: int) -> SystemFont:
	var face := SystemFont.new()
	face.font_names = ["Palatino Linotype", "Palatino", "Book Antiqua", "URW Palladio L", "Georgia", "serif"]
	face.font_weight = weight
	return face


static func framed(picture: String, corner: float, padding: float, side_padding := -1.0) -> StyleBoxTexture:
	var box := StyleBoxTexture.new()
	box.texture = load("res://assets/ui/%s.png" % picture)
	box.set_texture_margin_all(corner)
	box.set_content_margin_all(padding)
	if side_padding >= 0.0:
		box.content_margin_left = side_padding
		box.content_margin_right = side_padding
	return box


static func _flat(color: Color, radius: int) -> StyleBoxFlat:
	var box := StyleBoxFlat.new()
	box.bg_color = color
	box.set_corner_radius_all(radius)
	return box


static func heading(text: String, size: int) -> Label:
	var label := Label.new()
	label.text = text
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.add_theme_font_override("font", font(700))
	label.add_theme_font_size_override("font_size", size)
	label.add_theme_color_override("font_color", GOLD_BRIGHT)
	label.add_theme_color_override("font_outline_color", Color("2a1a0a"))
	label.add_theme_constant_override("outline_size", maxi(size / 7, 3))
	label.add_theme_color_override("font_shadow_color", Color(0.1, 0.55, 0.85, 0.55))
	label.add_theme_constant_override("shadow_offset_x", 0)
	label.add_theme_constant_override("shadow_offset_y", 2)
	label.add_theme_constant_override("shadow_outline_size", size / 3)
	return label


static func note(text: String) -> Label:
	var label := Label.new()
	label.text = text
	label.add_theme_color_override("font_color", MUTED)
	label.add_theme_font_size_override("font_size", 14)
	return label


static func picture(texture: Texture2D, size: float) -> TextureRect:
	var rect := TextureRect.new()
	rect.texture = texture
	rect.custom_minimum_size = Vector2.ONE * size
	rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	rect.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	rect.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return rect


## The painting behind the menu and lobby, always filling the window.
static func backdrop() -> TextureRect:
	var rect := picture(load("res://assets/ui/backdrop.jpg"), 0)
	rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	rect.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	return rect


static func health_color(share: float) -> Color:
	return Color("e5484d").lerp(Color("5fd68b"), share)


## Shows one of the game's own mouse pointers: arrow, attack, target or gather.
static func point(kind: String) -> void:
	if kind == _pointer or DisplayServer.get_name() == "headless":
		return
	_pointer = kind
	Input.set_custom_mouse_cursor(load("res://assets/ui/cursor_%s.png" % kind), Input.CURSOR_ARROW,
			Vector2(3, 3) if kind == "arrow" else Vector2(22, 22))


## A price in words short enough for a heading: Ore alone, or Ore and Corepower.
static func price(def: Dictionary) -> String:
	return "%d + %d" % [def.cost, def.core] if def.get("core", 0) > 0 else str(int(def.cost))


static func icon(name: String) -> Texture2D:
	var path := "res://assets/ui/icon_%s.png" % name
	return load(path) if ResourceLoader.exists(path) else load("res://assets/ui/icon_upgrade.png")


static func crest(race: StringName) -> Texture2D:
	return load("res://assets/ui/crest_%s.png" % race)


## The icon for anything that can be built, trained or researched.
static func icon_for(def: Dictionary) -> Texture2D:
	var role: String = def.get("role", "")
	if role == "":
		if def.has("holds"):
			return icon("ore" if def.holds == "resource" else "corepower")
		return icon("heavy" if "armo" in def.name.to_lower() else "upgrade" if not "weapon" in def.name.to_lower() else "attack")
	# Vehicles have a number for what they do, not for a step up.
	return icon(role if role.begins_with("vehicle") else role.rstrip("_0123456789"))


## I, II or III for units and upgrades that come in steps.
static func tier_of(def: Dictionary) -> String:
	var role: String = def.get("role", "")
	if role.begins_with("vehicle"):
		return ""
	if role != "":
		return TIERS.get(role.right(1), "")
	var last: String = def.name.get_slice(" ", def.name.get_slice_count(" ") - 1)
	return last if last in TIERS.values() else ""
