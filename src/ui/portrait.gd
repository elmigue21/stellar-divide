class_name Portrait
extends SubViewportContainer
## A live close-up of whatever is selected, turning slowly.

var _defs: Defs
var _view: SubViewport
var _camera := Camera3D.new()
var _model: EntityView
var _shown := ""
var _age := 0.0


func _init(defs: Defs) -> void:
	_defs = defs
	stretch = true
	mouse_filter = MOUSE_FILTER_IGNORE


func _ready() -> void:
	_view = SubViewport.new()
	_view.own_world_3d = true
	_view.transparent_bg = true
	_view.msaa_3d = Viewport.MSAA_4X
	add_child(_view)
	_camera.fov = 28.0
	_view.add_child(_camera)
	var lamp := DirectionalLight3D.new()
	lamp.rotation_degrees = Vector3(-35, 40, 0)
	lamp.light_color = Color("ffe9c8")
	lamp.light_energy = 1.4
	_view.add_child(lamp)
	var rim := DirectionalLight3D.new()
	rim.rotation_degrees = Vector3(-15, 200, 0)
	rim.light_color = Style.CYAN
	rim.light_energy = 0.8
	_view.add_child(rim)
	var air := WorldEnvironment.new()
	air.environment = Environment.new()
	air.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	air.environment.ambient_light_color = Color("9fb2e0")
	air.environment.ambient_light_energy = 0.5
	_view.add_child(air)


## An empty `def_id` clears it.
func show_one(def_id: StringName, side: int) -> void:
	var key := "%s %d" % [def_id, side]
	if key == _shown:
		return
	_shown = key
	if _model != null:
		_model.queue_free()
		_model = null
	visible = def_id != &""
	if not visible:
		return
	_model = EntityView.make(def_id, _defs, side)
	_view.add_child(_model)
	_age = 0.0
	var flies := _model.lift > 0.0
	var is_unit := not _defs.unit(def_id).is_empty() and not flies
	# Units are framed from the waist up, buildings and aircraft whole.
	var middle := _model.height * (0.68 if is_unit else 0.42) + _model.lift
	var room := maxf(_model.height * 0.42, _model.radius * 0.8) if is_unit else maxf(_model.height * 0.6, _model.radius * 1.25)
	var away := room / tan(deg_to_rad(_camera.fov / 2.0)) + _model.radius
	_camera.position = Vector3(0, middle, 0) + Vector3(0, 0.22 if is_unit else 0.55, 1).normalized() * away
	_camera.look_at_from_position(_camera.position, Vector3(0, middle, 0))


func _process(delta: float) -> void:
	if _model != null:
		_age += delta
		_model.animate(delta, 0.0)
		# Models face along +x; this turns them to the camera, swaying a little.
		_model.rotation.y = -PI / 2 + 0.45 + sin(_age * 0.7) * 0.35
