shader_type spatial;
// A braided rope, drawn on a tube one unit long and stretched to size. Y runs along it, X sideways and Z up.

// How far its middle hangs down, in metres.
instance uniform float sag = 0.0;
varying float along;
varying float around;

void vertex() {
	float thick = length(MODEL_MATRIX[2].xyz);
	float y = VERTEX.y + 0.5;
	along = y * length(MODEL_MATRIX[1].xyz);
	around = atan(VERTEX.z, VERTEX.x);
	VERTEX.z -= sag * 4.0 * y * (1.0 - y) / thick;
}

void fragment() {
	// Two sets of strands wound against each other.
	float twist = 0.5 + 0.5 * sin(around * 2.0 + along * 46.0);
	float cross_twist = 0.5 + 0.5 * sin(around * 2.0 - along * 46.0);
	float strand = max(twist, cross_twist);
	float fibre = fract(sin(dot(floor(vec2(around * 9.0, along * 90.0)), vec2(12.9898, 78.233))) * 43758.5453);
	ALBEDO = mix(vec3(0.1, 0.055, 0.02), vec3(0.5, 0.34, 0.16), smoothstep(0.35, 0.95, strand)) * (0.8 + 0.35 * fibre);
	ROUGHNESS = 0.95;
}
