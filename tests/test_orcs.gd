extends RefCounted

const LANDING := &"orc_warlords_landing"
const PIT := &"orc_bloodpit"
const RAIDER := &"orc_gretchin_raider"
const SPOT := Vector2(30.5, 16.5)


func _orcs() -> Sim:
	var sim := World.make(2, [], [&"orc", &"human"])
	sim.sides[0].minerals = 5000
	return sim


func _drop(sim: Sim, def_id: StringName, pos: Vector2) -> String:
	return sim.issue(0, {type = &"build", units = [], def = def_id, pos = pos})


func test_start(t: T) -> void:
	var sim := _orcs()
	t.eq(sim.units.filter(func(e: Entity) -> bool: return e.side == 0).size(), 0, "no workers")
	t.eq(World.of(sim, 0, LANDING).size(), 1, "one Warlord's Landing")


func test_building_falls(t: T) -> void:
	var sim := _orcs()
	var before := sim.sides[0].minerals
	t.eq(_drop(sim, PIT, Vector2(26.5, 16.5)), "", "no worker needed")
	t.eq(sim.sides[0].minerals, before - 150, "paid")
	t.ok(sim.nav.is_walkable(Vector2(26.5, 16.5)), "ground stays open while it falls")
	t.ok(_drop(sim, PIT, Vector2(27.5, 17.5)) != "", "can't aim two at one spot")
	var falling := World.of(sim, 0, PIT)[0]
	t.ok(sim.issue(0, {type = &"cancel", target = falling.id}) != "", "can't be cancelled")
	World.run(sim, 12.3)
	t.ok(not World.of(sim, 0, PIT)[0].finished, "still falling")
	World.run(sim, 0.4)
	var pit := World.of(sim, 0, PIT)[0]
	t.ok(pit.finished and pit.kind == Entity.Kind.BUILDING, "landed after half the usual 25 s")
	t.near(pit.hp, 480.0, 0.1, "at 60% health")
	t.ok(not sim.nav.is_walkable(pit.pos), "now it blocks the ground")


func test_reach(t: T) -> void:
	var sim := _orcs()
	sim.spawn(&"orc_scrapshot", 0, Vector2(60, 60))
	t.eq(_drop(sim, PIT, Vector2(64.5, 60.5)), "", "near any orc")
	sim.vision.reveal(0, Vector2(16, 60), 6.0)
	t.ok(_drop(sim, PIT, Vector2(16.5, 60.5)) != "", "not far from every orc, even if seen")
	t.ok(_drop(sim, PIT, Vector2(60.5, 78.5)) != "", "not where nobody looks")


func test_landing_crushes_enemies(t: T) -> void:
	var sim := _orcs()
	_drop(sim, PIT, Vector2(26.5, 16.5))
	World.run(sim, 12.0)
	var enemy := sim.spawn(&"human_vanguard", 1, Vector2(26.5, 16.5))
	enemy.def = enemy.def.duplicate()
	enemy.def.damage = 0
	var friend := sim.spawn(RAIDER, 0, Vector2(26, 17))
	friend.def = friend.def.duplicate()
	friend.def.damage = 0
	World.run(sim, 0.8)
	t.eq(enemy.hp, 50.0, "50 damage")
	t.eq(friend.hp, 45.0, "orcs are spared")
	t.ok(sim.nav.is_walkable(enemy.pos), "pushed off")


func test_blocked_landing_is_refunded(t: T) -> void:
	var sim := _orcs()
	_drop(sim, PIT, Vector2(26.5, 16.5))
	var before := sim.sides[0].minerals
	sim.spawn(&"human_bastion_turret", 1, Vector2(26, 16)).def = {name = "", role = "", size = 2.0}
	World.run(sim, 13.0)
	t.eq(World.of(sim, 0, PIT).size(), 0, "nothing lands")
	t.near(sim.sides[0].minerals, before + 150 + 13 * (1 + Construction.ORC_SALVAGE), 0.1, "full refund plus the trickle")


func test_troops_fall(t: T) -> void:
	var sim := _orcs()
	var pit := sim.spawn(PIT, 0, SPOT)
	sim.issue(0, {type = &"rally", units = [pit.id], pos = Vector2(40, 16)})
	sim.issue(0, {type = &"train", target = pit.id, def = RAIDER})
	World.run(sim, 10.2)
	var raider := World.of(sim, 0, RAIDER)[0]
	var at := raider.pos
	t.ok(raider.airborne, "falling")
	World.run(sim, 2.5)
	t.eq(raider.pos, at, "helpless on the way down")
	World.run(sim, 0.6)
	t.ok(not raider.airborne, "landed after 3 s")
	World.run(sim, 3.0)
	t.ok(raider.pos.distance_to(Vector2(40, 16)) < 1.0, "then follows the rally point")


func test_air_tower_shoots_falling_troops(t: T) -> void:
	var sim := _orcs()
	sim.spawn(&"human_skywatch_battery", 1, Vector2(50, 50))
	sim.spawn(&"human_bastion_turret", 1, Vector2(54, 50))
	var brute := sim.spawn(&"orc_warbrute", 0, Vector2(50, 56))
	Drops.launch(brute)
	World.run(sim, 2.9)
	t.near(brute.hp, 198 - 3 * 32, 0.1, "40 a second, less 20% for being tough; ground tower can't")
	World.run(sim, 0.3)
	var landed := brute.hp
	sim.remove(World.of(sim, 1, &"human_bastion_turret")[0].id)
	brute.def = brute.def.duplicate()
	brute.def.damage = 0
	brute.hp = landed
	World.run(sim, 2.0)
	t.eq(brute.hp, landed, "safe from it on the ground")


func test_pillage(t: T) -> void:
	var sim := _orcs()
	var before := sim.sides[0].minerals
	Combat.hurt(sim, sim.spawn(&"human_war_academy", 1, Vector2(50.5, 50.5)), 9999.0, 0)
	t.near(sim.sides[0].minerals, before + 37.5, 0.01, "25% of the cost")
	Combat.hurt(sim, sim.spawn(&"human_vanguard", 1, Vector2(50, 50)), 9999.0, 0)
	t.near(sim.sides[0].minerals, before + 37.5, 0.01, "nothing for units")
	var theirs := sim.sides[1].minerals
	Combat.hurt(sim, sim.spawn(PIT, 0, Vector2(50.5, 50.5)), 9999.0, 1)
	t.eq(sim.sides[1].minerals, theirs, "orcs only")


func test_paratroopers(t: T) -> void:
	var sim := _orcs()
	var squad: Array[Entity] = []
	for i in 10:
		squad.append(sim.spawn(RAIDER, 0, Vector2(20 + i % 5, 20 + i / 5)))
	var goal := Vector2(60, 60)
	var order := {type = &"paratroop", units = World.ids(squad), pos = goal}
	t.ok(sim.issue(0, order) != "", "not onto unexplored ground")
	sim.remove(sim.spawn(RAIDER, 0, goal).id)
	World.run(sim, 0.3)
	var before := sim.sides[0].minerals
	t.eq(sim.issue(0, order), "", "explored is enough")
	t.near(sim.sides[0].minerals, before - 100, 0.01, "costs 100")
	var flying := squad.filter(func(e: Entity) -> bool: return e.airborne)
	t.eq(flying.size(), 8, "eight at most")
	t.ok(flying.all(func(e: Entity) -> bool: return e.pos.distance_to(goal) < 5.0), "over the target")
	World.run(sim, 3.1)
	t.ok(squad.all(func(e: Entity) -> bool: return not e.airborne), "down after 3 s")
	t.ok(sim.issue(0, order) != "", "has to wait")
	for e in squad:
		e.pos = Vector2(20, 20)
	World.run(sim, 57.5)
	t.eq(sim.issue(0, order), "", "again after 60 s")


func test_paratrooper_refusals(t: T) -> void:
	var sim := _orcs()
	var goal := Vector2(22, 22)
	var try := func(id: StringName, at: Vector2) -> String:
		return sim.issue(0, {type = &"paratroop", units = [sim.spawn(id, 0, at).id], pos = goal})
	t.ok(try.call(&"orc_stomper", Vector2(20, 20)) != "", "no mechs")
	t.ok(try.call(RAIDER, Vector2(50, 50)) != "", "too far from a Warlord's Landing")
	t.ok(try.call(&"orc_crusher", Vector2(20, 20)) != "", "heavies need the upgrade")
	sim.sides[0].upgrades[&"orc_heavy_pods"] = true
	t.eq(try.call(&"orc_crusher", Vector2(20, 20)), "", "allowed with it")
	var human := World.of(sim, 1, &"human_worker")[0]
	t.ok(sim.issue(1, {type = &"paratroop", units = [human.id], pos = human.pos}) != "", "orcs only")
