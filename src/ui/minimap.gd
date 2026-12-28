class_name Minimap
extends Control
## The whole map in a square. Click or drag to move the camera.

var state: ClientState
var rig: CameraRig
var fog: Texture2D
var _wait := 0.0


func _ready() -> void:
	custom_minimum_size = Vector2(200, 200)
	size_flags_vertical = SIZE_SHRINK_END


func _process(delta: float) -> void:
	_wait -= delta
	if _wait <= 0.0:
		_wait = 0.1
		queue_redraw()


func _draw() -> void:
	var scale_ := size.x / state.map_size
	draw_rect(Rect2(Vector2.ZERO, size), Color.BLACK)
	draw_texture_rect(fog, Rect2(Vector2.ZERO, size), false, Color(0.3, 0.45, 0.3))
	for e: ClientState.Seen in state.entities.values():
		var dot := 3.0
		draw_rect(Rect2(e.pos * scale_ - Vector2.ONE * dot / 2, Vector2.ONE * dot), EntityView.color_of(e.side) if e.side >= 0 or e.def_id == &"deposit" else EntityView.ALIEN)
	var corners := PackedVector2Array()
	var view := get_viewport_rect().size
	for corner: Vector2 in [Vector2.ZERO, Vector2(view.x, 0), view, Vector2(0, view.y), Vector2.ZERO]:
		corners.append((rig.ground_at(corner) * scale_).clamp(Vector2.ZERO, size))
	draw_polyline(corners, Color.WHITE)


func _gui_input(event: InputEvent) -> void:
	var held: bool = event is InputEventMouseMotion and event.button_mask & MOUSE_BUTTON_MASK_LEFT
	if held or (event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT):
		rig.look_at_spot(event.position / size.x * state.map_size)
		accept_event()
