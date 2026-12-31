class_name Crackle
extends MeshInstance3D
## Electricity that runs over a weapon: a spark now and then at rest, and a storm of them in every blow.

## Seconds an arc keeps its shape before it leaps elsewhere.
const LEAP := 0.045
const REST := Vector2(0.15, 0.7)
const COLOR := Color("8fdcff")

## Both ends of the part it runs over, in the space it lives in.
var ends: Array[Vector3] = [Vector3.ZERO, Vector3.ZERO]
## How many arcs show right now.
var count := 0
var _wait := randf_range(REST.x, REST.y)
var _burn := 0.0
var _next := 0.0
static var _paint: StandardMaterial3D


func _init() -> void:
	mesh = ImmediateMesh.new()
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if _paint == null:
		_paint = StandardMaterial3D.new()
		_paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		_paint.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
		_paint.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		_paint.cull_mode = BaseMaterial3D.CULL_DISABLED
		_paint.vertex_color_use_as_albedo = true


func follow(delta: float, from: Vector3, to: Vector3, striking: bool, dead: bool) -> void:
	ends = [from, to]
	# The arcs are drawn along x and go wherever the weapon goes until they leap.
	var way := (to - from).normalized()
	transform = Transform3D(Basis(Quaternion(Vector3.RIGHT, way)) if way.x > -0.999 else Basis(Vector3.UP, PI), from)
	_wait -= delta
	_burn -= delta
	if _wait <= 0.0:
		_burn = randf_range(0.08, 0.2)
		_wait = _burn + randf_range(REST.x, REST.y)
	_next -= delta
	var lit := not dead and (striking or _burn > 0.0)
	if not lit:
		if count > 0:
			(mesh as ImmediateMesh).clear_surfaces()
		count = 0
		_next = 0.0
	elif _next <= 0.0 or striking:
		_next = LEAP
		_draw_arcs(randi_range(5, 7) if striking else randi_range(1, 2), 0.13 if striking else 0.075)


func _draw_arcs(many: int, reach: float) -> void:
	count = many
	var long := ends[0].distance_to(ends[1])
	var sheet := mesh as ImmediateMesh
	sheet.clear_surfaces()
	sheet.surface_begin(Mesh.PRIMITIVE_TRIANGLES, _paint)
	for n in many:
		# Out of the baton, round it in a jagged bow, and back in farther along.
		var a := randf_range(0.0, 0.55)
		var b := minf(1.0, a + randf_range(0.3, 0.6))
		var turn := randf() * TAU
		var swirl := randf_range(-1.6, 1.6)
		var before := Vector3.ZERO
		for k in 7:
			var u := k / 6.0
			var out := Vector3.UP.rotated(Vector3.RIGHT, turn + swirl * u + randf_range(-0.3, 0.3))
			var here := Vector3.RIGHT * long * lerpf(a, b, u) + out * (0.03 + reach * sin(PI * u) * randf_range(0.5, 1.0))
			if k > 0:
				_ribbon(sheet, before, here, 0.026, Color(COLOR, 0.45))
				_ribbon(sheet, before, here, 0.009, Color.WHITE)
			before = here
	sheet.surface_end()


## Two crossed strips, to be seen from every side.
func _ribbon(sheet: ImmediateMesh, a: Vector3, b: Vector3, wide: float, color: Color) -> void:
	var along := (b - a).normalized()
	var across := along.cross(Vector3.UP if absf(along.y) < 0.9 else Vector3.RIGHT).normalized() * wide * 0.5
	for off: Vector3 in [across, across.rotated(along, PI * 0.5)]:
		for p: Vector3 in [a - off, a + off, b + off, a - off, b + off, b - off]:
			sheet.surface_set_color(color)
			sheet.surface_add_vertex(p)
