shader_type spatial;
// A living root: it winds along the ground, thins out at its tip and creeps forward as it grows.
// Drawn on a tube one unit long, stretched to size. Y runs along it, X sideways and Z up.

uniform float winding = 1.0;
// How much of it has come in so far, from 0 to 1.
instance uniform float grown = 1.0;
varying float along;
varying float around;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

void vertex() {
	float size = length(MODEL_MATRIX[1].xyz);
	float thick = length(MODEL_MATRIX[0].xyz);
	// From where it starts, so that it keeps its shape as it gets longer.
	vec3 start = MODEL_MATRIX[3].xyz - MODEL_MATRIX[1].xyz * 0.5;
	float phase = start.x * 0.7 + start.z * 1.3;
	float y = VERTEX.y + 0.5;
	along = y * size * grown;
	around = atan(VERTEX.z, VERTEX.x);
	float left = size * grown * (1.0 - y);
	// Knots and a tapering tip.
	VERTEX.xz *= (0.12 + 0.88 * smoothstep(0.0, 2.6, left)) * (0.8 + 0.4 * noise(vec2(along * 1.3, phase)));
	VERTEX.xz *= 1.0 + 0.16 * sin(around * 3.0 + along * 2.4);
	float free = smoothstep(0.0, 2.5, along) * smoothstep(0.0, 2.5, size - along);
	VERTEX.x += (sin(along * 0.6 + phase) * 0.55 + sin(along * 1.7 + phase * 2.0) * 0.17) * free * winding / thick;
	VERTEX.x += sin(TIME * 1.3 + along * 0.8) * 0.03 / thick;
	VERTEX.z += sin(along * 0.9 + phase) * 0.12 * free * winding / thick;
	VERTEX.y = y * grown - 0.5;
}

void fragment() {
	float strands = sin(around * 3.0 + along * 2.4);
	float grain = noise(vec2(around * 5.0 + along * 1.5, along * 7.0)) * 0.6 + noise(vec2(around * 13.0, along * 17.0)) * 0.4;
	vec3 bark = mix(vec3(0.05, 0.03, 0.015), vec3(0.2, 0.13, 0.06), grain * (0.6 + 0.4 * strands));
	float mossy = smoothstep(0.42, 0.7, noise(vec2(along * 1.1, around * 1.2 + 4.0)) * 0.7 + grain * 0.35 + NORMAL.y * 0.05);
	ALBEDO = mix(bark, mix(vec3(0.05, 0.13, 0.03), vec3(0.17, 0.32, 0.07), grain), mossy);
	ROUGHNESS = 0.9;
	// Sap pulses towards the tip through the grooves.
	float groove = smoothstep(-0.75, -1.0, strands);
	EMISSION = vec3(0.12, 0.75, 0.32) * groove * (0.25 + 1.1 * pow(0.5 + 0.5 * sin(along * 1.2 - TIME * 3.5), 6.0));
}
