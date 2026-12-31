// Bends a unit's rigid parts: bodies twist and lean above the waist, legs fold at knee and ankle.
uniform vec4 albedo : source_color = vec4(1.0);
uniform sampler2D albedo_map : source_color, filter_linear_mipmap_anisotropic, repeat_enable, hint_default_white;
uniform sampler2D normal_map : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D orm_map : filter_linear_mipmap_anisotropic, repeat_enable, hint_default_white;
uniform sampler2D glow_map : source_color, filter_linear_mipmap_anisotropic, repeat_enable, hint_default_white;
uniform vec3 glow : source_color = vec3(0.0);
uniform float glow_energy = 1.0;
uniform float metallic = 0.0;
uniform float roughness = 1.0;
uniform float bump = 0.0;
uniform float cutoff = 0.0;
// Body: twist, lean, tilt, 1. Leg: knee, ankle, how high the ankle is, 2. Belt of a track: metres rolled, 0, 0, -1.
// Loose: how far its upper half has turned, 3. Roots: step cycle, how far they reach and how high, 4.
// Arm: how far the elbow bends and which way the arm points (x, y), 5. Bow: how far its ends are drawn back, how long a limb is, 0, 6.
// Winged body: how far its sides are up, how far their tips are, and where they begin, 7.
instance uniform vec4 bend = vec4(0.0);
// Body: waist, shoulder, girth, and how high the part's own zero is. Leg: over how much of it a joint bends, how far forward knee and ankle are, how high the knee is.
// Loose: how far its lower half has turned, and how much it ripples.
// Roots: what keeps their tips in place while the body moves, and how far out they hold the ground.
// Arm: where the elbow is, and over how much of it the sleeve bends. Bow: where its grip is, and how much its ends close in.
instance uniform vec4 build = vec4(1.0);
// Where the neck is, how far it leans forwards and how far the head reaches from there, or 0 for none.
instance uniform vec4 head = vec4(0.0);
// Which way the head looks: to the left, up and tilted, and over how much of the neck it bends.
instance uniform vec4 look = vec4(0.0);

mat3 turn_z(float a) {
	float c = cos(a), s = sin(a);
	return mat3(vec3(c, s, 0.0), vec3(-s, c, 0.0), vec3(0.0, 0.0, 1.0));
}

mat3 turn_x(float a) {
	float c = cos(a), s = sin(a);
	return mat3(vec3(1.0, 0.0, 0.0), vec3(0.0, c, s), vec3(0.0, -s, c));
}

mat3 turn_y(float a) {
	float c = cos(a), s = sin(a);
	return mat3(vec3(c, 0.0, -s), vec3(0.0, 1.0, 0.0), vec3(s, 0.0, c));
}

// Turns by a vector's length around its direction.
vec3 turned(vec3 v, vec3 by) {
	float a = length(by);
	if (a < 0.0001) {
		return v;
	}
	vec3 k = by / a;
	return v * cos(a) + cross(k, v) * sin(a) + k * dot(k, v) * (1.0 - cos(a));
}

void vertex() {
	if (head.w > 0.0) {
		// Horns, hats and crests above it belong to it too.
		vec2 out_of = vec2(sin(head.z), cos(head.z));
		vec2 off = VERTEX.xy - head.xy;
		vec3 from = vec3(off - out_of * head.w, VERTEX.z);
		from.yz *= mix(1.0, 0.35, smoothstep(-0.3 * head.w, 0.3 * head.w, from.y));
		float share = smoothstep(-look.w - 0.0001, look.w + 0.0001, dot(off, out_of)) * (1.0 - smoothstep(head.w, head.w * 1.2, length(from)));
		mat3 nod = turn_z(look.y * share) * turn_x(look.z * share) * turn_y(look.x * share);
		VERTEX = nod * (VERTEX - vec3(head.xy, 0.0)) + vec3(head.xy, 0.0);
		NORMAL = nod * NORMAL;
		TANGENT = nod * TANGENT;
	}
	if (bend.w > 6.5) {
		// Wings of one piece with the body: the tips follow the rest.
		float out_ = max(0.0, abs(VERTEX.z) - bend.z);
		VERTEX.y += mix(bend.x, bend.y, min(out_ * 0.6, 1.0)) * out_;
	} else if (bend.w > 5.5) {
		// Limbs give more and more towards their ends.
		float along = (VERTEX.y - build.y) / bend.y;
		VERTEX -= vec3(bend.x, bend.x * build.w * sign(along), 0.0) * min(along * along, 1.5) * smoothstep(0.25, 0.0, build.x - bend.y * 0.45 - VERTEX.x);
	} else if (bend.w > 4.5) {
		vec3 elbow = build.xyz;
		vec3 way = vec3(bend.yz, 0.0);
		mat3 fore = turn_z(bend.x * smoothstep(-build.w, build.w, dot(VERTEX - elbow, way)));
		VERTEX = fore * (VERTEX - elbow) + elbow;
		NORMAL = fore * NORMAL;
		TANGENT = fore * TANGENT;
	} else if (bend.w > 3.5) {
		// The front, side and back root reach, take hold and pull in turn; near the stem they hardly move.
		float hold = abs(build.w);
		float grip = smoothstep(hold * 0.16, hold, length(VERTEX.xz));
		float way = atan(abs(VERTEX.z), VERTEX.x);
		// An insect has only a front and a back leg here, stepping by turns.
		float at = fract(bend.x + (build.w < 0.0 ? (VERTEX.x > 0.0 ? 0.0 : 0.5) : way < 0.75 ? 0.0 : way < 2.0 ? 1.0 / 3.0 : 2.0 / 3.0));
		float u = max(0.0, at * 2.0 - 1.0);
		float along = at < 0.5 ? 1.0 - 4.0 * at : mix(-1.0, 1.0, u * u * (3.0 - 2.0 * u));
		VERTEX += (vec3(bend.y * along, bend.z * sin(PI * u), 0.0) + build.xyz) * grip;
	} else if (bend.w > 2.5) {
		// UV2.y runs from where it is attached to its free end.
		float along = clamp(UV2.y, 0.0, 1.0);
		vec3 by = bend.xyz * min(along * 2.0, 1.0) + (build.xyz - bend.xyz) * max(along * 2.0 - 1.0, 0.0);
		VERTEX += NORMAL * build.w * along * sin(along * 7.0 + UV2.x * 3.0 - TIME * 9.0);
		VERTEX = turned(VERTEX, by);
		NORMAL = turned(NORMAL, by);
		TANGENT = turned(TANGENT, by);
	} else if (bend.w > 1.5) {
		float soft = build.x;
		vec3 ankle = vec3(build.z, bend.z, 0.0);
		vec3 knee = vec3(build.y, build.w, 0.0);
		mat3 foot = turn_z(bend.y * smoothstep(ankle.y + soft * 0.6, ankle.y - soft * 0.4, VERTEX.y));
		mat3 shin = turn_z(bend.x * smoothstep(knee.y + soft, knee.y - soft, VERTEX.y));
		VERTEX = shin * (foot * (VERTEX - ankle) + ankle - knee) + knee;
		NORMAL = shin * foot * NORMAL;
		TANGENT = shin * foot * TANGENT;
	} else if (bend.w > 0.5) {
		float y = VERTEX.y + build.w;
		// Things held out wide, such as shields, stay stiff.
		float share = max(smoothstep(build.x, build.y, y), smoothstep(build.z, build.z * 1.3, length(VERTEX.xz)));
		mat3 torso = turn_z(bend.y * share) * turn_x(bend.z * share) * turn_y(bend.x * share);
		vec3 waist = vec3(0.0, build.x - build.w, 0.0);
		VERTEX = torso * (VERTEX - waist) + waist;
		NORMAL = torso * NORMAL;
		TANGENT = torso * TANGENT;
	} else if (bend.w < -0.5) {
		UV.y += bend.x;
	}
}

void fragment() {
	vec4 color = texture(albedo_map, UV) * albedo;
	if (color.a < cutoff) {
		discard;
	}
	vec3 orm = texture(orm_map, UV).rgb;
	ALBEDO = color.rgb;
	AO = orm.r;
	ROUGHNESS = orm.g * roughness;
	METALLIC = orm.b * metallic;
	NORMAL_MAP = texture(normal_map, UV).rgb;
	NORMAL_MAP_DEPTH = bump;
	EMISSION = texture(glow_map, UV).rgb * glow * glow_energy;
}
