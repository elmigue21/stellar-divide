class_name GameFinder
extends RefCounted
## Finds open games on the same network, or a virtual one: whoever looks asks everyone, and hosts answer.
## Answers come from strangers, so read() checks every part of them.

const PORT := 7778
const GAME := "stellar-divide"
const ASK_SECONDS := 1.0
const GONE_SECONDS := 3.5

var _port: int
var _socket: PacketPeerUDP
var _describe: Callable
## Tells this game from others, however it is found.
var id := randi()
var _until_ask := 0.0
## By the host's id: {ip, name, port, players, version, started, age}.
var _found: Dictionary[int, Dictionary] = {}


func _init(port := PORT) -> void:
	_port = port


## Answers whoever looks with what `describe` returns: {name, port, players, version, started}.
func announce(describe: Callable) -> bool:
	stop()
	_describe = describe
	_socket = PacketPeerUDP.new()
	if _socket.bind(_port) != OK:
		_socket = null  # Another copy on this PC is answering already.
	return _socket != null


func search() -> void:
	stop()
	_describe = Callable()
	_until_ask = 0.0
	_socket = PacketPeerUDP.new()
	_socket.set_broadcast_enabled(true)
	if _socket.bind(0) != OK:
		_socket = null


func stop() -> void:
	if _socket != null:
		_socket.close()
	_socket = null
	_found.clear()


func poll(delta: float) -> void:
	if _socket == null:
		return
	if _describe.is_valid():
		_answer()
		return
	for host: int in _found.keys():
		_found[host].age += delta
		if _found[host].age > GONE_SECONDS:
			_found.erase(host)
	_until_ask -= delta
	if _until_ask <= 0.0:
		_until_ask = ASK_SECONDS
		for ip in _everyone():
			_socket.set_dest_address(ip, _port)
			_socket.put_packet((GAME + "?").to_utf8_buffer())
	while _socket.get_available_packet_count() > 0:
		var game := read(_socket.get_packet())
		if game.is_empty():
			continue
		# A host with several networks answers on each; the first address heard stays.
		game.ip = _found[game.id].ip if _found.has(game.id) else _socket.get_packet_ip()
		game.age = 0.0
		_found[game.id] = game


func games() -> Array:
	var list := _found.values()
	list.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.name.naturalnocasecmp_to(b.name) < 0)
	return list


func _answer() -> void:
	while _socket.get_available_packet_count() > 0:
		if _socket.get_packet().get_string_from_utf8() != GAME + "?":
			continue
		var about: Dictionary = _describe.call().duplicate()
		about.game = GAME
		about.id = id
		_socket.set_dest_address(_socket.get_packet_ip(), _socket.get_packet_port())
		_socket.put_packet(JSON.stringify(about).to_utf8_buffer())


## What a host says about its game, or nothing if it makes no sense.
static func read(bytes: PackedByteArray) -> Dictionary:
	if bytes.is_empty() or bytes.size() > 1024:
		return {}
	var json := JSON.new()
	if json.parse(bytes.get_string_from_utf8()) != OK or not json.data is Dictionary:
		return {}
	return check(json.data) if json.data.get("game") is String and json.data.game == GAME else {}


## The parts of a game that can be trusted to be what they should, or nothing.
static func check(about: Variant) -> Dictionary:
	if not about is Dictionary:
		return {}
	var said: Dictionary = about
	if not said.get("name") is String \
			or not said.get("version") is String or not said.get("started") is bool:
		return {}
	for key: String in ["id", "port", "players"]:
		if not said.get(key) is float or said[key] < 0:
			return {}
	if said.port < 1 or said.port > 65535:
		return {}
	return {id = int(said.id), name = said.name.strip_edges().left(24), port = int(said.port), players = int(said.players),
			version = said.version.left(16), started = said.started}


## The addresses that reach everyone on each network this PC is in.
static func _everyone() -> Array[String]:
	var list: Array[String] = ["127.0.0.1", "255.255.255.255"]
	for ip in IP.get_local_addresses():
		var parts := ip.split(".")
		if parts.size() == 4 and parts[0] != "127":
			list.append("%s.%s.%s.255" % [parts[0], parts[1], parts[2]])
			list.append("%s.%s.255.255" % [parts[0], parts[1]])  # Virtual networks are often larger.
	return list
