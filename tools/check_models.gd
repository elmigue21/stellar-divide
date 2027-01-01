## Checks every model against what the game expects of it. Run after importing:
## godot --headless --path . -s tools/check_models.gd [-- <race> ...]
extends SceneTree

const DIR := "res://assets/models/"
const PARTS: Array[String] = ["Body", "Turret", "LegL", "LegR", "ArmL", "ArmR", "Hammer", "WingL", "WingR", "Rotor_1", "Rotor_2", "Rotor_3", "Rotor_4", "Prop_1", "Prop_2"]
## Four legs or two arms and two legs, a body, and a turret or rider on top.
const MAX_NODES := 6
## Workers that are machines or hover, known by their wheels or fins. Their joints may hang from each other.
const MACHINE := "^(Body|Arm|Fore|Tool|Claw[LR]|Drill|Winch|Track[LR]|Wheel_[FB][LR][1-9]?|Fin_[LR][1-9]|Rotor_[1-4]|Turret|Barrel|(Leg|Shin)_[LR][1-3])$"
## Insects, whose feelers reach past their bodies.
const FEELERS: Array[String] = ["elf_thornsower", "elf_bloatback", "elf_skystalk"]
## The parts of a piece of wall, and how far each may reach: {name: [lowest x, highest x, lowest z, highest z]}.
const WALL := {"Post": [-0.4, 0.4, -0.4, 0.4], "Side_E": [0.0, 0.5, -0.3, 0.3], "Side_W": [-0.5, 0.0, -0.3, 0.3], "Side_S": [-0.3, 0.3, 0.0, 0.5], "Side_N": [-0.3, 0.3, -0.5, 0.0]}
const MAX_WALL_TRIS := 2600
const MAX_MACHINE_NODES := 18
## Cloth, hair, chains and the like that the game swings: Loose_<Kind>_<number>, hanging from a rigid node.
const MAX_LOOSE := 4
const MAX_MATERIALS := 6
const MIN_TEAM := 0.10
const GRID := 160
## Lowest and highest allowed height, and the collision radius, by unit class.
## Heavy troops are as big as the rest of their race; only war machines are bigger. Dwarves may be shorter, and elves and orcs taller.
const CLASSES := {
	"worker": [0.7, 1.25, 0.4], "light": [1.3, 1.7, 0.4], "heavy": [1.3, 1.7, 0.6], "beast": [1.8, 2.15, 0.6], "mech": [3.3, 4.0, 1.0], "vehicle": [1.5, 2.6, 1.0],
	"sprout": [0.8, 1.2, 0.3], "pod": [1.8, 2.2, 0.6], "walking_tower": [1.6, 3.2, 1.0],
	"flyer": [1.6, 2.4, 1.0], "air": [0.6, 3.4, 1.0], "nest": [1.2, 2.2, 1.4],
}
## Thin things that rise over the body and don't make it any bigger: a radio mast, pylons, antlers, a flag, a flower on its stalk.
const GEAR := {"human_rifleman": 0.2, "human_aegis": 0.1, "elf_ironbark": 0.1, "elf_skystalk": 0.1, "orc_gretchin_raider": 0.1,
	"dwarf_build_rig": 0.7, "orc_boma_rig": 0.7, "orc_grot_hauler": 0.4, "human_survey_scout": 0.4}
const EXTRA_CLASS := {
	"elf_lifebloom": "sprout", "orc_drop_pod": "pod", "alien_small": "light", "alien_large": "beast",
	"alien_wraith": "beast", "alien_hive": "beast", "alien_ray": "flyer", "alien_nest": "nest",
	"dwarf_stonebreaker_cannon_mobile": "walking_tower", "dwarf_stormhammer_battery_mobile": "walking_tower",
}

var problems: Array[String] = []


func _init() -> void:
	var list := preload("model_list.gd").new()
	var ids: Array = []
	for race in list.races:
		ids += list.all_ids(race)
	var failed := 0
	print("%-34s %5s %5s %4s %5s  %-18s %s" % ["model", "tris", "nodes", "mats", "team", "size x/y/z", "result"])
	for id: String in ids:
		problems.clear()
		var line := _check(id, EXTRA_CLASS.get(id, _class_of(list.units.get(id, {}))), list.buildings.get(id, {}),
				list.units.get(id, {}).get("radius", 0.0) if list.units.get(id, {}).get("class", "") == "air" else 0.0)
		print("%-34s %s  %s" % [id, line, "PASS" if problems.is_empty() else "FAIL: " + "; ".join(problems)])
		failed += int(not problems.is_empty())
	print("%d of %d models pass" % [ids.size() - failed, ids.size()])
	quit(1 if failed else 0)


func _class_of(def: Dictionary) -> String:
	return "vehicle" if String(def.get("role", "")).begins_with("vehicle") else def.get("class", "")


func _expect(ok: bool, problem: String) -> void:
	if not ok:
		problems.append(problem)


func _check(id: String, unit_class: String, building: Dictionary, radius := 0.0) -> String:
	var path := DIR + id + ".glb"
	if not ResourceLoader.exists(path):
		problems.append("missing")
		return ""
	var scene: Node = (load(path) as PackedScene).instantiate()
	var parts := scene.find_children("*", "MeshInstance3D", true, false)
	var materials := {}
	var backwards := 0
	var tris: Array = []  # [a, b, c, is_team, is_card]
	var body := AABB()
	var bounds := AABB()
	var loose := 0
	var machine := parts.any(func(part: Node) -> bool: return part.name.begins_with("Wheel_") or part.name.begins_with("Track") or part.name.begins_with("Fin_") or part.name.begins_with("Shin_") or (unit_class == "worker" and part.name.begins_with("Rotor_")))
	var hovers := parts.any(func(part: Node) -> bool: return part.name.begins_with("Fin_") or part.name.begins_with("Rotor_"))
	var machine_name := RegEx.create_from_string(MACHINE)
	var loose_name := RegEx.create_from_string("^Loose_[A-Z][a-z]+_[1-9]$")
	var wall: bool = building.get("role", "") == "wall"
	for part: MeshInstance3D in parts:
		if wall:
			_check_wall(part, id)
		elif loose_name.search(part.name):
			loose += 1
			_check_loose(part)
		else:
			_expect(machine_name.search(part.name) != null if machine else String(part.name) in PARTS, "unexpected node " + part.name)
		var placed := part.transform
		var up := part.get_parent()
		while up is Node3D:
			placed = (up as Node3D).transform * placed
			up = up.get_parent()
		var box := placed * part.mesh.get_aabb()
		bounds = box if bounds.size == Vector3.ZERO else bounds.merge(box)
		if part.name == "Body":
			body = box
		for s in part.mesh.get_surface_count():
			var mat := part.mesh.surface_get_material(s) as StandardMaterial3D
			materials[mat.resource_name] = mat
			_expect(mat.cull_mode == BaseMaterial3D.CULL_BACK, mat.resource_name + " is double sided")
			var arrays := part.mesh.surface_get_arrays(s)
			var verts: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
			var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
			for i in range(0, index.size(), 3):
				var a := verts[index[i]]
				var b := verts[index[i + 1]]
				var c := verts[index[i + 2]]
				# Godot's front faces are clockwise.
				var face := (c - a).cross(b - a).normalized()
				if face.dot(normals[index[i]] + normals[index[i + 1]] + normals[index[i + 2]]) <= 0.0:
					backwards += 1
				tris.append([placed * a, placed * b, placed * c, mat.resource_name == "Team",
					mat.transparency == BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR])
	scene.free()

	# Smooth normals may lean past a sliver of a triangle on a sharp edge.
	_expect(backwards <= tris.size() * 0.01, "winding disagrees with normals")
	var team := _team_share(tris, wall)
	_expect(parts.size() - loose <= (MAX_MACHINE_NODES if machine else MAX_NODES), "%d rigid nodes" % (parts.size() - loose))
	_expect(loose <= MAX_LOOSE, "%d loose nodes" % loose)
	_expect(materials.size() <= MAX_MATERIALS, "%d materials" % materials.size())
	_expect(bounds.position.y > -0.02 and (bounds.position.y < 0.05 or unit_class in ["flyer", "air"] or hovers and bounds.position.y < 0.3), "doesn't stand on the ground")
	if id.trim_suffix("_" + id.right(1)) in ["deposit", "core_deposit", "worldcore"] or id in ["deposit", "core_deposit", "worldcore"] or id.begins_with("alien"):
		_expect(not materials.has("Team"), "neutral, shouldn't have Team")
	else:
		_expect(materials.has("Team") and materials.Team.albedo_color.is_equal_approx(Color.WHITE), "no white Team material")
		_expect(team >= (0.03 if wall else MIN_TEAM), "too little team colour")
	if wall:
		_expect(parts.size() == WALL.size(), "%d parts" % parts.size())
		_expect(tris.size() <= MAX_WALL_TRIS, "too many triangles")
		_expect(bounds.end.y >= 1.6 and bounds.end.y <= 2.3, "height %.2f" % bounds.end.y)
	elif unit_class:
		var limits: Array = CLASSES[unit_class]
		_expect(tris.size() <= (6500 if unit_class == "vehicle" else 6000), "too many triangles")
		var lowest: float = limits[0] * (0.75 if id.begins_with("dwarf") else 1.0)
		var highest: float = limits[1] * (1.1 if id.begins_with("orc") or id.begins_with("elf") else 1.0) + float(GEAR.get(id, 0.0))
		_expect(bounds.end.y >= lowest and bounds.end.y <= highest, "height %.2f" % bounds.end.y)
		# Packs and shoulders may overhang the collision circle, but not by much.
		var reach: float = (radius if radius > 0.0 else limits[2]) * (2.0 if id.begins_with("orc") or id in FEELERS else 1.75)
		for edge: float in [-body.position.z, body.end.z, -body.position.x, body.end.x]:
			_expect(edge <= reach, "body reaches %.2f" % edge)
	else:
		_expect(tris.size() <= 12000, "too many triangles")
		var half: float = building.get("size", 3) / 2.0 - 0.1
		var fits := body if String(building.get("role", "")).ends_with("tower") else bounds
		for edge: float in [-fits.position.x, fits.end.x, -fits.position.z, fits.end.z]:
			_expect(edge <= half + 0.05, "footprint reaches %.2f of %.2f" % [edge, half])
	return "%5d %5d %4d %4d%%  %4.2f/%4.2f/%4.2f    " % [
		tris.size(), parts.size(), materials.size(), roundi(team * 100), bounds.size.x, bounds.size.y, bounds.size.z]


## The ends of a wall have to meet the next piece, and nothing may stick out past them.
func _check_wall(part: MeshInstance3D, id: String) -> void:
	if not WALL.has(String(part.name)):
		problems.append("unexpected node " + part.name)
		return
	_expect(part.transform.is_equal_approx(Transform3D.IDENTITY), part.name + " is moved or turned")
	var box := part.mesh.get_aabb()
	var limits: Array = WALL[String(part.name)]
	for pair: Array in [[limits[0], box.position.x, "lowest x"], [box.end.x, limits[1], "highest x"], [limits[2], box.position.z, "lowest z"], [box.end.z, limits[3], "highest z"]]:
		# Orcs nail scrap to the outside of theirs, which still keeps well inside its square.
		var thick: bool = pair.has(0.3) or pair.has(-0.3)
		_expect(pair[0] <= pair[1] + (0.07 if thick and id.begins_with("orc") else 0.02), "%s: %s" % [part.name, pair[2]])
	match String(part.name):
		"Side_E":
			_expect(box.end.x >= 0.48, "Side_E stops short")
		"Side_W":
			_expect(box.position.x <= -0.48, "Side_W stops short")
		"Side_S":
			_expect(box.end.z >= 0.48, "Side_S stops short")
		"Side_N":
			_expect(box.position.z <= -0.48, "Side_N stops short")


## The second UV set of a loose part says how far across each vertex is and how freely it swings: 0 where it is
## attached, up to 1 at the loose end.
func _check_loose(part: MeshInstance3D) -> void:
	_expect(String(part.get_parent().name) in PARTS, part.name + " doesn't hang from a rigid node")
	var attached := AABB()
	var found := false
	var most := 0.0
	var stiffest := 0.0
	for s in part.mesh.get_surface_count():
		var arrays := part.mesh.surface_get_arrays(s)
		if arrays[Mesh.ARRAY_TEX_UV2] == null:
			problems.append(part.name + " has no second UV set")
			return
		var verts: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var sway: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV2]
		var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
		for i in verts.size():
			most = maxf(most, sway[i].y)
			if sway[i].y < 0.001:
				attached = attached.expand(verts[i]) if found else AABB(verts[i], Vector3.ZERO)
				found = true
		for i in index.size():
			var next := index[i + 1 if i % 3 < 2 else i - 2]
			stiffest = maxf(stiffest, absf(sway[index[i]].y - sway[next].y))
	_expect(found, part.name + " isn't attached anywhere")
	_expect(attached.grow(0.04).has_point(Vector3.ZERO), part.name + " has its origin away from its attachment")
	_expect(most > 0.9 and most < 1.001, "%s swings up to %.2f" % [part.name, most])
	_expect(stiffest < 0.35, "%s is too coarse to bend" % part.name)


## Share of the visible surface that is team coloured, from the game camera's pitch and four sides.
## Also catches inside-out faces: the nearest one along any line of sight must face the camera.
func _team_share(tris: Array, wall := false) -> float:
	var seen := 0
	var team := 0
	var inside_out := 0
	# A piece of wall is open where the next one begins, so it is looked at between its neighbours.
	var shown := tris.duplicate()
	if wall:
		for way: Vector3 in [Vector3.RIGHT, Vector3.LEFT, Vector3.BACK, Vector3.FORWARD]:
			for t: Array in tris:
				shown.append([t[0] + way, t[1] + way, t[2] + way, t[3], t[4]])
	for turn in 4:
		var view := Basis(Vector3.RIGHT, deg_to_rad(55)) * Basis(Vector3.UP, turn * PI / 2 + 0.4)
		var depth := PackedFloat32Array()
		depth.resize(GRID * GRID)
		depth.fill(-INF)
		var hit := PackedByteArray()
		hit.resize(GRID * GRID)
		var box := AABB(view * (tris[0][0] as Vector3), Vector3.ZERO)
		for t: Array in shown:
			for k in 3:
				box = box.expand(view * (t[k] as Vector3))
		var cell := maxf(box.size.x, box.size.y) / (GRID - 1)
		for i in shown.size():
			var t: Array = shown[i]
			var p: Array[Vector2] = []
			var z := Vector3.ZERO
			for k in 3:
				var v := view * (t[k] as Vector3) - box.position
				p.append(Vector2(v.x, v.y) / cell)
				z[k] = v.z
			var area := (p[1] - p[0]).cross(p[2] - p[0])
			# The back of a flat leaf isn't drawn, and there is always something solid behind it.
			if absf(area) < 0.0001 or (t[4] and area > 0.0):
				continue
			var low := p[0].min(p[1]).min(p[2]).ceil()
			var high := p[0].max(p[1]).max(p[2]).floor()
			for y in range(int(low.y), int(high.y) + 1):
				for x in range(int(low.x), int(high.x) + 1):
					var at := Vector2(x, y)
					var u := (p[2] - p[1]).cross(at - p[1]) / area
					var v := (p[0] - p[2]).cross(at - p[2]) / area
					if u < 0.0 or v < 0.0 or u + v > 1.0:
						continue
					var d := u * z.x + v * z.y + (1.0 - u - v) * z.z
					if area > 0.0:
						d -= 0.001  # where two faces touch, the one facing the camera is drawn
					if d > depth[y * GRID + x]:
						depth[y * GRID + x] = d
						hit[y * GRID + x] = 0 if i >= tris.size() else 1 + int(t[3]) + (4 if area > 0.0 else 0)
		for h in hit:
			seen += int(h > 0)
			team += int(h & 3 == 2)
			inside_out += int(h & 4 != 0)
	# A few pixels are rounding on shared edges, or creases in tightly curved leaves.
	_expect(inside_out < seen * 0.01, "%.1f%% inside out" % (100.0 * inside_out / seen))
	return float(team) / seen
