class_name Score
extends Node
## The music. In a match, a battle layer grows out of a calm one as fighting on the screen heats up.

const FADE_SECONDS := 2.0
const FOLDER := "res://assets/sounds/music/%s.ogg"
## Blows on the screen in the last few seconds that start the drums, and that bring them in fully.
const STIRS := 3.0
const RAGES := 16.0

## How much fighting there is on the screen. Whoever watches the match keeps this up to date.
var fights := 0.0
var heat := 0.0
var _theme: StringName = &""
var _playing: Dictionary[StringName, AudioStreamPlayer] = {}
## How present each piece is, 0 to 1.
var _present: Dictionary[StringName, float] = {}
var _hushed := 0.0


func _ready() -> void:
	var both := AudioStreamSynchronized.new()
	both.stream_count = 2
	both.set_sync_stream(0, _looped("music_calm"))
	both.set_sync_stream(1, _looped("music_battle"))
	_add(&"menu", _looped("music_menu"), "Music")
	_add(&"match", both, "Music")
	_add(&"field", _looped("ambience_field"), "Effects")


## Changes to another piece: menu, match, or nothing.
func play(theme: StringName) -> void:
	if theme == _theme:
		return
	_theme = theme
	fights = 0.0
	heat = 0.0


## Steps back for a moment, so that a sting is heard.
func hush(seconds: float) -> void:
	_hushed = maxf(_hushed, seconds)


func _process(delta: float) -> void:
	_hushed -= delta
	heat = warmer(heat, fights, delta)
	for piece in _playing:
		var wanted := 1.0 if piece == _theme or (piece == &"field" and _theme == &"match") else 0.0
		if _hushed > 0.0 and piece != &"field":
			wanted *= 0.15
		_present[piece] = move_toward(_present[piece], wanted, delta / FADE_SECONDS)
		var player := _playing[piece]
		if _present[piece] > 0.0 and not player.playing:
			player.play()
		elif _present[piece] <= 0.0 and player.playing:
			player.stop()
		player.volume_db = linear_to_db(maxf(sin(_present[piece] * PI / 2.0), 0.0001))
	var both: AudioStreamSynchronized = _playing[&"match"].stream
	var layers := levels(heat)
	both.set_sync_stream_volume(0, layers.x)
	both.set_sync_stream_volume(1, layers.y)


## The next moment's heat, 0 to 1. It rises within seconds and cools down slowly.
static func warmer(heat: float, fights: float, delta: float) -> float:
	var target := smoothstep(STIRS, RAGES, fights)
	return move_toward(heat, target, delta / (2.5 if target > heat else 9.0))


## The volumes of the calm and the battle layer, in decibels.
static func levels(heat: float) -> Vector2:
	return Vector2(-3.0 * heat, linear_to_db(maxf(sin(heat * PI / 2.0), 0.0001)))


func _add(piece: StringName, stream: AudioStream, bus: String) -> void:
	var player := AudioStreamPlayer.new()
	player.stream = stream
	player.bus = bus
	add_child(player)
	_playing[piece] = player
	_present[piece] = 0.0


static func _looped(file: String) -> AudioStream:
	var stream: AudioStreamOggVorbis = load(FOLDER % file)
	stream.loop = true
	return stream
