shader_type spatial;
render_mode unshaded, blend_premul_alpha, cull_disabled, shadows_disabled, fog_disabled, depth_draw_never, skip_vertex_transform;
// A jet of flame out of a round mouth: as wide and as round as the mouth at its foot, then split into tongues that
// thin out and turn to smoke.

// How wide the mouth is from its middle, and how high the flames climb, in metres.
instance uniform vec2 size = vec2(0.1, 1.0);
instance uniform float seed = 0.0;
// Which way the mouth points, in the world.
instance uniform vec3 axis = vec3(0.0, 1.0, 0.0);
// How far the tips are blown aside, and how strongly it burns.
instance uniform vec4 drift = vec4(0.0, 0.0, 0.0, 1.0);

// Across in mouths, and up in metres from the middle of the mouth.
varying vec2 at;
// How deep the round mouth looks from here.
varying float dip;

const float ROOM = 2.2;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

float cloud(vec2 p) {
	return noise(p) * 0.6 + noise(p * 2.3 + 7.0) * 0.3 + noise(p * 5.1 + 3.0) * 0.1;
}

void vertex() {
	vec3 mouth = MODEL_MATRIX[3].xyz;
	vec3 eye = normalize(CAMERA_POSITION_WORLD - mouth);
	vec3 across = normalize(cross(axis, eye));
	float facing = abs(dot(axis, eye));
	dip = min(size.x * facing / sqrt(max(1.0 - facing * facing, 0.05)), size.x * 2.5);
	float high = size.y * drift.w;
	at = vec2((UV.x - 0.5) * 2.0 * ROOM, mix(-dip, high, 1.0 - UV.y));
	float up = clamp(at.y / size.y, 0.0, 1.0);
	vec3 world = mouth + across * at.x * size.x + axis * at.y + drift.xyz * up * up;
	// Just in front of the pipe's far lip.
	world += eye * size.x;
	VERTEX = (VIEW_MATRIX * vec4(world, 1.0)).xyz;
	NORMAL = vec3(0.0, 0.0, 1.0);
}

void fragment() {
	float up = at.y / (size.y * max(drift.w, 0.01));
	float above = max(up, 0.0);
	float t = TIME;
	// The higher up, the more it sways. It swells a little as it leaves the mouth and narrows from there.
	float x = at.x + (noise(vec2(above * 2.2 - t * 2.6, seed)) - 0.5) * 1.5 * above;
	x /= mix(1.0, 1.35, smoothstep(0.0, 0.2, above)) * (1.0 - 0.45 * above);
	float side = smoothstep(1.0, 0.8, abs(x));
	// The foot follows the near lip of the mouth.
	float lip = -dip * sqrt(max(1.0 - at.x * at.x, 0.0));
	float foot = smoothstep(0.0, size.x * 0.25, at.y - lip) * mix(smoothstep(1.02, 0.96, abs(at.x)), 1.0, smoothstep(0.0, 0.06, above));
	// Tongues: columns that leap up and drop back, each in its own time.
	float leap = 0.5 + 0.40 * noise(vec2(x * 1.6 + seed, t * 2.3)) + 0.16 * noise(vec2(x * 3.6 + seed * 2.0, t * 5.0));
	leap *= 1.0 - x * x * 0.6;
	float lick = cloud(vec2(x * 1.5 + seed, above * 3.4 - t * 3.1));
	float body = smoothstep(0.0, 0.32, leap + (lick - 0.5) * 0.55 * smoothstep(0.0, 0.2, above) - above) * side * foot;
	float heat = body * clamp(1.25 - above * 1.5 + (lick - 0.5) * 0.7, 0.0, 1.0);
	vec3 fire = mix(vec3(0.55, 0.05, 0.01), vec3(1.0, 0.36, 0.04), smoothstep(0.08, 0.42, heat));
	fire = mix(fire, vec3(1.0, 0.82, 0.32), smoothstep(0.45, 0.85, heat));
	// Smoke rolls off the tips.
	float puff = smoothstep(0.42, 0.72, cloud(vec2(at.x * 0.9 - seed, above * 2.1 - t * 1.1))) * smoothstep(0.35, 0.6, above) * smoothstep(1.0, 0.7, above) * smoothstep(ROOM * 0.85, ROOM * 0.3, abs(at.x)) * (1.0 - body) * 0.5;
	float out_ = smoothstep(0.0, 0.3, drift.w);
	ALBEDO = (fire * body * 1.35 + vec3(0.09, 0.085, 0.08) * puff) * out_;
	ALPHA = clamp(body * 0.75 + puff, 0.0, 1.0) * out_;
}
