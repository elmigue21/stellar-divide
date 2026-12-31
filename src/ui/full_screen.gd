extends Node
## Lets the game fill the screen, with its button or Alt+Enter, and keeps that between games. Godot answers the keys
## itself, as ui_toggle_fullscreen; this follows what the window does.

## With what its button says now.
signal changed(text: String)

var file := "user://window.cfg"
var on := false
## What it was before the button filled the screen: a window, or a maximized one.
var _before := Window.MODE_WINDOWED
var _window: Window = Engine.get_main_loop().root


func _ready() -> void:
	process_mode = PROCESS_MODE_ALWAYS
	# Checks and tools bring their own windows.
	if OS.get_cmdline_user_args().is_empty():
		restore()
	else:
		set_process(false)


func _process(_delta: float) -> void:
	saw(_window.mode)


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
