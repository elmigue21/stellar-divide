class_name RecentGames
extends RefCounted
## The hosts someone has joined before, latest first, kept between games.

const FILE := "user://recent.cfg"
const MOST := 5

var _path: String


func _init(path := FILE) -> void:
	_path = path


## Each is {ip, name}.
func list() -> Array:
	var file := ConfigFile.new()
	file.load(_path)
	var kept: Variant = file.get_value("recent", "games", [])
	if not kept is Array:
		return []
	return kept.filter(func(g: Variant) -> bool: return g is Dictionary and g.get("ip") is String and g.get("name") is String)


func add(ip: String, name: String) -> void:
	var games := list().filter(func(g: Dictionary) -> bool: return g.ip != ip)
	games.push_front({ip = ip, name = name})
	var file := ConfigFile.new()
	file.set_value("recent", "games", games.slice(0, MOST))
	file.save(_path)
