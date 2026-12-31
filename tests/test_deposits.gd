extends RefCounted
## Deposits look emptier the more has been taken from them.

const HERE := Vector2(24.5, 16.5)
const FAR := Vector2(48.5, 80.5)


func test_four_looks(t: T) -> void:
	for pair: Array in [[1.0, 3], [0.67, 3], [0.66, 2], [0.34, 2], [0.33, 1], [0.0001, 1], [0.0, 0]]:
		t.eq(Defs.look_left(pair[0]), pair[1], "with %s of it left" % pair[0])


func test_players_are_told_once_they_see_it(t: T) -> void:
	var sim := World.make(2, [], [&"human", &"human"])
	var near := sim.spawn_deposit(HERE)
	var far := sim.spawn_deposit(FAR)
	var states: Array[ClientState] = [ClientState.new(sim.map.size), ClientState.new(sim.map.size)]
	var host := MatchHost.new(sim)
	var told := []
	host.outgoing.connect(func(side: int, channel: StringName, payload: Variant) -> void:
		if channel == &"event" and payload.type == &"left":
			told.append(side)
		states[side].apply(channel, payload))
	var mined := []
	states[0].mined.connect(func(id: int) -> void: mined.append(id))
	var wait := func() -> void:
		for i in 20:
			host.advance(Sim.DT)
	wait.call()
	t.eq(states[0].entities[near.id].left, 3, "full to begin with")
	near.stock = near.def.stock * 0.5
	far.stock = 0.0
	wait.call()
	t.eq(states[0].entities[near.id].left, 2, "half of it is gone")
	t.eq(mined, [near.id], "the screen hears about it")
	t.eq(states[0].entities[far.id].left, 3, "nobody has been to the far one")
	t.eq(states[1].entities[near.id].left, 3, "the other player can't see this one")
	t.eq(told, [0], "said only once")
	sim.spawn(&"human_worker", 0, FAR + Vector2(3, 0))
	wait.call()
	t.eq(states[0].entities[far.id].left, 0, "until someone goes there")


func test_every_look_has_its_model(t: T) -> void:
	var defs := Defs.load_all()
	for id in Defs.DEPOSITS:
		var before := INF
		for left in [3, 2, 1, 0]:
			var view := EntityView.make(id, defs, -1, left)
			t.ok(ResourceLoader.exists(EntityView.MODELS % Defs.deposit_look(id, left)), "%s with %d left has a model" % [id, left])
			t.ok(view.height <= before + 0.05, "%s doesn't grow: %.2f" % [id, view.height])
			t.near(view.radius, 1.5, 0.001, "and keeps its place")
			before = view.height
			view.free()


func test_the_mouse_stays_on_it_when_its_look_changes(t: T) -> void:
	var defs := Defs.load_all()
	var before := EntityView.make(&"deposit", defs, -1)
	before.set_hovered(true)
	var after := EntityView.make(&"deposit", defs, -1, 2)
	t.ok(not after._ring.visible, "no ring by itself")
	after.take_over(before)
	t.ok(after._ring.visible, "the ring goes on")
	before.free()
	after.free()
