extends RefCounted


func test_human_use_everything_new(t: T) -> void:
	Growth.check(t, &"human")


func test_elf_use_everything_new(t: T) -> void:
	Growth.check(t, &"elf")
