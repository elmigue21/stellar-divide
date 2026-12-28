class_name CameraRig
extends Node3D
## The angled camera over the battlefield. The rig sits on the ground point it looks at.

const PITCH := -55.0
const NEAREST := 14.0
const FARTHEST := 60.0
const EDGE := 6.0

var camera := Camera3D.new()
var map_size := 96.0
var edge_pan := true
var _distance := 34.0


func _ready() -> void:
	camera.rotation_degrees.x = PITCH
	camera.fov = 45.0
	camera.far = 400.0
	add_child(camera)
	_place()


func _process(delta: float) -> void:
	var push := Input.get_vector(&"ui_left", &"ui_right", &"ui_up", &"ui_down")
	var view := get_viewport()
	if edge_pan and get_window().has_focus():
		var mouse := view.get_mouse_position()
		var area := view.get_visible_rect().size
		if Rect2(Vector2.ZERO, area).has_point(mouse):
			push.x += float(mouse.x > area.x - EDGE) - float(mouse.x < EDGE)
			push.y += float(mouse.y > area.y - EDGE) - float(mouse.y < EDGE)
	if push != Vector2.ZERO:
		look_at_spot(Vector2(position.x, position.z) + push.limit_length() * _distance * 1.1 * delta)


func look_at_spot(spot: Vector2) -> void:
	position = Vector3(clampf(spot.x, 0, map_size), 0, clampf(spot.y, 0, map_size))


func zoom(steps: float) -> void:
	_distance = clampf(_distance * pow(1.12, steps), NEAREST, FARTHEST)
	_place()


## The point on the ground under a point on the screen.
func ground_at(screen: Vector2) -> Vector2:
	var from := camera.project_ray_origin(screen)
	var ray := camera.project_ray_normal(screen)
	var hit: Variant = Plane(Vector3.UP, 0).intersects_ray(from, ray)
	return Vector2(hit.x, hit.z) if hit != null else Vector2(position.x, position.z)


func _place() -> void:
	camera.position = camera.basis.z * _distance
