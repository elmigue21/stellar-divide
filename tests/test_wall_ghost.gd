extends RefCounted
## Laying a wall on the screen: what shows while the mouse is dragged, and the buttons for it.

const HERE := Vector2(10.5, 10.5)


func _problem(pos: Vector2) -> String:
	return "Something is in the way." if pos.x > 13.0 else ""


func test_a_piece_for_every_metre(t: T) -> void:
	var ghost := WallGhost.new(&"human_wall", Defs.load_all(), 0)
	ghost.stretch(HERE, HERE + Vector2(5, 0), _problem, 1000.0)
	t.eq(ghost.pieces(), 6, "six")
	t.eq(ghost.good, 3, "three can go there")
	t.eq(ghost.problem, "", "so the order can be given")
	ghost.stretch(HERE, HERE, _problem, 1000.0)
	t.eq(ghost.pieces(), 1, "and back to one")
	ghost.stretch(HERE + Vector2(5, 0), HERE + Vector2(5, 0), _problem, 1000.0)
	t.eq(ghost.problem, "Something is in the way.", "nothing fits")
	ghost.free()


func test_it_shows_how_far_the_ore_goes(t: T) -> void:
	var defs := Defs.load_all()
	var ghost := WallGhost.new(&"human_wall", defs, 0)
	var price: float = defs.building(&"human_wall").cost
	ghost.stretch(HERE, HERE + Vector2(0, 5), func(_pos: Vector2) -> String: return "", price * 4.5)
	t.eq(ghost.good, 4, "four")
	t.eq(ghost.note(), "4 pieces, %d Ore" % (price * 4), "and what that costs")
	ghost.free()


func _selection(ids: Array) -> Selection:
	var state := ClientState.new(96)
	var defs := Defs.load_all()
	for i in ids.size():
		state.apply(&"event", {type = &"show", id = i + 1, def = ids[i], side = 0, pos = HERE + Vector2(i, 0), finished = true})
	return Selection.new(state, defs, [{race = String(ids[0]).get_slice("_", 0), team = 0}, {race = "human", team = 1}], 0)


func _offer(ids: Array) -> Array:
	var s := _selection(ids)
	s.pick(range(1, ids.size() + 1))
	var hud := Hud.new(s)
	var offer := hud._what_to_offer()
	hud.free()
	return offer


func test_builders_have_it_at_hand(t: T) -> void:
	for race: String in ["human", "elf", "dwarf", "orc"]:
		t.ok(_offer([StringName(race + "_worker")]).has([&"build", StringName(race + "_wall")]), race)
	t.ok(not _offer([&"human_vanguard"]).has([&"build", &"human_wall"]), "not soldiers")


func test_it_can_be_taken_down(t: T) -> void:
	for race: String in ["human", "orc"]:
		t.ok(_offer([StringName(race + "_wall")]).has([&"cancel", 1]), race)
	t.ok(not _offer([&"human_supply_relay"]).has([&"cancel", 1]), "others can't")
