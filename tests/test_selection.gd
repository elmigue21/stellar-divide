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
	s.state.own = {ore = 100.0, upgrades = [], buildings = {}}
	t.eq(s.why_not(&"human_extraction_refinery"), "", "affordable")
	t.eq(s.why_not(&"human_war_academy"), "Not enough Ore.", "too dear")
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
	s.state.own = {upgrades = [&"orc_heavy_pods"], ore = 500.0, drop_wait = 0.0}
	t.eq(s.can_drop(), [1, 2], "heavies after the upgrade")
	t.eq(s.why_not_drop(), "", "ready")
	s.state.own.drop_wait = 12.3
	t.eq(s.why_not_drop(), "The next drop is ready in 13 s.", "waiting")
	s.state.own = {ore = 50.0, drop_wait = 0.0}
	t.eq(s.why_not_drop(), "Not enough Ore.", "too poor")


func test_a_drop_finds_its_own_squad(t: T) -> void:
	var s := _mine([&"orc_warlords_landing"])
	s.pick([])
	t.eq(s.can_drop(), [], "nobody there")
	t.ok(s.why_not_drop().contains("War Camp"), "and it says so")
	for i in 12:
		s.state.apply(&"event", {type = &"show", id = 50 + i, def = &"orc_gretchin_raider", side = 0,
				pos = s.state.entities[1].pos + Vector2(3.0 + i * 0.5, 0), finished = true})
	s.state.apply(&"event", {type = &"show", id = 80, def = &"orc_gretchin_raider", side = 0,
			pos = s.state.entities[1].pos + Vector2(40, 0), finished = true})
	t.eq(s.can_drop(), range(50, 50 + Drops.SQUAD), "the eight nearest")
	s.pick([80])
	t.eq(s.can_drop(), [80], "but whoever is selected goes first")


func test_whole_army(t: T) -> void:
	var s := _mine([VANGUARD, WORKER, HALL, &"human_atlas"])
	s.state.apply(&"event", {type = &"show", id = 90, def = VANGUARD, side = 2, pos = HERE, finished = true})
	s.pick([])
	s.pick_army()
	t.eq(s.ids, [1, 4], "troops, but no workers, buildings or allies")


func test_groups_grow(t: T) -> void:
	var s := _mine([VANGUARD, WORKER, HALL])
	s.pick([1])
	s.save_group(3)
	s.pick([1, 3])
	s.grow_group(3)
	s.pick([])
	t.ok(s.recall_group(3), "there is one")
	t.eq(s.ids, [1, 3], "units and buildings, nobody twice")
	s.pick([2])
	s.save_group(3)
	s.recall_group(3)
	t.eq(s.ids, [2], "saving again starts afresh")
	s.grow_group(7)
	s.pick([])
	s.recall_group(7)
	t.eq(s.ids, [2], "growing an empty group starts one")
	t.ok(not s.recall_group(8), "nothing there")


func test_middle_is_somebody(t: T) -> void:
	var s := _mine([VANGUARD, VANGUARD, VANGUARD])
	s.state.entities[1].pos = Vector2(10, 10)
	s.state.entities[2].pos = Vector2(12, 10)
	s.state.entities[3].pos = Vector2(90, 10)
	t.eq(s.middle(), Vector2(12, 10), "whoever is nearest to the average")
	s.pick([])
	t.eq(s.middle(), Vector2.INF, "nobody, nowhere")


func test_cycling_kinds(t: T) -> void:
	var s := _mine([VANGUARD, &"human_atlas", VANGUARD, WORKER])
	t.eq(s.lead(), 2, "the costliest leads")
	s.next_kind()
	t.eq(s.state.entities[s.lead()].def_id, VANGUARD, "then the next")
	t.eq(s.ids.size(), 4, "everyone stays selected")
	s.next_kind()
	s.next_kind()
	t.eq(s.lead(), 2, "and round again")
	s.next_kind()
	s.pick([1, 2])
	t.eq(s.lead(), 2, "a new selection starts afresh")
	var d := _mine([&"dwarf_iron_golem", &"dwarf_stormhammer_battery_mobile"])
	t.eq(d.can_anchor(), [1, 2], "skills are for all")
	d.next_kind()
	t.eq(d.can_anchor().size(), 1, "until one kind is chosen")


func test_who_can_be_guarded(t: T) -> void:
	var s := _make()
	t.ok(s.can_guard(2) and s.can_guard(3), "my own units and buildings")
	t.ok(s.can_guard(7), "allies")
	t.ok(not s.can_guard(5) and not s.can_guard(8) and not s.can_guard(6) and not s.can_guard(-1), "not enemies, deposits, flags or nothing")


func test_bases_in_turn(t: T) -> void:
	var s := _mine([HALL, VANGUARD, HALL])
	t.eq([s.next_base(), s.next_base(), s.next_base()], [Vector2(0, 5), Vector2(2, 5), Vector2(0, 5)], "one after another")
	var none := _mine([VANGUARD])
	t.eq(none.next_base(), Vector2.INF, "none")


func test_how_many_to_queue(t: T) -> void:
	var s := _mine([&"human_war_academy"])
	s.state.own = {ore = 100000.0, corepower = 0.0, army = 0, supply = 80, workers = 0, buildings = {1: {queue = []}}}
	t.eq(s.how_many(1, VANGUARD), 5, "a whole queue")
	s.state.own.buildings[1].queue = [1, 2, 3]
	t.eq(s.how_many(1, VANGUARD), 2, "what is left of it")
	s.state.own.ore = float(s.defs.unit(VANGUARD).cost)
	t.eq(s.how_many(1, VANGUARD), 1, "what can be paid")
	s.state.own = {ore = 100000.0, corepower = 0.0, army = 58, supply = 60, workers = 0, buildings = {}}
	t.eq(s.how_many(1, VANGUARD), 2, "what the army has room for")
	s.state.own.army = 60
	t.eq(s.how_many(1, VANGUARD), 1, "always one, so the host can say why not")


func test_fortress_protocol(t: T) -> void:
	var s := _mine([&"dwarf_stonebreaker_cannon", &"dwarf_iron_golem"])
	t.eq(s.fortress_order(), {type = &"detach", units = [1]}, "standing towers get up first")
	s.pick([2])
	t.eq(s.fortress_order(), {type = &"anchor", units = [2]}, "walkers dig in")
	s.pick([])
	t.eq(s.fortress_order(), {}, "nobody to do it")


# --- Workers of different kinds ---

func test_only_those_that_can_get_the_work(t: T) -> void:
	var s := _mine([WORKER, &"human_engineer_drone", &"human_survey_scout", VANGUARD, HALL])
	s.state.apply(&"event", {type = &"show", id = 20, def = &"deposit", side = -1, pos = HERE, finished = true})
	s.state.apply(&"event", {type = &"show", id = 21, def = &"human_war_academy", side = 0, pos = HERE, finished = false})
	s.pick([1, 2, 3, 4])
	t.eq(s.order_for_click(20, HERE), {type = &"gather", units = [1], target = 20}, "only what carries Ore mines")
	t.eq(s.order_for_click(21, HERE), {type = &"join", units = [1, 2, 3, 4], target = 21}, "builders help build")
	s.pick([2, 3])
	t.eq(s.order_for_click(20, HERE).type, &"move", "a drone has nothing to do at a deposit")


func test_a_right_click_repairs_what_is_damaged(t: T) -> void:
	var s := _mine([WORKER, &"human_survey_scout", VANGUARD, HALL, &"human_atlas"])
	s.pick([1, 2, 3])
	t.eq(s.order_for_click(4, HERE).type, &"move", "nothing to mend on a sound building")
	s.state.entities[4].hp = 0.5
	s.state.entities[5].hp = 0.5
	s.state.entities[3].hp = 0.5
	t.eq(s.order_for_click(4, HERE), {type = &"repair", units = [1], target = 4}, "a damaged building")
	t.eq(s.order_for_click(5, HERE), {type = &"repair", units = [1], target = 5}, "a damaged machine")
	t.eq(s.order_for_click(3, HERE).type, &"move", "soldiers are not mended")
	s.pick([2, 3])
	t.eq(s.order_for_click(4, HERE).type, &"move", "a scout can't repair")
	s.state.apply(&"event", {type = &"show", id = 20, def = &"core_deposit", side = -1, pos = HERE, finished = true})
	s.state.apply(&"event", {type = &"show", id = 21, def = &"human_core_extractor", side = 0, pos = HERE, finished = true})
	s.state.entities[21].hp = 0.5
	s.pick([1])
	t.eq(s.order_for_click(21, HERE), {type = &"repair", units = [1], target = 21}, "an extractor nobody can dig at")


func test_a_beacon_is_never_an_enemy(t: T) -> void:
	var s := _mine([VANGUARD])
	s.state.apply(&"event", {type = &"show", id = 20, def = Beacons.ID, side = 1, pos = HERE, finished = true})
	s.pick([1])
	t.ok(not s.is_enemy(20), "not even the enemy's")
	t.eq(s.order_for_click(20, HERE), {type = &"move", units = [1], pos = HERE}, "going there takes it")


func test_picking_another_of_your_races_takes_it_over(t: T) -> void:
	var s := _make()
	s.pick([5])
	t.eq(s.my_side, 0, "never in an ordinary match")
	s.hands = [0, 1]
	var taken: Array[int] = []
	s.side_taken.connect(func(side: int) -> void: taken.append(side))
	s.pick([5])
	t.eq([s.my_side, s.ids, taken], [1, [5], [1]], "one click")
	t.ok(s.is_mine(5) and s.is_enemy(1), "the other race is the enemy now")
	t.eq(s.order_for_click(1, HERE).type, &"attack", "and can be attacked")
	s.pick_box([2, 1])
	t.eq([s.my_side, s.ids], [0, [2, 1]], "a box round others")
	s.pick_box([5, 2])
	t.eq([s.my_side, s.ids], [0, [2]], "a box round both keeps to the race you play")
	s.pick([7])
	t.eq(s.my_side, 0, "not one that isn't yours to play")
	s.pick([8])
	t.eq(s.my_side, 0, "nor a deposit")
	s.take(1)
	t.eq([s.my_side, s.ids], [1, []], "by its button, nothing is selected")


# --- What the command card offers ---

func _offer(s: Selection, picked: Array, race: StringName) -> Array:
	s.sides[0].race = String(race)
	s.pick(picked)
	var hud := Hud.new(s)
	var offer := hud._what_to_offer()
	hud.free()
	return offer


func test_the_card_fits_the_worker(t: T) -> void:
	var s := _mine([WORKER, &"human_engineer_drone", &"human_survey_scout"])
	t.ok(_offer(s, [1], &"human").has([&"open_build"]), "a rover builds")
	t.ok(_offer(s, [1], &"human").has([&"repair"]), "and repairs")
	t.ok(not _offer(s, [3], &"human").has([&"repair"]), "a scout doesn't")
	s = _mine([&"elf_seed_carrier", &"dwarf_ore_mule", &"orc_worker"])
	t.ok(_offer(s, [1], &"elf").has([&"build", &"elf_bio_seed"]), "a Seed Carrier plants its seed")
	t.ok(not _offer(s, [1], &"elf").has([&"open_build"]), "and builds nothing else")
	t.ok(not _offer(s, [2], &"dwarf").has([&"open_build"]), "an Ore Mule only carries")
	t.ok(_offer(s, [3], &"orc").has([&"open_build"]), "orc workers call buildings down")


func test_only_menders_are_offered_repairs(t: T) -> void:
	var s := _mine([VANGUARD, &"human_interceptor", WORKER])
	t.ok(not _offer(s, [1], &"human").has([&"repair"]), "not soldiers")
	t.ok(not _offer(s, [2], &"human").has([&"repair"]), "not aircraft")
	t.eq(_offer(s, [1, 3], &"human").count([&"repair"]), 1, "once for a mixed group")


func test_aircraft_upgrades_are_sold_where_aircraft_are(t: T) -> void:
	for race: StringName in [&"human", &"elf", &"dwarf", &"orc"]:
		var defs := Defs.load_all()
		var sold: Array[StringName] = []
		for role: String in ["upgrade", "air", "hangar"]:
			var id := defs.building_for(race, role)
			if id == &"":
				continue
			for item: Array in _offer(_mine([id]), [1], race):
				if item[0] == &"research":
					t.eq(defs.upgrade(item[1]).get("at", "upgrade"), role, "%s at its place" % item[1])
					sold.append(item[1])
		t.eq(sold.size(), defs.ids_for(race, &"upgrade").size(), "%s: every upgrade is sold once" % race)


func test_an_extractor_hides_its_deposit(t: T) -> void:
	for pair: Array in [[&"deposit", &"human_extraction_refinery"], [&"core_deposit", &"human_core_extractor"], [&"worldcore", &"human_core_extractor"]]:
		for owner in [0, 1, 2]:
			var s := _make()
			var show := func(id: int, def_id: StringName, side: int, finished: bool) -> void:
				s.state.apply(&"event", {type = &"show", id = id, def = def_id, side = side, pos = Vector2(40, 40), finished = finished})
			show.call(20, pair[0], -1, true)
			t.eq(s.cover_of(20), -1, "a bare %s can be selected" % pair[0])
			s.pick([20])
			s.save_group(4)
			show.call(21, pair[1], owner, false)
			t.eq(s.cover_of(20), 21, "not once something is being built on it, by side %d" % owner)
			t.eq(s.meant(20), 21, "a click on what sticks out of it is for the building")
			t.eq([s.meant(21), s.meant(1), s.meant(-1)], [21, 1, -1], "anything else is meant as it is")
			t.eq(s.ids, [], "it is let go of")
			t.ok(not s.recall_group(4), "and can't be called back")
			t.eq(s.cover_of(21), -1, "the building itself can be selected")
			s.state.apply(&"event", {type = &"died", id = 21})
			t.eq(s.cover_of(20), -1, "and so can the deposit when that is gone")


func test_workers_dig_at_an_allys_refinery(t: T) -> void:
	var s := _make()
	s.state.apply(&"event", {type = &"show", id = 20, def = &"deposit", side = -1, pos = Vector2(40, 40), finished = true})
	s.state.apply(&"event", {type = &"show", id = 21, def = &"human_extraction_refinery", side = 2, pos = Vector2(40, 40), finished = true})
	s.pick([2])
	t.eq(s.order_for_click(21, HERE), {type = &"gather", units = [2], target = 20}, "the refinery stands for its deposit")
