extends RefCounted
## What flies: aircraft and winged creatures, on plain stand-ins with the parts that docs/animation-standard.md asks for.

const DT := 1.0 / 60.0


## A view that wears a stand-in, whatever model there may be.
func _view(def_id: StringName) -> EntityView:
	var defs := Defs.load_all()
	var view := EntityView.new()
	view._race = defs.unit(def_id).race
	view.weapon = defs.weapon(def_id)
	view.radius = Entity.radius_of(defs.unit(def_id))
	view.wear(FlyerMotion.stand_in(defs.unit(def_id), EntityView.material(Color.RED), EntityView.material(Color.GRAY)), defs.unit(def_id))
	view._ring = view._extra(EntityView._ring_mesh(0.55), EntityView.material(Color.WHITE, true), Vector3.ZERO)
	view.set_progress(1.0)
	return view


func _run(view: EntityView, seconds: float, speed: float, turn := 0.0, each := Callable()) -> void:
	var facing := 0.0
	for i in roundi(seconds / DT):
		facing += turn * DT
		view.position += Vector3(cos(facing), 0, sin(facing)) * speed * DT
		view.animate(DT, facing)
		if each.is_valid():
			each.call()


func _part(view: EntityView, title: String) -> Node3D:
	return view.find_child(title, true, false)


func test_it_flies_above_the_ground(t: T) -> void:
	for id: StringName in [&"human_interceptor", &"elf_sporewing", &"orc_dreadzepplin"]:
		var view := _view(id)
		_run(view, 1.0, 3.0)
		t.ok(view.motion is FlyerMotion, "%s flies" % id)
		t.ok(view.chest().y > FlyerMotion.HEIGHT, "%s is up in the air, %.1f" % [id, view.chest().y])
		t.ok(view.muzzle().y > FlyerMotion.HEIGHT - 0.5, "%s shoots from up there" % id)
		t.near(view.position.y, 0.0, 0.001, "%s: its place is still told on the ground" % id)
		view.free()


func test_it_leans_into_its_turns(t: T) -> void:
	var view := _view(&"human_interceptor")
	_run(view, 1.0, 6.0)
	t.near(_part(view, "Body").basis.y.z, 0.0, 0.12, "level when flying straight")
	_run(view, 0.7, 6.0, 1.5)
	t.ok(_part(view, "Body").basis.y.z > 0.15, "the top leans to the right in a right turn, %.2f" % _part(view, "Body").basis.y.z)
	view.free()


func test_wings_beat_on_creatures_and_flex_on_machines(t: T) -> void:
	var reach := {}
	for id: StringName in [&"elf_skyreaver", &"human_interceptor"]:
		var view := _view(id)
		var span := [INF, -INF]
		_run(view, 2.0, 0.0, 0.0, func() -> void:
			var up := (_part(view, "Body").basis.inverse() * _part(view, "WingR").basis).z.y
			span[0] = minf(span[0], up)
			span[1] = maxf(span[1], up))
		reach[id] = span[1] - span[0]
		var left := (_part(view, "Body").basis.inverse() * _part(view, "WingL").basis).z.y
		var right := (_part(view, "Body").basis.inverse() * _part(view, "WingR").basis).z.y
		t.near(left, -right, 0.01, "%s: both sides together" % id)
		view.free()
	t.ok(reach[&"elf_skyreaver"] > 0.5, "a creature beats them, %.2f" % reach[&"elf_skyreaver"])
	t.ok(reach[&"human_interceptor"] < 0.15, "a machine doesn't, %.2f" % reach[&"human_interceptor"])


func test_fans_and_propellers_spin(t: T) -> void:
	var view := _view(&"human_thunderhawk")
	_run(view, 0.5, 0.0)
	var before := _part(view, "Rotor_1").basis
	_run(view, DT, 0.0)
	t.ok(before.x.angle_to(_part(view, "Rotor_1").basis.x) > 0.2, "fans turn while it hangs still")
	view.free()
	view = _view(&"orc_dreadzepplin")
	_run(view, 0.5, 2.0)
	before = _part(view, "Prop_1").basis
	_run(view, DT, 2.0)
	t.ok(before.y.angle_to(_part(view, "Prop_1").basis.y) > 0.2, "so do propellers")
	view.free()


func test_shots_leave_its_muzzles_in_turn(t: T) -> void:
	var view := _view(&"human_interceptor")
	_run(view, 0.2, 0.0)
	t.ok(view.muzzle(0).distance_to(view.muzzle(1)) > 0.1, "two guns")
	t.ok(view.muzzle(0).distance_to(view.muzzle(2)) < 0.01, "one after the other")
	view.free()


func test_a_blow_kicks_it_back(t: T) -> void:
	var view := _view(&"human_thunderhawk")
	_run(view, 1.0, 0.0)
	var least := [0.0]
	view.attacked()
	_run(view, 0.8, 0.0, 0.0, func() -> void: least[0] = minf(least[0], _part(view, "Body").get_parent().position.x + _part(view, "Body").position.x))
	t.ok(least[0] < -0.05, "pushed back by its own rockets, %.2f" % least[0])
	view.free()


func test_it_falls_out_of_the_sky(t: T) -> void:
	for id: StringName in [&"human_interceptor", &"elf_sporewing", &"dwarf_iron_leviathan"]:
		var view := _view(id)
		_run(view, 1.0, 3.0)
		view.die()
		var hits := [0]
		var middle := func() -> float: return view.on_model(view._model.transform.affine_inverse() * view.motion.on_body(Vector3(0, view.height * 0.45, 0))).y
		_run(view, 0.3, 0.0)
		t.ok(middle.call() > 2.0, "%s: still falling" % id)
		_run(view, UnitMotion.FALL - 0.2, 0.0, 0.0, func() -> void:
			if view.motion.has_crashed():
				hits[0] += 1)
		t.eq(hits[0], 1, "%s: hits the ground once" % id)
		t.ok(middle.call() < view.height * 0.8 and middle.call() > 0.0, "%s: lies there, %.2f" % [id, middle.call()])
		_run(view, UnitMotion.SINK, 0.0)
		t.ok(view.is_gone(), "%s: and is gone" % id)
		view.free()


func test_a_ray_without_wing_parts_still_waves(t: T) -> void:
	var view := EntityView.make(&"alien_ray", Defs.load_all(), -1)
	_run(view, 0.5, 2.0)
	var bend: Vector4 = _part(view, "Body").get_instance_shader_parameter("bend")
	t.eq(bend.w, 7.0, "its sides are bent")
	view.free()


func test_new_ones_climb_from_the_ground(t: T) -> void:
	var view := _view(&"human_interceptor")
	view.climb(0.0)
	t.near(view.lift, 0.0, 0.01, "starts on the pad")
	view.climb(5.0)
	t.near(view.lift, FlyerMotion.HEIGHT, 0.01, "and gets up there")
	view.free()
