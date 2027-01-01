extends RefCounted

const SMALL := &"alien_small"
const LARGE := &"alien_large"
const VANGUARD := &"human_vanguard"


func _aliens(sim: Sim) -> Array:
	return sim.units.filter(func(e: Entity) -> bool: return e.team == Aliens.TEAM)


func test_camps_guard_far_deposits(t: T) -> void:
	for map_seed in 5:
		var sides: Array[Side] = []
		for i in 3:
			sides.append(Side.make(i, i, &"human", str(i)))
		var map := MapGen.generate(map_seed, 3)
		var sim := Sim.new(Defs.load_all(), map, sides)
		for spot in map.all_deposits():
			var guards := _aliens(sim).filter(func(e: Entity) -> bool: return e.pos.distance_to(spot) < 9.5)
			var at_start := map.starts.any(func(p: Vector2) -> bool: return p.distance_to(spot) < 13.0)
			t.ok(guards.is_empty() == at_start, "map %d deposit at %s" % [map_seed, spot])
		t.ok(_aliens(sim).all(func(e: Entity) -> bool: return sim.nav.is_walkable(e.pos)), "on open ground")


func test_three_kinds_of_camp_and_the_middle(t: T) -> void:
	var sides: Array[Side] = []
	for i in 3:
		sides.append(Side.make(i, i, &"human", str(i)))
	var map := MapGen.generate(1, 3)
	var sim := Sim.new(Defs.load_all(), map, sides)
	var camps := map.camps.map(func(camp: Vector2) -> Array:
		var kinds := {}
		for e: Entity in _aliens(sim):
			if e.home.distance_to(camp) < Aliens.CAMP:
				kinds[e.def_id] = true
		return kinds.keys())
	t.ok(camps.slice(0, 3).any(func(c: Array) -> bool: return c.has(LARGE)), "a pack led by a Thornbeast")
	t.ok(camps.slice(0, 3).any(func(c: Array) -> bool: return c.has(&"alien_wraith")), "Nexus Wraiths")
	t.ok(camps.slice(0, 3).any(func(c: Array) -> bool: return c.has(&"alien_nest") and c.has(&"alien_hive")), "a nest")
	t.ok(camps[3].has(&"alien_ray") and camps[3].has(LARGE) and camps[3].has(SMALL), "all sorts in the middle")


func test_lurkers_pick_on_the_lonely(t: T) -> void:
	var sim := World.make()
	var lurker := Aliens.spawn(sim, SMALL, Vector2(50, 50))
	var man := sim.spawn(VANGUARD, 0, Vector2(51, 50))
	t.near(Combat.damage(sim, lurker, man), 12.0, 0.001, "half as much again to someone alone")
	sim.spawn(VANGUARD, 0, Vector2(54, 50))
	t.near(Combat.damage(sim, lurker, man), 8.0, 0.001, "not with a friend near")


func test_nests_hatch(t: T) -> void:
	var sim := World.make()
	var nest := Aliens.spawn(sim, &"alien_nest", Vector2(50, 50))
	World.run(sim, 14.0)
	t.eq(_aliens(sim).size(), 1, "nothing yet")
	World.run(sim, 2.0)
	t.eq(_aliens(sim).size(), 2, "one after 15 s")
	World.run(sim, 110.0)
	t.eq(_aliens(sim).size(), 7, "at most six")
	t.eq(nest.pos, Vector2(50, 50), "and nobody shoves the nest aside")
	sim.remove(nest.id)
	World.run(sim, 20.0)
	t.eq(_aliens(sim).size(), 6, "none without it")


func test_a_nest_under_attack_is_defended(t: T) -> void:
	var sim := World.make()
	var nest := Aliens.spawn(sim, &"alien_nest", Vector2(50, 50))
	var hive := Aliens.spawn(sim, &"alien_hive", Vector2(48, 50))
	var gun := sim.spawn(&"human_marksman", 0, Vector2(60.5, 50))
	World.run(sim, 0.3)
	Combat.hit(sim, gun, nest)
	t.eq(hive.target_id, gun.id, "the swarm comes out")


func test_rays_and_wraiths(t: T) -> void:
	var sim := World.make()
	var ray := Aliens.spawn(sim, &"alien_ray", Vector2(50, 50))
	var man := sim.spawn(VANGUARD, 0, Vector2(52, 50))
	var jet := sim.spawn(&"human_interceptor", 0, Vector2(52, 51))
	t.ok(not Combat.can_hit(man, ray) and Combat.can_hit(jet, ray), "a ray is out of a sword's reach")
	Combat.hit(sim, ray, man)
	t.ok(man.hp < man.max_hp and jet.hp < jet.max_hp, "but hits the ground and the air")
	var wraith := Aliens.spawn(sim, &"alien_wraith", Vector2(58, 50))
	Combat.hit(sim, wraith, man)
	t.ok(man.slow_left > 0.0, "a wraith slows")


func test_energy_pays_corepower(t: T) -> void:
	var sim := World.make()
	var before := sim.sides[0].corepower
	Combat.hurt(sim, Aliens.spawn(sim, &"alien_wraith", Vector2(50, 50)), 9999.0, 0)
	t.eq(sim.sides[0].corepower, before + 40.0, "40 for a wraith")
	Combat.hurt(sim, Aliens.spawn(sim, &"alien_ray", Vector2(50, 50)), 9999.0, 0)
	t.eq(sim.sides[0].corepower, before + 140.0, "100 for a ray")


func test_attack_who_comes_close(t: T) -> void:
	var sim := World.make()
	var alien := Aliens.spawn(sim, SMALL, Vector2(50, 50))
	var far := sim.spawn(VANGUARD, 0, Vector2(50, 64))
	World.run(sim, 2.0)
	t.eq(alien.pos, Vector2(50, 50), "leaves others alone")
	far.pos = Vector2(50, 56)
	World.run(sim, 4.0)
	t.ok(far.hp < far.max_hp, "attacks")
	t.ok(alien.hp < alien.max_hp, "and is fought")


func test_return_home(t: T) -> void:
	var sim := World.make()
	var alien := Aliens.spawn(sim, LARGE, Vector2(40, 50))
	var bait := sim.spawn(&"human_marksman", 0, Vector2(47, 50))
	bait.def = bait.def.duplicate()
	bait.def.damage = 0
	bait.speed = 3.5
	sim.issue(0, {type = &"move", units = [bait.id], pos = Vector2(85, 50)})
	World.run(sim, 5.0)
	t.ok(alien.pos.x > 43.0, "gives chase")
	World.run(sim, 14.0)
	t.ok(alien.pos.distance_to(Vector2(40, 50)) < 1.5, "gives up and goes home")
	t.ok(bait.pos.x > 70.0, "bait got away")


func test_bounty(t: T) -> void:
	var sim := World.make()
	var before := sim.sides[1].ore
	Combat.hurt(sim, Aliens.spawn(sim, SMALL, Vector2(50, 50)), 9999.0, 1)
	t.eq(sim.sides[1].ore, before + 25, "25 for a small one")
	Combat.hurt(sim, Aliens.spawn(sim, LARGE, Vector2(50, 50)), 9999.0, 1)
	t.eq(sim.sides[1].ore, before + 100, "75 for a large one")


func test_upgrades_of_players_dont_leak_to_aliens(t: T) -> void:
	var sim := World.make()
	var alien := Aliens.spawn(sim, LARGE, Vector2(50, 50))
	var man := sim.spawn(VANGUARD, 0, Vector2(50, 52))
	var before := Combat.damage(sim, man, alien)
	sim.sides[1].upgrades[&"human_weapons_1"] = true
	sim.sides[1].upgrades[&"human_armor_1"] = true
	t.eq(Combat.damage(sim, alien, man), 25.0, "plain damage")
	t.eq(Combat.damage(sim, man, alien), before, "no armor but its own")


func test_hidden_by_fog(t: T) -> void:
	var sim := World.make()
	var alien := Aliens.spawn(sim, SMALL, Vector2(50, 50))
	World.run(sim, 0.5)
	t.ok(not sim.can_see(0, alien), "unseen from afar")
	t.ok(sim.can_see(0, sim.spawn_deposit(Vector2(60.5, 60.5))), "deposits stay on the map")


func test_ordered_attack_and_crush(t: T) -> void:
	var sim := World.make(2, [], [&"orc", &"human"])
	var alien := Aliens.spawn(sim, LARGE, Vector2(26.5, 16.5))
	var orc := sim.spawn(&"orc_scrapshot", 0, Vector2(26, 26))
	World.run(sim, 0.3)
	t.eq(sim.issue(0, {type = &"attack", units = [orc.id], target = alien.id}), "", "can be attacked")
	sim.sides[0].ore = 1000
	var hp := alien.hp
	Drops._land(sim, sim.spawn_drop(&"orc_bloodpit", 0, Vector2(26.5, 16.5)))
	t.eq(alien.hp, hp - 50.0, "crushed by falling buildings")


func test_poison_and_splash_work_on_aliens(t: T) -> void:
	var sim := World.make(2, [], [&"elf", &"human"])
	var alien := Aliens.spawn(sim, SMALL, Vector2(50, 50))
	Combat.hit(sim, sim.spawn(&"elf_sporeling", 0, Vector2(50, 44)), alien)
	t.ok(alien.poison_left > 0.0, "poisoned")
	t.eq(sim.winner_team, -1, "aliens don't decide who wins")


## The first real hurdle of a match: a dozen of the cheapest troops take a camp, and it costs them, but not everything.
func test_a_first_army_clears_a_camp(t: T) -> void:
	for race: String in ["human", "elf", "dwarf", "orc"]:
		for den: StringName in [&"pack", &"wraiths"]:
			var sim := World.make(2, [], [StringName(race), &"human"])
			sim.map.camps = [Vector2(60, 40)] as Array[Vector2]
			sim.map.dens = [den] as Array[StringName]
			Aliens.populate(sim)
			var army: Array[int] = []
			for id in sim.defs.ids_for(StringName(race), &"unit"):
				var role: String = sim.defs.unit(id).role
				# Orcs get more than twice as many of theirs for the same Ore.
				for i: int in {"melee_1": 18 if race == "orc" else 8, "ranged_1": 4}.get(role, 0):
					army.append(sim.spawn(id, 0, Vector2(44 - i / 6, 36 + i % 6 + (4 if role == "ranged_1" else 0))).id)
			sim.issue(0, {type = &"attack_move", units = army, pos = Vector2(60, 40)})
			World.run(sim, 60.0)
			var left := army.filter(func(id: int) -> bool: return sim.entities.has(id)).size()
			t.ok(not sim.units.any(func(e: Entity) -> bool: return e.team == Aliens.TEAM), "%s: the %s is beaten" % [race, den])
			t.ok(left >= army.size() * 0.4, "%s against a %s: %d of %d live" % [race, den, left, army.size()])
			t.ok(left < army.size(), "%s: a %s is no walkover" % [race, den])
