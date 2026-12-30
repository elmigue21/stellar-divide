shader_type spatial;
render_mode unshaded, blend_premul_alpha, cull_disabled, shadows_disabled, fog_disabled, depth_draw_never, skip_vertex_transform;
// Every flame, tracer, puff and beam of every attack. Each is written once, when it appears, and
// flies by itself from then on. What would be an instance's transform holds its numbers instead:
// x = velocity (or the way to its far end), y = birth, life, kind, z = size at birth, size at
// death, gravity. The custom data is drag, seed, length, brightness.
// The kinds match the constants in shots.gd.

uniform float clock;
varying flat int kind;
varying flat float age;
varying flat float seed;
varying flat float bright;
varying flat float far;
varying flat vec3 tint;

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
	vec3 velocity = MODEL_MATRIX[0].xyz;
	vec3 when = MODEL_MATRIX[1].xyz;
	vec3 sizes = MODEL_MATRIX[2].xyz;
	vec3 from = MODEL_MATRIX[3].xyz;
	kind = int(when.z + 0.5);
	float t = clock - when.x;
	age = t / max(when.y, 0.001);
	float drag = INSTANCE_CUSTOM.x;
	seed = INSTANCE_CUSTOM.y;
	bright = INSTANCE_CUSTOM.w;
	tint = COLOR.rgb;
	far = length(velocity);
	vec2 q = UV * 2.0 - 1.0;
	vec3 world = vec3(0.0);
	if (age >= 0.0 && age < 1.0) {
		vec3 at = from + velocity * (drag > 0.01 ? (1.0 - exp(-drag * t)) / drag : t);
		at.y -= 0.5 * sizes.z * t * t;
		vec3 now = velocity * exp(-drag * t) - vec3(0.0, sizes.z * t, 0.0);
		float size = mix(sizes.x, sizes.y, 1.0 - (1.0 - age) * (1.0 - age));
		if (kind >= 10) {  // Stretched between two ends.
			float reach = kind == 12 ? smoothstep(0.0, 0.22, age) * (1.0 - smoothstep(0.5, 1.0, age)) : 1.0;
			vec3 along = from + velocity * UV.x * reach;
			world = along + normalize(cross(velocity, CAMERA_POSITION_WORLD - along)) * q.y * size;
		} else if (kind >= 7) {  // Lying along its flight.
			vec3 dir = normalize(now + vec3(0.0001, 0.0, 0.0));
			world = at + dir * q.x * INSTANCE_CUSTOM.z + normalize(cross(dir, CAMERA_POSITION_WORLD - at)) * q.y * size;
		} else if (kind == 6) {  // Flat, across its flight.
			vec3 dir = normalize(vec3(now.x, 0.0, now.z) + vec3(0.0001, 0.0, 0.0));
			world = at + dir * q.x * size * 0.6 + vec3(-dir.z, 0.0, dir.x) * q.y * size;
		} else if (kind == 5) {  // On the ground.
			world = at + vec3(q.x, 0.0, q.y) * size;
		} else {
			float turn = seed * TAU + (seed - 0.5) * 3.0 * age;
			q = mat2(vec2(cos(turn), sin(turn)), vec2(-sin(turn), cos(turn))) * q;
			world = at + (INV_VIEW_MATRIX[0].xyz * q.x + INV_VIEW_MATRIX[1].xyz * q.y) * size;
		}
	}
	VERTEX = (VIEW_MATRIX * vec4(world, 1.0)).xyz;
	NORMAL = vec3(0.0, 0.0, 1.0);
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	vec3 light = vec3(0.0);
	float cover = 0.0;
	float fade = 1.0 - age;
	vec3 hot = mix(tint, vec3(1.0), 0.75);
	if (kind == 0) {  // Glow.
		float g = pow(max(0.0, 1.0 - r), 2.0);
		light = mix(tint, hot, g) * g * fade;
	} else if (kind == 1) {  // Muzzle flash: a ragged star.
		float a = atan(p.y, p.x) + seed * 9.0;
		float star = 0.32 + 0.5 * pow(abs(cos(a * 2.5)), 4.0) + 0.18 * pow(abs(sin(a * 4.0 + seed * 5.0)), 3.0);
		float heat = max(0.0, 1.0 - r / star);
		light = mix(tint, hot, smoothstep(0.15, 0.6, heat)) * heat * 2.0 * fade;
	} else if (kind == 2) {  // Smoke, dust and spores.
		float body = smoothstep(0.25, 0.75, cloud(p * 1.7 + seed * 40.0) + 0.55 - r * 0.95);
		cover = body * smoothstep(1.0, 0.6, r) * min(1.0, age * 8.0) * fade * 0.75;
		light = tint * (0.65 + 0.5 * cloud(p * 2.0 + seed * 17.0) - p.y * 0.1) * cover;
	} else if (kind == 3) {  // Fire: white, then yellow, orange, red and soot.
		float body = cloud(p * 1.9 + vec2(seed * 40.0, age * 1.5)) + 0.6 - r * 1.05 - age * 0.35;
		body = smoothstep(0.2, 0.6, body) * smoothstep(1.0, 0.7, r);
		float heat = body * (1.15 - age);
		vec3 fire = mix(vec3(0.35, 0.03, 0.01), tint, smoothstep(0.1, 0.55, heat));
		fire = mix(fire, vec3(1.0, 0.9, 0.55), smoothstep(0.6, 1.0, heat));
		light = fire * body * mix(1.5, 0.25, smoothstep(0.55, 1.0, age)) * smoothstep(1.0, 0.75, age);
		cover = body * smoothstep(0.35, 0.8, age) * fade * 1.4;
	} else if (kind == 4) {  // Petals and leaves.
		float leaf = smoothstep(0.05, 0.0, abs(p.y) - 0.42 * (1.0 - p.x * p.x));
		cover = leaf * smoothstep(1.0, 0.8, age);
		light = tint * (0.7 + 0.4 * p.x + 0.3 * smoothstep(0.06, 0.0, abs(p.y))) * cover;
	} else if (kind == 5) {  // Shock ring.
		float edge = smoothstep(0.28, 0.0, abs(r - 0.78)) * (0.6 + 0.6 * cloud(p * 4.0 + seed * 9.0));
		light = mix(tint, hot, edge * 0.4) * edge * fade * fade;
	} else if (kind == 6) {  // Blade wave: a crescent.
		float outer = 1.0 - length(vec2(p.x * 0.9 + 0.1, p.y));
		float inner = length(vec2(p.x * 0.9 + 0.62, p.y * 0.95)) - 0.75;
		float moon = smoothstep(0.0, 0.12, outer) * smoothstep(0.0, 0.3, inner);
		light = mix(tint, vec3(1.0), smoothstep(0.35, 0.0, outer) * 0.7) * moon * 1.7 * smoothstep(1.0, 0.6, age);
	} else if (kind == 7) {  // Tracer or spark: bright head, fading tail.
		float head = UV.x * UV.x;
		float across = pow(max(0.0, 1.0 - abs(p.y) / max(0.05, head * (1.2 - 0.4 * UV.x))), 1.5) * smoothstep(1.0, 0.85, UV.x);
		light = mix(tint, hot, across * head) * across * head * 2.2 * smoothstep(1.0, 0.8, age);
	} else if (kind == 8) {  // Something solid: a rocket, a shell or a seed.
		float outline = 1.0 - smoothstep(0.75, 0.9, length(vec2(max(0.0, p.x - 0.1) * 1.1, p.y)));
		outline *= step(-0.95, p.x);
		float round_ = sqrt(max(0.0, 1.0 - p.y * p.y));
		cover = outline;
		light = tint * (0.25 + 0.75 * round_) * mix(0.7, 1.15, step(0.35, p.x)) * outline;
	} else if (kind == 9) {  // Thorn.
		float thorn = smoothstep(0.08, 0.0, abs(p.y) - (0.5 - 0.5 * p.x) * 0.8);
		cover = thorn;
		light = tint * (0.55 + 0.5 * UV.x) * (1.0 - 0.5 * abs(p.y)) * thorn;
	} else if (kind == 10) {  // Beam.
		float thin = mix(1.0, 0.25, age);
		float core = smoothstep(0.22 * thin, 0.0, abs(p.y));
		float halo = pow(max(0.0, 1.0 - abs(p.y) / thin), 2.0);
		light = (tint * halo * 0.9 + vec3(1.0) * core) * fade * (0.8 + 0.4 * noise(vec2(UV.x * far * 3.0 - age * 9.0, seed * 30.0)));
	} else if (kind == 11) {  // Lightning, jumping to a new shape a few times.
		float jump = floor(age * 5.0) * 13.0 + seed * 50.0;
		float x = UV.x * far;
		float path = (noise(vec2(x * 1.1, jump)) - 0.5) * 1.1 + (noise(vec2(x * 4.0, jump + 5.0)) - 0.5) * 0.45;
		path *= smoothstep(0.0, 0.12, UV.x) * smoothstep(1.0, 0.88, UV.x);
		float off = abs(p.y - path);
		light = (vec3(1.0) * smoothstep(0.06, 0.0, off) + tint * pow(max(0.0, 1.0 - off * 2.2), 3.0)) * fade * 1.6;
	} else {  // Vine, with a thorny edge and a pointed tip.
		float x = UV.x * far;
		// It whips from side to side, and pulls straight as it strikes.
		float whip = 0.55 * sin(x * 1.7 + seed * 6.0 - age * 9.0) * sin(UV.x * PI) * (1.0 - 0.6 * smoothstep(0.1, 0.3, age));
		p.y = (p.y - whip) * 2.3;
		float width = 0.42 * (1.0 - smoothstep(0.75, 1.0, UV.x)) + 0.06 + 0.5 * step(0.86, fract(x * 2.2 + step(0.0, p.y) * 0.5)) * (1.0 - UV.x);
		float stem = smoothstep(0.08, 0.0, abs(p.y) - width);
		cover = stem;
		light = tint * (0.45 + 0.6 * (1.0 - abs(p.y) / max(width, 0.05)) + 0.25 * noise(vec2(x * 9.0, p.y * 3.0))) * stem;
	}
	ALBEDO = light * bright;
	ALPHA = clamp(cover, 0.0, 1.0);
}
