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
	for filled: bool in [false, true]:
		it.on = filled
		it.playing = false
		t.ok(not it.keeps_mouse(true, false), "the menus and the lobby let it out")
		it.playing = true
		t.ok(it.keeps_mouse(true, false), "a match keeps it")
		t.ok(not it.keeps_mouse(true, true), "unless it is paused")
		t.ok(not it.keeps_mouse(false, false), "or the player goes to another program")
	it.free()


func test_when_the_mouse_is_taken_hold_of_again(t: T) -> void:
	# Windows forgets that the mouse is kept in whenever another program comes to the front, and says nothing.
	var it := SCRIPT.new()
	var window := Rect2i(0, 0, 1920, 1080)
	var inside := Vector2i(900, 500)
	t.ok(not it.slips(inside, window, 0.05), "not all the time")
	t.ok(not it.slips(inside, window, 0.05), "nor just after")
	t.ok(it.slips(inside, window, 0.15), "but several times a second")
	t.ok(not it.slips(inside, window, 0.05), "and then it waits again")
	t.ok(it.slips(Vector2i(2500, 500), window, 0.01), "at once when it is out")
	t.ok(it.slips(Vector2i(2600, 500), window, 0.01), "for as long as it is")
	it.free()
