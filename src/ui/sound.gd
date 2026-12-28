extends Node
## Plays every sound. Autoloaded as `Sound`. Buttons and the lobby are heard from here; the match has
## its own listener, MatchSound.

const VOICES := 32
const FLAT := 12
## How far above the ground the ear is, as a share of the camera's distance. Higher spreads left and right less.
const EAR := 0.5

var book: SoundBook
var score := Score.new()
## The spot on the ground the camera looks at, and how far out it is.
var focus := Vector2.ZERO
var zoom := 1.0
## How often each sound has been heard, for tests.
var heard: Dictionary[StringName, int] = {}
var _ear := AudioListener3D.new()
var _placed := SoundGate.new(VOICES)
var _flat := SoundGate.new(FLAT)
var _placed_players: Array[AudioStreamPlayer3D] = []
var _flat_players: Array[AudioStreamPlayer] = []
var _streams: Dictionary[StringName, Array] = {}
var _last_take: Dictionary[StringName, int] = {}
var _lobby: Array = []


func _ready() -> void:
	process_mode = PROCESS_MODE_ALWAYS
	SoundMixer.make_buses()
	SoundMixer.restore()
	book = SoundBook.new(Defs.load_all())
	add_child(score)
	add_child(_ear)
	for i in VOICES:
		var player := AudioStreamPlayer3D.new()
		# How loud things are by distance is worked out here; the player only places them left or right.
		player.attenuation_model = AudioStreamPlayer3D.ATTENUATION_DISABLED
		player.attenuation_filter_cutoff_hz = 20500.0
		player.panning_strength = 0.8
		add_child(player)
		_placed_players.append(player)
	for i in FLAT:
		var player := AudioStreamPlayer.new()
		add_child(player)
		_flat_players.append(player)
	get_tree().node_added.connect(_on_node)
	Session.lobby_changed.connect(_on_lobby)
	Session.match_started.connect(func(_info: Dictionary) -> void: play(&"ui_start"))
	score.play(&"menu")


## Plays a sound, at a spot on the ground if it has one. `extra` is in decibels. Returns whether it was heard.
func play(id: StringName, at := Vector2.INF, extra := 0.0) -> bool:
	if id == &"":
		return false
	var entry := book.entry(id)
	var level: float = entry.get("db", 0.0) + extra
	var placed: bool = entry.get("positional", false) and at != Vector2.INF
	if placed:
		var fade := SoundGate.fade(focus.distance_to(at), zoom)
		if fade <= SoundGate.SILENT:
			return false
		level += fade
	var streams := _takes(id)
	var take := _pick(id, streams.size())
	var stream: AudioStream = streams[take]
	var now := Time.get_ticks_msec() / 1000.0
	var voice := (_placed if placed else _flat).ask(id, entry, level, now, stream.get_length())
	if voice < 0:
		return false
	var player: Node = _placed_players[voice] if placed else _flat_players[voice]
	if placed:
		player.position = Vector3(at.x, 0.5, at.y)
	player.stream = stream
	player.bus = entry.bus
	player.volume_db = level + (randf_range(-1.5, 0.5) if entry.pitch > 0.0 else 0.0)
	player.pitch_scale = 1.0 + randf_range(-entry.pitch, entry.pitch)
	player.play()
	heard[id] = heard.get(id, 0) + 1
	return true


## Moves the ear with the camera.
func listen(spot: Vector2, zoom_share: float, camera: Camera3D) -> void:
	focus = spot
	zoom = zoom_share
	_ear.global_position = Vector3(spot.x, 0, spot.y).lerp(camera.global_position, EAR)
	_ear.global_rotation = camera.global_rotation
	if not _ear.is_current():
		_ear.make_current()


## Loads the sounds of these groups ahead, so that nothing stutters the first time it is heard.
func warm(groups: Array) -> void:
	for id: StringName in book.sounds:
		if book.sounds[id].group in groups:
			_takes(id)


func _takes(id: StringName) -> Array:
	if not _streams.has(id):
		_streams[id] = book.files(id).map(func(path: String) -> AudioStream: return load(path))
	return _streams[id]


## Any version but the one heard last.
func _pick(id: StringName, count: int) -> int:
	if count == 1:
		return 0
	var take := randi() % (count - 1) if _last_take.has(id) else randi() % count
	if _last_take.has(id) and take >= _last_take[id]:
		take += 1
	_last_take[id] = take
	return take


# --- Buttons and the lobby ---

func _on_node(node: Node) -> void:
	if node is BaseButton:
		node.mouse_entered.connect(func() -> void:
			# A button that appears under a still mouse says nothing.
			if not node.disabled and Input.get_last_mouse_velocity() != Vector2.ZERO:
				play(&"ui_hover"))
		node.pressed.connect(play.bind(&"ui_click"))
		# A greyed-out button never says it was pressed.
		node.gui_input.connect(func(event: InputEvent) -> void:
			if node.disabled and event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
				play(&"ui_refused"))


func _on_lobby(players: Array) -> void:
	if players.size() > _lobby.size():
		play(&"ui_join")
	elif players.size() < _lobby.size():
		play(&"ui_leave")
	else:
		for i in players.size():
			if players[i].race != _lobby[i].race and players[i].id == multiplayer.get_unique_id():
				play(StringName("sting_%s" % players[i].race))
			elif players[i].race != _lobby[i].race or players[i].team != _lobby[i].team:
				play(&"ui_choice")
	_lobby = players.duplicate(true)
