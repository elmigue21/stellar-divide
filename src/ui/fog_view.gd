class_name FogView
extends MeshInstance3D
## Darkens explored ground and blacks out unexplored ground, over the finished picture.

const SHADER := "
shader_type spatial;
render_mode unshaded, fog_disabled, depth_test_disabled, cull_disabled, shadows_disabled;
uniform sampler2D depth_map : hint_depth_texture, filter_nearest;
uniform sampler2D seen : filter_linear, repeat_disable;
uniform float map_size;

void vertex() {
	POSITION = vec4(VERTEX.xy, 1.0, 1.0);
}

void fragment() {
	float depth = texture(depth_map, SCREEN_UV).r;
	vec4 view = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, depth, 1.0);
	vec2 spot = (INV_VIEW_MATRIX * vec4(view.xyz / view.w, 1.0)).xz / map_size;
	bool on_map = spot.x > 0.0 && spot.y > 0.0 && spot.x < 1.0 && spot.y < 1.0;
	ALBEDO = vec3(0.0012, 0.0018, 0.006);
	// Averages the neighbourhood so the edge is a soft curve instead of steps.
	float light = 0.0;
	float total = 0.0;
	for (int x = -2; x <= 2; x++) {
		for (int y = -2; y <= 2; y++) {
			float weight = exp(-float(x * x + y * y) * 0.3);
			light += texture(seen, spot + vec2(float(x), float(y)) * 0.6 / vec2(textureSize(seen, 0))).r * weight;
			total += weight;
		}
	}
	ALPHA = on_map ? 1.0 - light / total : 1.0;
}
"

var texture: ImageTexture
var _state: ClientState
var _width: int


func _init(state: ClientState) -> void:
	_state = state
	_width = ceili(state.map_size / Vision.CELL)
	var quad := QuadMesh.new()
	quad.size = Vector2(2, 2)
	mesh = quad
	extra_cull_margin = 16384.0
	cast_shadow = SHADOW_CASTING_SETTING_OFF
	var paint := ShaderMaterial.new()
	paint.shader = Shader.new()
	paint.shader.code = SHADER
	paint.render_priority = 100
	paint.set_shader_parameter("map_size", float(_width) * Vision.CELL)
	material_override = paint
	texture = ImageTexture.create_from_image(_image())
	paint.set_shader_parameter("seen", texture)
	state.fog_changed.connect(func() -> void: texture.update(_image()))


## One pixel per fog cell: 0 unexplored, about half explored, full visible.
func _image() -> Image:
	var bytes := PackedByteArray()
	bytes.resize(_width * _width)
	if _state.sees_all:
		bytes.fill(255)
	elif _state.visible.size() == bytes.size():
		for i in bytes.size():
			bytes[i] = 255 if _state.visible[i] else _state.explored[i] * 110
	return Image.create_from_data(_width, _width, false, Image.FORMAT_L8, bytes)
