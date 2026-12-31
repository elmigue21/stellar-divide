class_name CameraRig
extends Node3D
## The angled camera over the battlefield. The rig sits on the ground point it looks at.

const PITCH := -55.0
const NEAREST := 14.0
const FARTHEST := 60.0
## How close to the edge of the window the mouse pushes the camera.
const EDGE := 14.0

var camera := Camera3D.new()
var map_size := 96.0
var edge_pan := true
## Keeps the mouse in the window during play, so it stops at the edge instead of slipping out.
var hold_mouse := true
var _distance := 34.0
## The ground the mouse has hold of, or INF.
var _held := Vector2.INF
var _spots: Dictionary[int, Vector2] = {}


func _ready() -> void:
	camera.rotation_degrees.x = PITCH
	camera.fov = 45.0
	camera.far = 400.0
	add_child(camera)
	_place()


func _process(delta: float) -> void:
	var push := Input.get_vector(&"ui_left", &"ui_right", &"ui_up", &"ui_down")
	var view := get_viewport()
	var steering := edge_pan and hold_mouse and get_window().has_focus()
	var mode := Input.MOUSE_MODE_CONFINED if steering else Input.MOUSE_MODE_VISIBLE
	if Input.mouse_mode != mode:
		Input.mouse_mode = mode
	if steering and _held == Vector2.INF:
		push += edge_push(view.get_mouse_position(), view.get_visible_rect().size)
	if push != Vector2.ZERO:
		look_at_spot(Vector2(position.x, position.z) + push.limit_length() * _distance * 1.1 * delta)


func _exit_tree() -> void:
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE


## Which way a mouse at the edge of the window pushes the camera.
static func edge_push(mouse: Vector2, area: Vector2) -> Vector2:
	if not Rect2(Vector2.ZERO, area).grow(1.0).has_point(mouse):
		return Vector2.ZERO
	return Vector2(float(mouse.x >= area.x - EDGE) - float(mouse.x < EDGE), float(mouse.y >= area.y - EDGE) - float(mouse.y < EDGE))


func look_at_spot(spot: Vector2) -> void:
	position = Vector3(clampf(spot.x, 0, map_size), 0, clampf(spot.y, 0, map_size))


## Takes hold of the ground under the mouse, to pull the map along until it is let go.
func grab(screen: Vector2) -> void:
	_held = ground_at(screen)


func drag_to(screen: Vector2) -> void:
	if _held != Vector2.INF:
		look_at_spot(Vector2(position.x, position.z) + _held - ground_at(screen))


func let_go() -> void:
	_held = Vector2.INF


func save_spot(number: int) -> void:
	_spots[number] = Vector2(position.x, position.z)


func recall_spot(number: int) -> void:
	if _spots.has(number):
		look_at_spot(_spots[number])


func zoom(steps: float) -> void:
	_distance = clampf(_distance * pow(1.12, steps), NEAREST, FARTHEST)
	_place()


## How far out the camera is, as a share of where it starts.
func zoom_share() -> float:
	return _distance / 34.0


## The point on the ground under a point on the screen.
func ground_at(screen: Vector2) -> Vector2:
	var from := camera.project_ray_origin(screen)
	var ray := camera.project_ray_normal(screen)
	var hit: Variant = Plane(Vector3.UP, 0).intersects_ray(from, ray)
	return Vector2(hit.x, hit.z) if hit != null else Vector2(position.x, position.z)


func _place() -> void:
	camera.position = camera.basis.z * _distance
