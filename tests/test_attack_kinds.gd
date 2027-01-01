extends RefCounted
## What each unit is good against, and that a dear unit is worth its price.

const RACES: Array[StringName] = [&"human", &"elf", &"dwarf", &"orc"]


func _kind(d: Defs, race: StringName, kind: String) -> Array:
	return d.ids_for(race, &"unit").filter(func(id: StringName) -> bool: return d.unit(id).get("attack", "") == kind)


func test_everyone_who_fights_says_what_it_is_good_against(t: T) -> void:
	var d := Defs.load_all()
	for race: StringName in RACES + ([&"alien"] as Array[StringName]):
		for id in d.ids_for(race, &"unit"):
			if d.unit(id).get("damage", 0) > 0:
				t.ok(Combat.VERSUS.has(d.unit(id).get("attack", "")), "%s: %s" % [id, d.unit(id).get("attack", "nothing")])


func test_every_race_has_an_answer_to_everything(t: T) -> void:
	var d := Defs.load_all()
	for race in RACES:
		for kind: String in ["crowd", "piercing", "siege", "flak"]:
			t.ok(not _kind(d, race, kind).is_empty(), "%s has %s" % [race, kind])


func test_strengths_and_weaknesses(t: T) -> void:
	var sim := World.make()
	var soldier := sim.spawn(&"human_vanguard", 1, Vector2(40, 40))
	var tank := sim.spawn(&"human_atlas", 1, Vector2(44, 40))
	var flyer := sim.spawn(&"human_interceptor", 1, Vector2(48, 40))
	var house := sim.spawn(&"human_war_academy", 1, Vector2(60, 40))
	# What a hit does, as a share of the damage on the unit's card.
	var share := func(id: StringName, victim: Entity) -> float:
		var e := sim.spawn(id, 0, Vector2(20, 20))
		return Combat.damage(sim, e, victim) / e.def.damage
	t.ok(share.call(&"human_incinerator", soldier) > 1.2, "fire is for crowds")
	t.ok(share.call(&"human_incinerator", tank) < 0.7, "not for machines")
	t.ok(share.call(&"human_marksman", tank) > 1.4, "a marksman is for armour")
	t.ok(share.call(&"human_marksman", soldier) < 0.9, "not for soldiers")
	t.ok(share.call(&"human_demolisher", house) >= 2.0, "a demolisher is for buildings")
	t.ok(share.call(&"human_demolisher", soldier) < 0.8, "not for soldiers")
	t.ok(share.call(&"human_interceptor", flyer) >= 1.5, "an interceptor is for aircraft")
	t.ok(share.call(&"human_interceptor", soldier) < 1.0, "not for soldiers")
	t.eq(share.call(&"human_vanguard", soldier), 1.0, "a plain soldier is for soldiers")
	t.ok(share.call(&"human_vanguard", tank) < 0.8, "and hardly scratches a machine")


func test_a_card_says_what_it_is_good_against(t: T) -> void:
	t.ok("buildings" in Combat.good_against("siege"), "siege")
	t.ok("light" in Combat.good_against("crowd").to_lower(), "crowd")
	t.ok("weak" in Combat.good_against("flak").to_lower(), "and what not: " + Combat.good_against("flak"))


## Sends armies of the same price at each other. Returns what share of its health the first has left, less the second's.
func _fight(one: StringName, two: StringName, budget := 1500.0) -> float:
	var sim := World.make()
	var began: Array[float] = [0.0, 0.0]
	for s in 2:
		var id := one if s == 0 else two
		var def := sim.defs.unit(id)
		var list: Array[int] = []
		for i in maxi(1, roundi(budget / (def.cost + def.get("core", 0)))):
			var e := sim.spawn(id, s, Vector2(48, 48) + Vector2((s * 2 - 1) * (9.0 + (i / 8) * 1.3), (i % 8 - 3.5) * 1.3))
			list.append(e.id)
			began[s] += e.max_hp
		sim.issue(s, {type = &"attack_move", units = list, pos = Vector2(48, 48)})
	var left: Array[float] = [1.0, 1.0]
	for i in 90:
		World.run(sim, 1.0)
		left = [0.0, 0.0]
		for e in sim.units:
			left[e.side] += e.hp / began[e.side]
		if left.min() <= 0.0:
			break
	return left[0] - left[1]


func test_small_units_alone_dont_win(t: T) -> void:
	var d := Defs.load_all()
	for race in RACES:
		var cheap: StringName
		for id in d.ids_for(race, &"unit"):
			if d.unit(id).role == "melee_1":
				cheap = id
		var lost := 0
		for id in d.ids_for(race, &"unit"):
			var role: String = d.unit(id).role
			if role in ["heavy_1", "heavy_2", "heavy_3", "mech_1", "mech_2"] and d.unit(id).attack != "siege":
				var score := _fight(id, cheap)
				lost += 1 if score < 0.0 else 0
				if role.begins_with("mech"):
					t.ok(score > 0.0, "%s beats as much worth of %s: %.2f" % [id, cheap, score])
		t.ok(lost <= 1, "%s: at most one heavy loses to them, %d do" % [race, lost])


func test_ranged_units_are_worth_it(t: T) -> void:
	var d := Defs.load_all()
	for race in RACES:
		var by_role := {}
		for id in d.ids_for(race, &"unit"):
			by_role[d.unit(id).role] = d.unit(id)
		for i: int in [1, 2, 3]:
			var near: Dictionary = by_role["melee_%d" % i]
			var far: Dictionary = by_role["ranged_%d" % i]
			# A blast does its share to whoever stands beside the target.
			var blast := 1.0 + Combat.SPLASH_SHARE if far.effect == "splash" else 1.0
			t.ok(far.damage * blast / far.cooldown >= near.damage / near.cooldown, "%s %d: more damage" % [race, i])
			t.ok(far.hp / far.cost < near.hp / near.cost, "%s %d: for less health" % [race, i])
