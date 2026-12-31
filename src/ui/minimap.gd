class_name Minimap
extends Control
## The whole map in a square. Click or drag to move the camera.

var state: ClientState
var rig: CameraRig
var fog: Texture2D
var ground: Texture2D
var _wait := 0.0

## Shows the ground only as far as it has been explored.
const SHADER := "
shader_type canvas_item;
uniform sampler2D fog : filter_linear;
void fragment() {
	COLOR = vec4(texture(TEXTURE, UV).rgb * (0.06 + texture(fog, UV).r), 1.0);
}
"


func _ready() -> void:
	custom_minimum_size = Vector2(200, 200)
	size = custom_minimum_size
	var under := TextureRect.new()
	under.texture = ground
	under.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	under.set_anchors_preset(PRESET_FULL_RECT)
	under.mouse_filter = MOUSE_FILTER_IGNORE
	under.show_behind_parent = true
	var paint := ShaderMaterial.new()
	paint.shader = Shader.new()
	paint.shader.code = SHADER
	paint.set_shader_parameter("fog", fog)
	under.material = paint
	add_child(under)


func _process(delta: float) -> void:
	_wait -= delta
	if _wait <= 0.0:
		_wait = 0.1
		queue_redraw()


func _draw() -> void:
	var scale_ := size.x / state.map_size
	for e: ClientState.Seen in state.entities.values():
		draw_circle(e.pos * scale_, 3.4, Style.NIGHT, true, -1.0, true)
		draw_circle(e.pos * scale_, 2.4, _color(e), true, -1.0, true)
	var corners := PackedVector2Array()
	var view := get_viewport_rect().size
	for corner: Vector2 in [Vector2.ZERO, Vector2(view.x, 0), view, Vector2(0, view.y), Vector2.ZERO]:
		corners.append((rig.ground_at(corner) * scale_).clamp(Vector2.ZERO, size))
	draw_polyline(corners, Style.CYAN, 1.5, true)
	draw_rect(Rect2(Vector2.ZERO, size), Color(Style.GOLD, 0.7), false, 1.5)


func _color(e: ClientState.Seen) -> Color:
	if Defs.DEPOSITS.has(e.def_id) and Defs.DEPOSITS[e.def_id].holds == "core":
		return Style.CORE
	return EntityView.color_of(e.side) if e.side >= 0 or Defs.DEPOSITS.has(e.def_id) else EntityView.ALIEN


func _gui_input(event: InputEvent) -> void:
	var held: bool = event is InputEventMouseMotion and event.button_mask & MOUSE_BUTTON_MASK_LEFT
	if held or (event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT):
		rig.look_at_spot(event.position / size.x * state.map_size)
		accept_event()
