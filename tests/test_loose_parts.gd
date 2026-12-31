extends RefCounted
## Capes, beards and aerials swing by the laws of motion.

const DT := 1.0 / 60.0


func _run(view: EntityView, seconds: float, speed: float, each := Callable(), dt := DT) -> void:
	for i in roundi(seconds / dt):
		view.position.x += speed * dt
		view.animate(dt, 0.0)
		if each.is_valid():
			each.call()


func _wearing(def_id: StringName, part: String) -> Array:
	var view := EntityView.make(def_id, Defs.load_all(), 0)
	for loose: LooseParts.Part in view.motion.loose.parts:
		if String(loose.node.name).contains(part):
			return [view, loose]
	return [view, null]


## How far forwards the free end hangs, as a share of its length.
func _ahead(loose: LooseParts.Part) -> float:
	return loose.tip(1).x - loose.hang.x


func test_every_loose_part_swings(t: T) -> void:
	for pair: Array in [[&"orc_gretchin_raider", "Cape"], [&"orc_gretchin_raider", "Loincloth"], [&"dwarf_ironguard", "Beard"],
			[&"dwarf_ironguard", "Tabard"], [&"elf_thornling", "Leaf"], [&"human_worker", "Antenna"]]:
		var worn := _wearing(pair[0], pair[1])
		var loose: LooseParts.Part = worn[1]
		if loose == null:
			t.ok(false, "%s has no %s" % pair)
			continue
		var least := [INF]
		var most := [-INF]
		_run(worn[0], 1.0, 4.0)
		_run(worn[0], 1.0, 0.0, func() -> void:
			least[0] = minf(least[0], _ahead(loose))
			most[0] = maxf(most[0], _ahead(loose)))
		t.ok(most[0] - least[0] > 0.03, "%s's %s moves, %.2f" % [pair[0], pair[1], most[0] - least[0]])
		worn[0].free()


func test_a_cape_trails_then_settles(t: T) -> void:
	var worn := _wearing(&"orc_gretchin_raider", "Cape")
	var loose: LooseParts.Part = worn[1]
	_run(worn[0], 1.5, 0.0)
	var rest := _ahead(loose)
	var early := [0.0, 0.0]
	_run(worn[0], 0.1, 4.0)
	early = [loose.turned(0).length(), loose.turned(1).length()]
	t.ok(early[1] < early[0], "the hem starts later than the collar")
	_run(worn[0], 1.5, 4.0)
	t.ok(_ahead(loose) < rest - 0.35, "streams out behind at a run, %.2f" % _ahead(loose))
	_run(worn[0], 4.0, 0.0)
	t.near(_ahead(loose), rest, 0.06, "and hangs still again")
	worn[0].free()


func test_an_aerial_whips_both_ways(t: T) -> void:
	var worn := _wearing(&"human_worker", "Antenna")
	var loose: LooseParts.Part = worn[1]
	_run(worn[0], 1.0, 4.0)
	var swings := []
	_run(worn[0], 1.0, 0.0, func() -> void: swings.append(_ahead(loose)))
	t.ok(swings.max() > 0.04 and swings.min() < -0.02, "past upright and back, %.2f to %.2f" % [swings.min(), swings.max()])
	_run(worn[0], 3.0, 0.0)
	t.near(_ahead(loose), 0.0, 0.05, "then stands")
	worn[0].free()


func test_cloth_stays_out_of_the_body(t: T) -> void:
	for pair: Array in [[&"orc_gretchin_raider", "Cape"], [&"dwarf_ironguard", "Beard"], [&"dwarf_ironguard", "Tabard"], [&"elf_thornling", "Leaf"]]:
		var worn := _wearing(pair[0], pair[1])
		var loose: LooseParts.Part = worn[1]
		var inside := [0.0]
		var watch := func() -> void:
			for link in 2:
				inside[0] = maxf(inside[0], -(loose.tip(link) - loose.hang).dot(loose.outwards))
		for i in 3:
			_run(worn[0], 0.6, 4.5, watch)
			_run(worn[0], 0.6, 0.0, watch)
			worn[0].attacked()
			_run(worn[0], 0.6, 0.0, watch)
		t.ok(inside[0] < 0.12, "%s's %s, %.2f" % [pair[0], pair[1], inside[0]])
		worn[0].free()


func test_longer_things_swing_slower(t: T) -> void:
	var beats := []
	for long: float in [0.2, 0.8]:
		var loose := LooseParts.Part.new()
		loose.long = long
		loose.stiff = 0.0
		loose.damp = 0.05
		loose.turn[0] = Vector3(0, 0, 0.4)
		loose.turn[1] = Vector3(0, 0, 0.4)
		var time := 0.0
		while loose.turn[0].z > 0.0 and time < 5.0:
			loose.step(Vector3.DOWN * 9.8, 0.005)
			time += 0.005
		beats.append(time)
	t.near(beats[1] / beats[0], 2.0, 0.25, "four times as long takes twice the time")


func test_steady_when_the_picture_stutters(t: T) -> void:
	for def_id: StringName in [&"orc_gretchin_raider", &"dwarf_ironguard", &"human_worker"]:
		var view := EntityView.make(def_id, Defs.load_all(), 0)
		var worst := [0.0]
		var watch := func() -> void:
			for loose: LooseParts.Part in view.motion.loose.parts:
				worst[0] = maxf(worst[0], loose.turned(1).length()) if loose.turned(1).is_finite() else INF
		for i in 6:
			_run(view, 1.0, 4.5, watch, 0.1)
			_run(view, 0.5, 0.0, watch, 0.1)
		t.ok(worst[0] < 2.5, "%s, %.2f" % [def_id, worst[0]])
		view.die()
		_run(view, 3.0, 0.0, watch)
		t.ok(worst[0] < 2.6, "%s falling, %.2f" % [def_id, worst[0]])
		view.free()


func test_cloth_of_the_fallen_lies_down(t: T) -> void:
	for def_id: StringName in [&"orc_gretchin_raider", &"dwarf_ironguard", &"elf_thornling"]:
		# Each one starts at another moment of the wind, so there are a few.
		for sway: float in [2.0, 2.0, 2.0, 2.0, 2.0, 7.0]:
			var view := EntityView.make(def_id, Defs.load_all(), 0)
			view.motion._seed = sway
			_run(view, 0.5, 0.0)
			view.die()
			_run(view, 1.7, 0.0)
			for loose: LooseParts.Part in view.motion.loose.parts:
				var place := LooseParts.place_of(loose.node)
				var end := place * (loose.tip(1) * loose.long)
				var what := "%s's %s" % [def_id, loose.node.name]
				t.ok(end.y > minf(place.origin.y, 0.0) - 0.05, "%s isn't in the ground, %.2f" % [what, end.y])
				t.ok(end.y < place.origin.y + 0.1 * view.motion._tall, "%s doesn't stand up, %.2f above" % [what, end.y - place.origin.y])
			view.free()


func test_a_planted_flag_waves(t: T) -> void:
	var view := EntityView.make(&"human_rally_flag", Defs.load_all(), 0)
	t.ok(view.cloth != null and view.cloth.parts.size() == 1, "it has its cloth")
	if view.cloth != null and view.cloth.parts.size() == 1:
		var flag := view.cloth.parts[0]
		var least := INF
		var most := 0.0
		for i in 600:
			view.animate(DT, 0.0)
			if i > 60:
				least = minf(least, flag.turn[1].length())
				most = maxf(most, flag.turn[1].length())
		t.ok(most > 0.15 and most < 0.9, "the wind lifts it, but doesn't throw it about: %.2f" % most)
		t.ok(most - least > 0.1, "in gusts, %.2f to %.2f" % [least, most])
		view.position.x += 0.001
		view.animate(DT, 2.0)
		t.near(view.cloth.parts[0].node.get_parent().rotation.y, 0.0, 0.001, "the mast doesn't turn")
	view.free()
