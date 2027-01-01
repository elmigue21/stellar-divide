extends RefCounted

const DT := 1.0 / 60.0
const ROLES := ["town_hall", "melee", "ranged", "upgrade", "heavy", "mech", "air", "hangar", "vehicle"]


func _run(view: EntityView, seconds: float, working: bool, each := Callable()) -> void:
	for i in roundi(seconds / DT):
		view.animate(DT, 0.0, working)
		if each.is_valid():
			each.call()


func test_players_are_told_who_is_training(t: T) -> void:
	var sim := World.make()
	sim.sides[0].ore = 1000
	var barracks := sim.spawn(&"human_war_academy", 0, Vector2(30.5, 30.5))
	var told := func() -> bool: return Snapshot.decode(Snapshot.encode(1, [barracks], 96)[0], 96).entries[0].working
	World.run(sim, 0.2)
	t.ok(not told.call(), "quiet with nothing to do")
	sim.issue(0, {type = &"train", target = barracks.id, def = &"human_vanguard"})
	World.run(sim, 0.2)
	t.ok(told.call(), "at work")
	World.run(sim, 9.0)
	t.ok(told.call(), "to the end")
	World.run(sim, 1.2)
	t.ok(not told.call(), "then quiet again")


func test_instant_training_shows_for_a_moment(t: T) -> void:
	var sim := World.make()
	sim.practice = true
	for what in Practice.HELPS:
		sim.issue(0, {type = &"help", what = what, on = true})
	var barracks := sim.spawn(&"human_war_academy", 0, Vector2(30.5, 30.5))
	sim.issue(0, {type = &"train", target = barracks.id, def = &"human_vanguard"})
	World.run(sim, 0.2)
	t.eq(World.of(sim, 0, &"human_vanguard").size(), 1, "the soldier is out at once")
	World.run(sim, 0.8)
	t.ok(barracks.working, "the building is still seen working")
	World.run(sim, 2.0)
	t.ok(not barracks.working, "but not for long")


func test_cut_off_buildings_stand_still(t: T) -> void:
	var sim := World.make(2, [], [&"elf", &"human"])
	var grove := sim.spawn(&"elf_thorn_sanctuary", 0, Vector2(60.5, 60.5))
	grove.queue.append({def = &"elf_thornling", left = 10.0, upgrade = false})
	World.run(sim, 3.0)
	t.ok(not grove.connected and not grove.working, "nothing grows without roots")


func test_every_building_that_trains_comes_alive(t: T) -> void:
	var defs := Defs.load_all()
	for id: StringName in defs.buildings:
		var view := EntityView.make(id, defs, 0)
		if not defs.building(id).role in ROLES:
			t.ok(view.workshop == null, "%s trains nobody" % id)
			view.free()
			continue
		_run(view, 1.0, false)
		var rest: Transform3D = view._model.transform
		var shop: Workshop = view.workshop
		t.ok(shop != null and not shop.is_busy() and shop.glow == 0.0, "%s is quiet at first" % id)
		var seen := {moved = 0.0, dim = INF, bright = 0.0, puffs = false, wild = 0.0}
		_run(view, 4.0, true, func() -> void:
			seen.moved = maxf(seen.moved, _apart(view._model.transform, rest))
			seen.wild = maxf(seen.wild, view._model.transform.origin.distance_to(rest.origin))
			if shop.strength > 0.95:
				seen.dim = minf(seen.dim, shop.glow)
			seen.bright = maxf(seen.bright, shop.glow)
			seen.puffs = seen.puffs or shop.is_busy())
		t.ok(seen.puffs, "%s gives off something" % id)
		t.ok(seen.bright > seen.dim + 0.3, "%s: its lights beat, from %.2f to %.2f" % [id, seen.dim, seen.bright])
		t.ok(seen.moved > 0.002, "%s moves" % id)
		t.ok(seen.wild < 0.12, "%s stays where it stands" % id)
		_run(view, 3.0, false)
		t.ok(_apart(view._model.transform, rest) < 0.0001 and shop.glow == 0.0 and not shop.is_busy(), "%s settles again" % id)
		view.free()


func _apart(a: Transform3D, b: Transform3D) -> float:
	return a.origin.distance_to(b.origin) + (a.basis.x - b.basis.x).length() + (a.basis.y - b.basis.y).length()


func test_neighbours_keep_their_own_light(t: T) -> void:
	var defs := Defs.load_all()
	var one := EntityView.make(&"dwarf_titanforge", defs, 0)
	var other := EntityView.make(&"dwarf_titanforge", defs, 0)
	_run(one, 2.0, true)
	var lit := _brightest(one)
	t.ok(lit > _brightest(other) + 0.1, "only the one at work is lit up")
	_run(one, 3.0, false)
	t.near(_brightest(one), _brightest(other), 0.001, "and goes back")
	one.free()
	other.free()


func _brightest(view: EntityView) -> float:
	var most := 0.0
	for part: MeshInstance3D in view._model.find_children("*", "MeshInstance3D", true, false):
		for i in part.mesh.get_surface_count():
			var paint := part.get_active_material(i) as BaseMaterial3D
			if paint != null and paint.emission_enabled:
				most = maxf(most, paint.emission_energy_multiplier)
	return most


func test_the_fallen_stop_working(t: T) -> void:
	var view := EntityView.make(&"orc_scrapworks", Defs.load_all(), 0)
	_run(view, 1.0, true)
	view.die()
	_run(view, 1.2, true)
	t.ok(not view.workshop.is_busy(), "its fires are out")
	view.free()
