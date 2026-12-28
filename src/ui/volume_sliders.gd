class_name VolumeSliders
extends GridContainer
## A slider for each volume. What the player sets is heard at once and kept.

const NAMES := {"Master": "Volume", "Effects": "Effects", "Music": "Music", "Voices": "Voices"}
## What is heard after moving a slider. Music speaks for itself.
const SAMPLES := {"Master": &"ui_click", "Effects": &"human_rifleman", "Voices": &"human_light_select"}


var _moved := false


func _init() -> void:
	columns = 2
	add_theme_constant_override("h_separation", 16)
	for bus in SoundMixer.SLIDERS:
		var label := Label.new()
		label.text = NAMES[bus]
		add_child(label)
		var slider := HSlider.new()
		slider.name = bus
		slider.focus_mode = Control.FOCUS_NONE
		slider.max_value = 1.0
		slider.step = 0.01
		slider.value = SoundMixer.share(bus)
		slider.custom_minimum_size = Vector2(170, 26)
		slider.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		slider.add_theme_stylebox_override("slider", _bar(Style.NIGHT))
		slider.add_theme_stylebox_override("grabber_area", _bar(Style.GOLD))
		slider.add_theme_stylebox_override("grabber_area_highlight", _bar(Style.GOLD_BRIGHT))
		slider.add_theme_icon_override("grabber", _knob(Style.GOLD))
		slider.add_theme_icon_override("grabber_highlight", _knob(Style.GOLD_BRIGHT))
		slider.value_changed.connect(func(value: float) -> void:
			_moved = true
			SoundMixer.set_share(bus, value))
		slider.drag_ended.connect(func(_changed: bool) -> void:
			SoundMixer.save()
			if SAMPLES.has(bus):
				Sound.play(SAMPLES[bus]))
		add_child(slider)


## The wheel and clicks change it without a drag, so it is also saved when it goes away.
func _exit_tree() -> void:
	if _moved:
		SoundMixer.save()


static func _bar(color: Color) -> StyleBoxFlat:
	var box := StyleBoxFlat.new()
	box.bg_color = color
	box.border_color = Color(Style.GOLD, 0.35)
	box.set_border_width_all(1)
	box.set_corner_radius_all(3)
	box.set_content_margin_all(3)
	return box


static func _knob(color: Color) -> Texture2D:
	var look := GradientTexture2D.new()
	look.width = 18
	look.height = 18
	look.fill = GradientTexture2D.FILL_RADIAL
	look.fill_from = Vector2(0.5, 0.5)
	look.fill_to = Vector2(1.0, 0.5)
	look.gradient = Gradient.new()
	look.gradient.offsets = PackedFloat32Array([0.0, 0.62, 0.74, 0.9, 1.0])
	look.gradient.colors = PackedColorArray([color.lightened(0.2), color, color.darkened(0.55), color.darkened(0.55), Color(color.darkened(0.55), 0.0)])
	return look
