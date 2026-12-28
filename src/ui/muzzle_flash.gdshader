shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, shadows_disabled, fog_disabled;
// A ragged star of light that always faces the camera.
void vertex() {
	float size = length(MODEL_MATRIX[0].xyz);
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(INV_VIEW_MATRIX[0] * size, INV_VIEW_MATRIX[1] * size, INV_VIEW_MATRIX[2] * size, MODEL_MATRIX[3]);
}
void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	float a = atan(p.y, p.x) + NODE_POSITION_WORLD.x * 7.0;
	float star = 0.55 + 0.3 * abs(cos(a * 2.5)) + 0.15 * abs(sin(a * 4.0 + 1.0));
	float heat = clamp(1.0 - r / star, 0.0, 1.0);
	ALBEDO = mix(vec3(1.0, 0.35, 0.05), vec3(1.0, 0.95, 0.75), smoothstep(0.2, 0.75, heat)) * heat * 2.2;
}
