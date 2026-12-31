class_name Terrain
extends MeshInstance3D
## The ground: grass and dirt, with smooth rock, rivers and woods wherever the map is blocked.

## Tufts of grass per square metre.
const TUFTS := 1.3

const SHADER := "
shader_type spatial;
uniform sampler2D blocked : filter_linear, repeat_disable;
uniform sampler2D water : filter_linear, repeat_disable;
uniform sampler2D inland : filter_linear, repeat_disable;
uniform sampler2D clouds : filter_linear_mipmap, repeat_enable;
uniform sampler2D grass : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D grass_bumps : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D rock : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D rock_bumps : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D dirt : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform float map_size;
// The elves' roots: how deep in them each spot is, in red for anyone's and in green for the player's own.
uniform sampler2D roots : filter_linear, repeat_disable, hint_default_black;
uniform float edge_shown = 0.0;
varying vec3 at;

// How high the mat stands: thick strands with thinner ones between them.
float strands(vec2 p) {
	vec2 bend = (textureLod(clouds, p / 13.0, 0.0).rg - 0.5) * 2.6;
	float thick = abs(textureLod(clouds, (p + bend) / 19.0, 0.0).r - 0.5);
	float thin = abs(textureLod(clouds, (p.yx - bend) / 9.0, 0.0).g - 0.5);
	float hair = abs(textureLod(clouds, (p + bend.yx) / 4.5, 0.0).b - 0.5);
	return max(1.0 - smoothstep(0.004, 0.02, thick), max(0.75 * (1.0 - smoothstep(0.003, 0.022, thin)), 0.45 * (1.0 - smoothstep(0.0, 0.03, hair))));
}

float cover(vec2 p) {
	vec2 bend = textureLod(clouds, p / 9.0, 0.0).rg - 0.5;
	return textureLod(blocked, (p + bend * 0.7) / map_size, 0.0).r;
}

float wetness(vec2 p) {
	vec2 bend = textureLod(clouds, p / 23.0, 1.5).rg - 0.5;
	return textureLod(water, (p + bend * 1.6) / map_size, 0.0).r;
}

float height(vec2 p) {
	float edge = smoothstep(0.42, 1.0, cover(p));
	float deep = textureLod(inland, p / map_size, 0.0).r;
	float rough = textureLod(clouds, p / 6.0, 0.0).b;
	return edge * (0.5 + 1.5 * deep + 0.9 * rough) - 0.28 * smoothstep(0.15, 0.6, wetness(p));
}

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	at.y = height(at.xz);
	VERTEX.y = at.y;
}

void fragment() {
	vec2 p = at.xz;
	float d = 0.2;
	vec3 n = normalize(vec3(height(p - vec2(d, 0)) - height(p + vec2(d, 0)), 2.0 * d, height(p - vec2(0, d)) - height(p + vec2(0, d))));
	vec3 big = texture(clouds, p / 47.0).rgb;
	vec3 small = texture(clouds, p / 11.0).rgb;

	vec3 turf = mix(texture(grass, p / 7.0).rgb, texture(grass, p.yx / 17.0 + 0.3).rgb, 0.4);
	turf *= mix(vec3(0.78, 0.84, 0.92), vec3(1.25, 1.16, 0.92), smoothstep(0.3, 0.7, big.r));
	vec3 soil = texture(dirt, p / 8.0).rgb;
	float bare = smoothstep(0.56, 0.7, big.g * 0.7 + small.g * 0.3);
	bare = max(bare, smoothstep(0.08, 0.4, cover(p) + (small.r - 0.5) * 0.3) * 0.85);
	vec3 paint = mix(turf, soil, bare);
	vec3 bumps = texture(grass_bumps, p / 7.0).rgb * 2.0 - 1.0;

	vec3 w = pow(abs(n), vec3(4.0));
	w /= w.x + w.y + w.z;
	vec3 q = at / 6.0;
	vec3 stone = texture(rock, q.zy).rgb * w.x + texture(rock, q.xz).rgb * w.y + texture(rock, q.xy).rgb * w.z;
	vec3 stone_bumps = (texture(rock_bumps, q.zy).rgb * w.x + texture(rock_bumps, q.xz).rgb * w.y + texture(rock_bumps, q.xy).rgb * w.z) * 2.0 - 1.0;
	float rocky = smoothstep(0.05, 0.3, at.y + (small.b - 0.5) * 0.25);
	stone *= mix(0.72, 1.18, smoothstep(0.0, 2.4, at.y));
	stone = mix(stone, turf * 0.95, smoothstep(0.86, 0.97, n.y) * smoothstep(0.5, 0.64, small.g) * 0.8);
	paint = mix(paint, stone, rocky);

	vec2 depth = texture(roots, p / map_size).rg;
	float cord = strands(p);
	// Strands run ahead of the mat, so its edge is all fingers.
	float mat = smoothstep(0.42, 0.62, depth.r + (small.r - 0.5) * 0.35 + (cord - 0.35) * 0.22) * step(0.01, depth.r) * (1.0 - rocky * 0.8);
	vec3 humus = mix(vec3(0.028, 0.02, 0.02), vec3(0.035, 0.05, 0.026), smoothstep(0.4, 0.65, small.g)) * (0.5 + 1.2 * soil.r);
	vec3 bark = mix(vec3(0.17, 0.1, 0.055), vec3(0.13, 0.17, 0.055), smoothstep(0.45, 0.6, big.b)) * (0.6 + 1.2 * soil.r);
	paint = mix(paint, mix(humus, bark, cord), mat);
	float e = 0.09;
	vec2 slope = vec2(strands(p + vec2(e, 0)) - cord, strands(p + vec2(0, e)) - cord) * mat;
	// Thin veins of sap glimmer between them, in waves that wander over the mat.
	float sap = mat * (1.0 - cord) * (1.0 - smoothstep(0.0, 0.007, abs(texture(clouds, p.yx / 15.0 + 0.4).r - 0.5)))
			* (0.25 + 0.75 * pow(0.5 + 0.5 * sin(TIME * 0.9 + big.r * 50.0), 3.0));
	float edge = edge_shown * step(0.02, depth.g) * (1.0 - smoothstep(0.0, 0.07, abs(depth.g - 0.5)));

	// Banks of wet mud, then water that gets deeper and bluer towards the middle, with light running down it.
	float wet = wetness(p);
	float river = smoothstep(0.30, 0.44, wet);
	paint = mix(paint, soil * vec3(0.5, 0.46, 0.42), smoothstep(0.08, 0.3, wet) * (1.0 - rocky));
	vec2 flow = vec2(TIME * 0.035, TIME * 0.022);
	float swell = texture(clouds, p / 11.0 + flow, 2.5).r + texture(clouds, p.yx / 6.3 - flow * 1.4, 2.0).g - 1.0;
	vec2 lap = vec2(texture(clouds, p / 5.0 + flow).g - texture(clouds, (p + vec2(0.25, 0.0)) / 5.0 + flow).g,
			texture(clouds, p / 5.0 + flow).g - texture(clouds, (p + vec2(0.0, 0.25)) / 5.0 + flow).g);
	vec3 stream = mix(vec3(0.05, 0.17, 0.19), vec3(0.012, 0.05, 0.12), smoothstep(0.42, 0.95, wet)) * (1.0 + 0.45 * swell);
	float foam = 0.6 * smoothstep(0.32, 0.42, wet) * (1.0 - smoothstep(0.42, 0.6, wet + swell * 0.06)) * smoothstep(-0.1, 0.25, swell);
	float glint = river * smoothstep(0.2, 0.34, swell) * 0.35;
	paint = mix(paint, stream + vec3(0.32, 0.42, 0.42) * foam, river);

	float seam = abs(texture(clouds, p / 23.0).r - 0.5);
	float vein = (1.0 - smoothstep(0.0, 0.012, seam)) * rocky * smoothstep(0.52, 0.66, big.b);
	ALBEDO = paint;
	EMISSION = vec3(0.1, 0.3, 0.42) * glint + vec3(0.16, 0.75, 1.0) * vein * 1.3 + vec3(0.1, 0.8, 0.38) * sap
			+ vec3(0.3, 1.0, 0.45) * (edge * 0.9 + 0.05 * edge_shown * step(0.5, depth.g));
	ROUGHNESS = mix(mix(0.95, 0.82, rocky), 0.12, river);
	SPECULAR = mix(0.25, 0.6, river);
	vec3 tilt = mix(mix(bumps * 0.45, stone_bumps * 0.8, rocky), vec3(lap.x, -lap.y, 0.0) * 5.0, river);
	NORMAL = normalize((VIEW_MATRIX * vec4(normalize(n + vec3(tilt.x, 0.0, -tilt.y) * (1.0 - 0.6 * mat) - vec3(slope.x, 0.0, slope.y) * 1.6), 0.0)).xyz);
}
"

## Lit as if it were the ground below, from both sides, and fading into it at the root.
const GRASS_SHADER := "
shader_type spatial;
render_mode cull_disabled, specular_disabled;
uniform sampler2D blades : source_color, filter_linear_mipmap;
uniform sampler2D roots : filter_linear, repeat_disable, hint_default_black;
uniform float map_size = 1.0;
void vertex() {
	// Grass gives way to roots.
	VERTEX *= 1.0 - smoothstep(0.35, 0.6, textureLod(roots, MODEL_MATRIX[3].xz / map_size, 0.0).r);
}
void fragment() {
	vec4 paint = texture(blades, UV);
	ALBEDO = paint.rgb * mix(0.75, 1.35, 1.0 - UV.y);
	ALPHA = paint.a;
	ALPHA_SCISSOR_THRESHOLD = 0.35;
	NORMAL = normalize((VIEW_MATRIX * vec4(0.0, 1.0, 0.0, 0.0)).xyz);
	ROUGHNESS = 1.0;
}
"


## Leaves of a crown: dark inside and below, sunlit on top, stirring in the wind. Every tree has its own tint.
const LEAF_SHADER := "
shader_type spatial;
render_mode cull_disabled;
uniform sampler2D leaves : source_color, filter_linear_mipmap;
varying vec3 tint;
varying float sunlit;
void vertex() {
	vec3 at = MODEL_MATRIX[3].xyz;
	float own = fract(sin(dot(at.xz, vec2(12.9, 78.2))) * 43758.5);
	tint = mix(vec3(0.62, 0.95, 0.62), vec3(1.25, 1.12, 0.62), own);
	sunlit = COLOR.r;
	VERTEX.xz += vec2(sin(TIME * 1.1 + at.x + VERTEX.y * 2.0), cos(TIME * 0.9 + at.z + VERTEX.x * 3.0)) * 0.035 * VERTEX.y * 0.4;
}
void fragment() {
	vec4 paint = texture(leaves, UV);
	ALBEDO = paint.rgb * tint * mix(0.45, 1.3, sunlit);
	ALPHA = paint.a;
	ALPHA_SCISSOR_THRESHOLD = 0.4;
	ROUGHNESS = 0.85;
	SPECULAR = 0.2;
	BACKLIGHT = vec3(0.06, 0.1, 0.03);
	if (!FRONT_FACING) {
		NORMAL = -NORMAL;
	}
}
"


func _init(map: MapData) -> void:
	var cells := int(map.size)
	var mask := Image.create_empty(cells, cells, false, Image.FORMAT_L8)
	for cell in map.blocked:
		mask.set_pixel(cell.x, cell.y, Color.WHITE)
	for cell in map.woods + map.water:
		mask.set_pixel(cell.x, cell.y, Color.BLACK)
	var wet := Image.create_empty(cells, cells, false, Image.FORMAT_L8)
	for cell in map.water:
		wet.set_pixel(cell.x, cell.y, Color.WHITE)
	# Finer than the cells, so that the banks are round.
	wet.resize(cells * 4, cells * 4, Image.INTERPOLATE_CUBIC)
	var inland: Image = mask.duplicate()
	inland.resize(maxi(cells / 5, 1), maxi(cells / 5, 1), Image.INTERPOLATE_TRILINEAR)
	inland.resize(cells, cells, Image.INTERPOLATE_CUBIC)
	var plane := PlaneMesh.new()
	plane.size = Vector2.ONE * map.size
	plane.subdivide_width = cells * 2 - 1
	plane.subdivide_depth = cells * 2 - 1
	mesh = plane
	position = Vector3(map.size / 2.0, 0, map.size / 2.0)
	extra_cull_margin = 6.0
	var paint := ShaderMaterial.new()
	paint.shader = Shader.new()
	paint.shader.code = SHADER
	paint.set_shader_parameter("map_size", float(map.size))
	paint.set_shader_parameter("blocked", ImageTexture.create_from_image(mask))
	paint.set_shader_parameter("water", ImageTexture.create_from_image(wet))
	paint.set_shader_parameter("inland", ImageTexture.create_from_image(inland))
	for picture in ["clouds", "grass", "rock", "dirt"]:
		paint.set_shader_parameter(picture, load("res://assets/map/%s.png" % picture))
	paint.set_shader_parameter("grass_bumps", load("res://assets/map/grass_normal.png"))
	paint.set_shader_parameter("rock_bumps", load("res://assets/map/rock_normal.png"))
	material_override = paint


## Tufts of grass wherever the ground is green.
static func meadow(map: MapData) -> MultiMeshInstance3D:
	var clouds: Image = load("res://assets/map/clouds.png").get_image()
	if clouds.is_compressed():
		clouds.decompress()
	var solid: Dictionary[Vector2i, bool] = {}
	for cell in map.blocked:
		solid[cell] = true
	var rng := RandomNumberGenerator.new()
	rng.seed = 1
	var spots: Array[Transform3D] = []
	for i in int(map.size * map.size * TUFTS):
		var at := Vector2(rng.randf(), rng.randf()) * map.size
		var cell := Vector2i(at)
		if solid.has(cell) or _cloud(clouds, at / 47.0).g * 0.7 + _cloud(clouds, at / 11.0).g * 0.3 > 0.55:
			continue
		var tall := rng.randf_range(0.6, 1.25)
		spots.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3(1, tall, 1)), Vector3(at.x, 0, at.y)))
	var tufts := MultiMeshInstance3D.new()
	tufts.multimesh = MultiMesh.new()
	tufts.multimesh.transform_format = MultiMesh.TRANSFORM_3D
	tufts.multimesh.mesh = _tuft()
	tufts.multimesh.instance_count = spots.size()
	for i in spots.size():
		tufts.multimesh.set_instance_transform(i, spots[i])
	(tufts.multimesh.mesh.surface_get_material(0) as ShaderMaterial).set_shader_parameter("map_size", float(map.size))
	tufts.cast_shadow = SHADOW_CASTING_SETTING_OFF
	return tufts


## Old trees, one on every wooded cell: a gnarled trunk under a crown of painted leaves.
static func trees(map: MapData) -> Node3D:
	var grove := Node3D.new()
	var spots := tree_spots(map)
	for mesh: Mesh in [_trunk(), _crown()]:
		var part := MultiMeshInstance3D.new()
		part.multimesh = MultiMesh.new()
		part.multimesh.transform_format = MultiMesh.TRANSFORM_3D
		part.multimesh.mesh = mesh
		part.multimesh.instance_count = spots.size()
		for i in spots.size():
			part.multimesh.set_instance_transform(i, spots[i])
		grove.add_child(part)
	return grove


## Where each tree stands, how it is turned and how big it is.
static func tree_spots(map: MapData) -> Array[Transform3D]:
	var rng := RandomNumberGenerator.new()
	rng.seed = 2
	var spots: Array[Transform3D] = []
	for cell in map.woods:
		var turned := Basis(Vector3.UP, rng.randf() * TAU) * Basis(Vector3.RIGHT, rng.randf_range(-0.08, 0.08))
		var size := rng.randf_range(0.75, 1.2)
		spots.append(Transform3D(turned.scaled(Vector3(size, size * rng.randf_range(0.9, 1.25), size)),
				Vector3(cell.x + rng.randf_range(0.2, 0.8), 0, cell.y + rng.randf_range(0.2, 0.8))))
	return spots


## A smooth trunk that leans, spreads into roots at its foot and thins out upwards.
static func _trunk() -> Mesh:
	const RINGS := 9
	const AROUND := 12
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for ring in RINGS + 1:
		var up := float(ring) / RINGS
		var middle := Vector3(0.12 * sin(up * 3.0), up * 2.1, 0.1 * sin(up * 4.0 + 1.0))
		for k in AROUND + 1:
			var a := TAU * k / AROUND
			var out := (0.17 - 0.1 * up) + pow(1.0 - up, 6.0) * (0.12 + 0.12 * sin(a * 5.0)) + 0.012 * sin(a * 4.0 + up * 6.0)
			tool.set_uv(Vector2(float(k) / AROUND * 1.0, up * 1.6))
			tool.set_normal(Vector3(cos(a), 0.15, sin(a)).normalized())
			tool.add_vertex(middle + Vector3(cos(a), 0, sin(a)) * out)
	for ring in RINGS:
		for k in AROUND:
			var i := ring * (AROUND + 1) + k
			for j: int in [i, i + 1, i + AROUND + 1, i + 1, i + AROUND + 2, i + AROUND + 1]:
				tool.add_index(j)
	tool.generate_tangents()
	var bark := StandardMaterial3D.new()
	bark.albedo_texture = load("res://assets/map/dirt.png")
	bark.albedo_color = Color(0.85, 0.62, 0.45)
	bark.normal_enabled = true
	bark.normal_texture = load("res://assets/map/rock_normal.png")
	bark.roughness = 0.95
	tool.set_material(bark)
	return tool.commit()


## Cards of leaves all over a few round boughs, lit as if the boughs were solid.
static func _crown() -> Mesh:
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for bough: Vector4 in [Vector4(0.0, 2.55, 0.0, 0.62), Vector4(0.5, 2.05, 0.2, 0.5), Vector4(-0.42, 2.1, 0.32, 0.5), Vector4(-0.1, 1.95, -0.5, 0.52)]:
		var middle := Vector3(bough.x, bough.y, bough.z)
		for i in 15:
			var up := 1.0 - 1.75 * (i + 0.5) / 15.0
			var out := Vector3(sqrt(1.0 - up * up) * cos(i * 2.4), up, sqrt(1.0 - up * up) * sin(i * 2.4))
			var across := out.cross(Vector3(rng.randf_range(-1, 1), 1.3, rng.randf_range(-1, 1))).normalized()
			var along := out.cross(across)
			var facing := (out * 0.75 + across * rng.randf_range(-0.4, 0.4)).normalized()
			across = (across - facing * across.dot(facing)).normalized()
			along = facing.cross(across)
			var card := middle + out * bough.w * 0.78
			for corner: Vector2 in [Vector2(0, 1), Vector2(0, 0), Vector2(1, 0), Vector2(0, 1), Vector2(1, 0), Vector2(1, 1)]:
				var spot := card + (across * (corner.x - 0.5) + along * (corner.y - 0.5)) * bough.w * 1.55
				tool.set_uv(corner)
				tool.set_normal((out * 0.8 + (spot - Vector3(0, 1.9, 0)).normalized() * 0.4 + Vector3.UP * 0.25).normalized())
				tool.set_color(Color(clampf((spot.y - 1.4) / 1.8, 0.0, 1.0), rng.randf(), 0))
				tool.add_vertex(spot)
	var paint := ShaderMaterial.new()
	paint.shader = Shader.new()
	paint.shader.code = LEAF_SHADER
	paint.set_shader_parameter("leaves", load("res://assets/map/leaves.png"))
	tool.set_material(paint)
	return tool.commit()


static func _cloud(clouds: Image, at: Vector2) -> Color:
	var size := clouds.get_size()
	return clouds.get_pixel(posmod(int(at.x * size.x), size.x), posmod(int(at.y * size.y), size.y))


## Two crossed cards with grass painted on, lit from above like the ground.
static func _tuft() -> Mesh:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for across: Vector3 in [Vector3(0.4, 0, 0), Vector3(-0.2, 0, 0.35), Vector3(-0.2, 0, -0.35)]:
		# Each card leans outward, so from above they open like a plant.
		var lean := across.cross(Vector3.UP) * 0.8
		for corner: Vector2 in [Vector2(0, 1), Vector2(0, 0), Vector2(1, 0), Vector2(0, 1), Vector2(1, 0), Vector2(1, 1)]:
			tool.set_normal(Vector3.UP)
			tool.set_uv(corner)
			tool.add_vertex(across * (corner.x * 2.0 - 1.0) + (Vector3.UP * 0.42 + lean) * (1.0 - corner.y))
	var paint := ShaderMaterial.new()
	paint.shader = Shader.new()
	paint.shader.code = GRASS_SHADER
	paint.set_shader_parameter("blades", load("res://assets/map/tuft.png"))
	tool.set_material(paint)
	return tool.commit()


## The same ground seen from far above, for the minimap.
static func chart(map: MapData) -> Texture2D:
	var cells := int(map.size)
	var image := Image.create_empty(cells, cells, false, Image.FORMAT_RGB8)
	image.fill(Color("44603a"))
	for cell in map.blocked:
		image.set_pixel(cell.x, cell.y, Color("8a8490"))
	for cell in map.woods:
		image.set_pixel(cell.x, cell.y, Color("22402a"))
	for cell in map.water:
		image.set_pixel(cell.x, cell.y, Color("2f6f9e"))
	image.resize(cells * 4, cells * 4, Image.INTERPOLATE_CUBIC)
	return ImageTexture.create_from_image(image)
