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
		for spot in map.deposits:
			var guards := _aliens(sim).filter(func(e: Entity) -> bool: return e.pos.distance_to(spot) < 6.0)
			var at_start := map.starts.any(func(p: Vector2) -> bool: return p.distance_to(spot) < 12.0)
			var middle := spot.distance_to(Vector2.ONE * map.size / 2.0) < 3.0
			t.eq(guards.size(), 0 if at_start else (6 if middle else 4), "map %d deposit at %s" % [map_seed, spot])
		t.ok(_aliens(sim).all(func(e: Entity) -> bool: return sim.nav.is_walkable(e.pos)), "on open ground")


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
	var before := sim.sides[1].minerals
	Combat.hurt(sim, Aliens.spawn(sim, SMALL, Vector2(50, 50)), 9999.0, 1)
	t.eq(sim.sides[1].minerals, before + 25, "25 for a small one")
	Combat.hurt(sim, Aliens.spawn(sim, LARGE, Vector2(50, 50)), 9999.0, 1)
	t.eq(sim.sides[1].minerals, before + 100, "75 for a large one")


func test_upgrades_of_players_dont_leak_to_aliens(t: T) -> void:
	var sim := World.make()
	var alien := Aliens.spawn(sim, SMALL, Vector2(50, 50))
	var man := sim.spawn(VANGUARD, 0, Vector2(50, 52))
	sim.sides[1].upgrades[&"human_weapons_1"] = true
	sim.sides[1].upgrades[&"human_armor_1"] = true
	t.eq(Combat.damage(sim, alien, man), 8.0, "plain damage")
	t.eq(Combat.damage(sim, man, alien), 10.0, "no armor")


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
	sim.sides[0].minerals = 1000
	var hp := alien.hp
	Drops._land(sim, sim.spawn_drop(&"orc_bloodpit", 0, Vector2(26.5, 16.5)))
	t.eq(alien.hp, hp - 50.0, "crushed by falling buildings")


func test_poison_and_splash_work_on_aliens(t: T) -> void:
	var sim := World.make(2, [], [&"elf", &"human"])
	var alien := Aliens.spawn(sim, SMALL, Vector2(50, 50))
	Combat.hit(sim, sim.spawn(&"elf_sporeling", 0, Vector2(50, 44)), alien)
	t.ok(alien.poison_left > 0.0, "poisoned")
	t.eq(sim.winner_team, -1, "aliens don't decide who wins")
