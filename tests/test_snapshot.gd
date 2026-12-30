extends RefCounted

const VANGUARD := &"human_vanguard"
const FAR := Vector2(60, 60)


## A host wired straight to one ClientState per side, recording everything it sends.
class Wire:
	var sim: Sim
	var host: MatchHost
	var clients: Array[ClientState] = []
	var sent: Array[Array] = []

	func _init(sim_: Sim) -> void:
		sim = sim_
		for side in sim.sides:
			clients.append(ClientState.new(sim.map.size))
			sent.append([])
		host = MatchHost.new(sim)
		host.outgoing.connect(func(side: int, channel: StringName, payload: Variant) -> void:
			sent[side].append([channel, payload])
			clients[side].apply(channel, payload))

	func run(seconds: float) -> void:
		for i in roundi(seconds / Sim.DT):
			for client in clients:
				client.now += Sim.DT
			host.advance(Sim.DT)


func _ids_sent(list: Array, map_size: int) -> Dictionary:
	var ids := {}
	for message: Array in list:
		if message[0] == &"positions":
			for entry: Dictionary in Snapshot.decode(message[1], map_size).entries:
				ids[entry.id] = true
		elif message[0] == &"event" and message[1].has("id"):
			ids[message[1].id] = true
	return ids


func test_round_trip(t: T) -> void:
	var sim := World.make()
	var e := sim.spawn(&"human_breacher", 0, Vector2(12.345, 67.891))
	e.hp = 70.0
	e.shield = 21.0
	e.facing = -2.0
	var back: Dictionary = Snapshot.decode(Snapshot.encode(77, [e], 240)[0], 240)
	t.eq(back.tick, 77, "tick")
	var entry: Dictionary = back.entries[0]
	t.eq(entry.id, e.id, "id")
	t.ok(entry.pos.distance_to(e.pos) < 0.02, "position")
	t.near(entry.hp, 0.5, 1.0 / 255, "health")
	t.near(entry.shield, 0.5, 1.0 / 255, "shield")
	t.near(angle_difference(entry.facing, -2.0), 0.0, 0.03, "facing")


func test_packet_size(t: T) -> void:
	var sim := World.make()
	var many: Array[Entity] = []
	for i in 500:
		var e := Entity.new()
		e.id = i + 1000
		many.append(e)
	var seen := {}
	for packet in Snapshot.encode(1, many, sim.map.size):
		t.ok(packet.size() < 1200, "fits: %d" % packet.size())
		for entry: Dictionary in Snapshot.decode(packet, sim.map.size).entries:
			seen[entry.id] = true
	t.eq(seen.size(), 500, "none missing")
	t.eq(Snapshot.decode(PackedByteArray([1, 2, 3]), 96).entries.size(), 0, "a broken packet is empty")


func test_roots_arrive_exactly(t: T) -> void:
	var e := Entity.new()
	e.roots = 87
	t.eq(Snapshot.decode(Snapshot.encode(1, [e], 96)[0], 96).entries[0].roots, 87, "how far they reach")


func test_a_scarcely_alive_unit_is_not_shown_dead(t: T) -> void:
	var e := Entity.new()
	e.max_hp = 1000.0
	e.hp = 0.5
	t.ok(Snapshot.decode(Snapshot.encode(1, [e], 96)[0], 96).entries[0].hp > 0.0, "some health left")


func test_hidden_units_never_sent(t: T) -> void:
	var wire := Wire.new(World.make())
	wire.run(2.0)
	var ids := _ids_sent(wire.sent[0], wire.sim.map.size)
	t.ok(ids.size() >= 5, "own things are sent")
	for id: int in ids:
		t.ok(wire.sim.entities[id].side != 1, "no enemy ids")


func test_show_and_hide_unit(t: T) -> void:
	var wire := Wire.new(World.make())
	var enemy := wire.sim.spawn(VANGUARD, 1, FAR)
	enemy.def = enemy.def.duplicate()
	enemy.def.damage = 0
	var scout := wire.sim.spawn(&"human_worker", 0, FAR + Vector2(9, 0))
	wire.run(0.5)
	t.ok(wire.clients[0].entities.has(enemy.id), "seen")
	t.eq(wire.clients[0].entities[enemy.id].def_id, VANGUARD, "as what it is")
	wire.sim.remove(scout.id)
	wire.run(0.6)
	t.ok(not wire.clients[0].entities.has(enemy.id), "gone from view")


func test_remembered_building(t: T) -> void:
	var wire := Wire.new(World.make())
	var building := wire.sim.spawn(&"human_war_academy", 1, FAR)
	var scout := wire.sim.spawn(&"human_worker", 0, FAR + Vector2(6, 0))
	wire.run(0.5)
	wire.sim.remove(scout.id)
	wire.run(0.6)
	t.ok(wire.clients[0].entities[building.id].remembered, "stays as remembered")
	wire.sim.remove(building.id)
	wire.run(0.6)
	t.ok(wire.clients[0].entities.has(building.id), "destroyed out of sight: nobody told us")
	wire.sim.spawn(&"human_worker", 0, FAR + Vector2(6, 0))
	wire.run(0.6)
	t.ok(not wire.clients[0].entities.has(building.id), "gone once we look again")


func test_unknown_and_late_ids_ignored(t: T) -> void:
	var client := ClientState.new(96)
	var ghost := Entity.new()
	ghost.id = 5
	client.apply(&"positions", Snapshot.encode(1, [ghost], 96)[0])
	client.apply(&"event", {type = &"hide", id = 5})
	client.apply(&"event", {type = &"died", id = 5})
	client.apply(&"event", {type = &"remember", id = 5})
	t.eq(client.entities.size(), 0, "nothing appears")


func test_old_packets_ignored(t: T) -> void:
	var client := ClientState.new(96)
	var e := Entity.new()
	e.id = 5
	client.apply(&"event", {type = &"show", id = 5, def = VANGUARD, side = 0, pos = Vector2(10, 10), finished = true})
	e.pos = Vector2(20, 20)
	client.apply(&"positions", Snapshot.encode(9, [e], 96)[0])
	e.pos = Vector2(12, 12)
	client.apply(&"positions", Snapshot.encode(8, [e], 96)[0])
	client.now += 5.0
	t.ok(client.position_at(5, client.now).distance_to(Vector2(20, 20)) < 0.1, "newest wins")


func test_motion_is_smooth(t: T) -> void:
	var wire := Wire.new(World.make())
	var unit := wire.sim.spawn(VANGUARD, 0, Vector2(30, 30))
	wire.run(0.5)
	wire.host.submit(0, {type = &"move", units = [unit.id], pos = Vector2(50, 30)})
	wire.run(1.0)
	var last := wire.clients[0].position_at(unit.id, wire.clients[0].now)
	for i in 20:
		wire.run(Sim.DT)
		var at := wire.clients[0].position_at(unit.id, wire.clients[0].now)
		t.near(at.distance_to(last), 4.5 * Sim.DT, 0.06, "even steps")
		last = at


func test_own_state_private(t: T) -> void:
	var wire := Wire.new(World.make())
	wire.sim.sides[1].minerals = 777
	wire.run(1.0)
	t.near(wire.clients[0].own.minerals, 301.0, 0.5, "my money")
	t.near(wire.clients[1].own.minerals, 778.0, 0.5, "their money, told only to them")


func test_fog_reaches_client(t: T) -> void:
	var wire := Wire.new(World.make())
	wire.run(1.0)
	t.eq(wire.clients[0].fog_level(wire.sim.map.starts[0]), 2, "home is visible")
	t.eq(wire.clients[0].fog_level(FAR), 0, "far is unexplored")


func test_refusal_and_ending(t: T) -> void:
	var wire := Wire.new(World.make())
	var reasons: Array[String] = []
	wire.clients[0].refused.connect(func(reason: String) -> void: reasons.append(reason))
	t.ok(wire.host.submit(0, {}) != "", "refused")
	t.eq(reasons.size(), 1, "and the player hears why")
	wire.host.submit(1, {type = &"surrender"})
	wire.run(0.5)
	t.eq(wire.clients[0].winner_team, 0, "winner knows")
	t.eq(wire.clients[1].winner_team, 0, "loser knows")
	t.ok(wire.clients[0].defeated.has(1), "who is out")


func test_stall_does_not_snowball(t: T) -> void:
	var sim := World.make()
	var host := MatchHost.new(sim)
	host.advance(10.0)
	t.eq(sim.tick, 5, "at most 5 steps at once")


func test_new_shape_is_shown_again(t: T) -> void:
	var wire := Wire.new(World.make(2, [], [&"dwarf", &"orc"]))
	var tower := wire.sim.spawn(&"dwarf_stonebreaker_cannon", 0, Vector2(24, 24))
	var raider := wire.sim.spawn(&"orc_gretchin_raider", 1, wire.sim.map.starts[1] + Vector2(5, 5))
	wire.run(0.5)
	wire.host.submit(0, {type = &"detach", units = [tower.id]})
	wire.run(3.3)
	t.eq(wire.clients[0].entities[tower.id].def_id, &"dwarf_stonebreaker_cannon_mobile", "the client sees a walker")
	wire.host.submit(1, {type = &"paratroop", units = [raider.id], pos = wire.sim.map.starts[1] + Vector2(-8, 5)})
	wire.run(0.2)
	var seen := wire.clients[1].entities[raider.id]
	t.ok(seen.airborne, "falling is shown")
	t.ok(wire.clients[1].position_at(raider.id, wire.clients[1].now).distance_to(raider.pos) < 0.1,
			"no slide across the map")


func test_each_race_reports_its_state(t: T) -> void:
	var wire := Wire.new(World.make(2, [], [&"dwarf", &"orc"]))
	var golem := wire.sim.spawn(&"dwarf_iron_golem", 0, Vector2(24, 24))
	wire.host.submit(0, {type = &"anchor", units = [golem.id]})
	wire.run(0.5)
	t.ok(wire.clients[0].entities[golem.id].changing, "digging in")
	wire.run(3.0)
	t.ok(wire.clients[0].entities[golem.id].anchored, "dug in")
	wire.sim.sides[1].drop_wait = 30.0
	wire.run(0.5)
	t.near(wire.clients[1].own.drop_wait, 29.5, 0.3, "wait for the next drop")


func test_computer_takes_over(t: T) -> void:
	var wire := Wire.new(World.make(2))
	wire.run(1.0)
	var sent: Array[int] = []
	wire.host.outgoing.connect(func(side: int, _channel: StringName, _payload: Variant) -> void: sent.append(side))
	wire.host.take_over(1, true)
	t.ok(wire.clients[0].taken_over.has(1), "the others are told")
	sent.clear()
	wire.run(20.0)
	t.ok(not sent.has(1), "nothing is sent for a computer's side")
	t.ok(wire.sim.sides[1].alive, "the side plays on")
	t.ok(wire.sim.structures.any(func(e: Entity) -> bool: return e.side == 1 and e.def.role == "melee"), "and builds")
	t.ok(not wire.sim.structures.any(func(e: Entity) -> bool: return e.side == 0 and e.def.role == "melee"),
			"nobody plays for the human")


func test_scores(t: T) -> void:
	var sim := World.make(3, [0, 0, 1])
	var wire := Wire.new(sim)
	var mine := sim.spawn(VANGUARD, 0, Vector2(40, 40))
	var theirs := sim.spawn(VANGUARD, 2, Vector2(41, 40))
	Combat.hurt(sim, theirs, 10000.0, 0)
	Combat.hurt(sim, mine, 10000.0, 2)
	Combat.hurt(sim, sim.spawn(&"human_war_academy", 2, Vector2(60.5, 40.5)), 100000.0, 1)
	sim.sides[0].minerals = 1000
	var hall := World.of(sim, 0, &"human_command_nexus")[0]
	sim.issue(0, {type = &"train", target = hall.id, def = &"human_worker"})
	hall.queue[0].left = 0.0
	wire.run(8.0)
	var scores: Array = wire.clients[0].own.scores
	t.eq([scores[0].felled, scores[0].lost, scores[0].trained], [1.0, 1.0, 1.0], "my own")
	t.ok(scores[0].mined > 0, "with what was mined")
	t.eq(scores[1].razed, 1, "my ally's")
	t.eq(scores[2], {}, "the enemy's stay secret")
	t.eq(wire.clients[2].own.scores[2].felled, 1, "they know their own")
	Victory.defeat(sim, sim.sides[2])
	wire.run(0.5)
	t.eq(wire.clients[0].own.scores[2].felled, 1, "all is told when it is over")
