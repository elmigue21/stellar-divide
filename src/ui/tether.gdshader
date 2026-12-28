shader_type spatial;
render_mode unshaded, blend_add, shadows_disabled, depth_draw_never;
// The dwarves' line to their homeworld: a thread of light with charges running down it.
varying float along;

void vertex() {
	along = (VERTEX.y + 0.5) * length(MODEL_MATRIX[1].xyz);
}

void fragment() {
	float core = pow(abs(dot(NORMAL, VIEW)), 3.0);
	float charge = pow(0.5 + 0.5 * sin(along * 1.6 - TIME * 9.0), 14.0);
	ALBEDO = mix(vec3(0.15, 0.45, 1.0), vec3(1.0, 0.85, 0.5), charge) * core * (0.35 + 1.6 * charge);
}
