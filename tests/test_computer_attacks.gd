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
