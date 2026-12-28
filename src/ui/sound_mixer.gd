class_name SoundMixer
extends RefCounted
## The audio buses and the player's volumes, which are kept between games.

const FILE := "user://sound.cfg"
## Each bus and where it leads. The interface follows the effects slider.
const BUSES := {"Effects": "Master", "Interface": "Effects", "Voices": "Master", "Music": "Master"}
const SLIDERS: Array[String] = ["Master", "Effects", "Music", "Voices"]
const START := {"Master": 0.8, "Effects": 0.8, "Music": 0.6, "Voices": 0.8}

static var _shares: Dictionary[String, float] = {}


static func make_buses() -> void:
	for bus: String in BUSES:
		if AudioServer.get_bus_index(bus) < 0:
			AudioServer.add_bus()
			AudioServer.set_bus_name(AudioServer.bus_count - 1, bus)
			AudioServer.set_bus_send(AudioServer.bus_count - 1, BUSES[bus])
	# Many sounds at once must not crackle.
	if AudioServer.get_bus_effect_count(0) == 0:
		var limiter := AudioEffectHardLimiter.new()
		limiter.ceiling_db = -0.5
		AudioServer.add_bus_effect(0, limiter)


## Where a slider stands, 0 to 1.
static func share(bus: String) -> float:
	return _shares.get(bus, START[bus])


static func set_share(bus: String, to: float) -> void:
	_shares[bus] = clampf(to, 0.0, 1.0)
	var index := AudioServer.get_bus_index(bus)
	# The ear hears equal steps when the level grows with the square.
	AudioServer.set_bus_volume_db(index, linear_to_db(maxf(share(bus) * share(bus), 0.0001)))
	if bus != "Master":
		AudioServer.set_bus_mute(index, share(bus) < 0.005)


static func save(path := FILE) -> void:
	var file := ConfigFile.new()
	for bus in SLIDERS:
		file.set_value("volume", bus, share(bus))
	file.save(path)


static func restore(path := FILE) -> void:
	var file := ConfigFile.new()
	file.load(path)
	for bus in SLIDERS:
		var kept: Variant = file.get_value("volume", bus, share(bus))
		set_share(bus, kept if kept is float else share(bus))
