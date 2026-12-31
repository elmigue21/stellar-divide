extends RefCounted


func test_dwarf_use_everything_new(t: T) -> void:
	Growth.check(t, &"dwarf")


func test_orc_use_everything_new(t: T) -> void:
	Growth.check(t, &"orc")
