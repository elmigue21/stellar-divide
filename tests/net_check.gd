extends SceneTree
## Plays real matches between separate Godot processes on this PC.
## The process started without a role hosts; it launches the others and checks how they ended.
## Uses port 7777; to pick another, pass `host <port>`.

const LIMIT_SECONDS := 55.0

var session: Node
var role := "host"
var failures := 0


func _initialize() -> void:
	if not OS.get_cmdline_user_args().is_empty():
		role = OS.get_cmdline_user_args()[0]
	session = root.get_node_or_null("Session")
	if session == null:
		session = load("res://src/net/session.gd").new()
		session.name = "Session"
		root.add_child(session)
	if OS.get_cmdline_user_args().size() > 1:
		session.port = int(OS.get_cmdline_user_args()[1])
		session.finder = GameFinder.new(session.port + 200)
	# The window test's guest has to outlast that test.
	var limit := 130.0 if OS.get_cmdline_user_args().has("guest") else LIMIT_SECONDS
	create_timer(limit).timeout.connect(func() -> void:
		print("FAIL %s: ran out of time" % role)
		quit(1))
	_play.call_deferred()


func _play() -> void:
	match role:
		"host": await _host()
		"second_host":
			check(session.host("B") == "Could not host: port %d is already in use. Is another copy of the game open?" % session.port, "says the port is taken")
		"no_answer":
			session.port = 7799
			var began := Time.get_ticks_msec()
			check(session.join("127.0.0.1", "C") == "", "starts trying")
			check(await session.failed == "Could not reach that address.", "says nobody answered")
			check(Time.get_ticks_msec() - began < 10000, "within 10 s")
		"old_version":
			session.version = "0.0.0"
			session.join("127.0.0.1", "D")
			check((await session.failed).begins_with("Version mismatch: host has "), "says the version differs")
		"late":
			session.join("127.0.0.1", "E")
			check(await session.failed == "That match has already started.", "says it is too late")
		"player": await _player()
		"quitter":
			session.join("127.0.0.1", "Quitter")
			await session.match_started
			await create_timer(1.0).timeout
			OS.kill(OS.get_process_id())
		"guest":
			session.join("127.0.0.1", "Guest")
			await session.match_started
			await session.state.ended
		"online_host":
			# Only to be found through the list whose address comes third.
			session.online._url = OS.get_cmdline_user_args()[2]
			session.host("Webby")
			session.finder.stop()
			session.list_online()
			await _until(func() -> bool: return session.players.size() == 2)
			await create_timer(2.0).timeout
			session.leave()
			await create_timer(1.0).timeout
		"brief_host":
			session.host("Brief")
			await _until(func() -> bool: return session.players.size() == 2)
			session.start_match()
			await create_timer(3.0).timeout
			session.leave()
		"orphan":
			session.join("127.0.0.1", "Orphan")
			await session.match_started
			check(await session.session_ended == "The host left, so the match has ended.", "says the host left")
	print("%s: %d failed" % [role, failures])
	quit(1 if failures > 0 else 0)


func _host() -> void:
	check(session.host("Host") == "", "hosts")
	var early := [_launch("second_host"), _launch("no_answer"), _launch("old_version")]
	var player := _launch("player")
	await _until(func() -> bool: return session.players.size() == 2)
	check(session.players[1].name == "Guest", "guest is in the lobby")
	session.start_match()
	var late := _launch("late")
	await _train_worker()
	await session.state.ended
	check(session.state.winner_team == 0, "host sees itself win")
	for pid: int in early + [player, late]:
		await _expect_success(pid)
	session.host("Host")
	var quitter := _launch("quitter")
	await _until(func() -> bool: return session.players.size() == 2)
	session.start_match()
	await session.state.side_taken_over
	check(session.state.taken_over.has(1) and session._host.sim.sides[1].alive, "a computer plays on for a player who crashes")
	await _until(func() -> bool: return not OS.is_process_running(quitter))
	session.host("Host")
	session.add_computer()
	session.add_computer()
	session.set_computer_choice(-2, &"orc", 0)
	check(session.players[2].level == &"normal", "computers start at normal")
	session.set_computer_level(-2, &"easy")
	session.set_computer_level(-2, &"cheater")
	check(session.players[2].level == &"easy" and not session.players[0].has("level"), "and take the level they are given")
	check(session.players.map(func(p: Dictionary) -> String: return p.name) == ["Host", "Computer 1", "Computer 2"], "adds computers")
	check(session.players[2].race == &"orc" and session.players[2].team == 0, "the host picks for them")
	session.remove_computer(-1)
	session.start_match()
	await create_timer(1.0).timeout
	check(session._host.sim.sides.size() == 2 and session._host._computers.keys() == [1], "and plays against them")
	check(session._host._computers[1]._level == Computer.LEVELS[&"easy"], "at their level")
	session.host("Host")
	var orphan := _launch("orphan")
	await _until(func() -> bool: return session.players.size() == 2)
	session.start_match()
	await create_timer(1.0).timeout
	session.leave()
	await _expect_success(orphan)


func _player() -> void:
	session.join("127.0.0.1", "Guest")
	await session.match_started
	check(session.my_side() == 1, "is the second side")
	await _train_worker()
	check(session.state.entities.values().all(func(e: ClientState.Seen) -> bool: return e.side != 0),
			"never told about the host's units")
	session.send_order({type = &"surrender"})
	await session.state.ended
	check(session.state.winner_team == 0, "agrees the host won")


func _train_worker() -> void:
	var state: ClientState = session.state
	await _until(func() -> bool: return state.own.get("workers", 0) == 4 and not state.own.buildings.is_empty())
	session.send_order({type = &"train", target = state.own.buildings.keys()[0], def = &"human_worker"})
	await _until(func() -> bool: return state.entities.values().filter(func(e: ClientState.Seen) -> bool:
		return e.def_id == &"human_worker" and e.side == session.my_side()).size() == 5)
	check(state.own.minerals < 300, "paid for the worker")


func _launch(new_role: String) -> int:
	return OS.create_process(OS.get_executable_path(), ["--headless", "--path", ProjectSettings.globalize_path("res://"),
			"-s", "tests/net_check.gd", "--", new_role, str(session.port)])


func _expect_success(pid: int) -> void:
	await _until(func() -> bool: return not OS.is_process_running(pid))
	check(OS.get_process_exit_code(pid) == 0, "helper process %d succeeded" % pid)


func _until(condition: Callable) -> void:
	while not condition.call():
		await process_frame


func check(passed: bool, what: String) -> void:
	print("%s %s: %s" % ["ok  " if passed else "FAIL", role, what])
	if not passed:
		failures += 1
