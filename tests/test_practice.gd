extends RefCounted


func test_dummies_take_a_beating(t: T) -> void:
	var sim := World.make()
	t.ok(sim.issue(0, {type = &"dummy", pos = Vector2(40, 40)}) != "", "not while others are playing")
	sim.practice = true
	t.eq(sim.issue(0, {type = &"dummy", pos = Vector2(40, 40)}), "", "fine alone")
	var dummy: Entity = sim.specials[-1]
	var soldier := sim.spawn(&"human_vanguard", 0, Vector2(37, 40))
	World.run(sim, 3.0)
	t.eq(dummy.hp, dummy.max_hp, "nobody attacks it unasked")
	t.eq(sim.issue(0, {type = &"attack", units = [soldier.id], target = dummy.id}), "", "can be attacked")
	World.run(sim, 5.0)
	t.ok(dummy.hp < dummy.max_hp, "takes damage")
	World.run(sim, 100.0)
	t.ok(sim.entities.has(dummy.id) and dummy.hp >= 1.0, "never falls")
	t.eq(soldier.target_id, dummy.id, "so the attack goes on")
	sim.issue(0, {type = &"stop", units = [soldier.id]})
	World.run(sim, 3.0)
	t.eq(dummy.hp, dummy.max_hp, "recovers when left alone")


func test_dummy_limit(t: T) -> void:
	var sim := World.make()
	sim.practice = true
	for i in 7:
		sim.issue(0, {type = &"dummy", pos = Vector2(40 + i, 40)})
	t.eq(sim.specials.size(), 5, "the oldest ones make room")
	t.eq(sim.specials[0].pos.x, 42.0, "oldest first")
	t.ok(sim.issue(0, {type = &"dummy"}) != "", "needs a spot")


func test_only_when_alone(t: T) -> void:
	var sim := World.make()
	var host := MatchHost.new(sim)
	t.ok(host.submit(0, {type = &"dummy", pos = Vector2(40, 40)}) != "", "two people: no")
	host.take_over(1)
	t.eq(host.submit(0, {type = &"dummy", pos = Vector2(40, 40)}), "", "one person and a computer: yes")


func test_who_is_alone(t: T) -> void:
	var host := MatchHost.new(World.make(3))
	t.ok(not host.alone(), "three people")
	host.take_over(1)
	t.ok(not host.alone(), "two people and a computer")
	host.take_over(2, true)
	t.ok(host.alone(), "one person and computers, also when someone has left")


func test_someone_alone_sees_the_menu_answer_while_the_match_is_paused(t: T) -> void:
	var host := MatchHost.new(World.make())
	var told := []
	host.outgoing.connect(func(side: int, channel: StringName, payload: Variant) -> void:
		if side == 0 and channel == &"own":
			told.append(payload.helps))
	host.submit(0, {type = &"stop", units = []})
	t.eq(told, [], "not while others are playing")
	host.take_over(1)
	host.submit(0, {type = &"help", what = &"money", on = true})
	t.eq(told, [[&"money"]], "without the match going on")


func _help(sim: Sim, what: StringName, on := true) -> String:
	return sim.issue(0, {type = &"help", what = what, on = on})


func test_shortcuts_only_when_alone(t: T) -> void:
	var sim := World.make()
	t.ok(_help(sim, &"money") != "", "not while others are playing")
	sim.practice = true
	t.ok(_help(sim, &"wings") != "", "only ones that exist")
	t.ok(sim.issue(0, {type = &"help"}) != "", "needs to say which")
	t.eq(_help(sim, &"money"), "", "fine alone")


func test_unlimited_minerals(t: T) -> void:
	var sim := World.make()
	sim.practice = true
	sim.sides[0].ore = 120.0
	_help(sim, &"money")
	sim.sides[0].ore -= 5000.0
	World.run(sim, 0.1)
	t.ok(sim.sides[0].ore >= 99999.0, "never runs out")
	t.ok(sim.sides[1].ore < 1000.0, "the other side has to earn it")
	_help(sim, &"money", false)
	t.eq(sim.sides[0].ore, 120.0, "gets its own money back afterwards")


func test_instant_building_and_training(t: T) -> void:
	for race: StringName in [&"human", &"elf", &"dwarf", &"orc"]:
		var sim := World.make(2, [], [race, race])
		sim.practice = true
		for what in Practice.HELPS:
			_help(sim, what)
		var defs := sim.defs
		var hall := sim.spawn(defs.building_for(race, "town_hall"), 0, Vector2(20, 20))
		World.run(sim, 0.5)
		var melee := defs.building_for(race, "melee")
		var workers: Array[int] = []
		if race != &"orc":
			workers.append(sim.spawn(defs.ids_for(race, &"unit").filter(func(id: StringName) -> bool: return defs.unit(id)["class"] == "worker")[0], 0, Vector2(24, 24)).id)
		t.eq(sim.issue(0, {type = &"build", units = workers, def = melee, pos = Vector2(28, 20)}), "", "%s places it" % race)
		World.run(sim, 0.2)
		var built := World.of(sim, 0, melee)
		t.ok(built.size() == 1 and built[0].finished, "%s has it at once" % race)
		if built.is_empty():
			continue
		var kind: StringName = defs.ids_for(race, &"unit").filter(func(id: StringName) -> bool: return defs.unit(id).from == String(melee))[0]
		t.eq(sim.issue(0, {type = &"train", target = built[0].id, def = kind}), "", "%s trains" % race)
		World.run(sim, 0.2)
		t.eq(World.of(sim, 0, kind).size(), 1, "%s has the soldier at once" % race)
		t.ok(hall.finished, "nothing else changes")


func test_a_sandbox_starts_with_one_of_each_building(t: T) -> void:
	var races: Array[StringName] = [&"human", &"elf", &"dwarf", &"orc"]
	var defs := Defs.load_all()
	for race in races:
		for map_seed in 6:
			var sides: Array[Side] = [Side.make(0, 0, race, "me"), Side.make(1, 1, &"human", "you")]
			var sim := Sim.new(defs, MapGen.generate(map_seed, 2), sides)
			Practice.set_up(sim, 0)
			sim.practice = true
			for id: StringName in defs.buildings:
				if defs.building(id).race == String(race):
					t.eq(World.of(sim, 0, id).size(), 1, "map %d: one %s" % [map_seed, id])
			var mine := sim.structures.filter(func(e: Entity) -> bool: return e.side == 0)
			for e: Entity in mine:
				t.ok(e.finished, "%s stands ready" % e.def_id)
				for other: Entity in mine:
					var apart := (e.pos - other.pos).abs()
					t.ok(e == other or maxf(apart.x, apart.y) >= (e.def.size + other.def.size) / 2.0 + 1.0, "room to walk between %s and %s" % [e.def_id, other.def_id])
			t.eq(sim.structures.filter(func(e: Entity) -> bool: return e.side == 1).size(), 1, "only for whoever asked")
			for id: StringName in defs.ids_for(race, &"building"):
				if defs.building(id).role == "core":
					var under := Construction.deposit_at(sim, World.of(sim, 0, id)[0].pos, 3)
					t.ok(under != null and under.def_id == &"core_deposit", "%s: Corepower comes out of a deposit" % race)
			var before := sim.sides[0].ore
			World.run(sim, 3.0)
			t.ok(mine.all(func(e: Entity) -> bool: return e.connected), "%s: all of it works" % race)
			t.ok(sim.sides[0].ore > before + 12.0, "%s: something is mined" % race)
			for e in sim.units:
				t.ok(sim.nav.is_walkable(e.pos), "nobody is walled in")


func test_aliens_come_back_when_asked(t: T) -> void:
	var sides: Array[Side] = [Side.make(0, 0, &"human", "me"), Side.make(1, 1, &"human", "you")]
	var sim := Sim.new(Defs.load_all(), MapGen.generate(3, 2), sides)
	var count := func() -> int: return sim.units.filter(func(e: Entity) -> bool: return e.team == Aliens.TEAM).size()
	var all: int = count.call()
	t.ok(all > 3, "there are aliens")
	t.ok(sim.issue(0, {type = &"aliens"}) != "", "not while others are playing")
	sim.practice = true
	t.eq(sim.issue(0, {type = &"aliens"}), "", "fine alone")
	t.eq(count.call(), all, "nobody was missing, so nobody comes")
	for e in sim.units.filter(func(e: Entity) -> bool: return e.team == Aliens.TEAM).slice(0, 3):
		sim.remove(e.id)
	t.eq(count.call(), all - 3, "three have died")
	sim.issue(0, {type = &"aliens"})
	t.eq(count.call(), all, "and three come back")
	for e in sim.units.filter(func(e: Entity) -> bool: return e.team == Aliens.TEAM):
		sim.remove(e.id)
	sim.issue(0, {type = &"aliens"})
	t.eq(count.call(), all, "or all of them")
	World.run(sim, 1.0)
	t.eq(sim.issue(0, {type = &"aliens"}), "", "as often as you like")
	t.eq(count.call(), all, "never too many")


# --- A sandbox with every race in it ---

func _everyone(map_seed := 1, race: StringName = &"human") -> Sim:
	var sides := Practice.sides_for(race, "me")
	var sim := Sim.new(Defs.load_all(), MapGen.generate(map_seed, sides.size()), sides)
	sim.hands = [0, 1, 2, 3]
	for side in sides:
		Practice.set_up(sim, side.id)
	return sim


func test_a_sandbox_has_a_base_of_every_race(t: T) -> void:
	for map_seed in 4:
		var sim := _everyone(map_seed, &"dwarf")
		var races := sim.sides.map(func(side: Side) -> StringName: return side.race)
		races.sort()
		t.eq(races.size(), 4, "four races")
		for race: StringName in [&"human", &"elf", &"dwarf", &"orc"]:
			t.ok(races.has(race), "%s is there" % race)
		var teams := {}
		var colors := {}
		for side in sim.sides:
			teams[side.team] = true
			colors[EntityView.color_of(side.id)] = true
			for id in sim.defs.ids_for(side.race, &"building"):
				t.eq(World.of(sim, side.id, id).size(), 1, "map %d: one %s" % [map_seed, id])
		t.eq(teams.size(), 4, "each against all the others")
		t.eq(colors.size(), 4, "each in a colour of its own")


func test_a_race_keeps_its_colour_whoever_you_begin_as(t: T) -> void:
	var first := Practice.sides_for(&"human", "me")
	var second := Practice.sides_for(&"orc", "me")
	for i in first.size():
		t.eq(first[i].race, second[i].race, "side %d" % i)


func test_one_person_plays_every_side(t: T) -> void:
	var sim := _everyone()
	var host := MatchHost.new(sim)
	host.play_all([0, 1, 2, 3], 0)
	t.ok(host.alone(), "still one person")
	var told := {}
	var others := []
	host.outgoing.connect(func(side: int, channel: StringName, payload: Variant) -> void:
		if side != 0:
			others.append(channel)
		told.get_or_add(channel, []).append(payload))
	World.run_host(host, 1.0)
	var shown := {}
	for event: Dictionary in told[&"event"]:
		if event.type == &"show" and event.side >= 0:
			shown[event.side] = true
	t.eq(shown.size(), 4, "all four bases are in sight")
	t.eq(others, [], "everything goes to the one who plays")
	t.ok(told[&"own"][-1].practice, "it is still a sandbox")
	var home := sim.map.starts[2]
	var fog: Dictionary = told[&"fog"][-1]
	var seen: PackedByteArray = fog.visible.decompress(fog.size, FileAccess.COMPRESSION_DEFLATE)
	t.ok(seen[int(home.y / Vision.CELL) * ceili(sim.map.size / Vision.CELL) + int(home.x / Vision.CELL)] > 0, "no fog over the other bases")
	told.clear()
	host.play_as(2)
	t.eq(told[&"own"][-1].buildings.keys().size(), sim.structures.filter(func(e: Entity) -> bool: return e.side == 2 and e.kind == Entity.Kind.BUILDING).size(), "right away it is about the chosen race")
	World.run_host(host, 1.0)
	t.eq(told[&"own"][-1].workers, sim.sides[2].count_units(sim, true), "and it stays so")
	var unit: Entity = sim.units.filter(func(e: Entity) -> bool: return e.side == 2)[0]
	t.eq(host.submit(2, {type = &"stop", units = [unit.id]}), "", "the chosen race obeys")
	host.play_as(7)
	t.eq(told[&"own"][-1].workers, sim.sides[2].count_units(sim, true), "a side that isn't there can't be chosen")


func test_races_in_a_sandbox_can_fight(t: T) -> void:
	var sim := _everyone()
	var host := MatchHost.new(sim)
	host.play_all([0, 1, 2, 3], 0)
	var target: Entity = sim.units.filter(func(e: Entity) -> bool: return e.side == 1)[0]
	var mine := sim.spawn(&"human_vanguard", 0, sim.nav.nearest_free(target.pos + Vector2(3, 0)))
	t.eq(host.submit(0, {type = &"attack", units = [mine.id], target = target.id, pos = target.pos}), "", "told to attack another race")
	World.run_host(host, 4.0)
	t.ok(target.hp < target.max_hp, "and does")
	var hall: Entity = World.of(sim, 2, sim.defs.building_for(sim.sides[2].race, "town_hall"))[0]
	var other := sim.spawn(&"human_vanguard", 0, sim.nav.nearest_free(sim.map.starts[0] + Vector2(6, 0)))
	t.eq(host.submit(0, {type = &"attack", units = [other.id], target = hall.id, pos = hall.pos}), "", "also what only that race itself has in sight")


func test_shortcuts_count_for_every_race(t: T) -> void:
	var sim := _everyone()
	var host := MatchHost.new(sim)
	host.play_all([0, 1, 2, 3], 0)
	host.submit(0, {type = &"help", what = &"money", on = true})
	t.ok(sim.sides.all(func(side: Side) -> bool: return side.helps.has(&"money")), "on for all")
	host.submit(3, {type = &"help", what = &"money", on = false})
	t.ok(sim.sides.all(func(side: Side) -> bool: return side.helps.is_empty()), "off for all")


func test_a_sandbox_never_ends(t: T) -> void:
	var sim := _everyone()
	for side_id in [1, 2, 3]:
		for e in sim.structures.filter(func(e: Entity) -> bool: return e.side == side_id):
			sim.remove(e.id)
	World.run(sim, 2.0)
	t.eq(sim.winner_team, -1, "nobody wins")
	t.ok(sim.sides.all(func(side: Side) -> bool: return side.alive), "nobody is out")
	t.ok(sim.units.any(func(e: Entity) -> bool: return e.side == 1), "who is left without a base stays")
