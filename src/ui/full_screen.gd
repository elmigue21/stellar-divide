extends Node
## Lets the game fill the screen, with its button or Alt+Enter, and keeps that between games. Godot answers the keys
## itself, as ui_toggle_fullscreen; this follows what the window does.

## With what its button says now.
signal changed(text: String)

## How often to take hold of the mouse again during a match, in seconds.
const RENEW := 0.2

var file := "user://window.cfg"
var on := false
## Whether a match is on the screen. The edges of the window move its camera, so the mouse has to stop there.
var playing := false
## Checks and tools bring their own windows, whose size is nobody's choice.
var _follows := OS.get_cmdline_user_args().is_empty()
## What it was before the button filled the screen: a window, or a maximized one.
var _before := Window.MODE_WINDOWED
var _since := 0.0
var _window: Window = Engine.get_main_loop().root


func _ready() -> void:
	process_mode = PROCESS_MODE_ALWAYS
	if _follows:
		restore()


func _process(delta: float) -> void:
	if _follows:
		saw(_window.mode)
	var mode := Input.MOUSE_MODE_CONFINED if keeps_mouse(DisplayServer.window_is_focused(), get_tree().paused) else Input.MOUSE_MODE_VISIBLE
	if mode == Input.MOUSE_MODE_CONFINED and slips(DisplayServer.mouse_get_position(), Rect2i(_window.position, _window.size), delta):
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE  # Godot does nothing when it thinks the mouse is kept in already.
	if Input.mouse_mode != mode:
		Input.mouse_mode = mode


## Whether the mouse has to stay in the window: all through a match, except while it is paused.
func keeps_mouse(focused: bool, paused: bool) -> bool:
	return focused and playing and not paused


## Whether to take hold of the mouse again: every now and then, and at once when it is out. Windows lets go of it
## whenever another program comes to the front, without telling.
func slips(mouse: Vector2i, window: Rect2i, delta: float) -> bool:
	_since += delta
	if _since < RENEW and window.has_point(mouse):
		return false
	_since = 0.0
	return true


## Takes note of how the window is.
func saw(mode: Window.Mode) -> void:
	var fills := mode in [Window.MODE_FULLSCREEN, Window.MODE_EXCLUSIVE_FULLSCREEN]
	if mode == Window.MODE_MINIMIZED or fills == on:
		return
	on = fills
	var kept := ConfigFile.new()
	kept.set_value("window", "full_screen", on)
	kept.save(file)
	changed.emit(_says())


func toggle() -> void:
	if not on:
		_before = Window.MODE_MAXIMIZED if _window.mode == Window.MODE_MAXIMIZED else Window.MODE_WINDOWED
	var mode := _before if on else Window.MODE_FULLSCREEN
	# Not through DisplayServer: the window has to know, or the keys take two presses.
	_window.mode = mode
	saw(mode)


func restore() -> void:
	var kept := ConfigFile.new()
	kept.load(file)
	if is_same(kept.get_value("window", "full_screen", false), true) != on:
		toggle()


func button() -> Button:
	var it := Button.new()
	it.text = _says()
	it.pressed.connect(toggle)
	changed.connect(it.set_text)
	return it


func _says() -> String:
	return "Full screen: %s (Alt+Enter)" % ("on" if on else "off")
