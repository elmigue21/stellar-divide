class_name Shortcuts
extends RefCounted
## Which key does what, after `Game Mechanics/Stellar_Divide_Shortcuts.md`.

## The command card's keys, row by row, as they lie on the keyboard.
const GRID := "QWERTASDFGZXCVB"
const COLUMNS := 5
## Orders keep their key whatever is selected. M is not on the card's part of the keyboard and gets the corner.
const ORDERS: Dictionary[StringName, String] = {&"move": "M", &"attack_move": "A", &"stop": "S", &"defend": "D",
		&"hold": "X", &"patrol": "Z", &"guard": "G", &"open_build": "B", &"repair": "R"}
const CORNER := 4
const LAST := 14

## Sections for the help screen: [title, [[key, what it does], ...]].
const HELP := [
	["Orders", [["M", "Move"], ["A", "Attack, or attack-move"], ["S", "Stop"], ["D", "Defend a place"],
			["X", "Hold position"], ["Z", "Patrol to a place and back"], ["G", "Guard a unit or building"],
			["R", "Repair a building or machine"],
			["Right-click", "The obvious thing"]]],
	["Skills and buildings", [["Q W E R T", "The selected units' skills"], ["Ctrl + Q", "Your race's special ability"],
			["QWERT ASDFG ZXCVB", "A building's buttons, as they lie"], ["B", "Building menu"],
			["Shift or Ctrl + button", "Fill the training queue"], ["Shift + click", "Place several buildings in a row"],
			["Hold and drag", "Lay a wall"],
			["Esc", "Cancel, or open the menu (pauses if you play alone)"]]],
	["Selecting", [["~", "All your troops"], ["Tab", "Next kind in the selection"], ["I", "Next idle worker"],
			["Ctrl + 1-9", "Save a group"], ["Ctrl + Shift + 1-9", "Add to a group"], ["1-9", "Select a group and go there"],
			["Double-click", "Everything of that kind"]]],
	["Camera", [["Space", "Go to the selection"], ["Backspace", "Next base"], ["N", "Latest alert"],
			["Ctrl + F1-F8", "Save this view"], ["F1-F8", "Back to a saved view"], ["Arrows, screen edge", "Move"],
			["Mouse wheel", "Zoom"]]],
	["Screens", [["F9", "Objectives"], ["F10", "Menu"], ["F11", "Scoreboard"], ["F12", "This help"],
			["Alt + Enter", "Full screen on or off"]]],
]


## Gives each button its place on the card and its key: {item, slot, key}. Buildings fill the grid in order; units'
## orders have fixed keys and their skills take what is free from Q on.
static func lay_out(offer: Array, for_units: bool) -> Array[Dictionary]:
	var laid: Array[Dictionary] = []
	var taken := {}
	for item: Array in offer:
		var key: String = ORDERS.get(item[0], "")
		if item[0] == &"back":
			if offer.size() > LAST + 1:
				continue  # No room. Esc does the same.
			laid.append({item = item, slot = LAST, key = ""})
		elif item[0] == &"open_build" or (for_units and key != ""):
			laid.append({item = item, slot = CORNER if key == "M" else GRID.find(key), key = key})
		else:
			continue
		taken[laid[-1].slot] = true
	var next := 0
	for item: Array in offer:
		if item[0] == &"back" or laid.any(func(spot: Dictionary) -> bool: return is_same(spot.item, item)):
			continue
		while taken.has(next):
			next += 1
		if next > LAST:
			push_error("Too many buttons for the card.")
			break
		laid.append({item = item, slot = next, key = GRID[next]})
		taken[next] = true
	laid.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.slot < b.slot)
	return laid
