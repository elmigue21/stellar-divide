extends RefCounted

const HALL := &"human_command_nexus"
const WORKER := &"human_worker"
const VANGUARD := &"human_vanguard"
const HERE := Vector2(20, 20)


func _make() -> Selection:
	var state := ClientState.new(96)
	var list := [[1, VANGUARD, 0, true], [2, WORKER, 0, true], [3, HALL, 0, true], [4, HALL, 0, false],
			[5, VANGUARD, 1, true], [6, &"human_rally_flag", 0, true], [7, VANGUARD, 2, true], [8, &"deposit", -1, true]]
	for item: Array in list:
		state.apply(&"event", {type = &"show", id = item[0], def = item[1], side = item[2],
				pos = Vector2(item[0], 5), finished = item[3]})
	var sides := [{name = "A", team = 0}, {name = "B", team = 1}, {name = "C", team = 0}]
	return Selection.new(state, Defs.load_all(), sides, 0)


func test_right_click(t: T) -> void:
	var s := _make()
	s.pick([1, 2])
	t.eq(s.order_for_click(5, HERE), {type = &"attack", units = [1, 2], target = 5, pos = s.state.entities[5].pos},
			"enemy: attack")
	t.eq(s.order_for_click(-1, HERE), {type = &"move", units = [1, 2], pos = HERE}, "ground: move")
	t.eq(s.order_for_click(7, HERE).type, &"move", "ally: move")
	t.eq(s.order_for_click(8, HERE).type, &"gather", "deposit with a worker: mine it")
	t.eq(s.order_for_click(4, HERE), {type = &"join", units = [1, 2], target = 4}, "own site with a worker: help build")
	s.pick([1])
	t.eq(s.order_for_click(4, HERE).type, &"move", "own site without workers: move")
	s.pick([3])
	t.eq(s.order_for_click(-1, HERE), {type = &"rally", units = [3], pos = HERE}, "building: rally point")
	t.eq(s.order_for_click(6, HERE), {type = &"rally", units = [3], pos = Vector2(6, 5)}, "building on flag: rally there")
	s.pick([])
	t.eq(s.order_for_click(-1, HERE), {}, "nothing selected: nothing")
	s.pick([5])
	t.eq(s.order_for_click(-1, HERE), {}, "enemies take no orders")


func test_box(t: T) -> void:
	var s := _make()
	s.pick_box([1, 2, 3, 5, 6, 7])
	t.eq(s.ids, [1, 2], "own units only")
	s.pick_box([3, 5])
	t.eq(s.ids, [3], "own buildings when no units")
	s.pick_box([5])
	t.eq(s.ids, [], "never enemies")


func test_dead_leave_selection_and_groups(t: T) -> void:
	var s := _make()
	s.pick([1, 2])
	s.save_group(1)
	s.state.apply(&"event", {type = &"died", id = 1})
	t.eq(s.ids, [2], "selection")
	s.pick([])
	s.recall_group(1)
	t.eq(s.ids, [2], "group")
	s.recall_group(5)
	t.eq(s.ids, [2], "an empty group changes nothing")


func test_why_not(t: T) -> void:
	var s := _make()
	s.state.own = {minerals = 100.0, upgrades = [], buildings = {}}
	t.eq(s.why_not(&"human_extraction_refinery"), "", "affordable")
	t.eq(s.why_not(&"human_war_academy"), "Not enough minerals.", "too dear")
	t.ok(s.why_not(&"human_bastion_turret").begins_with("Needs a War Academy or Ballistics Foundry"), "missing building")
	t.ok(s.why_not(&"human_weapons_2").begins_with("Needs Weapons I"), "missing upgrade")


## A selection with one of each: id 1 upwards, all mine and finished.
func _mine(defs: Array[StringName]) -> Selection:
	var s := _make()
	s.state.entities.clear()
	for i in defs.size():
		s.state.apply(&"event", {type = &"show", id = i + 1, def = defs[i], side = 0, pos = Vector2(i, 5), finished = true})
	s.pick(range(1, defs.size() + 1))
	return s


func test_what_can_detach_or_anchor(t: T) -> void:
	var s := _mine([&"dwarf_stonebreaker_cannon", &"dwarf_stormhammer_battery_mobile", &"dwarf_iron_golem",
			&"dwarf_iron_golem", &"dwarf_ironguard", &"dwarf_runebound_hall"])
	s.state.entities[4].anchored = true
	t.eq(s.can_detach(), [1, 4], "standing towers and dug-in golems")
	t.eq(s.can_anchor(), [2, 3], "walking towers and free golems")
	s.state.entities[1].changing = true
	s.state.entities[2].changing = true
	t.eq([s.can_detach(), s.can_anchor()], [[4], [3]], "not while busy changing")


func test_who_can_drop(t: T) -> void:
	var s := _mine([&"orc_gorefang", &"orc_crusher", &"orc_stomper", &"orc_bloodpit"])
	t.eq(s.can_drop(), [1], "light infantry only")
	s.state.own = {upgrades = [&"orc_heavy_pods"], minerals = 500.0, drop_wait = 0.0}
	t.eq(s.can_drop(), [1, 2], "heavies after the upgrade")
	t.eq(s.why_not_drop(), "", "ready")
	s.state.own.drop_wait = 12.3
	t.eq(s.why_not_drop(), "The next drop is ready in 13 s.", "waiting")
	s.state.own = {minerals = 50.0, drop_wait = 0.0}
	t.eq(s.why_not_drop(), "Not enough minerals.", "too poor")


func test_a_drop_finds_its_own_squad(t: T) -> void:
	var s := _mine([&"orc_warlords_landing"])
	s.pick([])
	t.eq(s.can_drop(), [], "nobody there")
	t.ok(s.why_not_drop().contains("Warlord's Landing"), "and it says so")
	for i in 12:
		s.state.apply(&"event", {type = &"show", id = 50 + i, def = &"orc_gretchin_raider", side = 0,
				pos = s.state.entities[1].pos + Vector2(3.0 + i * 0.5, 0), finished = true})
	s.state.apply(&"event", {type = &"show", id = 80, def = &"orc_gretchin_raider", side = 0,
			pos = s.state.entities[1].pos + Vector2(40, 0), finished = true})
	t.eq(s.can_drop(), range(50, 50 + Drops.SQUAD), "the eight nearest")
	s.pick([80])
	t.eq(s.can_drop(), [80], "but whoever is selected goes first")
