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
// Body: twist, lean, tilt, 1. Leg: knee, ankle, 0, 2. Belt of a track: metres rolled, 0, 0, -1.
instance uniform vec4 bend = vec4(0.0);
// Body: waist, shoulder, girth, and how high the part's own zero is. Leg: length.
instance uniform vec4 build = vec4(1.0);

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

void vertex() {
	if (bend.w > 1.5) {
		float soft = build.x * 0.1;
		vec3 ankle = vec3(0.0, -build.x * 0.86, 0.0);
		vec3 knee = vec3(0.0, -build.x * 0.5, 0.0);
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
