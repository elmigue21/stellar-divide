extends RefCounted
## Siege vehicles: each race builds one against troops, one against buildings and one against aircraft.
## They are kept in data/shelved.json, out of the game for now.

const RACES: Array[StringName] = [&"human", &"elf", &"dwarf", &"orc"]
const MID := Vector2(48, 48)


func _vehicles(d: Defs, race: StringName) -> Dictionary:
	var by_kind := {}
	for id in d.ids_for(race, &"unit"):
		if d.unit(id).role.begins_with("vehicle"):
			by_kind[d.unit(id).attack] = id
	return by_kind


func test_every_race_has_all_three_and_a_place_to_build_them(t: T) -> void:
	var d := Defs.load_all(true)
	for race in RACES:
		var place := d.building_for(race, "vehicle")
		t.ok(place != &"", "%s has a building for them" % race)
		var three := _vehicles(d, race)
		for kind: String in ["crowd", "siege", "flak"]:
			t.ok(three.has(kind), "%s has one for %s" % [race, kind])
			if three.has(kind):
				t.eq(d.unit(three[kind]).from, String(place), "%s comes from there" % three[kind])
				t.ok(Repair.is_machine(d.unit(three[kind])), "and can be mended")


func test_the_siege_one_outranges_towers(t: T) -> void:
	var d := Defs.load_all(true)
	for race in RACES:
		var gun := d.unit(_vehicles(d, race).siege)
		for other in RACES:
			t.ok(gun.range > d.building(d.building_for(other, "ground_tower")).range + 1.5, "%s against a tower of the %s" % [gun.name, other])


func test_it_takes_a_tower_apart_unharmed(t: T) -> void:
	var sim := World.make(2, [], [], true)
	var gun := sim.spawn(_vehicles(sim.defs, &"human").siege, 0, MID - Vector2(20, 0))
	sim.spawn(&"human_survey_scout", 0, MID - Vector2(0, 14))
	var tower := sim.spawn(&"human_bastion_turret", 1, MID)
	sim.issue(0, {type = &"attack", units = [gun.id], target = tower.id})
	World.run(sim, 45)
	t.ok(not sim.entities.has(tower.id), "the tower falls")
	t.eq(gun.hp, gun.max_hp, "and never reaches it")


func test_the_flak_one_only_shoots_upwards(t: T) -> void:
	var d := Defs.load_all(true)
	for race in RACES:
		t.eq(d.unit(_vehicles(d, race).flak).targets, "air", race)


func test_every_building_fits_on_the_card(t: T) -> void:
	var d := Defs.load_all(true)
	for race in RACES:
		# Workers have the wall on their own card.
		var all := d.ids_for(race, &"building").filter(func(id: StringName) -> bool: return d.building(id).role != "wall")
		var offer: Array = all.map(func(id: StringName) -> Array: return [id])
		offer.append([&"back"])
		var laid := Shortcuts.lay_out(offer, false)
		for id: StringName in all:
			t.ok(laid.any(func(spot: Dictionary) -> bool: return spot.item[0] == id and spot.slot <= Shortcuts.LAST), "%s has a button" % id)


func test_each_has_its_own_icon(t: T) -> void:
	var d := Defs.load_all(true)
	var seen := {}
	for role: String in ["vehicle", "vehicle_1", "vehicle_2", "vehicle_3", "mech_1"]:
		for table: Dictionary in [d.units, d.buildings]:
			for id: StringName in table:
				if table[id].get("role") == role and table[id].race == "human":
					var icon := Style.icon_for(table[id])
					t.ok(not seen.has(icon), "%s: nobody else has its icon" % id)
					t.ok(not "icon_upgrade" in icon.resource_path, "%s: it is drawn" % id)
					seen[icon] = id
					if role.begins_with("vehicle"):
						t.eq(Style.tier_of(table[id]), "", "three jobs, not three steps")


func test_they_are_out_of_the_game_for_now(t: T) -> void:
	var d := Defs.load_all()
	var all := Defs.load_all(true)
	for race in RACES:
		t.eq(_vehicles(d, race), {}, "%s has none" % race)
		t.eq(d.building_for(race, "vehicle"), &"", "nor a place to build them")
		t.eq(_vehicles(all, race).size(), 3, "but they are kept")
