extends RefCounted
## The opening in the router must never outlive the game.

const NOTE := "user://test_port.cfg"
const PORT := 7841


## Stands in for a router: forgets openings when their time is up.
class FakeRouter extends RefCounted:
	var openings: Dictionary[int, float] = {}
	var limits := true
	var refuses := false
	var outside := "8.8.8.8"

	func add(port: int, seconds: int) -> bool:
		if refuses or (seconds > 0 and not limits):
			return false
		openings[port] = INF if seconds == 0 else float(seconds)
		return true

	func remove(port: int) -> bool:
		return openings.erase(port)

	func address() -> String:
		return outside

	func pass_time(seconds: float) -> void:
		for port: int in openings.keys():
			openings[port] -= seconds
			if openings[port] <= 0.0:
				openings.erase(port)


func _opener(router: FakeRouter) -> PortOpener:
	return PortOpener.new(func() -> FakeRouter: return router, NOTE)


func _settle(opener: PortOpener) -> void:
	while opener.busy():
		OS.delay_msec(5)


func test_it_closes_when_the_host_leaves(t: T) -> void:
	var router := FakeRouter.new()
	var opener := _opener(router)
	opener.open(PORT)
	_settle(opener)
	t.ok(router.openings.has(PORT), "open while hosting")
	t.ok(router.openings[PORT] <= 300.0, "for minutes only")
	opener.close()
	t.eq(router.openings, {} as Dictionary[int, float], "closed on leaving")
	t.ok(not FileAccess.file_exists(NOTE), "nothing left to clean up")


func test_leaving_while_the_router_is_still_thinking(t: T) -> void:
	var router := FakeRouter.new()
	var opener := _opener(router)
	opener.open(PORT)
	opener.close()
	t.eq(router.openings.size(), 0, "closed all the same")


func test_it_stays_open_for_a_long_match(t: T) -> void:
	var router := FakeRouter.new()
	var opener := _opener(router)
	opener.open(PORT)
	_settle(opener)
	for i in 120:
		router.pass_time(30.0)
		opener.poll(30.0)
		_settle(opener)
		if not router.openings.has(PORT):
			break
	t.ok(router.openings.has(PORT), "still open after an hour")
	opener.close()


func test_a_crash_closes_it_within_minutes(t: T) -> void:
	var router := FakeRouter.new()
	var opener := _opener(router)
	opener.open(PORT)
	_settle(opener)
	router.pass_time(301.0)  # Nobody renews it.
	t.eq(router.openings.size(), 0, "the router closes it by itself")
	opener.close()


func test_routers_without_time_limits_are_cleaned_up_at_the_next_start(t: T) -> void:
	var router := FakeRouter.new()
	router.limits = false
	var crashed := _opener(router)
	crashed.open(PORT)
	_settle(crashed)
	t.ok(router.openings.has(PORT), "open without an end")
	var again := _opener(router)
	again.clean_up()
	_settle(again)
	t.eq(router.openings.size(), 0, "the next start closes it")
	t.ok(not FileAccess.file_exists(NOTE), "once")
	crashed.close()
	again.close()


func test_a_second_copy_leaves_a_running_game_alone(t: T) -> void:
	var router := FakeRouter.new()
	var hosting := PacketPeerUDP.new()
	hosting.bind(PORT)
	var first := _opener(router)
	first.open(PORT)
	_settle(first)
	var second := _opener(router)
	second.clean_up()
	_settle(second)
	second.close()
	t.ok(router.openings.has(PORT), "the first copy is still hosting")
	first.close()
	hosting.close()


func test_what_it_says(t: T) -> void:
	for case: Array in [["8.8.8.8", false, "8.8.8.8"], ["100.64.1.1", false, ""], ["8.8.8.8", true, ""]]:
		var router := FakeRouter.new()
		router.outside = case[0]
		router.refuses = case[1]
		var opener := _opener(router)
		var said := []
		opener.finished.connect(func(address: String, problem: String) -> void: said.append([address, problem == ""]))
		opener.open(PORT)
		_settle(opener)
		opener.poll(0.0)
		t.eq(said, [[case[2], case[2] != ""]], "%s, refuses %s" % [case[0], case[1]])
		if case[2] == "":
			t.eq(router.openings.size(), 0, "an opening nobody can use is closed again")
		opener.close()
