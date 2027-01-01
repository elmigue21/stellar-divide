extends RefCounted

const VANGUARD := &"human_vanguard"
const MID := Vector2(48, 48)


func _pair(attacker: StringName, victim: StringName) -> Array:
	var sim := World.make()
	return [sim, sim.spawn(attacker, 0, MID), sim.spawn(victim, 1, MID + Vector2(3, 0))]


func _damage(attacker: StringName, victim: StringName) -> float:
	var p := _pair(attacker, victim)
	return Combat.damage(p[0], p[1], p[2])


func test_damage_formula(t: T) -> void:
	var p := _pair(VANGUARD, &"human_juggernaut")
	var blow: float = p[1].def.damage * Combat.VERSUS.plain.get(p[2].def["class"], 1.0) * 0.8
	t.near(Combat.damage(p[0], p[1], p[2]), blow, 0.001, "tough takes 20% less")
	p[0].sides[0].upgrades[&"human_weapons_1"] = true
	p[0].sides[1].upgrades[&"human_armor_1"] = true
	p[1].flagged = true
	t.near(Combat.damage(p[0], p[1], p[2]), blow * 1.1 * 1.1 * 0.9, 0.001, "all together")
	p[0].sides[0].upgrades[&"human_weapons_2"] = true
	t.near(Combat.damage(p[0], p[1], p[2]), blow * 1.2 * 1.1 * 0.9, 0.001, "level II adds another 10%")


func test_bonus_damage(t: T) -> void:
	var defs := Defs.load_all()
	var rifle: float = defs.unit(&"human_marksman").damage
	var rocket: float = defs.unit(&"human_demolisher").damage
	t.near(_damage(&"human_marksman", VANGUARD), rifle * 0.75, 0.001, "too slow for light troops")
	t.near(_damage(&"human_marksman", &"human_aegis"), rifle * 1.4, 0.001, "through heavy armour")
	t.near(_damage(&"human_marksman", &"human_atlas"), rifle * 1.6, 0.001, "and through machines")
	t.near(_damage(&"human_marksman", &"human_war_academy"), rifle * 0.8, 0.001, "a wall is a wall")
	t.near(_damage(&"human_demolisher", &"human_war_academy"), rocket * 2.25, 0.001, "siege weapons break buildings")
	t.near(_damage(&"human_demolisher", &"human_atlas"), rocket, 0.001, "and only those")


func test_splash_spares_allies(t: T) -> void:
	var sim := World.make(3, [0, 1, 0])
	var gunner := sim.spawn(&"human_incinerator", 0, MID)
	var target := sim.spawn(VANGUARD, 1, MID + Vector2(5, 0))
	var beside := sim.spawn(VANGUARD, 1, MID + Vector2(6.5, 0))
	var away := sim.spawn(VANGUARD, 1, MID + Vector2(9, 0))
	var ally := sim.spawn(VANGUARD, 2, MID + Vector2(5, 1))
	Combat.hit(sim, gunner, target)
	var hurt: float = gunner.def.damage * Combat.VERSUS.crowd.light
	t.near(target.hp, target.max_hp - hurt, 0.001, "target")
	t.near(beside.hp, beside.max_hp - hurt * Combat.SPLASH_SHARE, 0.001, "within 2 m it gets a good part")
	t.eq(away.hp, away.max_hp, "outside")
	t.eq(ally.hp, ally.max_hp, "ally unharmed")


func test_slow(t: T) -> void:
	var p := _pair(&"human_suppressor", VANGUARD)
	p[2].hp = 999.0
	Combat.hit(p[0], p[1], p[2])
	Combat.hit(p[0], p[1], p[2])
	t.near(p[2].move_speed(), 4.5 * 0.7, 0.001, "30%, not stacked")
	p[0].remove(p[1].id)
	World.run(p[0], 1.8)
	t.near(p[2].move_speed(), 4.5 * 0.7, 0.001, "still slow")
	World.run(p[0], 0.4)
	t.near(p[2].move_speed(), p[2].speed, 0.001, "wears off after 2 s")


func test_shield(t: T) -> void:
	var sim := World.make()
	var breacher := sim.spawn(&"human_breacher", 0, MID)
	var full := breacher.max_hp * 0.3
	t.near(breacher.shield, full, 0.001, "30% of its health")
	Combat.hurt(sim, breacher, full + 8.0)
	t.near(breacher.shield, 0.0, 0.001, "shield goes first")
	t.near(breacher.hp, breacher.max_hp - 8.0, 0.001, "the rest hits health")
	World.run(sim, 4.9)
	t.near(breacher.shield, 0.0, 0.001, "nothing yet")
	World.run(sim, 1.1)
	t.near(breacher.shield, full * 0.1, 0.3, "regrows 10% per second after 5 s")
	World.run(sim, 20.0)
	t.near(breacher.shield, full, 0.001, "never above full")


func test_attack_rate(t: T) -> void:
	var sim := World.make()
	var fighter := sim.spawn(VANGUARD, 0, MID)
	var wall := sim.spawn(&"human_war_academy", 1, MID + Vector2(2.5, 0.5))
	World.run(sim, 10.0)
	var blow := Combat.damage(sim, fighter, wall)
	t.near(wall.hp, wall.max_hp - blow * 10.0, blow * 1.5, "about one hit each second")


func test_attack_move_engages_and_resumes(t: T) -> void:
	var sim := World.make()
	var squad: Array[Entity] = []
	for i in 4:
		squad.append(sim.spawn(VANGUARD, 0, Vector2(30, 46 + i)))
	var enemy := sim.spawn(&"human_worker", 1, Vector2(45, 50))
	t.eq(sim.issue(0, {type = &"attack_move", units = World.ids(squad), pos = Vector2(60, 48)}), "", "accepted")
	World.run(sim, 14.0)
	t.ok(not sim.entities.has(enemy.id), "killed what it met")
	for e in squad:
		t.ok(e.pos.distance_to(Vector2(60, 48)) < 4.0, "then carried on")


func test_move_ignores_enemies(t: T) -> void:
	var sim := World.make()
	var runner := sim.spawn(VANGUARD, 0, Vector2(40, 48))
	var enemy := sim.spawn(&"human_worker", 1, Vector2(45, 49))
	sim.issue(0, {type = &"move", units = [runner.id], pos = Vector2(62, 48)})
	World.run(sim, 5.5)
	t.eq(enemy.hp, 60.0, "left alone")
	t.ok(runner.pos.distance_to(Vector2(62, 48)) < 1.0, "went straight there")


func test_attack_order_chases(t: T) -> void:
	var sim := World.make()
	var hunter := sim.spawn(VANGUARD, 0, Vector2(40, 48))
	var prey := sim.spawn(&"human_worker", 1, Vector2(44, 48))
	sim.issue(1, {type = &"move", units = [prey.id], pos = Vector2(70, 48)})
	t.eq(sim.issue(0, {type = &"attack", units = [hunter.id], target = prey.id}), "", "accepted")
	World.run(sim, 25.0)
	t.ok(not sim.entities.has(prey.id), "caught it")
	t.ok(hunter.order.is_empty(), "then idle")


func test_attack_refusals(t: T) -> void:
	var sim := World.make(3, [0, 1, 0])
	var unit := sim.spawn(VANGUARD, 0, MID)
	var ally := sim.spawn(VANGUARD, 2, MID + Vector2(2, 0))
	var deposit := sim.spawn_deposit(MID + Vector2(0, 5))
	for target: Variant in [unit.id, ally.id, deposit.id, 99999, "x", null]:
		t.ok(sim.issue(0, {type = &"attack", units = [unit.id], target = target}) != "", "refused %s" % target)


func test_workers_do_not_auto_attack(t: T) -> void:
	var sim := World.make()
	sim.spawn(&"human_worker", 0, MID)
	var enemy := sim.spawn(&"human_worker", 1, MID + Vector2(1.2, 0))
	World.run(sim, 5.0)
	t.eq(enemy.hp, 60.0, "peaceful")


func test_towers(t: T) -> void:
	var sim := World.make()
	var tower := sim.spawn(&"human_bastion_turret", 0, MID)
	var target := sim.spawn(&"human_atlas", 1, MID + Vector2(12.5, 0))
	target.speed = 0.0
	target.def = target.def.duplicate()
	target.def.damage = 0
	World.run(sim, 6.0)
	t.near(target.hp, target.max_hp - Combat.damage(sim, tower, target) * 4.0, 26.0, "every 1.5 s, edge 10.5 m away")
	var sky := World.make()
	sky.spawn(&"human_skywatch_battery", 0, MID)
	var walker := sky.spawn(&"human_worker", 1, MID + Vector2(4, 0))
	World.run(sky, 5.0)
	t.eq(walker.hp, 60.0, "air tower ignores ground units")


func test_unfinished_tower_is_harmless(t: T) -> void:
	var sim := World.make()
	sim.spawn(&"human_bastion_turret", 0, MID, false)
	var target := sim.spawn(&"human_worker", 1, MID + Vector2(5, 0))
	World.run(sim, 3.0)
	t.eq(target.hp, 60.0, "no shots")


func test_death_frees_ground(t: T) -> void:
	var sim := World.make()
	var building := sim.spawn(&"human_war_academy", 1, Vector2(48.5, 48.5))
	t.ok(not sim.nav.is_walkable(Vector2(48.5, 48.5)), "blocked")
	Combat.hurt(sim, building, 9999.0)
	t.ok(not sim.entities.has(building.id), "destroyed")
	t.ok(sim.nav.is_walkable(Vector2(48.5, 48.5)), "walkable")
