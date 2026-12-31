extends RefCounted
## Dwarven towers climb out of the ground on their legs, and kneel back into it.

const DT := 1.0 / 60.0
const PAIRS := {&"dwarf_stonebreaker_cannon": &"dwarf_stonebreaker_cannon_mobile", &"dwarf_stormhammer_battery": &"dwarf_stormhammer_battery_mobile"}


func _gun(view: EntityView) -> Vector3:
	return view._uprooting.walker.position + view._uprooting.walker.find_child("Turret", true, false).position


## Runs a whole change. Gives the height of the gun and of the footing at every step, and how often the ground shook.
func _run(view: EntityView) -> Dictionary:
	var seen := {gun = [], footing = [], shocks = 0}
	for i in roundi(Fortress.CHANGE_SECONDS / DT):
		seen.shocks += int(view.set_change(true, false, DT) > 0.0)
		view.animate(DT, 0.7)
		seen.gun.append(_gun(view).y)
		seen.footing.append(view._uprooting.footing.position.y)
	return seen


func test_a_tower_climbs_out_of_its_footing(t: T) -> void:
	var defs := Defs.load_all()
	for tower: StringName in PAIRS:
		var view := EntityView.make(tower, defs, 0)
		var walker := EntityView.make(PAIRS[tower], defs, 0)
		var low := view._turret.position.y
		var high := walker._turret.position.y
		var seen := _run(view)
		t.near(seen.gun[0], low, 0.03, "%s's gun starts where it stood" % tower)
		t.near(seen.gun[-1], high, 0.03, "and ends on its legs")
		t.ok(seen.gun.min() < low - 0.01, "it braces first")
		t.ok(seen.gun.max() > high + 0.01, "and overshoots before it settles")
		t.eq(seen.shocks, 3, "in three heaves")
		var slips := 0
		for i in range(2, seen.gun.size()):
			slips += int(seen.gun[i] < seen.gun[i - 1] and seen.gun[i - 1] >= seen.gun[i - 2])
		t.ok(slips >= 3, "slipping back between them, %d times" % slips)
		var most := 0.0
		for i in range(1, seen.gun.size()):
			most = maxf(most, absf(seen.gun[i] - seen.gun[i - 1]) / DT)
		t.ok(most < 2.0, "without jumping, %.1f m/s at most" % most)
		var top := (view.find_child("Body", true, false) as MeshInstance3D).get_aabb().end.y
		t.ok(seen.footing[-1] < -top, "the stones end up underground")
		view.free()
		walker.free()


func test_a_walker_kneels_back_into_the_ground(t: T) -> void:
	var defs := Defs.load_all()
	for tower: StringName in PAIRS:
		var view := EntityView.make(PAIRS[tower], defs, 0)
		var high := view._turret.position.y
		var low := EntityView.make(tower, defs, 0)
		var seen := _run(view)
		t.near(seen.gun[0], high, 0.03, "%s starts on its legs" % PAIRS[tower])
		t.near(seen.gun[-1], low._turret.position.y, 0.03, "and ends at the height of the tower")
		t.near(seen.footing[-1], 0.0, 0.005, "with its stones around it")
		t.ok(seen.footing[0] < -0.5, "which were underground")
		view.free()
		low.free()


func test_a_change_that_fails_leaves_everything_as_it_was(t: T) -> void:
	var view := EntityView.make(&"dwarf_stonebreaker_cannon", Defs.load_all(), 0)
	view.set_change(true, false, 1.0)
	t.ok(not view._turret.get_parent().visible, "one gun at a time")
	view.set_change(false, false, DT)
	t.ok(view._uprooting == null and view._turret.get_parent().visible, "the tower is back")
	view.free()


func test_an_iron_golem_digs_its_feet_in(t: T) -> void:
	var view := EntityView.make(&"dwarf_iron_golem", Defs.load_all(), 0)
	for i in roundi(Fortress.CHANGE_SECONDS / DT):
		view.set_change(true, false, DT)
	view.set_change(false, true, DT)
	view.set_progress(1.0)
	t.near(view._body.position.y, -EntityView.DUG_IN, 0.001, "shin-deep")
	for i in roundi(Fortress.CHANGE_SECONDS / DT):
		view.set_change(true, true, DT)
	view.set_change(false, false, DT)
	view.set_progress(1.0)
	t.near(view._body.position.y, 0.0, 0.001, "and pulls them out")
	view.free()


func test_the_walker_goes_on_where_the_tower_left_off(t: T) -> void:
	var defs := Defs.load_all()
	var tower := EntityView.make(&"dwarf_stonebreaker_cannon", defs, 0)
	for i in 120:
		tower.animate(DT, 2.0)
	var walker := EntityView.make(&"dwarf_stonebreaker_cannon_mobile", defs, 0)
	walker.take_over(tower)
	walker.animate(DT, 2.0)
	t.near(walker._heading, 2.0, 0.02, "it doesn't spin round")
	tower.free()
	walker.free()
