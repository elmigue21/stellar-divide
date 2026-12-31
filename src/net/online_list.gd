class_name OnlineList
extends Node
## The list of open games on the internet, kept by server/list_server.py. Which server is the project setting
## network/list_server, such as "https://games.example.com"; without one all of this stays quiet.

const SETTING := "network/list_server"
const LOOK_SECONDS := 5.0
## The server forgets a game after a minute.
const PUBLISH_SECONDS := 20.0

## What the server had against this game, in words, or "".
var problem := ""

var _url: String
var _token := Crypto.new().generate_random_bytes(16).hex_encode()
var _describe: Callable
var _looking := false
var _until := 0.0
var _games: Array = []


func _init(url := String(ProjectSettings.get_setting(SETTING, ""))) -> void:
	_url = url.strip_edges().trim_suffix("/")


func enabled() -> bool:
	return _url != ""


## Lists this game until stop(). `describe` returns {id, name, port, players, version, started}.
func publish(describe: Callable) -> void:
	stop()
	_describe = describe


func search() -> void:
	stop()
	_looking = true


func games() -> Array:
	return _games


func stop() -> void:
	if enabled() and _describe.is_valid():
		_ask({token = _token, closed = true}, func(_bytes: PackedByteArray, _fine: bool) -> void: pass)
	_describe = Callable()
	_looking = false
	_games = []
	problem = ""
	_until = 0.0


func _process(delta: float) -> void:
	if not enabled() or not (_looking or _describe.is_valid()):
		return
	_until -= delta
	if _until > 0.0:
		return
	if _looking:
		_until = LOOK_SECONDS
		_ask({}, func(bytes: PackedByteArray, fine: bool) -> void:
			if _looking:
				_games = read(bytes) if fine else [])
	else:
		_until = PUBLISH_SECONDS
		var about: Dictionary = _describe.call().duplicate()
		about.token = _token
		_ask(about, func(bytes: PackedByteArray, fine: bool) -> void:
			var said: Variant = JSON.parse_string(bytes.get_string_from_utf8()) if not fine and bytes.size() > 0 else null
			if fine:
				problem = ""
			else:
				problem = String(said.error).left(120) if said is Dictionary and said.get("error") is String else "The game list doesn't answer.")


## Sends something, or asks for the list if there is nothing to send.
func _ask(what: Dictionary, then: Callable) -> void:
	var request := HTTPRequest.new()
	request.timeout = 8.0
	request.body_size_limit = 262144
	request.max_redirects = 0
	add_child(request)
	request.request_completed.connect(func(result: int, code: int, _headers: PackedStringArray, bytes: PackedByteArray) -> void:
		request.queue_free()
		then.call(bytes, result == HTTPRequest.RESULT_SUCCESS and code == 200))
	var sent := request.request(_url + "/games") if what.is_empty() \
			else request.request(_url + "/games", ["Content-Type: application/json"], HTTPClient.METHOD_POST, JSON.stringify(what))
	if sent != OK:
		request.queue_free()
		then.call(PackedByteArray(), false)


## The games in an answer. What strangers wrote is checked piece by piece.
static func read(bytes: PackedByteArray) -> Array:
	var json := JSON.new()
	if bytes.is_empty() or json.parse(bytes.get_string_from_utf8()) != OK or not json.data is Dictionary \
			or not json.data.get("games") is Array:
		return []
	var list: Array = []
	for said: Variant in json.data.games:
		var game := GameFinder.check(said)
		if not game.is_empty() and said.get("ip") is String and said.ip.is_valid_ip_address():
			game.ip = said.ip
			game.online = true
			list.append(game)
	return list
