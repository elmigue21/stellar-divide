extends RefCounted
## Which button sits where on the command card, and which key presses it.


## {key: what} for a card.
func _keys(offer: Array, for_units: bool) -> Dictionary:
	var keys := {}
	var slots := {}
	for spot: Dictionary in Shortcuts.lay_out(offer, for_units):
		keys[spot.key] = spot.item[-1]
		slots[spot.slot] = true
	assert(slots.size() == offer.size())
	return keys


func test_buildings_use_the_grid_in_order(t: T) -> void:
	var offer := range(10).map(func(i: int) -> Array: return [&"train", i])
	t.eq(_keys(offer, false), {"Q": 0, "W": 1, "E": 2, "R": 3, "T": 4, "A": 5, "S": 6, "D": 7, "F": 8, "G": 9}, "row by row")
	t.eq(Shortcuts.lay_out(offer, false).map(func(spot: Dictionary) -> int: return spot.slot), range(10), "each where its key is")


func test_unit_orders_keep_their_keys(t: T) -> void:
	var offer := [[&"move"], [&"attack_move"], [&"stop"], [&"defend"], [&"hold"], [&"patrol"], [&"guard"], [&"open_build"], [&"detach"], [&"anchor"]]
	t.eq(_keys(offer, true), {"M": &"move", "A": &"attack_move", "S": &"stop", "D": &"defend", "X": &"hold", "Z": &"patrol",
			"G": &"guard", "B": &"open_build", "Q": &"detach", "W": &"anchor"}, "orders as in the document, skills from Q")
	for spot: Dictionary in Shortcuts.lay_out(offer, true):
		if spot.key != "M":
			t.eq(Shortcuts.GRID[spot.slot], spot.key, "%s sits where its key is" % spot.key)


func test_the_build_page_opens_with_b_everywhere(t: T) -> void:
	t.eq(_keys([[&"train", 1], [&"open_build"]], false), {"Q": 1, "B": &"open_build"}, "from a building too")


func test_every_race_fits(t: T) -> void:
	var defs := Defs.load_all()
	for race: StringName in [&"human", &"elf", &"dwarf", &"orc"]:
		for kind: StringName in [&"building", &"upgrade"]:
			var offer: Array = defs.ids_for(race, kind).map(func(id: StringName) -> Array: return [kind, id])
			if offer.size() > Shortcuts.LAST + 1:
				# The one left out is the wall, which workers have on their own card.
				offer = offer.filter(func(item: Array) -> bool: return defs.building(item[1]).role != "wall")
			offer.append([&"back"])
			t.eq(Shortcuts.lay_out(offer, false).size(), mini(offer.size(), Shortcuts.LAST + 1), "%s %ss" % [race, kind])


func test_help_names_every_order(t: T) -> void:
	var told := ""
	for section: Array in Shortcuts.HELP:
		for line: Array in section[1]:
			told += " %s " % line[0]
	for key: String in Shortcuts.ORDERS.values():
		t.ok(told.contains(" %s " % key), "%s is explained" % key)
