extends RefCounted
## The game can fill the screen, from a button or with Alt+Enter, and remembers it.

const FILE := "user://test_window.cfg"
const SCRIPT := preload("res://src/ui/full_screen.gd")


func test_it_is_remembered(t: T) -> void:
	DirAccess.remove_absolute(FILE)
	var one := SCRIPT.new()
	one.file = FILE
	one.restore()
	t.ok(not one.on, "a window at first")
	one.toggle()
	t.ok(one.on, "fills the screen")
	var next := SCRIPT.new()
	next.file = FILE
	next.restore()
	t.ok(next.on, "and does so next time")
	next.toggle()
	one.restore()
	t.ok(not one.on, "until it is a window again")
	one.free()
	next.free()
	DirAccess.remove_absolute(FILE)


## Godot switches the window itself on Alt+Enter, so this has to follow it.
func test_it_follows_the_window(t: T) -> void:
	var it := SCRIPT.new()
	it.file = FILE
	it.saw(Window.MODE_FULLSCREEN)
	t.ok(it.on, "the keys filled the screen")
	it.saw(Window.MODE_MINIMIZED)
	t.ok(it.on, "putting it away for a moment changes nothing")
	var next := SCRIPT.new()
	next.file = FILE
	next.restore()
	t.ok(next.on, "that is remembered too")
	it.saw(Window.MODE_MAXIMIZED)
	t.ok(not it.on, "a big window is still a window")
	it.free()
	next.free()
	DirAccess.remove_absolute(FILE)


func test_its_button_tells_how_it_is(t: T) -> void:
	var it := SCRIPT.new()
	it.file = FILE
	var button: Button = it.button()
	t.eq(button.text, "Full screen: off (Alt+Enter)", "off")
	button.pressed.emit()
	t.eq(button.text, "Full screen: on (Alt+Enter)", "on")
	it.saw(Window.MODE_WINDOWED)
	t.eq(button.text, "Full screen: off (Alt+Enter)", "also when the keys did it")
	button.free()
	it.free()
	DirAccess.remove_absolute(FILE)


func test_when_the_mouse_is_kept_in(t: T) -> void:
	var it := SCRIPT.new()
	t.ok(not it.keeps_mouse(true), "a window lets it out in the menus")
	it.steering = true
	t.ok(it.keeps_mouse(true), "but not while its edge moves the camera")
	it.steering = false
	it.on = true
	t.ok(it.keeps_mouse(true), "full screen keeps it everywhere")
	t.ok(not it.keeps_mouse(false), "until the player goes to another program")
	it.free()
