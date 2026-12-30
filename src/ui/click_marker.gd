class_name ClickMarker
extends MeshInstance3D
## Shows for a moment where an order was given: a ring closing in with four arrowheads.

const MOVE := Color("5dff7e")
const ATTACK := Color("ff4a3d")
const WORK := Color("ffd65c")
const SECONDS := 0.6
const SHADER := "
shader_type spatial;
render_mode unshaded, depth_test_disabled, cull_disabled, shadows_disabled, fog_disabled;
uniform vec4 color : source_color;
uniform float age;
void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	float close = 1.0 - pow(1.0 - age, 3.0);
	float ring = smoothstep(0.055, 0.02, abs(r - mix(0.62, 0.26, close)));
	// Four arrowheads pointing at the middle, folded onto one.
	vec2 q = abs(p.x) > abs(p.y) ? vec2(abs(p.x), p.y) : vec2(abs(p.y), p.x);
	float tip = mix(0.62, 0.3, close);
	float along = (q.x - tip) / 0.3;
	float arrow = step(0.0, along) * step(along, 1.0) * smoothstep(0.03, 0.0, abs(q.y) - along * 0.17);
	float core = smoothstep(0.1, 0.0, r) * 0.9;
	ALBEDO = mix(color.rgb, vec3(1.0), 0.25 * core);
	ALPHA = clamp(ring * 0.9 + arrow + core, 0.0, 1.0) * (1.0 - smoothstep(0.55, 1.0, age));
}
"
static var _shader: Shader

var _age := 0.0
var _paint := ShaderMaterial.new()


static func make(pos: Vector2, color: Color, size: float) -> ClickMarker:
	if _shader == null:
		_shader = Shader.new()
		_shader.code = SHADER
	var marker := ClickMarker.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2.ONE * size
	marker.mesh = plane
	marker.position = Vector3(pos.x, 0.1, pos.y)
	marker.cast_shadow = SHADOW_CASTING_SETTING_OFF
	marker._paint.shader = _shader
	# Above the fog of war, so it also shows on dark ground.
	marker._paint.render_priority = 110
	marker._paint.set_shader_parameter("color", color)
	marker._paint.set_shader_parameter("age", 0.0)
	marker.material_override = marker._paint
	return marker


func _process(delta: float) -> void:
	_age += delta / SECONDS
	_paint.set_shader_parameter("age", _age)
	if _age >= 1.0:
		queue_free()
