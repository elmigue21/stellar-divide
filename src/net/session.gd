extends Node
## The connection: hosting, joining, the lobby, and carrying orders and state during a match.
## Autoloaded as `Session`. The host's own screen uses the same paths as everyone else's.

signal lobby_changed(players: Array)
signal match_started(info: Dictionary)
signal failed(message: String)
signal session_ended(message: String)

const HOST := 1
const JOIN_SECONDS := 8.0
const RACES: Array[StringName] = [&"human", &"elf", &"dwarf", &"orc"]

var port := 7777
var version: String = ProjectSettings.get_setting("application/config/version")

## Each is {id, name, race, team}; computers have ids below 0 and a level, from Computer.LEVELS. A player's place in this list becomes their side.
var players: Array = []
var info: Dictionary = {}
var state: ClientState
## Tells others on the network about this lobby, and asks the router to let friends in from outside.
var finder := GameFinder.new()
var opener := PortOpener.new()
var online := OnlineList.new()

var _host: MatchHost
var _name := ""
var _joining := 0.0
var _sides: Dictionary[int, int] = {}


func _ready() -> void:
	process_mode = PROCESS_MODE_ALWAYS
	add_child(online)
	opener.finished.connect(func(address: String, _problem: String) -> void:
		if address != "":
			list_online())
	get_tree().root.theme = Style.theme()
	Style.point("arrow")
	multiplayer.connected_to_server.connect(_on_connected)
	multiplayer.connection_failed.connect(func() -> void: _fail("Could not reach that address."))
	multiplayer.server_disconnected.connect(_on_host_gone)
	multiplayer.peer_connected.connect(_on_peer_connected)
	multiplayer.peer_disconnected.connect(_on_peer_disconnected)


func _exit_tree() -> void:
	finder.stop()
	opener.close()


func _process(delta: float) -> void:
	finder.poll(delta)
	opener.poll(delta)
	if _joining > 0.0:
		_joining -= delta
		if _joining <= 0.0:
			_fail("Could not reach that address.")
	if get_tree().paused:
		return
	if state != null:
		state.now += delta
	if _host != null:
		_host.advance(delta)


func is_host() -> bool:
	return not players.is_empty() and multiplayer.is_server()


## Whether nobody else is playing, so that the match may wait for the player.
func alone() -> bool:
	return _host != null and _host.alone()


func my_side() -> int:
	return info.get("you", -1)


## Opens a lobby. Returns what went wrong, or "".
func host(player_name: String) -> String:
	leave()
	var peer := ENetMultiplayerPeer.new()
	if peer.create_server(port, 4095) != OK:
		return "Could not host: port %d is already in use. Is another copy of the game open?" % port
	multiplayer.multiplayer_peer = peer
	players = [_player(HOST, player_name)]
	finder.announce(_about)
	lobby_changed.emit(players)
	return ""


## Starts joining. Returns what went wrong, or "". Later trouble arrives through `failed`.
func join(ip: String, player_name: String, at_port := port) -> String:
	leave()
	var peer := ENetMultiplayerPeer.new()
	if ip.strip_edges() == "" or peer.create_client(ip.strip_edges(), at_port) != OK:
		return "Could not reach that address."
	multiplayer.multiplayer_peer = peer
	_name = player_name
	_joining = JOIN_SECONDS
	return ""


func leave() -> void:
	finder.stop()
	opener.close()
	online.stop()
	if multiplayer.multiplayer_peer != null:
		multiplayer.multiplayer_peer.close()
	multiplayer.multiplayer_peer = OfflineMultiplayerPeer.new()
	players = []
	info = {}
	state = null
	_host = null
	get_tree().paused = false
	_joining = 0.0
	_sides = {}


## Leaves, and closes the game once that has been said to whoever needs to know.
func exit_game() -> void:
	leave()
	get_tree().create_timer(0.3).timeout.connect(get_tree().quit)


## What others get to know of this game before they join.
func _about() -> Dictionary:
	return {id = finder.id, name = players[0].name, port = port, players = players.size(), version = version, started = _host != null}


## Shows this game to everyone in the list on the internet, for as long as it is open. Host only.
func list_online() -> void:
	if is_host() and online.enabled():
		online.publish(_about)


## Looks for open games, nearby and on the internet.
func search() -> void:
	finder.search()
	online.search()


## The games found, each once: {id, ip, port, name, players, version, started} and online if it isn't nearby.
func open_games() -> Array:
	var near: Array = finder.games()
	var ids := near.map(func(g: Dictionary) -> int: return g.id)
	return near + online.games().filter(func(g: Dictionary) -> bool: return not ids.has(g.id))


## Adds a computer player. Host only.
func add_computer() -> void:
	if not is_host() or _host != null:
		return
	var number := 1
	while players.any(func(p: Dictionary) -> bool: return p.id == -number):
		number += 1
	var player := _player(-number, "Computer %d" % number)
	player.level = &"normal"
	players.append(player)
	_share_lobby()


func remove_computer(id: int) -> void:
	if is_host() and _host == null and id < 0:
		players = players.filter(func(p: Dictionary) -> bool: return p.id != id)
		_share_lobby()


func set_computer_choice(id: int, race: StringName, team: int) -> void:
	if is_host() and id < 0:
		_set_choice(id, race, team)


func set_computer_level(id: int, level: StringName) -> void:
	if not is_host() or _host != null or not Computer.LEVELS.has(level):
		return
	for p: Dictionary in players:
		if p.id == id and id < 0:
			p.level = level
	_share_lobby()


func set_choice(race: StringName, team: int) -> void:
	if multiplayer.is_server():
		_set_choice(HOST, race, team)
	else:
		_choice.rpc_id(HOST, race, team)


## A sandbox is a match for one person, who plays every race by turns. Each begins with one of each building, and every
## shortcut from Practice is switched on.
func start_match(sandbox := false) -> void:
	if not is_host() or _host != null:
		return
	var sides: Array[Side] = []
	var shared: Array = []
	var hands: Array[int] = []
	if sandbox:
		var me: Dictionary = players.filter(func(p: Dictionary) -> bool: return p.id == HOST)[0]
		sides = Practice.sides_for(me.race, me.name)
		hands.assign(range(sides.size()))
		_sides[HOST] = Practice.RACES.find(me.race)
	for p: Dictionary in players:
		if not _sides.has(p.id):
			_sides[p.id] = sides.size()
			sides.append(Side.make(sides.size(), p.team + hands.size(), p.race, p.name))
	for side in sides:
		shared.append({name = side.name, race = side.race, team = side.team})
	var map_seed := randi()
	var sim := Sim.new(Defs.load_all(), MapGen.generate(map_seed, sides.size()), sides)
	for side_id in hands:
		Practice.set_up(sim, side_id)
	_host = MatchHost.new(sim)
	if sandbox:
		_host.play_all(hands, _sides[HOST])
	_host.outgoing.connect(_deliver)
	for p: Dictionary in players:
		var details := {map_seed = map_seed, sides = shared, you = _sides[p.id], hands = hands}
		if p.id < 0:
			_host.take_over(_sides[p.id], false, p.level)
		elif p.id == HOST:
			_start(details)
		else:
			_start.rpc_id(p.id, details)
	if sandbox:
		for what in Practice.HELPS:
			_host.submit(_sides[HOST], {type = &"help", what = what, on = true})


## Plays another side of a sandbox from now on.
func play_as(side_id: int) -> void:
	if _host != null and info.hands.has(side_id):
		info.you = side_id
		_host.play_as(side_id)


func send_order(order: Dictionary) -> void:
	if _host != null:
		_host.submit(my_side(), order)
	elif state != null:
		_order.rpc_id(HOST, order)


func _deliver(side_id: int, channel: StringName, payload: Variant) -> void:
	var peer: Variant = _sides.find_key(side_id)
	if peer == null or peer < 0:
		return
	if peer == HOST:
		state.apply(channel, payload)
	elif channel == &"positions":
		_positions.rpc_id(peer, payload)
	else:
		_message.rpc_id(peer, channel, payload)


# --- Sent by players to the host. The sender is always taken from the connection. ---

@rpc("any_peer", "call_remote", "reliable")
func _hello(their_version: String, player_name: String) -> void:
	var id := multiplayer.get_remote_sender_id()
	if not multiplayer.is_server() or players.any(func(p: Dictionary) -> bool: return p.id == id):
		return
	if their_version != version:
		_refuse.rpc_id(id, "Version mismatch: host has %s, you have %s." % [version, their_version.left(16)])
	elif _host != null:
		_refuse.rpc_id(id, "That match has already started.")
	else:
		players.append(_player(id, player_name))
		_share_lobby()


@rpc("any_peer", "call_remote", "reliable")
func _choice(race: StringName, team: int) -> void:
	if multiplayer.is_server():
		_set_choice(multiplayer.get_remote_sender_id(), race, team)


@rpc("any_peer", "call_remote", "reliable")
func _order(order: Dictionary) -> void:
	var id := multiplayer.get_remote_sender_id()
	if _host != null and _sides.has(id):
		_host.submit(_sides[id], order)


# --- Sent by the host to players. ---

@rpc("authority", "call_remote", "reliable")
func _refuse(message: String) -> void:
	_fail(message)


@rpc("authority", "call_remote", "reliable")
func _lobby(list: Array) -> void:
	_joining = 0.0
	players = list
	lobby_changed.emit(players)


@rpc("authority", "call_remote", "reliable")
func _start(details: Dictionary) -> void:
	info = details
	state = ClientState.new(MapGen.generate(info.map_seed, info.sides.size()).size)
	match_started.emit(info)


@rpc("authority", "call_remote", "reliable")
func _message(channel: StringName, payload: Dictionary) -> void:
	if state != null:
		state.apply(channel, payload)


@rpc("authority", "call_remote", "unreliable", 1)
func _positions(bytes: PackedByteArray) -> void:
	if state != null:
		state.apply(&"positions", bytes)


# --- Housekeeping ---

func _player(id: int, player_name: String) -> Dictionary:
	var used: Array = players.map(func(p: Dictionary) -> int: return p.team)
	var team := 0
	while used.has(team):
		team += 1
	var clean := player_name.strip_edges().left(24)
	return {id = id, name = clean if clean != "" else "Player", race = RACES[0], team = team}


func _set_choice(id: int, race: StringName, team: int) -> void:
	if _host != null or not RACES.has(race) or team < 0 or team >= maxi(players.size(), 2):
		return
	for p: Dictionary in players:
		if p.id == id:
			p.race = race
			p.team = team
	_share_lobby()


func _share_lobby() -> void:
	for p: Dictionary in players:
		if p.id > HOST:
			_lobby.rpc_id(p.id, players)
	lobby_changed.emit(players)


func _on_connected() -> void:
	_hello.rpc_id(HOST, version, _name)


func _on_peer_connected(id: int) -> void:
	# Notice a crashed or unplugged player in seconds, not half a minute.
	var peer := multiplayer.multiplayer_peer as ENetMultiplayerPeer
	if peer != null and peer.get_peer(id) != null:
		peer.get_peer(id).set_timeout(0, 3000, 8000)


func _on_peer_disconnected(id: int) -> void:
	if not multiplayer.is_server():
		return
	if _host != null:
		if _sides.has(id):
			var side := _sides[id]
			_sides.erase(id)
			_host.take_over(side, true)
		return
	players = players.filter(func(p: Dictionary) -> bool: return p.id != id)
	_share_lobby()


func _on_host_gone() -> void:
	if _joining > 0.0:
		_fail("Could not reach that address.")
		return
	var message := "The host left, so the match has ended." if state != null else "The host closed the lobby."
	leave()
	session_ended.emit(message)


func _fail(message: String) -> void:
	leave()
	failed.emit(message)
