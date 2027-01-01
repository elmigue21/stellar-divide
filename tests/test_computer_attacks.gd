extends RefCounted
## How the computer opponent spends its troops.

const FAR := Vector2(80, 80)


func _army(sim: Sim, count: int) -> void:
	for i in count:
		sim.spawn(&"human_vanguard", 0, Vector2(24 + i % 6, 22 + i / 6))


func _think(brain: Computer) -> void:
	brain._take_stock()
	brain._command()


func test_a_lost_party_is_not_followed_by_the_next(t: T) -> void:
	var sim := World.make()
	sim.spawn_beacon(Vector2(48, 48))
	_army(sim, 16)
	var brain := Computer.new(sim, 0)
	brain._next_wave = 100  # Only the party matters here.
	_think(brain)
	t.eq(brain._party.size(), Computer.PARTY, "some go to the beacon")
	for id in brain._party.duplicate():
		sim.remove(id)
	_army(sim, 4)
	_think(brain)
	t.eq(brain._party.size(), 0, "nobody walks after them at once")
	sim.tick += int(Computer.ERRAND_SECONDS / Sim.DT) + 1
	_think(brain)
	t.eq(brain._party.size(), Computer.PARTY, "later it tries again")


func test_it_does_not_wait_for_ever_to_attack(t: T) -> void:
	var sim := World.make()
	_army(sim, 10)
	var brain := Computer.new(sim, 0)
	brain._next_wave = 40
	_think(brain)
	t.ok(brain._wave.is_empty(), "ten are too few for now")
	sim.tick = int(Computer.PATIENCE / Sim.DT)
	_think(brain)
	t.ok(brain._wave.is_empty(), "and still are after a while")
	sim.tick = int((Computer.PATIENCE + 40 * Computer.IMPATIENCE) / Sim.DT)
	_think(brain)
	t.eq(brain._wave.size(), 10, "in the end it goes with what it has")


func test_a_handful_never_attacks(t: T) -> void:
	var sim := World.make()
	_army(sim, Computer.SMALLEST_WAVE - 1)
	var brain := Computer.new(sim, 0)
	sim.tick = 100000
	_think(brain)
	t.ok(brain._wave.is_empty(), "however long it waited")


func test_ore_comes_first_when_corepower_lies_about(t: T) -> void:
	for spare: float in [0.0, 1000.0]:
		var sides: Array[Side] = [Side.make(0, 0, &"human", "A"), Side.make(1, 1, &"human", "B")]
		var sim := Sim.new(Defs.load_all(), MapGen.generate(3, 2), sides)
		var home := sim.map.starts[0]
		for role: String in ["melee", "ranged", "ground_tower", "upgrade", "heavy"]:
			sim.spawn(sim.defs.building_for(&"human", role), 0, sim.nav.nearest_free(home + Vector2(4, 4)))
		sim.spawn(sim.defs.building_for(&"human", "core"), 0, sim.map.cores[0])
		for i in 2:
			sim.spawn(sim.defs.building_for(&"human", "resource"), 0, sim.map.deposits[i])
		for i in 12:
			sim.spawn(&"human_vanguard", 0, sim.nav.nearest_free(home + Vector2(i % 4, 6)))
		sim.sides[0].corepower = spare
		var brain := Computer.new(sim, 0)
		brain._take_stock()
		brain._build()
		t.eq(brain._claim_role == "resource" and brain._claim != Vector2.INF, spare > 0.0, "with %d Corepower" % spare)


func _elves(army: int) -> Sim:
	var sides: Array[Side] = [Side.make(0, 0, &"elf", "A"), Side.make(1, 1, &"human", "B")]
	var sim := Sim.new(Defs.load_all(), MapGen.generate(3, 2), sides)
	var home := sim.map.starts[0]
	sim.spawn(&"elf_worldroot_conduit", 0, sim.map.cores[0])
	sim.spawn(&"elf_nectar_well", 0, sim.map.deposits[0])
	for role: String in ["melee", "ranged", "ground_tower"]:
		sim.spawn(sim.defs.building_for(&"elf", role), 0, sim.nav.nearest_free(home + Vector2(4, 4)))
	for i in army:
		sim.spawn(&"elf_thornling", 0, sim.nav.nearest_free(home + Vector2(i % 5, 6)))
	sim.sides[0].ore = 2000
	sim.sides[0].corepower = 200
	for i in 200:
		Network.step(sim)
		sim.tick += 1
	return sim


func test_a_growing_supply_building_counts(t: T) -> void:
	var sim := _elves(18)
	var brain := Computer.new(sim, 0)
	for i in 2:
		brain._take_stock()
		brain._build()
	var growing := World.of(sim, 0, &"elf_verdant_spreader")
	t.eq(growing.size(), 1, "one is enough for now")


func test_the_seed_carrier_is_ready_when_the_ground_is(t: T) -> void:
	var sim := _elves(9)
	var brain := Computer.new(sim, 0)
	brain._take_stock()
	brain._build()
	t.ok(brain._claim != Vector2.INF and not sim.is_visible(0, brain._claim), "it wants ground nobody has seen")
	var hall := World.of(sim, 0, &"elf_elderheart")[0]
	t.ok(hall.queue.any(func(job: Dictionary) -> bool: return job.def == &"elf_seed_carrier"), "and trains the carrier already")


func test_running_out_of_ore_makes_it_bold(t: T) -> void:
	for left: float in [3000.0, 100.0]:
		var sim := _elves(7)
		for e in sim.structures:
			if e.def_id == &"deposit" and e.pos.distance_to(sim.map.deposits[0]) < 1.0:
				e.stock = left
		var brain := Computer.new(sim, 0)
		brain._take_stock()
		brain._build()
		brain._command()
		var marching := sim.units.filter(func(e: Entity) -> bool:
			return e.side == 0 and e.def_id == &"elf_thornling" and brain._claim != Vector2.INF and e.order.get("pos", Vector2.INF).distance_to(brain._claim) < 1.0)
		t.eq(marching.size(), 7 if left < 1000.0 else 0, "with %d Ore left in the ground" % left)


func test_sprouts_wait_for_a_second_well(t: T) -> void:
	var sim := _elves(9)
	sim.sides[0].ore = 300
	var brain := Computer.new(sim, 0)
	brain._take_stock()
	brain._use_specialty()
	t.ok(sim.specials.is_empty(), "one well: the Ore is for the next")
	sim.spawn(&"elf_nectar_well", 0, sim.map.deposits[1])
	brain._take_stock()
	brain._use_specialty()
	t.eq(sim.specials.size(), 1, "two wells")


func test_the_seed_carrier_follows_the_army(t: T) -> void:
	var sim := _elves(12)
	var home := sim.map.starts[0]
	var carrier := sim.spawn(&"elf_seed_carrier", 0, sim.nav.nearest_free(home + Vector2(5, 5)))
	var brain := Computer.new(sim, 0)
	brain._take_stock()
	brain._build()
	t.ok(brain._claim != Vector2.INF and not sim.is_visible(0, brain._claim), "the ground is still unseen")
	var goal: Vector2 = carrier.order.get("pos", home)
	t.ok(goal.distance_to(brain._claim) < home.distance_to(brain._claim) - 5.0, "it sets out")
	t.ok(goal.distance_to(brain._claim) > Computer.NEAR, "but stays behind the fighting")
