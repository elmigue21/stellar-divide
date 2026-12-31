extends RefCounted
## Finding open games without typing an address, and what the lobby says about being reachable.

const PORT := 7833


func _until(finders: Array, done: Callable) -> bool:
	for i in 100:
		for finder: GameFinder in finders:
			finder.poll(0.02)
		if done.call():
			return true
		OS.delay_msec(10)
	return false


func test_an_open_game_is_found(t: T) -> void:
	var open := {name = "Ana", port = 7777, players = 2, version = "1", started = false}
	var host := GameFinder.new(PORT)
	t.ok(host.announce(func() -> Dictionary: return open), "listens")
	var guest := GameFinder.new(PORT)
	guest.search()
	t.ok(_until([host, guest], func() -> bool: return guest.games().size() == 1), "found")
	var game: Dictionary = guest.games()[0]
	t.eq([game.name, game.port, game.players, game.version, game.started], ["Ana", 7777, 2, "1", false], "says who and how many")
	t.ok(String(game.ip).is_valid_ip_address(), "and where")
	open.players = 3
	t.ok(_until([host, guest], func() -> bool: return guest.games().size() == 1 and guest.games()[0].players == 3), "keeps up, and lists it once")
	host.stop()
	for i in 80:
		guest.poll(0.1)
	t.eq(guest.games(), [], "and is gone when it closes")
	guest.stop()


func test_nonsense_is_ignored(t: T) -> void:
	for bad: String in ["", "hello", "[]", "{}", '{"game":"stellar-divide"}', '{"game":"other","id":1,"name":"A","port":7777,"players":1,"version":"1","started":false}',
			'{"game":"stellar-divide","id":1,"name":"A","port":99999,"players":1,"version":"1","started":false}',
			'{"game":"stellar-divide","id":1,"name":7,"port":7777,"players":1,"version":"1","started":false}']:
		t.eq(GameFinder.read(bad.to_utf8_buffer()), {}, "drops %s" % bad)
	var long := GameFinder.read(JSON.stringify({game = "stellar-divide", id = 1, name = "x".repeat(200), port = 7777, players = 1, version = "1", started = false}).to_utf8_buffer())
	t.eq(long.name.length(), 24, "and cuts long names")


func test_only_a_public_address_is_worth_sending(t: T) -> void:
	for ip: String in ["10.0.0.4", "192.168.1.20", "172.16.0.1", "172.31.9.9", "100.64.0.1", "100.127.3.2", "127.0.0.1", "169.254.1.1", "", "abc"]:
		t.ok(not PortOpener.is_public(ip), "%s can't be reached" % ip)
	for ip: String in ["8.8.8.8", "172.32.0.1", "100.128.0.1", "203.0.113.9"]:
		t.ok(PortOpener.is_public(ip), "%s can" % ip)


func test_games_played_before_are_remembered(t: T) -> void:
	var path := "user://test_recent.cfg"
	DirAccess.remove_absolute(path)
	var recent := RecentGames.new(path)
	t.eq(recent.list(), [], "none at first")
	for i in 7:
		recent.add("10.0.0.%d" % i, "P%d" % i)
	recent.add("10.0.0.3", "Ana")
	var again := RecentGames.new(path).list()
	t.eq(again.size(), RecentGames.MOST, "only the latest")
	t.eq(again[0], {ip = "10.0.0.3", name = "Ana"}, "last one first")
	t.eq(again.filter(func(g: Dictionary) -> bool: return g.ip == "10.0.0.3").size(), 1, "each once")
	DirAccess.remove_absolute(path)


func test_the_online_list_is_checked_too(t: T) -> void:
	var good := {ip = "8.8.8.8", id = 5, name = "Ana", port = 7777, players = 2, version = "1", started = false}
	var list := OnlineList.read(JSON.stringify({games = [good, "junk", {ip = "8.8.4.4"}, good.merged({ip = "evil.example"}, true)]}).to_utf8_buffer())
	t.eq(list.size(), 1, "drops what makes no sense")
	t.eq([list[0].ip, list[0].name, list[0].players], ["8.8.8.8", "Ana", 2], "keeps the rest")
	for bad: String in ["", "[]", "{}", '{"games":7}', "<html>"]:
		t.eq(OnlineList.read(bad.to_utf8_buffer()), [], "nothing from %s" % bad)


func test_without_a_server_nothing_is_sent(t: T) -> void:
	var online := OnlineList.new("")
	t.ok(not online.enabled(), "switched off")
	online.search()
	online.publish(func() -> Dictionary: return {})
	online._process(100.0)
	t.eq(online.get_child_count(), 0, "makes no requests")
	online.free()
