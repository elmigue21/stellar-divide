extends RefCounted

const HALL := &"human_command_nexus"


func _raze(sim: Sim, side: int) -> void:
	for e in World.of(sim, side, HALL):
		sim.remove(e.id)


func test_defeat_when_buildings_gone(t: T) -> void:
	var sim := World.make()
	World.run(sim, 1.0)
	t.eq(sim.winner_team, -1, "still going")
	sim.spawn(&"human_war_academy", 1, Vector2(50.5, 50.5), false)
	sim.spawn_special(&"human_rally_flag", 1, Vector2(60, 60))
	_raze(sim, 1)
	World.run(sim, 0.5)
	t.ok(not sim.sides[1].alive, "sites and flags don't save a side")
	t.eq(sim.winner_team, 0, "the other side wins")
	t.ok(sim.entities.values().all(func(e: Entity) -> bool: return e.side != 1), "its things are gone")


func test_any_building_keeps_a_side_alive(t: T) -> void:
	var sim := World.make()
	sim.spawn(&"human_bastion_turret", 1, Vector2(60, 60))
	_raze(sim, 1)
	World.run(sim, 1.0)
	t.ok(sim.sides[1].alive, "a tower is enough")


func test_last_team_wins(t: T) -> void:
	var sim := World.make(4, [0, 0, 1, 2])
	_raze(sim, 0)
	_raze(sim, 2)
	World.run(sim, 0.5)
	t.eq(sim.winner_team, -1, "two teams left")
	_raze(sim, 3)
	World.run(sim, 0.5)
	t.eq(sim.winner_team, 0, "the team wins, fallen ally included")


func test_surrender(t: T) -> void:
	var sim := World.make(3)
	t.eq(sim.issue(1, {type = &"surrender"}), "", "accepted")
	t.ok(not sim.sides[1].alive, "out")
	t.eq(sim.winner_team, -1, "two left")
	t.ok(sim.issue(1, {type = &"surrender"}) != "", "no orders afterwards")
	sim.issue(2, {type = &"surrender"})
	t.eq(sim.winner_team, 0, "one left")


func test_reveal_after_three_minutes(t: T) -> void:
	var sim := World.make()
	var tower := sim.spawn(&"human_bastion_turret", 1, Vector2(60, 60))
	var unit := sim.spawn(&"human_vanguard", 1, Vector2(64, 64))
	_raze(sim, 1)
	World.run(sim, 179.0)
	t.ok(not sim.can_see(0, tower), "hidden before")
	World.run(sim, 2.0)
	t.ok(sim.can_see(0, tower), "shown after 3 minutes")
	t.ok(not sim.can_see(0, unit), "buildings only")
	sim.spawn(HALL, 1, Vector2(70, 70))
	World.run(sim, 1.0)
	t.ok(not sim.can_see(0, tower), "hidden again once rebuilt")


func test_single_team_never_ends(t: T) -> void:
	var sim := World.make(1)
	World.run(sim, 2.0)
	t.eq(sim.winner_team, -1, "keeps going")
