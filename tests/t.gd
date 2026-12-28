class_name T
extends RefCounted
## Assertions handed to every test method.

var passed := 0
var failed := 0
var current := ""


func ok(cond: bool, msg: String) -> void:
	if cond:
		passed += 1
	else:
		failed += 1
		print("FAIL %s: %s" % [current, msg])


func eq(actual: Variant, expected: Variant, msg: String) -> void:
	ok(actual == expected, "%s: expected %s, got %s" % [msg, expected, actual])


func near(a: float, b: float, tolerance: float, msg: String) -> void:
	ok(absf(a - b) <= tolerance, "%s: expected %s within %s, got %s" % [msg, b, tolerance, a])
