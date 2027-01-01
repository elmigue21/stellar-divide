class_name Machines
extends RefCounted
## Plain stand-ins for the workers' models, with the parts that docs/animation-standard.md asks for.


## A view that wears a stand-in, for "human", "dwarf", "elf" or "drone".
static func view(race: String) -> EntityView:
	var worker := EntityView.new()
	worker.radius = 0.4
	worker.wear(make(race), Defs.load_all(true).unit(&"human_engineer_drone" if race == "drone" else StringName("%s_worker" % race)))
	worker._ring = worker._extra(EntityView._ring_mesh(0.55), EntityView.material(Color.WHITE, true), Vector3(0, 0.06, 0))
	return worker


static func make(race: String) -> Node3D:
	if race == "drone":
		return _drone()
	var model := Node3D.new()
	var plate := EntityView.material({"human": Color("d8dee6"), "dwarf": Color("6b5a48"), "elf": Color("e6dcc0")}[race])
	var dark := EntityView.material(Color("33363c"))
	var glow := EntityView.material({"human": Color("ffb040"), "dwarf": Color("ff8a20"), "elf": Color("40e070")}[race])
	if race == "elf":
		var shell := _add(model, "Body", _ball(Vector3(0.9, 0.26, 0.5)), plate, Vector3(0, 0.55, 0))
		_add(shell, "Core", _ball(Vector3(0.45, 0.3, 0.26)), glow, Vector3(0.05, 0.1, 0))
		for side: float in [-1.0, 1.0]:
			for i in 2:
				var fin := _add(model, "Fin_%s%d" % ["L" if side < 0.0 else "R", i + 1], null, plate, Vector3(0.2 - 0.35 * i, 0.55, 0.18 * side))
				_add(fin, "Blade", EntityView._box(Vector3(0.14, 0.03, 0.4)), plate, Vector3(-0.08, -0.06, 0.2 * side))
		_add(model, "Siphon", null, plate, Vector3(0.48, 0.5, 0))
		_add(model, "Bed", null, plate, Vector3(-0.3, 0.6, 0))
		return model
	var body := _add(model, "Body", EntityView._box(Vector3(0.95, 0.2, 0.5)), plate, Vector3(0, 0.2, 0))
	_add(body, "Cab", EntityView._box(Vector3(0.4, 0.26, 0.44)), plate, Vector3(0.18, 0.23, 0))
	_add(body, "Window", EntityView._box(Vector3(0.06, 0.12, 0.36)), glow, Vector3(0.37, 0.25, 0))
	for side: float in [-1.0, 1.0]:
		var hand := "L" if side < 0.0 else "R"
		if race == "dwarf":
			_add(model, "Track%s" % hand, EntityView._box(Vector3(0.95, 0.3, 0.16)), dark, Vector3(0, 0.15, 0.34 * side))
		else:
			for front in 2:
				var wheel := _add(model, "Wheel_%s%s" % ["BF"[front], hand], null, dark, Vector3(-0.32 + 0.64 * front, 0.2, 0.34 * side))
				var tyre := _add(wheel, "Tyre", EntityView._cylinder(0.2, 0.2, 0.15), dark, Vector3.ZERO)
				tyre.rotation.x = PI / 2
				_add(wheel, "Mark", EntityView._box(Vector3(0.3, 0.05, 0.17)), plate, Vector3.ZERO)
	_add(model, "Bed", null, plate, Vector3(-0.3, 0.4, 0))
	var arm := _add(model, "Arm", null, dark, Vector3(0.45, 0.38, 0))
	arm.rotation.z = 0.5
	_add(arm, "Bone", EntityView._box(Vector3(0.3, 0.09, 0.09)), dark, Vector3(0.15, 0, 0))
	var fore := _add(arm, "Fore", null, dark, Vector3(0.3, 0, 0))
	fore.rotation.z = -1.0
	_add(fore, "Bone", EntityView._box(Vector3(0.24, 0.07, 0.07)), dark, Vector3(0.12, 0, 0))
	var tool := _add(fore, "Tool", null, dark, Vector3(0.24, 0, 0))
	if race == "dwarf":
		var drill := _add(tool, "Drill", null, dark, Vector3.ZERO)
		_add(drill, "Point", EntityView._cylinder(0.0, 0.13, 0.32), glow, Vector3(0.14, 0, 0)).rotation.z = -PI / 2
		_add(drill, "Fluke", EntityView._box(Vector3(0.12, 0.3, 0.05)), dark, Vector3(0.03, 0, 0))
		_add(_add(model, "Winch", null, dark, Vector3(0.5, 0.2, 0)), "Drum", EntityView._cylinder(0.08, 0.08, 0.26), dark, Vector3.ZERO).rotation.x = PI / 2
	else:
		for side: float in [-1.0, 1.0]:
			var claw := _add(tool, "Claw%s" % ("L" if side < 0.0 else "R"), null, dark, Vector3(0, 0, 0.04 * side))
			_add(claw, "Finger", EntityView._box(Vector3(0.2, 0.06, 0.035)), plate, Vector3(0.1, 0, 0))
	return model


## Everything in one body whose own zero is on the ground, carried by four fans.
static func _drone() -> Node3D:
	var model := Node3D.new()
	var plate := EntityView.material(Color("d8dee6"))
	var body := _add(model, "Body", _ball(Vector3(0.7, 0.4, 0.5)), plate, Vector3.ZERO)
	var hull := ArrayMesh.new()
	var tool := SurfaceTool.new()
	tool.append_from((body as MeshInstance3D).mesh, 0, Transform3D(Basis.IDENTITY, Vector3(0, 0.7, 0)))
	tool.commit(hull)
	(body as MeshInstance3D).mesh = hull
	for i in 4:
		_add(model, "Rotor_%d" % (i + 1), EntityView._box(Vector3(0.4, 0.02, 0.05)), plate, Vector3(0.35 - 0.7 * (i / 2), 0.94, -0.39 + 0.78 * (i % 2)))
	var arm := _add(model, "Arm", null, plate, Vector3(0.2, 0.6, 0))
	var fore := _add(arm, "Fore", null, plate, Vector3(0.24, 0, 0))
	_add(fore, "Tool", null, plate, Vector3(0.15, -0.2, 0))
	return model


static func _add(parent: Node3D, title: String, mesh: Mesh, paint: Material, at: Vector3) -> Node3D:
	var part := Node3D.new() if mesh == null else MeshInstance3D.new()
	if mesh != null:
		(part as MeshInstance3D).mesh = mesh
		mesh.surface_set_material(0, paint)
	part.name = title
	part.position = at
	parent.add_child(part)
	return part


static func _ball(size: Vector3) -> SphereMesh:
	var ball := SphereMesh.new()
	ball.radius = size.x / 2.0
	ball.height = size.y
	return ball


static func _swap_wheels_for_legs(model: Node3D) -> void:
	var shell := EntityView.material(Color("2f6a5c"))
	for wheel: Node in model.find_children("Wheel_*", "", true, false):
		wheel.get_parent().remove_child(wheel)
		wheel.free()
	for side: float in [-1.0, 1.0]:
		for i in 3:
			var hand := "%s%d" % ["L" if side < 0.0 else "R", i + 1]
			var leg := _add(model, "Leg_" + hand, EntityView._box(Vector3(0.06, 0.06, 0.06)), shell, Vector3(0.3 - 0.3 * i, 0.3, 0.25 * side))
			var shin := _add(leg, "Shin_" + hand, EntityView._box(Vector3(0.05, 0.05, 0.05)), shell, Vector3(0.1 - 0.1 * i, 0.3, 0.4 * side))
			_add(shin, "Foot_" + hand, null, shell, Vector3(0.1 - 0.1 * i, -0.6, 0.3 * side))


## A siege vehicle on wheels with a gun, or with a throwing arm that lies back.
static func siege(pose: String, cooldown := 3.0, crawls := false) -> EntityView:
	var model := make("human")
	if crawls:
		_swap_wheels_for_legs(model)
	for spare: String in ["Arm", "Bed"]:
		var part := model.find_child(spare, true, false)
		part.get_parent().remove_child(part)
		part.free()
	var plate := EntityView.material(Color("d8dee6"))
	var turret := _add(model, "Turret", EntityView._box(Vector3(0.5, 0.2, 0.5)), plate, Vector3(0, 0.5, 0))
	var gun := _add(turret, "Barrel", null, plate, Vector3(0.1, 0.2, 0))
	var way := -1.0 if pose == "catapult" else 1.0
	_add(gun, "Tube", EntityView._box(Vector3(1.2, 0.12, 0.12)), plate, Vector3(0.6 * way, 0, 0))
	_add(gun, "Muzzle_1", null, plate, Vector3(1.2 * way, 0, 0))
	var defs := Defs.load_all(true)
	var view := EntityView.new()
	view.radius = 1.0
	view.weapon = {"pose": pose, "shot": "lob" if pose == "catapult" else "shell", "color": "ffffff", "speed": 15, "burst": "rock"}
	var def := defs.unit(&"human_howitzer").duplicate()
	def.cooldown = cooldown
	view.wear(model, def)
	view._ring = view._extra(EntityView._ring_mesh(1.0), EntityView.material(Color.WHITE, true), Vector3(0, 0.06, 0))
	return view
