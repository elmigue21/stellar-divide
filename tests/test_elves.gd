extends RefCounted

const HALL := &"elf_elderheart"
const THORN := &"elf_thorn_sanctuary"
const WORKER := &"elf_worker"
const SPROUT := &"elf_lifebloom"


func _elves() -> Sim:
	var sim := World.make(2, [], [&"elf", &"human"])
	sim.sides[0].ore = 5000
	return sim


func _build(sim: Sim, def_id: StringName, pos: Vector2) -> String:
	return sim.issue(0, {type = &"build", units = [World.of(sim, 0, WORKER)[0].id], def = def_id, pos = pos})


func test_worker_plants_and_is_free(t: T) -> void:
	var sim := _elves()
	var worker := World.of(sim, 0, WORKER)[0]
	t.eq(_build(sim, THORN, Vector2(24.5, 20.5)), "", "accepted")
	var site := World.of(sim, 0, THORN)[0]
	sim.step()
	t.eq(site.progress, 0.0, "nothing grows before the worker gets there")
	World.run(sim, 4.0)
	t.ok(worker.order.is_empty(), "worker is free")
	t.ok(site.progress > 0.0 and not site.finished, "growing")
	worker.pos = Vector2(60, 60)
	World.run(sim, 25.0)
	t.ok(site.finished, "grew by itself")


func test_only_inside_network(t: T) -> void:
	var sim := _elves()
	sim.spawn(&"elf_thornling", 0, Vector2(36, 16))
	t.ok(_build(sim, THORN, Vector2(36.5, 16.5)).contains("roots"), "too far from the Elderheart")
	t.eq(_build(sim, HALL, Vector2(36, 16)), "", "a new Elderheart may stand anywhere visible")


func test_buildings_extend_network(t: T) -> void:
	var sim := _elves()
	sim.spawn(THORN, 0, Vector2(26.5, 16.5))
	t.eq(_build(sim, THORN, Vector2(36.5, 16.5)), "", "10 m beyond a connected building")
	sim.spawn(THORN, 0, Vector2(30.5, 30.5), false)
	t.ok(_build(sim, THORN, Vector2(33.5, 38.5)) != "", "an unfinished one extends nothing")


func test_roots_creep_outward(t: T) -> void:
	var sim := _elves()
	var site := sim.spawn(THORN, 0, Vector2(26.5, 16.5), false)
	World.run(sim, 2.0)
	t.eq(site.roots, 0, "none while it is still growing")
	site.finished = true
	World.run(sim, 1.0)
	var early := Network.reach(site.roots)
	t.ok(early > 1.5 and early < 4.0, "a small patch at first: %.1f m" % early)
	t.ok(_build(sim, THORN, Vector2(36.5, 16.5)).contains("roots"), "not out there yet")
	World.run(sim, 10.0)
	t.ok(Network.reach(site.roots) > early + 2.0 and Network.reach(site.roots) < Network.REACH, "creeping")
	World.run(sim, 25.0)
	t.near(Network.reach(site.roots), Network.REACH, 0.001, "full size, no further")
	t.eq(_build(sim, THORN, Vector2(36.5, 16.5)), "", "now it can stand there")


func test_a_new_elderheart_spreads_faster(t: T) -> void:
	var sim := _elves()
	var sites: Array[Entity] = [sim.spawn(HALL, 0, Vector2(50, 50), false), sim.spawn(THORN, 0, Vector2(26.5, 16.5), false)]
	for site in sites:
		site.finished = true
	World.run(sim, 5.0)
	t.ok(sites[0].roots > sites[1].roots * 2, "%d against %d" % [sites[0].roots, sites[1].roots])


func test_the_whole_building_must_stand_on_roots(t: T) -> void:
	var sim := _elves()
	var hall := World.of(sim, 0, HALL)[0]
	var spot := hall.pos + Vector2(11.5, 0.5)
	t.ok(Network.covers(sim, 0, spot), "its middle is on the roots")
	t.ok(not Network.covers(sim, 0, spot, 3), "its far corners aren't")
	t.ok(Network.covers(sim, 0, hall.pos + Vector2(8.5, 0.5), 3), "closer in, all of it is")


func test_cut_off_roots_wither(t: T) -> void:
	var sim := _elves()
	var link := sim.spawn(THORN, 0, Vector2(26.5, 16.5))
	var far := sim.spawn(THORN, 0, Vector2(36.5, 16.5))
	World.run(sim, 0.5)
	sim.remove(link.id)
	World.run(sim, 3.0)
	t.ok(far.roots > 0 and Network.reach(far.roots) < Network.REACH, "drawing back")
	World.run(sim, 20.0)
	t.eq(far.roots, 0, "gone")
	sim.spawn(THORN, 0, Vector2(26.5, 16.5))
	World.run(sim, 5.0)
	t.ok(far.roots > 0, "and they come back")


func test_cut_off_buildings_stop(t: T) -> void:
	var sim := _elves()
	var link := sim.spawn(THORN, 0, Vector2(26.5, 16.5))
	var far := sim.spawn(THORN, 0, Vector2(36.5, 16.5))
	World.run(sim, 0.5)
	t.ok(far.connected, "connected through the link")
	sim.issue(0, {type = &"train", target = far.id, def = &"elf_thornling"})
	sim.remove(link.id)
	World.run(sim, 0.5)
	t.ok(not far.connected, "cut off")
	var left: float = far.queue[0].left
	World.run(sim, 2.0)
	t.eq(far.queue[0].left, left, "training is paused")
	t.ok(_build(sim, THORN, Vector2(40.5, 20.5)) != "", "and it extends nothing")
	sim.spawn(THORN, 0, Vector2(26.5, 16.5))
	World.run(sim, 1.0)
	t.ok(far.connected and far.queue[0].left < left, "works again once reconnected")


func test_cut_off_well_earns_nothing(t: T) -> void:
	var sim := _elves()
	sim.spawn_deposit(Vector2(60.5, 60.5))
	sim.spawn(&"elf_nectar_well", 0, Vector2(60.5, 60.5))
	World.run(sim, 1.0)
	var before := sim.sides[0].ore
	World.run(sim, 5.0)
	t.near(sim.sides[0].ore - before, 5.0, 0.01, "only the base trickle")


func test_sprouts(t: T) -> void:
	var sim := _elves()
	sim.spawn(&"elf_thornling", 0, Vector2(29, 27))
	t.ok(sim.issue(0, {type = &"sprout", pos = Vector2(27, 27)}).contains("roots"), "not outside the network")
	var before := sim.sides[0].ore
	t.eq(sim.issue(0, {type = &"sprout", pos = Vector2(20, 22)}), "", "planted")
	t.eq(sim.sides[0].ore, before - 50, "costs 50")
	t.eq(sim.issue(0, {type = &"sprout", pos = Vector2(25, 22)}), "", "in reach")
	t.ok(sim.issue(0, {type = &"sprout", pos = Vector2(30, 26)}).contains("roots"), "its own roots still have to grow")
	World.run(sim, 25.0)
	t.eq(sim.issue(0, {type = &"sprout", pos = Vector2(30, 26)}), "", "sprouts spread the roots")
	for i in 7:
		sim.issue(0, {type = &"sprout", pos = Vector2(15 + i, 24)})
	t.ok(sim.issue(0, {type = &"sprout", pos = Vector2(15, 25)}) != "", "at most 10")
	t.ok(sim.issue(1, {type = &"sprout", pos = Vector2(80, 20)}) != "", "elves only")


func test_healing(t: T) -> void:
	var sim := World.make(3, [0, 1, 0], [&"elf", &"human", &"human"])
	sim.issue(0, {type = &"sprout", pos = Vector2(22, 16)})
	var hurt: Array[Entity] = []
	for i in 3:
		hurt.append(sim.spawn(&"human_vanguard", 2, Vector2(21 + i, 19)))
		hurt[i].hp = 20.0 + 20 * i
	World.run(sim, 2.0)
	t.near(hurt[0].hp, 26.0, 0.8, "3 per second, allies too")
	t.near(hurt[1].hp, 46.0, 0.8, "the second most injured")
	t.near(hurt[2].hp, 60.0, 0.01, "not the third")
	sim.sides[0].upgrades[&"elf_lifebloom_all"] = true
	World.run(sim, 2.0)
	t.near(hurt[2].hp, 66.0, 0.8, "everyone after the upgrade")
	hurt[0].hp = hurt[0].max_hp - 0.1
	World.run(sim, 2.0)
	t.eq(hurt[0].hp, hurt[0].max_hp, "never above full")


func test_absorb(t: T) -> void:
	var sim := _elves()
	var before := sim.sides[0].ore
	Combat.hurt(sim, sim.spawn(&"human_vanguard", 1, Vector2(20, 24)), 999.0, 0)
	t.eq(sim.sides[0].ore, before + 10, "20% of an enemy's cost")
	Combat.hurt(sim, sim.spawn(&"elf_thornling", 0, Vector2(20, 24)), 999.0, 1)
	t.eq(sim.sides[0].ore, before + 20, "and of their own")
	Combat.hurt(sim, sim.spawn(&"human_atlas", 1, Vector2(20, 24)), 9999.0, 0)
	Combat.hurt(sim, sim.spawn(&"human_vanguard", 1, Vector2(50, 50)), 999.0, 0)
	t.eq(sim.sides[0].ore, before + 20, "not mechs, not outside the network")


func test_poison(t: T) -> void:
	var sim := _elves()
	var target := sim.spawn(&"human_vanguard", 1, Vector2(50, 50))
	var archer := sim.spawn(&"elf_sporeling", 0, Vector2(50, 45))
	Combat.hit(sim, archer, target)
	Combat.hit(sim, archer, target)
	sim.remove(archer.id)
	World.run(sim, 6.0)
	t.near(target.hp, target.max_hp - 2 * archer.def.damage - 12, 0.3, "two hits, then 3 per second for 4 s, not stacked")


func test_root(t: T) -> void:
	var sim := _elves()
	var target := sim.spawn(&"human_vanguard", 1, Vector2(50, 50))
	var rootbound := sim.spawn(&"elf_rootbound", 0, Vector2(20, 20))
	Combat.hit(sim, rootbound, target)
	t.eq(target.move_speed(), 0.0, "held")
	World.run(sim, 1.6)
	t.ok(target.move_speed() > 0.0, "free after 1.5 s")
	Combat.hit(sim, rootbound, target)
	t.ok(target.move_speed() > 0.0, "not again so soon")
	World.run(sim, 4.5)
	Combat.hit(sim, rootbound, target)
	t.eq(target.move_speed(), 0.0, "again after 6 s")


func test_fast_and_frenzy(t: T) -> void:
	var sim := _elves()
	t.near(sim.spawn(&"elf_thornling", 0, Vector2(20, 20)).move_speed(), 4.95 * 1.25, 0.001, "fast")
	var beast := sim.spawn(&"elf_carnivora", 0, Vector2(20, 24))
	t.near(Combat.pause_between_attacks(beast), 1.5, 0.001, "calm")
	beast.hp = beast.max_hp * 0.4
	t.near(Combat.pause_between_attacks(beast), 1.5 / 1.3, 0.001, "30% faster below half health")


func test_a_seed_roots_as_fast_as_the_elderheart(t: T) -> void:
	var sim := World.make(2, [], [&"elf", &"human"])
	var seedling := sim.spawn(&"elf_bio_seed", 0, Vector2(48, 48))
	seedling.roots = 10
	World.run(sim, 5.0)
	t.near(seedling.roots, 10 + 20 * Network.HEART_GROWTH, Network.HEART_GROWTH, "20 steps of growth")
